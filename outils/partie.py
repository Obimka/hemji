#!/usr/bin/env python3
"""Gère les campagnes et leurs scénarios.

  partie.py                                      campagnes, scénario en cours, fichiers utiles
  partie.py campagne ID --titre T [--jeu JEU] [--ton "…"] [--eviter "sujet, sujet"]
                    [--clemence clément|équilibré|rude]    ce que coûte une défaite ; sans précision : celle du jeu
                                                 crée une campagne et la choisit
  partie.py scenario ID --titre T                crée un scénario dans la campagne en cours
  partie.py reprendre CAMPAGNE [SCENARIO]        change de campagne ou de scénario
  partie.py clore [terminé|abandonné] [--forcer] clôt le scénario en cours ; terminé : refuse s'il manque le
                                                 résumé ou le récit du dernier chapitre (sauf --forcer)
  partie.py pretire NOM                          donne au joueur un personnage prêt à jouer
  partie.py compagnon NOM… [--relation "…"]      un personnage prêt à jouer accompagne le joueur : fiche et portrait de PNJ
"""
import argparse
import shutil
import sys

import fiche
from commun import (CLEMENCES, RACINE, RESERVES, Campagne, Erreur, Jeu, dossiers, ecrire_json, id_active,
                    lire_json, liste_campagnes, liste_jeux, verifier_id)


def nouvel_id(ident):
    if verifier_id(ident) in RESERVES:
        raise Erreur(f"« {ident} » est réservé : choisir un autre identifiant.")
    return ident


def creer_campagne(ident, titre, jeu=None, ton="", eviter="", clemence=None):
    nouvel_id(ident)
    if ident in liste_campagnes():  # unique, tous jeux confondus
        raise Erreur(f"La campagne {ident} existe déjà.")
    jeux = liste_jeux()
    if not jeu and len(jeux) != 1:
        raise Erreur(f"Préciser --jeu : {', '.join(jeux)}.")
    jeu = Jeu(jeu or jeux[0])
    donnees, secrets = dossiers()
    ecrire_json(donnees / jeu.id / ident / "campagne.json", {"titre": titre, "jeu": jeu.id, "scenario": None, "resume": "",
                                                      "cadre": {"ton": ton, "eviter": [x.strip() for x in eviter.split(",") if x.strip()],
                                                                **({"clemence": clemence} if clemence else {})}})
    (secrets / jeu.id / ident / "pnj").mkdir(parents=True, exist_ok=True)
    ecrire_json(donnees / "actif.json", {"campagne": ident})
    return Campagne(ident)


def choisir_scenario(c, ident):
    d = c.lire()
    d["scenario"] = ident
    ecrire_json(c.fichier, d)


def creer_scenario(c, ident, titre):
    dossier = c.donnees / "scenarios" / nouvel_id(ident)
    if dossier.exists():
        raise Erreur(f"Le scénario {ident} existe déjà.")
    actuel = c.lire().get("scenario")
    if actuel:
        raise Erreur(f"Le scénario {actuel} est en cours : le clore d'abord avec « partie.py clore ».")
    numero = max((s.get("numero", 0) for s, _ in c.scenarios()), default=0) + 1
    ecrire_json(dossier / "scenario.json", {
        "titre": titre, "numero": numero, "etat": "en cours", "date_univers": "", "lieu": "",
        "chapitre": {"numero": 1, "titre": ""}, "scene": "", "objectifs": [], "resume": "", "journal": []})
    (c.secrets / "scenarios" / ident / "notes").mkdir(parents=True, exist_ok=True)
    choisir_scenario(c, ident)
    return dossier


def changer_etat(dossier, etat):
    s = lire_json(dossier / "scenario.json")
    s["etat"] = etat
    ecrire_json(dossier / "scenario.json", s)


def manques(dossier):
    """Ce qui reste à faire avant de clore un scénario terminé."""
    s = lire_json(dossier / "scenario.json")
    recit = f"chapitre-{(s.get('chapitre') or {}).get('numero') or 1:02d}.md"
    return [m for m, absent in (
        (f"le récit du dernier chapitre (chroniques/{recit}, par le chroniqueur)", not (dossier / "chroniques" / recit).exists()),
        ("le résumé du scénario (PATCH /scenarios/actif, « resume »)", not s.get("resume"))) if absent]


def clore(c, etat="terminé", forcer=False):
    dossier = c.scenario()
    if etat == "terminé" and not forcer and (reste := manques(dossier)):
        raise Erreur(f"Scénario non clos, il manque : {' ; '.join(reste)}. Fais-le, puis relance (ou --forcer).")
    changer_etat(dossier, etat)
    choisir_scenario(c, None)


def reprendre(ident, scenario=None):
    c = Campagne(ident)
    if scenario:
        changer_etat(c.scenario(scenario), "en cours")
        choisir_scenario(c, scenario)
    ecrire_json(dossiers()[0] / "actif.json", {"campagne": c.id})
    return c


