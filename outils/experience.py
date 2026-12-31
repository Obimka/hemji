#!/usr/bin/env python3
"""Compte l'expérience d'après le barème du jeu (jeu.json, « experience »). Le MJ coche, l'outil additionne et écrit.

  experience.py                              barème du jeu, adversaires vaincus en attente, derniers gains
  experience.py pj CASE CASE=N …             exemple : experience.py pj survie objectifs role=2
                                             CASE=N : nombre de fois, ou de points si le barème donne une fourchette
           --participants 2                  entre combien se partage ce qui se partage (sinon : PJ et alliés des combats)
           --bonus N "raison"                points hors barème, à ton jugement
           --essai                           montrer le calcul sans rien écrire
           --encore                          deuxième gain dans le même chapitre
  experience.py pj --total N                 corriger un total tenu secret
"""
import argparse
import json
import re
import sys

from commun import Campagne, Erreur, ecrire_json, lire_json
from fiche import ajuster, valeurs


def fichier(c):
    return c.secrets / "experience.json"


def lire_etat(c):
    return {"vaincus": [], "gains": [], "totaux": {}, **(lire_json(fichier(c)) or {})}


def bareme(jeu):
    b = jeu.manifeste.get("experience")
    if not b:
        raise Erreur("Ce jeu n'a pas de barème d'expérience : suivre son REGLES.md.")
    return b


def retenir_vaincus(c, combattants):
    """À la fin d'un combat : [(nom, fiche, camp, hors de combat)]. Garde ce que valent les ennemis battus ou en fuite."""
    if not getattr(c.jeu.module, "valeur_vaincu", None):
        return []
    allies = max(1, sum(camp == "allié" for _, _, camp, _ in combattants))
    battus = [(nom, c.jeu.appeler("valeur_vaincu", f)) for nom, f, camp, hors in combattants if camp == "ennemi" and hors]
    e, lignes = lire_etat(c), []
    for nom, v in battus:
        if v is None:
            lignes.append(f"{nom} : valeur inconnue, à ajouter soi-même à la fin du chapitre.")
        else:
            e["vaincus"].append({"nom": nom, "valeur": v, "allies": allies})
    if connus := [f"{nom} ({v})" for nom, v in battus if v is not None]:
        ecrire_json(fichier(c), e)
        lignes.append(f"Retenus pour l'expérience : {', '.join(connus)}. À la fin du chapitre : experience.py pj vaincus")
    return lignes


def lire_case(b, texte):
    nom, _, n = texte.partition("=")
    regle = b["cases"].get(nom)
    if not regle:
        raise Erreur(f"Case inconnue : {nom}. Barème : {', '.join(b['cases'])}.")
    return nom, regle, n


def compter(c, f, b, cases, participants=None, bonus=()):
    """[(jauge, points, explication)] et vrai si les adversaires en attente sont comptés."""
    lignes, vus, vaincus = [], set(), False
    for texte in cases:
        nom, regle, n = lire_case(b, texte)
        if nom in vus and not regle.get("calcul"):
            raise Erreur(f"Case donnée deux fois : {nom}. Pour la compter deux fois : {nom}=2, si le barème le permet.")
        vus.add(nom)
        jauge = regle.get("jauge", b.get("jauge"))
        if regle.get("calcul"):
            attente = lire_etat(c)["vaincus"] if nom == "vaincus" else []
            if nom == "vaincus" and not attente:
                raise Erreur("Aucun adversaire vaincu en attente.")
            vaincus |= nom == "vaincus"
            points, detail = c.jeu.appeler("points_experience", f, nom, n, participants, attente)
        elif "min" in regle:
            if not re.fullmatch(r"[+-]?\d+", n) or not regle["min"] <= int(n) <= regle["max"]:
                raise Erreur(f"{nom} : de {regle['min']} à {regle['max']} points, par exemple {nom}={regle['max']}.")
            points, detail = int(n), ""
        else:
            fois = int(n) if n.isdigit() else 1 if not n else 0
            if not 1 <= fois <= regle.get("fois", 1):
                raise Erreur(f"{nom} : {regle.get('fois', 1)} fois au plus.")
            points, detail = regle["points"] * fois, f"{fois} fois" if fois > 1 else ""
        lignes.append((jauge, points, regle["nom"] + (f" ({detail})" if detail else "")))
    if bonus:
        if not re.fullmatch(r"[+-]?\d+", bonus[0]) or not bonus[1].strip():
            raise Erreur('--bonus demande un nombre et une raison : --bonus 2 "a sauvé la partie".')
        lignes.append((b.get("jauge"), int(bonus[0]), bonus[1].strip()))
    total, maxi = sum(n for j, n, _ in lignes if j == b.get("jauge")), b.get("max")
    if maxi and total > maxi:
        lignes.append((b.get("jauge"), maxi - total, f"le barème s'arrête à {maxi}"))
    return lignes, vaincus


