#!/usr/bin/env python3
"""Lieux de la campagne : illustration, et si besoin carte ou plan.

  lieu.py creer ID --nom "Le port" --description "…"     reste secret jusqu'à « aller » ou « reveler »
  lieu.py illustrer ID "description en anglais" [--refaire]
  lieu.py illustrer ID "…" --carte                       vue de dessus d'une ville ou d'une région
  lieu.py aller ID                                       le PJ y est : devient le lieu de la scène
  lieu.py reveler ID                                     le PJ en apprend l'existence, sans y être
  lieu.py renommer ID "Nouveau nom"                      suit aussi dans le scénario et les fiches des PNJ
  lieu.py plan ID FICHIER.json                           installe un plan, caché au joueur
  lieu.py plan ID --decouvrir PIECE… [--ici PIECE]       montre des pièces (« tout » pour toutes)
  lieu.py                                                liste

Plan : {"pieces": [{"id": "hall", "nom": "Grand hall", "x": 0, "y": 0, "l": 8, "h": 6}],
        "portes": [{"entre": ["hall", "cellier"]}, {"piece": "hall", "cote": "sud"}],
        "reperes": [{"piece": "hall", "x": 4, "y": 3, "texte": "Autel"}]}
Unités libres, y vers le bas. « "rond": true » dessine une pièce ronde.
"""
import argparse
import json
import sys
from pathlib import Path

from commun import Campagne, Erreur, ecrire_json, lire_json, verifier_id
from fiche import marquer_scenario
from images import attacher, generer

COTES = {"nord": (.5, 0, "h"), "sud": (.5, 1, "h"), "ouest": (0, .5, "v"), "est": (1, .5, "v")}


def charger(c, ident):
    """(dossier, lieu), côté joueur d'abord."""
    verifier_id(ident)
    for base in (c.donnees, c.secrets):
        d = lire_json(base / "lieux" / f"{ident}.json")
        if d:
            return base / "lieux", d
    raise Erreur(f"Lieu inconnu : {ident}.")


def creer(c, ident, nom, description):
    verifier_id(ident)
    for base in (c.donnees, c.secrets):
        if (base / "lieux" / f"{ident}.json").exists():
            raise Erreur(f"Le lieu {ident} existe déjà.")
    ecrire_json(c.secrets / "lieux" / f"{ident}.json", {"nom": nom, "description": description})


def illustrer(c, ident, description, carte=False, refaire=False):
    dossier, d = charger(c, ident)
    cle, style, nom = ("carte", "style_carte", f"{ident}-carte") if carte else ("image", "style_lieu", ident)
    if d.get(cle) and (dossier / d[cle]).exists() and not refaire:
        raise Erreur(f"{d['nom']} a déjà cette image ({d[cle]}). Ajouter --refaire pour la changer.")
    image = generer(c.jeu, style, description)
    dossier, d = charger(c, ident)
    return attacher(dossier / f"{ident}.json", d, cle, dossier, nom, image, description)


def renommer(c, ident, nom):
    """Change le nom affiché, y compris là où l'ancien servait à situer une scène ou un PNJ."""
    if not nom.strip():
        raise Erreur("Nom vide.")
    dossier, d = charger(c, ident)
    ancien, d["nom"] = d["nom"], nom.strip()
    ecrire_json(dossier / f"{ident}.json", d)
    suivre = [x / "scenario.json" for _, x in c.scenarios()] + [x for b in (c.donnees, c.secrets) for x in (b / "pnj").glob("*.json")]
    for f in suivre:
        x = lire_json(f)
        if x and x.get("lieu") == ancien and x.get("lieu_id", ident) == ident:
            ecrire_json(f, {**x, "lieu": d["nom"]})
    return d["nom"]


def reveler(c, ident, aller=False):
    dossier, d = charger(c, ident)
    if {"secret", "secrets"} & set(d):
        raise Erreur("Le lieu contient un champ « secret » : le déplacer dans la préparation du scénario d'abord.")
    marquer_scenario(c, d)
    cible = c.donnees / "lieux"
    ecrire_json(cible / f"{ident}.json", d)
    if dossier != cible:
        for cle in ("image", "carte"):
            if d.get(cle) and (dossier / d[cle]).exists():
                (dossier / d[cle]).rename(cible / d[cle])
        (dossier / f"{ident}.json").unlink()
    if aller:
        fichier = c.scenario() / "scenario.json"
        ecrire_json(fichier, {**lire_json(fichier), "lieu": d["nom"], "lieu_id": ident})
    return d


# ---------- Plans ----------
def nombre(o, *cles):
    for k in cles:
        if not isinstance(o.get(k), (int, float)) or isinstance(o.get(k), bool):
            raise Erreur(f"Plan : « {k} » doit être un nombre dans {json.dumps(o, ensure_ascii=False)}.")


def placer_porte(p, pieces):
    """Position d'une porte : milieu du mur commun, ou d'un côté donné."""
    if "entre" in p:
        if len(p["entre"]) != 2 or not set(p["entre"]) <= set(pieces):
            raise Erreur(f"Porte entre deux pièces existantes attendue : {p}.")
        a, b = (pieces[i] for i in p["entre"])
        for u, v, lu, lv, sens in (("x", "y", "l", "h", "v"), ("y", "x", "h", "l", "h")):
            for g, d in ((a, b), (b, a)):
                debut, fin = max(g[v], d[v]), min(g[v] + g[lv], d[v] + d[lv])
                if abs(g[u] + g[lu] - d[u]) < 1e-6 and fin > debut:
                    return {u: d[u], v: (debut + fin) / 2, "sens": sens}
        raise Erreur(f"Les pièces {p['entre'][0]} et {p['entre'][1]} n'ont pas de mur commun.")
    if p.get("piece") not in pieces or p.get("cote") not in COTES:
        raise Erreur(f"Porte : « entre » deux pièces, ou « piece » et « cote » (nord, sud, est, ouest) : {p}.")
    q, (fx, fy, sens) = pieces[p["piece"]], COTES[p["cote"]]
    return {"x": q["x"] + fx * q["l"], "y": q["y"] + fy * q["h"], "sens": sens}


