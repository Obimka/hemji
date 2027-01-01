#!/usr/bin/env python3
"""Mémoire de la campagne en cours, réservée au MJ : elle contient des secrets.

  memoire.py reprise                          l'essentiel pour jouer, en une page
  memoire.py point                            la reprise, le guide du jeu, l'intrigue et la préparation du scénario :
                                              ce que le site redonne à Hemji quand il abrège une longue conversation
  memoire.py chercher MOT…                    tout ce qui est établi sur un sujet, règles comprises
  memoire.py fait "Le duc boite" --sujets duc,blessure [--connu]
                                              inscrit un fait ; --connu si le PJ le sait
  memoire.py objet "Le disque" "vinyle 30 cm, noir, sans étiquette"
                                              dit ce qu'est un objet qui compte
  memoire.py objet "Le disque" --etat "fendu, un numéro écrit au feutre"
                                              ce qui lui est arrivé : remplace l'état précédent, gardé en mémoire
  memoire.py appris N                         le PJ apprend le fait N
  memoire.py corriger N "Nouveau texte"       corrige un fait, en gardant l'ancien
  memoire.py controle                         contrôle de fin de scène
  memoire.py cadre                            ton et cadre de l'univers et de la campagne
  memoire.py rappel [--arreter|--reprendre]   lancé tout seul à chaque message du joueur (texte sur l'entrée
                                              standard) : ce qui est établi sur ce qu'il évoque, et les règles
                                              que son action appelle, ou rien
"""
import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

import combat
import fiche
import regles
import temps
from commun import CLEMENCES, SANS_SADISME, Campagne, Erreur, clemence, ecrire_json, instant_reel, lire_json, maintenant
import ville
from plan import decrire, rappel_scene

LIGNES_MAX = 40


def simplifier(texte):
    """Sans accent ni majuscule : « Évêque » se trouve avec « eveque »."""
    return "".join(c for c in unicodedata.normalize("NFKD", texte.replace("’", "'")) if not unicodedata.combining(c)).lower()


# ---------- Faits établis ----------
def fichier_faits(c):
    return c.secrets / "faits.json"


def lire_faits(c):
    return lire_json(fichier_faits(c), [])


def ajouter_fait(c, texte, sujets, connu):
    if not texte.strip() or not sujets:
        raise Erreur("Un fait demande un texte et au moins un sujet.")
    faits = lire_faits(c)
    n = max((f["n"] for f in faits), default=0) + 1
    faits.append({"n": n, "texte": texte.strip(), "sujets": sujets, "connu": connu, "scenario": c.lire().get("scenario"),
                  "date": maintenant().isoformat(timespec="seconds"), "moment": (temps.presenter(c) or {}).get("texte")})
    ecrire_json(fichier_faits(c), faits)
    return faits[-1]


PROCHES_MAX = 3   # anciens faits montrés pour un fait nouveau
PROCHE = 0.25     # ressemblance de 0 à 1 ; plus bas, presque chaque fait en rappelle d'autres, et on ne les lit plus


def mots_utiles(textes):
    return {m for t in textes for m in re.findall(r"\w{3,}", simplifier(t)) if m not in COMMUNS}


def mots_du_fait(f):
    return mots_utiles(f["sujets"]), {m for m in mots_utiles([f["texte"]]) if len(m) > 3}


def faits_proches(faits, nouveau):
    """Les anciens faits qu'un nouveau pourrait contredire : un sujet commun et des mots semblables, les plus proches d'abord.

    Un mot compte d'autant plus qu'il est rare : le nom du PJ, présent partout, ne rapproche presque rien.
    """
    anciens = [(f, *mots_du_fait(f)) for f in faits if f["n"] < nouveau["n"]]
    frequence = Counter(m for _, s, t in anciens for m in s | t)
    poids = lambda mots: sum(math.log((2 + len(anciens)) / (1 + frequence[m])) ** 2 for m in mots)
    sujets, texte = mots_du_fait(nouveau)
    notes = [(poids((sujets | texte) & (s | t)) / math.sqrt(poids(sujets | texte) * poids(s | t)), f["n"], f)
             for f, s, t in anciens if sujets & s]
    return [f for note, _, f in sorted(notes, key=lambda x: x[:2], reverse=True)[:PROCHES_MAX] if note >= PROCHE]


def a_comparer(c, apres):
    """Ce que Hemji doit relire après avoir inscrit des faits (ceux dont le numéro dépasse `apres`), ou []."""
    faits = lire_faits(c)
    vus = {f["n"]: f for x in faits if x["n"] > apres and OBJET not in x["sujets"] for f in faits_proches(faits, x) if f["n"] <= apres}
    return [COMPARER, *(f"  {ligne_fait(f)}" for f in vus.values())] if vus else []


COMPARER = ("- Déjà établi sur les mêmes sujets. Si le fait nouveau en contredit un sans cause jouée, corrige celui qui est faux "
            "(memoire.py corriger N \"…\") avant de raconter ; sinon, ne fais rien :")
OBJET = "objet"   # sujet des faits qui décrivent un objet


def objets(c):
    return [f for f in lire_faits(c) if OBJET in f["sujets"]]


