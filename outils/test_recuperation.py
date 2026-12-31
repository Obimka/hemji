"""Ce que le temps rend, et l'expérience d'après un barème, avec un petit jeu inventé."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.TemporaryDirectory()
BASE = Path(TMP.name)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import combat  # noqa: E402
import commun  # noqa: E402
import experience  # noqa: E402
import fiche  # noqa: E402
import partie  # noqa: E402
import temps  # noqa: E402
import tour  # noqa: E402
from commun import Erreur, ecrire_json, lire_json  # noqa: E402
from recuperation import nuits_dans  # noqa: E402

JEU = '''
QUOTIDIENS = "^sort"
def recuperer(f, r):
    if r.baisse("pp"):
        r.oublier("pp")
    r.changer("pp", r.periodes("pp", 360, r.minutes * r.faveur))
    if r.nuits:
        r.changer("pv", 2 * r.nuits)
        r.jet("libre", "Sommeil", {"n": r.nuits}, "un jet")
def valeur_vaincu(f):
    return f.get("fp")
def points_experience(f, case, n, participants, vaincus):
    return sum(v["valeur"] for v in vaincus) // (participants or vaincus[0]["allies"]), "vaincus"
'''
JAUGES = {"pv": {"nom": "PV", "valeur": "pv.a", "max": "pv.m", "perte_bornee": True}, "pp": {"nom": "PP", "valeur": "pp.a", "max": "pp.m"},
          "xp": {"nom": "XP", "valeur": "xp"}, "heros": {"nom": "Héros", "valeur": "heros"}}
CASES = {"soir": {"nom": "soirée", "points": 5, "fois": 2}, "idee": {"nom": "idée", "min": 1, "max": 3},
         "vaincus": {"nom": "vaincus", "calcul": "du combat"}, "fin": {"nom": "chapitre", "points": 1, "jauge": "heros"}}


class Base(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, commun, "JEUX", commun.JEUX)
        self.addCleanup(commun._DOSSIERS.set, commun._DOSSIERS.get())
        d = Path(tempfile.mkdtemp(dir=BASE))
        commun.JEUX = d / "jeux"
        commun.utiliser_dossiers(d / "donnees", d / "secrets")
        self.manifeste = {"nom": "Essai", "jauge_astre": "pv", "jauges": JAUGES, "experience": {"jauge": "xp", "max": 12, "cases": CASES}}
        ecrire_json(commun.JEUX / "essai/jeu.json", self.manifeste)
        (commun.JEUX / "essai/jeu.py").write_text(JEU, encoding="utf-8")
        self.c = partie.creer_campagne("une", "Une", jeu="essai")
        partie.creer_scenario(self.c, "s1", "Premier")
        self.poser(pp={"a": 1, "m": 9})
        temps.fixer(self.c, "2003-04-01", "10:00")

    def poser(self, qui="pj", **k):
        chemin = self.c.fiche_connue(qui)
        ecrire_json(chemin, {**(lire_json(chemin) or {"nom": qui, "pv": {"a": 1, "m": 20}, "xp": 0, "heros": 0}), **k})

    def lire(self, qui="pj"):
        return lire_json(self.c.fiche_connue(qui))


class Repos(Base):
    def test_minutes_gardees(self):
        for _ in range(5):
            temps.avancer(self.c, "1h")
        self.assertEqual(self.lire()["pp"]["a"], 1)
        self.assertIn("PP 1 → 2/9", " ".join(temps.avancer(self.c, "1h")))
        temps.avancer(self.c, "5h")
        self.poser(pp={"a": 0, "m": 9})                       # dépense : on repart de zéro
        temps.avancer(self.c, "5h")
        self.assertEqual(self.lire()["pp"]["a"], 0)
        temps.avancer(self.c, "1h")
        self.assertEqual(self.lire()["pp"]["a"], 1)
        temps.avancer(self.c, "6h", faveur=2)
        self.assertEqual(self.lire()["pp"]["a"], 3)

    def test_nuits(self):
        self.assertEqual([nuits_dans(x, 360) for x in (0, 359, 360, 1799, 1800)], [0, 0, 1, 1, 2])
        self.assertIn("temps.py repos 8h", " ".join(temps.avancer(self.c, "8h")))      # sommeil non précisé : demandé
        self.assertEqual(self.lire()["pv"]["a"], 1)
        temps.reposer(self.c, "8h")
        self.assertEqual(self.lire()["pv"]["a"], 3)
        temps.reposer(self.c, "8h")                           # la même nuit ne compte pas deux fois
        self.assertEqual(self.lire()["pv"]["a"], 3)
        for _ in range(2):                                    # nuit en deux morceaux, le lendemain
            temps.avancer(self.c, "16h" if _ else "15h", "non")
            temps.avancer(self.c, "3h", "tout")
            temps.avancer(self.c, "4h", "tout")
        self.assertEqual(self.lire()["pv"]["a"], 7)
        temps.avancer(self.c, "3j")                           # voyage : une nuit par jour
        self.assertEqual(self.lire()["pv"]["a"], 13)
        temps.avancer(self.c, "15h", "non")
        temps.avancer(self.c, "8h", "tout")
        self.assertEqual(self.lire()["pv"]["a"], 15)
        temps.avancer(self.c, "2j", "non")
        self.assertEqual(self.lire()["pv"]["a"], 15)

    def test_compteurs_proches_et_jets(self):
        self.poser(compteurs={"Sorts": {"reste": 0, "max": 2}, "Flèches": {"reste": 3, "max": 20}, "Œil": {"reste": 0, "max": 1, "nuit": True}})
        self.poser("ami", cercle="proche")
        self.poser("mort", cercle="proche", statut="mort")
        self.poser("autre", cercle="allie")
        messages = temps.avancer(self.c, "8h", "tout")
        self.assertEqual({n: x["reste"] for n, x in self.lire()["compteurs"].items()}, {"Sorts": 2, "Flèches": 3, "Œil": 1})
        self.assertEqual([self.lire(q)["pv"]["a"] for q in ("ami", "mort", "autre")], [3, 1, 1])
        self.assertEqual(sum("DÉJÀ sur sa fiche" in m for m in messages), 2)
        jets = [json.loads(x) for x in (self.c.scenario() / "jets.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(j["qui"], j["raison"]) for j in jets], [("pj", "Sommeil"), ("ami", "Sommeil")])

    def bonus(self, nom, *valeurs, **k):
        f = self.lire()
        fiche.poser_recuperation(self.c.jeu, f, nom, fiche.paires(valeurs), **k)
        ecrire_json(self.c.fiche_connue("pj"), f)

    def test_bonus(self):
        self.bonus("Anneau", "pv=+3")
        self.bonus("Autel", "pp=x2", "pp=+1", par="4h")
        messages = " ".join(temps.avancer(self.c, "12h", "tout"))
        self.assertEqual((self.lire()["pv"]["a"], self.lire()["pp"]["a"]), (6, 8))      # 1+2+3 ; 1 + 2x2 + 3
        self.assertIn("dont Anneau : PV +3", messages)
        temps.avancer(self.c, "24h", "tout")
        self.assertEqual(self.lire()["pp"]["a"], 9)                                     # jamais au-dessus du maximum
        self.bonus("Anneau", "pv=-50")
        temps.avancer(self.c, "1j", "tout")
        self.assertEqual(self.lire()["pv"]["a"], 0)
        for faux in ("pv=2x", "pv=0", "mana=+1", "jet=x2"):
            with self.assertRaises(Erreur):
                self.bonus("X", faux)

    def test_bonus_limite(self):
        fin = temps.exiger(self.c)["instant"] + 180
        self.bonus("Potion", "pv=+1", par="heure", fin=fin)
        self.bonus("Tisane", "pv=+1", par="heure", repos=True)
        temps.avancer(self.c, "5h", "non")
        self.assertEqual(self.lire()["pv"]["a"], 4)
        temps.avancer(self.c, "2h", "tout")
        self.assertEqual(self.lire()["pv"]["a"], 6)
        temps.avancer(self.c, "2j", "non")
        self.assertEqual([b["nom"] for b in self.lire()["recuperation"]], ["Tisane"])

    def test_tour(self):
        with contextlib.redirect_stdout(io.StringIO()) as s:
            tour.principal(["--temps", "10h", "--repos", "8h"])
        self.assertIn("PV 1 → 3/20", s.getvalue())
        for argv in (["--repos"], ["--temps", "1h", "--repos", "2h"], ["--faveur", "2", "--note", "x"]):
            with self.assertRaises(Erreur):
                tour.principal(argv)


class Experience(Base):
    def test_bareme(self):
        sortie = experience.gagner(self.c, "pj", ["soir=2", "idee=3", "fin"], bonus=("4", "a tout sauvé"))
        self.assertEqual((self.lire()["xp"], self.lire()["heros"]), (12, 1))       # 17, plafonné
        self.assertIn("-5 le barème s'arrête à 12", sortie)
        with self.assertRaisesRegex(Erreur, "déjà donnée"):
            experience.gagner(self.c, "pj", ["soir"])
        experience.gagner(self.c, "pj", ["soir"], essai=True)
        self.assertEqual(self.lire()["xp"], 12)
        experience.gagner(self.c, "pj", ["soir"], encore=True)
        self.assertEqual(self.lire()["xp"], 17)
        for faux in ("rien", "soir=3", "idee", "idee=4", "vaincus"):
            with self.assertRaises(Erreur):
                experience.gagner(self.c, "pj", [faux], essai=True)

    def test_vaincus(self):
        self.poser("ami")
        k = combat.Combat(self.c, nouveau="Essai")
        k.ajouter("pj")
        k.ajouter("ami", camp="allié")
        k.ajouter("loup", figurant="Loup", vie=3, nombre=2)
        for x, fp in zip([x for x in k.d["combattants"] if x["camp"] == "ennemi"], (20, None)):
            x["fiche"]["fp"] = fp
            x["sorti"] = True
        k.enregistrer()
        lignes = k.fin(None)
        self.assertEqual(len(lignes), 2)
        experience.gagner(self.c, "pj", ["vaincus"])
        self.assertEqual(self.lire()["xp"], 10)   # partagé avec l'ami
        with self.assertRaises(Erreur):
            experience.gagner(self.c, "pj", ["vaincus"], encore=True)

    def test_total_secret(self):
        self.manifeste["experience"] = {"jauge": "pa", "secret": True, "cases": {"mission": {"nom": "mission", "min": -3, "max": 3}}}
        ecrire_json(commun.JEUX / "essai/jeu.json", self.manifeste)
        c = commun.Campagne("active")
        avant = self.lire()
        self.assertIn("SECRET", experience.gagner(c, "pj", ["mission=-2"])[-1])
        self.assertEqual((self.lire(), experience.lire_etat(c)["totaux"]), (avant, {"pj": -2}))


if __name__ == "__main__":
    unittest.main()
