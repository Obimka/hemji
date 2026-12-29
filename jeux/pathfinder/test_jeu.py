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

    def test_wiki(self):
        self.assertEqual(simple("Manœuvres d’École"), "manoeuvres decole")
        page = '<div id="PageContentDiv"><b>menu [Cacher/Visualiser]</b><p>For&eacute;t</p><li>un</li>Le contenu officiel de ce wiki</div>'
        self.assertEqual(en_texte(page), "Forét\n\n- un")


if __name__ == "__main__":
    unittest.main()
