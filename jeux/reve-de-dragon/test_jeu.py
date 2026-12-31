"""Vérifie les dés, la carte et les calculs de Rêve de Dragon contre les tables et les exemples du livre."""
import sys
import unittest
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
sys.modules.pop("jeu", None)
import creation  # noqa: E402
import jeu  # noqa: E402
import tmr  # noqa: E402
from commun import Erreur, lire_json  # noqa: E402

# Nitouche, l'exemple du livre du voyageur (p. 24-26).
NITOUCHE = {
    "nom": "Nitouche", "haut_revant": True, "beaute": 13,
    "caracs": {"taille": 9, "apparence": 11, "constitution": 13, "force": 9, "agilite": 12, "dexterite": 12, "vue": 10, "ouie": 12,
               "odorat_gout": 7, "volonte": 12, "intellect": 12, "empathie": 13, "reve": 15, "chance": 10},
    "competences": {"Dague": 0, "Corps à corps": 0, "Esquive": 2, "Dague de jet": 0, "Chant": 1, "Course": -2, "Discrétion": 3,
                    "Escalade": 0, "Saut": -2, "Séduction": 0, "Vigilance": 3, "Équitation": 0, "Musique": 1,
                    "Survie en extérieur": 0, "Survie en cité": 3, "Survie en forêt": -3, "Chirurgie": 2, "Natation": 0,
                    "Alchimie": -3, "Astrologie": 1, "Botanique": 0, "Écriture": 3, "Légendes": 2, "Médecine": -1, "Zoologie": -2,
                    "Oniros": -2, "Hypnos": 3, "Narcos": 0},
}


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
    return r


def attaque(des, *options, dom=3):
    return lancer(["attaque", "--a", "Épée:14", "--niveau", "3", "--dom", str(dom), "--endurance", "22", *options], des)


