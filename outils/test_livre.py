"""Recherche et lecture dans le texte des livres, avec un jeu minimal."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

PAGES = {
    "base/004.md": "# Combat\n\nLe katana coupe.\n\n| Arme | Dégâts |\n| --- | --- |\n| Katana | +3 |\n| Bâton | +0 |\n",
    "base/012.md": "ADHÉRENCE | physique | 1 PP\n\nLe personnage grimpe aux murs.\n\nVOL | physique | 2 PP\n\nIl vole.\n",
    "base/013.md": "Il grimpe un peu, sans adhérence particulière, et parle longtemps d'autre chose.\n",
    "monde/047.md": "## Shaytan, prince de la laideur\n\nIl tient un cirque.\n\nSes chevaux sont laids.\n",
}


class Livre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Pas en tête de fichier : commun lirait ses dossiers avant que test_partie ne les ait choisis.
        global livre, Erreur
        import livre
        from commun import Erreur
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        for nom, texte in PAGES.items():
            f = Path(cls.tmp.name) / "livres" / nom
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(texte, encoding="utf-8")
        cls.jeu = SimpleNamespace(dossier=Path(cls.tmp.name), manifeste={"nom": "Essai"})
        cls.livres = livre.livres(cls.jeu)

    def pages(self, recherche, nombre=5):
        resultats, complet = livre.chercher(self.livres, recherche, nombre)
        return [(r[0], r[1]) for r in resultats], complet

    def test_accents_casse_et_pluriel(self):
        self.assertEqual(self.pages("ADHERENCES")[0][0], ("base", 12))
        self.assertEqual(self.pages("bâtons"), ([("base", 4)], True))

    def test_intitule_joint_a_son_texte(self):
        (_, _, _, texte), *_ = livre.chercher(self.livres, "adhérence", 1)[0]
        self.assertTrue(texte.startswith("ADHÉRENCE | physique"))
        self.assertIn("grimpe aux murs", texte)
        self.assertNotIn("VOL", texte)

    def test_titre_de_section(self):
        (nom, page, titre, texte), = livre.chercher(self.livres, "Shaytan", 5)[0]
        self.assertEqual((nom, page, titre), ("monde", 47, "Shaytan, prince de la laideur"))
        self.assertIn("cirque", texte)

    def test_mots_absents(self):
        self.assertEqual(self.pages("katana xylophone"), ([("base", 4)], False))
        self.assertEqual(self.pages("xylophone"), ([], False))
        with self.assertRaises(Erreur):
            livre.mots("?!")

    def test_lire(self):
        texte = livre.lire(self.livres, "base", range(12, 14))
        self.assertIn("=== base, page 12 ===", texte)
        self.assertIn("=== base, page 13 ===", texte)
        with self.assertRaises(Erreur):
            livre.lire(self.livres, "base", range(99, 100))
        with self.assertRaises(Erreur):
            livre.choisir(self.livres, "../secrets")

    def test_extrait(self):
        long = "avant " * 400 + "katana " + "après " * 400
        self.assertIn("katana", livre.extrait(long, "katana"))
        self.assertLess(len(livre.extrait(long, "katana")), livre.PASSAGE + 10)
        table = "TABLE 1 : ARMES\n\n| Arme | D |\n| --- | --- |\n" + "| Bâton | +0 |\n" * 100 + "| Katana | +3 |"
        self.assertIn("| Katana | +3 |", livre.extrait(table, "katana"))
        self.assertNotIn("Bâton", livre.extrait(table, "katana"))

    def test_jeu_sans_texte(self):
        with self.assertRaises(Erreur):
            livre.livres(SimpleNamespace(dossier=Path(self.tmp.name) / "vide", manifeste={"nom": "Vide"}))


if __name__ == "__main__":
    unittest.main()
