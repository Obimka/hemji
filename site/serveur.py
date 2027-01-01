#!/usr/bin/env python3
"""Site de suivi des campagnes : python3 site/serveur.py [--port 8765] [--hote 0.0.0.0]

Sans compte, accessible seulement depuis cette machine. Avec des comptes (site/comptes.py), il faut se
connecter, chaque compte a ses parties, et --hote permet d'écouter au-delà (derrière un proxy https). La page ne lit et n'écrit que donnees/, jamais secrets/ ;
seul le meneur intégré (site/agent.js, côté serveur dans site/meneur.py) reçoit secrets/.
Son stockage Nextcloud passe par site/nuage.py (/api/nextcloud).

Sans serveur, la même API en ligne de commande (JSON du corps sur l'entrée standard) :
  python3 site/serveur.py --api PATCH /api/campagnes/active/scenarios/actif <<'FIN'

API (JSON, en-tête Content-Type: application/json obligatoire pour écrire).
C = identifiant de campagne ou « active », S = scénario ou « actif », QUI = pj ou un PNJ rencontré.
  GET   /api/etat                                campagnes et scénarios
  GET   /api/jeux                                jeux disponibles et leurs personnages prêts à jouer
  GET   /api/campagnes/C                         tout ce que le joueur connaît de la campagne
  PATCH /api/campagnes/C                         titre, resume, cadre {ton, eviter[], clemence}
  PATCH /api/campagnes/C/scenarios/S             titre, lieu, chapitre, scene, presents, objectifs, resume, precedemment
  PUT   /api/campagnes/C/documents/ID           {titre, texte, type, provenance} : document trouvé par le PJ
  POST  /api/campagnes/C/scenarios/S/journal     {"texte": "..."}
  PATCH /api/campagnes/C/fiches/QUI              fusionne des champs (null efface, une liste est remplacée)
  PUT   /api/campagnes/C/fiches/QUI              crée ou remplace la fiche entière
  POST  /api/campagnes/C/fiches/QUI/ajuster      {"jauge": -3, ...} selon les jauges du jeu
  GET   /api/campagnes/C/notes                   notes du joueur
  PUT   /api/campagnes/C/notes                   {"texte": "...", "version": "..."} (page « Mes notes »)
  POST  /api/campagnes/C/combat/deplacer         {"vers": "5,3" ou une pièce, "essai": true} : le joueur déplace son
                                                 pion à son tour ; avec essai, le trajet seul, sans rien écrire
  DELETE /api/campagnes/ID                       {"confirmation": "titre exact"} : à la corbeille (page seulement)
FIN
Comptes (s'il y en a) : GET /api/compte, POST /api/connexion {id, mot_de_passe}, POST /api/deconnexion,
  PATCH /api/compte/reglages, POST /api/compte/mot-de-passe {actuel, nouveau} ;
  administrateurs : GET et POST /api/comptes {id, mot_de_passe, admin}, DELETE /api/comptes/ID,
  PATCH /api/comptes/ID {"jeux": {"JEU": true ou false}} : jeux visibles par ce compte ;
  GET /api/comptes/ID/etat et /api/comptes/ID/campagnes/C : les parties de ce compte, telles que son joueur les voit,
  en lecture seule (page /joueurs/ID/, images /joueurs/ID/campagnes/… et /joueurs/ID/jeux/…). Ni ses notes, ni les
  secrets du MJ. Ses conversations avec Hemji, sans les coulisses : …/campagnes/C/conversations, puis …/conversations/N
Créer ou clore une campagne ou un scénario : outils/partie.py. Combats, temps, lieux : combat.py, temps.py, lieu.py.
"""
import argparse
import contextvars
import hashlib
import json
import os
import re
import sys
import threading
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE = Path(__file__).resolve().parent
sys.path.insert(0, str(SITE.parent / "outils"))
from commun import (CLEMENCES, Campagne, Erreur, Jeu, dossiers, ecrire_json, ecrire_texte, id_active, jeu_permis, lire_json,  # noqa: E402
                    liste_campagnes, liste_jeux, maintenant, verifier_id)
from fiche import ajuster, controler, marquer_scenario, noter, valeurs  # noqa: E402
import combat  # noqa: E402
import memoire  # noqa: E402
import temps  # noqa: E402
from plan import lieu_nomme  # noqa: E402

FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/des.js": ("des.js", "text/javascript; charset=utf-8"),
            "/plan.js": ("plan.js", "text/javascript; charset=utf-8"),
            "/ville.js": ("ville.js", "text/javascript; charset=utf-8"),
            "/agent.js": ("agent.js", "text/javascript; charset=utf-8"),
            "/agent.css": ("agent.css", "text/css; charset=utf-8"),
            "/compte.js": ("compte.js", "text/javascript; charset=utf-8"),
            "/connexion.js": ("connexion.js", "text/javascript; charset=utf-8"),
            "/logo.svg": ("logo.svg", "image/svg+xml")}
