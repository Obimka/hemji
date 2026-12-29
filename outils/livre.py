#!/usr/bin/env python3
"""Cherche et lit dans le texte des livres du jeu (jeux/JEU/livres/LIVRE/PAGE.md). Réservé au MJ.

  livre.py "immunité feu"                    passages où ces mots se trouvent, dans tous les livres
  livre.py Scox --livre demons -n 3          trois passages au plus, dans un seul livre
  livre.py --page 47 --livre demons          une page entière, numéro imprimé
  livre.py --page 54-55 --livre demons       plusieurs pages
  livre.py                                   les livres disponibles

La recherche ignore les accents, les majuscules et les pluriels. Si aucune page n'a tous les mots, elle
donne celles qui en ont le plus. Les livres contiennent des scénarios : ne pas en révéler le contenu.
"""
import argparse
import math
import re
import sys
import unicodedata

from commun import Erreur, Jeu, jeu_courant

PASSAGE = 900  # caractères montrés d'un passage
PAGES_MAX = 6
# Intitulé en capitales suivi d'une barre : « ADHÉRENCE | physique | constant (1 PP par 10 minutes) | … »
POUVOIR = re.compile(r"[A-ZÀ-ÝŒ' :()«»-]{4,}\|")
VIDES = set("au aux avec ce ces dans de des du elle en est et il la le les leur mais ne ou par pas pour que qui sa se "
            "ses son sur un une".split())


def simplifier(texte):
    texte = texte.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'")
    return "".join(c for c in unicodedata.normalize("NFD", texte) if not unicodedata.combining(c))


def mots(recherche):
    trouves = re.findall(r"[a-z0-9]+", simplifier(recherche))
    utiles = [m for m in trouves if m not in VIDES and (len(m) > 1 or m.isdigit())] or trouves
    if not utiles:
        raise Erreur("Donner au moins un mot à chercher.")
    return list(dict.fromkeys(utiles))


def motif(mot):
    """Le mot au singulier ou au pluriel. À partir de quatre lettres, aussi ses dérivés : invoquer, invoquera."""
    racine = re.sub(r"[sx]$", "", mot) if len(mot) > 3 else mot
    return re.compile(r"(?<![a-z0-9])" + racine + (r"" if len(racine) > 3 else r"[sx]?(?![a-z0-9])"))


def livres(jeu):
    """{nom du livre: {numéro de page: fichier}}"""
    trouves = {}
    for f in sorted((jeu.dossier / "livres").glob("*/*.md")):
        if f.stem.isdigit():
            trouves.setdefault(f.parent.name, {})[int(f.stem)] = f
    if not trouves:
        raise Erreur(f"Pas de texte de livre pour {jeu.manifeste['nom']}.")
    return trouves


def choisir(tous, nom):
    if nom is None:
        return tous
    if nom not in tous:
        raise Erreur(f"Livre inconnu : {nom}. Livres : {', '.join(tous)}.")
    return {nom: tous[nom]}


def passages(texte):
    """[(titre de section, paragraphe)] ; un tableau compte pour un paragraphe. L'intitulé d'un pouvoir ou
    d'une table est joint au paragraphe qui le suit."""
    titre, attente, sortie = "", "", []
    for bloc in re.split(r"\n\s*\n", texte.strip()):
        if attente:
            bloc, attente = f"{attente}\n\n{bloc}", ""
        elif re.match(r"#+ ", bloc) and "\n" not in bloc:
            titre = bloc.lstrip("# ")
            continue
        elif "\n" not in bloc and (POUVOIR.match(bloc) or re.match(r"TABLE \d", bloc)):
            attente = bloc
            continue
        sortie.append((titre, bloc))
    if attente:
        sortie.append((titre, attente))
    return sortie or [(titre, titre)]


