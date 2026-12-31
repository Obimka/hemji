"""Vérifie les dés, les règles et les fiches de Babylon."""
import sys
import unittest
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
for module in ("jeu", "creation"):
    sys.modules.pop(module, None)
import creation  # noqa: E402
import jeu  # noqa: E402
from commun import Erreur, Jeu, lire_json  # noqa: E402

CIBLE = ["--defense-b", "Défense:10", "--actions-b", "2", "--ca-b", "2", "--pv-b", "80"]
# Ce que le site affiche pour ses cinq personnages : PV, PM, corruption, défense, initiative, actions, attaque, bonus de dégâts.
SITE = {"atoc": (100, 2, 4, 22, 14, 4, 17, 1), "wayra": (160, 2, 6, 15, 13, 4, 21, 20), "killa": (110, 2, 5, 15, 13, 5, 14, 2),
        "sumaq": (110, 2, 5, 27, 18, 3, 28, 2), "illapa": (90, 30, 7, 6, 9, 1, None, 1)}


def lancer(ligne, des):
    """Exécute une commande comme des.py, dés imposés dans l'ordre."""
    p = ArgumentParser()
    commun = ArgumentParser(add_help=False)
    commun.add_argument("--qui", default="")
    jeu.commandes(p.add_subparsers(dest="commande"), commun)
    a = p.parse_args(ligne)
    suite = iter(des)
    with patch.object(jeu, "de", lambda faces: next(suite)):
        r, texte = a.f(a)
    assert not list(suite), "dés non utilisés"
    assert texte and "groupes" in jeu.animation(a.commande, r)
    r["couts"] = jeu.couts(a, r)
    return r


def pretires():
    return {d.name: lire_json(d / "personnage.json") for d in sorted((ICI / "pretires").iterdir())}


class Des(unittest.TestCase):
    def test_seuils(self):
        """Table des critiques et des maladresses du site."""
        self.assertEqual([jeu.seuils(n) for n in (1, 2, 3, 9, 10, 14, 15, 19, 20, 21, 22, 28)],
                         [(None, 10), (None, 15), (1, 18), (1, 18), (2, 19), (2, 19), (3, 20), (3, 20), (4, None), (4, None), (5, None), (8, None)])

    def test_jet(self):
        r = lancer(["test", "--bonus", "X:12", "--difficulte", "difficile"], [10])
        self.assertEqual((r["total"], r["marge"], r["reussi"]), (10, 0, True))
        self.assertFalse(lancer(["test", "--bonus", "X:12"], [13])["reussi"])
        self.assertTrue(lancer(["test", "--bonus", "X:12"], [2])["critique"])
        self.assertTrue(lancer(["test", "--bonus", "X:12"], [19])["maladresse"])
        self.assertTrue(lancer(["test", "--bonus", "X:25"], [20])["reussi"])

    def test_impossible_sans_de(self):
        r = lancer(["test", "--bonus", "X:4", "--difficulte", "extreme"], [])
        self.assertEqual((r["de"], r["reussi"]), (None, False))

    def test_oppose(self):
        """La marge ; un critique bat une marge plus grande ; à égalité, la compétence."""
        self.assertEqual(lancer(["oppose", "--a", "X:12", "--b", "Y:14"], [5, 9])["gagnant"], "A")
        self.assertEqual(lancer(["oppose", "--a", "X:5", "--b", "Y:14"], [1, 4])["gagnant"], "A")
        self.assertEqual(lancer(["oppose", "--a", "X:4+8", "--b", "Y:8+4"], [6, 6])["gagnant"], "A")
        self.assertTrue(lancer(["oppose", "--a", "X:5", "--b", "Y:5"], [9, 9])["deux_echecs"])

    def test_peur(self):
        r = lancer(["peur", "--bonus", "Trempe:10", "--niveau", "9"], [15])
        self.assertEqual((r["malus"], r["minutes"]), (5, 7))


