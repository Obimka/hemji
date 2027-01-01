"""Jeux, campagnes, scénarios : chemins et lecture/écriture communs aux outils et au site.

jeux/JEU/                       règles, manifeste jeu.json et code propre au jeu (jeu.py)
donnees/actif.json              campagne en cours
donnees/JEU/CAMPAGNE/           ce que le joueur connaît, rangé par jeu
    campagne.json personnage.json notes.md pnj/ portraits/
    scenarios/SCENARIO/         scenario.json jets.jsonl chroniques/
secrets/JEU/CAMPAGNE/           réservé au MJ, même organisation

L'identifiant d'une campagne reste unique, tous jeux confondus. Une campagne de l'ancienne organisation
(donnees/CAMPAGNE/) est rangée dans son jeu la première fois qu'on la cherche (migrer).
"""
import argparse
import contextvars
import importlib.util
import json
import os
import random
import re
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timedelta
from functools import cached_property, lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def maintenant():
    """Date et heure locales du joueur, sans fuseau : celles des jets, du journal et des faits.

    Dans le navigateur (meneur intégré au site), Python ne connaît que l'heure UTC : la page lui donne son
    décalage en minutes dans HEMJI_DECALAGE_MINUTES."""
    return datetime.now() + _decalage()


def _decalage():
    minutes = os.environ.get("HEMJI_DECALAGE_MINUTES", "")
    return timedelta(minutes=int(minutes) if sys.platform == "wasi" and minutes.lstrip("-").isdigit() else 0)


def instant_reel(date):
    """L'inverse de maintenant() : une date enregistrée, comparable à celle d'un fichier (st_mtime)."""
    return (datetime.fromisoformat(date) - _decalage()).timestamp()


JEUX = Path(os.environ.get("JDR_JEUX", RACINE / "jeux"))
DONNEES = Path(os.environ.get("JDR_DONNEES", RACINE / "donnees"))
SECRETS = Path(os.environ.get("JDR_SECRETS", RACINE / "secrets"))
# Le site avec des comptes : chaque requête lit et écrit dans les dossiers de son compte.
_DOSSIERS = contextvars.ContextVar("hemji_dossiers", default=None)


def dossiers():
    """(donnees, secrets) de la partie en cours : ceux du compte connecté sur le site, sinon DONNEES et SECRETS."""
    return _DOSSIERS.get() or (DONNEES, SECRETS)


def utiliser_dossiers(donnees, secrets):
    """Pour la suite du fil d'exécution courant (une requête du site)."""
    _DOSSIERS.set((Path(donnees), Path(secrets)))


# Un administrateur regarde la partie d'un autre compte : rien ne doit s'écrire, même pas un rangement.
_LECTURE_SEULE = contextvars.ContextVar("hemji_lecture_seule", default=False)


def lecture_seule(oui):
    """Pour la suite du fil d'exécution courant (une requête du site)."""
    _LECTURE_SEULE.set(oui)


# (jeux réservés ouverts, jeux ordinaires fermés) au compte de la requête ; réservé : "reserve": true dans
# jeu.json. None : pas de compte, tout est ouvert (outils, site d'une seule personne).
_JEUX_OUVERTS = contextvars.ContextVar("hemji_jeux_ouverts", default=None)


def ouvrir_jeux(idents, fermes=()):
    """Pour la suite du fil d'exécution courant : les jeux réservés permis et les autres jeux fermés, ou None
    pour ne rien restreindre."""
    _JEUX_OUVERTS.set(None if idents is None else (frozenset(idents), frozenset(fermes)))


def jeu_permis(ident):
    if _JEUX_OUVERTS.get() is None:
        return True
    ouverts, fermes = _JEUX_OUVERTS.get()
    return ident in ouverts if (lire_json(JEUX / ident / "jeu.json") or {}).get("reserve") else ident not in fermes


ID_VALIDE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
RESERVES = {"active", "actif", "pj"}
HASARD = random.SystemRandom()

# Sous Windows, une sortie redirigée (vers l'agent) n'est pas en UTF-8 par défaut.
for _flux in (sys.stdout, sys.stderr):
    if hasattr(_flux, "reconfigure") and (_flux.encoding or "").lower().replace("-", "") != "utf8":
        _flux.reconfigure(encoding="utf-8")


class Erreur(Exception):
    """Erreur à montrer telle quelle à l'utilisateur."""


# ---------- Fichiers ----------
def lire_json(chemin, defaut=None):
    chemin = Path(chemin)
    if not chemin.exists():
        return defaut
    return json.loads(chemin.read_text(encoding="utf-8"))


def ecrire_json(chemin, valeur):
    """Écriture atomique : le site ne lit jamais un fichier à moitié écrit."""
    ecrire_texte(chemin, json.dumps(valeur, ensure_ascii=False, indent=2) + "\n")


