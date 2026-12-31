#!/usr/bin/env python3
"""Tient les fiches de la campagne en cours. QUI = 'pj' ou l'identifiant d'un PNJ.

  fiche.py ajuster QUI JAUGE=N…  exemple : ajuster pj sante=-3
  fiche.py compteur QUI NOM N    munitions, charges… : 6/6 fixe, -1 dépense, +2 ajoute ; --nuit : rendu par une nuit de repos
  fiche.py bonus QUI "Tir à bout portant" toucher=1 degats=1 [--arme Arc] [--genre distance] [--distance-max 9]
                                 [--contre gobelin,orque] [--avantage] [--au-choix] [--options "--sournoise 1d6"]
                                 don ou pouvoir que des.py ajoute seul quand ses conditions sont remplies ;
                                 --au-choix : seulement avec --cas "Nom" ; --retirer pour l'ôter
  fiche.py recuperation QUI "Anneau de vitalité" pv=+2 [--par nuit|jour|heure|6h] [--repos] [--pendant 3j]
                                 bonus compté quand le temps passe : pv=+2 en plus par nuit (ou autre période ; --repos : de repos),
                                 pp=x2 double ce que le jeu rend, jet=+2 aide les jets de guérison ; --retirer pour l'ôter
  fiche.py etat QUI
  fiche.py modeles               fiches types du jeu et de la campagne : des points de départ, pas une limite
  fiche.py modele ID FICHIER     ajoute à la campagne une fiche type ({"nom", "source", "fiche"} en JSON ; - : entrée standard)
  fiche.py creer ID --modele garde --nom "Tobie Rusk" [--description "…"] [--avec ca.totale=16 pv.max=11 …]
                                 fiche d'un PNJ nommé, rangée côté MJ ; le reste vient du modèle
  fiche.py reveler ID            PNJ rencontré : sa fiche et son portrait passent côté joueur
  fiche.py note "Texte"          journal du scénario en cours, visible sur le site
  fiche.py valider               contrôle toutes les fiches, portraits compris

Les jauges disponibles sont définies par le jeu (jeux/JEU/jeu.json, « jauges »).
"""
import argparse
import copy
import json
import re
import shlex
import shutil
import sys
from pathlib import Path

from commun import Campagne, Erreur, ecrire_json, lire_json, maintenant, verifier_id


def lire_champ(f, chemin):
    for cle in chemin.split("."):
        f = f.get(cle) if isinstance(f, dict) else None
    return f


def ecrire_champ(f, chemin, valeur):
    *parents, cle = chemin.split(".")
    for p in parents:
        f = f.setdefault(p, {})
    f[cle] = valeur


def modeles(c):
    """Fiches types du jeu, puis celles que le MJ a ajoutées à la campagne (côté MJ)."""
    return {**c.jeu.modeles, **lire_json(c.secrets / "modeles.json", {})}


def ajouter_modele(c, ident, m):
    verifier_id(ident)
    if not isinstance(m, dict) or not m.get("nom") or not isinstance(m.get("fiche"), dict):
        raise Erreur('Modèle attendu : {"nom": "Ogre", "source": "…", "fiche": {…}}.')
    f = instancier(c.jeu, ident, connus={ident: m})
    vie = c.jeu.manifeste.get("jauges", {}).get(c.jeu.manifeste.get("jauge_astre"), {})
    if vie.get("max") and not lire_champ(f, vie["max"]):
        raise Erreur(f"Le modèle doit donner {vie['max']} ({vie['nom']}).")
    propres = lire_json(c.secrets / "modeles.json", {})
    ecrire_json(c.secrets / "modeles.json", {**propres, ident: m})
    return f


def paires(textes):
    if faux := [x for x in textes if "=" not in x]:
        raise Erreur(f"Format attendu : champ=valeur, et non {faux[0]!r}.")
    return [x.split("=", 1) for x in textes]


# Champs de tout PNJ, dans tous les jeux, et une valeur qui en donne le type.
SUIVI = {"cercle": "", "importance": 1, "relation": "", "lieu": ""}


