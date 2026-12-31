"""Applique les règles d'un jeu à un jet : états, situations, bonus de la fiche, portée, munitions, risques.

Le MJ décrit ce qui se passe (qui, avec quoi, contre qui, à quelle distance) ; ce module ajoute les chiffres. Il ne
connaît aucun jeu : chacun déclare les siens dans son jeu.py (tout est facultatif, voir jeux/LISEZMOI.md).

Une règle est un dictionnaire dont chaque clé est facultative. Un nombre peut dépendre du genre : {"melee": 4, "distance": -4}.
  attaque, degats   pour celui qui agit          tests     pour ses autres jets
  contre            pour qui l'attaque           defense   pour la défense de sa cible
  options, options_tests, options_contre         arguments à ajouter à des.py, dans les mêmes cas
  interdit          pourquoi il ne peut pas attaquer
  effet             (texte, rounds) posé sur celui qui agit ; rounds « tour » : jusqu'à son prochain tour
  resume            ce que fait la règle, en mots, si les autres clés ne le disent pas
  note              à rappeler au MJ : ce que l'outil n'applique pas
"""
import copy
import re
import unicodedata

from commun import Erreur, ecrire_json
from fiche import ajuster, compter, lire_champ


def plat(t):
    return "".join(x for x in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(x)).lower().replace("’", "'").strip()


def constante(jeu, nom, defaut):
    return getattr(jeu.module, nom, defaut)


def etats(jeu, x):
    """[(nom, règle)] des effets d'un combattant que le jeu sait appliquer. « Secouée » vaut « Secoué »."""
    connus = sorted(constante(jeu, "ETATS", {}).items(), key=lambda e: -len(e[0]))
    sortie = []
    for e in (x or {}).get("effets", []):
        trouve = next(((n, r) for n, r in connus if re.match(rf"{re.escape(plat(n))}e?s?\b", plat(e["texte"]))), None)
        if trouve and trouve not in sortie:
            sortie.append(trouve)
    return sortie


def selon(valeur, genre):
    return valeur.get(genre, 0) if isinstance(valeur, dict) else valeur or 0


def memes(a, b):
    """Deux noms de modificateurs qui disent la même chose : même début, ou un mot long en commun."""
    a, b = plat(a), plat(b)
    return bool(a and b) and (a.startswith(b) or b.startswith(a)
                              or bool({m for m in re.findall(r"\w{5,}", a)} & {m for m in re.findall(r"\w{5,}", b)}))


def identite(f):
    """Ce qu'est une créature, en mots, pour les bonus contre un type d'ennemi."""
    return plat(" ".join(str(f.get(k) or "") for k in ("race", "espece", "peuple", "categorie", "nom")))