def ecrire_texte(chemin, texte):
    if _LECTURE_SEULE.get():
        raise Erreur("Partie d'un autre compte : lecture seule.")
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=chemin.parent, prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(texte)
    os.chmod(tmp, 0o644)
    # Sous Windows, remplacer un fichier que le site lit au même instant échoue : on réessaie.
    for essai in range(20):
        try:
            os.replace(tmp, chemin)
            return
        except PermissionError:
            if essai == 19:
                os.unlink(tmp)
                raise
            time.sleep(0.05)


def _dossier_campagne(ident):
    """donnees/JEU/ident, ou None. Une campagne encore rangée à l'ancienne y est déplacée d'abord."""
    donnees, _ = dossiers()
    if (donnees / ident / "campagne.json").is_file():
        migrer(ident)
    for f in donnees.glob(f"*/{ident}/campagne.json"):
        if not f.parent.parent.name.startswith("."):
            return f.parent
    return None


def migrer(ident):
    """Range donnees/ident et secrets/ident dans le dossier de leur jeu : donnees/JEU/ident, secrets/JEU/ident."""
    if _LECTURE_SEULE.get():
        return  # elle se rangera quand son joueur ouvrira le site
    donnees, secrets = dossiers()
    jeu = verifier_id((lire_json(donnees / ident / "campagne.json") or {}).get("jeu") or "")
    for racine in (donnees, secrets):
        ancien = racine / ident
        if not ancien.is_dir():
            continue
        cible = racine / jeu / ident
        if cible.exists():
            raise Erreur(f"Impossible de ranger {ancien} : {cible} existe déjà.")
        if ident == jeu:
            # La campagne porte le nom de son jeu : son dossier devient celui du jeu. Ses fichiers passent par
            # un dossier d'attente, sans emporter les campagnes déjà rangées dans ce jeu.
            rangees = {f.parent.name for f in (donnees / jeu).glob("*/campagne.json")}
            attente = racine / f".migration-{ident}"
            attente.mkdir()
            for f in list(ancien.iterdir()):
                if f.name not in rangees:
                    f.rename(attente / f.name)
            ancien = attente
        cible.parent.mkdir(parents=True, exist_ok=True)
        ancien.rename(cible)


def verifier_id(ident):
    if not ID_VALIDE.fullmatch(ident):
        raise Erreur(f"Identifiant incorrect : {ident!r} (minuscules sans accent, chiffres et tirets).")
    return ident


# ---------- Dés : briques communes à tous les jeux ----------
def de(faces):
    return HASARD.randint(1, faces)


def score(texte):
    """« 7 » ou « Dextérité:7 » -> (nom, valeur)."""
    nom, _, valeur = texte.rpartition(":")
    try:
        return nom.strip(), int(valeur)
    except ValueError:
        raise argparse.ArgumentTypeError("format attendu : 7 ou Dextérité:7")


def trouver_nom(noms, cherche):
    """Le nom d'une fiche désigné par le MJ : exact, sinon seul à commencer ainsi, sans accent ni majuscule."""
    def plat(t):
        return "".join(x for x in unicodedata.normalize("NFKD", t) if not unicodedata.combining(x)).lower().strip()
    exacts = [n for n in noms if plat(n) == plat(cherche)]
    proches = exacts or [n for n in noms if plat(cherche) and plat(n).startswith(plat(cherche))]
    if len(proches) != 1:
        raise Erreur(f"« {cherche} » : {'plusieurs réponses' if proches else 'absent de la fiche'}. "
                     f"Donner sa valeur ({cherche}:N) ou choisir parmi : {', '.join(proches or noms)}.")
    return proches[0]


def positif(texte):
    n = int(texte)
    if not 0 <= n <= 100:
        raise argparse.ArgumentTypeError("nombre attendu entre 0 et 100")
    return n


# ---------- Jeu ----------
class Jeu:
    def __init__(self, ident):
        self.id = verifier_id(ident)
        self.dossier = JEUX / ident
        # Un jeu réservé à d'autres comptes est inconnu pour celui-ci.
        if not (self.dossier / "jeu.json").is_file() or not jeu_permis(ident):
            raise Erreur(f"Jeu inconnu : {ident}. Jeux installés : {', '.join(liste_jeux()) or 'aucun'}.")

    @cached_property
    def manifeste(self):
        return lire_json(self.dossier / "jeu.json")

    @cached_property
    def modeles(self):
        """Fiches types des adversaires et des PNJ courants, facultatives : voir jeux/LISEZMOI.md."""
        return lire_json(self.dossier / "modeles.json", {})

    @cached_property
    def module(self):
        """Code propre au jeu, facultatif : voir jeux/LISEZMOI.md."""
        chemin = self.dossier / "jeu.py"
        return charger_module(chemin) if chemin.is_file() else None

    def appeler(self, fonction, *args, defaut=None):
        f = getattr(self.module, fonction, None)
        return f(*args) if f else defaut


