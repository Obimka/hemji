"""Ce qui revient tout seul quand le temps passe : blessures, fatigue, points de pouvoir, magie, chance, charges du jour.

Appelé par temps.py et tour.py. Les règles sont dans jeu.py : recuperer(fiche, r), où r est une Recuperation.
Concerne le PJ et les PNJ connus du cercle « proche ». Les minutes entamées sont gardées d'une fois sur l'autre :
six fois une heure valent six heures.
Les bonus d'un objet, d'un soin, d'un lieu ou d'un don sont dans « recuperation » sur la fiche (fiche.py recuperation).
"""
import json
import re

from commun import ecrire_json, lire_json, maintenant
from fiche import ajuster, valeurs

JOUR = 1440
ECART_NUITS = 720   # deux nuits de repos ne comptent pas dans la même demi-journée


def nuits_dans(suite, nuit):
    """Nuits complètes dans un repos ininterrompu : la première au bout de `nuit` minutes, puis une par jour."""
    return 0 if suite < nuit else (suite - nuit) // JOUR + 1


class Recuperation:
    """Le temps écoulé pour un personnage, et de quoi écrire ce qu'il lui rend."""

    def __init__(self, jeu, f, memo, minutes, repos, faveur=1, instant=0):
        self.jeu, self.f, self.memo, self.faveur = jeu, f, memo, faveur
        self.minutes, self.repos = minutes, repos                     # repos : part du temps passée à dormir ou à se reposer
        self.veille = max(0, minutes - repos)
        self.lignes, self.jets = [], []
        nuit = getattr(jeu.module, "NUIT", 360)
        avant = memo.get("suite", 0) if not self.veille else 0
        suite = avant + repos if repos else 0
        self.nuits = nuits_dans(suite, nuit) - nuits_dans(avant, nuit)
        if self.veille and repos >= JOUR // 4 and minutes >= JOUR:    # plusieurs jours, une nuit chacun
            self.nuits = min(repos // nuit, -(-minutes // JOUR))
        if self.nuits == 1 and instant - memo.get("nuit", -JOUR) < ECART_NUITS:
            self.nuits = 0
        if self.nuits:
            memo["nuit"] = instant
        # Un repos plus court que le temps écoulé peut se poursuivre : on dort en dernier.
        memo["suite"] = 0 if self.veille and minutes >= JOUR else suite if repos else memo.get("suite", 0) if not minutes else 0
        self.alite = not self.veille and suite >= JOUR                # au lit jour et nuit
        self.depart = {cle: v for cle, (v, _) in valeurs(jeu, f).items()}
        self.plafonds = {}                                            # {jauge: valeur que ce repos ne peut pas dépasser}
        self.bonus = [(b, n) for b in f.get("recuperation", []) if (n := self.couvert(b, instant))]
        self.mods = [(b["nom"], b["jet"]) for b, _ in self.bonus if b.get("jet")]   # à ajouter aux jets de récupération

    def couvert(self, b, instant):
        """Minutes de ce temps pendant lesquelles le bonus a joué."""
        passe = self.minutes or self.repos
        return passe if b.get("fin") is None else max(0, min(b["fin"], instant) - (instant - passe))

    def lu(self, cle):
        """[valeur, maximum] d'une jauge, ou None si la fiche ne l'a pas."""
        return valeurs(self.jeu, self.f).get(cle)

    def baisse(self, cle):
        """La jauge a baissé depuis la dernière fois : le personnage s'en est servi."""
        return cle in self.depart and self.depart[cle] < self.memo.get("vu", {}).get(cle, 0)

    def periodes(self, nom, pas, minutes=None):
        """Périodes complètes de `pas` minutes, en comptant ce qui était entamé."""
        entame = self.memo.setdefault("entame", {})
        n, reste = divmod(entame.get(nom, 0) + (self.minutes if minutes is None else minutes), pas)
        if reste:
            entame[nom] = reste
        else:
            entame.pop(nom, None)
        return n

    def oublier(self, nom):
        self.memo.setdefault("entame", {}).pop(nom, None)

    def changer(self, cle, n):
        if n and self.lu(cle):
            ajuster(self.jeu, self.f, cle, n)

    def remplir(self, cle):
        v = self.lu(cle)
        if v and v[1] is not None:
            self.changer(cle, v[1] - v[0])

    def dire(self, texte):
        self.lignes.append(texte)

    def jet(self, commande, raison, resultat, texte):
        """Un jet fait ici, à montrer au joueur comme ceux de des.py."""
        self.jets.append((commande, raison, resultat, texte))
        self.lignes.append(f"{raison} : {texte}")

    def compteurs(self):
        """Après une nuit, les charges du jour reviennent. Le jeu reconnaît les siennes par leur nom (QUOTIDIENS)."""
        noms = getattr(self.jeu.module, "QUOTIDIENS", None)
        for nom, x in self.f.get("compteurs", {}).items():
            quotidien = x.get("nuit", bool(noms and re.search(noms, nom, re.I)))
            if self.nuits and quotidien and x["reste"] < x["max"]:
                self.dire(f"{nom} {x['reste']} → {x['max']}")
                x["reste"] = x["max"]

    def appliquer_bonus(self):
        """Après les règles du jeu : ce que multiplient, puis ce qu'ajoutent les bonus de la fiche."""
        for b, couvert in self.bonus:
            gains = []
            for cle, fois in b.get("fois", {}).items():
                if (v := self.lu(cle)) and 2 * couvert >= (self.minutes or self.repos):     # il a joué l'essentiel du temps
                    gains.append((cle, int((v[0] - self.depart[cle]) * (fois - 1))))
            if b.get("gains"):
                if b["par"] == "nuit":
                    n = self.nuits if 2 * couvert >= (self.minutes or self.repos) else 0
                else:
                    n = self.periodes(f"bonus/{b['nom']}", b["par"], min(couvert, self.repos) if b.get("repos") else min(couvert, self.minutes))
                gains += [(cle, x * n) for cle, x in b["gains"].items()]
            for cle, n in gains:
                v = self.lu(cle)
                if v and n > 0:
                    n = min(n, max(0, min(v[1] if v[1] is not None else v[0] + n, self.plafonds.get(cle, v[0] + n)) - v[0]))
                elif v:
                    n = max(n, -v[0])
                if v and n:
                    self.changer(cle, n)
                    self.dire(f"dont {b['nom']} : {self.jeu.manifeste['jauges'][cle]['nom']} {n:+d}")

    def bilan(self):
        noms = self.jeu.manifeste.get("jauges", {})
        apres = valeurs(self.jeu, self.f)
        return [f"{noms[cle]['nom']} {v} → {apres[cle][0]}" + (f"/{apres[cle][1]}" if apres[cle][1] is not None else "")
                for cle, v in self.depart.items() if cle in apres and apres[cle][0] != v] + self.lignes


def concernes(c):
    pj = c.fiche_connue("pj")
    if pj.is_file():
        yield "pj", pj
    for chemin in sorted((c.donnees / "pnj").glob("*.json")):
        f = lire_json(chemin)
        if f.get("cercle") == "proche" and f.get("statut", "vivant") == "vivant":
            yield chemin.stem, chemin


def appliquer(c, memoire, minutes, repos, faveur=1, instant=0):
    """Rend à chacun ce que ce temps lui rend. `memoire` : {personnage: ce qui est entamé}, mis à jour. Renvoie les lignes pour le MJ."""
    messages = []
    for ident, chemin in concernes(c):
        f = lire_json(chemin)
        avant = json.dumps(f, sort_keys=True)
        r = Recuperation(c.jeu, f, memoire.setdefault(ident, {}), minutes, repos, faveur, instant)
        c.jeu.appeler("recuperer", f, r)
        r.appliquer_bonus()
        r.compteurs()
        if finis := [b for b in f.get("recuperation", []) if b.get("fin", instant) < instant - JOUR]:   # gardés un jour : repos compté après coup
            f["recuperation"] = [b for b in f["recuperation"] if b not in finis]
        r.memo["vu"] = {cle: v for cle, (v, _) in valeurs(c.jeu, f).items()}
        if json.dumps(f, sort_keys=True) != avant:
            ecrire_json(chemin, f)
        inscrire(c, f["nom"], r.jets)
        if lignes := r.bilan():
            messages.append(f"Récupération de {f['nom']}, DÉJÀ sur sa fiche : {' ; '.join(lignes)}")
    return messages


def inscrire(c, qui, jets):
    if not jets or not c.lire().get("scenario"):
        return
    with (c.scenario() / "jets.jsonl").open("a", encoding="utf-8") as sortie:
        for commande, raison, resultat, texte in jets:
            sortie.write(json.dumps({"date": maintenant().isoformat(timespec="seconds"), "type": commande, "qui": qui, "raison": raison,
                                     "texte": texte, "resultat": resultat, "animation": c.jeu.appeler("animation", commande, resultat)},
                                    ensure_ascii=False) + "\n")