def chercher(pages, recherche, nombre):
    """Meilleurs passages, un par page : [(livre, page, titre, texte)], et s'ils contiennent tous les mots."""
    motifs = [motif(m) for m in mots(recherche)]
    lues = [(livre, page, f.read_text(encoding="utf-8")) for livre, p in pages.items() for page, f in p.items()]
    comptes = []
    for livre, page, texte in lues:
        simple = simplifier(texte)
        comptes.append([len(m.findall(simple)) for m in motifs])
    # Un mot rare renseigne plus qu'un mot présent partout.
    poids = [math.log(1 + len(lues) / (1 + sum(1 for c in comptes if c[i]))) for i in range(len(motifs))]
    most = max((sum(1 for n in c if n) for c in comptes), default=0)
    if not most:
        return [], False
    resultats = []
    for (livre, page, texte), compte in zip(lues, comptes):
        if sum(1 for n in compte if n) < most:
            continue
        candidats = []
        for titre, bloc in passages(texte):
            t, b = simplifier(titre), simplifier(bloc)
            entete = simplifier(bloc.split("|")[0]) if POUVOIR.match(bloc) else ""
            note = sum(p * ((2 if m.search(b) else 0) + (3 if m.search(t) else 0) + (5 if m.search(entete) else 0)
                            + min(len(m.findall(b)), 4) / 4) for m, p in zip(motifs, poids))
            candidats.append((note, titre, bloc))
        # En cas d'égalité, le premier passage de la section.
        note, titre, bloc = max(candidats, key=lambda c: c[0])
        note += sum(p * min(n, 5) / 5 for n, p in zip(compte, poids))
        resultats.append((note, livre, page, titre, bloc))
    resultats.sort(key=lambda r: -r[0])
    return [r[1:] for r in resultats[:nombre]], most == len(motifs)


def extrait(bloc, recherche):
    """Le passage, ramené autour du premier mot trouvé s'il est trop long."""
    if len(bloc) <= PASSAGE:
        return bloc
    lignes = bloc[bloc.find("|"):].split("\n")
    if re.match(r"(TABLE \d[^\n]*\n\n)?\|", bloc):  # tableau : l'en-tête et les lignes utiles
        motifs = [motif(m) for m in mots(recherche)]
        utiles = [x for x in lignes[2:] if any(m.search(simplifier(x)) for m in motifs)]
        return "\n".join(lignes[:2] + utiles)[:2 * PASSAGE]
    # Position approchée : retirer les accents ne change presque pas les longueurs.
    positions = [m.start() for m in (motif(x).search(simplifier(bloc)) for x in mots(recherche)) if m]
    debut = max(0, min(positions, default=0) - PASSAGE // 3)
    debut = bloc.rfind(" ", 0, debut) + 1 if debut else 0
    fin = debut + PASSAGE
    return ("… " if debut else "") + bloc[debut:fin].strip() + (" …" if fin < len(bloc) else "")


def intervalle(texte):
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", texte)
    if not m:
        raise argparse.ArgumentTypeError("format attendu : 47 ou 54-55")
    debut, fin = int(m[1]), int(m[2] or m[1])
    if not debut <= fin < debut + PAGES_MAX:
        raise argparse.ArgumentTypeError(f"{PAGES_MAX} pages au plus à la fois, dans l'ordre")
    return range(debut, fin + 1)


def lire(pages, nom, numeros):
    trouvees = [(n, pages[nom][n]) for n in numeros if n in pages[nom]]
    if not trouvees:
        raise Erreur(f"Pas de texte à cette page ({nom}, {numeros[0]}) : illustration, ou hors du livre "
                     f"(pages {min(pages[nom])} à {max(pages[nom])}).")
    return "\n\n".join(f"=== {nom}, page {n} ===\n\n{f.read_text(encoding='utf-8').strip()}" for n, f in trouvees)


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recherche", nargs="*")
    p.add_argument("--livre")
    p.add_argument("--page", type=intervalle)
    p.add_argument("-n", type=int, default=5, help="nombre de passages (5)")
    p.add_argument("--jeu", help="sinon, celui de la campagne en cours")
    a = p.parse_args()
    jeu = Jeu(a.jeu) if a.jeu else jeu_courant()
    tous = livres(jeu)
    if a.page:
        choisir(tous, a.livre)
        print(lire(tous, a.livre or next(iter(jeu.manifeste.get("livres", {})), next(iter(tous))), a.page))
        return
    if not a.recherche:
        for nom, pages in tous.items():
            print(f"{nom} : pages {min(pages)} à {max(pages)}")
        return
    recherche = " ".join(a.recherche)
    resultats, complet = chercher(choisir(tous, a.livre), recherche, max(1, a.n))
    if not resultats:
        print("Rien dans les livres. Essayer un autre mot.")
        return
    if not complet:
        print("Aucune page n'a tous ces mots ; les plus proches :\n")
    for nom, page, titre, bloc in resultats:
        print(f"=== {nom}, page {page}{f' : {titre}' if titre else ''} ===\n{extrait(bloc, recherche)}\n")
    print(f"Page entière : livre.py --livre {resultats[0][0]} --page {resultats[0][1]}")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