class Contexte:
    """Ce que l'on sait d'un jet : qui agit, contre qui, avec quoi, de quelle distance."""

    def __init__(self, jeu, k=None, commande="attaque"):
        self.jeu, self.k, self.commande = jeu, k, commande
        self.acteur_id = self.acteur = self.x = None          # x, y : combattants, s'il y a un combat
        self.cible_id = self.cible = self.y = None
        self.arme, self.genre, self.distance = None, "melee", None
        self.distance_dite, self.cas, self.sans, self.espece = None, [], [], None
        self.au_contact, self.assume = [], False
        self.argv, self.options = [], []                      # écrits par le MJ ; déjà ajoutés
        self.avantage = False                                 # la cible se défend mal : à mettre par le jeu
        self.risque = None                                    # (règle, [ids]) : qui peut riposter avant l'action
        self.effets, self.notes, self.depenses = [], [], []

    # ---------- Ce que le combat et son plan disent ----------
    def combattant(self, ident):
        return next((x for x in self.k.d["combattants"] if x["id"] == ident), None) if self.k and ident else None

    def contre_moi(self, x=None):
        """Les adversaires encore debout de x (par défaut, celui qui agit)."""
        x = x or self.x
        camp = {"allié": "ennemi", "ennemi": "allié"}.get(x["camp"]) if x else None
        return [y for y in self.k.d["combattants"] if y["camp"] == camp and not y["sorti"]] if camp else []

    def touche(self, x, y):
        """Côte à côte sur le plan. None : le plan ne le dit pas."""
        if not self.k or not self.k.reglage.cases or not x or not y or not self.k.plan:
            return None
        a, b = self.k.case(x), self.k.case(y)
        return self.k.grille.contact(a, b) if a and b else None

    def mesurer(self):
        if self.distance_dite is not None:
            self.distance = self.distance_dite
        elif self.touche(self.x, self.y) is not None:
            self.distance = self.k.ecart(self.x, self.y)

    def menacants(self, x=None):
        """Identifiants de ceux qui sont au contact de x et peuvent le frapper."""
        x = x or self.x
        dits = self.au_contact if x is self.x else []
        return [y["id"] for y in self.contre_moi(x) if (y["id"] in dits or self.touche(x, y)) and self.menace(y)]

    def menace(self, y):
        """Il a de quoi frapper au contact, et il en est capable."""
        if self.k.vie(y)[0] == 0 or any(r.get("interdit") for _, r in etats(self.jeu, y)):
            return False
        if self.k.d["round"] == 1 and y["id"] not in self.k.d.get("joue", []) and constante(self.jeu, "SURPRIS_AVANT_D_AGIR", False):
            return False
        return y.get("arme_genre", "melee") == "melee" and bool(arme_de(self.jeu, self.k.fiche(y)[1], "melee"))

    def joue(self, x):
        return bool(x) and x["id"] in self.k.d.get("joue", [])

    # ---------- Calcul ----------
    def ecarte(self, nom):
        """Le MJ l'a déjà compté lui-même, ou a dit de l'ignorer."""
        ecrits = [v.rpartition(":")[0] for o, v in zip(self.argv, self.argv[1:]) if o.startswith("--mod")]
        return any(memes(nom, s) for s in [*self.sans, *ecrits])

    def appliquer(self):
        """Arguments à ajouter à la commande. Lève Erreur si la règle interdit ce jet."""
        if self.commande != "attaque":
            return self.appliquer_test()
        self.mesurer()
        self.genre = genre_de(self.jeu, self.arme, self.distance)
        self.verifier_contact()
        regles = [("moi", n, r) for n, r in etats(self.jeu, self.x)] + [("lui", n, r) for n, r in etats(self.jeu, self.y)]
        regles += [("moi", n, r) for n, r in self.situations_dites()]
        regles += self.jeu.appeler("situation", self, defaut=[]) or []
        regles = [(q, n, r) for q, n, r in regles if not self.ecarte(n)]
        for qui, nom, r in regles:
            if qui == "moi" and r.get("interdit"):
                raise Erreur(f"{self.nom(self.x, self.acteur)}, {nom.lower()} : {r['interdit']} Pas de jet. "
                             f"Si une règle le permet quand même : --sans \"{nom}\", et la règle dans --raison.")
        option = {"attaque": "--mod", "degats": "--mod-degats", "defense": "--mod-b", **constante(self.jeu, "OPTIONS", {})}
        sortie = []

        def ajouter(cle, nom, n):
            if n and option[cle]:
                sortie.extend([option[cle], f"{nom.lower()}:{n}"])
        for qui, nom, r in regles:
            if r.get("note"):
                self.notes.append(f"{nom} : {r['note']}")
            if qui == "lui":
                ajouter("attaque", nom if nom.lower().startswith("cible") else f"cible {nom}", selon(r.get("contre"), self.genre))
                sortie += r.get("options_contre", [])
            else:
                for cle in ("attaque", "degats", "defense"):
                    ajouter(cle, nom, selon(r.get(cle), self.genre))
                sortie += r.get("options", [])
                if r.get("effet"):
                    self.effets.append(r["effet"])
        if self.cible is not None:
            sortie += self.jeu.appeler("cible_affaiblie", self, [r for q, _, r in regles if q == "lui"], defaut=[]) or []
        for b in self.bonus():
            ajouter("attaque", b["nom"], b.get("toucher"))
            ajouter("degats", b["nom"], b.get("degats"))
            sortie += b.get("options", [])
        return sortie

    def appliquer_test(self):
        """États de celui qui agit, et situations dites, sur un jet qui n'est pas une attaque."""
        comme = "attaque" if self.commande in constante(self.jeu, "COMMANDES_ATTAQUE", ()) else "tests"
        moi, lui = constante(self.jeu, "MODS", {}).get(self.commande, ("--mod", "--mod-b"))
        sortie = []
        for nom, r in etats(self.jeu, self.x) + self.situations_dites():
            if self.ecarte(nom):
                continue
            n = selon(r.get(comme), "melee")
            sortie += [moi, f"{nom.lower()}:{n}"] if n and moi else []
            sortie += r.get("options_tests", [])
            if r.get("note"):
                self.notes.append(f"{nom} : {r['note']}")
        for nom, r in etats(self.jeu, self.y):
            if (n := selon(r.get("tests"), "melee")) and lui and self.cible_id and not self.ecarte(nom):
                sortie += [lui, f"{nom.lower()}:{n}"]
        return sortie

    def nom(self, x, f):
        return (x or {}).get("nom") or (f or {}).get("nom") or "Ce personnage"

    def situations_dites(self):
        """Les --cas du MJ. Un bonus facultatif de la fiche se demande de la même façon."""
        connus, sortie = constante(self.jeu, "CAS", {}), []
        choix = [b["nom"] for b in (self.acteur or {}).get("bonus", []) if (b.get("si") or {}).get("au_choix")]
        for dit in self.cas:
            exact = [n for n in [*connus, *choix] if plat(n) == plat(dit)]
            proches = exact or [n for n in [*connus, *choix] if plat(n).startswith(plat(dit))]
            if len(proches) != 1:
                raise Erreur(f"--cas « {dit} » : {'plusieurs réponses' if proches else 'inconnu'}. Situations : "
                             f"{', '.join(proches or [*connus, *choix]) or 'aucune dans ce jeu'}. Pour le reste : --mod \"nom:N\".")
            if proches[0] in connus:
                sortie.append((proches[0], connus[proches[0]]))
        return sortie

    def verifier_contact(self):
        """Au corps à corps, il faut être à portée. La distance dite par le MJ l'emporte sur le plan."""
        if self.genre != "melee" or not self.x or not self.y or self.distance_dite is not None or not self.arme:
            return
        ici, la = ((z.get("position") or {}).get("piece") for z in (self.x, self.y))
        aller = f"combat.py deplacer {self.acteur_id} --vers {self.cible_id}"
        touche = self.touche(self.x, self.y)
        if touche is None:
            if ici and la and ici != la and not self.k.reglage.cases:
                raise Erreur(f"{self.x['nom']} est dans {ici}, {self.y['nom']} dans {la} : pas au contact. D'abord : {aller}. "
                             "Si la règle le permet : --distance N.")
            return
        allonge = max(self.arme.get("allonge") or 0, constante(self.jeu, "ALLONGE", 0))
        if not touche and self.distance > allonge:
            raise Erreur(f"{self.x['nom']} est à {self.k.reglage.mesure(self.distance / self.k.reglage.case)} de {self.y['nom']} : trop loin pour "
                         f"{self.arme['nom']}. D'abord : {aller}. Si le plan se trompe : combat.py placer, ou --distance N.")

    def bonus(self):
        """Bonus écrits sur la fiche (fiche.py bonus) dont les conditions sont remplies."""
        sortie = []
        for b in (self.acteur or {}).get("bonus", []):
            si = b.get("si") or {}
            if self.ecarte(b["nom"]) or (si.get("au_choix") and not any(plat(b["nom"]).startswith(plat(c)) for c in self.cas)):
                continue
            if si.get("arme") and not (self.arme and plat(self.arme["nom"]).startswith(plat(si["arme"]))):
                continue
            if si.get("genre") and si["genre"] != self.genre:
                continue
            if si.get("contre"):
                qui = plat(self.espece) if self.espece else identite(self.cible or {})
                if not self.espece and not any((self.cible or {}).get(k) for k in ("race", "espece", "peuple")):
                    raise Erreur(f"Pas encore lancé. {b['nom']} dépend de la nature de la cible ({', '.join(si['contre'])}) : "
                                 "la dire avec --nature \"…\".")
                if not any(re.search(rf"\b{re.escape(plat(t))}", qui) for t in si["contre"]):
                    continue
            if si.get("distance_max") is not None:
                if self.distance is None:
                    raise Erreur(f"Pas encore lancé. {b['nom']} ne vaut qu'à {si['distance_max']:g} au plus : dire la distance avec --distance N.")
                if self.distance > si["distance_max"]:
                    continue
            if si.get("avantage") and not self.avantage:
                continue
            sortie.append(b)
        return sortie

    # ---------- Munitions et dépenses ----------
    def prevoir(self, dites):
        """Vérifie avant le jet que tout est payable. dites : [« Canalisation », « pp=2 »]."""
        for d in dites:
            nom, _, n = d.partition("=")
            if n and not re.fullmatch(r"\d+", n):
                raise Erreur("--depense NOM ou NOM=2.")
            self.depenses.append((nom, int(n or 1)))
        if self.commande == "attaque" and self.arme and self.acteur:
            m = self.jeu.appeler("munitions", self, defaut=None)
            if m:
                nom, plein = m
                compteurs = self.acteur.setdefault("compteurs", {})
                if nom not in compteurs and plein:
                    compteurs[nom] = {"reste": plein, "max": plein}
                if nom in compteurs and not any(plat(nom).startswith(plat(d)) for d, _ in self.depenses):
                    self.depenses.append((nom, 1))
        if self.depenses and self.acteur is None:
            raise Erreur("--depense : dire qui agit par son trait ou son arme, lus sur sa fiche.")
        self.payer(copy.deepcopy(self.acteur), self.depenses)

    def payer(self, f, depenses):
        """Retire de la fiche en mémoire ; renvoie ce qu'il reste, en clair."""
        reste, jauges = [], self.jeu.manifeste.get("jauges", {})
        for nom, n in depenses:
            compteurs = f.get("compteurs", {})
            trouves = [c for c in compteurs if plat(c) == plat(nom)] or [c for c in compteurs if plat(c).startswith(plat(nom))]
            if trouves:
                if compteurs[trouves[0]]["reste"] < n:
                    raise Erreur(f"Impossible : {f.get('nom')} n'a plus que {compteurs[trouves[0]]['reste']} en « {trouves[0]} ». Pas de jet.")
                compter(f, trouves[0], f"-{n}")
                reste.append(f"{trouves[0]} {compteurs[trouves[0]]['reste']}/{compteurs[trouves[0]]['max']}")
            elif nom in jauges:
                v = lire_champ(f, jauges[nom]["valeur"]) or 0
                if v < n:
                    raise Erreur(f"Impossible : {f.get('nom')} n'a que {v} en {jauges[nom]['nom']}. Pas de jet.")
                ajuster(self.jeu, f, nom, -n)
                reste.append(f"{jauges[nom]['nom']} {v - n}")
            else:
                raise Erreur(f"--depense {nom} : ni compteur ni jauge. Compteurs : {', '.join(compteurs) or 'aucun'} ; "
                             f"jauges : {', '.join(jauges)}. En créer un : fiche.py compteur QUI \"{nom}\" 3/3.")
        return reste

    def ecrire(self, c, ident, changer):
        """Change une fiche, celle du combat pour un figurant, et l'enregistre."""
        x = self.combattant(ident)
        chemin, f = self.k.fiche(x) if x else c.charger_fiche(ident)
        r = changer(f)
        if chemin:
            ecrire_json(chemin, f)
        return r