def cle_objet(nom):
    """« Le disque » et « disque » désignent le même objet."""
    return re.sub(r"^(le|la|les|un|une|des)\s+|^l'", "", simplifier(nom).strip())


ETAT = " État : "


def trouver_objet(c, nom):
    return next((f for f in objets(c) if cle_objet(f["texte"].split(" : ")[0]) == cle_objet(nom)), None)


def verifier_objet(c, nom, description):
    """Ce qu'est l'objet ne se redécrit pas ; ce qui lui arrive passe par son état."""
    if not nom.strip() or not description.strip():
        raise Erreur("Un objet demande un nom et une description.")
    if f := trouver_objet(c, nom):
        raise Erreur(f"Objet déjà décrit, et cela fait foi : {ligne_fait(f)}. S'il a changé dans l'histoire (cassé, écrit, réparé…) : "
                     f"memoire.py objet \"{nom.strip()}\" --etat \"…\". Si la description était fausse : memoire.py corriger {f['n']} \"{nom.strip()} : …\".")


def decrire_objet(c, nom, description):
    verifier_objet(c, nom, description)
    return ajouter_fait(c, f"{nom.strip()} : {description.strip().rstrip('.')}.", [OBJET, cle_objet(nom)], True)


def changer_objet(c, nom, etat):
    """L'objet évolue : sa nature reste, son état est remplacé (l'ancien texte est gardé)."""
    f = trouver_objet(c, nom)
    if not f:
        raise Erreur(f"Objet pas encore décrit : {nom}. D'abord : memoire.py objet \"{nom}\" \"ce que c'est\".")
    if not etat.strip():
        raise Erreur("L'état d'un objet demande un texte.")
    return modifier_fait(c, f["n"], texte=f"{f['texte'].split(ETAT)[0]}{ETAT}{etat.strip().rstrip('.')}.")


def modifier_fait(c, n, **champs):
    faits = lire_faits(c)
    for f in faits:
        if f["n"] == n:
            if "texte" in champs:
                f.setdefault("anciens", []).append(f["texte"])
            f.update(champs)
            ecrire_json(fichier_faits(c), faits)
            return f
    raise Erreur(f"Fait inconnu : {n}.")


def ligne_fait(f):
    return f"{f['n']}. {f['texte']} [{', '.join(f['sujets'])}]{'' if f['connu'] else ' (IGNORÉ DU PJ)'}"


# ---------- Recherche ----------
def textes(valeur, chemin=""):
    """Textes d'un JSON, avec leur emplacement."""
    if isinstance(valeur, dict):
        for k, v in valeur.items():
            if not k.endswith("_description") and k not in ("portrait", "image", "carte"):
                yield from textes(v, f"{chemin}.{k}" if chemin else k)
    elif isinstance(valeur, list):
        for v in valeur:
            yield from textes(v, chemin)
    elif isinstance(valeur, (str, int)) and not isinstance(valeur, bool):
        yield f"{chemin} : {valeur}"


def sources(c):
    """(étiquette, lignes) de tout ce qui fait autorité, du plus précis au plus général."""
    yield "faits", [ligne_fait(f) for f in lire_faits(c)]
    for base, nom in ((c.donnees, "connu"), (c.secrets, "SECRET")):
        for f in sorted(base.rglob("*")):
            # .conversations : le fil des échanges gardé par le site (agent.js), pas ce qui est établi.
            if f.name == "faits.json" or any(x.startswith(".") for x in f.relative_to(base).parts):
                continue
            etiquette = f"{nom} {f.relative_to(base)}"
            if f == c.donnees / "notes.md":
                etiquette = "notes du JOUEUR (ses hypothèses, pas des faits)"
            if f.suffix == ".json":
                d = lire_json(f)
                qui = f"{d['nom']}, " if isinstance(d, dict) and d.get("nom") else ""
                yield etiquette, [qui + t for t in textes(d)]
            elif f.suffix == ".md":
                yield etiquette, f.read_text(encoding="utf-8").splitlines()
    for f in sorted(c.jeu.dossier.glob("regles/*.md")):
        yield f"règles {f.name}", f.read_text(encoding="utf-8").splitlines()


def chercher(c, mots):
    mots = [simplifier(m) for m in " ".join(mots).split()]
    if not mots:
        raise Erreur("Un mot au moins : memoire.py chercher MOT…")
    trouve = []
    for etiquette, lignes in sources(c):
        for ligne in lignes:
            s = simplifier(ligne)
            if all(m in s for m in mots):
                ligne = ligne.strip()
                if len(ligne) > 320:
                    i = max(0, s.find(mots[0]) - 130)
                    ligne = f"…{ligne[i:i + 320]}…"
                trouve.append((etiquette, ligne))
    return trouve


# ---------- Reprise ----------
def queue(chemin, n):
    if not chemin.is_file():
        return []
    return [x for x in chemin.read_text(encoding="utf-8").splitlines() if x.strip()][-n:]


def notes_du_chapitre(c, dossier, s):
    n = (s.get("chapitre") or {}).get("numero") or 1
    return c.secrets / "scenarios" / dossier.name / "notes" / f"chapitre-{n:02d}.md"