def gagner(c, qui, cases, participants=None, bonus=(), essai=False, encore=False):
    b, e = bareme(c.jeu), lire_etat(c)
    chemin, f = c.charger_fiche(qui)
    scenario = c.lire().get("scenario")
    chapitre = (lire_json(c.scenario() / "scenario.json").get("chapitre") or {}).get("numero") if scenario else None
    if b.get("une_fois", True) and not (essai or encore):
        if any((g["qui"], g["scenario"], g["chapitre"]) == (qui, scenario, chapitre) for g in e["gains"]):
            raise Erreur("Expérience déjà donnée pour ce chapitre. Un gain de plus : --encore.")
    lignes, vaincus = compter(c, f, b, cases, participants, bonus)
    sortie = [f"{n:+d} {texte}" for _, n, texte in lignes]
    totaux = {}
    for jauge, n, _ in lignes:
        totaux[jauge] = totaux.get(jauge, 0) + n
    noms = c.jeu.manifeste.get("jauges", {})
    for jauge, n in totaux.items():
        if b.get("secret") and jauge == b.get("jauge"):
            e["totaux"][qui] = e["totaux"].get(qui, 0) + n
            sortie.append(f"=> {n:+d}, total {e['totaux'][qui]} : SECRET, le joueur ne reçoit qu'une appréciation.")
        else:
            ajuster(c.jeu, f, jauge, n)
            sortie.append(f"=> {noms[jauge]['nom']} {n:+d}, maintenant {valeurs(c.jeu, f)[jauge][0]}")
    sortie += c.jeu.appeler("apres_experience", f, defaut=[]) or []
    if essai:
        return [*sortie, "Essai : rien n'est écrit."]
    ecrire_json(chemin, f)
    e["gains"].append({"qui": qui, "scenario": scenario, "chapitre": chapitre, "points": {str(k): v for k, v in totaux.items()},
                       "detail": [t for _, _, t in lignes]})
    if vaincus:
        e["vaincus"] = []
    ecrire_json(fichier(c), e)
    return sortie


def afficher(c):
    b, e = bareme(c.jeu), lire_etat(c)
    print(b.get("quand", "À la fin d'un chapitre."))
    for nom, r in b["cases"].items():
        jauge = f", en {c.jeu.manifeste['jauges'][r['jauge']]['nom']}" if r.get("jauge") else ""
        valeur = r["calcul"] if r.get("calcul") else f"{nom}=N, de {r['min']} à {r['max']}" if "min" in r else f"{r['points']}" + (f" ; {nom}=N, {r['fois']} fois au plus" if r.get("fois", 1) > 1 else "")
        print(f"  {nom} : {r['nom']} ({valeur}{jauge})")
    if b.get("max"):
        print(f"  Maximum : {b['max']}.")
    if e["vaincus"]:
        print("Vaincus en attente :", ", ".join(f"{v['nom']} ({v['valeur']})" for v in e["vaincus"]))
    for g in e["gains"][-3:]:
        print(f"Déjà donné à {g['qui']}, {g['scenario']}, chapitre {g['chapitre']} : {json.dumps(g['points'], ensure_ascii=False)}")


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("qui", nargs="?")
    p.add_argument("cases", nargs="*")
    p.add_argument("--participants", type=int)
    p.add_argument("--bonus", nargs=2, default=(), metavar=("N", "RAISON"))
    p.add_argument("--essai", action="store_true")
    p.add_argument("--encore", action="store_true")
    p.add_argument("--total", type=int)
    a = p.parse_args(argv)
    c = Campagne("active")
    if a.participants is not None and a.participants < 1:
        raise Erreur("--participants : 1 ou plus.")
    if not a.qui:
        return afficher(c)
    if a.total is not None:
        if not bareme(c.jeu).get("secret"):
            raise Erreur("Ce total est sur la fiche : fiche.py ajuster.")
        c.charger_fiche(a.qui)
        e = lire_etat(c)
        e["totaux"][a.qui] = a.total
        ecrire_json(fichier(c), e)
        print(f"Total secret : {a.total}.")
        return None
    if not a.cases and not a.bonus:
        raise Erreur("Dire quelles cases cocher. Barème : experience.py")
    print("\n".join(gagner(c, a.qui, a.cases, a.participants, a.bonus, a.essai, a.encore)))


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