class Combat(unittest.TestCase):
    def attaque(self, *plus, des):
        return lancer(["attaque", "--bonus", "Lance:12", "--degats", "2D6+5", *CIBLE, *plus], des)

    def test_touche_et_armure(self):
        r = self.attaque("--defenses", "0", des=[5, 6, 6])
        self.assertEqual((r["total_degats"], r["graves"]), (15, 0))

    def test_blessures(self):
        """Quart des PV : grave ; moitié : critique ; un critique double avant l'armure."""
        r = self.attaque("--defenses", "0", "--mod-degats", "élan:6", des=[5, 6, 6])
        self.assertEqual((r["total_degats"], r["graves"], r["critiques"]), (21, 1, 0))
        r = self.attaque("--defenses", "0", "--mod-degats", "élan:6", des=[1, 6, 6])
        self.assertEqual((r["total_degats"], r["graves"], r["critiques"]), (44, 0, 1))

    def test_defense(self):
        """Il faut une marge supérieure ; chaque défense ne contre qu'une attaque."""
        self.assertFalse(self.attaque(des=[8, 5])["touche"])
        self.assertTrue(self.attaque(des=[7, 5, 1, 1])["touche"])
        r = self.attaque("--actions", "4", "--attaques", "2", des=[8, 5, 8, 1, 1])
        self.assertEqual((len(r["coups"]), r["defenses_faites"]), (1, 1))
        self.assertEqual(self.attaque("--actions", "4", "--attaques", "2", "--a-joue-b", des=[8, 5, 8, 5])["defenses_faites"], 2)

    def test_critique_se_defend_deux_fois(self):
        r = self.attaque("--defenses", "2", des=[2, 5, 5])
        self.assertFalse(r["touche"])
        r = self.attaque("--defenses", "1", des=[2, 5, 3, 3])
        self.assertEqual((r["touche"], r["coups"][0]["double"]), (True, False))

    def test_actions_comptees(self):
        self.assertEqual(self.attaque("--actions", "4", "--defenses", "0", des=[13, 13])["actions"], 2)
        with self.assertRaises(Erreur):
            self.attaque("--actions", "4", "--faites", "3", "--attaques", "2", des=[])

    def test_feinte(self):
        r = self.attaque("--actions", "3", "--feinte", "--feinte-trait", "Feinte:4+8", des=[5, 8, 5, 1, 1])
        self.assertEqual((r["defenses"][0]["total"], r["touche"], r["actions"]), (6, True, 2))

    def test_charge(self):
        r = self.attaque("--actions", "3", "--charge", "--charge-niveau", "3", "--defenses", "0", des=[14, 1, 1])
        self.assertEqual((r["total_degats"], r["actions"]), (2 + 5 + 6 - 2, 2))

    def test_menaces(self):
        r = lancer(["intimider", "--bonus", "I:12", "--b", "Trempe:10"], [5, 8])
        self.assertEqual(r["etats"], [("Intimidé", 2)])
        self.assertEqual(lancer(["railler", "--bonus", "R:12", "--b", "Trempe:10"], [5, 19])["etats"], [("Hors combat", None)])
        self.assertEqual(lancer(["intimider", "--bonus", "I:12", "--b", "Trempe:10"], [20, 5])["etat_soi"], ("Intimidé", 2))


class Magie(unittest.TestCase):
    def test_table(self):
        """Dix sorts par domaine, et chaque case lisible par l'outil."""
        sorts = jeu.table_sorts()
        niveaux = {}
        for (domaine, _), s in sorts.items():
            niveaux.setdefault(domaine, []).append(s["niveau"])
            self.assertIn(jeu.DOMAINES.get(domaine, domaine), jeu.CARAC)
            if s["contre"]:
                self.assertIn(s["contre"], jeu.RESISTE)
            if s["degats"]:
                self.assertGreater(sum(jeu.des_sort(s["degats"].removeprefix("soin "), 3)), 0)
            if s["etat"]:
                self.assertIn(s["etat"].partition(",")[0].replace("nv", "3"), jeu.ETATS)
        enchantement = niveaux.pop("Enchantement")
        self.assertEqual(enchantement, [1, 2, 3, 4])
        self.assertEqual({tuple(v) for v in niveaux.values()}, {tuple(range(1, 11))})
        self.assertEqual(len(niveaux), 11)

    def test_soin(self):
        r = lancer(["sort", "--bonus", "Vitale:10+3", "--sort", "Soin"], [5, 1, 2, 3, 4, 5, 6])
        self.assertEqual((r["coups"][0]["net"], r["couts"]), (21, {"pm": 1}))

    def test_resistance_et_armure(self):
        base = ["sort", "--bonus", "Elémentaire:8+7", "--sort", "Jet de Lave", *CIBLE]
        self.assertFalse(lancer(base, [10, 3])["touche"])
        self.assertEqual(lancer(base, [5, 9])["total_degats"], 70)            # sans armure

    def test_etat(self):
        r = lancer(["sort", "--bonus", "Mentale:8+6", "--sort", "Douleur Mentale", "--volonte-b", "V:10", *CIBLE], [5, 9])
        self.assertEqual(r["etats"][0][0], "Gêné -6")

    def test_niveau_et_impie(self):
        with self.assertRaises(Erreur):
            lancer(["sort", "--bonus", "Vitale:10+3", "--sort", "Chirurgie"], [])
        # Le niveau accessible se lit sur la compétence nue, la puissance avec la spécialisation.
        r = lancer(["sort", "--bonus", "Sang:8+1+5", "--sort", "Transfusion"], [5])
        self.assertEqual((r["nv"], r["couts"]), (6, {"pm": 1, "corruption": -1}))
        self.assertEqual(lancer(["sort", "--bonus", "Foi:8+4", "--sort", "Œil Intérieur"], [5])["couts"], {"foi": 2})