def enjeu(c, dossier):
    """L'enjeu de la préparation du scénario : ligne « Enjeu : … », ou paragraphe sous un titre « ## Enjeu »."""
    f = c.secrets / "scenarios" / dossier.name / "scenario.md"
    lignes = f.read_text(encoding="utf-8").splitlines() if f.is_file() else []
    for i, ligne in enumerate(lignes):
        if not re.match(r"[\s*#-]*enjeu\b", ligne, re.I):
            continue
        texte = ligne.partition(":")[2].replace("*", "").strip()
        if not texte:
            suite = "\n".join(lignes[i + 1:]).strip().split("\n\n")[0]
            texte = "" if suite.startswith("#") else " ".join(suite.replace("*", "").split())
        if texte:
            return f"Enjeu : {texte[:300]}"
    return ""


def situation(c, s):
    """Pour le MJ : la pièce et le quartier où est le PJ, avec ce qui s'y voit et ce qui l'entoure."""
    ident = s.get("lieu_id")
    return [x for x in (decrire(c, ident), ville.decrire(c, ident)) if x] if ident else []


def reprise(c):
    d, l = c.lire(), []
    cadre = d.get("cadre") or {}
    l.append(f"# {d['titre']} ({c.jeu.manifeste['nom']})")
    if d.get("resume"):
        l.append(d["resume"])
    l.append(f"Ton : {cadre.get('ton') or 'à demander au joueur'}")
    l.append(f"À éviter : {', '.join(cadre.get('eviter') or []) or 'rien de précisé'}")
    l.append(f"Clémence : {clemence(d, c.jeu)[0]}")
    passes = [f"- {s['titre']} ({s['etat']}) : {s.get('resume') or 'sans résumé'}" for s, x in c.scenarios() if x.name != d.get("scenario")]
    if passes:
        l += ["", "## Scénarios passés", *passes]
    pj = lire_json(c.fiche_connue("pj"))
    l += ["", "## Personnage joueur"]
    if pj:
        l += [fiche.etat(c.jeu, pj), *(f"- {n} : {x['reste']}/{x['max']}" for n, x in pj.get("compteurs", {}).items())]
        l += [f"- Équipement : {', '.join(map(str, pj['equipement']))}"] if pj.get("equipement") else []
        for ident, x in (pj.get("possessions") or {}).items():
            nom = (lire_json(c.donnees / "lieux" / f"{ident}.json") or {}).get("nom") or x.get("nom") or ident
            jauges = ", ".join(f"{n} {j['reste']}/{j['max']}" for n, j in x.get("jauges", {}).items())
            l.append(f"- {x.get('type', 'Possession')} : {nom} ({ident}){', ' + jauges if jauges else ''}")
    else:
        l.append("À créer.")
    if d.get("scenario"):
        dossier = c.scenario()
        s = lire_json(dossier / "scenario.json")
        ch = s.get("chapitre") or {}
        l += ["", f"## Scénario : {s['titre']}, chapitre {ch.get('numero')} {ch.get('titre') or ''}".rstrip(),
              f"Quand : {(temps.presenter(c) or {}).get('texte', 'date non fixée')}", f"Où : {s.get('lieu') or '?'}",
              f"Scène : {s.get('scene') or '?'}", *situation(c, s),
              f"Présents sur le site : {', '.join(s.get('presents') or []) or 'personne'}",
              f"Précédemment (dernier résumé donné au joueur) : {s.get('precedemment') or 'aucun'}"]
        l += [f"- Objectif ({o.get('etat', 'en cours')}) : {o['texte']}" for o in s.get("objectifs", [])]
        if (dossier / "combat.json").exists():
            l.append("COMBAT EN COURS : lancer « combat.py ».")
        if but := enjeu(c, dossier):
            l.append(f"{but} (SECRET : préparation)")
        presents = [f for x in sorted((c.donnees / "pnj").glob("*.json")) if d["scenario"] in (f := lire_json(x)).get("scenarios", [])]
        if presents:
            l += ["", "## PNJ rencontrés dans ce scénario",
                  *("- " + ", ".join(str(v) for v in (f["nom"], f.get("relation"), f.get("statut"), f.get("lieu")) if v) for f in presents)]
        if s.get("journal"):
            l += ["", "## Derniers événements", *(f"- {j['texte']}" for j in s["journal"][-8:])]
        notes = queue(notes_du_chapitre(c, dossier, s), 25)
        l += ["", "## Fin des notes du chapitre", *(notes or ["Aucune note : les tenir après chaque scène."])]
    echeances = [(e, public) for public, f in temps.fichiers_echeances(c).items() for e in lire_json(f, {}).get("echeances", [])]
    if echeances:
        instant = temps.horloge(c)["instant"]
        l += ["", "## Échéances", *(f"- [{'visible' if p else 'SECRET'}] {temps.en_clair(e['instant'] - instant)} : {e['texte']} ({e['id']})"
                                    for e, p in sorted(echeances, key=lambda x: x[0]["instant"]))]
    if choses := objets(c):
        l += ["", "## Objets importants (leur nature reste, leur état évolue)", *map(ligne_fait, choses)]
    faits = lire_faits(c)
    if faits:
        l += ["", f"## Faits établis (les 30 derniers sur {len(faits)})", *map(ligne_fait, faits[-30:])]
    joueur = queue(c.donnees / "notes.md", 15)
    if joueur:
        l += ["", "## Fin des notes du joueur (ses hypothèses, pas des faits)", *joueur]
    return "\n".join(l)


