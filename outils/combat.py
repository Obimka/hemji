#!/usr/bin/env python3
"""Suit un combat du scénario en cours. Le joueur le voit en direct sur le site.

  combat.py debut "Embuscade sur le quai"
  combat.py ajouter pj                               personnage qui a une fiche
  combat.py ajouter baron --nom "Homme masqué"       identité cachée : seul ce nom est montré
  combat.py ajouter garde --figurant "Garde" --vie 9 --nombre 3 [--camp ennemi|allié|neutre]
  combat.py ajouter garde --modele garde --nombre 3  adversaires d'un modèle : vie, défense, armes
                                                     (liste : fiche.py modeles ; --avec ca.totale=16 pour adapter)
      --noms "Garde balafré" "Garde roux" "Garde trapu"   un nom reconnaissable chacun, au lieu de « Garde 1, 2, 3 »
  combat.py nommer garde-1 "Garde balafré"           change le nom montré au joueur
  combat.py round pj=8 garde-1=5 …                   nouveau round, avec les initiatives de base
  combat.py jouer [garde-1=Lance garde-2=Arc@tobie garde-3=rien]
                                                     les adversaires, l'un après l'autre, jusqu'au tour du PJ : approche,
                                                     jet, dommages, ripostes, passage au suivant. Sans précision, chacun
                                                     attaque le PJ avec l'arme qui convient à la distance
  combat.py actions [QUI]                            ce qu'il peut faire à son tour, ses états, ses munitions, les risques
  combat.py reculer [QUI] [--assume]                 s'éloigner sans plan : annonce les ripostes, puis les joue avec --assume
  combat.py suivant                                  au combattant suivant (des.py attaque y passe tout seul)
  combat.py toucher QUI N        combat.py soigner QUI N
  combat.py effet QUI "Étourdi" [--rounds 1]         1 = jusqu'à la fin du round ; sans --rounds : durable
  combat.py effet QUI "Étourdi" --retirer            les états du jeu s'appliquent tout seuls aux jets
  combat.py sortir QUI…                              fuite, reddition, inconscience
  combat.py                                          état complet, pour le MJ
  combat.py fin ["Résumé pour le journal"]

Avec un plan du lieu (lieu.py plan), facultatif :
  combat.py plan [LIEU]                              montre le combat sur ce plan (sans LIEU : celui de la scène)
  combat.py ajouter garde … --piece nef              ajoute et place d'un coup
  combat.py placer QUI PIECE [X,Y]                   met en place, sans compter de déplacement
  combat.py deplacer QUI PIECE                       va dans une pièce
  combat.py deplacer QUI --vers CIBLE [--max 18] [--au-mieux]
                                                     va au contact d'un combattant, vers une pièce, un repère ou X,Y
Les distances et les chemins sont calculés. Qui est dans une pièce non découverte est caché au joueur ;
déplacer le PJ découvre les pièces où il passe.

La vie exacte des adversaires reste côté MJ : le joueur voit « indemne », « blessé »…
Les blessures sont retirées de l'initiative si le jeu le prévoit.
"""
import argparse
import re
import sys
from functools import cached_property

import tactique
from commun import Campagne, Erreur, ecrire_json, lire_json, maintenant, trouver_nom, verifier_id
from fiche import ajuster, ecrire_champ, instancier, lire_champ, modeles, noter, paires
from plan import Grille, Reglage, centrer_porte, chemins_plan, etendue, montrer_plan, verifier_plan, voisines