# Avec des comptes, sans session : la page de connexion, et ce qu'il lui faut.
PUBLICS = {"/connexion.js", "/style.css", "/logo.svg"}
COMPTE = re.compile(r"/api/comptes/([a-z0-9-]+)")
# Les parties d'un autre compte, pour un administrateur : seulement ces adresses, et seulement en GET.
OBSERVER = re.compile(r"/(api/comptes|joueurs)/([a-z0-9-]+)(/.*)")
# Devant l'adresse des images de la partie affichée : "" pour la sienne, /joueurs/ID pour celle d'un autre.
_PREFIXE = contextvars.ContextVar("hemji_prefixe", default="")
VENDOR = SITE / "vendor" / "hardness"
TYPES_VENDOR = {".js": "text/javascript; charset=utf-8", ".wasm": "application/wasm", ".gz": "application/gzip"}
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
          ".svg": "image/svg+xml"}
PORTRAIT = re.compile(r"/campagnes/([a-z0-9-]+)/(portraits|lieux)/([a-z0-9-]+\.(?:jpg|jpeg|png|webp|svg))")
CARTE = re.compile(r"/jeux/([a-z0-9-]+)/carte")
PRETIRE = re.compile(r"/jeux/([a-z0-9-]+)/pretires/([a-z0-9-]+)/portrait")
CACHES = ("portrait_description", "image_description", "carte_description", "secret", "secrets")
JETS_AFFICHES = 40
TAILLE_MAX = 1_000_000
# Le meneur intégré envoie des portraits et toute sa conversation.
TAILLES = {"/api/espace": 64_000_000, "/api/nextcloud/espace": 64_000_000, "/api/ia/chat": 16_000_000}
TAILLE_CONNEXION = 10_000  # tout ce qu'une personne sans session peut faire lire au serveur
CHAMPS_CAMPAGNE = {"titre", "resume", "cadre"}
CHAMPS_SCENARIO = {"titre", "lieu", "chapitre", "scene", "presents", "objectifs", "resume", "precedemment"}
CHAMPS_DOCUMENT = {"titre", "texte", "type", "provenance"}
# Ce que la page doit savoir du jeu ; le reste du manifeste ne sert qu'aux outils.
CHAMPS_JEU = ("nom", "theme", "jauge_astre", "jauges", "noms", "fiche", "essentiel", "plan")
VERROU = threading.Lock()


class Refus(Exception):
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code, self.corps = code, {"erreur": message, **details}


def fusionner(cible, ajout):
    """Fusion JSON (RFC 7396) : objets fusionnés, null efface, le reste est remplacé."""
    if not isinstance(ajout, dict):
        return ajout
    sortie = dict(cible) if isinstance(cible, dict) else {}
    for k, v in ajout.items():
        if v is None:
            sortie.pop(k, None)
        else:
            sortie[k] = fusionner(sortie.get(k), v)
    return sortie


# ---------- Écriture ----------
def lire_notes(c):
    chemin = c.donnees / "notes.md"
    texte = chemin.read_text(encoding="utf-8") if chemin.exists() else ""
    return {"texte": texte, "version": hashlib.sha256(texte.encode()).hexdigest()[:16]}


def ecrire_notes(c, corps):
    texte = corps.get("texte")
    if not isinstance(texte, str):
        raise Refus(400, "Champ « texte » attendu.")
    actuelles = lire_notes(c)
    # Deux onglets ouverts : ne jamais écraser des notes que celui-ci n'a pas vues.
    if corps.get("version") != actuelles["version"]:
        raise Refus(409, "Les notes ont changé ailleurs.", **actuelles)
    ecrire_texte(c.donnees / "notes.md", texte)
    return lire_notes(c)


def refuser_inconnus(corps, permis):
    inconnus = set(corps) - permis
    if inconnus:
        raise Refus(400, f"Champs inconnus : {', '.join(sorted(inconnus))}. Permis : {', '.join(sorted(permis))}.")
    if "titre" in corps and not (isinstance(corps["titre"], str) and corps["titre"].strip()):
        raise Refus(400, "Le titre ne peut pas être vide.")


def ecrire_campagne(c, corps):
    refuser_inconnus(corps, CHAMPS_CAMPAGNE)
    d = fusionner(c.lire(), corps)
    cadre = d.get("cadre", {})
    if not isinstance(cadre, dict) or not isinstance(cadre.get("eviter", []), list):
        raise Refus(400, "Attendu : cadre {ton, eviter: [\"…\"]}.")
    if cadre.get("clemence") not in (None, *CLEMENCES):
        raise Refus(400, f"cadre.clemence : {', '.join(CLEMENCES)}.")
    ecrire_json(c.fichier, d)
    return {"ok": True}


