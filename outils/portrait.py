#!/usr/bin/env python3
"""Crée le portrait d'un personnage dans le style du jeu et l'attache à sa fiche.

  portrait.py pj "a scarred young knight, short dark hair, crimson cloak, rapier at the hip"
  portrait.py ID "..." --refaire      remplace un portrait existant

Décrire en anglais le physique, la tenue et l'attitude. Le style est ajouté automatiquement
(jeux/JEU/jeu.json, « style_portrait »), pour que tous les portraits d'un jeu se ressemblent.
Certains jeux y ajoutent d'eux-mêmes ce que dit la fiche, comme le peuple du personnage (« portrait_selon »).
La description part vers le générateur d'images : n'y mettre que de la fiction.
Sans générateur sur cet ordinateur, un portrait d'attente (initiales aux couleurs du jeu) est créé ;
il sera remplacé sans --refaire quand un générateur sera installé.
"""
import argparse
import sys

from commun import Campagne, Erreur
from images import SansGenerateur, apparence, attacher, generer, remplacant


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("qui")
    p.add_argument("description")
    p.add_argument("--refaire", action="store_true")
    a = p.parse_args()
    c = Campagne("active")

    def charger():
        chemin, fiche = c.charger_fiche(a.qui)
        return chemin, fiche, (c.donnees if chemin == c.fiche_connue(a.qui) else c.secrets) / "portraits"

    _, fiche, dossier = charger()
    actuel = fiche.get("portrait")
    attente = (actuel or "").endswith(".svg")
    if actuel and (dossier / actuel).exists() and not (a.refaire or attente):
        raise Erreur(f"{fiche['nom']} a déjà un portrait ({actuel}). Ajouter --refaire pour le changer.")
    selon = [fiche.get(champ) for champ in (c.jeu.manifeste.get("portrait_selon") or {}).get("champs", [])]
    apparence(c.jeu, selon)     # refuse tout de suite une fiche où il manque ce champ, même si l'image est déjà faite
    try:
        image = generer(c.jeu, "style_portrait", a.description, selon)
    except SansGenerateur:
        if attente and (dossier / actuel).exists():
            raise Erreur(f"{fiche['nom']} a déjà un portrait d'attente, et aucun générateur n'est installé.")
        image = remplacant(c.jeu, fiche["nom"])
        print("Pas de générateur d'images : portrait d'attente créé. Joue sans images, sans le redire au joueur.")
    chemin, fiche, dossier = charger()
    print(attacher(chemin, fiche, "portrait", dossier, a.qui, image, a.description))


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
