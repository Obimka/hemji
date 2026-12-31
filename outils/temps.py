#!/usr/bin/env python3
"""Suit le temps dans l'univers de la campagne en cours.

  temps.py                                   date, échéances
  temps.py fixer 4999-05-12 20:30            date de départ (ou correction)
  temps.py avancer 1j6h ["Voyage au port"]   min, h, j, sem, mois ; le texte va au journal
           --repos [8h]                      temps passé à dormir ou à se reposer ; sans durée : tout ce temps
           --faveur 2                        conditions où le jeu rend ses points plus vite : 2 ou 3 fois
  temps.py repos 8h                          repos oublié dans un temps DÉJÀ avancé : ne bouge pas l'horloge
  temps.py echeance ID --dans 3j --texte T [--public]
                                             ce qui arrivera si personne n'agit ; secret par défaut
  temps.py oublier ID                        supprime une échéance

Avancer rend au PJ et à ses proches ce que ce temps leur rend (blessures, fatigue, points de pouvoir, charges du jour :
jeu.py, « recuperer »), puis signale les échéances atteintes et les rappels du jeu.
À partir de 24 h, huit heures de sommeil par jour sont comptées si --repos n'est pas donné.
"""
import argparse
import re
import sys

from commun import Campagne, Erreur, ecrire_json, lire_json, verifier_id

MOIS = [["janvier", 31], ["février", 28], ["mars", 31], ["avril", 30], ["mai", 31], ["juin", 30], ["juillet", 31],
        ["août", 31], ["septembre", 30], ["octobre", 31], ["novembre", 30], ["décembre", 31]]
UNITES = {"min": 1, "h": 60, "j": 1440, "sem": 7 * 1440, "mois": 30 * 1440}


class Calendrier:
    """Années toutes égales. Le jeu peut fournir ses mois : jeu.json, « calendrier »."""

    def __init__(self, jeu):
        self.mois = jeu.manifeste.get("calendrier", {}).get("mois", MOIS)
        self.annee = sum(j for _, j in self.mois)

    def lire(self, date, heure="08:00"):
        d, h = re.fullmatch(r"(\d{1,6})-(\d{1,2})-(\d{1,2})", date), re.fullmatch(r"(\d{1,2}):(\d{2})", heure)
        if not d or not h:
            raise Erreur("Date attendue : 4999-05-12 20:30.")
        a, m, j, heures, minutes = *map(int, d.groups()), *map(int, h.groups())
        if not (1 <= m <= len(self.mois) and 1 <= j <= self.mois[m - 1][1] and heures < 24 and minutes < 60):
            raise Erreur("Cette date n'existe pas dans le calendrier du jeu.")
        jours = a * self.annee + sum(n for _, n in self.mois[:m - 1]) + j - 1
        return jours * 1440 + heures * 60 + minutes

    def texte(self, instant):
        jours, reste = divmod(instant, 1440)
        annee, jour = divmod(jours, self.annee)
        for nom, n in self.mois:
            if jour < n:
                break
            jour -= n
        return f"{'1er' if jour == 0 else jour + 1} {nom} {annee}, {reste // 60} h {reste % 60:02d}"


def duree(texte):
    if m := re.fullmatch(r"(\d+) ?(?:s|sec|secondes?)", texte):
        return int(m[1]) // 60   # l'horloge compte en minutes : quelques rounds ne la font pas avancer
    if not re.fullmatch(r"(\d+(min|h|j|sem|mois))+", texte):
        raise Erreur("Durée attendue : 45min, 3h, 1j6h, 2sem, 1mois.")
    return sum(int(n) * UNITES[u] for n, u in re.findall(r"(\d+)(min|h|j|sem|mois)", texte))


def en_clair(minutes):
    """Durée arrondie, pour les échéances."""
    if minutes <= 0:
        return "échu"
    for taille, un, plusieurs in ((1440, "jour", "jours"), (60, "heure", "heures"), (1, "minute", "minutes")):
        if minutes >= taille:
            n = round(minutes / taille)
            return f"dans {n} {plusieurs if n > 1 else un}"


def horloge(c):
    """{instant, debut, echeances} côté joueur, ou None si le temps n'est pas suivi."""
    return lire_json(c.donnees / "temps.json")


def presenter(c):
    """Ce que le site affiche."""
    t = horloge(c)
    if not t:
        return None
    return {"texte": Calendrier(c.jeu).texte(t["instant"]),
            "echeances": [{"texte": e["texte"], "reste": en_clair(e["instant"] - t["instant"])}
                          for e in sorted(t["echeances"], key=lambda e: e["instant"])]}


def enregistrer(c, t):
    ecrire_json(c.donnees / "temps.json", t)
    if c.lire().get("scenario"):
        fichier = c.scenario() / "scenario.json"
        s = lire_json(fichier)
        s["date_univers"] = Calendrier(c.jeu).texte(t["instant"])
        ecrire_json(fichier, s)


def exiger(c):
    t = horloge(c)
    if not t:
        raise Erreur("Fixer d'abord la date : temps.py fixer 4999-05-12 20:30")
    return t


def fixer(c, date, heure):
    instant = Calendrier(c.jeu).lire(date, heure)
    t = horloge(c) or {"debut": instant, "echeances": []}
    enregistrer(c, {**t, "instant": instant, "debut": min(t["debut"], instant)})


RAPPELS_GARDES = 5


TOUT = "tout"


def lire_repos(minutes, repos):
    """Minutes de repos dans ce temps. repos : None, « tout », « non » ou une durée."""
    if repos is None:
        return minutes // 1440 * 480
    n = minutes if repos == TOUT else 0 if repos == "non" else duree(repos)
    if n > minutes:
        raise Erreur(f"--repos {repos} dépasse le temps écoulé.")
    return n