class Combat:
    def __init__(self, c, nouveau=None):
        self.c, self.jeu = c, c.jeu
        dossier = c.scenario()
        self.public = dossier / "combat.json"
        self.secret = c.secrets / "scenarios" / dossier.name / "combat.json"
        self.vitale = self.jeu.manifeste.get("jauge_astre")
        jauge = self.jeu.manifeste.get("jauges", {}).get(self.vitale, {})
        if not jauge.get("max"):
            raise Erreur("Le jeu doit définir « jauge_astre » : une jauge de vie avec un maximum.")
        self.jauge = jauge
        self.d = lire_json(self.secret)
        self.menaces = []    # qui peut frapper celui qui vient de bouger
        self.essai = False   # vrai : calculer un déplacement sans rien écrire
        if nouveau:
            if self.d:
                raise Erreur(f"Un combat est en cours : {self.d['titre']}. Le clore avec « combat.py fin ».")
            self.d = {"titre": nouveau, "round": 0, "tour": None, "combattants": []}
        elif not self.d:
            raise Erreur("Aucun combat en cours.")

    # ---------- Combattants ----------
    def trouver(self, ident):
        for x in self.d["combattants"]:
            if x["id"] == ident:
                return x
        raise Erreur(f"Combattant inconnu : {ident}. Présents : {', '.join(x['id'] for x in self.d['combattants']) or 'aucun'}.")

    def fiche(self, x):
        """(chemin, fiche) ; chemin None pour un figurant, dont la fiche minimale vit dans le combat."""
        return (None, x["fiche"]) if "fiche" in x else self.c.charger_fiche(x["id"])

    def vie(self, x):
        f = self.fiche(x)[1]
        return lire_champ(f, self.jauge["valeur"]), lire_champ(f, self.jauge["max"])

    def ajouter(self, ident, nom=None, camp=None, figurant=None, vie=None, nombre=1, piece=None, vitesse=None, modele=None, avec=(), noms=()):
        ici = (self.vu or {}).get("ici")
        if self.d.get("plan") and not piece and not (ident == "pj" and ici in self.vues):
            # Sinon, le joueur le verrait avant qu'on ne le cache dans une pièce non découverte.
            raise Erreur(f"Le combat a un plan : dire où est {ident}, avec --piece. Pièces : {self.nommer_pieces()}.")
        presents = {x["id"] for x in self.d["combattants"]}
        if modele:
            type_ = instancier(self.jeu, modele, None, avec, modeles(self.c))
            figurant, vie = figurant or nom or type_["nom"], vie or lire_champ(type_, self.jauge["max"])
        if figurant:
            if not vie or vie < 1 or not 1 <= nombre <= 20:
                raise Erreur("Un figurant demande --vie, et --nombre entre 1 et 20.")
            if noms and (len(noms) != nombre or len({n.strip().lower() for n in noms} - {""}) != nombre):
                raise Erreur(f"--noms : donner {nombre} noms différents, un par combattant (--nombre {nombre}).")
            verifier_id(ident)
            if ident == "pj" or self.c.fiche_connue(ident).exists() or (self.c.secrets / "pnj" / f"{ident}.json").exists():
                raise Erreur(f"« {ident} » a déjà une fiche : l'ajouter sans --figurant ni --modele.")
            nouveaux = []
            for i in range(1, nombre + 1):
                n = noms[i - 1].strip() if noms else figurant if nombre == 1 else f"{figurant} {i}"
                f = instancier(self.jeu, modele, n, avec, modeles(self.c)) if modele else {"nom": n}
                if not modele:
                    for champ, valeur in avec:   # --avec ca.totale=13 : ce que le jeu lira sur lui
                        ecrire_champ(f, champ, int(valeur) if re.fullmatch(r"[+-]?\d+", valeur) else valeur)
                for champ in ("valeur", "max"):
                    ecrire_champ(f, self.jauge[champ], vie)
                nouveaux.append({"id": ident if nombre == 1 else f"{ident}-{i}", "nom": f["nom"],
                                 "camp": camp or "ennemi", "fiche": f})
        else:
            if noms:
                raise Erreur("--noms va avec --modele ou --figurant. Pour un personnage qui a une fiche : --nom.")
            f = self.c.charger_fiche(ident)[1]
            connu = self.c.fiche_connue(ident).exists()
            if not connu and not nom:
                raise Erreur(f"Le joueur ne connaît pas {f['nom']} : donner --nom (ce qu'il voit), ou d'abord fiche.py reveler {ident}.")
            nouveaux = [{"id": ident, "nom": nom or f["nom"], "camp": camp or ("allié" if ident == "pj" else "ennemi"),
                         "masque": bool(nom)}]
        doubles = presents & {x["id"] for x in nouveaux}
        if doubles:
            raise Erreur(f"Déjà dans le combat : {', '.join(sorted(doubles))}.")
        for x in nouveaux:
            if self.vie(x)[1] is None:
                raise Erreur(f"{x['nom']} n'a pas de jauge {self.jauge['nom']}.")
            self.d["combattants"].append({**x, "initiative": 0, "sans_initiative": True, "effets": [], "sorti": False,
                                          **({"vitesse": vitesse} if vitesse else {})})
        if piece or self.d.get("plan"):
            for x in nouveaux:
                self.placer(x["id"], piece or ici)

    def nommer(self, ident, nom):
        x, nom = self.trouver(ident), nom.strip()
        if not nom or any(y["nom"].lower() == nom.lower() for y in self.d["combattants"] if y is not x):
            raise Erreur("Il faut un nom, différent de celui des autres combattants.")
        x["nom"] = nom
        if "fiche" in x:
            x["fiche"]["nom"] = nom
        else:
            x["masque"] = True   # ce que voit le joueur, pas forcément le nom de sa fiche

    def confondables(self):
        """Debout, et distingués par un simple numéro : le récit et l'outil finissent par ne plus parler du même."""
        return [x["id"] for x in self.d["combattants"] if not x["sorti"] and "fiche" in x and re.search(r" \d+$", x["nom"])]

    # ---------- Déroulement ----------
    def initiative(self, x):
        """(initiative réelle, départage) : le jeu peut retirer les blessures et départager les égalités."""
        malus, departage = self.jeu.appeler("initiative", self.fiche(x)[1], defaut=(0, 0))
        return x["initiative"] + malus, departage

    def ordre(self):
        return sorted((x for x in self.d["combattants"] if not x["sorti"]), key=self.initiative, reverse=True)

    def nouveau_round(self, initiatives):
        for ident, n in initiatives.items():
            x = self.trouver(ident)
            x["initiative"] = n
            x.pop("sans_initiative", None)
        if not self.ordre():
            raise Erreur("Plus personne ne combat : « combat.py fin ».")
        self.d["round"] += 1
        self.d.pop("chemin", None)
        for x in self.d["combattants"]:
            x.pop("parcouru", None)
            x.pop("traverse", None)
        self.d.pop("gestes", None)
        if self.d["round"] > 1:
            for x in self.d["combattants"]:
                for e in x["effets"]:
                    if isinstance(e["rounds"], int):
                        e["rounds"] -= 1
                x["effets"] = [e for e in x["effets"] if e["rounds"] != 0]
        # L'ordre se fige au début du round : une blessure compte à partir du suivant.
        self.d["ordre"] = [x["id"] for x in self.ordre()]
        self.d["joue"] = []
        self.commencer(self.d["ordre"][0])

    def commencer(self, ident):
        """Son tour commence : ce qui durait jusque-là s'arrête."""
        self.d["tour"] = ident
        if ident:
            x = self.trouver(ident)
            x["effets"] = [e for e in x["effets"] if e["rounds"] != "tour"]

    def verifier_round(self):
        """Refuse de finir un round où le joueur n'a pas encore joué."""
        ordre, tour = self.d.get("ordre", []), self.d["tour"]
        pj = next((x for x in self.d["combattants"] if x["id"] == "pj"), None)
        if (tour and pj and not pj["sorti"] and "pj" in ordre and self.agit(pj)
                and ordre.index("pj") > ordre.index(tour)):
            raise Erreur(f"{pj['nom']} n'a pas encore joué le round {self.d['round']}. Demander au joueur ce qu'il fait ; "
                         "s'il n'attaque pas : « combat.py suivant » jusqu'à son tour, puis « combat.py round ».")

    def prendre_tour(self, ident):
        """Celui qui attaque prend son tour. Refuse une attaque de trop ; renvoie ce que le MJ doit savoir."""
        ordre, tour = self.d.get("ordre", []), self.d["tour"]
        nom = self.trouver(ident)["nom"]
        if self.trouver(ident)["sorti"]:
            raise Erreur(f"{nom} est hors du combat : pas de jet.")
        if not self.d["round"] or ident not in ordre:
            return ""
        i, debut = ordre.index(ident), ordre.index(tour) if tour else len(ordre)
        joue = self.d.setdefault("joue", ordre[:debut])   # ceux qui ont eu leur tour ce round
        if i < debut and ident not in joue:
            joue.append(ident)
            return f"{nom} joue en retard : son tour était passé sans qu'il attaque."
        if i >= debut and ident not in joue:
            joue.append(ident)
        if ident == tour:
            return ""
        if i < debut:
            raise Erreur(f"{nom} a déjà joué le round {self.d['round']} : pas de jet. Finir le round, puis « combat.py round ». "
                         "Si une règle lui donne une attaque de plus : --hors-tour \"la règle\".")
        passes = [y for y in map(self.trouver, ordre[debut:i]) if not y["sorti"] and y["id"] not in joue]
        if any(y["id"] == "pj" for y in passes):
            joue.remove(ident)
            raise Erreur(f"Le personnage du joueur joue avant {nom} : lui demander ce qu'il fait. "
                         "S'il n'attaque pas, « combat.py suivant » passe la main.")
        self.commencer(ident)
        self.d.pop("chemin", None)
        return f"Au tour de {nom}." + (f" Pas encore d'attaque ce round : {', '.join(y['nom'] for y in passes)}." if passes else "")

    def suivant(self):
        if not self.d["round"]:
            raise Erreur("Commencer par « combat.py round QUI=N … ».")
        self.d.pop("chemin", None)
        ordre = self.d["ordre"]
        reste = ordre[ordre.index(self.d["tour"]) + 1:] if self.d["tour"] else []
        if self.d["tour"]:
            joue = self.d.setdefault("joue", ordre[:len(ordre) - len(reste)])
            if self.d["tour"] not in joue:
                joue.append(self.d["tour"])
        self.commencer(next((i for i in reste if not self.trouver(i)["sorti"]), None))

    def agit(self, x):
        """Peut-il encore jouer son tour ? Certains jeux laissent agir à 0 point de vie."""
        return bool(self.jeu.appeler("agit", self.fiche(x)[1], defaut=self.vie(x)[0] != 0))

    def chute(self, x):
        """Règles à dire au moment où il tombe."""
        f = self.fiche(x)[1]
        return [ligne.replace("QUI", x["id"]) for ligne in self.jeu.appeler("chute", f, defaut=[]) or []]

    def au_corps(self, x):
        """Ennemis qui peuvent frapper x s'il s'éloigne : d'après le plan, sinon les corps à corps du round ou du précédent."""
        ctx = tactique.Contexte(self.jeu, self)
        if self.d.get("plan") and self.reglage.cases:
            qui = ctx.menacants(x)
        else:
            recent = lambda a, b: (a.get("melee") or {}).get(b["id"], -9) >= self.d["round"] - 1
            qui = [y["id"] for y in ctx.contre_moi(x) if (recent(x, y) or recent(y, x)) and ctx.menace(y)]
        return [i for i in qui if self.trouver(i).get("riposte") != self.d["round"]]

    def reculer(self, ident, assume=False):
        """Sans plan : quitter le corps à corps. Les ripostes d'abord, annoncées au joueur avant d'être jouées."""
        import des
        x = self.trouver(ident)
        if self.d.get("plan") and self.reglage.cases:
            raise Erreur(f"Ce combat a un plan : combat.py deplacer {ident} …, qui annonce les ripostes.")
        if not self.agit(x):
            raise Erreur(f"{x['nom']} n'est plus en état d'agir.")
        risque = tactique.constante(self.jeu, "RISQUE", None)
        qui = self.au_corps(x) if risque else []
        if qui:
            noms = ", ".join(self.trouver(i)["nom"] for i in qui)
            if ident == "pj" and not assume:
                raise Erreur(f"Pas encore fait. S'éloigner provoque une riposte ({risque[0]}) de : {noms}. Le dire au joueur avant tout jet, même si "
                             f"l'idée vient de toi. {tactique.constante(self.jeu, 'RECUL', '')} S'il maintient : combat.py reculer {ident} --assume.")
            ctx = tactique.Contexte(self.jeu, self)
            ctx.acteur_id, ctx.assume, ctx.risque = ident, True, (risque[0], qui)
            if not des.riposter(ctx):
                return Combat(self.c)
        k = Combat(self.c)
        for y in k.d["combattants"]:
            (y.get("melee") or {}).pop(ident, None)
        k.trouver(ident).pop("melee", None)
        print(f"{x['nom']} s'éloigne du corps à corps.")
        return k

    def modifier_vie(self, ident, delta):
        x = self.trouver(ident)
        chemin, f = self.fiche(x)
        ajuster(self.jeu, f, self.vitale, delta)
        if chemin:
            ecrire_json(chemin, f)
        if self.vie(x)[0] == 0 and ident != "pj":
            x["sorti"] = True

    def effet(self, ident, texte, rounds=None, retirer=False):
        x = self.trouver(ident)
        reste = [e for e in x["effets"] if e["texte"].lower() != texte.lower()]
        if retirer and len(reste) == len(x["effets"]):
            raise Erreur(f"{x['nom']} n'a pas l'effet « {texte} ».")
        if isinstance(rounds, int) and rounds < 1:
            raise Erreur("--rounds : au moins 1.")
        x["effets"] = reste if retirer else [*reste, {"texte": texte, "rounds": rounds}]

    # ---------- Tour des adversaires, actions possibles ----------
    def ecart(self, x, y):
        """Distance à vol d'oiseau entre deux combattants, dans l'unité du jeu."""
        (a, b), (c, d) = self.case(x), self.case(y)
        grand, petit = sorted((abs(a - c), abs(b - d)), reverse=True)
        return self.reglage.case * (grand + {"une-sur-deux": petit // 2, "interdites": petit}.get(self.reglage.diagonales, 0))

    def etats(self, x):
        return tactique.etats(self.jeu, x)

    def proie(self, x, voulue=None):
        """Qui il attaque : celui que le MJ désigne, sinon le PJ, sinon le plus proche."""
        if voulue:
            return self.trouver(voulue)
        ennemis = tactique.Contexte(self.jeu, self).contre_moi(x)
        pj = next((y for y in ennemis if y["id"] == "pj"), None)
        if pj or not ennemis:
            return pj
        places = self.reglage.cases and self.case(x)
        return min(ennemis, key=lambda y: self.ecart(x, y) if places and self.case(y) else 0)

    def approcher(self, x, y, a_distance):
        """Va au contact si possible. Renvoie (phrase ou None, au contact ?). Avec une arme à distance, ne s'approche pas à moitié."""
        touche = tactique.Contexte(self.jeu, self).touche(x, y)
        if touche or not self.d.get("plan"):
            return None, True
        if touche is None:
            ici, la = ((z.get("position") or {}).get("piece") for z in (x, y))
            if self.reglage.cases or not ici or not la or ici == la:
                return None, True
        try:
            return self.deplacer(x["id"], y["id"]), True
        except Erreur as e:
            if a_distance or not self.reglage.cases:
                return (None if a_distance else str(e)), False
        try:
            return self.deplacer(x["id"], y["id"], au_mieux=True), False
        except Erreur as e:
            return str(e), False

    def jouer_un(self, x, arme=None, cible=None):
        """Joue le tour d'un combattant. Renvoie faux s'il faut que le MJ tranche."""
        import des
        f = self.fiche(x)[1]
        if arme == "rien":
            print(f"{x['nom']} n'attaque pas.")
            return True
        for nom, r in self.etats(x):
            if r.get("interdit"):
                print(f"{x['nom']}, {nom.lower()} : {r['interdit']}")
                return True
        y = self.proie(x, cible)
        if not y:
            print(f"{x['nom']} n'a plus personne à attaquer.")
            return True
        if y["id"] == "pj" and not cible and not self.agit(y):
            print(f"{x['nom']} n'attaque pas {y['nom']}, à terre. S'il a une raison de l'achever : combat.py jouer {x['id']}=ARME@pj.")
            return True
        armes = {a["nom"]: a for a in f.get("armes", []) if a.get("nom")}
        if not armes:
            print(f"{x['nom']} n'a pas d'arme sur sa fiche : le jouer à la main avec des.py attaque, puis « combat.py jouer ».")
            return False
        if arme:
            a = armes[trouver_nom(list(armes), arme)]
            melee, tir = (a, None) if tactique.genre_de(self.jeu, a) == "melee" else (None, a)
        else:
            melee, tir = (tactique.arme_de(self.jeu, f, g) for g in ("melee", "distance"))
        choisie = tir
        if melee:
            texte, contact = self.approcher(x, y, bool(tir))
            if texte:
                print(texte)
            self.enregistrer()
            choisie = melee if contact else tir
        if not choisie:
            return True   # trop loin : tout son tour a servi à s'approcher
        try:
            des.principal(["attaque", "--arme", f"{x['id']}/{choisie['nom']}", "--contre", y["id"], "--raison", f"{x['nom']} attaque {y['nom']}",
                           *(self.jeu.appeler("adversaire", f, choisie, defaut=[]) or [])])
        except Erreur as e:
            print(f"{x['nom']} n'a pas attaqué : {e}")
            return False
        return True

    def actions(self, ident=None):
        """Ce que ce combattant peut faire, d'après le jeu, sa fiche et sa position."""
        ident = ident or self.d["tour"] or "pj"
        x = self.trouver(ident)
        f, ctx = self.fiche(x)[1], tactique.Contexte(self.jeu, self)
        ctx.x, ctx.acteur, ctx.acteur_id = x, f, ident
        print(f"{x['nom']}" + (" : c'est son tour." if ident == self.d["tour"] else " : a déjà joué ce round." if ctx.joue(x) else "."))
        for ligne in self.chute(x) or tactique.constante(self.jeu, "ACTIONS", ()):
            print(f"  {ligne}")
        etats = self.etats(x)
        for nom, r in etats:
            print(f"  État {nom} : {tactique.expliquer(r)}")
        for e in x["effets"]:
            if not any(re.match(re.escape(tactique.plat(n)), tactique.plat(e["texte"])) for n, _ in etats):
                print(f"  Effet « {e['texte']} » : l'outil ne l'applique pas.")
        if self.d.get("plan"):
            print(f"  Position : {self.situer(x)}")
        for a in f.get("armes", []):
            if not a.get("nom"):
                continue
            ctx.arme = a
            m = self.jeu.appeler("munitions", ctx, defaut=None)
            reste = (f.get("compteurs", {}).get(m[0]) or {"reste": m[1]})["reste"] if m else None
            loin = tactique.genre_de(self.jeu, a) == "distance"
            print(f"  {a['nom']} ({'à distance' if loin else 'au contact'})" + (f", {m[0]} : {reste}" if reste is not None else "")
                  + (f" ; {a['notes']}" if a.get("notes") else ""))
        for b in f.get("bonus", []):
            si = b.get("si") or {}
            print(f"  Bonus {b['nom']}" + (f" : à demander avec --cas \"{b['nom']}\"" if si.get("au_choix") else " : ajouté tout seul"))
        for nom, c in f.get("compteurs", {}).items():
            print(f"  {nom} : {c['reste']}/{c['max']}")
        if (risque := tactique.constante(self.jeu, "RISQUE", None)) and (qui := self.au_corps(x)):
            print(f"  {risque[1]} : {', '.join(self.trouver(i)['nom'] for i in qui)}. {tactique.constante(self.jeu, 'RECUL', '')}")
        if cas := tactique.constante(self.jeu, "CAS", {}):
            print(f"  Situations (--cas) : {', '.join(cas)}")

    # ---------- Plan : positions et déplacements ----------
    @cached_property
    def reglage(self):
        return Reglage(self.jeu)

    @cached_property
    def plan(self):
        """Plan complet, réservé au MJ. Vide si son fichier a disparu : le combat doit pouvoir continuer."""
        return lire_json(chemins_plan(self.c, self.d["plan"])[0]) or {} if self.d.get("plan") else {}

    @cached_property
    def pieces(self):
        return verifier_plan(self.plan) if self.plan else {}

    @cached_property
    def grille(self):
        return Grille(self.plan, self.reglage.diagonales)

    @property
    def vu(self):
        """Plan tel que le joueur le connaît."""
        return lire_json(chemins_plan(self.c, self.d["plan"])[1]) if self.d.get("plan") else None

    @property
    def vues(self):
        return {q["id"] for q in (self.vu or {}).get("pieces", [])} & set(self.pieces)

    def visible(self, x, vues=None):
        """Faux pour qui se trouve dans une pièce que le joueur n'a pas découverte."""
        return not x.get("position") or x["id"] == "pj" or x["position"]["piece"] in (self.vues if vues is None else vues)

    def nommer_pieces(self, idents=None):
        vues = self.vues
        return ", ".join(i + ("" if i in vues else " (cachée)") for i in (self.pieces if idents is None else idents)) or "aucune"

    def rappel_plan(self):
        """Pour le MJ, quand un combat commence sans plan."""
        ident = lire_json(self.c.scenario() / "scenario.json").get("lieu_id")
        if ident and chemins_plan(self.c, ident)[0].exists():
            return f"Ce lieu a un plan. L'utiliser, avant d'ajouter les combattants : combat.py plan {ident}"
        faire = f"lieu.py plan {ident} FICHIER.json" if ident else "lieu.py creer, aller, puis plan ID FICHIER.json"
        return ("Combat sans plan. Plusieurs adversaires, plusieurs pièces ou un abri : le dessiner maintenant, "
                f"{faire} (modèle : lieu.py --help), puis combat.py plan. Un simple duel s'en passe.")

    def lier(self, ident=None):
        if not ident:
            ident = lire_json(self.c.scenario() / "scenario.json").get("lieu_id")
            if not ident:
                raise Erreur("Dire quel lieu : combat.py plan LIEU.")
        verifier_id(ident)
        if ident == self.d.get("plan"):
            return
        secret, _ = chemins_plan(self.c, ident)
        if not (self.c.donnees / "lieux" / f"{ident}.json").exists():
            raise Erreur(f"Le joueur ne connaît pas ce lieu. D'abord : lieu.py aller {ident}")
        plan = lire_json(secret)
        if not plan:
            raise Erreur(f"Ce lieu n'a pas de plan. D'abord : lieu.py plan {ident} FICHIER.json")
        if self.reglage.cases:
            Grille(plan)
        else:
            verifier_plan(plan)
        # Changer de plan ne doit pas montrer ceux qui étaient cachés : ils le restent jusqu'à être placés.
        for x in self.d["combattants"]:
            x["position"] = None if self.visible(x) else {"piece": None}
        self.d["plan"] = ident
        self.d.pop("chemin", None)
        for cle in ("plan", "pieces", "grille"):
            self.__dict__.pop(cle, None)
        ici = (self.vu or {}).get("ici")
        if ici in self.pieces and any(x["id"] == "pj" for x in self.d["combattants"]):
            self.placer("pj", ici)

    def exiger_plan(self):
        if not self.d.get("plan"):
            raise Erreur("Ce combat n'a pas de plan. D'abord : combat.py plan LIEU")
        if not self.pieces:
            raise Erreur(f"Le plan de {self.d['plan']} a disparu. Le réinstaller : lieu.py plan {self.d['plan']} FICHIER.json")

    def case(self, x):
        p = x.get("position") or {}
        return (p["x"], p["y"]) if self.reglage.cases and "x" in p else None

    def occupees(self, sauf, adversaires=False, parmi=None):
        """Cases prises par les autres. On traverse ses alliés, pas ses adversaires."""
        contre = {"allié": "ennemi", "ennemi": "allié"}.get(sauf["camp"])
        return {self.case(y) for y in (self.d["combattants"] if parmi is None else parmi)
                if y is not sauf and not y["sorti"] and self.case(y) and (not adversaires or y["camp"] == contre)}

    def poser(self, x, piece, xy=None, traversees=()):
        x["position"] = {"piece": piece, **({"x": xy[0], "y": xy[1]} if xy else {})}
        if x["id"] == "pj" and not self.essai:
            montrer_plan(self.c, self.d["plan"], traversees, piece)

    def placer(self, ident, piece, xy=None):
        """Met en place sans compter de déplacement. Sans X,Y, choisit une case libre."""
        self.exiger_plan()
        x = self.trouver(ident)
        if piece not in self.pieces:
            raise Erreur(f"Pièce inconnue : {piece}. Pièces : {self.nommer_pieces()}.")
        q = self.pieces[piece]
        self.d.pop("chemin", None)
        if not self.reglage.cases:
            if xy and not (q["x"] <= xy[0] <= q["x"] + q["l"] and q["y"] <= xy[1] <= q["y"] + q["h"]):
                raise Erreur(f"{xy[0]:g},{xy[1]:g} est hors de {piece}. Sans X,Y, la place est choisie toute seule.")
            return self.poser(x, piece, xy)
        libres = [k for k, i in self.grille.sol.items() if i == piece and self.grille.libre(k) and k not in self.occupees(x)]
        if not libres:
            raise Erreur(f"Plus de case libre dans {piece}.")
        if xy:
            xy = tuple(xy)
            if xy not in libres:
                raise Erreur(f"{xy[0]:g},{xy[1]:g} n'est pas une case libre de {piece} ({etendue(q)}). "
                             "Sans X,Y, la place est choisie toute seule.")
        else:
            # À distance des adversaires déjà dans la pièce, sinon au milieu.
            autres = self.occupees(x, adversaires=True)
            milieu = (q["x"] + (q["l"] - 1) / 2, q["y"] + (q["h"] - 1) / 2)
            xy = min(libres, key=lambda k: (-min([6, *(max(abs(k[0] - a[0]), abs(k[1] - a[1])) for a in autres)]),
                                            (k[0] - milieu[0]) ** 2 + (k[1] - milieu[1]) ** 2, k))
        self.poser(x, piece, xy)

    def viser(self, x, cible):
        """(pièce, cases d'arrivée possibles, nom) d'une cible : combattant, pièce, X,Y, obstacle ou repère."""
        g = self.grille if self.reglage.cases else None
        autre = next((y for y in self.d["combattants"] if y["id"] == cible), None)
        if autre is x:
            raise Erreur(f"{x['nom']} ne peut pas se viser. Donner une autre cible.")
        if autre:
            piece = (autre.get("position") or {}).get("piece")
            if not piece:
                raise Erreur(f"{autre['nom']} n'est pas sur le plan. D'abord : combat.py placer {cible} PIECE")
            return piece, set(g.autour(self.case(autre))) if g else None, autre["nom"]
        if cible in self.pieces:
            return cible, {k for k, i in g.sol.items() if i == cible} if g else None, self.pieces[cible].get("nom", cible)
        if g and (m := re.fullmatch(r"(-?\d+),(-?\d+)", cible)):
            k = (int(m[1]), int(m[2]))
            if not g.libre(k):
                raise Erreur(f"{cible} n'est pas une case libre du plan.")
            return g.sol[k], {k}, f"la case {cible}"
        for o in self.plan.get("obstacles", []) + self.plan.get("reperes", []):
            if (o.get("texte") or "").casefold() == cible.casefold():
                if not g:
                    return o["piece"], None, o["texte"]
                k = (int(o["x"] // 1), int(o["y"] // 1))
                cases = {k} if g.libre(k) else {b for a in g.cases_de(o) for b in g.autour(a)}
                return o["piece"], cases, o["texte"]
        raise Erreur(f"Cible inconnue : {cible}. Combattants : {', '.join(y['id'] for y in self.d['combattants'] if y is not x)}. "
                     f"Pièces : {self.nommer_pieces()}.")

    def parcouru(self, x):
        """Déplacement déjà fait ce round. Avant le premier round, le temps n'est pas compté : rien ne s'additionne."""
        return x.get("parcouru") if self.d["round"] and x.get("parcouru") else {"cases": 0, "diagonales": 0}

    def reste(self, x, maximum=None):
        """Cases qu'il peut encore parcourir ce round ; None si le jeu ne fixe pas de vitesse."""
        r, total = self.reglage, maximum
        if total is None:
            total = x.get("vitesse") or (r.vitesse and lire_champ(self.fiche(x)[1], r.vitesse)) or r.vitesse_defaut
        total = None if total is None else r.en_cases(total)
        return None if total is None else max(0, total - self.parcouru(x)["cases"])

    def deplacer(self, ident, cible, maximum=None, au_mieux=False):
        """Renvoie une phrase pour le MJ. Refuse ce qui est trop loin, ou sans passage."""
        self.exiger_plan()
        x = self.trouver(ident)
        de = (x.get("position") or {}).get("piece")
        if de not in self.pieces or (self.reglage.cases and not self.case(x)):
            raise Erreur(f"{x['nom']} n'est pas sur le plan. D'abord : combat.py placer {ident} PIECE")
        if x["sorti"]:
            raise Erreur(f"{x['nom']} est hors du combat.")
        piece, arrivees, nom = self.viser(x, cible)
        if not self.reglage.cases:
            if piece == de:
                return f"{x['nom']} est déjà dans {piece}."
            portes = voisines(self.plan, de)
            if piece not in portes:
                raise Erreur(f"Pas de porte entre {de} et {piece}. Depuis {de}, on peut aller dans : {self.nommer_pieces(portes)}.")
            self.d.pop("chemin", None)
            self.poser(x, piece)
            x["traverse"] = self.d["round"] > 0
            return f"{x['nom']} passe de {de} à {piece}."
        return self.marcher(x, arrivees, nom, maximum, au_mieux)

    def deplacer_joueur(self, cible, essai=False):
        """Le joueur déplace son pion sur la carte, à son tour ou avant le premier round, là où le site le lui propose. Tout est calculé d'après
        ce qu'il voit : ni un refus ni un trajet ne trahit une pièce ou quelqu'un de caché. `essai` : sans rien écrire."""
        x, vues = self.trouver("pj"), self.vues
        vus = {y["id"] for y in self.d["combattants"] if self.visible(y, vues)}
        tour = self.tour_public(vus)
        plan = self.plan_public(vus, tour)
        if not plan or not plan.get("a_toi"):
            raise Erreur("Ce n'est pas à toi d'agir : attends ton tour.")
        if self.reglage.cases:
            if cible not in {f"{a},{b}" for a, b in plan.get("accessibles", [])}:
                raise Erreur("Cette case n'est pas à ta portée.")
            self.grille = Grille(self.plan, self.reglage.diagonales, seulement=vues)
        elif cible not in plan.get("voisines", []):
            raise Erreur("Tu ne peux pas aller dans cette pièce maintenant.")
        self.essai = essai
        de = x["position"]
        texte = self.deplacer("pj", cible)
        reponse = {"texte": texte}
        if self.reglage.cases:
            reponse.update(distance=self.reglage.mesure(self.d["chemin"]["distance"]), chemin=self.d["chemin"]["cases"])
        if not essai:
            def ou(p):
                return p["piece"] + (f" {p['x']:g},{p['y']:g}" if "x" in p else "")
            self.d.setdefault("gestes", []).append({"date": maintenant().isoformat(),
                                                    "texte": f"{texte} De {ou(de)} à {ou(x['position'])}. {self.dire_menaces('pj')}".strip()})
            self.enregistrer()
        return reponse

    def quitte(self, x, chemin):
        """Ennemis qu'un déplacement permet de frapper, dans les jeux où quitter leur contact est un risque."""
        if not tactique.constante(self.jeu, "RISQUE", None) or not self.d["round"] or len(chemin) <= 2:   # un pas ne risque rien
            return []
        ctx = tactique.Contexte(self.jeu, self)
        return [y for y in ctx.contre_moi(x) if self.case(y) and y.get("riposte") != self.d["round"] and ctx.menace(y)
                and any(self.grille.contact(k, self.case(y)) for k in chemin[:-1])]

    def marcher(self, x, arrivees, nom, maximum, au_mieux=False):
        g, r, reste = self.grille, self.reglage, self.reste(x, maximum)
        depart, prises, parcouru = self.case(x), self.occupees(x), self.parcouru(x)
        if depart in arrivees:
            return f"{x['nom']} y est déjà."
        distances = g.explorer(depart, self.occupees(x, adversaires=True), parite=parcouru["diagonales"])
        possibles = [k for k in arrivees if k in distances and k not in prises]
        if not possibles:
            raise Erreur(f"Aucun chemin libre jusqu'à {nom} : passage bloqué, ou plus de place.")
        but = min(possibles, key=lambda k: (distances[k], k))
        chemin = g.chemin(but)
        if reste is not None and distances[but] > reste:
            etape = next((k for k, d, _ in reversed(chemin) if d <= reste and k not in prises and k != depart), None)
            if au_mieux and etape:
                return self.marcher(x, {etape}, nom, maximum)
            raise Erreur(f"Trop loin : {nom} est à {r.mesure(distances[but])} de chemin, il reste {r.mesure(reste)} à {x['nom']} ce round. "
                         + (f"S'en approcher : combat.py deplacer {x['id']} --vers {etape[0]},{etape[1]}. " if etape else "")
                         + "Si les règles permettent plus (course…) : --max DISTANCE, total du round.")
        if self.d["round"]:
            x["parcouru"] = {"cases": parcouru["cases"] + distances[but], "diagonales": chemin[-1][2]}
        self.d["chemin"] = {"qui": x["id"], "cases": [k for k, _, _ in chemin], "distance": distances[but]}
        menaces = self.quitte(x, [k for k, _, _ in chemin])
        self.poser(x, g.sol[but], but, {g.sol[k] for k, _, _ in chemin})
        suite = "" if reste is None else f", reste {r.mesure(reste - distances[but])}"
        self.menaces = [y["id"] for y in menaces]
        return f"{x['nom']} avance de {r.mesure(distances[but])}{suite}."

    def dire_menaces(self, ident):
        """Après un déplacement : les ripostes qu'il permet, pour le MJ."""
        if not self.menaces:
            return ""
        regle = tactique.constante(self.jeu, "RISQUE", None)[0]
        lignes = [f"des.py attaque --arme \"{i}/{tactique.arme_de(self.jeu, self.fiche(self.trouver(i))[1], 'melee')['nom']}\" --contre {ident} --hors-tour \"{regle}\""
                  for i in self.menaces]
        return f"Ce déplacement passe au contact d'un ennemi et provoque une riposte ({regle}), sauf retraite : " + " ; ".join(lignes)

    def situer(self, x):
        """Où est ce combattant, pour le MJ : zone, qui est avec lui, pièces voisines."""
        p = x.get("position") or {}
        if p.get("piece") not in self.pieces:
            return f"PAS SUR LE PLAN : combat.py placer {x['id']} PIECE"
        def noms(l):
            return ", ".join(y["id"] for y in l)
        def dans(i):
            return [y for y in self.d["combattants"] if y is not x and not y["sorti"] and (y.get("position") or {}).get("piece") == i]
        vues, k = self.vues, self.case(x)
        morceaux = [p["piece"] + (f" {k[0]},{k[1]}" if k else "") + ("" if self.visible(x, vues) else " (invisible du joueur)")]
        if dans(p["piece"]):
            morceaux.append(f"avec {noms(dans(p['piece']))}")
        if k:
            contacts = [y for y in self.d["combattants"] if y is not x and not y["sorti"] and self.case(y) and self.grille.contact(k, self.case(y))]
            morceaux.append(f"au contact : {noms(contacts) or 'personne'}")
            if self.reste(x) is not None:
                morceaux.append(f"reste {self.reglage.mesure(self.reste(x))}")
        details = [i + (f" ({t})" if (t := ", ".join(filter(None, ["" if i in vues else "cachée", noms(dans(i))]))) else "")
                   for i in voisines(self.plan, p["piece"])]
        if details:
            morceaux.append(f"pièces voisines : {', '.join(details)}")
        return " ; ".join(morceaux)

    def tour_public(self, vus):
        """Le tour de quelqu'un que le joueur ne voit pas ne se remarque pas : le précédent garde la main."""
        ordre, tour = self.d.get("ordre", []), self.d["tour"]
        if tour is None:
            return None
        avant = [i for i in ordre[:ordre.index(tour) + 1] if i in vus and (i == tour or not self.trouver(i)["sorti"])]
        return avant[-1] if avant else next((i for i in ordre if i in vus and not self.trouver(i)["sorti"]), None)

    def plan_public(self, vus, tour):
        """Le plan affiché au joueur : seulement ce qu'il a découvert, et où son personnage peut aller."""
        vu, vues, r = self.vu, self.vues, self.reglage
        if not vu or not vues:
            return None
        pj = next((x for x in self.d["combattants"] if x["id"] == "pj"), None)
        position = (pj or {}).get("position") or {}
        sortie = {"mode": r.mode, "nom": lire_json(self.c.donnees / "lieux" / f"{self.d['plan']}.json", {}).get("nom"),
                  **{k: vu.get(k, []) for k in ("pieces", "portes", "reperes", "obstacles", "decors", "ambiance")}, "ici": position.get("piece")}
        ordre = self.d.get("ordre", [])
        joue = tour and "pj" in ordre and ordre.index(tour) > ordre.index("pj")
        immobile = not pj or pj["sorti"] or joue or self.vie(pj)[0] == 0
        # Avant le premier round, personne n'a la main : le joueur approche librement.
        sortie["a_toi"] = not immobile and (tour == "pj" or not self.d["round"])
        if not r.cases:
            # Sans mesure, une pièce par round. Une porte vers l'inconnu se passe avec le MJ, qui la raconte.
            if sortie["a_toi"] and not pj.get("traverse"):
                sortie["voisines"] = [i for i in voisines(self.plan, position.get("piece")) if i in vues]
            return sortie
        sortie["portes"] = [centrer_porte(d) for d in vu["portes"]]
        g = Grille(self.plan, r.diagonales, seulement=vues)
        chemin = self.d.get("chemin")
        if chemin and chemin["qui"] in vus and all(tuple(k) in g.sol for k in chemin["cases"]):
            sortie["chemin"] = chemin["cases"]
        depart = pj and self.case(pj)
        if immobile or not depart or depart not in g.sol:
            return sortie
        # Entre deux rounds, le joueur choisit ce qu'il fera au prochain : tout son déplacement est devant lui.
        neuf = self.d["tour"] is None
        reste = self.reste({**pj, "parcouru": {}} if neuf else pj)
        if reste is not None:
            presents = [x for x in self.d["combattants"] if x["id"] in vus]
            prises = self.occupees(pj, parmi=presents)
            parite = 0 if neuf else self.parcouru(pj)["diagonales"]
            sortie["reste"] = r.mesure(reste)
            sortie["accessibles"] = sorted(k for k in g.explorer(depart, self.occupees(pj, True, presents), reste, parite)
                                           if k != depart and k not in prises)
        return sortie

    # ---------- Enregistrement ----------
    def etat_visible(self, x):
        v, m = self.vie(x)
        if v == 0:
            return "hors de combat"
        if x["sorti"]:
            return "sorti du combat"
        return "indemne" if v >= m else "blessé" if v * 2 > m else "mal en point"

    def enregistrer(self):
        vues = self.vues
        # Numéros neutres : l'identifiant d'un PNJ masqué trahirait son identité. Attribués quand le joueur
        # le voit pour la première fois : un numéro manquant trahirait quelqu'un de caché.
        for x in self.d["combattants"]:
            if "numero" not in x and self.visible(x, vues):
                x["numero"] = max((y.get("numero", 0) for y in self.d["combattants"]), default=0) + 1
        ecrire_json(self.secret, self.d)
        rang = {i: n for n, i in enumerate(self.d.get("ordre", []))}
        visibles = sorted((x for x in self.d["combattants"] if self.visible(x, vues)),
                          key=lambda x: (x["sorti"], rang.get(x["id"], 99)))
        cles = {x["id"]: x["id"] if self.c.fiche_connue(x["id"]).exists() and "fiche" not in x and not x.get("masque") else f"c{x['numero']}"
                for x in visibles}
        tour = self.tour_public(cles)
        plan = self.plan_public(cles, tour)
        ecrire_json(self.public, {
            "titre": self.d["titre"], "round": self.d["round"], "tour": cles.get(tour),
            "combattants": [{"id": cles[x["id"]], "nom": x["nom"], "camp": x["camp"], "etat": self.etat_visible(x),
                             "effets": x["effets"], "sorti": x["sorti"],
                             **({"position": x["position"]} if plan and x.get("position") else {})} for x in visibles],
            **({"plan": plan} if plan else {})})

    def fin(self, resume):
        """Clôt le combat et renvoie ce qu'il faut dire au MJ : les vaincus retenus pour l'expérience."""
        import experience
        lignes = experience.retenir_vaincus(self.c, [
            (x["nom"], self.fiche(x)[1], x["camp"], x["sorti"] or self.vie(x)[0] == 0) for x in self.d["combattants"]])
        self.secret.unlink()
        self.public.unlink(missing_ok=True)
        if resume:
            noter(self.c, self.c.scenario(), resume)
        return lignes

    def afficher(self):
        print(f"{self.d['titre']} - round {self.d['round'] or 'pas commencé'}")
        rang = self.d.get("ordre", [])
        for x in sorted(self.d["combattants"], key=lambda x: (x["sorti"], rang.index(x["id"]) if x["id"] in rang else 99)):
            v, m = self.vie(x)
            alerte = self.jeu.appeler("presentation", self.fiche(x)[1], defaut={}).get("alerte")
            details = [f"init. {self.initiative(x)[0]}", f"{self.jauge['nom']} {v}/{m}", x["camp"], alerte,
                       *(e["texte"] + (" (jusqu'à son prochain tour)" if e["rounds"] == "tour" else f" ({e['rounds']} round)" if e["rounds"] else "") for e in x["effets"]),
                       x["sorti"] and "SORTI"]
            print(f"{'->' if x['id'] == self.d['tour'] else '  '} {x['nom']} [{x['id']}] : " + ", ".join(d for d in details if d))
            if self.d.get("plan") and not x["sorti"]:
                print(f"      {self.situer(x)}")
        if self.d["tour"]:
            for a in self.fiche(self.trouver(self.d["tour"]))[1].get("armes", []):
                if a.get("notes"):
                    print(f"   Note de l'arme {a['nom']} : {a['notes']}")
        if oublies := [x["id"] for x in self.d["combattants"] if self.d["round"] and x.get("sans_initiative") and not x["sorti"]]:
            print(f"Initiative jamais donnée (comptée 0) : {', '.join(oublies)}. La donner au prochain round : combat.py round {oublies[0]}=N")
        for geste in self.d.get("gestes", [])[-3:]:
            print(f"Déplacé par le joueur, sur la carte : {geste['texte']}")
        if len(numeros := self.confondables()) > 1:
            print(f"À nommer d'après ce qui les distingue à l'œil, puis n'employer que ces noms : combat.py nommer {numeros[0]} \"…\" (aussi : {', '.join(numeros[1:])}).")
        ennemis = [x for x in self.d["combattants"] if x["camp"] == "ennemi"]
        if ennemis and all(x["sorti"] for x in ennemis):
            print("Plus aucun adversaire debout : si c'est fini, combat.py fin \"Résumé\".")
        if self.d["round"] and not self.d["tour"]:
            print("Round terminé : annoncer les actions, puis « combat.py round QUI=N … ».")


def jouer(k, choix):
    """Tours des adversaires, l'un après l'autre, jusqu'à celui du PJ ou la fin du round. Renvoie le combat à jour."""
    voulus = {}
    for t in choix:
        qui, egal, reste = t.partition("=")
        arme, _, cible = reste.partition("@")
        k.trouver(qui)
        if cible:
            k.trouver(cible)
        voulus[qui] = (arme or None, cible or None)
    if not k.d["round"]:
        raise Erreur("Commencer par « combat.py round QUI=N … ».")
    if k.d["tour"] == "pj":
        if "pj" not in k.d.get("joue", []) and k.agit(k.trouver("pj")):
            raise Erreur("C'est le tour du personnage du joueur : lui demander ce qu'il fait. S'il n'attaque pas : « combat.py suivant », puis « combat.py jouer ».")
        k.suivant()
        k.enregistrer()
    if not k.d["tour"]:
        print("Le round est fini : « combat.py round QUI=N … ».")
        return k
    vues = k.vues
    def sante():
        pj = next((y for y in k.d["combattants"] if y["id"] == "pj"), None)
        return pj and (k.vie(pj)[0], k.jeu.appeler("presentation", k.fiche(pj)[1], defaut={}).get("alerte"))
    avant = sante()
    while k.d["tour"]:
        x = k.trouver(k.d["tour"])
        if x["id"] == "pj" or (x["camp"] != "ennemi" and x["id"] not in voulus):
            break
        if x["id"] in k.d.get("joue", []) and x["id"] not in voulus:
            pass   # il a déjà attaqué, par des.py : seulement passer la main
        elif not k.visible(x, vues) and x["id"] not in voulus:
            print(f"{x['nom']} [{x['id']}] est caché du joueur : pas joué. Pour qu'il agisse : combat.py jouer {x['id']}=ARME.")
        elif not k.jouer_un(x, *voulus.get(x["id"], ())):
            return Combat(k.c)
        k = Combat(k.c)
        pj = next((y for y in k.d["combattants"] if y["id"] == "pj"), None)
        if k.d["tour"] == x["id"]:
            k.suivant()
        k.enregistrer()
        if pj and k.vie(pj)[0] == 0 and sante() != avant:
            print(f"{pj['nom']} est hors de combat : s'arrêter là et raconter.")
            break
    return k


def rafraichir(c, lieu):
    """Le joueur vient de découvrir des pièces de ce lieu : remet à jour ce qu'il voit du combat."""
    try:
        k = Combat(c)
    except Erreur:
        return   # pas de combat
    if k.d.get("plan") == lieu:
        k.enregistrer()


def coordonnees(texte):
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", texte)
    if not m:
        raise argparse.ArgumentTypeError("format attendu : 5,3")
    return tuple(int(n) if n == int(n) else n for n in map(float, m.groups()))


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")
    s = sp.add_parser("debut")
    s.add_argument("titre")
    s.add_argument("--plan", metavar="LIEU")
    sp.add_parser("plan").add_argument("lieu", nargs="?")
    s = sp.add_parser("placer")
    s.add_argument("qui")
    s.add_argument("piece")
    s.add_argument("xy", nargs="?", type=coordonnees, metavar="X,Y")
    s = sp.add_parser("deplacer")
    s.add_argument("qui")
    s.add_argument("piece", nargs="?")
    s.add_argument("--vers", metavar="CIBLE")
    s.add_argument("--max", metavar="DISTANCE", help="distance permise ce round, si ce n'est pas sa vitesse")
    s.add_argument("--au-mieux", action="store_true", help="si c'est trop loin, s'en approcher")
    sp.add_parser("jouer").add_argument("choix", nargs="*", metavar="QUI=ARME[@CIBLE]")
    sp.add_parser("actions").add_argument("qui", nargs="?")
    s = sp.add_parser("reculer")
    s.add_argument("qui", nargs="?", default="pj")
    s.add_argument("--assume", action="store_true", help="le joueur connaît le risque et maintient")
    s = sp.add_parser("ajouter")
    s.add_argument("qui")
    s.add_argument("--nom")
    s.add_argument("--camp", choices=["allié", "ennemi", "neutre"])
    s.add_argument("--figurant", metavar="NOM")
    s.add_argument("--modele", metavar="TYPE", help="fiche type du jeu : fiche.py modeles")
    s.add_argument("--avec", nargs="+", default=[], metavar="CHAMP=VALEUR", help="adapter le modèle")
    s.add_argument("--vie", type=int)
    s.add_argument("--nombre", type=int, default=1)
    s.add_argument("--noms", nargs="+", default=[], metavar="NOM", help="un nom reconnaissable par combattant")
    s.add_argument("--piece", help="où il est, si le combat a un plan")
    s.add_argument("--vitesse", help="déplacement par round, pour un jeu en cases")
    sp.add_parser("round").add_argument("initiatives", nargs="*", metavar="QUI=N")
    sp.add_parser("suivant")
    for nom in ("toucher", "soigner"):
        s = sp.add_parser(nom)
        s.add_argument("qui")
        s.add_argument("nombre", type=int)
    s = sp.add_parser("effet")
    s.add_argument("qui")
    s.add_argument("texte")
    s.add_argument("--rounds", type=lambda t: t if t == "tour" else int(t), help="nombre, ou « tour » : jusqu'à son prochain tour")
    s.add_argument("--retirer", action="store_true")
    sp.add_parser("sortir").add_argument("qui", nargs="+")
    s = sp.add_parser("nommer")
    s.add_argument("qui")
    s.add_argument("nom")
    sp.add_parser("fin").add_argument("resume", nargs="?")
    a = p.parse_args()
    k = Combat(Campagne("active"), nouveau=a.titre if a.cmd == "debut" else None)
    if a.cmd == "ajouter":
        k.ajouter(a.qui, a.nom, a.camp, a.figurant, a.vie, a.nombre, a.piece, a.vitesse, a.modele, paires(a.avec), a.noms)
    elif a.cmd == "debut":
        if a.plan:
            k.lier(a.plan)
        else:
            print(k.rappel_plan())
    elif a.cmd == "plan":
        k.lier(a.lieu)
    elif a.cmd == "placer":
        k.placer(a.qui, a.piece, a.xy)
    elif a.cmd == "deplacer":
        if bool(a.piece) == bool(a.vers):
            raise Erreur("Dire où : combat.py deplacer QUI PIECE, ou combat.py deplacer QUI --vers CIBLE.")
        print(k.deplacer(a.qui, a.piece or a.vers, a.max, a.au_mieux))
        if k.menaces:
            print(k.dire_menaces(a.qui))
    elif a.cmd == "actions":
        return k.actions(a.qui)
    elif a.cmd == "reculer":
        k = k.reculer(a.qui, a.assume)
    elif a.cmd == "jouer":
        k = jouer(k, a.choix)
    elif a.cmd == "round":
        initiatives = {}
        for x in a.initiatives:
            m = re.fullmatch(r"([a-z0-9-]+)=(-?\d+)", x)
            if not m:
                raise Erreur(f"Format attendu : qui=nombre, et non {x!r}.")
            initiatives[m[1]] = int(m[2])
        k.verifier_round()
        k.nouveau_round(initiatives)
    elif a.cmd == "suivant":
        k.suivant()
    elif a.cmd in ("toucher", "soigner"):
        if a.nombre < 0:
            raise Erreur("Nombre positif attendu.")
        k.modifier_vie(a.qui, -a.nombre if a.cmd == "toucher" else a.nombre)
        if a.cmd == "toucher":
            print(*k.chute(k.trouver(a.qui)), sep="\n")
    elif a.cmd == "effet":
        k.effet(a.qui, a.texte, a.rounds, a.retirer)
        if not a.retirer and (connus := tactique.constante(k.jeu, "ETATS", {})):
            regle = next((r for _, r in tactique.etats(k.jeu, {"effets": [{"texte": a.texte}]})), None)
            print(f"{a.texte} : {tactique.expliquer(regle)}. L'outil l'applique." if regle else
                  f"« {a.texte} » : l'outil ne l'applique pas, en tenir compte avec --mod. États appliqués : {', '.join(connus)}.")
    elif a.cmd == "sortir":
        for x in [k.trouver(q) for q in a.qui]:
            x["sorti"] = True
    elif a.cmd == "nommer":
        k.nommer(a.qui, a.nom)
    elif a.cmd == "fin":
        lignes = k.fin(a.resume)
        print("\n".join(["Combat terminé.", *lignes]))
        return
    if a.cmd:
        k.enregistrer()
    k.afficher()


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