def point(c):
    """Tout ce que Hemji lit en début de séance, d'un coup : les échanges où il l'avait lu ne lui sont plus envoyés."""
    d = c.lire()
    fichiers = [("Guide du jeu", c.jeu.dossier / "mj.md"), ("Trame de la campagne (SECRET)", c.secrets / "intrigue.md")]
    if d.get("scenario"):
        fichiers.append(("Préparation du scénario (SECRET)", c.secrets / "scenarios" / d["scenario"] / "scenario.md"))
    return "\n\n".join([reprise(c), *(f"<fichier nom=\"{titre}\">\n{f.read_text(encoding='utf-8').strip()}\n</fichier>"
                                       for titre, f in fichiers if f.is_file())])


# ---------- Cadre ----------
def cadre(c):
    """Le ton et le cadre du jeu (sections de mj.md), puis ceux de la campagne. Le site les redonne au modèle
    à chaque réponse : lus une seule fois en début de séance, ils se perdent dans une longue conversation."""
    d, mj = c.lire(), c.jeu.dossier / "mj.md"
    l = [f"# Rappel du cadre : {c.jeu.manifeste['nom']}"]
    garder = False
    for ligne in mj.read_text(encoding="utf-8").splitlines() if mj.is_file() else []:
        if ligne.startswith(("# ", "## ")):
            garder = ligne.strip().lower() in ("## ton", "## cadre", "## scénarios")
        if garder:
            l.append(ligne)
    voulu = d.get("cadre") or {}
    l += ["", "## Cette campagne", f"Ton : {voulu.get('ton') or 'celui du jeu'}",
          f"À éviter sans exception : {', '.join(voulu.get('eviter') or []) or 'rien de précisé'}"]
    niveau, note = clemence(d, c.jeu)
    l += ["", f"## Clémence : {niveau}", CLEMENCES[niveau], *([note] if note else []), SANS_SADISME]
    return "\n".join(l)


# ---------- Contrôle ----------
REGLES_FIN = ("Tous les objectifs sont réglés : c'est une fin. Joue la scène de conclusion, puis suis « Fin de chapitre » ou « Fin de "
              "scénario ». N'enchaîne pas sur une autre intrigue. Si l'histoire continue vraiment, inscris l'objectif suivant.")


def noms_secrets(c):
    """Noms que le joueur ne devrait lire nulle part."""
    for dossier in ("pnj", "lieux"):
        for f in sorted((c.secrets / dossier).glob("*.json")):
            d = lire_json(f)
            # Un PNJ dont le joueur a déjà la fiche n'est plus secret ; un plan n'a pas de nom.
            if d.get("nom") and not (c.donnees / dossier / f.name).exists():
                yield d["nom"]


def noms_ignores(c, scenario):
    """[(nom, champ)] : noms affichés comme lieu ou scène, que seuls des faits ignorés du PJ emploient."""
    faits = lire_faits(c)
    caches = {simplifier(m) for f in faits if f.get("connu") is not True
              for m in re.findall(r"(?<![.!?:] )(?<!^)\b[A-ZÀ-Ý][\w-]{2,}", f["texte"])}
    publics = [f["texte"] for f in faits if f.get("connu") is True]
    publics += [str(scenario.get(k) or "") for k in ("titre", "journal", "resume", "precedemment")]
    publics += [f.read_text(encoding="utf-8") for f in c.donnees.rglob("*")
                if f.suffix in (".json", ".md") and f.name not in ("scenario.json", "notes.md", "faits.json")]
    caches -= set(re.findall(r"[\w-]+", simplifier("\n".join(publics)))) if caches else set()
    return [(m, k) for k in ("lieu", "scene") for m in dict.fromkeys(re.findall(r"\b[A-ZÀ-Ý][\w-]{2,}", str(scenario.get(k) or "")))
            if simplifier(m) in caches]