# ---------- Armes ----------
def genre_de(jeu, arme, distance=None):
    if not arme:
        return "distance" if distance and distance > max(2, constante(jeu, "ALLONGE", 0)) else "melee"
    return jeu.appeler("genre", arme, distance, defaut="melee")


def arme_de(jeu, f, genre):
    """Première arme de ce genre sur la fiche."""
    return next((a for a in f.get("armes", []) if a.get("nom") and genre_de(jeu, a) == genre), None)


def metres(a, motif):
    """Distances écrites dans la note d'une arme, d'après un motif à un groupe : « 10, 20 et 50 » -> [10, 20, 50]."""
    m = re.search(motif, a.get("notes") or "", re.I)
    return [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?(?=\s|/|$|,\s|m)", m[1])] if m else []


def expliquer(regle):
    """Une règle en quelques mots, pour le MJ."""
    noms = {"attaque": "attaque", "degats": "dégâts", "tests": "autres jets", "contre": "pour qui l'attaque", "defense": "défense"}
    genres = {"melee": "au contact", "distance": "à distance"}
    morceaux = [regle["interdit"].rstrip(".")] if regle.get("interdit") else []
    for cle, nom in noms.items():
        v = regle.get(cle)
        if v:
            morceaux.append(f"{nom} " + (", ".join(f"{n:+d} {genres[g]}" for g, n in v.items()) if isinstance(v, dict) else f"{v:+d}"))
    if regle.get("resume"):
        morceaux.append(regle["resume"])
    if regle.get("note"):
        morceaux.append(regle["note"])
    return " ; ".join(morceaux) or "sans chiffre"