def instancier(jeu, modele, nom=None, changements=(), connus=None):
    """Fiche neuve tirée d'un modèle du jeu, jauges pleines. changements : [("ca.totale", "16")]."""
    connus = jeu.modeles if connus is None else connus
    if modele not in connus:
        raise Erreur(f"Modèle inconnu : {modele}. Modèles : {', '.join(connus) or 'aucun'}. En ajouter un : fiche.py modele.")
    m = connus[modele]
    f = {"nom": nom or m["nom"], **copy.deepcopy(m["fiche"])}
    for chemin, valeur in changements:
        avant = lire_champ(f, chemin)
        if avant is None and chemin in SUIVI:   # son lien avec le PJ : aucun modèle ne le donne
            avant = SUIVI[chemin]
        if avant is None and chemin in jeu.manifeste.get("requis", []):
            avant = ""   # exigé par le jeu, mais que le modèle ne peut pas deviner
        if avant is None or isinstance(avant, (dict, list)):
            raise Erreur(f"« {chemin} » n'est pas une valeur simple du modèle {modele}.")
        if isinstance(avant, int):
            if not re.fullmatch(r"[+-]?\d+", valeur):
                raise Erreur(f"{chemin} : nombre attendu.")
            valeur = int(valeur)
        ecrire_champ(f, chemin, valeur)
    for jauge in jeu.manifeste.get("jauges", {}).values():
        maxi = lire_champ(f, jauge["max"]) if jauge.get("max") else None
        if maxi is not None:
            ecrire_champ(f, jauge["valeur"], maxi)
    if err := jeu.appeler("controler", f, defaut=[]):
        raise Erreur("Fiche incorrecte : " + " ; ".join(err))
    return f


def creer(c, ident, modele, nom, description=None, changements=()):
    """Fiche d'un PNJ nommé, côté MJ jusqu'à « reveler »."""
    chemin = c.secrets / "pnj" / f"{verifier_id(ident)}.json"
    if ident == "pj" or chemin.exists() or c.fiche_connue(ident).exists():
        raise Erreur(f"« {ident} » a déjà une fiche.")
    f = {"type": "pnj", **instancier(c.jeu, modele, nom, changements, modeles(c))}
    if description:
        f["description"] = description
    if f.get("cercle") not in (None, *CERCLES) or f.get("importance") not in (None, 1, 2, 3, 4, 5):
        raise Erreur(f"cercle : {', '.join(CERCLES)} ; importance : de 1 à 5.")
    ecrire_json(chemin, f)
    return f


def ajuster(jeu, f, cle, delta):
    """Modifie une jauge de la fiche en mémoire. Lève Erreur si c'est impossible."""
    jauge = jeu.manifeste.get("jauges", {}).get(cle)
    if not jauge:
        raise Erreur(f"Jauge inconnue : {cle}. Jauges : {', '.join(jeu.manifeste.get('jauges', {}))}.")
    if not isinstance(delta, int) or isinstance(delta, bool):
        raise Erreur(f"{cle} : nombre entier attendu.")
    valeur = lire_champ(f, jauge["valeur"])
    maxi = lire_champ(f, jauge["max"]) if jauge.get("max") else None
    if jauge.get("max") and not (isinstance(valeur, int) and isinstance(maxi, int)):
        raise Erreur(f"{f['nom']} n'a pas de jauge « {jauge['nom']} ».")
    valeur = valeur or 0
    nouveau = valeur + delta
    if jauge.get("debordement"):
        # La perte en trop est comptée à part (points de vie négatifs) ; une guérison la résorbe d'abord.
        nouveau -= lire_champ(f, jauge["debordement"]) or 0
        ecrire_champ(f, jauge["debordement"], max(0, -nouveau))
        if jauge.get("stable") and delta:
            # Un soin arrête la chute ; une nouvelle blessure la relance.
            ecrire_champ(f, jauge["stable"], delta > 0 and nouveau < 0)
        nouveau = max(0, nouveau)
    if nouveau < 0:
        # Une dépense impossible est refusée ; une perte subie s'arrête à zéro.
        if not jauge.get("perte_bornee"):
            raise Erreur(f"Impossible : {f['nom']} n'a que {valeur} en {jauge['nom']}.")
        nouveau = 0
    if maxi is not None:
        nouveau = min(nouveau, maxi)
    ecrire_champ(f, jauge["valeur"], nouveau)
    if jauge.get("cumul") and delta > 0:
        ecrire_champ(f, jauge["cumul"], (lire_champ(f, jauge["cumul"]) or 0) + delta)


def valeurs(jeu, f):
    """Jauges présentes sur la fiche : {cle: [valeur, max ou None]}."""
    sortie = {}
    for cle, j in jeu.manifeste.get("jauges", {}).items():
        v = lire_champ(f, j["valeur"])
        if v is not None:
            sortie[cle] = [v, lire_champ(f, j["max"]) if j.get("max") else None]
    return sortie


def etat(jeu, f):
    noms = jeu.manifeste.get("jauges", {})
    s = f"{f['nom']} : " + ", ".join(f"{noms[c]['nom']} {v}" + (f"/{m}" if m is not None else "")
                                    for c, (v, m) in valeurs(jeu, f).items())
    alerte = jeu.appeler("presentation", f, defaut={}).get("alerte")
    return s + (f" - {alerte}" if alerte else "")