def recuperer(c, secret, minutes, repos, faveur, instant):
    import recuperation
    return recuperation.appliquer(c, secret.setdefault("recuperation", {}), minutes, repos, faveur, instant)


def reposer(c, texte):
    """Repos oublié : le temps est déjà passé, seule la récupération est comptée."""
    t, secret = exiger(c), lire_json(c.secrets / "temps.json", {"echeances": []})
    messages = recuperer(c, secret, 0, duree(texte), 1, t["instant"])
    ecrire_json(c.secrets / "temps.json", secret)
    return messages or ["Rien de plus à récupérer."]


def avancer(c, texte, repos=None, faveur=1):
    """Avance l'horloge, rend ce que ce temps rend, et renvoie ce que le MJ doit savoir."""
    t = exiger(c)
    minutes = duree(texte)
    au_repos = lire_repos(minutes, repos)
    avant, apres = t["instant"], t["instant"] + minutes
    secret = lire_json(c.secrets / "temps.json", {"echeances": []})
    messages = [f"ÉCHÉANCE{'' if public else ' SECRÈTE'} atteinte : {e['texte']} ({e['id']})"
                for liste, public in ((t["echeances"], True), (secret["echeances"], False))
                for e in liste if avant < e["instant"] <= apres]
    dus = []
    for r in c.jeu.manifeste.get("rappels_temps", []):
        pas = r["jours"] * 1440
        n = (apres - t["debut"]) // pas - (avant - t["debut"]) // pas
        if n > 0:
            dus.append(f"Rappel{f' ({n} fois)' if n > 1 else ''} : {r['texte']}")
    if dus:  # gardés pour memoire.py rappel : la sortie de cette commande peut ne pas être lue
        secret["rappels"] = [*secret.get("rappels", []), *({"instant": apres, "texte": x} for x in dus)][-RAPPELS_GARDES:]
        messages += dus
    messages += recuperer(c, secret, minutes, au_repos, faveur, apres)
    if repos is None and 300 <= minutes < 1440:
        messages.append(f"Le personnage a dormi ou s'est reposé pendant ce temps ? temps.py repos {'8h' if minutes >= 480 else f'{minutes // 60}h'} (sans avancer de nouveau).")
    ecrire_json(c.secrets / "temps.json", secret)
    t["instant"] = apres
    enregistrer(c, t)
    return messages


def fichiers_echeances(c):
    return {True: c.donnees / "temps.json", False: c.secrets / "temps.json"}


def poser(c, ident, dans, texte, public):
    t = exiger(c)
    oublier(c, verifier_id(ident), silencieux=True)
    chemin = fichiers_echeances(c)[public]
    d = lire_json(chemin, {"echeances": []})
    d["echeances"].append({"id": ident, "instant": t["instant"] + duree(dans), "texte": texte})
    ecrire_json(chemin, d)


def oublier(c, ident, silencieux=False):
    trouve = False
    for chemin in fichiers_echeances(c).values():
        d = lire_json(chemin)
        if d and any(e["id"] == ident for e in d["echeances"]):
            d["echeances"] = [e for e in d["echeances"] if e["id"] != ident]
            ecrire_json(chemin, d)
            trouve = True
    if not trouve and not silencieux:
        raise Erreur(f"Échéance inconnue : {ident}.")


def afficher(c):
    t = horloge(c)
    if not t:
        print("Temps non suivi. Fixer la date : temps.py fixer 4999-05-12 20:30")
        return
    print(Calendrier(c.jeu).texte(t["instant"]))
    for public, chemin in fichiers_echeances(c).items():
        for e in sorted(lire_json(chemin, {"echeances": []})["echeances"], key=lambda e: e["instant"]):
            print(f"  [{'visible' if public else 'secret'}] {en_clair(e['instant'] - t['instant'])} : {e['texte']} ({e['id']})")


def options_repos(s):
    s.add_argument("--repos", nargs="?", const=TOUT, metavar="DUREE", help="part passée à dormir ou se reposer ; « non » : aucune")
    s.add_argument("--faveur", type=int, choices=(1, 2, 3), default=1, help="récupération 2 ou 3 fois plus rapide, si le jeu le prévoit")


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")
    s = sp.add_parser("fixer")
    s.add_argument("date")
    s.add_argument("heure", nargs="?", default="08:00")
    s = sp.add_parser("avancer")
    s.add_argument("duree")
    s.add_argument("texte", nargs="?")
    options_repos(s)
    sp.add_parser("repos").add_argument("duree")
    s = sp.add_parser("echeance")
    s.add_argument("id")
    s.add_argument("--dans", required=True)
    s.add_argument("--texte", required=True)
    s.add_argument("--public", action="store_true")
    sp.add_parser("oublier").add_argument("id")
    a = p.parse_args()
    c = Campagne("active")
    if a.cmd == "fixer":
        fixer(c, a.date, a.heure)
    elif a.cmd == "avancer":
        for m in avancer(c, a.duree, a.repos, a.faveur):
            print(">>", m)
        print("Il est maintenant :", presenter(c)["texte"])
        if a.texte:
            from fiche import noter
            noter(c, c.scenario(), a.texte)
    elif a.cmd == "repos":
        for m in reposer(c, a.duree):
            print(">>", m)
    elif a.cmd == "echeance":
        poser(c, a.id, a.dans, a.texte, a.public)
    elif a.cmd == "oublier":
        oublier(c, a.id)
    afficher(c)


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