def controler(c):
    """Ce qui mérite l'attention du MJ avant de passer à la scène suivante."""
    pb = []
    for base in (c.donnees, c.secrets):
        fiches = [("pj", c.fiche_connue("pj"))] if base == c.donnees and c.fiche_connue("pj").exists() else []
        fiches += [(x.stem, x) for x in sorted((base / "pnj").glob("*.json"))]
        for ident, x in fiches:
            pb += [f"Fiche {ident} : {e}" for e in fiche.controler(c.jeu, ident, lire_json(x), base)]
    pb += [f"PNJ {x.stem} non classé sur le site : cercle et importance." for x in sorted((c.donnees / "pnj").glob("*.json"))
           if not lire_json(x).get("cercle")]
    secrets = list(noms_secrets(c))
    for f in sorted(c.donnees.rglob("*")):
        if f == c.donnees / "notes.md" or f.suffix not in (".json", ".jsonl", ".md"):
            continue
        s = simplifier(f.read_text(encoding="utf-8"))
        pb += [f"FUITE possible : « {n} », encore secret, figure dans {f.relative_to(c.donnees)}." for n in secrets
               if re.search(rf"(?<!\w){re.escape(simplifier(n))}(?!\w)", s)]
    if retenus := faits_du_joueur(c)[1]:
        pb.append(f"Faits connus du PJ mais non montrés au joueur, car ils nomment quelqu'un ou un lieu encore secret : "
                  f"{', '.join(map(str, retenus))}. S'il connaît ce nom, créer sa fiche connue ; sinon, reformuler le fait.")
    horloge = temps.horloge(c)
    if not horloge:
        pb.append("Date de l'univers non fixée : temps.py fixer.")
    else:
        pb += [f"Échéance passée, à jouer puis à oublier : {e['texte']} ({e['id']})." for f in temps.fichiers_echeances(c).values()
               for e in lire_json(f, {}).get("echeances", []) if e["instant"] <= horloge["instant"]]
    if not c.lire().get("scenario"):
        return pb
    dossier = c.scenario()
    s = lire_json(dossier / "scenario.json")
    pb += [f"FUITE possible : « {nom} » figure dans « {champ} » sur le site, mais aucun fait connu du PJ ne donne ce nom. "
           "S'il le connaît, inscrire le fait avec --connu ; sinon, écrire ce qu'il voit." for nom, champ in noms_ignores(c, s)]
    buts = s.get("objectifs") or []
    if buts and all((o.get("etat") or "en cours") != "en cours" for o in buts):
        pb.append(REGLES_FIN)
    n = (s.get("chapitre") or {}).get("numero") or 1
    if n > 1 and not (dossier / "chroniques" / f"chapitre-{n - 1:02d}.md").exists():
        pb.append(f"Chapitre {n - 1} sans récit : le faire écrire par le chroniqueur.")
    pb += [f"« {k} » est vide sur le site." for k in ("lieu", "scene", "objectifs") if not s.get(k)]
    if s.get("lieu") and not (dossier / "combat.json").exists() and (manque := rappel_scene(c, s)):
        pb.append(manque)
    if (dossier / "combat.json").exists():
        pb.append(f"Combat encore ouvert : {combat.Combat(c).d['titre']}.")
    # Dernière chose jouée, d'après le journal et les jets.
    joue = [instant_reel(j["date"]) for j in s.get("journal", [])]
    joue += [x.stat().st_mtime for x in (dossier / "jets.jsonl",) if x.exists()]
    notes = notes_du_chapitre(c, dossier, s)
    if joue and (not notes.exists() or notes.stat().st_mtime < max(joue)):
        pb.append(f"Notes en retard sur la partie : compléter notes/{notes.name}.")
    faits = [instant_reel(f["date"]) for f in lire_faits(c)]
    if joue and max(faits, default=0) < max(joue):
        pb.append("Aucun fait inscrit depuis la dernière action : nom, promesse, prix, lien ou lieu nouveau à retenir ?")
    return pb


# ---------- Rappel à chaque message du joueur ----------
# Court, et vide le plus souvent : trop de rappels alourdiraient le récit au lieu de l'aider.
RAPPEL_MAX = 2500      # caractères
FICHES_MAX = 4         # par message
FAITS_MAX = 6
REGLES_MAX = 4         # lignes de règles par message, en plus du reste
REVOIR_APRES = 12      # messages avant de redonner la même fiche
ALERTER_ENCORE = 5     # messages avant de répéter une alerte grave, tant qu'elle n'est pas traitée
NOTER_APRES = 8        # messages sans note ni fait avant de le signaler
NOTER_ENCORE = 4       # puis tous les N messages
CAP_TOUS_LES = 5       # messages entre deux rappels de la façon de mener
CAP = ("- Cap : le joueur va où il veut. Tends-lui des perches vers le scénario quand c'est naturel, sans le forcer. "
       "Toi, n'ouvre pas d'intrigue étrangère à l'enjeu et aux scénarios de ce jeu. Un jet lancé tient, une réussite aussi ; "
       "aucun obstacle inventé après coup. Objets, armes, véhicules et métiers sont ceux de l'univers ({jeu}), "
       "au niveau technique du lieu où se trouve le PJ.")
COMMUNS = set("frere soeur pere mere maitre maitresse madame monsieur mademoiselle dame seigneur sire baron baronne comte "
              "comtesse duc duchesse prince princesse roi reine capitaine sergent lieutenant commandant colonel general "
              "docteur professeur saint sainte les des une grand grande petit petite vieux vieille rue place chez sur sous".split())
EN_TETE = ("Rappel automatique, que le joueur ne voit pas. Il sert à ne rien contredire, pas à nourrir la scène : ne le récite "
           "pas, n'en parle pas, n'y fais entrer personne à cause de lui. Ce qui est SECRET ou IGNORÉ DU PJ le reste.")

EN_TETE_REGLES = ("Règles que ce message peut appeler, à appliquer telles quelles plutôt que de mémoire. Elles n'obligent pas à "
                  "lancer un dé, et le joueur ne les voit pas :")

SCORES = ("- Fiche de {nom} : {valeurs}. Pour lancer, donne à des.py le nom du trait, sans chiffre : il relit la fiche et ajoute "
          "ce qui s'applique.")


