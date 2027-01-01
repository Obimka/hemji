"""Côté serveur du meneur intégré au site (site/agent.js) : ce que le navigateur ne peut pas faire seul.

Le meneur tourne dans le navigateur du joueur : un shell et CPython en WebAssembly (hardness, voir
site/preparer.py), sans réseau, sur une copie de la partie. Le serveur lui fournit :
  GET  /api/espace/base.tar.gz   les outils, les jeux et les consignes, en lecture seule
  GET  /api/espace               donnees/ et secrets/, en instantané hardness (contenu en base64)
  POST /api/espace               les changements du navigateur, recopiés dans donnees/ et secrets/
  GET  /api/commandes/           commandes du shell qui ont besoin du réseau (protocole de hardness)
  POST /api/commandes/NOM        {args, stdin} -> {stdout, stderr, exit_code} : image, wiki
  GET  /api/ia/modeles           modèles proposés
  POST /api/ia/chat              relais vers l'API de chat compatible OpenAI ; la clé reste ici

Configuration, par l'environnement :
  HEMJI_IA_URL      adresse de l'API compatible OpenAI (ex. https://xolo.cadoles.com/api/v1)
  HEMJI_IA_CLE      sa clé
  HEMJI_IA_MODELE   modèle proposé par défaut
  HEMJI_IA_MODELES  liste des modèles permis, séparés par des virgules (défaut : tous ceux de l'API)
  HEMJI_IA_PERSONNELLE  1 : chaque compte donne sa clé ; HEMJI_IA_CLE ne sert jamais, l'adresse et le
                    modèle du serveur sont seulement proposés par défaut
"""
import argparse
import base64
import http.client
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import threading
import urllib.error
import urllib.request
import zlib
from functools import lru_cache
from pathlib import Path, PurePosixPath

from commun import JEUX, RACINE, Erreur, Jeu, dossiers, jeu_permis, liste_campagnes, verifier_id

ACCUEIL = PurePosixPath("/home/user")
RACINES = ("donnees", "secrets")  # sous /home/user, comme dans les dossiers de la partie


def _racines():
    return dict(zip(RACINES, dossiers()))
# Ce que le meneur lit sans le modifier : ni livres scannés, ni tests, ni caches.
BASE = ["CLAUDE.md", ".claude/agents", "outils", "site/serveur.py", "site/meneur.md", "site/meneur-suggestion.md", "site/subagent.md", "jeux"]
EXCLUS_BASE = (".pdf", ".zip", ".pyc")
VERROU = threading.Lock()
_base = {}  # {liste des fichiers: archive} : deux comptes peuvent avoir droit à des jeux différents
BASES_GARDEES = 4


class Refus(Exception):
    """`details` part avec le message : « reessayer » (panne passagère), « attente » (secondes demandées par l'IA)."""
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code, self.details = code, details


class _SansRedirection(urllib.request.HTTPRedirectHandler):
    """L'adresse d'une IA ou d'un Nextcloud est contrôlée (comptes.verifier_adresse) ; une redirection
    mènerait ailleurs, par exemple au réseau privé du serveur, avec la clé."""
    def redirect_request(self, *_):
        return None  # urllib lève alors HTTPError 30x


ouvrir = urllib.request.build_opener(_SansRedirection).open


# ---------- Espace de travail ----------
def _fichiers_base():
    for nom in BASE:
        chemin = JEUX if nom == "jeux" else RACINE / nom
        if chemin.is_file():
            yield chemin, nom
        elif chemin.is_dir():
            for f in sorted(chemin.rglob("*")):
                rel = f.relative_to(chemin)
                if nom == "jeux" and len(rel.parts) > 1 and not jeu_permis(rel.parts[0]):
                    continue
                if (f.is_file() and f.suffix not in EXCLUS_BASE and not f.name.startswith("test_")
                        and "__pycache__" not in rel.parts):
                    yield f, f"{nom}/{rel.as_posix()}"


