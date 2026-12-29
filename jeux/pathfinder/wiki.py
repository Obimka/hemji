#!/usr/bin/env python3
"""Consulte les règles de Pathfinder sur https://www.pathfinder-fr.org, une page à la fois.

  wiki.py "Boule de feu"                      une page, en texte
  wiki.py "Ogre" --autour "Attaque"           seulement les lignes proches d'un mot
  wiki.py "Gobelin" --wiki Golarion           un autre wiki du site (monde, dieux, pays)
  wiki.py --chercher gobelin                  pages dont le titre contient ce mot (sorts, dons, monstres, règles)

Les pages lues restent en cache un mois. À la demande seulement : ne pas aspirer le site.
"""
import argparse
import html
import re
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://www.pathfinder-fr.org/Wiki/"
CACHE = Path(tempfile.gettempdir()) / "wiki-pathfinder"
DUREE = 30 * 86400
INDEX = ["MainPage", "Liste des sorts", "Liste des sorts (suite)", "Liste des sorts (fin)",
         "Tableau récapitulatif des dons", "Liste alphabétique des monstres", "Tableau récapitulatif des armes",
         "États préjudiciables", "Liste alphabétique des objets merveilleux"]

MENUS = ["[Cacher/Visualiser]", "- L'homme du peuple \n- Le noble", "- Utilisation d'objets magiques \n- Vol",
         "- Les réactifs alchimiques", "- Domaine du Voyage"]


class Erreur(Exception):
    pass


def simple(texte):
    """Sans accents, apostrophes ni majuscules, pour comparer des titres."""
    t = unicodedata.normalize("NFD", texte.replace("œ", "oe").replace("Œ", "oe"))
    return re.sub(r"\s+", " ", "".join(c for c in t if not unicodedata.combining(c)).lower()
                  .replace("’", "").replace("'", "")).strip()


def telecharger(page, wiki="Pathfinder-RPG"):
    """HTML d'une page, ou None si elle n'existe pas."""
    # Le site retire les apostrophes des noms de pages.
    nom = page.replace("'", "").replace("’", "")
    fichier = CACHE / (urllib.parse.quote(f"{wiki}.{nom}", safe="") + ".html")
    if fichier.exists() and time.time() - fichier.stat().st_mtime < DUREE:
        return fichier.read_text(encoding="utf-8")
    requete = urllib.request.Request(BASE + urllib.parse.quote(f"{wiki}.{nom}.ashx"),
                                     headers={"User-Agent": "lecteur-de-regles/1.0"})
    try:
        with urllib.request.urlopen(requete, timeout=30) as r:
            texte, adresse = r.read().decode("utf-8", "replace"), r.url
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise Erreur(f"Le site a répondu {e.code}. Ne pas insister ; jouer avec regles/.")
    except OSError as e:
        raise Erreur(f"Site injoignable : {e}. Jouer avec regles/.")
    if "PageContentDiv" not in texte or "PageNotFound" in adresse:
        return None
    CACHE.mkdir(exist_ok=True)
    fichier.write_text(texte, encoding="utf-8")
    time.sleep(0.5)
    return texte


def contenu(source):
    source = source[source.index("PageContentDiv"):]
    source = source[source.index(">") + 1:]
    fin = source.find("Le contenu officiel de ce wiki")
    return source[:fin] if fin > 0 else source


def en_texte(source):
    t = re.sub(r"(?s)<(script|style).*?</\1>", "", contenu(source))
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"</t[dh]>\s*(?=<t[dh])", " | ", t)
    t = re.sub(r"<h([1-6])[^>]*>", lambda m: "\n\n" + "#" * int(m[1]) + " ", t)
    t = re.sub(r"<li[^>]*>", "\n- ", t)
    t = re.sub(r"<(br|/p|/h\d|/tr|/div|/table|/ul)[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("¶", "")
    t = re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t\xa0]+", " ", t)).strip()
    for menu in MENUS:      # menus répétés en tête de page
        t = t.split(menu, 1)[-1]
    return t.strip()


def titres():
    """{titre simplifié: nom de page} tiré des pages de listes."""
    sortie = {}
    for p in INDEX:
        for lien, libelle in re.findall(r'(?s)<a [^>]*href="([^"#]+)\.ashx[^"]*"[^>]*>(.*?)</a>', telecharger(p) or ""):
            page = urllib.parse.unquote(lien.split("/")[-1])
            wiki, _, nom = page.rpartition(".")
            if wiki in ("", "Pathfinder-RPG") and nom:
                sortie.setdefault(simple(nom), nom)
                libelle = simple(html.unescape(re.sub(r"<[^>]+>", "", libelle)))
                if libelle:
                    sortie.setdefault(libelle, nom)
    return sortie


def trouver(page, wiki):
    source = telecharger(page, wiki)
    if source or wiki != "Pathfinder-RPG":
        return page, source
    nom = titres().get(simple(page))
    return (nom, telecharger(nom, wiki)) if nom else (page, None)


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("page", nargs="?")
    p.add_argument("--wiki", default="Pathfinder-RPG", choices=["Pathfinder-RPG", "Golarion"])
    p.add_argument("--autour", metavar="MOT", help="lignes contenant ce mot, avec leur contexte")
    p.add_argument("--chercher", metavar="MOT")
    a = p.parse_args(argv)
    if a.chercher:
        trouves = sorted({nom for t, nom in titres().items() if simple(a.chercher) in t})
        print("\n".join(trouves[:60]) or "Aucun titre. Essayer un mot plus court.")
        return
    if not a.page:
        p.error("indiquer une page, ou --chercher")
    nom, source = trouver(a.page, a.wiki)
    if not source:
        raise Erreur(f"Page introuvable : {a.page}. Essayer --chercher.")
    texte = en_texte(source)
    if a.autour:
        lignes = texte.split("\n")
        garde = sorted({j for i, x in enumerate(lignes) if simple(a.autour) in simple(x)
                        for j in range(max(0, i - 2), min(len(lignes), i + 6))})
        texte = "\n".join(("…\n" if i and garde[i - 1] != j - 1 else "") + lignes[j] for i, j in enumerate(garde)) or "Mot absent."
    print(f"{texte}\n\nSource : {BASE}{urllib.parse.quote(f'{a.wiki}.{nom}.ashx')}")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