def donner_pretire(c, nom):
    source = c.jeu.dossier / "pretires" / verifier_id(nom)
    if not (source / "personnage.json").is_file():
        raise Erreur(f"Personnage inconnu : {nom}.")
    if (c.donnees / "personnage.json").exists():
        raise Erreur("La campagne a déjà un personnage joueur.")
    shutil.copytree(source, c.donnees, dirs_exist_ok=True)


def ajouter_compagnon(c, nom, relation):
    """Un personnage prêt à jouer devient un PNJ connu du joueur, qui fait route avec lui."""
    source = c.jeu.dossier / "pretires" / verifier_id(nom)
    f = lire_json(source / "personnage.json")
    if not f:
        raise Erreur(f"Personnage inconnu : {nom}.")
    if f["nom"] == (lire_json(c.fiche_connue("pj")) or {}).get("nom"):
        raise Erreur(f"{f['nom']} est déjà le personnage du joueur.")
    if c.fiche_connue(nom).exists() or (c.secrets / "pnj" / f"{nom}.json").exists():
        raise Erreur(f"{f['nom']} est déjà dans la campagne.")
    image = source / "portraits" / (f.get("portrait") or "pj.jpg")
    if image.is_file():
        (c.donnees / "portraits").mkdir(parents=True, exist_ok=True)
        f["portrait"] = nom + image.suffix
        shutil.copyfile(image, c.donnees / "portraits" / f["portrait"])
    else:
        f["portrait"] = None
    f.update(type="pnj", cercle="proche", importance=4, statut="vivant", relation=relation)
    fiche.marquer_scenario(c, f)
    ecrire_json(c.fiche_connue(nom), f)
    return f["nom"]


def court(chemin):
    return chemin.relative_to(RACINE) if chemin.is_relative_to(RACINE) else chemin


def afficher():
    campagnes, active = liste_campagnes(), id_active()
    print("Jeux :", ", ".join(f"{Jeu(j).manifeste['nom']} ({j})" for j in liste_jeux()) or "aucun")
    if not campagnes:
        print("Aucune campagne. En créer une : partie.py campagne ID --titre \"Titre\"")
        return
    for ident in campagnes:
        c = Campagne(ident)
        d = c.lire()
        print(f"\n{'[en cours] ' if ident == active else ''}{d['titre']} ({ident}), {c.jeu.manifeste['nom']}")
        for s, dossier in c.scenarios():
            print(f"  {s['numero']}. {s['titre']} ({dossier.name}) : {s['etat']}")
    if active:
        c = Campagne("active")
        jeu, s = c.jeu.dossier, c.lire().get("scenario")
        print("\nFichiers de la campagne en cours")
        print("  jeu       ", court(jeu), "(lire mj.md)")
        print("  joueur    ", court(c.donnees))
        print("  secrets   ", court(c.secrets))
        print("  scénario  ", s or "aucun : partie.py scenario ID --titre \"Titre\"")
        pretires = sorted(x.parent.name for x in (jeu / "pretires").glob("*/personnage.json"))
        print("  personnage", "prêt" if c.fiche_connue("pj").exists() else f"à créer (prêts à jouer : {', '.join(pretires) or 'aucun'})")


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")
    s = sp.add_parser("campagne")
    s.add_argument("id")
    s.add_argument("--titre", required=True)
    s.add_argument("--jeu")
    s.add_argument("--ton", default="")
    s.add_argument("--eviter", default="", help="sujets que le joueur ne veut pas voir")
    s.add_argument("--clemence", choices=list(CLEMENCES), help="ce que coûte une défaite ; par défaut, celle du jeu")
    s = sp.add_parser("scenario")
    s.add_argument("id")
    s.add_argument("--titre", required=True)
    s = sp.add_parser("reprendre")
    s.add_argument("campagne")
    s.add_argument("scenario", nargs="?")
    s = sp.add_parser("clore")
    s.add_argument("etat", nargs="?", default="terminé", choices=["terminé", "abandonné"])
    s.add_argument("--forcer", action="store_true", help="clore même sans résumé ni récit")
    sp.add_parser("pretire").add_argument("nom")
    s = sp.add_parser("compagnon")
    s.add_argument("noms", nargs="+", metavar="NOM")
    s.add_argument("--relation", default="compagnon de route", help="envers le personnage du joueur")
    a = p.parse_args()
    if a.cmd == "campagne":
        creer_campagne(a.id, a.titre, a.jeu, a.ton, a.eviter, a.clemence)
    elif a.cmd == "scenario":
        creer_scenario(Campagne("active"), a.id, a.titre)
    elif a.cmd == "reprendre":
        reprendre(a.campagne, a.scenario)
    elif a.cmd == "clore":
        clore(Campagne("active"), a.etat, a.forcer)
        print("Scénario clos. Dans cette réponse : la conclusion et le bilan, puis rends la main au joueur. "
              "Ne prépare ni n'ouvre le scénario suivant avant qu'il l'ait demandé.\n")
    elif a.cmd == "pretire":
        donner_pretire(Campagne("active"), a.nom)
    elif a.cmd == "compagnon":
        c = Campagne("active")
        for nom in a.noms:
            print(f"{ajouter_compagnon(c, nom, a.relation)} fait route avec le joueur, sur le site aussi.")
        return
    afficher()


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