class Fiches(unittest.TestCase):
    def test_modeles(self):
        for ident, m in lire_json(ICI / "modeles.json").items():
            with self.subTest(ident):
                f = m["fiche"]
                self.assertEqual(jeu.controler(f), [])
                self.assertTrue(m["nom"] and m["source"] and f["description"])
                self.assertIn("--volonte-b", jeu.cible(f))
                for a in f["armes"]:
                    lancer(["attaque", *jeu.arme(f, a["nom"]), *jeu.cible(f), "--attaques", "1"], [20])

    def test_pretires(self):
        for nom, f in pretires().items():
            with self.subTest(nom):
                self.assertEqual(jeu.controler(f), [])
                self.assertTrue((ICI / "pretires" / nom / "portraits" / f["portrait"]).exists())
                self.assertEqual(creation.derivees(f), f["derivees"])
                self.assertTrue(all(a["degats_totaux"] == jeu.degats_arme(f, a) for a in f["armes"]))
                if nom not in SITE:                          # les nôtres : budget de création exact
                    self.assertEqual(creation.examiner(f), (creation.POINTS_CARACS, creation.POINTS_COMPETENCES, []))
                    continue
                a = f["armes"][0]
                attaque = jeu.lire_trait("X:" + jeu.valeur_arme(f, a, 0)).total if len(f["armes"]) > 1 else None
                d = f["derivees"]
                self.assertEqual((f["pv"]["max"], f["pm"]["max"], f["corruption_max"], d["defense"], d["initiative"], d["actions"], attaque, int(d["degats"])),
                                 SITE[nom])

    def test_malus(self):
        f = pretires()["atoc"]
        self.assertEqual(jeu.valeur(f, "Vol à la tire")[1], "9+10+3")
        f |= {"graves": 1, "critiques": 1, "mort": 1}
        self.assertEqual(jeu.malus(f), 7)
        self.assertEqual(jeu.malus(f | {"endure": 2}), 5)
        self.assertEqual(jeu.malus(f | {"rage": True}), 1)
        self.assertEqual(jeu.valeur(f, "Furtivité")[1], "10+8+5-7")

    def test_armure_lourde(self):
        f = pretires()["atoc"] | {"armure": {"nom": "Plaques", "ca": 4}}
        self.assertEqual(jeu.valeur(f, "Furtivité")[1], "10+8+5-4")
        self.assertEqual(jeu.valeur(f, "Vigilance")[1], "7+5")
        self.assertEqual(jeu.encombrement(f | {"armure": {"nom": "Plaques", "ca": 4, "enchantee": True}}), 0)

    def test_fleches(self):
        """Une flèche par attaque : la première est comptée par l'outil commun, les autres ici."""
        f = pretires()["aquilo"]
        base = ["attaque", *jeu.arme(f, "Arc court"), *CIBLE, "--defenses", "0"]
        self.assertEqual(lancer([*base, "--attaques", "3"], [20, 20, 20])["couts"], {"Flèches": 2})
        self.assertEqual(lancer([*base, "--attaques", "1"], [20])["couts"], {})

    def test_munitions_et_tir(self):
        arc = {"nom": "Arc", "competence": "Arc / Tir", "degats": "2D6", "portee": 30}
        for distance, refuse in ((3, True), (31, True), (20, False)):
            ctx = SimpleNamespace(genre="distance", distance=distance, arme=arc, k=None, x=None)
            if refuse:
                self.assertRaises(Erreur, jeu.situation, ctx)
            else:
                self.assertEqual(jeu.situation(ctx), [])

    def test_creation(self):
        f = pretires()["illapa"]
        self.assertEqual(creation.examiner(f)[2], [])
        f["caracs"]["essence"] = 12
        self.assertTrue(any("Essence" in e for e in creation.examiner(f)[2]))
        self.assertEqual(len(creation.metiers()), 63)
        for carac, requis, bonus in creation.metiers().values():
            self.assertTrue(requis in jeu.CARAC or requis == "une magie", requis)
            self.assertTrue(bonus in jeu.CARAC or "par jour" in bonus or bonus.startswith("PM"), bonus)