def ecrire_scenario(c, ident, corps):
    refuser_inconnus(corps, CHAMPS_SCENARIO)
    fichier = c.scenario(ident) / "scenario.json"
    s = fusionner(lire_json(fichier), corps)
    if "lieu" in corps:
        s.pop("lieu_id", None)   # lieu écrit à la main : l'illustration ne correspond plus…
        if connu := lieu_nomme([c.donnees], s["lieu"]):   # … sauf si c'est un lieu que le joueur connaît
            s |= {"lieu_id": connu, "lieu": lire_json(c.donnees / "lieux" / f"{connu}.json")["nom"]}
    objectifs = s.get("objectifs", [])
    presents = s.get("presents", [])
    if not isinstance(presents, list) or not all(isinstance(x, str) for x in presents):
        raise Refus(400, "Attendu : presents [\"identifiant\", …], les PNJ dans la scène.")
    for qui in corps.get("presents") or []:
        # Un PNJ encore secret ne doit pas apparaître, même par son identifiant.
        if not c.fiche_connue(qui).is_file():
            raise Refus(400, f"PNJ inconnu du joueur : {qui}. Le révéler d'abord (fiche.py reveler).")
    if not isinstance(s.get("chapitre", {}), dict) or not isinstance(objectifs, list) \
            or not all(isinstance(o, dict) and o.get("texte") for o in objectifs):
        raise Refus(400, "Attendu : chapitre {numero, titre} et objectifs [{texte, etat}].")
    ecrire_json(fichier, s)
    return {"ok": True}


def ecrire_journal(c, ident, corps):
    texte = corps.get("texte")
    if not isinstance(texte, str) or not texte.strip():
        raise Refus(400, "Champ « texte » attendu.")
    noter(c, c.scenario(ident), texte.strip())
    return {"ok": True}


def ecrire_document(c, ident, corps):
    refuser_inconnus(corps, CHAMPS_DOCUMENT)
    for champ in ("titre", "texte"):
        if not isinstance(corps.get(champ), str) or not corps[champ].strip():
            raise Refus(400, f"Champ « {champ} » attendu.")
    if any(not isinstance(corps.get(k, ""), str) for k in ("type", "provenance")):
        raise Refus(400, "« type » et « provenance » sont des textes.")
    chemin = c.donnees / "documents" / f"{verifier_id(ident)}.json"
    ancien = lire_json(chemin) or {}
    # Trouvé une fois pour toutes : une correction garde le scénario et le moment d'origine.
    origine = {k: ancien[k] for k in ("scenario", "date", "moment") if k in ancien} or {
        "scenario": c.lire().get("scenario"), "date": maintenant().isoformat(timespec="seconds"),
        "moment": (temps.presenter(c) or {}).get("texte")}
    ecrire_json(chemin, {**corps, **origine})
    return {"ok": True}


def ecrire_fiche(methode, c, qui, corps):
    # fiche_connue ne regarde jamais dans secrets/, contrairement à charger_fiche.
    chemin = c.fiche_connue(qui)
    f = lire_json(chemin)
    if f is None and methode != "PUT":
        raise Refus(404, f"Aucune fiche « {qui} » connue du joueur.")
    if methode == "POST":
        if not corps:
            raise Refus(400, "Indiquer au moins une jauge.")
        for cle, delta in corps.items():
            ajuster(c.jeu, f, cle, delta)
    elif methode == "PATCH":
        f = fusionner(f, corps)
    else:
        nouvelle = f is None
        f = {**corps, "portrait": corps.get("portrait") or (f or {}).get("portrait")}
        if nouvelle and qui != "pj":
            marquer_scenario(c, f)
    if {"secret", "secrets"} & set(f):
        raise Refus(400, "Aucun secret dans une fiche visible du joueur.")
    if not isinstance(f.get("nom"), str) or not f["nom"].strip():
        raise Refus(400, "La fiche doit avoir un nom.")
    try:
        avertissements = controler(c.jeu, qui, f, c.donnees)
        jauges = valeurs(c.jeu, f)
    except (AttributeError, TypeError, KeyError):
        raise Refus(400, "Structure de fiche incorrecte : suivre un modèle de pretires/.")
    ecrire_json(chemin, f)
    return {"ok": True, "jauges": jauges, "avertissements": avertissements}


def deplacer_pion(c, corps):
    """Le joueur touche la carte du combat. Réservé à la page : le meneur passe par combat.py."""
    refuser_inconnus(corps, {"vers", "essai"})
    if not isinstance(corps.get("vers"), str) or not isinstance(corps.get("essai", False), bool):
        raise Refus(400, "Attendu : vers (une case « 5,3 » ou une pièce), essai (vrai ou faux).")
    return {"ok": True, **combat.Combat(c).deplacer_joueur(corps["vers"], corps.get("essai", False))}


CORBEILLE = ".corbeille"


