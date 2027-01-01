"""Vérifie les dés contre les exemples du livre des règles, 4e édition."""
import re
import sys
import unittest
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
sys.modules.pop("jeu", None)
from jeu import (PROFILS, RELATIF, SEUILS, blessure, chances, comparer, composer, controler, cumul, dommages,  # noqa: E402
                 malus, niveau, presentation, rangs, resoudre, seuil, seuils_blessure, somme, table)


class Regles(unittest.TestCase):
    def test_arme_non_letale(self):
        """Écrit sur l'arme : le MJ n'a pas à y penser."""
        import jeu
        f = {"caracs": {"force": 4}, "talents": {"Combat": 3}, "armes": [
            {"nom": "Matraque", "jet": "Combat", "notes": "Longue, non-létale"}, {"nom": "Couteau", "jet": "Combat"}]}
        self.assertIn("--non-letal", jeu.arme(f, "Matraque"))
        self.assertNotIn("--non-letal", jeu.arme(f, "Couteau"))

    def test_reperes(self):
        """Chaque repère de jeu.json désigne une ligne de regles/."""
        import regles
        from commun import Jeu
        essai = Jeu(ICI.name)
        textes = [t for _, _, t in regles.entrees(essai)]
        self.assertEqual([d for r in essai.manifeste["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_niveaux(self):
        self.assertEqual([rangs(v) for v in (0, "0+", 3, "3+", "6+")], [0, 1, 6, 7, 13])
        self.assertEqual([niveau(rangs(v)) for v in ("0+", "4", "10+")], ["0+", "4", "10+"])

    def test_table(self):
        self.assertEqual((len(SEUILS), SEUILS), (19, sorted(SEUILS)))
        self.assertEqual(seuil(rangs("2+")), 43)                       # Carpathes fouille
        self.assertEqual(seuil(rangs("2+"), -4), 23)                   # intrusion très difficile
        self.assertEqual(seuil(rangs(8), -4), 65)                      # au-delà de 6+, le malus réduit d'abord le niveau
        self.assertEqual(seuil(rangs("3+"), risque=3), 36)             # Dee-Pee danse
        self.assertEqual(seuil(rangs(7), risque=1), 65)                # acrobatie : le risque part de la dernière colonne
        self.assertEqual(seuil(rangs(4) - rangs(3), depart=RELATIF), 46)   # C5 au bras de fer
        self.assertEqual(seuil(rangs(4) - rangs(6), depart=RELATIF), 21)
        self.assertEqual((seuil(0, -12), seuil(rangs(6), 10)), (0, 66))
        self.assertEqual((chances(66), chances(11), chances(0)), (36, 1, 0))
        self.assertEqual((cumul([6, 6, -2]), cumul([12, 3]), cumul([-4])), (8, 12, -4))

    def test_lecture(self):
        r = resoudre([2, 2, 4], 63, rangs(5), foi=rangs(3))            # Justinienne tire
        self.assertEqual((r["reussi"], r["mr"], r["multiple"]), (True, 12, 2))
        self.assertEqual(resoudre([4, 4, 4], 55, rangs(4), foi=rangs("2+"))["mr"], 4 + 4 + 2 * 2)
        self.assertIsNone(resoudre([6, 1, 2], 43, rangs(3))["mr"])
        self.assertEqual(resoudre([1, 2, 3], 33, rangs("3+"), risque=3)["mr"], 9)
        self.assertEqual([resoudre([6, 6, 6], 43, camp=c)["reussi"] for c in ("mal", "bien", "humain")], [True, False, False])
        self.assertEqual([resoudre([1, 1, 1], 43, camp=c)["reussi"] for c in ("mal", "bien", "humain")], [False, True, True])
        self.assertEqual(resoudre([1, 1, 1], 0, rangs(2), foi=rangs(3), camp="bien")["mr"], 12 + 2 + 6)
        self.assertEqual(resoudre([1, 1, 1], 43, camp="mal")["ru"], 12)

    def test_resiste(self):
        max_, pare_feu = resoudre([2, 3, 6], 65, rangs(6)), resoudre([5, 1, 1], 66, rangs(8))
        self.assertEqual(comparer(max_, pare_feu), 3)                  # Max contre la protection
        self.assertIsNone(comparer(pare_feu, max_))
        rate = resoudre([6, 6, 1], 43, camp="humain")
        self.assertEqual((comparer(max_, rate), comparer(rate, max_), comparer(max_, max_)), (12, None, 0))

    def test_combat(self):
        self.assertEqual(seuils_blessure(rangs("3+") + 6), [6, 13, 19, 26])    # ange, Force 3+
        self.assertEqual(seuils_blessure(rangs("3+") + 4), [5, 11, 16, 22])    # démon, Force 3+
        self.assertEqual(dommages(5, 4, armure=4), (5, 4))
        self.assertEqual(dommages(5, 4, armure=4, qualites={"penetrante"}), (7, 2))
        self.assertEqual(dommages(5, 4, armure=4, qualites={"penetrante", "renforcee"}), (5, 4))
        self.assertEqual(dommages(5, 0, rangs("3+"), 1, qualites={"peu-penetrante"}), (6, 2))
        self.assertEqual(dommages(5, 4, armure=4, multiple=2, qualites={"partielle", "multiple"}), (13, 0))
        self.assertEqual(dommages(5, 4, armure=4, multiple=2, qualites={"importante"}), (5, 4))
        bl = rangs(5)
        self.assertEqual([blessure(n, bl) for n in (4, 5, 10, 15, 20, 99)], [None, 0, 1, 2, 3, 3])
        self.assertEqual(blessure(99, bl, non_letal=True), 2)

    def test_fiche(self):
        f = {"espece": "Démon", "caracs": {"force": 5, "volonte": "1+", "foi": 2}}     # Charles-Henri
        self.assertEqual((somme(f, "force", "volonte"), somme(f, "volonte", "foi") + 4), (6, 7))
        f = {"espece": "Démon", "pf": {"max": 6, "actuels": 0, "en_dessous": 5},
             "blessures": [{"gravite": "BG"}, {"gravite": "BF", "etat": "fermée"}]}
        self.assertEqual(malus(f), -2)
        self.assertIn("Assommé", presentation(f)["alerte"])
        self.assertEqual(presentation({"pf": {"max": 4, "actuels": 4}}), {})

    def test_creation(self):
        for profil in PROFILS:
            f = composer(profil, "Ange", [("Force", 1)], [("Tir (arcs)", 2)], 4)
            self.assertEqual(controler(f), [], profil)
        f = composer("martial", "Démon", [("Force", 2)], [("Combat", 2), ("Combat (haches)", 6)], 2)
        self.assertEqual((f["caracs"]["force"], f["talents"]["Combat"], f["talents"]["Combat (haches)"]), ("4", "2+", "6+"))
        f["caracs"]["force"] = 6
        self.assertTrue(controler(f))

    def test_modeles(self):
        """Chaque modèle est une fiche correcte, dont les armes et la défense se lisent."""
        import jeu
        from commun import Jeu
        from fiche import instancier
        jeu_entier = Jeu(ICI.name)
        self.assertGreaterEqual(len(jeu_entier.modeles), 5)
        for ident in jeu_entier.modeles:
            f = instancier(jeu_entier, ident)
            self.assertEqual(jeu.controler(f), [], ident)
            self.assertTrue(f["description"] and jeu.cible(f) and f["armes"], ident)
            for a in f["armes"]:
                self.assertIn("--puissance", jeu.arme(f, a["nom"]), ident)

    def test_tirages(self):
        tous = [10 * x + y for x in range(1, 7) for y in range(1, 7)]
        for profil in PROFILS:
            for n in tous:
                self.assertEqual(sum(d <= n <= f for d, f, _ in table(profil)), 1, (profil, n))

    def test_pouvoirs_decrits(self):
        texte = (ICI / "regles" / "pouvoirs.md").read_text(encoding="utf-8").lower()
        for profil in PROFILS:
            for _, _, t in table(profil):
                nom = re.split(r" \d| \(|\*| :", t)[0].lower()
                nom = re.sub(r"^(absorption|augmentation|immunité contre l'acide) .*", r"\1", nom).split(" et immunité")[0]
                self.assertTrue(f"| {nom}" in texte, t)


class Repos(unittest.TestCase):
    def pretire(self, **k):
        import json
        return {**json.loads(min((ICI / "pretires").glob("*/personnage.json")).read_text(encoding="utf-8")), **k}

    def passer(self, f, minutes, repos=0, memo=None, faveur=1, instant=0):
        """Laisse passer du temps sur cette fiche ; renvoie la récupération."""
        from commun import Jeu
        from recuperation import Recuperation
        essai = Jeu(ICI.name)
        r = Recuperation(essai, f, {} if memo is None else memo, minutes, repos, faveur, instant)
        essai.appeler("recuperer", f, r)
        r.compteurs()
        return r

    def test_regeneration(self):
        f = self.pretire(espece="Démon", pf={"max": 6, "actuels": 0, "en_dessous": 0}, pouvoirs=[{"nom": "Régénération", "niveau": 20}],
                         blessures=[{"gravite": "BG", "etat": "ouverte"}])
        for _ in range(60):
            self.passer(f, 60)
        self.assertEqual((f["blessures"], f["pf"]["actuels"]), ([], 6))
        f = self.pretire(espece="Démon", pf={"max": 6, "actuels": 0, "en_dessous": 0}, blessures=[{"gravite": "BG", "etat": "ouverte"}],
                         recuperation=[{"nom": "Bain", "gains": {"pf": 5}, "par": 60}])
        r = self.passer(f, 60)
        r.appliquer_bonus()
        self.assertEqual(f["pf"]["actuels"], 4)      # une blessure ouverte garde sa fatigue

    def test_recuperer(self):
        def demon(**k):
            return self.pretire(superieur="Malphas, Prince", espece="Démon", pp={"max": 11, "actuels": 0}, pf={"max": 6, "actuels": 0, "en_dessous": 2}, caracs={"force": 2}, **k)   # la Force règle la guérison
        f = demon(blessures=[{"gravite": "BG", "etat": "ouverte"}, {"gravite": "BL", "etat": "fermée"}])
        self.passer(f, 1440)
        self.assertEqual((f["pp"]["actuels"], f["pf"]["actuels"], f["pf"]["en_dessous"], len(f["blessures"])), (4, 4, 0, 2))
        self.passer(f, 1440)
        self.assertEqual([b["gravite"] for b in f["blessures"]], ["BG"])
        for sup, repos, faveur, pp in (("Malphas", 360, 3, 3), ("Nog, Prince", 360, 1, 3), ("Beleth", 360, 1, 2), ("Beleth", 0, 1, 1)):
            f = demon(blessures=[])
            f["superieur"] = sup
            self.passer(f, 360, repos, faveur=faveur)
            self.assertEqual(f["pp"]["actuels"], pp, sup)
        f = {**demon(), "espece": "Humain", "blessures": []}
        self.passer(f, 600, 180)
        self.assertEqual((f["pp"]["actuels"], f["pf"]["actuels"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