def archive_base():
    """Archive tar.gz des outils et des jeux, refaite quand un fichier change."""
    fichiers = list(_fichiers_base())
    cle = tuple((n, f.stat().st_mtime_ns, f.stat().st_size) for f, n in fichiers)
    with VERROU:
        if cle not in _base:
            tampon = io.BytesIO()
            with tarfile.open(fileobj=tampon, mode="w:gz", compresslevel=6) as tar:
                for f, nom in fichiers:
                    tar.add(f, arcname=nom, recursive=False)
            while len(_base) >= BASES_GARDEES:
                del _base[next(iter(_base))]
            _base[cle] = tampon.getvalue()
        return _base[cle]


def instantane():
    """donnees/ et secrets/ au format d'un instantané hardness, sous /home/user."""
    liste_campagnes()  # range d'abord dans leur jeu les campagnes de l'ancienne organisation
    entrees = [{"path": "/home", "is_dir": True}, {"path": str(ACCUEIL), "is_dir": True}]
    for nom, racine in _racines().items():
        entrees.append({"path": str(ACCUEIL / nom), "is_dir": True})
        if not racine.is_dir():
            continue
        for f in sorted(racine.rglob("*")):
            if "__pycache__" in f.parts or ".corbeille" in f.relative_to(racine).parts:
                continue
            chemin = str(ACCUEIL / nom / f.relative_to(racine).as_posix())
            if f.is_dir():
                entrees.append({"path": chemin, "is_dir": True})
            elif f.is_file():
                entrees.append({"path": chemin, "data": base64.b64encode(f.read_bytes()).decode()})
    return {"cwd": str(ACCUEIL), "entries": entrees}


def _local(chemin):
    """/home/user/donnees/x -> (DONNEES/x, ("donnees", "x")), ou None hors de donnees/ et secrets/."""
    p = PurePosixPath(chemin)
    if not p.is_absolute() or ".." in p.parts or p.parts[:3] != ("/", "home", "user") or len(p.parts) < 4:
        return None
    parties = p.parts[3:]
    if parties[0] not in RACINES:
        return None
    return _racines()[parties[0]].joinpath(*parties[1:]), parties


def vers_corbeille(changements):
    """(racine, campagne) mises à la corbeille dans ces changements : la page a supprimé la campagne
    (serveur.py, DELETE), qui a déplacé donnees/JEU/ID vers donnees/.corbeille/ID-DATE."""
    vues = set()
    for e in changements.get("upserts") or []:
        p = PurePosixPath(e.get("path", ""))
        if p.parts[:3] == ("/", "home", "user") and len(p.parts) >= 6 and p.parts[3] in RACINES and p.parts[4] == ".corbeille":
            ident = p.parts[5].rsplit("-", 2)[0]
            vues.add((p.parts[3], ident))
    return vues


def rangees(changements):
    """(racine, campagne) rangées dans leur jeu par ces changements (commun.migrer) : donnees/ID devenu
    donnees/JEU/ID. L'ancien dossier peut alors s'effacer."""
    vues = set()
    for e in changements.get("upserts") or []:
        p = PurePosixPath(e.get("path", ""))
        if (p.parts[:3] == ("/", "home", "user") and len(p.parts) >= 7 and p.parts[3] in RACINES
                and not p.parts[4].startswith(".")):
            vues.add((p.parts[3], p.parts[5]))
    return vues


def effacable(parties, changements, corbeille, rangement):
    """Ce qu'une page peut effacer : pas une racine, ni le dossier d'un jeu, ni une campagne entière, sauf
    mise à la corbeille (donnees/JEU/ID) ou rangée dans son jeu (donnees/ID, ancienne organisation).
    actif.json (la campagne en cours) s'efface avec sa campagne."""
    if len(parties) >= 4:
        return True
    if len(parties) == 3:
        return (parties[0], parties[2]) in corbeille
    if len(parties) == 2:
        return parties[1] == "actif.json" or (parties[0], parties[1]) in rangement
    return False


