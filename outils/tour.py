#!/usr/bin/env python3
"""Enregistre ce qui vient d'être joué, en une commande : site, journal, temps, mémoire et notes du MJ.

  tour.py "Liane tient l'arc, le gobelin dort toujours."          la scène affichée (ce que le PJ perçoit)
          --journal "Liane a volé l'arc du dormeur."               événement marquant, montré au joueur (répétable)
          --fait "Liane a l'arc du gobelin" gobelin,arc            fait connu du PJ, lu par le joueur, et ses sujets (répétable)
          --fait-cache "Le coffre est piégé" coffre                fait ignoré du PJ (répétable)
          --objet "Le disque" "vinyle 30 cm, noir"                 nature d'un objet qui compte, à sa première apparition (répétable)
          --etat-objet "Le disque" "fendu en deux"                 ce qui arrive à un objet déjà décrit ; remplace son état (répétable)
          --note "Discrétion 17 contre 6. Il ne s'est pas réveillé."   notes du chapitre, réservées au MJ (répétable)
          --objectif "Trouver la clef" "en cours"                  ajoute un objectif ou change son état : en cours, atteint, perdu
          --chapitre 2 "Le gué"                                     ouvre ce chapitre sur le site, ou corrige son titre
          --lieu "Le ruisseau"                                      où l'on est, si le lieu n'a pas de fiche (sinon : lieu.py aller)
          --piece reserve                                          le PJ passe dans cette pièce du plan de la scène, qui s'affiche
          --presents tobie,anselme                                 PNJ dans la scène ; "" si le PJ est seul
          --temps 10min                                            temps écoulé (10min, 3h, 1j6h) ; inutile en combat
          --repos [8h]                                             part de ce temps passée à dormir ou se reposer (sans durée : tout)
          --faveur 2                                               points rendus 2 ou 3 fois plus vite, si le jeu le prévoit

Tout est facultatif, dans n'importe quel ordre. Montre les anciens faits proches des nouveaux, puis finit par le contrôle de memoire.py : traiter ce qu'il signale.
"""
import argparse
import re
import sys
from pathlib import Path

import combat
import memoire
import plan
import temps
from commun import Campagne, Erreur, lire_json
from fiche import noter

sys.path.append(str(Path(__file__).resolve().parent.parent / "site"))
ETATS = ("en cours", "atteint", "perdu")
REDDITION = re.compile(r"\b(se rend(ent)?|s'est rendue?|reddition|capitul\w+|(s')?enfui\w*|prend la fuite|prennent la fuite"
                       r"|(lâche|jette|dépose|laisse tomber) (son|sa|ses|les) (arme|épée|lame|lance|arc)s?)\b", re.I)
CHIFFRES = re.compile(r"\bd\d+\b|\d+ contre\b|\d+/\d+")   # jets et jauges : pour --note


def sujets(texte):
    return [x.strip() for x in texte.split(",") if x.strip()]


def enregistrer(c, scene=None, journal=(), faits=(), caches=(), notes=(), objectifs=(), presents=None, duree=None, objets=(), etats=(), lieu=None, chapitre=None, repos=None, faveur=1, piece=None):
    """Vérifie tout avant d'écrire : une erreur ne laisse pas un tour à moitié enregistré."""
    dossier = c.scenario()
    s = lire_json(dossier / "scenario.json")
    for texte, mots in [*faits, *caches]:
        if not texte.strip() or not sujets(mots):
            raise Erreur("Un fait demande un texte et au moins un sujet : --fait \"Texte\" sujet1,sujet2.")
    if not all(x.strip() for x in [*journal, *notes]):
        raise Erreur("Texte vide dans --journal ou --note.")
    noms = [memoire.cle_objet(nom) for nom, _ in objets]
    for i, (nom, description) in enumerate(objets):
        memoire.verifier_objet(c, nom, description)
        if noms[i] in noms[:i]:
            raise Erreur(f"Objet décrit deux fois : {nom}.")
    for nom, etat in etats:
        if not etat.strip() or not (memoire.cle_objet(nom) in noms or memoire.trouver_objet(c, nom)):
            raise Erreur(f"--etat-objet demande un état et un objet déjà décrit (--objet) : « {nom} ».")
    if piece:
        if lieu or not s.get("lieu_id"):
            raise Erreur("--piece demande un lieu qui a une fiche et un plan : lieu.py aller ID --piece PIECE.")
        pieces = [q["id"] for q in (lire_json(plan.chemins_plan(c, s["lieu_id"])[0]) or {}).get("pieces", [])]
        if piece not in pieces:
            raise Erreur(f"Pièce inconnue : {piece}. Pièces du plan : {', '.join(pieces) or 'aucune, le lieu n’a pas de plan'}.")
    corps = {}
    if scene:
        corps["scene"] = scene
    if lieu:
        corps["lieu"] = lieu
    if chapitre:
        if not chapitre[0].isdigit() or int(chapitre[0]) < 1 or not chapitre[1].strip():
            raise Erreur('--chapitre demande un numéro et un titre : --chapitre 2 "Le gué".')
        corps["chapitre"] = {"numero": int(chapitre[0]), "titre": chapitre[1].strip()}
    if presents is not None:
        corps["presents"] = sujets(presents)
    if objectifs:
        liste = [dict(o) for o in s.get("objectifs", [])]
        for texte, etat in objectifs:
            if etat not in ETATS:
                raise Erreur(f"État d'objectif attendu : {', '.join(ETATS)}. Reçu : « {etat} ».")
            connu = next((o for o in liste if memoire.simplifier(o["texte"]) == memoire.simplifier(texte)), None)
            if connu:
                connu["etat"] = etat
            else:
                liste.append({"texte": texte, "etat": etat})
        corps["objectifs"] = liste
    if duree:
        temps.exiger(c)
        temps.lire_repos(temps.duree(duree), repos)
    elif repos is not None or faveur != 1:
        raise Erreur("--repos et --faveur vont avec --temps.")
    if corps:
        import serveur   # l'API du site contrôle ce qu'on écrit
        code, reponse = serveur.appeler("PATCH", f"/api/campagnes/{c.id}/scenarios/actif", corps)
        if code != 200:
            raise Erreur(reponse["erreur"])
    if piece:
        plan.entrer(c, s["lieu_id"], piece)
    alertes = temps.avancer(c, duree, repos, faveur) if duree else []
    for texte in journal:
        noter(c, dossier, texte.strip())
    for liste, connu in ((faits, True), (caches, False)):
        for texte, mots in liste:
            memoire.ajouter_fait(c, texte, sujets(mots), connu)
    for nom, description in objets:
        memoire.decrire_objet(c, nom, description)
    for nom, etat in etats:
        memoire.changer_objet(c, nom, etat)
    if notes:
        fichier = memoire.notes_du_chapitre(c, dossier, s)
        fichier.parent.mkdir(parents=True, exist_ok=True)
        debut = "" if not fichier.exists() or fichier.read_text(encoding="utf-8").endswith("\n") else "\n"
        with fichier.open("a", encoding="utf-8") as f:
            f.write(debut + "".join(f"- {n.strip()}\n" for n in notes))
    return alertes


