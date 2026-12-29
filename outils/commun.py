"""Jeux, campagnes, scénarios : chemins et lecture/écriture communs aux outils et au site.

jeux/JEU/                       règles, manifeste jeu.json et code propre au jeu (jeu.py)
donnees/actif.json              campagne en cours
donnees/CAMPAGNE/               ce que le joueur connaît
    campagne.json personnage.json notes.md pnj/ portraits/
    scenarios/SCENARIO/         scenario.json jets.jsonl chroniques/
secrets/CAMPAGNE/               réservé au MJ, même organisation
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
from datetime import datetime, timedelta
from functools import cached_property, lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def maintenant():
    """Date et heure locales du joueur, sans fuseau : celles des jets, du journal et des faits.

    Dans le navigateur (meneur intégré au site), Python ne connaît que l'heure UTC : la page lui donne son
    décalage en minutes dans HEMJI_DECALAGE_MINUTES."""
    d = datetime.now()
    decalage = os.environ.get("HEMJI_DECALAGE_MINUTES", "")
    if sys.platform == "wasi" and decalage.lstrip("-").isdigit():
        d += timedelta(minutes=int(decalage))
    return d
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
        if not (self.dossier / "jeu.json").is_file():
            raise Erreur(f"Jeu inconnu : {ident}. Jeux installés : {', '.join(liste_jeux()) or 'aucun'}.")

    @cached_property
    def manifeste(self):
        return lire_json(self.dossier / "jeu.json")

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
    return sorted(c.parent.name for c in JEUX.glob("*/jeu.json"))


# ---------- Campagne ----------
class Campagne:
    def __init__(self, ident):
        if ident == "active":
            ident = id_active()
            if not ident:
                raise Erreur("Aucune campagne en cours. Voir : python3 outils/partie.py")
        self.id = verifier_id(ident)
        donnees, secrets = dossiers()
        self.donnees, self.secrets = donnees / ident, secrets / ident
        self.fichier = self.donnees / "campagne.json"
        if not self.fichier.is_file():
            raise Erreur(f"Campagne inconnue : {ident}.")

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
    return sorted(c.parent.name for c in dossiers()[0].glob("*/campagne.json"))


def jeu_courant():
    """Jeu de la campagne en cours, ou le seul jeu installé."""
    if id_active():
        return Campagne("active").jeu
    jeux = liste_jeux()
    if len(jeux) == 1:
        return Jeu(jeux[0])
    raise Erreur("Aucune campagne en cours : impossible de savoir quel jeu utiliser.")
