"""Vérifie les dés de Pathfinder contre les règles du site."""
import sys
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
sys.modules.pop("jeu", None)
import jeu  # noqa: E402
from commun import Erreur  # noqa: E402
from wiki import en_texte, simple  # noqa: E402


def attaque(des, **options):
    """Attaque dont tous les dés sont imposés, dans l'ordre."""
    a = Namespace(**{"bonus": ("Épée", 4), "mod": [], "ca": 15, "degats": (1, 8, 3), "critique": (19, 2),
                     "sournoise": None, "rate": 0, "reduction": 0, **options})
    suite = iter(des)
    with patch.object(jeu, "de", lambda faces: next(suite)):
        r = jeu.faire_attaque(a)[0]
    assert not list(suite), "dés non utilisés"
    return r


class Regles(unittest.TestCase):
    def test_reperes(self):
        """Chaque repère de jeu.json désigne une ligne de regles/."""
        import regles
        from commun import Jeu
        essai = Jeu(ICI.name)
        textes = [t for _, _, t in regles.entrees(essai)]
        self.assertEqual([d for r in essai.manifeste["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_bonus_aux_degats(self):
        """Nommés, ils comptent, et se multiplient sur un critique comme les autres bonus."""
        mods = {"mod_degats": [("bout portant", 1), ("ennemi juré", 2)]}
        self.assertEqual(attaque([12, 8], **mods)["degats"], 8 + 3 + 3)
        self.assertEqual(attaque([20, 15, 4, 5], **mods)["degats"], 4 + 5 + 2 * 6)

    def test_modificateurs(self):
        self.assertEqual([jeu.modificateur(n) for n in (1, 7, 9, 10, 11, 18, 45)], [-5, -2, -1, 0, 0, 4, 17])

    def test_lecture(self):
        self.assertEqual([jeu.lire_critique(x) for x in ("x3", "19-20x2", "18-20/×2", "20/×2")],
                         [(20, 3), (19, 2), (18, 2), (20, 2)])
        self.assertEqual([jeu.lire_degats(x) for x in ("d6", "2d6-1")], [(1, 6, 0), (2, 6, -1)])
        for f, x in ((jeu.lire_critique, "19-20"), (jeu.lire_degats, "8"), (jeu.lire_degats, "0d6")):
            self.assertRaises(Erreur, f, x)

    def test_naturels(self):
        self.assertTrue(jeu.reussit(20, 21, 40))
        self.assertFalse(jeu.reussit(1, 30, 10))
        self.assertTrue(jeu.reussit(1, 30, 10, auto=False))      # une compétence n'échoue pas sur un 1
        self.assertTrue(jeu.reussit(11, 15, 15))

    def test_attaque(self):
        self.assertFalse(attaque([10])["touche"])
        self.assertEqual(attaque([11, 5])["degats"], 8)
        r = attaque([19, 12, 5, 6])                              # menace confirmée : dés et bonus doublés
        self.assertEqual((r["critique"], r["degats"]), (True, 17))
        r = attaque([19, 2, 5])
        self.assertEqual((r["critique"], r["degats"]), (False, 8))
        self.assertFalse(attaque([19], ca=30)["touche"])         # menace qui ne touche pas
        self.assertTrue(attaque([20, 5, 1], ca=30)["touche"])

    def test_attaque_options(self):
        self.assertEqual(attaque([19, 12, 5, 6, 4], sournoise=(1, 6, 0))["degats"], 21)   # sournoise non multipliée
        self.assertFalse(attaque([11, 20], rate=20)["touche"])
        self.assertNotIn("jet_sournoise", attaque([11, 21, 5], rate=20, sournoise=(1, 6, 0)))
        self.assertEqual(attaque([11, 5], reduction=10)["degats"], 0)
        r = attaque([11, 1], degats=(1, 4, -2))
        self.assertEqual((r["degats"], r["non_letal"]), (1, True))

    def test_agonie(self):
        def alerte(actuels, agonie):
            return jeu.presentation({"caracs": {"constitution": 14}, "pv": {"max": 9, "actuels": actuels, "agonie": agonie}}).get("alerte", "")
        self.assertEqual(alerte(1, 0), "")
        self.assertIn("Hors de combat", alerte(0, 0))
        self.assertIn("Mourant : -13", alerte(0, 13))
        self.assertEqual(alerte(0, 14), "Mort")

    def test_modeles(self):
        """Chaque modèle est une fiche correcte, dont les armes et la défense se lisent."""
        from commun import Jeu
        from fiche import instancier
        jeu_entier = Jeu(ICI.name)
        self.assertGreaterEqual(len(jeu_entier.modeles), 5)
        for ident in jeu_entier.modeles:
            f = instancier(jeu_entier, ident)
            self.assertEqual(jeu.controler(f), [], ident)
            self.assertTrue(f["description"] and jeu.cible(f) and f["armes"], ident)
            for a in f["armes"]:
                self.assertIn("--degats", jeu.arme(f, a["nom"]), ident)

    def test_modele_du_wiki(self):
        from wiki import Erreur as Introuvable, modele
        m, rates = modele("""GouleFP 1
 Mort-vivant de taille M, CM
 Init +2 ; Sens vision dans le noir 18 m ; Perception +7
 CA 14, contact 12, pris au dépourvu 12 (Dex +2, naturelle +2)
 pv 13 (2d8+4)
 Réf +2, Vig -1, Vol +5
 VD 9 m (6 c), escalade 9 m (6 c)
 Corps à corps morsure, +3 (1d6+1 et paralysie) et 2 griffes, +8/+3 (1d6–1/19-20) ou toile +5 (enchevêtré)
 Distance arc court, +4 (1d4/x3)
 For 13, Dex 15, Con -, Int 13, Sag 14, Cha 14
 BBA +1, BMO +2, DMD 14
 Compétences Discrétion +7 (+11 sur une toile), Artisanat (pièges) +6 ; Modificateurs raciaux Discrétion +4
 Écologie""", "Goule")
        f = m["fiche"]
        self.assertEqual(jeu.controler(f), [])
        self.assertEqual((f["ca"]["totale"], f["pv"]["max"], f["caracs"]["constitution"], f["sauvegardes"]["vigueur"], f["vitesse"], f["fp"]),
                         (14, 13, 0, -1, "9 m", "1"))
        self.assertEqual([(a["nom"], a["attaque"], a["degats"], a["critique"]) for a in f["armes"]],
                         [("Morsure", "+3", "1d6+1", "x2"), ("Griffes", "+8/+3", "1d6-1", "19-20x2"), ("Arc court", "+4", "1d4", "x3")])
        self.assertEqual(f["competences"], {"Discrétion": 7, "Artisanat (pièges)": 6, "Perception": 7})
        self.assertEqual(len(rates), 1)
        with self.assertRaises(Introuvable):
            modele("Une page sans bloc technique.", "Taverne")

    def test_wiki(self):
        self.assertEqual(simple("Manœuvres d’École"), "manoeuvres decole")
        page = '<div id="PageContentDiv"><b>menu [Cacher/Visualiser]</b><p>For&eacute;t</p><li>un</li>Le contenu officiel de ce wiki</div>'
        self.assertEqual(en_texte(page), "Forét\n\n- un")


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
        f = self.pretire(niveau=2, pv={"max": 12, "actuels": 3}, nonletal=5, compteurs={
            "Sorts de niveau 1": {"reste": 0, "max": 2}, "Baguette de toucher glacial": {"reste": 1, "max": 9}})
        self.passer(f, 480, 420)
        self.assertEqual((f["pv"]["actuels"], f["nonletal"], f["compteurs"]["Sorts de niveau 1"]["reste"]), (3, 0, 0))
        self.passer(f, 480, 480)
        self.assertEqual((f["pv"]["actuels"], [x["reste"] for x in f["compteurs"].values()]), (5, [2, 1]))
        self.passer(f, 1440, 1440)
        self.assertEqual(f["pv"]["actuels"], 9)

    def test_experience(self):
        f = {"niveau": 1, "px": 1300}
        self.assertEqual(jeu.points_experience(f, "fp", "1/3", 2, [])[0], 67)
        self.assertEqual(jeu.points_experience(f, "objectif", "2", None, [])[0], 200)
        self.assertEqual(jeu.points_experience({"niveau": 4}, "objectif", "", None, [])[0], 400)
        self.assertEqual(jeu.points_experience(f, "vaincus", "", None, [{"nom": "Gob", "valeur": "1/3", "allies": 1}])[0], 135)
        self.assertIn("NIVEAU 2", jeu.apres_experience(f)[0])
        self.assertIn("3300", jeu.apres_experience(f)[0])
        self.assertIn("1300", jeu.apres_experience({"niveau": 1, "px": 1299})[0])


if __name__ == "__main__":
    unittest.main()