@lru_cache
def charger_module(chemin):
    spec = importlib.util.spec_from_file_location("jeu_" + chemin.parent.name.replace("-", "_"), chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def liste_jeux():
    return sorted(c.parent.name for c in JEUX.glob("*/jeu.json") if jeu_permis(c.parent.name))


# ---------- Campagne ----------
# Ce qui arrive quand ça tourne mal. Ne change ni les dés ni les règles, ni ce que le joueur doit savoir.
CLEMENCES = {
    "clément": "Une défaite coûte du temps, un objet, une dette, une humiliation ; rarement plus. Un adversaire préfère capturer, dépouiller ou "
               "s'en aller. De l'aide plausible se trouve sans trop chercher. Le PJ ne meurt que d'un risque extrême, pris en connaissance de cause.",
    "équilibré": "Une défaite a la suite que l'adversaire et le lieu rendent logique : fuite, capture, perte, blessure qui dure. On n'achève un "
                 "personnage à terre que pour une bonne raison, qui se voyait déjà. L'aide vient de ce qui est déjà là. Le PJ peut mourir d'un danger annoncé.",
    "rude": "Les conséquences tombent en entier et durent. Un adversaire féroce ou qui veut sa mort va au bout. Aucun secours de hasard : seulement ce que "
            "le PJ a prévu, ou qui il a près de lui. Le PJ peut mourir de tout danger qu'il pouvait percevoir.",
}
# Vaut pour les trois niveaux : la rudesse n'est pas de l'acharnement.
SANS_SADISME = ("À tous les niveaux : un danger se voit venir, et laisse au moins une issue. La peine est à la mesure de l'erreur ou du risque pris. Jamais d'échec "
                "sur échec pour enfoncer un PJ déjà à la peine : après un coup dur, laisse-lui un répit et une prise. Ne cherche ni à le punir ni à le sauver.")


def clemence(campagne, jeu):
    """(niveau, précision du jeu) : choisi pour la campagne, sinon celui du jeu, sinon « équilibré »."""
    propre = jeu.manifeste.get("clemence") or {}
    voulu = (campagne.get("cadre") or {}).get("clemence")
    return next(n for n in (voulu, propre.get("defaut"), "équilibré") if n in CLEMENCES), propre.get("note", "")


class Campagne:
    def __init__(self, ident):
        if ident == "active":
            ident = id_active()
            if not ident:
                raise Erreur("Aucune campagne en cours. Voir : python3 outils/partie.py")
        self.id = verifier_id(ident)
        dossier = _dossier_campagne(ident)
        if dossier is None:
            raise Erreur(f"Campagne inconnue : {ident}.")
        donnees, secrets = dossiers()
        self.donnees = dossier
        self.secrets = secrets / dossier.parent.name / ident
        self.fichier = self.donnees / "campagne.json"

    def lire(self):
        return lire_json(self.fichier)

    @cached_property
    def jeu(self):
        return Jeu(self.lire()["jeu"])

    def scenario(self, ident="actif"):
        """Dossier d'un scénario existant, côté joueur."""
        if ident == "actif":
            ident = self.lire().get("scenario")
            if not ident:
                raise Erreur("Aucun scénario en cours dans cette campagne.")
        dossier = self.donnees / "scenarios" / verifier_id(ident)
        if not (dossier / "scenario.json").is_file():
            raise Erreur(f"Scénario inconnu : {ident}.")
        return dossier

    def scenarios(self):
        return sorted(((lire_json(c), c.parent) for c in (self.donnees / "scenarios").glob("*/scenario.json")),
                      key=lambda x: (x[0].get("numero", 0), x[1].name))

    def fiche_connue(self, qui):
        """Chemin de la fiche côté joueur, sans jamais regarder dans secrets/."""
        if qui == "pj":
            return self.donnees / "personnage.json"
        return self.donnees / "pnj" / f"{verifier_id(qui)}.json"

    def charger_fiche(self, qui):
        """Fiche du PJ, d'un PNJ connu ou, à défaut, d'un PNJ encore secret. Réservé au MJ."""
        for chemin in (self.fiche_connue(qui), self.secrets / "pnj" / f"{qui}.json"):
            f = lire_json(chemin)
            if f is not None:
                return chemin, f
        raise Erreur(f"Fiche introuvable : {qui}.")


def id_active():
    return (lire_json(dossiers()[0] / "actif.json") or {}).get("campagne")


def liste_campagnes():
    donnees = dossiers()[0]
    for ancienne in donnees.glob("*/campagne.json"):
        migrer(ancienne.parent.name)
    return sorted(c.parent.name for c in donnees.glob("*/*/campagne.json") if not c.parent.parent.name.startswith("."))


def jeu_courant():
    """Jeu de la campagne en cours, ou le seul jeu installé."""
    if id_active():
        return Campagne("active").jeu
    jeux = liste_jeux()
    if len(jeux) == 1:
        return Jeu(jeux[0])
    raise Erreur("Aucune campagne en cours : impossible de savoir quel jeu utiliser.")