def supprimer_campagne(c, corps):
    """Met la campagne à la corbeille : donnees/.corbeille/ID-DATE et secrets/.corbeille/ID-DATE.
    Pour la récupérer, remettre ces deux dossiers dans donnees/JEU/ et secrets/JEU/, sous le nom ID. Il faut recopier son titre :
    une demande vient du joueur, sur la page, jamais du meneur."""
    titre = c.lire().get("titre", "")
    if not isinstance(corps.get("confirmation"), str) or corps["confirmation"].strip() != titre.strip():
        raise Refus(400, "Pour confirmer, recopier exactement le titre de la campagne.")
    nom = f"{c.id}-{maintenant().strftime('%Y%m%d-%H%M%S')}"
    for racine, dossier in zip(dossiers(), (c.donnees, c.secrets)):
        if dossier.exists():
            bac = racine / CORBEILLE
            bac.mkdir(parents=True, exist_ok=True)
            dossier.rename(bac / nom)
            if not any(dossier.parent.iterdir()):  # le dossier du jeu, s'il n'a plus de campagne
                dossier.parent.rmdir()
    actif = dossiers()[0] / "actif.json"
    if id_active() == c.id:
        actif.unlink(missing_ok=True)
    return {"ok": True, "corbeille": f"{CORBEILLE}/{nom}"}


C = r"/api/campagnes/([^/]+)"
ROUTES = [
    ("DELETE", r"/api/campagnes/([a-z0-9-]+)", supprimer_campagne),
    ("PATCH", C, ecrire_campagne),
    ("PUT", C + "/notes", ecrire_notes),
    ("POST", C + "/combat/deplacer", deplacer_pion),
    ("PATCH", C + "/scenarios/([^/]+)", ecrire_scenario),
    ("POST", C + "/scenarios/([^/]+)/journal", ecrire_journal),
    ("PUT", C + "/documents/([^/]+)", ecrire_document),
    ("PATCH", C + "/fiches/([^/]+)", partial(ecrire_fiche, "PATCH")),
    ("PUT", C + "/fiches/([^/]+)", partial(ecrire_fiche, "PUT")),
    ("POST", C + "/fiches/([^/]+)/ajuster", partial(ecrire_fiche, "POST")),
]


def appeler(methode, chemin, corps=None):
    """L'API sans HTTP : (code, réponse). Sert au serveur et à --api."""
    try:
        if methode == "GET":
            if chemin == "/api/etat":
                return 200, etat()
            if chemin == "/api/jeux":
                return 200, jeux()
            m = re.fullmatch(C + "(/notes)?", chemin)
            if m:
                return 200, (lire_notes if m[2] else etat_campagne)(Campagne(m[1]))
            raise Refus(404, "Adresse inconnue. Voir l'en-tête de site/serveur.py.")
        if not isinstance(corps, dict):
            raise Refus(400, "Objet JSON attendu.")
        for methode_route, motif, fonction in ROUTES:
            m = re.fullmatch(motif, chemin)
            if m and methode == methode_route:
                with VERROU:
                    campagne, *suite = m.groups()
                    return 200, fonction(Campagne(campagne), *suite, corps)
        raise Refus(404, "Adresse ou méthode inconnue. Voir l'en-tête de site/serveur.py.")
    except Refus as e:
        return e.code, e.corps
    except Erreur as e:
        return (404 if methode == "GET" else 400), {"erreur": str(e)}
    except (OSError, ValueError, KeyError) as e:
        return 500, {"erreur": f"{'Lecture' if methode == 'GET' else 'Écriture'} impossible : {e}"}


def ligne_de_commande(methode, chemin):
    corps = None
    if methode != "GET":
        try:
            corps = json.loads(sys.stdin.read() or "{}")
        except ValueError as e:
            corps = e
    code, reponse = (400, {"erreur": f"JSON incorrect : {corps}"}) if isinstance(corps, ValueError) \
        else appeler(methode.upper(), urlsplit(chemin).path, corps)
    print(json.dumps(reponse, ensure_ascii=False, indent=1))
    if code != 200:
        print(f"HTTP {code}", file=sys.stderr)
    return 0 if code == 200 else 1


# ---------- Lecture ----------
def adresse_image(c, dossier, nom):
    image = c.donnees / dossier / (nom or "-")
    # La date dans l'adresse force le navigateur à recharger un portrait refait.
    return f"{_PREFIXE.get()}/campagnes/{c.id}/{dossier}/{image.name}?v={image.stat().st_mtime_ns}" if image.is_file() else None


def presenter(c, f):
    return {**{k: v for k, v in f.items() if k not in CACHES}, "portrait": adresse_image(c, "portraits", f.get("portrait")),
            "presentation": c.jeu.appeler("presentation", f, defaut={})}


def lire_jets(dossier):
    chemin = dossier / "jets.jsonl"
    if not chemin.exists():
        return []
    sortie = []
    lignes = chemin.read_text(encoding="utf-8").splitlines()
    for n, ligne in list(enumerate(lignes, 1))[-JETS_AFFICHES:]:
        try:
            j = json.loads(ligne)
        except ValueError:
            continue
        # Oppositions enregistrées avant que l'animation ne porte le gagnant.
        gagnant = (j.get("resultat") or {}).get("gagnant")
        if j.get("animation") and gagnant:
            j["animation"].setdefault("gagnant", gagnant)
        sortie.append({"n": n, **{k: j.get(k) for k in ("date", "qui", "raison", "texte", "animation")}})
    return sortie[::-1]