class Regles(unittest.TestCase):
    def test_reperes(self):
        """Chaque repère de jeu.json désigne une ligne de regles/."""
        import regles
        from commun import Jeu
        essai = Jeu(ICI.name)
        textes = [t for _, _, t in regles.entrees(essai)]
        self.assertEqual([d for r in essai.manifeste["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_resolution(self):
        """Pourcentages cités dans les exemples du livre."""
        for carac, aj, attendu in ((14, -4, 42), (13, -3, 45), (13, 4, 91), (14, 3, 91), (10, -7, 15), (8, -6, 16), (10, -3, 35),
                                   (12, 0, 60), (7, -5, 17), (13, -6, 26), (13, -1, 58), (12, -1, 54), (10, -4, 30), (4, -9, 2), (15, 0, 75)):
            self.assertEqual(jeu.chances(carac, aj), attendu, (carac, aj))
        self.assertEqual([jeu.chances(12, x) for x in (-11, -16, -17)], [1, 1, 0])

    def test_qualites(self):
        self.assertEqual(jeu.seuils(30), (6, 15, 86, 94))
        self.assertEqual(jeu.seuils(78), (16, 39, 96, 99))
        self.assertEqual([jeu.seuils(x)[2:] for x in (3, 10, 50, 81, 100)], [(81, 92), (82, 92), (90, 96), (97, 100), (100, 100)])
        self.assertEqual([jeu.qualite(x, 30) for x in (6, 7, 16, 31, 86, 94)], [5, 4, 3, 2, 1, 0])
        self.assertEqual(jeu.qualite(100, 120), 2)               # au-delà de 100 %, un 00 rate sans gravité
        self.assertEqual([jeu.qualite(x, 1, -11) for x in (1, 2, 90)], [3, 1, 0])
        self.assertEqual(jeu.qualite(1, 0, -17), 0)

    def test_nitouche(self):
        d = jeu.derivees(NITOUCHE["caracs"])
        self.assertEqual(d["derivees"], {"melee": 10, "tir": 11, "lancer": 10, "derobee": 12})
        self.assertEqual((d["vie"], d["endurance"], d["sc"], d["sust"], d["dom"], d["fatigue"]), (11, 23, 4, 2, 0, 46))
        self.assertEqual(jeu.cout_creation(NITOUCHE), 2735)     # somme des coûts imprimés ; le livre en annonce 2715
        self.assertEqual(creation.examiner(NITOUCHE)[0], 160)
        self.assertEqual(creation.examiner(NITOUCHE)[3], [])

    def test_couts(self):
        self.assertEqual([jeu.cout_competence(n, v) for n, v in (("Chirurgie", 3), ("Oniros", 0), ("Commerce", 3), ("Bouclier", 3), ("Chant", 3))],
                         [175, 115, 160, 140, 120])
        self.assertEqual(jeu.cout_competence("Thanatos", 0), 230)
        self.assertEqual(jeu.cout_creation({"competences": {"Épée à 1 main": 3, "Masse à 1 main": 1, "Hache à 1 main": -2}}), 160)

    def test_fatigue(self):
        self.assertEqual(jeu.segments(23), [3, 4, 4, 4, 4, 4, 3, 4, 4, 4, 4, 4])
        self.assertEqual(jeu.segments(16), [2, 3, 3, 2, 3, 3, 2, 3, 3, 2, 3, 3])
        self.assertTrue(all(sum(jeu.segments(e)) == 2 * e for e in range(6, 60)))
        self.assertEqual([jeu.malus_fatigue(n, 23) for n in (0, 11, 12, 13, 23, 24, 46, 60)], [0, 0, -1, -1, -1, -2, -7, -7])

    def test_blessures(self):
        self.assertEqual([jeu.blessure(n)[0] for n in (10, 11, 15, 16, 19, 20)], ["contusion", "légère", "légère", "grave", "grave", "critique"])
        self.assertEqual(jeu.blessure(28)[2], 12)                # l'exemple de la p. 65
        self.assertEqual(jeu.blessure(21, True), ("légère", None, 1))

    def test_attaque(self):
        self.assertFalse(attaque([64], "--difficulte", "-4")["touche"])
        r = attaque([40, 80, 6, 6, 3, 2], "--difficulte", "-4", "--b", "Esquive:10+3", "--protection", "2")
        self.assertEqual((r["blessure"], r["perte_endurance"], r["perte_vie"]), ("légère", 3, 0))
        self.assertEqual(attaque([40, 80, 6, 6, 3, 15], "--difficulte", "-4", "--b", "Esquive:10+3", "--protection", "2")["encaissement"]["sonne"], False)
        self.assertFalse(attaque([40, 20], "--difficulte", "-4", "--b", "Esquive:10+3")["touche"])
        self.assertIn("maladresse", attaque([99, 10, 1], "--difficulte", "-4"))
        self.assertRaises(Erreur, attaque, [], "--difficulte", "2")

    def test_particulieres(self):
        r = attaque([1, 5, 5, 6, 6, 2], "--difficulte", "0")     # force d'office : 10 + 3 + 5
        self.assertEqual((r["option"], r["encaissement"]["total"], r["blessure"], r["perte_vie"]), ("force", 18, "grave", 2))
        r = attaque([1, 40, 5, 5, 2, 1], "--difficulte", "-4", "--option", "finesse", "--b", "Esquive:10+3")
        self.assertEqual(r["defense"]["limite"], 22)
        self.assertTrue(r["touche"])                             # 45 % : 40 passe, mais il fallait 22
        self.assertEqual(r["encaissement"]["total"], 13)
        self.assertEqual(attaque([1, 1, 1, 1], "--difficulte", "-4", "--option", "rapidite", "--lente")["option"], "force")
        r = attaque([1, 1, 1, 1], "--difficulte", "-4", "--option", "rapidite")
        self.assertEqual((r["option"], r["encaissement"]["total"]), ("rapidite", 5))

    def test_surprise(self):
        r = attaque([40, 8, 6], "--surprise", "--protection", "2", "--b", "Esquive:10+3")   # 14 + 13 - 2
        self.assertEqual((r["attaque"]["ajustement"], r["encaissement"]["total"], r["perte_endurance"], r["perte_vie"]), (9, 25, 22, 9))
        self.assertTrue(attaque([40, 30, 5, 5, 1], "--difficulte", "-3", "--demi-surprise", "--b", "Esquive:10+3")["touche"])

    def test_tir(self):
        self.assertRaises(Erreur, attaque, [10], "--genre", "tir", "--b", "Bouclier:10+3")
        r = attaque([1, 90, 5, 5, 1, 1, 9], "--genre", "tir", "--difficulte", "-3", "--b", "Bouclier:10+3", "--difficulte-b", "-5", dom=2)
        self.assertEqual((r["option"], r["encaissement"]["total"]), ("force", 17))
        self.assertRaises(Erreur, attaque, [], "--genre", "tir", "--charge")

    def test_evanouissement(self):
        r = lancer(["encaissement", "--dom", "7", "--endurance", "5"], [5, 5, 6, 6])
        self.assertEqual((r["blessure"], r["perte_vie"]), ("grave", 3))       # 2, et 1 pour l'endurance à zéro
        r = lancer(["encaissement", "--dom", "7", "--endurance", "0"], [5, 5, 6, 6])
        self.assertEqual(r["perte_vie"], 2)                                    # déjà évanoui

    def test_seuils_d20(self):
        self.assertTrue(lancer(["seuil", "--trait", "Vie:11"], [11])["reussi"])
        self.assertTrue(lancer(["seuil", "--trait", "Vie:11"], [20])["mort"])
        self.assertFalse(lancer(["seuil", "--trait", "Endurance:25"], [20])["reussi"])
        self.assertEqual([lancer(["refoulement", "--points", "4"], [x])["reussi"] for x in (4, 5)], [False, True])

    def test_oppose(self):
        base = ["oppose", "--a", "Agilité:12", "--niveau", "3", "--b", "Ouïe:10", "--nom-a", "X", "--nom-b", "Y", "--difficulte", "-2"]
        self.assertEqual(lancer(base, [10])["gagnant"], "X")
        r = lancer(base, [80, 60])
        self.assertEqual((r["gagnant"], r["b"]["ajustement"]), ("Y", 2))
        self.assertEqual(lancer(base, [80, 61])["gagnant"], "X")

    def test_reve(self):
        self.assertEqual(lancer(["ddr"], [7, 7, 8])["total"], 14)
        self.assertEqual(lancer(["ddr"], [8])["total"], 0)
        r = lancer(["rencontre", "--case", "H5"], [8, 7, 55, 4, 5])           # l'exemple de la p. 110
        self.assertEqual((r["rencontre"], r["force"]), ("Changeur de rêve", 9))
        self.assertNotIn("rencontre", lancer(["rencontre", "--case", "I5"], [6]))
        self.assertEqual(lancer(["rencontre", "--case", "D13", "--certaine"], [98, 8])["force"], 7)
        self.assertTrue(all(len(v) == 10 and list(v) == sorted(v) for v in jeu.TABLE_RENCONTRES.values()))
        self.assertEqual({g for k in jeu.TABLE_RENCONTRES for g in k}, set(tmr.GENRES.values()))
        sort = ["sort", "--trait", "Rêve:15", "--niveau", "3", "--difficulte", "-8", "--cout", "7"]     # 37 %
        self.assertEqual([lancer(sort, [x])["cout"] for x in (5, 30, 60, 99)], [3, 7, 0, 10])

    def test_stress(self):
        s = ["stress", "--trait", "Points de rêve:15", "--points", "13"]
        r = lancer(s, [67])                                                    # l'exemple de la p. 78
        self.assertEqual((r["gain"], r["reste"]), (6, 6))
        self.assertEqual(lancer(s, [3, 90])["gain"], 13)
        self.assertEqual(lancer(s, [3, 20])["gain"], 19)

    def test_carte(self):
        """Les nombres de cases annoncés par le livre, et l'exemple de la p. 110."""
        self.assertEqual(Counter(g for g, _ in tmr.CASES.values()), {
            "cité": 22, "sanctuaire": 6, "plaines": 30, "collines": 14, "forêt": 15, "monts": 16, "désert": 9, "gouffre": 10,
            "nécropole": 8, "désolation": 11, "pont": 6, "marais": 9, "lac": 10, "fleuve": 23})
        for a, b in (("J4", "I5"), ("I5", "H5"), ("L11", "K12"), ("H10", "G11"), ("G13", "F13"), ("F13", "E13"), ("E13", "D13")):
            self.assertIn(b, tmr.voisines(a).values(), (a, b))
        for c in tmr.CASES:
            for v in tmr.voisines(c).values():
                self.assertIn(c, tmr.voisines(v).values())
        self.assertEqual(tmr.lire_genre("Forêts"), "forêt")
        self.assertTrue(all(tmr.CASES[c][0] not in tmr.HUMIDES for c in tmr.chemin("J4", "D13", sec=True)))

    def test_fiche(self):
        f = creation.completer({**NITOUCHE, "caracs": dict(NITOUCHE["caracs"]), "type": "pj",
                                "armes": [{"nom": "Dague", "competence": "Dague", "dom_arme": 1}]})
        self.assertEqual(jeu.controler(f), [])
        self.assertEqual(jeu.valeur(f, "agilité+escalade"), ("Agilité + Escalade", "12+0"))
        self.assertEqual(jeu.valeur(f, "Agilité+Escalade+Saut")[1], "12-2")    # la plus basse compte
        self.assertEqual(jeu.valeur(f, "Esquive")[1], "12+2")
        self.assertEqual(jeu.valeur(f, "Dague")[1], "10+0")
        self.assertEqual(jeu.valeur(f, "Vie"), ("Vie", "11"))
        self.assertEqual(jeu.valeur(f, "Force+Maçonnerie")[1], "9-8")
        self.assertRaises(Erreur, jeu.valeur, f, "Rêve+Thanatos")              # -11 : inutilisable
        self.assertRaises(Erreur, jeu.valeur, f, "Groin:12")
        self.assertEqual(jeu.presentation(f), {})
        f["vie"]["actuels"] = 9
        f["fatigue"]["cochees"] = 13
        self.assertEqual(jeu.acteur(f), ["--etat", "-3"])
        self.assertIn("-3", jeu.presentation(f)["alerte"])
        f["vie"] = {"actuels": 0, "max": 11, "en_dessous": 5}
        self.assertIn("Mort", jeu.presentation(f)["alerte"])

    def test_modeles(self):
        """Chaque modèle est une fiche correcte, dont les armes et la défense se lisent."""
        from commun import Jeu
        from fiche import instancier
        entier = Jeu(ICI.name)
        self.assertGreaterEqual(len(entier.modeles), 5)
        for ident in entier.modeles:
            f = instancier(entier, ident)
            self.assertEqual(jeu.controler(f), [], ident)
            self.assertTrue(f["description"] and f["armes"] and "--b" in jeu.cible(f), ident)
            for a in f["armes"]:
                self.assertIn("--dom", jeu.arme(f, a["nom"]), ident)
                self.assertRegex(jeu.valeur(f, a["nom"])[1], r"^\d+[+-]\d+$")

    def test_pretires(self):
        """Les personnages prêts à jouer respectent les règles de création."""
        fiches = sorted((ICI / "pretires").glob("*/personnage.json"))
        self.assertGreaterEqual(len(fiches), 2)
        for x in fiches:
            f = lire_json(x)
            self.assertEqual(jeu.controler(f), [], x.parent.name)
            self.assertEqual(creation.examiner(f)[3], [], x.parent.name)
            self.assertGreater(creation.examiner(f)[1], 2950, x.parent.name)
            for a in f["armes"]:
                jeu.arme(f, a["nom"])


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
        def f(**k):
            return self.pretire(endurance={"max": 26, "actuels": 2}, fatigue={"cochees": 9, "max": 52}, reve={"actuels": 5, "seuil": 9},
                                points_chance={"actuels": 3, "max": 8}, haut_revant=False, **k)
        a = f()
        self.passer(a, 60)
        self.assertEqual((a["endurance"]["actuels"], a["fatigue"]["cochees"]), (13, 9))
        a = f(stress=20, vie={"max": 13, "actuels": 11, "en_dessous": 0})
        with patch.object(jeu, "de", return_value=1):
            r = self.passer(a, 480, 480)
        self.assertEqual((a["endurance"]["actuels"], a["fatigue"]["cochees"], a["reve"]["actuels"], a["points_chance"]["actuels"]), (22, 0, 9, 4))
        self.assertEqual((a["stress"], a["vie"]["actuels"], a["moral"]), (0, 13, 1))
        self.assertEqual([j[0] for j in r.jets], ["stress", "test", "seuil"])
        for commande, _, x, _ in r.jets:
            self.assertTrue(jeu.animation(commande, x))
        a = f(blessures=[{"gravite": "grave", "soignee": True}])
        with patch.object(jeu, "de", return_value=1):
            self.passer(a, 480, 480)
            self.assertEqual(a["endurance"]["actuels"], 13)
            self.passer(a, 4 * 1440, 0)
        self.assertEqual(a["blessures"][0]["gravite"], "légère")
        a = f(blessures=[{"gravite": "grave"}])
        self.passer(a, 480, 480)
        self.assertEqual(a["endurance"]["actuels"], 2)

    def test_apprendre(self):
        import argparse
        f = {"armes": [{"nom": "Dague", "competence": "Dague"}]}
        self.assertTrue(jeu.apprendre(f, argparse.Namespace(commande="test"), {"nom": "Agilité + Escalade", "experience": 3}))
        jeu.apprendre(f, argparse.Namespace(commande="attaque"), {"attaque": {"nom": "Berthe, Dague", "experience": 1}, "touche": True})
        self.assertEqual(f["experience"], {"Escalade": 2, "Agilité": 1, "Dague": 1})
        self.assertEqual(jeu.apprendre(f, argparse.Namespace(commande="attaque"), {"attaque": {"nom": "B, Dague", "experience": 2}, "touche": False}), [])


if __name__ == "__main__":
    unittest.main()