def verifier_plan(plan):
    if not isinstance(plan, dict) or not plan.get("pieces"):
        raise Erreur("Un plan demande au moins une pièce.")
    pieces = {}
    for q in plan["pieces"]:
        nombre(q, "x", "y", "l", "h")
        if not q.get("id") or q["id"] in pieces or q["id"] == "tout" or q["l"] <= 0 or q["h"] <= 0:
            raise Erreur(f"Pièce incorrecte ou en double : {q}.")
        for r in pieces.values():
            if min(q["x"] + q["l"], r["x"] + r["l"]) - max(q["x"], r["x"]) > 1e-6 \
                    and min(q["y"] + q["h"], r["y"] + r["h"]) - max(q["y"], r["y"]) > 1e-6:
                raise Erreur(f"Les pièces {q['id']} et {r['id']} se chevauchent.")
        pieces[q["id"]] = q
    for p in plan.get("portes", []):
        placer_porte(p, pieces)
    for r in plan.get("reperes", []):
        nombre(r, "x", "y")
        if r.get("piece") not in pieces:
            raise Erreur(f"Repère dans une pièce inconnue : {r}.")
    return pieces


def chemins_plan(c, ident):
    return c.secrets / "lieux" / f"{ident}.plan.json", c.donnees / "lieux" / f"{ident}.plan.json"


def montrer_plan(c, ident, nouvelles=(), ici=None):
    """Recopie côté joueur les seules pièces découvertes. Rien n'y nomme les autres."""
    secret, public = chemins_plan(c, ident)
    plan = lire_json(secret)
    if not plan:
        raise Erreur(f"Aucun plan pour {ident}.")
    pieces, deja = verifier_plan(plan), lire_json(public, {"pieces": []})
    inconnues = {*nouvelles, *([ici] if ici else [])} - set(pieces) - {"tout"}
    if inconnues:
        raise Erreur(f"Pièces inconnues : {', '.join(sorted(inconnues))}. Pièces : {', '.join(pieces)}.")
    vues = set(pieces) if "tout" in nouvelles else ({q["id"] for q in deja["pieces"]} | set(nouvelles) | ({ici} if ici else set())) & set(pieces)
    if not vues:
        return
    ecrire_json(public, {
        "pieces": [{k: q[k] for k in ("id", "nom", "x", "y", "l", "h", "rond") if k in q} for q in plan["pieces"] if q["id"] in vues],
        "portes": [placer_porte(p, pieces) for p in plan.get("portes", []) if vues & {p.get("piece"), *p.get("entre", [])}],
        "reperes": [{k: r.get(k) for k in ("x", "y", "texte")} for r in plan.get("reperes", []) if r["piece"] in vues],
        "ici": ici or (deja.get("ici") if deja.get("ici") in vues else None)})


def installer_plan(c, ident, fichier):
    charger(c, ident)
    try:
        plan = json.loads(Path(fichier).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Erreur(f"Plan illisible : {e}")
    verifier_plan(plan)
    ecrire_json(chemins_plan(c, ident)[0], plan)
    montrer_plan(c, ident)


def afficher(c):
    vide = True
    for base, nom in ((c.donnees, "connu"), (c.secrets, "secret")):
        for f in sorted((base / "lieux").glob("*.json")):
            if f.name.endswith(".plan.json"):
                continue
            vide, d = False, lire_json(f)
            extras = [t for t, x in (("illustré", d.get("image")), ("carte", d.get("carte")),
                                     ("plan", chemins_plan(c, f.stem)[0].exists())) if x]
            print(f"[{nom}] {f.stem} : {d['nom']}" + (f" ({', '.join(extras)})" if extras else ""))
    if vide:
        print("Aucun lieu.")


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")
    s = sp.add_parser("creer")
    s.add_argument("id")
    s.add_argument("--nom", required=True)
    s.add_argument("--description", required=True)
    s = sp.add_parser("illustrer")
    s.add_argument("id")
    s.add_argument("texte")
    s.add_argument("--carte", action="store_true")
    s.add_argument("--refaire", action="store_true")
    sp.add_parser("aller").add_argument("id")
    sp.add_parser("reveler").add_argument("id")
    s = sp.add_parser("renommer")
    s.add_argument("id")
    s.add_argument("nom")
    s = sp.add_parser("plan")
    s.add_argument("id")
    s.add_argument("fichier", nargs="?")
    s.add_argument("--decouvrir", nargs="+", default=[])
    s.add_argument("--ici")
    a = p.parse_args()
    c = Campagne("active")
    if a.cmd == "creer":
        creer(c, a.id, a.nom, a.description)
    elif a.cmd == "illustrer":
        print(illustrer(c, a.id, a.texte, a.carte, a.refaire))
        return
    elif a.cmd in ("aller", "reveler"):
        reveler(c, a.id, aller=a.cmd == "aller")
    elif a.cmd == "renommer":
        renommer(c, a.id, a.nom)
    elif a.cmd == "plan":
        if a.fichier:
            installer_plan(c, a.id, a.fichier)
        if a.decouvrir or a.ici:
            montrer_plan(c, a.id, a.decouvrir, a.ici)
        if not (a.fichier or a.decouvrir or a.ici):
            raise Erreur("Donner un fichier, --decouvrir ou --ici.")
    afficher(c)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
