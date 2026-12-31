"""Vérifie les dés, les règles et les fiches de Shadowrun, sans dépendre des livres."""
import sys
import unittest
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
sys.modules.pop("jeu", None)
import jeu  # noqa: E402
from commun import Erreur, Jeu, lire_json  # noqa: E402

CIBLE = ["--b", "Réaction:4", "--con-b", "3", "--vol-b", "3", "--rea-b", "4", "--balistique-b", "6", "--impact-b", "4", "--restes-b", "0:10"]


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
    assert texte and jeu.animation(a.commande, r)["groupes"]
    r["couts"] = jeu.couts(a, r)
    return r


def pretires():
    return {d.name: lire_json(d / "personnage.json") for d in sorted((ICI / "pretires").iterdir())}


class Des(unittest.TestCase):
    def test_reserve(self):
        r = lancer(["test", "--bonus", "X:6", "--seuil", "2"], [5, 6, 1, 1, 2, 3])
        self.assertEqual((r["succes"], r["reussi"], r["complication"]), (2, True, False))
        r = lancer(["test", "--bonus", "X:4", "--seuil", "1"], [5, 1, 1, 3])
        self.assertEqual((r["reussi"], r["complication"], r["critique"]), (True, True, False))
        self.assertTrue(lancer(["test", "--bonus", "X:4"], [2, 1, 1, 3])["critique"])

    def test_chance(self):
        """Avant le jet : dés en plus et règle des six ; sans réserve, la Chance seule, sans relance."""
        chance = ["--chance", "--chance-des", "2", "--chance-reste", "1"]
        r = lancer(["test", "--bonus", "X:2", *chance], [6, 2, 3, 4, 6, 5])
        self.assertEqual((r["succes"], r["couts"]), (3, {"chance": 1}))
        self.assertEqual(lancer(["test", "--bonus", "X:1", "--mod", "nuit:-3", *chance], [6, 2])["succes"], 1)
        with self.assertRaises(Erreur):
            lancer(["test", "--bonus", "X:2", "--chance", "--chance-des", "2"], [])

    def test_oppose_egalite_au_defenseur(self):
        self.assertEqual(lancer(["oppose", "--a", "X:1", "--b", "Y:1", "--nom-a", "Lui"], [5, 5])["gagnant"], "B")

    def test_etendu(self):
        r = lancer(["etendu", "--bonus", "X:3", "--seuil", "3"], [5, 5, 2, 6, 2])
        self.assertEqual((r["total"], r["reussi"], len(r["jets"])), (3, True, 2))

    def test_pirater(self):
        r = lancer(["pirater", "--bonus", "X:2", "--pare-feu", "2", "--furtivite", "2"], [5, 5, 5, 5])
        self.assertTrue(r["reussi"] and r["alerte"])
        self.assertEqual(lancer(["pirater", "--bonus", "X:1", "--pare-feu", "1", "--acces", "securite"], [2, 2])["seuil"], 4)


