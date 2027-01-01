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
  lieu.py plan ID                                        relit tout le plan : pièces, objets, portes
  lieu.py modifier ID PIECE [--nom "…"] [--sol …] [--ambiance …] [--objet "Autel 3 1"] [--decor "Sang 2 1"] [--retirer "Lit"]
                                                         retouche une pièce ; l'outil trouve où poser l'objet (texte, largeur, hauteur)
  lieu.py batir ID --theme THEME --nom "…" --description "…" [--salles 12] [--etages 2] [--ambiance "…"] [--aller]
                                                         invente un grand lieu : un plan par étage (ID, ID-2, ID-3…), reliés par leurs escaliers
  lieu.py ville ID - [--tirage N]                        installe la carte d'une ville (lue sur l'entrée) ; sans « - », la relit
  lieu.py ville ID --decouvrir QUARTIER… [--ici QUARTIER]   montre des quartiers ; --ici : le PJ y est, en chemin
  lieu.py creer ID … --dans VILLE/QUARTIER               ce lieu est dans ce quartier de la ville (batir aussi)
  lieu.py                                                liste

Thèmes de « batir » : crypte, donjon, grotte, mine, egouts, chateau, bunker, manoir, hotel, bureaux, hopital, prison, vaisseau, navire. Par étage, --salles de 4 à 40 (20 au plus le long d'un couloir : à partir de manoir).

Ville : {"style": "medievale", "eau": "fleuve", "quartiers": [
           {"id": "marche", "nom": "Place du Marché", "genre": "marche", "connu": true, "lieux": [{"id": "auberge", "nom": "Le Chien jaune", "connu": true}]},
           {"id": "port", "nom": "Le Port", "genre": "port"}, {"id": "forges", "nom": "Les Forges", "genre": "artisans"}]}
« style » : village (un seul quartier, qui porte tous les lieux), medievale, victorienne, moderne, futuriste. « eau » : fleuve, mer, aucune.
« murs » : true ou false (sinon : ceux d'une ville médiévale). De 3 à 18 quartiers ; le premier est au centre, l'outil place les autres. « genre » :
marche, place, residence, artisans, riche, pauvre, temple, chateau, caserne, savoir, parc, cimetiere, port, usine, gare, stade, hopital, affaires, spatioport,
dome, arcologie. Un quartier ou un lieu sans « connu » reste caché ; un lieu se montre de lui-même quand le PJ y va ou en entend parler (aller, reveler).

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
« "vers": "crypte-2" » sur un escalier, une échelle, un ascenseur : le lieu où il mène (batir le fait tout seul).
"""
import argparse
import json
import random
import shutil
import sys
from math import ceil, floor
from pathlib import Path

from commun import Campagne, Erreur, ecrire_json, lire_json, verifier_id
from fiche import marquer_scenario
from images import attacher, generer
from plan import Grille, Reglage, chemins_plan, decrire, entrer, montrer_plan, rappel_scene, verifier_plan
import batisseur
import ville


def charger(c, ident):
    """(dossier, lieu), côté joueur d'abord."""
    verifier_id(ident)
    for base in (c.donnees, c.secrets):
        d = lire_json(base / "lieux" / f"{ident}.json")
        if d:
            return base / "lieux", d
    raise Erreur(f"Lieu inconnu : {ident}.")


def creer(c, ident, nom, description, **extras):
    verifier_id(ident)
    for base in (c.donnees, c.secrets):
        if (base / "lieux" / f"{ident}.json").exists():
            raise Erreur(f"Le lieu {ident} existe déjà.")
    ecrire_json(c.secrets / "lieux" / f"{ident}.json", {"nom": nom, "description": description, **extras})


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
    ville.situer(c, ident)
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
    ville.situer(c, ident)
    return d


# ---------- Plans (le reste est dans plan.py) ----------
def lire_entree(fichier, quoi):
    try:
        return json.loads(sys.stdin.read() if str(fichier) == "-" else Path(fichier).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Erreur(f"{quoi} illisible : {e}")


def lire_plan(fichier):
    plan = lire_entree(fichier, "Plan")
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


def batir(c, ident, nom, description, theme, salles, etages=1, ambiance=None, tirage=None):
    """Crée le lieu et un lieu par étage de plus, chacun avec son plan. Rend le tirage, pour refaire le même."""
    idents = [ident] + [f"{ident}-{n}" for n in range(2, etages + 1)]
    for i in idents:
        verifier_id(i)
        if any((base / "lieux" / f"{i}.json").exists() for base in (c.donnees, c.secrets)):
            raise Erreur(f"Le lieu {i} existe déjà.")
    for essai in range(8):
        graine = tirage if tirage is not None else random.randrange(1, 100000)
        try:
            plans = batisseur.batir(theme, salles, etages, graine, ambiance, idents)
            break
        except Erreur:
            if tirage is not None or essai == 7:
                raise
    for n, (i, p) in enumerate(zip(idents, plans), 1):
        creer(c, i, nom if n == 1 else batisseur.nom_etage(theme, nom, n), description, **({"etage_de": ident} if n > 1 else {}))
        installer_plan(c, i, p)
    return idents, graine


def taille_objet(texte):
    """« Table basse 2 1 » : (texte, l, h). Sans taille : 1 sur 1."""
    mots = texte.split()
    if len(mots) > 2 and mots[-1].isdigit() and mots[-2].isdigit():
        return " ".join(mots[:-2]), int(mots[-2]), int(mots[-1])
    return texte.strip(), 1, 1


def modifier_piece(c, ident, piece, nom=None, sol=None, ambiance=None, objets=(), decors=(), retirer=()):
    """Retouche une pièce sans réécrire le plan. Tout est vérifié avant d'écrire."""
    secret = chemins_plan(c, ident)[0]
    plan = lire_json(secret)
    if not plan:
        raise Erreur(f"{ident} n'a pas de plan.")
    q = next((q for q in plan["pieces"] if q["id"] == piece), None)
    if not q:
        raise Erreur(f"Pièce inconnue : {piece}. Pièces : {', '.join(x['id'] for x in plan['pieces'])}.")
    q.update({k: v for k, v in (("nom", nom), ("sol", sol), ("ambiance", ambiance)) if v is not None})
    for texte in retirer:
        avant = sum(len(plan.get(k, [])) for k in ("obstacles", "decors", "reperes"))
        for k in ("obstacles", "decors", "reperes"):
            plan[k] = [o for o in plan.get(k, []) if o["piece"] != piece or (o.get("texte") or "").casefold() != texte.casefold()]
        if avant == sum(len(plan[k]) for k in ("obstacles", "decors", "reperes")):
            raise Erreur(f"Pas de « {texte} » dans {piece}.")
    entieres = {"x": floor(q["x"]), "y": floor(q["y"]), "l": floor(q["l"]), "h": floor(q["h"])}
    devant = batisseur.seuils({x["id"]: x for x in plan["pieces"]}, plan.get("portes", [])).get(piece, set())
    for liste, cle in ((decors, "decors"), (objets, "obstacles")):
        for texte, l, h in map(taille_objet, liste):
            bloque = {k for o in plan.get("obstacles", []) if o["piece"] == piece
                      for k in batisseur.cases(floor(o["x"]), floor(o["y"]), ceil(o.get("l", 1)), ceil(o.get("h", 1)))}
            reserve = bloque | devant | batisseur.coins(q) | {k for o in plan.get("decors", []) if o["piece"] == piece and o.get("vers")
                                                              for k in batisseur.cases(floor(o["x"]), floor(o["y"]), ceil(o.get("l", 1)), ceil(o.get("h", 1)))}
            place = next((p for ou in "mpc" if (p := batisseur.trouver_place({**q, **entieres}, (texte, l, h, ou), reserve, bloque, devant, random, decor=cle == "decors"))), None)
            if not place:
                raise Erreur(f"Pas la place de poser « {texte} » ({l} × {h}) dans {piece} sans gêner le passage.")
            plan.setdefault(cle, []).append({"piece": piece, **dict(zip("xylh", place)), "texte": texte})
    verifier_plan(plan)
    ecrire_json(secret, plan)
    montrer_plan(c, ident)


def rattacher(c, ident, nom, dans):
    """« lutece/port » : ce lieu est dans ce quartier."""
    cite, _, quartier = dans.partition("/")
    ville.modifier(c, cite, ajouter=(quartier, ident, nom))


def afficher(c):
    vide = True
    for base, nom in ((c.donnees, "connu"), (c.secrets, "secret")):
        for f in sorted((base / "lieux").glob("*.json")):
            if f.name.count(".") > 1:
                continue
            vide, d = False, lire_json(f)
            extras = [t for t, x in (("illustré", d.get("image")), ("carte", d.get("carte")),
                                     ("plan", chemins_plan(c, f.stem)[0].exists()), ("ville", ville.chemins_ville(c, f.stem)[0].exists())) if x]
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
    s.add_argument("--ville", metavar="FICHIER", help="installe aussi sa carte de ville ; « - » : lue sur l'entrée")
    s.add_argument("--dans", metavar="VILLE/QUARTIER")
    s.add_argument("--aller", action="store_true", help="le PJ y est déjà")
    s.add_argument("--piece", help="où il est sur le plan")
    s = sp.add_parser("batir")
    s.add_argument("id")
    s.add_argument("--theme", required=True, choices=list(batisseur.THEMES))
    s.add_argument("--nom", required=True)
    s.add_argument("--description", required=True)
    s.add_argument("--salles", type=int, default=10)
    s.add_argument("--etages", type=int, default=1)
    s.add_argument("--ambiance")
    s.add_argument("--tirage", type=int)
    s.add_argument("--dans", metavar="VILLE/QUARTIER")
    s.add_argument("--aller", action="store_true", help="le PJ y est déjà")
    s = sp.add_parser("modifier")
    s.add_argument("id")
    s.add_argument("piece")
    for option in ("--nom", "--sol", "--ambiance"):
        s.add_argument(option)
    for option in ("--objet", "--decor", "--retirer"):
        s.add_argument(option, action="append", default=[])
    s = sp.add_parser("ville")
    s.add_argument("id")
    s.add_argument("fichier", nargs="?")
    s.add_argument("--tirage", type=int)
    s.add_argument("--decouvrir", nargs="+", default=[])
    s.add_argument("--ici")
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
        cite = ville.verifier_ville(lire_entree(a.ville, "Ville")) if a.ville else None
        if a.dans:
            rattacher(c, a.id, a.nom, a.dans)
        creer(c, a.id, a.nom, a.description)
        if cite:
            ville.installer(c, a.id, cite)
        if plan and (avis := installer_plan(c, a.id, plan)):
            print(avis)
        if a.aller:
            reveler(c, a.id, aller=True)
            entrer(c, a.id, a.piece)
            print(decrire(c, a.id))
        if cite:
            print(ville.decrire(c, a.id, tout=True))
    elif a.cmd == "batir":
        idents, graine = batir(c, a.id, a.nom, a.description, a.theme, a.salles, a.etages, a.ambiance, a.tirage)
        if a.dans:
            rattacher(c, a.id, a.nom, a.dans)
        if a.aller:
            reveler(c, a.id, aller=True)
            entrer(c, a.id)
        print(f"Bâti (--tirage {graine}). D'un étage à l'autre : lieu.py aller {idents[-1]}. Retoucher une pièce : lieu.py modifier.")
        print("\n".join(decrire(c, i, tout=True) for i in idents))
        return
    elif a.cmd == "modifier":
        modifier_piece(c, a.id, a.piece, a.nom, a.sol, a.ambiance, a.objet, a.decor, a.retirer)
        print(decrire(c, a.id, a.piece))
        return
    elif a.cmd == "ville":
        charger(c, a.id)
        if a.fichier:
            ville.installer(c, a.id, lire_entree(a.fichier, "Ville"), a.tirage)
        if a.decouvrir or a.ici:
            ville.modifier(c, a.id, a.decouvrir, a.ici)
        if a.ici:
            reveler(c, a.id, aller=True)
        ville.montrer(c, a.id)
        print(ville.decrire(c, a.id, tout=not a.ici))
        return
    elif a.cmd == "illustrer":
        print(illustrer(c, a.id, a.texte, a.carte, a.refaire))
        return
    elif a.cmd in ("aller", "reveler"):
        reveler(c, a.id, aller=a.cmd == "aller")
        if a.cmd == "aller":
            entrer(c, a.id, a.piece)
            print(decrire(c, a.id) or rappel_scene(c, {"lieu_id": a.id}) or "")
    elif a.cmd == "renommer":
        renommer(c, a.id, a.nom)
    elif a.cmd == "plan":
        if a.fichier and (avis := installer_plan(c, a.id, a.fichier)):
            print(avis)
        if a.decouvrir or a.ici:
            montrer_plan(c, a.id, a.decouvrir, a.ici)
        elif a.fichier and c.lire().get("scenario") and lire_json(c.scenario() / "scenario.json").get("lieu_id") == a.id:
            entrer(c, a.id)
        if not chemins_plan(c, a.id)[0].exists():
            raise Erreur(f"{a.id} n'a pas de plan.")
        print(decrire(c, a.id, tout=not (a.decouvrir or a.ici)))
        return
    afficher(c)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