def appliquer(changements):
    """Recopie les changements du navigateur. Le reste de l'espace (copies d'outils, images
    intermédiaires) n'existe que dans le navigateur. notes.md appartient au joueur : jamais écrasé."""
    if not isinstance(changements, dict):
        raise Refus(400, "Changements attendus : {removed, upserts}.")
    ecrits, ignores = 0, 0
    corbeille, rangement = vers_corbeille(changements), rangees(changements)
    with VERROU:
        for chemin in changements.get("removed") or []:
            cible = _local(chemin)
            if not cible or not effacable(cible[1], changements, corbeille, rangement) or cible[1][-1] == "notes.md":
                ignores += 1
                continue
            if cible[0].is_dir():
                shutil.rmtree(cible[0])
            elif cible[0].exists():
                cible[0].unlink()
            ecrits += 1
        for entree in changements.get("upserts") or []:
            cible = _local(entree.get("path", ""))
            # notes.md du joueur (donnees/JEU/ID/notes.md) : la page du site l'écrit, jamais le meneur.
            if not cible or (cible[1][-1] == "notes.md" and len(cible[1]) == 4 and cible[1][0] == "donnees"):
                ignores += 1
                continue
            if entree.get("is_dir"):
                cible[0].mkdir(parents=True, exist_ok=True)
            else:
                cible[0].parent.mkdir(parents=True, exist_ok=True)
                cible[0].write_bytes(base64.b64decode(entree.get("data") or ""))
            ecrits += 1
    return {"ok": True, "ecrits": ecrits, "ignores": ignores}


# ---------- Conversations gardées avec une campagne, lues par un administrateur ----------
CONVERSATION_MAX = 64_000_000  # octets une fois décompressée : le fichier vient du navigateur du joueur
TITRE = re.compile(r"^#{1,3}\s", re.M)


def _visibles(messages):
    """Ce que le joueur a lu : ses messages et les réponses de Hemji. Ni ses commandes et leurs sorties, ni les
    rappels, ni les notes qu'il écrit en travaillant (« En coulisses ») : tout cela contient les secrets du MJ.
    Mêmes règles que montrer() dans site/agent.js."""
    sortie, note = [], ""
    for m in messages:
        texte = m.get("content")
        texte = texte.strip() if isinstance(texte, str) else ""
        if m.get("role") == "user":
            note = ""
            if texte:
                sortie.append({"de": "joueur", "texte": texte})
        elif m.get("role") == "assistant":
            # Un titre de chapitre ouvre le récit, même écrit avant un dernier appel d'outil.
            if m.get("tool_calls") and not TITRE.search(texte):
                note = texte or note
            elif texte or note:
                # Réponse finale vide : le récit était dans la dernière note.
                sortie.append({"de": "hemji", "texte": texte or note})
                note = ""
    return sortie


@lru_cache(maxsize=32)
def _conversation(chemin, _date):
    """{fin, messages} d'une archive écrite par site/agent.js (JSON, gzip, base64), ou None si elle est illisible."""
    try:
        d = zlib.decompressobj(31)
        texte = d.decompress(base64.b64decode(Path(chemin).read_bytes()), CONVERSATION_MAX)
        if not d.eof:
            return None
        a = json.loads(texte)
        return {"fin": a.get("fin"), "messages": _visibles(a["messages"])}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, zlib.error):
        return None


def conversations(c, session=None):
    """Les conversations d'une campagne, la plus récente d'abord, sans leurs messages ; ou une seule, avec."""
    c.jeu  # jeu fermé à ce compte : refusé, comme le reste de la campagne
    lues, illisibles = [], 0
    for f in (c.secrets / ".conversations").glob("*.b64"):
        if not re.fullmatch(r"[0-9]+", f.stem) or session not in (None, f.stem):
            continue
        a = _conversation(str(f), f.stat().st_mtime_ns)
        if a is None:
            illisibles += 1
            continue
        fin = a["fin"] if isinstance(a["fin"], (int, float)) else int(f.stem)
        lues.append({"id": f.stem, "fin": fin, "messages": a["messages"]})
    if session is not None:
        if not lues:
            raise Refus(404, "Conversation inconnue ou illisible.")
        return lues[0]
    lues.sort(key=lambda a: a["fin"], reverse=True)
    return {"illisibles": illisibles, "conversations": [
        {"id": a["id"], "fin": a["fin"], "nombre": len(a["messages"]),
         "debut": next((m["texte"][:160] for m in a["messages"] if m["de"] == "joueur"), "")} for a in lues]}