class Combat(unittest.TestCase):
    def test_attaque(self):
        """5P -1, 2 nets : 7 contre armure 5 ; le reste coche des cases."""
        r = lancer(["attaque", "--bonus", "Pistolet:3", "--degats", "5P", "--pa", "-1", *CIBLE], [5, 5, 2, 1, 2, 3, 4, 5, 5, 2, 2, 2, 2, 2, 2])
        self.assertEqual((r["vd"], r["physique"], r["a_terre"]), ("7P", 5, True))

    def test_armure_rend_etourdissant(self):
        base = ["attaque", "--bonus", "X:1", "--degats", "4P", *CIBLE[:-1]]
        r = lancer([*base, "2:10"], [5, 1, 2, 3, 4, *[2] * 9])
        self.assertEqual((r["vd"], r["etourdissant"], r["physique"]), ("5E", 2, 3))
        # Une rafale serrée n'aide pas à percer l'armure ; large, elle gêne la défense.
        r = lancer([*base, "10:10", "--rafale", "courte", "--chargeur", "Ch"], [5, 1, 2, 3, 4, *[2] * 9])
        self.assertEqual((r["vd"], r["couts"]), ("7E", {"Ch": 2}))
        self.assertEqual(lancer([*base, "10:10", "--rafale", "courte", "--large"], [5, 1, 2, *[2] * 9])["vd"], "5E")

    def test_electricite(self):
        r = lancer(["attaque", "--bonus", "X:1", "--degats", "6E(e)", *CIBLE], [5, 1, 2, 3, 4, *[2] * 5, *[5] * 3, *[2] * 5])
        self.assertEqual(r["electrocute"], ("Secoué", 3))

    def test_armure_durcie(self):
        """Un esprit ignore une balle, pas une arme magique."""
        esprit = ["attaque", "--bonus", "X:1", "--degats", "5P", "--b", "Réaction:0", "--con-b", "1", "--balistique-b", "8", "--impact-b", "8", "--durcie-b", "magie"]
        self.assertFalse(lancer(esprit, [5])["touche"])
        self.assertEqual(lancer([*esprit, "--magique"], [5, 2])["physique"], 6)

    def test_chute(self):
        """Constitution + demi-impact, arrondi au-dessous."""
        r = lancer(["encaisser", "--bonus", "Encaissement impact:8", "--armure-valeur", "5", "--degats", "6P(chute)"], [5, 2, 2, 2, 2])
        self.assertEqual((r["encaisse"]["reserve"], r["sur_soi"]["physique"]), (5, 5))

    def test_portee_et_recul(self):
        self.assertEqual([jeu.portee("pistolet lourd", d) for d in (5, 6, 40, 60)], [0, -1, -3, -6])
        self.assertEqual(jeu.portee("grenade", 20, 5), -1)
        with self.assertRaises(Erreur):
            jeu.portee("taser", 21)
        premier, total = jeu.recul(3, None, 2)
        self.assertEqual((premier, jeu.recul(3, total, 2)[0]), (0, 3))
        self.assertEqual(jeu.recul(1, 0, 0)[0], 1)

    def test_passes(self):
        def passe(*argv):
            return jeu.phase(SimpleNamespace(argv=list(argv), k=SimpleNamespace(d={"round": 2})))
        self.assertEqual(passe(), passe("--hors-tour", "deuxième tir"))
        self.assertEqual(passe("--hors-tour", "passe 2, deuxième tir"), [2, 2])

    def test_blessures(self):
        f = {"physique": {"max": 10, "actuels": 4}, "etourdissant": {"max": 10, "actuels": 7}, "caracs": {"reaction": 3}}
        self.assertEqual((jeu.blessures(f), jeu.initiative(f)[0]), (3, -3))
        f["douleur_ignoree"] = 1
        self.assertEqual(jeu.blessures(f), 1)

    def test_mourant(self):
        f = {"caracs": {"constitution": 3}, "physique": {"max": 10, "actuels": 0, "debordement": 3}, "etourdissant": {"max": 10, "actuels": 9}}
        self.assertIn("Mourant", jeu.presentation(f)["alerte"])
        f["physique"]["debordement"] = 4
        self.assertEqual(jeu.presentation(f)["alerte"], "Mort")


class Magie(unittest.TestCase):
    LANCEUR = ["--bonus", "Sorts:3", "--magie", "4", "--drain", "2", "--restes", "10:10"]

    def test_table(self):
        sorts = jeu.table_sorts()
        self.assertGreater(len(sorts), 70)
        self.assertEqual({n for n, s in sorts.items() if jeu.valeur_drain(s["drain"]) is None},
                         {"Antidote", "Guérir une maladie", "Désintoxication", "Soins", "Résister à la douleur", "Stabilisation"})
        self.assertEqual((jeu.drain(5, 3), jeu.drain(2, -3)), (5, 1))

    def test_combat_direct(self):
        """Pas d'armure ; dommages égaux à la puissance ; surplus payé en Drain."""
        r = lancer(["sort", *self.LANCEUR, "--sort", "Éclair mana", "--puissance", "4", "--surplus", "1", *CIBLE], [5, 5, 2, 2, 3, 4, 2, 2])
        self.assertEqual((r["physique"], r["sur_soi"]), (5, {"etourdissant": 3, "physique": 0}))

    def test_combat_indirect(self):
        r = lancer(["sort", *self.LANCEUR, "--sort", "Lance-flammes", "--puissance", "4", *CIBLE], [5, 5, 2, 2, 3, 4, 2, 5, 2, 2, 2, 2, 5, 5])
        self.assertEqual(r["physique"], 5)

    def test_puissance_au_dela_de_la_magie(self):
        r = lancer(["sort", *self.LANCEUR, "--sort", "Lumière", "--puissance", "6"], [5, 2, 2, 2, 2])
        self.assertEqual(r["sur_soi"]["physique"], 2)
        with self.assertRaises(Erreur):
            lancer(["sort", *self.LANCEUR, "--sort", "Lumière", "--puissance", "9"], [])

    def test_esprit(self):
        r = lancer(["esprit", "invoquer", *self.LANCEUR, "--puissance", "3"], [5, 5, 2, 5, 2, 2, 5, 2])
        self.assertEqual((r["nets"], r["sur_soi"]["etourdissant"]), (1, 1))