def mots_du_nom(nom):
    """Les mots qui désignent à eux seuls : « Frère Anselme » donne anselme."""
    return {m for m in (simplifier(x) for x in re.findall(r"\w{3,}", nom) if x[0].isupper()) if m not in COMMUNS}


def faits_du_joueur(c):
    """(montrés, retenus) : les faits connus du PJ, sauf ceux qui nomment un PNJ ou un lieu encore secret.

    Seuls le texte et la date sortent : les sujets et les anciennes versions restent au MJ.
    """
    publics = {m for base in ("pnj", "lieux") for f in (c.donnees / base).glob("*.json") for m in mots_du_nom((lire_json(f) or {}).get("nom") or "")}
    secrets = {m for nom in noms_secrets(c) for m in mots_du_nom(nom)} - publics
    montres, retenus = [], []
    for f in lire_faits(c):
        if f.get("connu") is not True:
            continue
        if secrets & set(re.findall(r"\w+", simplifier(f["texte"]))):
            retenus.append(f["n"])
        else:
            montres.append({k: f.get(k) for k in ("n", "texte", "scenario", "moment", "date")})
    return montres, retenus


def connaissances(c):
    """[(clé, fiche, connue, mots du nom)] des PNJ et des lieux, la fiche du joueur avant celle du MJ."""
    vus, sortie = set(), []
    for base, connu in ((c.donnees, True), (c.secrets, False)):
        for genre in ("pnj", "lieux"):
            for f in sorted((base / genre).glob("*.json")):
                d, cle = lire_json(f), f"{genre}/{f.stem}"
                if cle not in vus and isinstance(d, dict) and d.get("nom"):
                    vus.add(cle)
                    sortie.append((cle, d, connu, mots_du_nom(d["nom"])))
    return sortie


def presenter_fiche(d, connu):
    details = [str(d[k]) for k in ("relation", "statut", "lieu") if d.get(k)]
    description = str(d.get("description") or "")
    if len(description) > 240:
        description = description[:240].rsplit(" ", 1)[0] + "…"
    return (f"- {d['nom']}{'' if connu else ' (SECRET, pas encore découvert)'}{' : ' + ', '.join(details) if details else ''}."
            f"{' ' + description if description else ''}{' Sa voix : « ' + str(d['citation']) + ' »' if d.get('citation') else ''}")


def empreinte_notes(c, dossier):
    """Change dès qu'une note ou un fait est inscrit."""
    h = hashlib.sha256()
    for f in (fichier_faits(c), *sorted((c.secrets / "scenarios" / dossier.name / "notes").glob("*.md"))):
        h.update(f.read_bytes() if f.is_file() else b"-")
    return h.hexdigest()


def gestes_du_joueur(c, dits, echange):
    """Ce que le joueur a fait lui-même sur la carte du combat depuis son dernier message."""
    d = lire_json(c.secrets / "scenarios" / c.scenario().name / "combat.json") or {}
    nouveaux = [g for g in d.get("gestes", []) if f"geste/{g['date']}" not in dits]
    dits.update({f"geste/{g['date']}": echange for g in nouveaux})
    return [f"Le joueur a déplacé son personnage sur la carte : {g['texte']} C'est déjà fait et compté : ne le refais pas, "
            "et raconte la suite à partir de là." for g in nouveaux]


def regles_du_message(c, message, dits, echange, nouveau, actions=None):
    """Les règles que l'action du joueur appelle, sans redonner celles qu'il vient de recevoir."""
    lignes, pj = [], lire_json(c.fiche_connue("pj"))
    for cle, nom, ligne in regles.utiles(c.jeu, message, pj, actions):
        if len(lignes) == REGLES_MAX:
            break
        if nouveau(f"regle/{cle}"):
            dits[f"regle/{cle}"] = echange
            notice = regles.notice(c.jeu, nom) if nom else ""
            lignes.append(ligne + (f"\n{notice}" if notice else ""))
    # La clé contient la valeur : un score qui a changé (blessure, progrès) est redonné aussitôt.
    if valeurs := [x for x in regles.scores(c.jeu, message, pj, actions) if nouveau(f"score/{x}")]:
        dits.update({f"score/{x}": echange for x in valeurs})
        lignes.append(SCORES.format(nom=pj.get("nom") or "du PJ", valeurs=" ; ".join(valeurs)))
    return [EN_TETE_REGLES, *lignes] if lignes else []


SANS_JET_ENCORE = 4    # messages avant de signaler de nouveau une action sans jet


def nombre_de_jets(c, dossier):
    return sum(len(f.read_text(encoding="utf-8").splitlines()) for f in (dossier / "jets.jsonl", c.secrets / "scenarios" / dossier.name / "jets.jsonl")
               if f.is_file())


def action_sans_jet(c, message, etat, echange, dossier, actions=None):
    """Le message d'avant tentait une action que le jeu tranche aux dés, et rien n'a été lancé depuis. Retient aussi celle de ce message."""
    jets, avant = nombre_de_jets(c, dossier), etat.get("attendu") or {}
    attendus = regles.attendus(c.jeu, message, actions)
    etat["attendu"] = {"echange": echange, "jets": jets, "traits": attendus}
    if (not avant.get("traits") or avant["echange"] != echange - 1 or jets != avant["jets"] or (dossier / "combat.json").exists()
            or echange - etat.get("sans_jet", -SANS_JET_ENCORE) < SANS_JET_ENCORE):
        return []
    etat["sans_jet"] = echange
    return [f"- Au message précédent, le joueur tentait une action que le jeu tranche aux dés ({', '.join(avant['traits'][:3])}), et aucun jet "
            "n'a été fait. Si l'issue était incertaine et pèse encore, joue le jet maintenant. Sinon, ne fais rien."]


