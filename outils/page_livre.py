#!/usr/bin/env python3
"""Convertit des pages des livres du jeu en images lisibles (utile pour les PDF scannés).

  page_livre.py 142 147              pages du livre principal, numéros imprimés
  page_livre.py --livre guide 95     un autre livre (jeux/JEU/jeu.json, « livres »)
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from commun import RACINE, Erreur, jeu_courant

CACHE = Path(tempfile.gettempdir()) / "pages-jdr"


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pages", type=int, nargs="+")
    p.add_argument("--livre")
    a = p.parse_args()
    jeu = jeu_courant()
    livres = jeu.manifeste.get("livres", {})
    nom = a.livre or next(iter(livres), None)
    if nom not in livres:
        raise Erreur(f"Livre inconnu. Livres de {jeu.manifeste['nom']} : {', '.join(livres) or 'aucun'}.")
    livre = livres[nom]
    CACHE.mkdir(exist_ok=True)
    for page in a.pages:
        n = page - livre.get("decalage", 0)
        if not 1 <= n <= livre["pages"]:
            raise Erreur(f"Page {page} hors du livre.")
        sortie = CACHE / f"{jeu.id}-{nom}-{page:03d}"
        if not sortie.with_suffix(".jpg").exists():
            subprocess.run(["pdftoppm", "-r", "110", "-gray", "-jpeg", "-singlefile", "-f", str(n), "-l", str(n),
                            str(RACINE / livre["pdf"]), str(sortie)], check=True)
        print(sortie.with_suffix(".jpg"))


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