def etat():
    campagnes, erreurs = [], []
    for ident in liste_campagnes():
        try:
            c = Campagne(ident)
            if not jeu_permis(c.donnees.parent.name):
                continue  # jeu fermé à ce compte : ses campagnes reviennent s'il est rouvert
            d, pj = c.lire(), lire_json(c.fiche_connue("pj"))
            campagnes.append({
                "id": ident, "titre": d["titre"], "resume": d.get("resume"), "jeu": c.jeu.manifeste["nom"],
                "theme": c.jeu.manifeste.get("theme"),
                "scenarios": [{"id": x.name, **{k: s.get(k) for k in ("titre", "numero", "etat")}} for s, x in c.scenarios()],
                "personnage": pj and {"nom": pj.get("nom"), "portrait": adresse_image(c, "portraits", pj.get("portrait"))}})
        except Exception as e:  # une campagne abîmée ne doit pas cacher les autres
            erreurs.append(f"{ident} : {e}")
    return {"active": id_active(), "campagnes": campagnes, "erreurs": erreurs}


def presentation(manifeste, fiche):
    """« Elfe, Magicien, niveau 1 » : la ligne d'identité du manifeste (fiche.identite), comme sur la page du personnage."""
    def valeur(chemin):
        v = fiche
        for cle in chemin.split("."):
            v = v.get(cle) if isinstance(v, dict) else None
        return v

    lignes = []
    for modele in (manifeste.get("fiche") or {}).get("identite") or []:
        valeurs = {c: valeur(c) for c in re.findall(r"\{([\w.]+)\}", modele)}
        if all(v not in (None, "") for v in valeurs.values()):
            lignes.append(re.sub(r"\{([\w.]+)\}", lambda m: str(valeurs[m[1]]), modele))
    return ", ".join(lignes)


def jeux():
    """Les jeux et leurs personnages prêts à jouer, pour choisir avant de commencer."""
    sortie = []
    for ident in liste_jeux():
        j = Jeu(ident)
        pretires = []
        for d in sorted((j.dossier / "pretires").glob("*/personnage.json")):
            f = lire_json(d)
            portrait = d.parent / "portraits" / (f.get("portrait") or "-")
            pretires.append({"id": d.parent.name, "nom": f.get("nom"), "description": f.get("description"),
                             "identite": presentation(j.manifeste, f), "histoire": f.get("histoire"),
                             "portrait": f"/jeux/{ident}/pretires/{d.parent.name}/portrait" if portrait.is_file() else None})
        sortie.append({"id": ident, "nom": j.manifeste.get("nom", ident), "description": j.manifeste.get("description"),
                       "theme": j.manifeste.get("theme"), "pretires": pretires})
    return {"jeux": sortie}


def etat_campagne(c):
    erreurs = []

    def fiche(chemin):
        """Un fichier abîmé ne doit pas empêcher d'afficher les autres."""
        try:
            f = lire_json(chemin)
            return f and presenter(c, f)
        except Exception as e:
            erreurs.append(f"{chemin.name} : {e}")

    def lieu(chemin):
        d = lire_json(chemin)
        return {**{k: v for k, v in d.items() if k not in CACHES}, "id": chemin.stem,
                "image": adresse_image(c, "lieux", d.get("image")), "carte": adresse_image(c, "lieux", d.get("carte")),
                "plan": lire_json(chemin.with_suffix(".plan.json")), "ville": lire_json(chemin.with_suffix(".ville.json"))}

    def faits():
        """De secrets/, seulement ce que le personnage sait (voir memoire.faits_du_joueur)."""
        try:
            return memoire.faits_du_joueur(c)[0]
        except Exception:
            erreurs.append("Les faits connus sont illisibles.")   # sans détail : le fichier est au MJ
            return []

    d, manifeste = c.lire(), c.jeu.manifeste
    scenarios = [{**s, "id": x.name, "jets": lire_jets(x), "combat": lire_json(x / "combat.json"),
                  "chroniques": [{"id": m.stem, "texte": m.read_text(encoding="utf-8")}
                                 for m in sorted((x / "chroniques").glob("chapitre-*.md"))]}
                 for s, x in c.scenarios()]
    pnj = [{**f, "id": x.stem} for x in sorted((c.donnees / "pnj").glob("*.json")) if (f := fiche(x))]
    carte = manifeste.get("carte")
    return {"id": c.id, "titre": d["titre"], "resume": d.get("resume"), "scenario": d.get("scenario"),
            "jeu": {**{k: manifeste.get(k) for k in CHAMPS_JEU},
                    "carte": carte and {"titre": carte.get("titre", "Carte"), "adresse": f"{_PREFIXE.get()}/jeux/{c.jeu.id}/carte"}},
            "personnage": fiche(c.fiche_connue("pj")), "pnj": pnj, "scenarios": scenarios, "temps": temps.presenter(c),
            "faits": faits(),
            "documents": [{**{k: v for k, v in lire_json(x).items() if k not in CACHES}, "id": x.stem}
                          for x in sorted((c.donnees / "documents").glob("*.json"))],
            "lieux": [lieu(x) for x in sorted((c.donnees / "lieux").glob("*.json")) if x.name.count(".") == 1],
            "erreurs": erreurs}