def compter(f, nom, valeur):
    """Compteur libre d'une fiche, par exemple les munitions d'une arme."""
    compteurs = f.setdefault("compteurs", {})
    m = re.fullmatch(r"(\d+)/(\d+)", valeur)
    if m and int(m[1]) <= int(m[2]):
        compteurs[nom] = {**compteurs.get(nom, {}), "reste": int(m[1]), "max": int(m[2])}
        return
    if not re.fullmatch(r"[+-]\d+", valeur):
        raise Erreur("Valeur attendue : 6/6, -1 ou +2.")
    if nom not in compteurs:
        raise Erreur(f"Compteur inconnu : {nom}. Le créer avec une valeur comme 6/6.")
    x = compteurs[nom]
    if x["reste"] + int(valeur) < 0:
        raise Erreur(f"Impossible : {nom} n'a plus que {x['reste']}.")
    x["reste"] = min(x["max"], x["reste"] + int(valeur))


def poser_bonus(f, nom, valeurs, conditions, options=None):
    """Bonus conditionnel d'une fiche, lu par tactique.py. Remplace celui du même nom."""
    b = {"nom": nom}
    for cle, v in valeurs:
        if cle not in ("toucher", "degats") or not re.fullmatch(r"[+-]?\d+", v):
            raise Erreur("Valeurs attendues : toucher=1 degats=2.")
        b[cle] = int(v)
    if options:
        b["options"] = shlex.split(options)
    if len(b) == 1:
        raise Erreur("Dire ce que donne ce bonus : toucher=1, degats=2 ou --options.")
    if si := {k: v for k, v in conditions.items() if v}:
        b["si"] = si
    f["bonus"] = [x for x in f.get("bonus", []) if x["nom"] != nom] + [b]


def poser_recuperation(jeu, f, nom, valeurs, par="nuit", repos=False, fin=None):
    """Bonus de récupération, lu par recuperation.py. Remplace celui du même nom."""
    import temps
    b = {"nom": nom, "gains": {}, "fois": {}}
    for cle, v in valeurs:
        if cle != "jet" and cle not in jeu.manifeste.get("jauges", {}):
            raise Erreur(f"Jauge inconnue : {cle}. Jauges : {', '.join(jeu.manifeste.get('jauges', {}))}, ou jet.")
        if cle != "jet" and re.fullmatch(r"x[2-9]", v):
            b["fois"][cle] = int(v[1:])
        elif re.fullmatch(r"[+-]?\d+", v) and int(v):
            if cle == "jet":
                b["jet"] = int(v)
            else:
                b["gains"][cle] = int(v)
        else:
            raise Erreur("Valeurs attendues : pv=+2, pp=x2 ou jet=+2.")
    b = {k: v for k, v in b.items() if v}
    if len(b) == 1:
        raise Erreur("Dire ce que donne ce bonus : pv=+2, pp=x2 ou jet=+2.")
    if "gains" in b:
        b["par"] = "nuit" if par == "nuit" else temps.duree({"jour": "1j", "heure": "1h"}.get(par, par))
        if not b["par"]:
            raise Erreur("--par : nuit, jour, heure ou une durée comme 6h.")
        if repos:
            b["repos"] = True
    if fin is not None:
        b["fin"] = fin
    f["recuperation"] = [x for x in f.get("recuperation", []) if x["nom"] != nom] + [b]


def noter(c, dossier, texte):
    """Ajoute au journal d'un scénario, daté dans l'univers si le temps est suivi."""
    from temps import presenter
    s = lire_json(dossier / "scenario.json")
    s.setdefault("journal", []).append(
        {"moment": (presenter(c) or {}).get("texte"), "date": maintenant().isoformat(timespec="minutes"),
         "chapitre": (s.get("chapitre") or {}).get("numero"), "texte": texte})
    ecrire_json(dossier / "scenario.json", s)


def marquer_scenario(campagne, f):
    """Retient dans quels scénarios un PNJ apparaît."""
    actif = campagne.lire().get("scenario")
    if actif and actif not in f.setdefault("scenarios", []):
        f["scenarios"].append(actif)


