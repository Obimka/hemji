#!/usr/bin/env python3
"""Lieux de la campagne : illustration, et si besoin carte ou plan.

  lieu.py creer ID --nom "Le port" --description "…"     reste secret jusqu'à « aller » ou « reveler »
  lieu.py illustrer ID "description en anglais" [--refaire]
  lieu.py illustrer ID "…" --carte                       vue de dessus d'une ville ou d'une région
  lieu.py creer ID --nom "…" --description "…" --aller --plan -   tout d'un coup : le lieu, son plan (lu sur l'entrée), et le PJ y est
  lieu.py aller ID [--piece PIECE]                       le PJ y est : devient le lieu de la scène, et son plan s'affiche
  lieu.py reveler ID                                     le PJ en apprend l'existence, sans y être
  lieu.py renommer ID "Nouveau nom"                      suit aussi dans le scénario et les fiches des PNJ
  lieu.py plan ID FICHIER.json                           installe un plan (« - » : lu sur l'entrée) ; caché, sauf si le PJ est dans ce lieu
  lieu.py plan ID --decouvrir PIECE… [--ici PIECE]       montre des pièces (« tout » pour toutes)
  lieu.py                                                liste

Plan : {"ambiance": "abandonné, nuit",
        "pieces": [{"id": "hall", "nom": "Grand hall", "x": 0, "y": 0, "l": 8, "h": 6, "sol": "parquet"}],
        "portes": [{"entre": ["hall", "cellier"]}, {"piece": "hall", "cote": "sud"}, {"entre": ["rue", "place"], "ouvert": true}],
        "obstacles": [{"piece": "hall", "x": 4, "y": 3, "l": 2, "h": 1, "texte": "Autel"}],
        "decors": [{"piece": "hall", "x": 2, "y": 2, "l": 3, "h": 2, "texte": "Tapis"}],
        "reperes": [{"piece": "hall", "x": 1, "y": 5, "texte": "Trappe"}]}
La première pièce est celle par où l'on arrive : elle s'affiche avec le lieu. Les autres restent cachées ; rien de secret dans
les obstacles et repères d'une pièce que le PJ voit.
Coordonnées du plan entier, y vers le bas. « "rond": true » : pièce ronde ou pilier. « "forme" » d'une pièce : irreguliere (grotte, clairière, lac, île, ruine),
pans (angles coupés : vaisseau, bunker), proue-nord, proue-est, proue-sud ou proue-ouest (l'avant se resserre : poste de pilotage, étrave). Obstacle : on ne passe pas dessus.
« decors » : comme les obstacles, mais on marche dessus. « "ouvert": true » : tout le côté commun est libre, sans mur ; on s'y voit et on y passe.
« ambiance », pour le plan ou une pièce : abandonné, luxueux, inondé, enneigé, nuit, pluie, brume, brûlé, sanglant ; plusieurs possibles, les autres mots sont sans effet.
Pour le plan entier aussi : « dans l'espace » (étoiles autour du vaisseau), « en mer » (eau autour du navire, du sous-marin ou de l'île).
« sol », facultatif (sans lui, celui du jeu) : dalles, parquet, carrelage, marbre, tapis, moquette, beton, metal, grille, pont, route, paves,
terre, herbe, foret, sable, neige, glace, boue, marais, roche, eau, lave, abime (à-pic), vide (espace, étoiles).
« bord », facultatif : mur, haie, arbres, rochers, rive, ouvert (rien), trottoir, barriere. Sans lui, celui qui va avec le sol.
Obstacles dessinés d'après leur « texte » : autel, tombe, banc, coffre, tonneau, caisse, comptoir, arbre, table, chaise, lit, escalier,
étagère, canapé, colonne, statue, puits, rochers, feu, voiture, camion, moto, conteneur, console, ordinateur, serveurs, réacteur,
distributeur, guichet, plante, totem, nid, lampe, torche, tapis, baignoire, toilettes, évier, cuisinière, tente, barque, charrette,
cage, piano, fauteuil, commode, télévision, réfrigérateur, machine à laver, douche, miroir, valise, sac, billard, table de jeu, ascenseur,
casiers, rideau, aquarium, laboratoire, scène, enceinte, arcade, feu tricolore, poubelle, égout, barrière, barricade, panneau, abribus, étal,
borne, cône, passage piéton, rails, train, grue, tracteur, maison, mur, piscine, sapin, palmier, cactus, roseaux, souche, tronc, champignons,
fleurs, vaisseau, avion, hélicoptère, capsule, antenne, citerne, char, robot, tourelle, convoyeur, portique, hologramme, bombe, brancard,
scanner, pentacle, squelette, cadavre, cristal, râtelier, chaudron, enclume, trésor, jarre, mât, cordage, gouvernail, ancre, passerelle, gouffre,
juke-box, treuil, poteau, harnais, traces,
stalagmites, toile d'araignée, cocon, filon, pioche, étai, wagonnet, cheminée, herse, barreaux, levier, vanne, armure, scaphandre, bannière, ruines,
croix, mausolée, menhir, obélisque, foin, mangeoire, enclos, moulin, vigne, pressoir, ruche, métier à tisser, roulotte, tuyaux, turbine, pylône,
échafaudage, panneaux solaires, gradins, chapiteau, manège, haltères, tableau noir, caddie, épave, corail, coquillages, parasol, transat, igloo,
cockpit, siège, hublot, propulseur, cuve médicale, serre hydroponique, tableau électrique, cargaison, écoutille, extincteur, speeder, cheval, flaque, sang. Les autres : un bloc avec leur nom, ou « "comme": "table" » pour le dessin d'un objet de cette liste.
Unités libres, sauf si le jeu se bat en cases (« plan » dans jeu.json) : 1 unité = 1 case, nombres entiers.
Combat sur ce plan : combat.py plan ID.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from commun import Campagne, Erreur, ecrire_json, lire_json, verifier_id
from fiche import marquer_scenario
from images import attacher, generer
from plan import Grille, Reglage, chemins_plan, entrer, montrer_plan, rappel_scene, verifier_plan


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
                shutil.move(dossier / d[cle], cible / d[cle])  # deux disques possibles, voir fiche.reveler
        (dossier / f"{ident}.json").unlink()
    if aller:
        fichier = c.scenario() / "scenario.json"
        ecrire_json(fichier, {**lire_json(fichier), "lieu": d["nom"], "lieu_id": ident})
    return d


# ---------- Plans (le reste est dans plan.py) ----------
def lire_plan(fichier):
    try:
        plan = json.loads(sys.stdin.read() if str(fichier) == "-" else Path(fichier).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Erreur(f"Plan illisible : {e}")
    verifier_plan(plan)
    return plan


def installer_plan(c, ident, plan):
    """plan : un fichier, ou un plan déjà lu."""
    charger(c, ident)
    plan = plan if isinstance(plan, dict) else lire_plan(plan)
    ecrire_json(chemins_plan(c, ident)[0], plan)
    montrer_plan(c, ident)
    if Reglage(c.jeu).cases:   # un simple décor peut s'en passer : on prévient sans refuser
        try:
            Grille(plan)
        except Erreur as e:
            return f"Plan installé, mais inutilisable en combat. {e}"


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
    s.add_argument("--plan", metavar="FICHIER", help="installe aussi son plan ; « - » : lu sur l'entrée")
    s.add_argument("--aller", action="store_true", help="le PJ y est déjà")
    s.add_argument("--piece", help="où il est sur le plan")
    s = sp.add_parser("illustrer")
    s.add_argument("id")
    s.add_argument("texte")
    s.add_argument("--carte", action="store_true")
    s.add_argument("--refaire", action="store_true")
    s = sp.add_parser("aller")
    s.add_argument("id")
    s.add_argument("--piece", help="où il est sur le plan")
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
        if a.piece and not (a.aller and a.plan):
            raise Erreur("--piece va avec --aller et --plan.")
        plan = lire_plan(a.plan) if a.plan else None   # lu d'abord : une erreur ne laisse pas un lieu à moitié créé
        if a.piece and a.piece not in {q["id"] for q in plan["pieces"]}:
            raise Erreur(f"Pièce inconnue : {a.piece}.")
        creer(c, a.id, a.nom, a.description)
        if plan and (avis := installer_plan(c, a.id, plan)):
            print(avis)
        if a.aller:
            reveler(c, a.id, aller=True)
            entrer(c, a.id, a.piece)
    elif a.cmd == "illustrer":
        print(illustrer(c, a.id, a.texte, a.carte, a.refaire))
        return
    elif a.cmd in ("aller", "reveler"):
        reveler(c, a.id, aller=a.cmd == "aller")
        if a.cmd == "aller":
            entrer(c, a.id, a.piece)
            if not chemins_plan(c, a.id)[0].exists():
                print(rappel_scene(c, {"lieu_id": a.id}))
    elif a.cmd == "renommer":
        renommer(c, a.id, a.nom)
    elif a.cmd == "plan":
        if a.fichier and (avis := installer_plan(c, a.id, a.fichier)):
            print(avis)
        if a.decouvrir or a.ici:
            montrer_plan(c, a.id, a.decouvrir, a.ici)
        elif a.fichier and c.lire().get("scenario") and lire_json(c.scenario() / "scenario.json").get("lieu_id") == a.id:
            entrer(c, a.id)
        if not (a.fichier or a.decouvrir or a.ici):
            raise Erreur("Donner un fichier, --decouvrir ou --ici.")
    afficher(c)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
