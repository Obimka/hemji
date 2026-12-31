"""Vérifie les dés, les fiches et les textes de C.E.R.F.A. & DÉBRIS."""
import json
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as N
from unittest import mock

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent.parent / "outils")]
sys.modules.pop("jeu", None)
import jeu  # noqa: E402
from commun import Erreur, Jeu  # noqa: E402

MANIFESTE = json.loads((ICI / "jeu.json").read_text(encoding="utf-8"))


def options(**k):
    base = {"mod": [], "mod_b": [], "mod_degats": [], "garde": [], "agrafe": True, "rc": 5, "armure": 0, "toxique": False,
            "sans_transit": False, "panne": False, "nom_a": "A", "nom_b": "B", "difficulte": "normale"}
    return N(**{**base, **k})


def des(*suite):
    return mock.patch.object(jeu, "de", side_effect=list(suite))


class Regles(unittest.TestCase):
    def test_seuil(self):
        self.assertEqual(jeu.seuil(3, [2]), 5)                                  # exemple du site : Sécateur 3, Bricolage +2
        self.assertEqual((jeu.seuil(1, [-1]), jeu.seuil(4, [2, 3])), (1, 5))    # un 1 passe toujours, un 6 jamais
        self.assertEqual([jeu.chances(s) for s in range(1, 6)], [7, 26, 50, 74, 93])
        texte = (ICI / "regles" / "REGLES.md").read_text(encoding="utf-8")
        self.assertIn("| 7 % | 26 % | 50 % | 74 % | 93 % |", texte)

    def test_lecture(self):
        def lu(*d, s=3):
            r = jeu.lire(list(d), s)
            return r["reussi"], jeu.verdict(r)
        self.assertEqual(lu(3, 3, 4), (True, "Validé"))
        self.assertEqual(lu(3, 4, 5), (False, "Rejeté"))
        self.assertEqual(lu(1, 1, 6, s=1), (True, "Tampon Critique"))
        self.assertEqual(lu(6, 6, 1, s=5), (False, "Erreur 404"))

    def test_relance(self):
        with des(2):
            r, _ = jeu.faire_test(options(trait=("Bluff Absurde", 3), garde=[3, 5]))
        self.assertEqual((r["des"], r["reussi"]), ([3, 5, 2], True))

    def test_opposition(self):
        def gagne(a, b):
            return jeu.comparer(jeu.lire(a, 3), jeu.lire(b, 3))
        self.assertTrue(gagne([1, 2, 5], [3, 5, 5]))
        self.assertFalse(gagne([2, 3, 5], [2, 3, 5]))           # égalité : rien ne change
        self.assertTrue(gagne([1, 1, 5], [2, 2, 2]))
        self.assertFalse(gagne([3, 5, 5], [6, 6, 5]))           # deux échecs : rien ne change

    def test_attaque(self):
        def coup(*d, **k):
            with des(*d):
                return jeu.faire_attaque(options(a=("Sécateur", 3), **k))[0]
        self.assertEqual(jeu.perte(coup(1, 2, 5)), 2)
        self.assertEqual(jeu.perte(coup(1, 1, 2)), 4)
        self.assertEqual(jeu.perte(coup(1, 2, 5, armure=2)), 1)
        self.assertEqual(jeu.perte(coup(4, 4, 5)), 0)
        r = coup(1, 2, 3, toxique=True)
        self.assertEqual((jeu.perte(r), r["jauge"], r["degats"]), (0, "transit", 3))
        self.assertEqual(jeu.perte(coup(1, 2, 3, toxique=True, sans_transit=True)), 3)
        self.assertEqual(jeu.perte(coup(1, 2, 6, panne=True)), 0)

    def test_couts(self):
        self.assertEqual(jeu.couts(options(), None), {})
        self.assertEqual(jeu.couts(options(), jeu.lire([1, 1, 4], 3)), {"agrafe": -1})
        self.assertEqual(jeu.couts(options(agrafe=False), jeu.lire([1, 1, 4], 3)), {})
        with des(5, 5, 4, 1):
            r, _ = jeu.faire_jus(options(trait=("Métabolisme du Jus", 3)))
        self.assertEqual(jeu.couts(options(), r), {"transit": -2})
        with des(5, 5, 4):                                      # amende limitée à ce qu'il a en poche
            r, _ = jeu.faire_magouille(options(trait=("Falsification & Agrafage", 3), rc=1))
        self.assertEqual(jeu.couts(options(), r), {"rc": 1})
        with self.assertRaises(Erreur):
            jeu.faire_magouille(options(trait=("Tampon", 3)))

    def test_toxique_et_urgence(self):
        f = {"nom": "X", "agrafe": 1, "conformite": {"actuels": 5, "max": 10}, "transit": {"actuels": 8, "max": 10}}
        textes, _ = jeu.consequences(N(arme={}), f, {"degats": 3, "jauge": "transit", "reussi": True})
        self.assertEqual(f["transit"]["actuels"], 10)
        self.assertIn("Urgence", " ".join(textes))
        self.assertFalse(jeu.agit(f))
        self.assertIn("Urgence", jeu.presentation(f)["alerte"])