def reveler(c, ident):
    chemin, f = c.charger_fiche(ident)
    cible = c.fiche_connue(ident)
    if {"secret", "secrets"} & set(f):
        raise Erreur("La fiche contient un champ « secret » : le déplacer dans l'intrigue d'abord.")
    marquer_scenario(c, f)
    portrait = f.get("portrait")
    if chemin != cible and portrait and Path(portrait).stem != ident:  # fiche copiée d'un autre personnage
        siennes = sorted((c.secrets / "portraits").glob(f"{ident}.*"))
        portrait = f["portrait"] = siennes[0].name if siennes else None
    ecrire_json(cible, f)
    if chemin == cible:
        return f"{f['nom']} est déjà connu du joueur ; présence notée dans le scénario en cours."
    if portrait and (c.secrets / "portraits" / portrait).exists():
        (c.donnees / "portraits").mkdir(parents=True, exist_ok=True)
        # Pas rename : donnees/ et secrets/ peuvent être sur deux disques (volumes Docker).
        shutil.move(c.secrets / "portraits" / portrait, c.donnees / "portraits" / portrait)
    chemin.unlink()
    return f"{f['nom']} apparaît maintenant sur le site."


# Classement des PNJ sur le site, du plus proche au plus hostile.
CERCLES = ("proche", "allie", "connaissance", "adversaire")


def controler(jeu, ident, f, base):
    """Défauts d'une fiche : contrôles communs puis ceux du jeu."""
    err = [f"champ « {c} » manquant" for c in ["nom", *jeu.manifeste.get("requis", [])] if not f.get(c)]
    for cle, (v, m) in valeurs(jeu, f).items():
        if not isinstance(v, int) or v < 0 or (m is not None and (not isinstance(m, int) or v > m)):
            err.append(f"jauge {cle} incorrecte : {v} / {m}")
    err += jeu.appeler("controler", f, defaut=[])
    if f.get("cercle") not in (None, *CERCLES):
        err.append(f"cercle inconnu : {f['cercle']} (attendu : {', '.join(CERCLES)})")
    if f.get("importance") not in (None, 1, 2, 3, 4, 5):
        err.append("importance attendue : de 1 (passage) à 5 (central)")
    p = f.get("portrait")
    if not p or not (base / "portraits" / p).is_file():
        err.append(f"portrait manquant : python3 outils/portrait.py {ident} \"description en anglais\"")
    elif Path(p).stem != ident:
        err.append(f"« portrait » désigne l'image d'un autre ({p}) : attendu {ident}{Path(p).suffix}")
    return err