class Peuples(unittest.TestCase):
    def test_proportions(self):
        """Tout le dé : 10 Humains, 5 du pays, 4 d'ailleurs, 1 Extérieur."""
        import peuples
        self.assertEqual({*peuples.PEUPLES.values(), "Humain"}, set(jeu.RACES))
        for marche, natif in peuples.PEUPLES.items():
            tires = []
            for d in range(1, 21):
                with patch.object(peuples, "de", lambda faces, d=d: d if faces == 20 else faces):
                    tires.append(peuples.tirer(marche)[0])
            self.assertEqual((tires.count(natif), tires.count("Humain"), tires.count("Extérieur")), (5, 10, 1))

    def test_portrait_du_peuple(self):
        """Chaque peuple a son apparence, au masculin comme au féminin ; sans peuple, pas de portrait."""
        import images
        essai = Jeu(ICI.name)
        for nom in [*jeu.RACES, "Extérieur"]:
            self.assertTrue(images.apparence(essai, [nom]))
        self.assertIn("beak", images.apparence(essai, ["femme-oiseau", None]))
        self.assertIn("wolf", images.apparence(essai, ["Extérieur", "Homme-Loup"]))
        for valeurs in ([], [None], ["Homme-Poisson"]):
            self.assertRaises(Erreur, images.apparence, essai, valeurs)


class Manifeste(unittest.TestCase):
    def test_reperes(self):
        """Chaque repère de jeu.json désigne une ligne de regles/."""
        import regles
        essai = Jeu(ICI.name)
        textes = [t for _, _, t in regles.entrees(essai)]
        self.assertEqual([d for r in essai.manifeste["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])


class Repos(unittest.TestCase):
    def pretire(self, **k):
        import json
        return {**json.loads(next((ICI / "pretires").glob("*/personnage.json")).read_text(encoding="utf-8")), **k}

    def passer(self, f, minutes, repos=0, memo=None, faveur=1, instant=0):
        """Laisse passer du temps sur cette fiche ; renvoie la récupération."""
        from commun import Jeu
        from recuperation import Recuperation
        essai = Jeu(ICI.name)
        r = Recuperation(essai, f, {} if memo is None else memo, minutes, repos, faveur, instant)
        jeu.recuperer(f, r)
        r.compteurs()
        return r

    def test_recuperer(self):
        f = self.pretire(pv={"actuels": 100, "max": 120}, pm={"actuels": 0, "max": 6}, foi={"actuels": 0, "max": 5}, compteurs={"Destin": {"reste": 0, "max": 5}})
        memo = {}
        with patch.object(jeu, "de", return_value=20):     # Foi : maladresse, une semaine d'attente
            self.passer(f, 480, 480, memo)
            self.assertEqual((f["pv"]["actuels"], f["pm"]["actuels"], f["compteurs"]["Destin"]["reste"]), (120, 6, 5))
            self.assertEqual(memo["foi"], 7 * 1440)
        with patch.object(jeu, "de", return_value=1):
            r = self.passer(f, 1440, 480, memo, instant=1440)
            self.assertNotIn("Foi", r.jets[0][3])
            self.assertTrue(jeu.animation(r.jets[0][0], r.jets[0][2]))


if __name__ == "__main__":
    unittest.main()