class Fiches(unittest.TestCase):
    def test_valeur(self):
        f = {"caracs": {"tampon": 1, "secateur": 3, "elastique": 2, "transit": 4}, "competences": {"Bluff Absurde": 2}}
        self.assertEqual(jeu.valeur(f, "bluff"), ("Bluff Absurde", "4"))
        self.assertEqual(jeu.valeur(f, "Rodéo"), ("Rodéo sur Vermine", "3"))
        self.assertEqual(jeu.valeur(f, "transit"), ("Transit", "4"))

    def test_modeles(self):
        from fiche import instancier
        j, connues = Jeu(ICI.name), self.affiliations()
        for ident in j.modeles:
            f = instancier(j, ident)
            self.assertEqual(jeu.controler(f), [], ident)
            self.assertIn(f["affiliation"], connues, ident)
            self.assertIn("--sans-transit", jeu.cible(f), ident)
            for a in f["armes"]:
                self.assertIn("--a", jeu.arme(f, a["nom"]), ident)

    def affiliations(self):
        return {n for noms in MANIFESTE["portrait_selon"]["textes"] for n in noms.split("|")}

    def test_affiliations(self):
        """Chacune a sa tenue pour les portraits et sa ligne dans la création."""
        texte = (ICI / "regles" / "creation.md").read_text(encoding="utf-8")
        for a in jeu.JOUABLES:
            self.assertIn(a, self.affiliations())
            self.assertRegex(texte, rf"\n\| {re.escape(a)} [|\[]")

    def test_pretires(self):
        for p in sorted((ICI / "pretires").glob("*/personnage.json")):
            f = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(jeu.controler(f), [], p)
            self.assertEqual(sum(f["caracs"].values()), 10 if f["affiliation"] == "Automate" else 11, p)
            self.assertIn(sorted(f["competences"].values()), ([1, 1, 1], [1, 1, 2]), p)
            self.assertTrue((p.parent / "portraits" / f["portrait"]).is_file(), p)


class Textes(unittest.TestCase):
    def test_reperes(self):
        import regles
        textes = [t for _, _, t in regles.entrees(Jeu(ICI.name))]
        self.assertEqual([d for r in MANIFESTE["reperes"] for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_competences_decrites(self):
        texte = (ICI / "regles" / "REGLES.md").read_text(encoding="utf-8")
        for nom in jeu.CARAC_DE:
            self.assertIn(f"- **{nom}** :", texte)

    def test_sections(self):
        texte = (ICI / "mj.md").read_text(encoding="utf-8")
        for titre in ("Ton", "Cadre", "Scénarios"):
            self.assertIn(f"\n## {titre}\n", texte)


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
        f = self.pretire(conformite={"actuels": 4, "max": 10}, transit={"actuels": 3, "max": 10})
        self.passer(f, 480, 480)
        self.assertEqual((f["conformite"]["actuels"], f["transit"]["actuels"]), (5, 2))


if __name__ == "__main__":
    unittest.main()