def valider(c):
    a_voir, total = [], 0
    pj = lire_json(c.fiche_connue("pj"))
    if pj:
        a_voir.append(("pj", pj, c.donnees))
    for base in (c.donnees, c.secrets):
        a_voir += [(x.stem, lire_json(x), base) for x in sorted((base / "pnj").glob("*.json"))]
    for ident, f, base in a_voir:
        err = controler(c.jeu, ident, f, base)
        total += len(err)
        print(f"{'[!]' if err else '[ok]'} {ident} : {f.get('nom', '?')}")
        for x in err:
            print("     -", x)
    if not a_voir:
        print("Aucune fiche pour le moment.")
    return 1 if total else 0


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("ajuster")
    s.add_argument("qui")
    s.add_argument("jauges", nargs="+", metavar="JAUGE=N")
    s = sp.add_parser("compteur")
    s.add_argument("qui")
    s.add_argument("nom")
    s.add_argument("valeur")
    s.add_argument("--nuit", action="store_true", help="rendu entier après une nuit de repos")
    s = sp.add_parser("bonus")
    s.add_argument("qui")
    s.add_argument("nom")
    s.add_argument("valeurs", nargs="*", metavar="toucher=N degats=N")
    s.add_argument("--arme")
    s.add_argument("--genre", choices=["melee", "distance"])
    s.add_argument("--distance-max", type=float)
    s.add_argument("--contre", help="natures de cible, séparées par des virgules")
    s.add_argument("--avantage", action="store_true", help="cible qui se défend mal : prise en tenaille, au dépourvu…")
    s.add_argument("--au-choix", action="store_true")
    s.add_argument("--options", help="arguments à ajouter à des.py")
    s.add_argument("--retirer", action="store_true")
    s = sp.add_parser("recuperation")
    s.add_argument("qui")
    s.add_argument("nom")
    s.add_argument("valeurs", nargs="*", metavar="JAUGE=+N JAUGE=x2 jet=+N")
    s.add_argument("--par", default="nuit")
    s.add_argument("--repos", action="store_true", help="ne compter que le temps de repos")
    s.add_argument("--pendant", help="durée du bonus, à partir de maintenant")
    s.add_argument("--retirer", action="store_true")
    sp.add_parser("modeles")
    s = sp.add_parser("creer")
    s.add_argument("qui")
    s.add_argument("--modele", required=True)
    s.add_argument("--nom", required=True)
    s.add_argument("--description", help="lue par le joueur une fois le PNJ révélé")
    s.add_argument("--avec", nargs="+", default=[], metavar="CHAMP=VALEUR")
    s = sp.add_parser("modele")
    s.add_argument("qui")
    s.add_argument("fichier")
    sp.add_parser("reveler").add_argument("qui")
    sp.add_parser("etat").add_argument("qui")
    sp.add_parser("note").add_argument("texte")
    sp.add_parser("valider")
    a = p.parse_args()
    c = Campagne("active")
    if a.cmd == "ajuster":
        chemin, f = c.charger_fiche(a.qui)
        for x in a.jauges:
            m = re.fullmatch(r"([a-z_]+)=([+-]?\d+)", x)
            if not m:
                raise Erreur(f"Format attendu : jauge=nombre, et non {x!r}.")
            ajuster(c.jeu, f, m[1], int(m[2]))
        ecrire_json(chemin, f)
        print(etat(c.jeu, f))
    elif a.cmd == "compteur":
        chemin, f = c.charger_fiche(a.qui)
        compter(f, a.nom, a.valeur)
        if a.nuit:
            f["compteurs"][a.nom]["nuit"] = True
        ecrire_json(chemin, f)
        print(f"{f['nom']}, {a.nom} : {f['compteurs'][a.nom]['reste']}/{f['compteurs'][a.nom]['max']}")
    elif a.cmd == "bonus":
        chemin, f = c.charger_fiche(a.qui)
        if a.retirer:
            if not any(b["nom"] == a.nom for b in f.get("bonus", [])):
                raise Erreur(f"Pas de bonus « {a.nom} ». Présents : {', '.join(b['nom'] for b in f.get('bonus', [])) or 'aucun'}.")
            f["bonus"] = [b for b in f["bonus"] if b["nom"] != a.nom]
        else:
            poser_bonus(f, a.nom, paires(a.valeurs), {
                "arme": a.arme, "genre": a.genre, "distance_max": a.distance_max, "avantage": a.avantage, "au_choix": a.au_choix,
                "contre": [x.strip() for x in (a.contre or "").split(",") if x.strip()]}, a.options)
        ecrire_json(chemin, f)
        print(f"{f['nom']} : {', '.join(b['nom'] for b in f['bonus']) or 'aucun bonus'}")
    elif a.cmd == "recuperation":
        import temps
        chemin, f = c.charger_fiche(a.qui)
        if a.retirer:
            if not any(b["nom"] == a.nom for b in f.get("recuperation", [])):
                raise Erreur(f"Pas de bonus de récupération « {a.nom} ». Présents : {', '.join(b['nom'] for b in f.get('recuperation', [])) or 'aucun'}.")
            f["recuperation"] = [b for b in f["recuperation"] if b["nom"] != a.nom]
        else:
            fin = temps.exiger(c)["instant"] + temps.duree(a.pendant) if a.pendant else None
            poser_recuperation(c.jeu, f, a.nom, paires(a.valeurs), a.par, a.repos, fin)
        ecrire_json(chemin, f)
        print(f"{f['nom']}, récupération : {', '.join(b['nom'] for b in f['recuperation']) or 'aucun bonus'}")
    elif a.cmd == "modeles":
        for ident, m in modeles(c).items():
            print(f"{ident} : {m['nom']} ({m.get('source', 'sans source')})")
        print("Rien d'approchant ? En ajouter un à la campagne : fiche.py modele ID FICHIER.json (voir le mj.md du jeu).")
    elif a.cmd == "modele":
        try:
            m = json.loads(sys.stdin.read() if a.fichier == "-" else Path(a.fichier).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Erreur(f"Modèle illisible : {e}")
        ajouter_modele(c, a.qui, m)
        print(f"{m['nom']} : modèle ajouté à la campagne. combat.py ajouter {a.qui} --modele {a.qui}")
    elif a.cmd == "creer":
        f = creer(c, a.qui, a.modele, a.nom, a.description, paires(a.avec))
        print(f"{f['nom']} : fiche créée côté MJ. Portrait : python3 outils/portrait.py {a.qui} \"description en anglais\"")
        for x in controler(c.jeu, a.qui, f, c.secrets):
            print("-", x)
    elif a.cmd == "reveler":
        print(reveler(c, a.qui))
    elif a.cmd == "etat":
        print(etat(c.jeu, c.charger_fiche(a.qui)[1]))
    elif a.cmd == "note":
        noter(c, c.scenario(), a.texte)
        print("Noté.")
    else:
        return valider(c)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