def rappeler(c, message, etat, echange, actions=None):
    """Le rappel pour ce message, ou "". `etat` retient ce qui a déjà été dit dans cette conversation.
    `actions` : celles que le site a fait reconnaître (regles.lire_actions), ou None."""
    d, dits = c.lire(), etat.setdefault("dits", {})
    if not d.get("scenario") or (c.secrets / ".sans-rappel").exists():
        return ""
    dossier = c.scenario()
    oubli = action_sans_jet(c, message, etat, echange, dossier, actions)
    empreinte = empreinte_notes(c, dossier)
    if etat.get("empreinte") != empreinte:
        etat.update(empreinte=empreinte, note=echange)
    gestes = gestes_du_joueur(c, dits, echange)
    # Guérison et autres rappels du temps qui passe : ceux d'avant cette conversation ont eu leur chance.
    passes = [r for r in (lire_json(c.secrets / "temps.json") or {}).get("rappels", []) if f"temps/{r['instant']}/{r['texte']}" not in dits]
    if echange <= 1:
        dits.update({f"temps/{r['instant']}/{r['texte']}": echange for r in passes})
    if echange <= 1:  # la séance s'ouvre par « reprise », qui dit déjà tout
        return "\n".join(gestes)

    def nouveau(cle):
        return cle not in dits or echange - dits[cle] >= REVOIR_APRES

    mots = set(re.findall(r"\w+", simplifier(message)))
    presents = lire_json(dossier / "scenario.json").get("presents") or []
    toutes = connaissances(c)
    evoquees = [x for x in toutes if x[3] & mots]
    en_scene = [x for x in toutes if x[0] in {f"pnj/{p}" for p in presents} and x not in evoquees]
    fiches = [x for x in evoquees + en_scene if nouveau(x[0])][:FICHES_MAX]
    sujets = mots | {m for x in fiches for m in x[3]}
    faits = [f for f in reversed(lire_faits(c)) if nouveau(f"fait/{f['n']}")
             and any(m in sujets and len(m) > 2 and m not in COMMUNS for s in f["sujets"] for m in re.findall(r"\w+", simplifier(s)))]
    faits.sort(key=lambda f: OBJET not in f["sujets"])  # d'abord ce qu'est l'objet, puis ce qui lui est arrivé
    lignes, taille = oubli, 0
    for cle, ligne in ([(x[0], presenter_fiche(x[1], x[2])) for x in fiches]
                       + [(f"fait/{f['n']}", "- Fait " + ligne_fait(f)) for f in faits[:FAITS_MAX]]):
        if taille + len(ligne) > RAPPEL_MAX:
            break
        lignes.append(ligne)
        taille += len(ligne)
        dits[cle] = echange

    # Le plan de la scène, redit de temps en temps : ses détails se perdent dans une longue conversation.
    for texte in situation(c, lire_json(dossier / "scenario.json")):
        cle = f"plan/{hashlib.sha256(texte.encode()).hexdigest()[:16]}"
        if nouveau(cle):
            dits[cle] = echange
            lignes.append(f"- Ce que le joueur voit sur son plan, à respecter dans ton récit sans en parler. {texte}")

    # Contrôles : jamais pendant un combat, et le plus grave seulement, répété tant qu'il n'est pas traité.
    if not (dossier / "combat.json").exists():
        alertes = controler(c)
        # L'état est écrit hors de secrets/ : une alerte n'y figure que par son empreinte.
        graves = {hashlib.sha256(x.encode()).hexdigest()[:16]: x for x in alertes if x.startswith(("FUITE", "Échéance passée", "Tous les objectifs", "Chapitre "))}
        graves = dict([(h, x) for h, x in graves.items() if h not in dits or echange - dits[h] >= ALERTER_ENCORE][:3])
        dits.update({h: echange for h in graves})
        lignes += [f"- À traiter : {x}" for x in graves.values()]
        lignes += [f"- {r['texte']} À appliquer si ce n'est pas déjà fait." for r in passes]
        dits.update({f"temps/{r['instant']}/{r['texte']}": echange for r in passes})
        retard = echange - etat["note"]
        if retard >= NOTER_APRES and (retard - NOTER_APRES) % NOTER_ENCORE == 0:
            lignes.append(f"- {retard} messages sans note ni fait inscrit. Si du nouveau a été établi (nom, promesse, prix, lien, "
                          "lieu), inscris-le avant de raconter, sans le dire au joueur. Sinon, ne fais rien.")
    if echange % CAP_TOUS_LES == 0:
        but = enjeu(c, dossier)
        lignes.append(CAP.format(jeu=c.jeu.manifeste["nom"]) + (f"\n- {but} (SECRET)" if but else ""))
    return "\n".join([*gestes, *([EN_TETE, *lignes] if lignes else []), *regles_du_message(c, message, dits, echange, nouveau, actions)])


