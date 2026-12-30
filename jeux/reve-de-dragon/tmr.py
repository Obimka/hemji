#!/usr/bin/env python3
"""Carte des Terres Médianes du Rêve (haut-reve, p. 102-103) : 189 cases, de A1 à M15.

  tmr.py D13                  la case, ses voisines
  tmr.py J4 --vers D13        plus court chemin ; ajouter --sec pour éviter fleuve, lacs et marais
  tmr.py J4 --vers cité       la case de ce genre la plus proche
  tmr.py --genre sanctuaire   toutes les cases d'un genre

Les colonnes B, D, F, H, J et L sont décalées d'une demi-case vers le bas et n'ont que 14 cases.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "outils"))
from commun import Erreur  # noqa: E402

GENRES = {"C": "cité", "S": "sanctuaire", "P": "plaines", "O": "collines", "F": "forêt", "M": "monts", "D": "désert",
          "G": "gouffre", "N": "nécropole", "X": "désolation", "T": "pont", "A": "marais", "L": "lac", "~": "fleuve"}
HUMIDES = ("fleuve", "lac", "marais")
CARTE = {
    "A": "C Vide|D de Mieux|X de Demain|F de Falconax|P de Trilkh|N de Zniak|P de Parc|G de Shok|O de Korrex|S d'Olis|X d'Hier|P Sages|~|O de Stolis|C de Mielh",
    "B": "P d'Assorh|O de Dawell|P de Rubega|M Crâneurs|O de Tanegy|F de Bust|A Bluants|~|L de Lucre|M Salés|C de Brilz|~|G des Litiges|N de Gorlo",
    "C": "N de Kroak|A Glignants|~|T de Giolii|A Flouants|C Pavois|~|F Turmide|M Tuméfiés|A de Dom|T de Roï|L de Fricassa|D de Neige|F de Bissam|P de Toué",
    "D": "~|C de Frost|G d'Oki|L de Foam|~|~|P d'Affa|C d'Olak|T d'Orx|~|X de Partout|O d'Huaï|C Sordide|S Plat",
    "E": "M de Kanaï|P de Fiask|F d'Estoubh|P d'Orti|M Brûlants|S de Plaine|F de Glusks|P d'Iolise|~|G de Junk|L de Glinster|M Ajourés|P de Xnez|M de Quath|F des Furies",
    "F": "C Glauque|L de Misère|~|~|C de Panople|~|~|L des Chats|P de Foe|A Zultants|C de Noape|N de Throat|F des Cris|P Brisées",
    "G": "X de Jamais|A Nuisants|G de Sun|S Blanc|T d'Ik|A Glutants|C de Terwa|P Sans Joie|X de Sel|C de Sergal|~|P de Lufmil|P Calcaires|D de Sek|P des Soupirs",
    "H": "L d'Anticalme|O de Parta|F de Ganna|P de Psark|D de Krane|M Gurdes|G de Kapfa|F d'Ourf|O de Noirseul|P Noires|~|O de Tooth|X de Rien|P Blanches",
    "I": "P Grises|F Fade|M Grinçants|P de Xiax|X de Toujours|N de Xotar|P de Troo|~|~|L Wanito|T de Yalm|G Abîmeux|M Bigleux|C Destituée|M des Dragées",
    "J": "M Fainéants|D de Poly|C Venin|O d'Encre|A de Jab|L d'Iaupe|~|M Barask|A Gronchants|~|P de Miltiar|C Folle|G de Gromph|D de Sank",
    "K": "C d'Onkause|F Tamée|P de Dois|T de Fah|~|X de Poor|C de Kolix|D de Fumée|S Noir|P Jaunes|C Tonnerre|X d'Amour|F de Kluth|N d'Antinéar|O Pourpres",
    "L": "~|~|L Laineux|S Mauve|O Suaves|F Gueuse|G d'Épisophe|M Tavelés|O Cornues|D de Nicrop|O de Kol|P Venteuses|M Dormants|P de Jislith",
    "M": "C Jalouse|N de Logos|M de Vdah|G Grisant|C Rimarde|X de Presque|D de Lave|P Lavées|N de Zonar|F de Jajou|C Crapaud|O Révulsantes|P d'Anjou|X d'Après|C de Klana",
}
CASES = {f"{col}{i}": (GENRES[c[0]], c[2:]) for col, ligne in CARTE.items() for i, c in enumerate(ligne.split("|"), 1)}


def plat(t):
    return "".join(x for x in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(x)).strip()


def nommer(case):
    genre, nom = CASES[case]
    return f"{case} ({'Fleuve de l’Oubli' if genre == 'fleuve' else f'{genre} {nom}'})"


def lire_case(texte):
    case = texte.strip().upper()
    if case not in CASES:
        raise Erreur(f"Case inconnue : {texte}. De A1 à M15 ; 14 cases dans les colonnes B, D, F, H, J et L.")
    return case


def lire_genre(texte):
    """Le genre, au singulier ou au pluriel ; None si ce n'en est pas un."""
    return next((g for g in GENRES.values() if plat(texte).rstrip("s") == plat(g).rstrip("s")), None)


