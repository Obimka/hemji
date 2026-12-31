#!/usr/bin/env python3
"""Tire au sort le peuple et le sexe des gens d'une scène : un Humain sur deux, les autres peuples pour le reste.

  peuples.py --marche Aigle --nombre 4

Sur 1D20 : 1 à 10, un Humain ; 11 à 15, le peuple né dans cette Marche ; 16 à 19, un autre peuple ; 20, un Extérieur.
C'est un choix de cette table : le site compte plus de deux Humains sur trois habitants. Rien n'est écrit au journal des jets.
"""
import argparse
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
from commun import Erreur, de, positif, trouver_nom  # noqa: E402

PEUPLES = {"Rat": "Homme-Rat", "Chat": "Homme-Chat", "Loup": "Homme-Loup", "Iguane": "Homme-Cornu", "Aigle": "Homme-Oiseau",
           "Brume": "Homme-Brumeux", "Dragon": "Homme-Dragon"}


def tirer(marche):
    """(peuple, peuple copié par un Extérieur ou None)"""
    d, natif = de(20), PEUPLES[marche]
    if d <= 10:
        return "Humain", None
    if d <= 15:
        return natif, None
    if d <= 19:
        return [p for p in PEUPLES.values() if p != natif][de(6) - 1], None
    return "Extérieur", list(PEUPLES.values())[(de(8) - 1) % 7]


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--marche", required=True, help=", ".join(PEUPLES))
    p.add_argument("--nombre", type=positif, default=1)
    a = p.parse_args()
    marche = trouver_nom(list(PEUPLES), a.marche)
    for i in range(a.nombre):
        peuple, copie = tirer(marche)
        champs = f"race={peuple}" + (f" race_copiee={copie}" if copie else "")
        print(f"{i + 1}. {peuple}{f' (copie d’un {copie}, pierre au front)' if copie else ''}, {'femme' if de(2) == 1 else 'homme'} : --avec {champs}")


if __name__ == "__main__":
    try:
        principal()
    except Erreur as e:
        sys.exit(str(e))