def rappel(session, echange, crochet, actions=""):
    """Point d'entrée, sans jamais gêner la partie : à la moindre erreur, pas de rappel."""
    try:
        message = sys.stdin.read()
        if crochet:  # hook UserPromptSubmit de Claude Code
            entree = json.loads(message)
            # Avec claude --agent hemji, l'agent a déjà ce hook : celui de /jouer ferait double emploi.
            if crochet == "skill" and entree.get("agent_type") == "hemji":
                return
            message, session = entree.get("prompt", ""), entree.get("session_id", "")
        c = Campagne("active")
        cle = hashlib.sha256(f"{c.secrets}|{session}".encode()).hexdigest()[:16]
        fichier = Path(tempfile.gettempdir()) / f"hemji-rappel-{cle}.json"  # hors de la partie : on peut le perdre
        etat = lire_json(fichier, {}) or {}
        # Le hook de /jouer ne voit pas le message qui lance le skill : il commence au deuxième.
        etat["echange"] = echange or etat.get("echange", 1 if crochet == "skill" else 0) + 1
        texte = rappeler(c, message, etat, etat["echange"], regles.lire_actions(actions))
        ecrire_json(fichier, etat)
        if texte and crochet:
            print(json.dumps({"suppressOutput": True, "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit", "additionalContext": texte}}, ensure_ascii=False))
        elif texte:
            print(texte)
    except Exception:  # noqa: BLE001
        return


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("reprise")
    sp.add_parser("point")
    sp.add_parser("controle")
    sp.add_parser("cadre")
    sp.add_parser("chercher").add_argument("mots", nargs="+")
    s = sp.add_parser("fait")
    s.add_argument("texte")
    s.add_argument("--sujets", required=True, help="mots-clés séparés par des virgules")
    s.add_argument("--connu", action="store_true", help="le PJ le sait")
    s = sp.add_parser("objet")
    s.add_argument("nom")
    s.add_argument("description", nargs="?", help="nature, matière, taille, couleur, marque : ce que le PJ en voit")
    s.add_argument("--etat", help="ce qui lui est arrivé, en entier : remplace l'état précédent")
    sp.add_parser("appris").add_argument("n", type=int)
    s = sp.add_parser("corriger")
    s.add_argument("n", type=int)
    s.add_argument("texte")
    s = sp.add_parser("rappel")
    s.add_argument("--session", default="", help="identifiant de la conversation")
    s.add_argument("--echange", type=int, help="numéro du message dans la conversation")
    s.add_argument("--actions", default="", help="ce que tente le personnage, noms d'actions.json ; sans elles, les mots-clés")
    s.add_argument("--hook", choices=("agent", "skill"), help="appelé par Claude Code : JSON en entrée et en sortie")
    s.add_argument("--arreter", action="store_true", help="plus de rappel dans cette campagne")
    s.add_argument("--reprendre", action="store_true")
    a = p.parse_args()
    if a.cmd == "rappel" and not (a.arreter or a.reprendre):
        return rappel(a.session, a.echange, a.hook, a.actions)
    c = Campagne("active")
    if a.cmd == "rappel":
        marque = c.secrets / ".sans-rappel"
        if a.arreter:
            marque.write_text("", encoding="utf-8")
        else:
            marque.unlink(missing_ok=True)
        print("Rappels arrêtés dans cette campagne." if a.arreter else "Rappels actifs dans cette campagne.")
    elif a.cmd == "reprise":
        print(reprise(c))
    elif a.cmd == "point":
        print(point(c))
    elif a.cmd == "cadre":
        print(cadre(c))
    elif a.cmd == "chercher":
        trouve = chercher(c, a.mots)
        for etiquette, ligne in trouve[:LIGNES_MAX]:
            print(f"[{etiquette}] {ligne}")
        if len(trouve) > LIGNES_MAX:
            print(f"… {len(trouve) - LIGNES_MAX} autres résultats : préciser la recherche.")
        if not trouve:
            print("Rien d'établi ici. Essayer un autre mot. Les règles résumées ne couvrent pas tout le livre : "
                  "si le sujet touche à l'univers officiel, vérifier avec livre.py ou page_livre.py. Sinon, inventer, puis l'inscrire comme fait.")
    elif a.cmd == "fait":
        f = ajouter_fait(c, a.texte, [x.strip() for x in a.sujets.split(",") if x.strip()], a.connu)
        print("\n".join([ligne_fait(f), *a_comparer(c, f["n"] - 1)]))
    elif a.cmd == "objet":
        if a.description is None and a.etat is None:
            raise Erreur("Donner la description de l'objet, ou --etat.")
        if a.description is not None:
            f = decrire_objet(c, a.nom, a.description)
        if a.etat is not None:
            f = changer_objet(c, a.nom, a.etat)
        print(ligne_fait(f))
    elif a.cmd == "appris":
        print(ligne_fait(modifier_fait(c, a.n, connu=True)))
    elif a.cmd == "corriger":
        print(ligne_fait(modifier_fait(c, a.n, texte=a.texte)))
    else:
        pb = controler(c)
        print("\n".join(f"- {x}" for x in pb) or "Rien à signaler.")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