class Fichiers(unittest.TestCase):
    def test_reperes(self):
        """Chaque repère de jeu.json désigne une ligne de regles/."""
        import regles
        essai = Jeu(ICI.name)
        textes = [t for _, _, t in regles.entrees(essai)]
        self.assertEqual([d for r in essai.manifeste["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_modeles(self):
        for ident, m in lire_json(ICI / "modeles.json").items():
            with self.subTest(ident):
                f = m["fiche"]
                self.assertEqual(jeu.controler(f), [])
                self.assertTrue(jeu.cible(f))
                for a in f["armes"]:
                    self.assertTrue(jeu.arme(f, a["nom"]))

    def test_pretires(self):
        """400 points de création, moniteurs et initiative justes, essence et chargeurs tenus."""
        for ident, f in pretires().items():
            with self.subTest(ident):
                self.assertEqual(jeu.controler(f), [])
                self.assertEqual(sum(n for _, n in jeu.budget(f)), 400)
                self.assertEqual(f["physique"]["max"], jeu.moniteur(jeu.carac(f, "constitution")))
                self.assertEqual(f["etourdissant"]["max"], jeu.moniteur(jeu.carac(f, "volonte")))
                self.assertEqual(f["initiative"], jeu.carac(f, "reaction") + jeu.carac(f, "intuition"))
                self.assertLessEqual(len(f.get("sorts") or []), 2 * f["competences"].get("Lancement de sorts", 0))
                self.assertEqual(sum(p["cout"] for p in f.get("pouvoirs") or []), f["magie"] if f.get("pouvoirs") else 0)
                self.assertTrue((ICI / "pretires" / ident / "portraits" / f["portrait"]).exists())
                for a in f["armes"]:
                    self.assertEqual(jeu.chargeur(a) in f["compteurs"], bool(a.get("chargeur")))

    def test_traits_lus(self):
        f = pretires()["cendre"]
        self.assertEqual(jeu.valeur(f, "AK-97")[1], 13)
        self.assertEqual(jeu.valeur(f, "Agilité+Lames")[1], 11)
        self.assertEqual(jeu.valeur(f, "Encaissement")[1], 16)
        self.assertEqual(jeu.valeur(f, "Négociation")[1], 1)
        with self.assertRaises(Erreur):
            jeu.valeur(f, "Médecine")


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

    def test_bonus_de_recuperation(self):
        f = {"traits": [{"nom": "Guérison rapide"}], "pouvoirs": [{"nom": "Guérison rapide 3"}]}
        self.assertEqual([n for _, n in jeu.guerison_rapide(f)], [2, 3])
        f = self.pretire(etourdissant={"max": 10, "actuels": 2}, recuperation=[{"nom": "Doc", "jet": 4}])
        r = self.passer(f, 60, 60)
        self.assertEqual(r.jets[0][2]["reserve"], jeu.carac(f, "constitution") + jeu.carac(f, "volonte") + 4)

    def test_recuperer(self):
        def f():
            return self.pretire(physique={"max": 10, "actuels": 7}, etourdissant={"max": 10, "actuels": 9}, chance={"max": 4, "actuels": 0})
        with patch.object(jeu, "de", return_value=5):
            a = f()
            self.passer(a, 480, 480)
            self.assertEqual((a["physique"]["actuels"], a["etourdissant"]["actuels"], a["chance"]["actuels"]), (7, 10, 4))
            self.passer(a, 1440, 1440)
            self.assertEqual(a["physique"]["actuels"], 10)
        with patch.object(jeu, "de", return_value=1):      # complication : l'heure suivante ne compte pas
            r = self.passer(f(), 120, 120)
            self.assertEqual(len(r.jets), 1)
        self.assertEqual(jeu.apres_experience(x := {"karma_total": 27}) and x["reputation"], 2)


if __name__ == "__main__":
    unittest.main()
