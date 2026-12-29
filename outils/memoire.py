#!/usr/bin/env python3
"""Mémoire de la campagne en cours, réservée au MJ : elle contient des secrets.

  memoire.py reprise                          l'essentiel pour jouer, en une page
  memoire.py chercher MOT…                    tout ce qui est établi sur un sujet, règles comprises
  memoire.py fait "Le duc boite" --sujets duc,blessure [--connu]
                                              inscrit un fait ; --connu si le PJ le sait
  memoire.py appris N                         le PJ apprend le fait N
  memoire.py corriger N "Nouveau texte"       corrige un fait, en gardant l'ancien
  memoire.py controle                         contrôle de fin de scène
"""
import argparse
import re
import sys
import unicodedata
from datetime import datetime

import combat
import fiche
import temps
from commun import Campagne, Erreur, ecrire_json, lire_json, maintenant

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
            if f.name == "faits.json" or f.name.startswith("."):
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


def reprise(c):
    d, l = c.lire(), []
    cadre = d.get("cadre") or {}
    l.append(f"# {d['titre']} ({c.jeu.manifeste['nom']})")
    if d.get("resume"):
        l.append(d["resume"])
    l.append(f"Ton : {cadre.get('ton') or 'à demander au joueur'}")
    l.append(f"À éviter : {', '.join(cadre.get('eviter') or []) or 'rien de précisé'}")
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
              f"Scène : {s.get('scene') or '?'}",
              f"Présents sur le site : {', '.join(s.get('presents') or []) or 'personne'}",
              f"Précédemment (dernier résumé donné au joueur) : {s.get('precedemment') or 'aucun'}"]
        l += [f"- Objectif ({o.get('etat', 'en cours')}) : {o['texte']}" for o in s.get("objectifs", [])]
        if (dossier / "combat.json").exists():
            l.append("COMBAT EN COURS : lancer « combat.py ».")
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
    faits = lire_faits(c)
    if faits:
        l += ["", f"## Faits établis (les 30 derniers sur {len(faits)})", *map(ligne_fait, faits[-30:])]
    joueur = queue(c.donnees / "notes.md", 15)
    if joueur:
        l += ["", "## Fin des notes du joueur (ses hypothèses, pas des faits)", *joueur]
    return "\n".join(l)


# ---------- Contrôle ----------
def noms_secrets(c):
    """Noms que le joueur ne devrait lire nulle part."""
    for dossier in ("pnj", "lieux"):
        for f in sorted((c.secrets / dossier).glob("*.json")):
            d = lire_json(f)
            # Un PNJ dont le joueur a déjà la fiche n'est plus secret ; un plan n'a pas de nom.
            if d.get("nom") and not (c.donnees / dossier / f.name).exists():
                yield d["nom"]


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
    pb += [f"« {k} » est vide sur le site." for k in ("lieu", "scene", "objectifs") if not s.get(k)]
    if (dossier / "combat.json").exists():
        pb.append(f"Combat encore ouvert : {combat.Combat(c).d['titre']}.")
    # Dernière chose jouée, d'après le journal et les jets.
    joue = [datetime.fromisoformat(j["date"]).timestamp() for j in s.get("journal", [])]
    joue += [x.stat().st_mtime for x in (dossier / "jets.jsonl",) if x.exists()]
    notes = notes_du_chapitre(c, dossier, s)
    if joue and (not notes.exists() or notes.stat().st_mtime < max(joue)):
        pb.append(f"Notes en retard sur la partie : compléter notes/{notes.name}.")
    faits = [datetime.fromisoformat(f["date"]).timestamp() for f in lire_faits(c)]
    if joue and max(faits, default=0) < max(joue):
        pb.append("Aucun fait inscrit depuis la dernière action : nom, promesse, prix, lien ou lieu nouveau à retenir ?")
    return pb


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("reprise")
    sp.add_parser("controle")
    sp.add_parser("chercher").add_argument("mots", nargs="+")
    s = sp.add_parser("fait")
    s.add_argument("texte")
    s.add_argument("--sujets", required=True, help="mots-clés séparés par des virgules")
    s.add_argument("--connu", action="store_true", help="le PJ le sait")
    sp.add_parser("appris").add_argument("n", type=int)
    s = sp.add_parser("corriger")
    s.add_argument("n", type=int)
    s.add_argument("texte")
    a = p.parse_args()
    c = Campagne("active")
    if a.cmd == "reprise":
        print(reprise(c))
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
        print(ligne_fait(ajouter_fait(c, a.texte, [x.strip() for x in a.sujets.split(",") if x.strip()], a.connu)))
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