# ---------- Commandes du shell qui passent par le serveur ----------
def _image(args, _stdin):
    import images
    p = argparse.ArgumentParser(prog="image", exit_on_error=False)
    p.add_argument("--jeu", required=True)
    p.add_argument("--style", required=True, choices=["portrait", "lieu", "carte"])
    p.add_argument("--description", required=True)
    p.add_argument("--selon", action="append", default=[])
    a = p.parse_args(args)
    _extension, octets = images.generer(Jeu(verifier_id(a.jeu)), f"style_{a.style}", a.description, a.selon)
    return octets, b"", 0


def _wiki(args, _stdin):
    if len(args) < 2 or args[0] != "--jeu":
        raise Erreur("Usage : wiki --jeu JEU ARGUMENTS… (ceux de jeux/JEU/wiki.py)")
    script = Jeu(args[1]).dossier / "wiki.py"
    if not script.is_file():
        raise Erreur(f"Pas de wiki pour le jeu {args[1]}.")
    r = subprocess.run([sys.executable, str(script), *args[2:]], capture_output=True, timeout=90,
                       cwd=RACINE, stdin=subprocess.DEVNULL)
    return r.stdout, r.stderr, r.returncode


COMMANDES = {
    "image": (_image, "Génère une image dans le style du jeu et l'écrit sur la sortie : "
                      "image --jeu JEU --style portrait|lieu|carte --description \"…\" "
                      "[--selon \"peuple du personnage\", exigé pour les portraits de certains jeux] > fichier"),
    "wiki": (_wiki, "Consulte le wiki d'un jeu : wiki --jeu JEU ARGUMENTS (ceux de jeux/JEU/wiki.py)"),
}


def liste_commandes():
    return [{"name": n, "description": d, "stdin": False} for n, (_f, d) in COMMANDES.items()]


def lancer_commande(nom, corps):
    if nom not in COMMANDES:
        raise Refus(404, f"Commande inconnue : {nom}.")
    args = corps.get("args")
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise Refus(400, "args : liste de textes attendue.")
    try:
        sortie, erreur, code = COMMANDES[nom][0](args, corps.get("stdin"))
    except (Erreur, argparse.ArgumentError, subprocess.TimeoutExpired) as e:
        sortie, erreur, code = b"", f"{nom} : {e}\n".encode(), 1
    except SystemExit:  # argparse affiche déjà l'usage
        sortie, erreur, code = b"", f"{nom} : arguments incorrects ({shlex.join(args)})\n".encode(), 2
    return {"stdout": base64.b64encode(sortie).decode(), "stderr": base64.b64encode(erreur).decode(),
            "exit_code": code}


# ---------- Modèle de langage ----------
def _config():
    """L'IA du compte connecté s'il en a réglé une (avec sa clé à lui), sinon celle du serveur."""
    import comptes
    r = comptes.reglages()
    if r.get("ia_url"):
        url, cle, modeles = r["ia_url"].rstrip("/"), r.get("ia_cle", ""), r.get("ia_modeles", "")
        try:
            comptes.verifier_adresse(url)
        except comptes.Refus as e:
            raise Refus(e.code, f"IA du compte : {e}")
    elif comptes.ia_personnelle():
        url, cle = os.environ.get("HEMJI_IA_URL", "").rstrip("/"), r.get("ia_cle", "")
        modeles = r.get("ia_modeles") or os.environ.get("HEMJI_IA_MODELES", "")
        if not url or not cle:
            raise Refus(503, "Pour jouer, ajoute ta clé d'IA : bouton à ton nom, en haut à droite, puis "
                             "« Intelligence artificielle ».")
    else:
        url, cle = os.environ.get("HEMJI_IA_URL", "").rstrip("/"), os.environ.get("HEMJI_IA_CLE", "")
        modeles = os.environ.get("HEMJI_IA_MODELES", "")
    if not url:
        raise Refus(503, "Aucune IA configurée : la régler dans « Mon compte », ou lancer le serveur "
                         "avec HEMJI_IA_URL et HEMJI_IA_CLE.")
    return url, cle, [m.strip() for m in modeles.split(",") if m.strip()]


