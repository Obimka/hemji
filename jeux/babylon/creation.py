#!/usr/bin/env python3
"""Compte les points d'un personnage en création et calcule ce qui en découle (regles/creation.md).

  creation.py FICHE.json              points dépensés, valeurs dérivées, erreurs
  creation.py FICHE.json --ecrire     écrit aussi les valeurs dérivées dans la fiche, jauges pleines

« caracs » porte les valeurs finales : bonus et malus de race et d'origine compris.
"""
import argparse
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
import jeu  # noqa: E402
from commun import Erreur, ecrire_json  # noqa: E402

POINTS_CARACS, POINTS_COMPETENCES = 55, 100
REQUIS = {1: (6, 7), 2: (7, 8), 3: (8, 9)}


def modificateurs(f):
    """Bonus et malus de race et d'origine, additionnés."""
    race = f.get("race_copiee") if f.get("race") == "Extérieur" else f.get("race")
    for nom, table, champ in ((race, jeu.RACES, "race"), (f.get("origine"), jeu.ORIGINES, "origine")):
        if nom not in table:
            raise Erreur(f"{champ} : {', '.join(table)}" + (" (race_copiee pour un Extérieur)" if champ == "race" else ""))
    a, b = jeu.RACES[race][0], jeu.ORIGINES[f["origine"]][0]
    return {n: a.get(n, 0) + b.get(n, 0) for n in jeu.CARACS}


def metiers():
    """{métier: (caractéristique, compétence requise, compétence qui reçoit le bonus)} d'après regles/creation.md."""
    r = {}
    for ligne in (ICI / "regles" / "creation.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in ligne.strip().strip("|").split("|")]
        if ligne.startswith("|") and len(c) == 6 and c[1] in jeu.CARACS.values():
            r[c[0]] = tuple(c[1:4])
    return r


def innees(f):
    race = f.get("race_copiee") if f.get("race") == "Extérieur" else f.get("race")
    return [jeu.RACES[race][1], jeu.ORIGINES[f["origine"]][1]]


def examiner(f):
    """(points de caractéristique, points de compétence, erreurs)"""
    mod, comp, err = modificateurs(f), f.get("competences") or {}, []
    manquantes = [n for n in jeu.CARACS if not isinstance(jeu.carac(f, n), int) or not jeu.carac(f, n)]
    inconnues = [n for n in comp if n not in jeu.CARAC]
    if manquantes or inconnues:
        raise Erreur("\n".join([*(f"caracs.{n} manquante" for n in manquantes), *(f"compétence inconnue : {n}" for n in inconnues)]))
    prime = 1 if f.get("corruption") else 0
    points = sum(jeu.carac(f, n) - mod[n] for n in jeu.CARACS)
    if points > POINTS_CARACS + prime:
        err.append(f"caractéristiques : {points} points, {POINTS_CARACS + prime} au plus")
    err += [f"{jeu.CARACS[n]} : {10 + mod[n]} au plus" for n in jeu.CARACS if jeu.carac(f, n) > 10 + mod[n]]
    libres = [s for s in f.get("specialisations") or [] if not s.get("innee")]
    depense = sum(comp.values()) - min(1, comp.get("Langage", 0)) + sum(s["niveau"] for s in libres)
    if depense > POINTS_COMPETENCES + 5 * prime:
        err.append(f"compétences : {depense} points, {POINTS_COMPETENCES + 5 * prime} au plus")
    if not comp.get("Langage"):
        err.append("Langage : 1 au moins, le Tréfonds")
    err += [f"{n} : 10 au plus" for n, v in comp.items() if v > 10]
    err += [f"{s['nom']} : 5 au plus" for s in libres if s["niveau"] > 5]
    presentes = [(s["competence"], s["niveau"]) for s in f.get("specialisations") or [] if s.get("innee")]
    err += [f"spécialisation innée manquante : {n} ({c or 'jets physiques'}) 5" for n, c in innees(f) if (c, 5) not in presentes]
    m = f.get("metier") or {}
    if m.get("nom"):
        n = m.get("niveau", 1)
        if m["nom"] not in metiers() or n not in REQUIS:
            raise Erreur(f"métier inconnu, ou niveau hors de 1 à 3 : {m['nom']} {n}")
        nom_carac, requis, bonus = metiers()[m["nom"]]
        cle = next(k for k, v in jeu.CARACS.items() if v == nom_carac)
        meilleure = comp.get(requis, 0) if requis in jeu.CARAC else max((comp.get(c, 0) for c in jeu.COMPETENCES["essence"].split(", ")), default=0)
        if jeu.carac(f, cle) < REQUIS[n][0] or meilleure < REQUIS[n][1]:
            err.append(f"{m['nom']} niveau {n} : {nom_carac} {REQUIS[n][0]} et {requis} {REQUIS[n][1]} au moins")
        attendu = {bonus: 2 * n} if bonus in jeu.CARAC else {}
        if (m.get("bonus") or {}) != attendu:
            err.append(f"{m['nom']} niveau {n} : metier.bonus {json.dumps(attendu, ensure_ascii=False)} attendu")
    return points, depense, err


def derivees(f):
    a = (f.get("armes") or [None])[0]
    return {"defense": jeu.score_defense(f) - jeu.encombrement(f), "initiative": jeu.score_initiative(f), "actions": jeu.nombre_actions(f, a),
            "degats": f"{jeu.bonus_degats(f, bool(a) and a.get('competence') == 'Arme à 2 mains'):+d}"}


def completer(f):
    """Écrit dans la fiche tout ce qui se calcule, jauges pleines."""
    for cle, n in (("pv", jeu.pv_max(f)), ("pm", jeu.pm_max(f)), ("foi", jeu.total_comp(f, "Foi"))):
        f[cle] = {"actuels": n, "max": n}
    f["corruption_max"], f["derivees"] = jeu.corruption_max(f), derivees(f)
    for a in f.get("armes") or []:
        a["degats_totaux"] = jeu.degats_arme(f, a)
    for cle in ("graves", "critiques", "corruption", "mort", "xp", "xp_total", "po"):
        f.setdefault(cle, 0)
    if any(s["nom"] == "Destin" for s in f.get("specialisations") or []):
        f.setdefault("compteurs", {}).setdefault("Destin", {"reste": 5, "max": 5})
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
    points, depense, err = examiner(f)
    d = derivees(f)
    print(f"Caractéristiques : {points}/{POINTS_CARACS}. Compétences et spécialisations : {depense}/{POINTS_COMPETENCES}.")
    print(f"PV {jeu.pv_max(f)}, PM {jeu.pm_max(f)}, corruption {jeu.corruption_max(f)} au plus, défense {d['defense']}, "
          f"initiative {d['initiative']}, actions {d['actions']}, dégâts {d['degats']}.")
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