def voisines(case):
    """{direction: case}, dans le sens des aiguilles d'une montre."""
    col, n = ord(case[0]), int(case[1:])
    bas = (col - 65) % 2      # colonne décalée vers le bas
    v = {"haut": (0, -1), "haut droite": (1, bas - 1), "bas droite": (1, bas),
         "bas": (0, 1), "bas gauche": (-1, bas), "haut gauche": (-1, bas - 1)}
    v = {d: f"{chr(col + x)}{n + y}" for d, (x, y) in v.items()}
    return {d: c for d, c in v.items() if c in CASES}


def chemin(depart, but, sec=False):
    """Plus court chemin vers une case ou un genre, départ compris ; None si c'est impossible."""
    arrivee = (lambda c: c == but) if but in CASES else (lambda c: CASES[c][0] == but and c != depart)
    vus, file = {depart: None}, [depart]
    for c in file:
        if arrivee(c):
            trace = [c]
            while vus[trace[0]]:
                trace.insert(0, vus[trace[0]])
            return trace
        for v in voisines(c).values():
            if v not in vus and not (sec and CASES[v][0] in HUMIDES and not arrivee(v)):
                vus[v] = c
                file.append(v)
    return None


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case", nargs="?")
    p.add_argument("--vers", help="une case ou un genre de terre")
    p.add_argument("--sec", action="store_true", help="éviter les cases humides")
    p.add_argument("--genre")
    a = p.parse_args()
    if a.genre:
        genre = lire_genre(a.genre)
        if not genre:
            raise Erreur(f"Genre inconnu : {a.genre}. Genres : {', '.join(GENRES.values())}.")
        print(", ".join(nommer(c) for c in CASES if CASES[c][0] == genre))
        return
    if not a.case:
        raise Erreur("Donner une case, comme D13, ou --genre.")
    case = lire_case(a.case)
    if a.vers:
        but = lire_genre(a.vers) or lire_case(re.sub(r"\s", "", a.vers))
        trace = chemin(case, but, a.sec)
        if not trace:
            raise Erreur("Aucun chemin sans case humide : retirer --sec.")
        humides = sum(CASES[c][0] in HUMIDES for c in trace[1:])
        print(f"{len(trace) - 1} case(s), autant de points de fatigue et de jets de rencontre ; {humides} case(s) humide(s) à maîtriser (-7).")
        print("\n".join(nommer(c) for c in trace))
        return
    print(nommer(case) + (" : case humide, à maîtriser (-7)" if CASES[case][0] in HUMIDES else ""))
    for d, c in voisines(case).items():
        print(f"  {d} : {nommer(c)}")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