def rendus(c, texte):
    """Adversaires encore dans le combat alors que le texte parle d'une reddition ou d'une fuite."""
    if not REDDITION.search(texte):
        return []
    try:
        k = combat.Combat(c)
    except Erreur:
        return []
    return [x["id"] for x in k.d["combattants"] if x["camp"] == "ennemi" and not x["sorti"]]


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scene", nargs="?")
    p.add_argument("--journal", action="append", default=[])
    p.add_argument("--fait", nargs=2, action="append", default=[], metavar=("TEXTE", "SUJETS"))
    p.add_argument("--fait-cache", nargs=2, action="append", default=[], metavar=("TEXTE", "SUJETS"))
    p.add_argument("--objet", nargs=2, action="append", default=[], metavar=("NOM", "DESCRIPTION"))
    p.add_argument("--etat-objet", nargs=2, action="append", default=[], metavar=("NOM", "ETAT"))
    p.add_argument("--note", action="append", default=[])
    p.add_argument("--objectif", nargs=2, action="append", default=[], metavar=("TEXTE", "ETAT"))
    p.add_argument("--chapitre", nargs=2, metavar=("N", "TITRE"))
    p.add_argument("--connu", action="store_true", help=argparse.SUPPRESS)   # habitude de memoire.py : --fait est déjà connu du PJ
    p.add_argument("--lieu")
    p.add_argument("--piece")
    p.add_argument("--presents")
    p.add_argument("--temps")
    temps.options_repos(p)
    a = p.parse_args(argv)
    if not any(v is not None and v != [] for cle, v in vars(a).items() if cle not in ("connu", "faveur")):
        p.error("rien à enregistrer.")
    c = Campagne("active")
    dernier = max((f["n"] for f in memoire.lire_faits(c)), default=0)
    for m in enregistrer(c, a.scene, a.journal, a.fait, a.fait_cache, a.note, a.objectif, a.presents, a.temps, a.objet, a.etat_objet, a.lieu, a.chapitre, a.repos, a.faveur, a.piece):
        print(">>", m)
    print("Enregistré.", f"Il est maintenant : {temps.presenter(c)['texte']}." if a.temps else "")
    if any(CHIFFRES.search(x) for x in (a.scene or "", *a.journal, *(t for t, _ in a.fait))):
        print("- Des chiffres de règles sont affichés au joueur (scène, journal ou fait) : écrire ce que le PJ perçoit, et les chiffres dans --note.")
    if a.scene or a.journal or a.note:
        if debout := rendus(c, " ".join([a.scene or "", *a.journal, *a.note])):
            print(f"- Quelqu'un se rend ou s'enfuit ? Le combat le compte encore : combat.py sortir QUI (debout : {', '.join(debout)}).")
    if a.piece:
        print(plan.decrire(c, lire_json(c.scenario() / "scenario.json")["lieu_id"]))
    for x in memoire.a_comparer(c, dernier):
        print(x)
    # Un combat ouvert est normal en cours de partie.
    for x in memoire.controler(c):
        if not x.startswith("Combat encore ouvert"):
            print("-", x)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
