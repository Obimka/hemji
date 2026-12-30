#!/usr/bin/env python3
"""Compte les points d'un personnage en création et calcule ce qui en découle (regles/creation.md).

  creation.py FICHE.json              points dépensés, valeurs dérivées, erreurs
  creation.py FICHE.json --ecrire     écrit aussi les valeurs dérivées dans la fiche, jauges pleines

La fiche contient au moins « caracs » (quatorze), « competences » et, s'il y a lieu, « sorts » et « beaute ».
"""
import argparse
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
import jeu  # noqa: E402
from commun import Erreur, ecrire_json  # noqa: E402

POINTS_CARACS, POINTS_XP, POINTS_SORTS = 160, 3000, 300


def examiner(f):
    """(points de caractéristique, points d'expérience, points de sorts, erreurs)"""
    c, comp, err = f.get("caracs", {}), f.get("competences", {}), []
    manquantes = [n for n in jeu.CARACS if not isinstance(c.get(n), int)]
    inconnues = [n for n in comp if n not in jeu.BASES]
    if manquantes or inconnues:
        raise Erreur("\n".join([*(f"caracs.{n} manquante" for n in manquantes), *(f"compétence inconnue : {n}" for n in inconnues)]))
    caracs = sum(c[n] for n in jeu.CARACS) + max(0, f.get("beaute", 10) - 10)
    err += [f"{jeu.CARACS[n]} : de 6 à 15" for n in jeu.CARACS if not 6 <= c[n] <= 15]
    if c["force"] > c["taille"] + 4:
        err.append("Force : au plus Taille + 4")
    if caracs != POINTS_CARACS:
        err.append(f"caractéristiques et beauté : {caracs} points sur {POINTS_CARACS}")
    if not 10 <= f.get("beaute", 10) <= 16:
        err.append("beauté : de 10 à 16")
    err += [f"{n} : +3 au plus" for n, v in comp.items() if v > 3]
    ext = comp.get("Survie en extérieur", -8)
    err += [f"{n} : pas plus que Survie en extérieur tant qu'elle est sous 0" for n, v in comp.items()
            if n.startswith("Survie") and n not in ("Survie en extérieur", "Survie en cité") and ext < 0 and v > ext]
    sorts = [s for s in f.get("sorts", []) if isinstance(s.get("difficulte"), int)]
    err += [f"{s.get('nom')} : sorts réservés aux haut-rêvants" for s in sorts if not f.get("haut_revant")]
    for s in sorts:
        niveau, d = comp.get(s.get("voie"), -11), abs(s["difficulte"])
        attendu = 10 * d + 20 * max(0, d - niveau - 3)
        if d > niveau + 5:
            err.append(f"{s['nom']} : difficulté -{d} hors de portée avec {s.get('voie')} {niveau:+d}")
        elif s.get("cout_xp", 10 * d) != attendu:
            err.append(f"{s['nom']} : cout_xp {attendu} attendu")
    err += [f"{n} : réservé aux haut-rêvants" for n in jeu.DRACONIC if comp.get(n, -11) > -11 and not f.get("haut_revant")]
    points_sorts = sum(s.get("cout_xp", 10 * abs(s["difficulte"])) for s in sorts)
    if points_sorts > POINTS_SORTS:
        err.append(f"sorts : {points_sorts} points, {POINTS_SORTS} au plus")
    xp = jeu.cout_creation(f)
    if xp > POINTS_XP:
        err.append(f"expérience : {xp} points, {POINTS_XP} au plus")
    return caracs, xp, points_sorts, err


def completer(f):
    """Écrit dans la fiche tout ce qui se calcule."""
    d, c = jeu.derivees(f["caracs"]), f["caracs"]
    f["derivees"] = d["derivees"]
    f["vie"] = {"actuels": d["vie"], "max": d["vie"], "en_dessous": 0}
    f["endurance"] = {"actuels": d["endurance"], "max": d["endurance"]}
    f["fatigue"] = {"cochees": 0, "max": d["fatigue"]}
    f["reve"] = {"actuels": c["reve"], "seuil": c["reve"]}
    f["points_chance"] = {"actuels": c["chance"], "max": c["chance"]}
    f.setdefault("destinee", {"actuels": 1, "max": 7})
    for cle in ("moral", "stress", "refoulement", "ethylisme", "surcharge"):
        f.setdefault(cle, 0)
    f |= {k: d[k] for k in ("dom", "sc", "sust", "encombrement")}
    for a in f.get("armes", []):
        # « dom_arme » : bonus de l'arme seule. Au tir, pas de bonus personnel ; au lancer, le total est plafonné au double.
        if "dom_arme" in a:
            genre = jeu.NATURELLES[a["competence"]]
            a["dom"] = (a["dom_arme"] if genre == "tir" else min(a["dom_arme"] + d["dom"], 2 * a["dom_arme"]) if genre == "lancer"
                        else a["dom_arme"] + d["dom"])
    return f


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("fiche", type=Path)
    p.add_argument("--ecrire", action="store_true")
    a = p.parse_args()
    try:
        f = json.loads(a.fiche.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Erreur(f"Fiche illisible : {e}")
    caracs, xp, sorts, err = examiner(f)
    d = jeu.derivees(f["caracs"])
    print(f"Caractéristiques et beauté : {caracs}/{POINTS_CARACS}. Expérience : {xp}/{POINTS_XP}, dont {sorts} en sorts.")
    print(", ".join(f"{jeu.DERIVEES[k]} {v}" for k, v in d["derivees"].items())
          + f". Vie {d['vie']}, endurance {d['endurance']}, fatigue {d['fatigue']}, +dom {d['dom']:+d}, SC {d['sc']}, "
            f"sustentation {d['sust']}, encombrement {d['encombrement']:g}.")
    for e in err:
        print("-", e)
    if a.ecrire:
        ecrire_json(a.fiche, completer(f))
        print("Valeurs dérivées écrites.")
    return 1 if err else 0


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