class Serveur(ThreadingHTTPServer):
    request_queue_size = 128  # 5 par défaut : au-delà, les connexions simultanées attendent ou sont coupées


class Requete(BaseHTTPRequestHandler):
    timeout = 60  # secondes sans rien recevoir : une connexion laissée ouverte n'occupe pas un fil sans fin

    def hote_local(self):
        """Refuse les pages d'autres sites. Sans compte : aussi tout nom autre que cette machine (une page
        d'un autre site pourrait viser ce serveur par un faux nom de domaine). Avec HEMJI_DOMAINE : aussi
        tout autre nom que le sien (accès par l'adresse IP), sauf depuis la machine même (contrôle de santé)."""
        import comptes
        hote = self.headers.get("Host") or ""
        origine = self.headers.get("Origin")
        if comptes.actifs():
            domaine = os.environ.get("HEMJI_DOMAINE", "").strip().lower()
            nom = hote.rsplit(":", 1)[0].lower()
            if domaine and nom != domaine and not (nom in ("127.0.0.1", "localhost")
                                                   and self.client_address[0] == "127.0.0.1"):
                return False
            return origine in (None, f"http://{hote}", f"https://{hote}")
        return (hote.rsplit(":", 1)[0] in ("127.0.0.1", "localhost")
                and origine in (None, f"http://{hote}"))

    def identifier(self):
        """Le compte de la requête, d'après son cookie ; (avec_comptes, compte)."""
        import comptes
        self.jeton, self.cookie = None, None
        for morceau in (self.headers.get("Cookie") or "").split(";"):
            nom, _, valeur = morceau.strip().partition("=")
            if nom == comptes.COOKIE:
                self.jeton = valeur
        _PREFIXE.set("")
        avec = comptes.actifs()
        compte = comptes.session(self.jeton) if avec else None
        comptes.utiliser(compte)
        return avec, compte

    def adresse_client(self):
        """Derrière un proxy (HEMJI_PROXY=1), l'adresse qu'il a vue : la dernière de X-Forwarded-For."""
        transmises = self.headers.get("X-Forwarded-For") if os.environ.get("HEMJI_PROXY") == "1" else None
        return transmises.split(",")[-1].strip() if transmises else self.client_address[0]

    def poser_cookie(self, jeton, duree):
        import comptes
        securise = "https" in ((self.headers.get("X-Forwarded-Proto") or "") + (self.headers.get("Origin") or "")[:5])
        self.cookie = (f"{comptes.COOKIE}={jeton}; Path=/; HttpOnly; SameSite=Strict; Max-Age={duree}"
                       + ("; Secure" if securise else ""))

    def api_comptes(self, chemin, corps, compte):
        """Routes des comptes ; None si le chemin n'en est pas une."""
        import comptes
        methode = self.command
        if methode == "POST" and chemin == "/api/connexion":
            jeton, c = comptes.connexion(corps, self.adresse_client())
            self.poser_cookie(jeton, comptes.DUREE_SESSION)
            return comptes.public(c)
        if compte is None:
            raise comptes.Refus(401, "Connexion nécessaire.")
        if methode == "POST" and chemin == "/api/deconnexion":
            comptes.deconnexion(self.jeton)
            self.poser_cookie("", 0)
            return {"ok": True}
        if methode == "PATCH" and chemin == "/api/compte/reglages":
            return comptes.modifier_reglages(compte, corps)
        if methode == "POST" and chemin == "/api/compte/mot-de-passe":
            return comptes.changer_mot_de_passe(compte, corps, self.jeton)
        if chemin.startswith("/api/comptes"):
            if not compte.get("admin"):
                raise comptes.Refus(403, "Réservé aux administrateurs.")
            if OBSERVER.fullmatch(chemin):
                raise comptes.Refus(403, "Partie d'un autre compte : lecture seule.")
            if methode == "POST" and chemin == "/api/comptes":
                return comptes.creer(corps.get("id"), corps.get("mot_de_passe"), corps.get("admin") is True)
            m = COMPTE.fullmatch(chemin)
            if methode == "DELETE" and m:
                return comptes.supprimer(m[1], par=compte)
            if methode == "PATCH" and m:
                return comptes.regler_jeux(m[1], corps.get("jeux"))
        return None

    def vider(self, taille):
        """Lit sans le garder un petit corps refusé : fermer avant couperait la réponse."""
        while taille > 0 and (lu := len(self.rfile.read(min(taille, 65536)))):
            taille -= lu

    def json(self, code, valeur):
        self.envoyer(code, "application/json; charset=utf-8", json.dumps(valeur, ensure_ascii=False).encode())

    def ecrire(self):
        import comptes
        import meneur
        try:
            if not self.hote_local():
                raise Refus(403, "Accès refusé.")
            avec_comptes, compte = self.identifier()
            # Ce type oblige un navigateur à demander l'accord du serveur, qui ne le donne pas aux autres sites.
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                raise Refus(415, "En-tête Content-Type: application/json attendu.")
            chemin = unquote(urlsplit(self.path).path)
            taille = self.headers.get("Content-Length") or ""
            permis = TAILLES.get(chemin, TAILLE_MAX)
            if avec_comptes and compte is None:
                # Avant de lire quoi que ce soit : un inconnu ne remplit pas la mémoire du serveur.
                if chemin != "/api/connexion":
                    if taille.isdigit() and int(taille) <= TAILLE_MAX:
                        self.vider(int(taille))
                    raise Refus(401, "Connexion nécessaire.")
                permis = TAILLE_CONNEXION
            if not taille.isdigit() or int(taille) > permis:
                raise Refus(413, "Contenu absent ou trop volumineux.")
            try:
                corps = json.loads(self.rfile.read(int(taille)))
            except ValueError:
                raise Refus(400, "JSON incorrect.")
            if not isinstance(corps, dict):
                raise Refus(400, "Objet JSON attendu.")
            if avec_comptes:
                reponse = self.api_comptes(chemin, corps, compte)
                if reponse is not None:
                    return self.json(200, reponse)
            elif chemin in ("/api/connexion", "/api/deconnexion") or chemin.startswith("/api/compte"):
                raise Refus(404, "Ce site n'a pas de comptes (voir site/comptes.py).")
            if self.command == "POST" and chemin == "/api/espace":
                return self.json(200, meneur.appliquer(corps))
            if self.command == "POST" and chemin == "/api/nextcloud/espace":
                import nuage
                return self.json(200, nuage.appliquer(corps))
            if self.command == "POST" and chemin == "/api/ia/chat":
                return self.json(200, meneur.discuter(corps))
            if self.command == "POST" and chemin.startswith("/api/commandes/"):
                return self.json(200, meneur.lancer_commande(chemin.removeprefix("/api/commandes/"), corps))
            code, reponse = appeler(self.command, chemin, corps)
            if code >= 400:
                self.close_connection = True
            self.json(code, reponse)
        except Refus as e:
            self.close_connection = True
            self.json(e.code, e.corps)
        except (meneur.Refus, comptes.Refus) as e:
            self.json(e.code, {"erreur": str(e), **getattr(e, "details", {})})
        except (OSError, ValueError) as e:
            self.json(500, {"erreur": f"Écriture impossible : {e}"})

    do_POST = do_PUT = do_PATCH = do_DELETE = ecrire

    def do_GET(self):
        if not self.hote_local():
            return self.envoyer(403, "text/plain; charset=utf-8", "Accès refusé".encode())
        chemin = unquote(urlsplit(self.path).path)
        import comptes
        import meneur
        avec_comptes, compte = self.identifier()
        if chemin == "/api/compte":
            return self.json(200, {"comptes": avec_comptes, "connecte": compte is not None,
                                   **(comptes.public(compte) if compte else {})})
        if avec_comptes and compte is None:
            # Sans session : la page de connexion, les fichiers de hardness et les images des jeux.
            if chemin == "/":
                return self.envoyer(200, "text/html; charset=utf-8", (SITE / "connexion.html").read_bytes())
            if not (chemin in PUBLICS or chemin.startswith("/vendor/hardness/")
                    or PRETIRE.fullmatch(chemin) or CARTE.fullmatch(chemin)):
                return self.json(401, {"erreur": "Connexion nécessaire."})
        try:
            if chemin == "/api/comptes" and compte:
                if not compte.get("admin"):
                    return self.json(403, {"erreur": "Réservé aux administrateurs."})
                return self.json(200, {"comptes": comptes.liste(), "jeux": comptes.catalogue()})
            if compte and (m := OBSERVER.fullmatch(chemin)):
                return self.observer(*m.groups())
            if chemin == "/api/espace":
                return self.json(200, meneur.instantane())
            if chemin in ("/api/nextcloud", "/api/nextcloud/espace"):
                import nuage
                return self.json(200, nuage.etat() if chemin == "/api/nextcloud" else nuage.instantane())
            if chemin == "/api/espace/base.tar.gz":
                return self.envoyer(200, "application/gzip", meneur.archive_base())
            if chemin == "/api/commandes/":
                return self.json(200, meneur.liste_commandes())
            if chemin == "/api/ia/modeles":
                return self.json(200, meneur.modeles())
            if chemin in ("/api/etat", "/api/jeux") or re.fullmatch(C + "(/notes)?", chemin):
                return self.json(*appeler("GET", chemin))
            if chemin.startswith("/vendor/hardness/"):
                fichier = VENDOR / chemin.removeprefix("/vendor/hardness/")
                if fichier.parent == VENDOR and fichier.is_file():
                    # Fichiers d'une version précise de hardness : le navigateur les garde.
                    return self.envoyer(200, TYPES_VENDOR.get(fichier.suffix, "text/plain; charset=utf-8"),
                                        fichier.read_bytes(), cache="public, max-age=86400")
            if chemin in FICHIERS:
                nom, mime = FICHIERS[chemin]
                return self.envoyer(200, mime, (SITE / nom).read_bytes())
            if image := self.image(chemin):
                return self.envoyer(200, IMAGES[image.suffix], image.read_bytes())
        except Erreur as e:
            return self.json(404, {"erreur": str(e)})
        except (meneur.Refus, comptes.Refus) as e:
            return self.json(e.code, {"erreur": str(e)})
        except (OSError, ValueError, KeyError) as e:
            return self.json(500, {"erreur": f"Lecture impossible : {e}"})
        self.envoyer(404, "text/plain; charset=utf-8", "Page introuvable".encode())

    def observer(self, espace, ident, suite):
        """Les parties d'un autre compte, pour un administrateur. Liste fermée d'adresses : tout le reste est refusé,
        dont ses notes (/notes). Écrire est impossible : do_GET seul mène ici, et comptes.observer l'interdit."""
        import comptes
        comptes.observer(ident)
        if espace == "joueurs" and suite == "/":
            # La page habituelle sans le meneur : ni IA, ni partie gardée dans ce navigateur.
            page = (SITE / "index.html").read_text(encoding="utf-8")
            page = re.sub(r'<script[^>]*src="/agent\.js"></script>\n?', "", page)
            page = page.replace("<body>", f'<body class="sans-ia" data-joueur="{ident}">')
            return self.envoyer(200, "text/html; charset=utf-8", page.encode())
        if espace == "joueurs":
            image = self.image(suite) if PORTRAIT.fullmatch(suite) or CARTE.fullmatch(suite) else None
            if image:
                return self.envoyer(200, IMAGES[image.suffix], image.read_bytes())
        elif suite == "/etat" or re.fullmatch(r"/campagnes/[^/]+", suite):
            _PREFIXE.set(f"/joueurs/{ident}")
            return self.json(*appeler("GET", "/api" + suite))
        elif m := re.fullmatch(r"/campagnes/([^/]+)/conversations(?:/([0-9]+))?", suite):
            import meneur
            return self.json(200, meneur.conversations(Campagne(m[1]), m[2]))
        raise comptes.Refus(404, "Adresse inconnue.")

    def image(self, chemin):
        """Le fichier d'un portrait, d'un lieu ou d'une carte, ou None."""
        image = None
        if m := PORTRAIT.fullmatch(chemin):
            image = Campagne(m[1]).donnees / m[2] / m[3]
        elif m := PRETIRE.fullmatch(chemin):
            f = lire_json(Jeu(m[1]).dossier / "pretires" / verifier_id(m[2]) / "personnage.json") or {}
            image = Jeu(m[1]).dossier / "pretires" / m[2] / "portraits" / Path(f.get("portrait") or "-").name
        elif (m := CARTE.fullmatch(chemin)) and Jeu(m[1]).manifeste.get("carte"):
            image = Jeu(m[1]).dossier / Jeu(m[1]).manifeste["carte"]["fichier"]
        return image if image and image.is_file() and image.suffix in IMAGES else None

    def envoyer(self, code, mime, corps, cache="no-cache"):
        self.send_response(code)
        if getattr(self, "cookie", None):
            self.send_header("Set-Cookie", self.cookie)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        # wasm-unsafe-eval : le shell et Python du meneur intégré sont en WebAssembly.
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; "
                                                    "img-src 'self' data: blob:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--hote", default="127.0.0.1", help="adresse d'écoute ; autre que 127.0.0.1 : comptes obligatoires")
    p.add_argument("--api", nargs=2, metavar=("METHODE", "CHEMIN"), help="appeler l'API sans serveur")
    a = p.parse_args()
    if a.api:
        sys.exit(ligne_de_commande(*a.api))
    port = a.port
    import comptes
    if a.hote not in ("127.0.0.1", "localhost", "::1") and not comptes.actifs():
        raise SystemExit("Écouter au-delà de cette machine demande des comptes : "
                         "python3 site/comptes.py ajouter NOM --admin")
    try:
        serveur = Serveur((a.hote, port), Requete)
    except OSError as e:
        raise SystemExit(f"Port {port} indisponible ({e.strerror}). Essayer --port {port + 1}.")
    print(f"Site des campagnes : http://{'127.0.0.1' if a.hote == '0.0.0.0' else a.hote}:{port}"
          f"{'  (avec comptes)' if comptes.actifs() else ''}  (Ctrl+C pour arrêter)", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