def _modele_defaut():
    import comptes
    r = comptes.reglages()
    return r.get("ia_modele") if r.get("ia_url") or r.get("ia_modele") else os.environ.get("HEMJI_IA_MODELE")


# Pannes passagères : le site réessaie seul. Au-delà de 520, celles d'un relais comme Cloudflare.
PASSAGERES = {408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524, 529}


def _api(methode, chemin, corps=None, delai=300):
    url, cle, _ = _config()
    requete = urllib.request.Request(url + chemin, method=methode,
                                     data=None if corps is None else json.dumps(corps).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "application/json",
                                              **({"Authorization": f"Bearer {cle}"} if cle else {})})
    try:
        with ouvrir(requete, timeout=delai) as r:
            return json.loads(r.read())
    except ValueError:
        # Souvent une page web : l'adresse ne mène pas à l'API (il manque /v1, ou /api/v1).
        raise Refus(502, f"L'IA n'a pas répondu en JSON à {url}{chemin} : vérifier son adresse "
                         f"(celle de l'API, qui finit souvent par /v1 ou /api/v1).")
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            raise Refus(502, f"L'IA redirige vers une autre adresse (HTTP {e.code}) : régler directement la bonne.")
        texte = e.read().decode(errors="replace")
        try:
            message = json.loads(texte)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            # Un relais en panne répond par une page web : rien à y lire.
            message = str(e.reason) if texte.lstrip().startswith("<") or not texte.strip() else texte[:500]
        attente = e.headers.get("Retry-After") or ""
        raise Refus(502, f"L'IA a répondu HTTP {e.code} : {message}", reessayer=e.code in PASSAGERES,
                    **({"attente": int(attente)} if attente.isdigit() else {}))
    except (OSError, http.client.HTTPException) as e:
        raison = getattr(e, "reason", e)
        if isinstance(raison, TimeoutError):  # déjà des minutes d'attente : au joueur de décider
            raise Refus(502, "L'IA n'a pas répondu à temps.")
        raise Refus(502, f"IA injoignable : {raison}", reessayer=True)


def modeles():
    _url, _cle, permis = _config()
    try:
        ids = sorted(m["id"] for m in _api("GET", "/models", delai=30).get("data", []))
    except Refus:
        if not permis:
            raise
        ids = []
    if permis:
        ids = [m for m in permis if m in ids or not ids]
    defaut = _modele_defaut()
    return {"modeles": ids, "defaut": defaut if defaut in ids else (ids[0] if ids else None)}


CHAMPS_CHAT = {"model", "messages", "tools", "tool_choice", "max_tokens", "temperature"}


def discuter(corps):
    _url, _cle, permis = _config()
    if permis and corps.get("model") not in permis:
        raise Refus(400, "Modèle non permis.")
    envoi = {k: v for k, v in corps.items() if k in CHAMPS_CHAT}
    # DeepSeek réfléchit longuement avant chaque commande, et cette réflexion est perdue à l'étape suivante.
    # Réglage propre à ses modèles : une autre API pourrait refuser un champ inconnu.
    if corps.get("reflexion") is False and "deepseek" in str(corps.get("model")).lower():
        envoi["thinking"] = {"type": "disabled"}
    return _api("POST", "/chat/completions", envoi)
