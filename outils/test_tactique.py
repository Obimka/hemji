"""Les règles des jeux publiés s'appliquent toutes seules : états, bonus, portée, munitions, ripostes, tours des adversaires."""
import contextlib
import io
import itertools
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.TemporaryDirectory()
BASE = Path(TMP.name)
RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "outils")]

import combat  # noqa: E402
import commun  # noqa: E402
import des  # noqa: E402
import fiche  # noqa: E402
import lieu  # noqa: E402
import partie  # noqa: E402
import tactique  # noqa: E402
from commun import Erreur, ecrire_json, lire_json  # noqa: E402

SALLE = {"pieces": [{"id": "salle", "nom": "Salle", "x": 0, "y": 0, "l": 30, "h": 6}], "portes": [{"piece": "salle", "cote": "sud"}]}


class VraisJeux(unittest.TestCase):
    def setUp(self):
        """Les jeux du dépôt, même si un autre fichier de tests en a installé de faux."""
        self.addCleanup(setattr, commun, "JEUX", commun.JEUX)
        commun.JEUX = RACINE / "jeux"


class Base(VraisJeux):
    def partie(self, jeu, heros, *ennemis):
        """Un combat au premier round, sur un personnage prêt à jouer. ennemis : (identifiant, modèle)."""
        self.addCleanup(commun._DOSSIERS.set, commun._DOSSIERS.get())
        self.dossier = Path(tempfile.mkdtemp(dir=BASE))
        commun.utiliser_dossiers(self.dossier / "donnees", self.dossier / "secrets")
        self.c = partie.creer_campagne("une", "Une", jeu=jeu)
        partie.creer_scenario(self.c, "s1", "Premier")
        f = lire_json(RACINE / "jeux" / jeu / "pretires" / heros / "personnage.json")
        ecrire_json(self.c.fiche_connue("pj"), {**f, "type": "pj"})
        k = combat.Combat(self.c, nouveau="Rixe")
        k.ajouter("pj")
        for ident, modele in ennemis:
            k.ajouter(ident, modele=modele)
        k.nouveau_round({"pj": 10})
        k.enregistrer()

    def sur_plan(self, **places):
        ecrire_json(self.dossier / "plan.json", SALLE)
        lieu.creer(self.c, "salle", "La salle", "Une salle.")
        lieu.installer_plan(self.c, "salle", self.dossier / "plan.json")
        lieu.reveler(self.c, "salle", aller=True)
        k = self.k
        k.lier("salle")
        for ident, xy in places.items():
            k.placer(ident, "salle", xy)
        k.enregistrer()

    @property
    def k(self):
        return combat.Combat(self.c)

    @property
    def pj(self):
        return lire_json(self.c.fiche_connue("pj"))

    def adversaire(self, ident):
        k = self.k
        return k.fiche(k.trouver(ident))[1]

    def round_suivant(self, **initiatives):
        k = self.k
        k.nouveau_round(initiatives)
        k.enregistrer()

    def effet(self, qui, texte, rounds=None):
        k = self.k
        k.effet(qui, texte, rounds)
        k.enregistrer()

    def lancer(self, *argv, de=None):
        """La commande, avec des dés imposés s'ils sont donnés ; les suivants valent 1."""
        faux = mock.patch.object(self.c.jeu.module, "de", side_effect=itertools.chain(de, itertools.repeat(1))) if de else contextlib.nullcontext()
        with faux, contextlib.redirect_stdout(io.StringIO()) as sortie:
            des.principal(list(argv))
        return sortie.getvalue()

    def attaque(self, arme, contre, *suite, de=None):
        return self.lancer("attaque", "--arme", arme, "--contre", contre, *suite, de=de)

    def jouer(self, *choix, de=None):
        faux = mock.patch.object(self.c.jeu.module, "de", side_effect=itertools.chain(de, itertools.repeat(1))) if de else contextlib.nullcontext()
        with faux, contextlib.redirect_stdout(io.StringIO()) as sortie:
            combat.jouer(self.k, choix)
        return sortie.getvalue()


class Pathfinder(Base):
    def setUp(self):
        super().setUp()
        self.partie("pathfinder", "ruska", ("gob", "gobelin"), ("loup", "loup"))

    def test_bonus_selon_la_cible(self):
        self.round_suivant()
        t = self.attaque("Grande hache", "gob", "--cas", "attaque en puissance", de=[11, 1])
        self.assertIn("+2 (ennemi juré) -1 (attaque en puissance)", t)
        self.assertIn("+9 (dont ennemi juré +2, attaque en puissance +3)", t)
        self.round_suivant()
        t = self.attaque("Grande hache", "loup", de=[2])
        self.assertNotIn("ennemi", t)
        self.assertNotIn("puissance", t)

    def test_etats(self):
        self.round_suivant()
        self.effet("pj", "Secouée")
        self.effet("gob", "À terre")
        t = self.attaque("Grande hache", "gob", de=[2])
        self.assertIn("-2 (secoué) +4 (cible à terre)", t)
        self.assertIn("-2 (secoué)", self.lancer("test", "--bonus", "Perception", "--dd", "10"))
        # Ce que le MJ a compté lui-même, ou écarté, n'est pas ajouté une seconde fois.
        t = self.attaque("Grande hache", "gob", "--mod", "cible au sol, à terre:4", "--sans", "secoué", de=[2])
        self.assertEqual((t.count("terre"), t.count("secoué")), (1, 0))
        self.effet("pj", "Étourdie", 1)
        with self.assertRaisesRegex(Erreur, "étourdi.*Pas de jet"):
            self.attaque("Grande hache", "gob")

    def test_au_depourvu(self):
        """Au premier round, qui n'a pas encore agi perd sa Dextérité à la CA."""
        self.assertIn("contre CA 14", self.attaque("Grande hache", "gob", de=[2]))
        self.round_suivant()
        self.assertIn("contre CA 16", self.attaque("Grande hache", "gob", de=[2]))

    def test_portee_et_munitions(self):
        self.round_suivant()
        self.assertIn("-4 (portée)", self.attaque("Arc court", "loup", "--distance", "40", de=[2]))
        self.assertEqual(self.pj["compteurs"]["Flèches"]["reste"], 19)
        with self.assertRaisesRegex(Erreur, "Hors de portée"):
            self.attaque("Arc court", "loup", "--distance", "400")
        self.assertEqual(self.pj["compteurs"]["Flèches"]["reste"], 19)
        f = self.pj
        f["compteurs"]["Flèches"]["reste"] = 0
        ecrire_json(self.c.fiche_connue("pj"), f)
        with self.assertRaisesRegex(Erreur, "n'a plus que 0"):
            self.attaque("Arc court", "loup", "--distance", "10")

    def test_depense(self):
        self.lancer("test", "--bonus", "Perception", "--dd", "10", "--depense", "Férocité")
        self.assertEqual(self.pj["compteurs"]["Férocité orque"]["reste"], 0)
        with self.assertRaisesRegex(Erreur, "n'a plus que 0"):
            self.lancer("test", "--bonus", "Perception", "--dd", "10", "--depense", "Férocité")

    def test_attaque_d_opportunite(self):
        """Tirer au contact : prévenir d'abord, puis riposter avant le tir."""
        self.sur_plan(pj=(5, 2), gob=(6, 2), loup=(20, 2))
        self.round_suivant()
        with self.assertRaisesRegex(Erreur, "Pas encore lancé.*Gobelin.*--assume"):
            self.attaque("Arc court", "loup")
        self.assertEqual(self.k.d["joue"], [])
        t = self.attaque("Arc court", "loup", "--assume", de=[2, 3])
        self.assertLess(t.index("Attaque d'opportunité"), t.index("Arc court +3"))
        self.assertIn("-2 (portée)", t)                      # 22,5 m, mesurés sur le plan
        self.assertNotIn("Attaque n° 2", t)

    def test_riposte_mortelle(self):
        self.sur_plan(pj=(5, 2), gob=(6, 2), loup=(20, 2))
        self.round_suivant()
        k = self.k
        k.modifier_vie("pj", 1 - k.vie(k.trouver("pj"))[0])
        t = self.attaque("Arc court", "loup", "--assume", de=[19, 19, 4, 4])
        self.assertIn("son action n'a pas lieu", t)
        self.assertEqual(self.pj["compteurs"]["Flèches"]["reste"], 20)

    def test_contact(self):
        self.sur_plan(pj=(5, 2), gob=(12, 2), loup=(20, 2))
        with self.assertRaisesRegex(Erreur, "trop loin pour Grande hache"):
            self.attaque("Grande hache", "gob")
        self.attaque("Grande hache", "gob", "--distance", "1.5")

    def test_tenaille(self):
        self.sur_plan(pj=(5, 2), gob=(6, 2), loup=(7, 2))
        k = self.k
        k.trouver("loup")["camp"] = "allié"
        k.enregistrer()
        self.round_suivant()
        self.assertIn("+2 (prise en tenaille)", self.attaque("Grande hache", "gob", de=[2]))

    def test_sournoise(self):
        self.partie("pathfinder", "liane", ("gob", "gobelin"))
        self.assertIn("sournoise [3]", self.attaque("Rapière", "gob", "--distance", "1.5", de=[15, 2, 3]))
        self.round_suivant()
        self.assertNotIn("sournoise [", self.attaque("Rapière", "gob", "--distance", "1.5", de=[15, 2, 3]))
        self.round_suivant()
        self.assertIn("sournoise [3]", self.attaque("Rapière", "gob", "--distance", "1.5", "--cas", "prise en tenaille", de=[15, 2, 3]))

    def test_prevoir(self):
        """Le calcul s'annonce avant le jet, sans rien lancer ni dépenser."""
        t = self.attaque("Arc court", "loup", "--distance", "40", "--prevoir")
        self.assertIn("portée:-4", t)
        self.assertIn("Flèches -1", t)
        self.assertEqual((self.pj["compteurs"]["Flèches"]["reste"], self.k.d["joue"]), (20, []))

    def test_jouer(self):
        """Les adversaires jouent jusqu'au bout du round : approche, attaque, passage au suivant."""
        self.sur_plan(pj=(1, 2), gob=(4, 2), loup=(28, 2))
        with self.assertRaisesRegex(Erreur, "tour du personnage"):
            self.jouer()
        self.attaque("Arc court", "gob", de=[2])
        t = self.jouer(de=[2])
        self.assertIn("Gobelin avance", t)
        self.assertIn("Épée courte", t)
        self.assertIn("Loup avance de 15 m", t)               # trop loin : il ne fait que s'approcher
        self.assertIsNone(self.k.d["tour"])

    def test_jouer_s_arrete_au_pj(self):
        self.round_suivant(pj=5, gob=12, loup=2)
        self.effet("gob", "Étourdi", 1)
        self.assertIn("n'agit pas", self.jouer())
        self.assertEqual(self.k.d["tour"], "pj")

    def test_charge(self):
        """L'état posé par une charge dure jusqu'au prochain tour."""
        self.round_suivant()
        self.attaque("Grande hache", "gob", "--cas", "charge", de=[2])
        self.assertIn("+2 (cible en charge)", self.attaque("gob/Épée courte", "pj", de=[2]))
        self.round_suivant()
        self.assertEqual(self.k.trouver("pj")["effets"], [])

    def test_quitter_le_contact(self):
        self.sur_plan(pj=(5, 2), gob=(6, 2), loup=(20, 2))
        self.round_suivant()
        k = self.k
        k.deplacer("pj", "1,2")
        self.assertEqual(k.menaces, ["gob"])
        k = self.k
        k.deplacer("pj", "4,2")                              # un pas de placement ne risque rien
        self.assertEqual(k.menaces, [])

    def test_fiche_bonus(self):
        f = {"nom": "Vala"}
        fiche.poser_bonus(f, "Bout portant", [("toucher", "1"), ("degats", "1")], {"arme": "Arc", "distance_max": 9.0, "contre": []})
        self.assertEqual(f["bonus"], [{"nom": "Bout portant", "toucher": 1, "degats": 1, "si": {"arme": "Arc", "distance_max": 9.0}}])
        with self.assertRaises(Erreur):
            fiche.poser_bonus(f, "Vide", [], {})

    def test_distance_inconnue(self):
        f = self.pj
        f["bonus"].append({"nom": "Bout portant", "toucher": 1, "si": {"distance_max": 9}})
        ecrire_json(self.c.fiche_connue("pj"), f)
        with self.assertRaisesRegex(Erreur, "Pas encore lancé.*--distance"):
            self.attaque("Arc court", "loup")
        self.assertIn("bout portant", self.attaque("Arc court", "loup", "--distance", "8", de=[2]))


class InNomineSatanis(Base):
    def test_blessure_reportee(self):
        """La blessure va sur la fiche, et son malus sur les jets suivants."""
        self.partie("in-nomine-satanis", "felix", ("flic", "policier"))
        t = self.attaque("Lampe torche", "flic", "--puissance", "-2", "--cas", "sans défense", de=[1, 1, 2])
        self.assertNotIn("Défense", t)
        self.assertEqual(self.adversaire("flic")["blessures"][0]["etat"], "fermée")
        self.round_suivant()
        f = self.pj
        f["blessures"] = [{"gravite": "BG", "etat": "ouverte"}]
        ecrire_json(self.c.fiche_connue("pj"), f)
        self.assertIn("-2 (blessures)", self.attaque("Lampe torche", "flic", de=[6, 6, 5]))

    def test_portees(self):
        self.partie("in-nomine-satanis", "felix", ("flic", "policier"))
        self.round_suivant(flic=20)
        self.assertIn("+6 (bout portant)", self.attaque("flic/Pistolet", "pj", "--distance", "1", de=[6, 6, 5]))
        with self.assertRaisesRegex(Erreur, "Hors de portée"):
            self.attaque("flic/Pistolet", "pj", "--distance", "300")

    def test_talent_faible(self):
        """Une arme de contact mal maîtrisée ne frappe qu'un tour sur deux."""
        self.partie("in-nomine-satanis", "felix", ("p", "passant"))
        k = self.k
        k.fiche(k.trouver("p"))[1]["armes"] = [{"nom": "Batte", "jet": "Combat", "precision": "-1", "puissance": "+2"}]
        k.enregistrer()
        self.round_suivant(p=20)
        self.attaque("p/Batte", "pj", de=[6, 6, 5])
        self.round_suivant(p=20)
        with self.assertRaisesRegex(Erreur, "tous les deux tours"):
            self.attaque("p/Batte", "pj")


class ReveDeDragon(Base):
    def setUp(self):
        super().setUp()
        self.partie("reve-de-dragon", "berthe", ("groin", "groin"), ("loup", "loup"))

    def test_surprises(self):
        self.effet("groin", "Sonné", 2)
        self.assertIn("significative exigée", self.attaque("Hachette", "groin", "--difficulte", "-1", de=[20, 99, 3, 3, 3, 3]))
        self.effet("groin", "À terre")
        self.assertIn("surprise +6", self.attaque("Hachette", "groin", de=[99]))

    def test_fleche(self):
        """Portée, défense et munitions d'un tir."""
        t = self.attaque("Arc", "groin", "--distance", "15", de=[2, 99, 1, 1, 1])
        self.assertIn("portée moyenne -3", t)
        self.assertIn("Bouclier", t)
        self.assertIn("difficulté -8", t)
        self.assertEqual(self.pj["compteurs"]["Flèches"]["reste"], 19)
        self.assertIn("Sans défense", self.attaque("Arc", "loup", "--distance", "5", de=[2, 1, 1, 1]))   # elle ne s'esquive pas
        with self.assertRaisesRegex(Erreur, "Hors de portée"):
            self.attaque("Arc", "groin", "--distance", "60")

    def test_une_esquive_par_round(self):
        self.attaque("Hachette", "loup", de=[50, 40])
        self.assertEqual(self.k.trouver("loup")["defenses"]["noms"], ["Esquive"])
        self.assertIn("Sans défense", self.attaque("Hachette", "loup", de=[50, 1, 1, 1]))
        self.round_suivant()
        self.assertIn("Esquive", self.attaque("Hachette", "loup", de=[50, 40]))

    def test_blessure_reportee(self):
        self.attaque("Hachette", "groin", "--sans-defense", de=[30, 9, 9, 6, 6, 20])
        f = self.adversaire("groin")
        self.assertLess(f["vie"]["actuels"], f["vie"]["max"])
        self.assertEqual(len(f["blessures"]), 1)


class Regles(VraisJeux):
    def test_noms(self):
        jeu = commun.Jeu("pathfinder")
        self.assertEqual([n for n, _ in tactique.etats(jeu, {"effets": [{"texte": "Secouée"}, {"texte": "Étourdi (sort)"}, {"texte": "Furieux"}]})],
                         ["Secoué", "Étourdi"])
        self.assertTrue(tactique.memes("puissance", "Attaque en puissance"))
        self.assertFalse(tactique.memes("abri", "À terre"))

    def test_declarations(self):
        """Chaque règle déclarée par un jeu n'emploie que des clés connues, ou celles que le jeu lit lui-même (CLES)."""
        connues = {"attaque", "degats", "tests", "contre", "defense", "options", "options_tests", "options_contre", "interdit", "effet",
                   "resume", "note", "depourvu", "avantage", "surprise", "surprise_totale", "immobile"}
        for ident in commun.liste_jeux():
            module = commun.Jeu(ident).module
            for table in ("ETATS", "CAS"):
                for nom, regle in getattr(module, table, {}).items():
                    self.assertLessEqual(set(regle), connues | set(getattr(module, "CLES", ())), f"{ident}, {nom}")
                    self.assertTrue(tactique.expliquer(regle))


class Chute(Base):
    """Un personnage qui tombe : ce qui lui reste, le risque de reculer, la stabilisation."""
    def setUp(self):
        super().setUp()
        self.partie("pathfinder", "ruska", ("gob", "gobelin"))

    def lancer(self, module, *argv, des_=None):
        suite = iter(des_ or [])
        jeu = self.c.jeu.module
        with contextlib.redirect_stdout(io.StringIO()) as s, mock.patch.object(sys, "argv", ["x", *argv]), \
                mock.patch.object(jeu, "de", lambda faces: next(suite)), mock.patch.object(commun, "de", lambda faces: next(suite)):
            module.principal()
        return s.getvalue()

    def pv(self, actuels, agonie=0, ferocite=0):
        f = lire_json(self.c.fiche_connue("pj"))
        f["pv"].update(actuels=actuels, agonie=agonie)
        f["compteurs"]["Férocité orque"]["reste"] = ferocite
        ecrire_json(self.c.fiche_connue("pj"), f)

    def lire(self):
        return lire_json(self.c.fiche_connue("pj"))["pv"]

    def au_contact(self):
        k = combat.Combat(self.c)
        k.trouver("gob")["melee"] = {"pj": 1}
        k.d["joue"] = ["gob"]
        k.enregistrer()

    def test_a_zero_il_agit(self):
        self.pv(0)
        s = self.lancer(combat, "actions", "pj")
        self.assertIn("inutile d'y dépenser un point héroïque", s)
        self.assertNotIn("Complexe :", s)
        with self.assertRaisesRegex(Erreur, "tour du personnage"):
            self.lancer(combat, "jouer")

    def test_ferocite_annoncee(self):
        self.pv(1, ferocite=1)
        s = self.lancer(combat, "toucher", "pj", "3")
        self.assertIn("Férocité orque : il ne tombe pas encore", s)
        self.assertIn("compteur pj", s)
        self.pv(1)
        self.assertIn("des.py stabiliser pj", self.lancer(combat, "toucher", "pj", "3"))

    def test_reculer(self):
        self.au_contact()
        with self.assertRaisesRegex(Erreur, "riposte.*Gobelin"):
            self.lancer(combat, "reculer")
        with mock.patch("des.principal") as joue:
            self.assertIn("s'éloigne", self.lancer(combat, "reculer", "--assume"))
        self.assertIn("--hors-tour", joue.call_args[0][0])
        self.assertIn("s'éloigne", self.lancer(combat, "reculer"))   # plus personne au contact

    def test_reculer_sans_ennemi_proche(self):
        self.assertIn("s'éloigne", self.lancer(combat, "reculer"))

    def test_stabiliser(self):
        self.pv(0, 3)
        self.assertIn("ÉCHEC", self.lancer(des, "stabiliser", des_=[2]))
        self.assertEqual(self.lire()["agonie"], 4)
        s = self.lancer(des, "stabiliser", "pj", "--aide", "Marla:4", des_=[13])
        self.assertIn("Inconscient, stable : -4", s)
        with self.assertRaisesRegex(Erreur, "pas mourant"):
            self.lancer(des, "stabiliser")
        self.lancer(combat, "toucher", "pj", "1")
        self.assertFalse(self.lire()["stable"])
        self.lancer(combat, "soigner", "pj", "2")
        self.assertEqual((self.lire()["agonie"], self.lire()["stable"]), (3, True))
        self.lancer(combat, "soigner", "pj", "5")
        self.assertEqual((self.lire()["actuels"], self.lire()["stable"]), (2, False))

    def test_stabiliser_vingt_naturel_et_secret(self):
        self.pv(0, 11)
        with self.assertRaises(Erreur):
            self.lancer(des, "stabiliser", "--secret")
        self.assertIn("RÉUSSITE", self.lancer(des, "stabiliser", des_=[20]))

    def test_mourant_epargne(self):
        self.pv(0, 2)
        k = combat.Combat(self.c)
        k.commencer("gob")
        k.d["ordre"], k.d["joue"] = ["gob", "pj"], []
        k.enregistrer()
        self.assertIn("n'attaque pas Ruska", self.lancer(combat, "jouer"))


class Suivi(Base):
    """Des adversaires qu'on ne confond pas, une reddition enregistrée, des commandes qui passent du premier coup."""
    def setUp(self):
        super().setUp()
        self.partie("pathfinder", "ruska")

    def lancer(self, module, *argv):
        with contextlib.redirect_stdout(io.StringIO()) as s, mock.patch.object(sys, "argv", ["x", *argv]):
            module.principal()
        return s.getvalue()

    def test_compagnon_et_portraits(self):
        """Un prêt à jouer qui accompagne le joueur a sa propre image, et la refaire n'efface pas celle du joueur."""
        import images
        import partie
        nom = next(x.parent.name for x in sorted((self.c.jeu.dossier / "pretires").glob("*/personnage.json"))
                   if lire_json(x)["nom"] != lire_json(self.c.fiche_connue("pj"))["nom"])
        partie.ajouter_compagnon(self.c, nom, "compagne")
        f = lire_json(self.c.fiche_connue(nom))
        portraits = self.c.donnees / "portraits"
        self.assertEqual((f["type"], f["cercle"], f["portrait"].split(".")[0]), ("pnj", "proche", nom))
        self.assertTrue((portraits / f["portrait"]).is_file())
        self.assertEqual(fiche.controler(self.c.jeu, nom, f, self.c.donnees), [])
        with self.assertRaises(Erreur):
            partie.ajouter_compagnon(self.c, nom, "compagne")
        pj = portraits / "pj.jpg"
        pj.write_bytes(b"image du joueur")
        f["portrait"] = "pj.jpg"  # fiche recopiée à la main
        self.assertTrue(any("d'un autre" in e for e in fiche.controler(self.c.jeu, nom, f, self.c.donnees)))
        images.attacher(self.c.fiche_connue(nom), f, "portrait", portraits, nom, (".png", b"neuve"), "…")
        self.assertEqual(pj.read_bytes(), b"image du joueur")
        self.assertEqual(f["portrait"], f"{nom}.png")
        images.attacher(self.c.fiche_connue(nom), f, "portrait", portraits, nom, (".webp", b"neuve"), "…")
        self.assertFalse((portraits / f"{nom}.png").exists())

    def test_noms_distincts(self):
        s = self.lancer(combat, "ajouter", "gobelin", "--modele", "gobelin", "--nombre", "2", "--noms", "Gobelin balafré", "Gobelin trapu")
        self.assertIn("Gobelin trapu [gobelin-2]", s)
        self.assertNotIn("À nommer", s)
        for noms in (["Seul"], ["Pareil", "pareil"]):
            with self.assertRaises(Erreur):
                self.lancer(combat, "ajouter", "autre", "--modele", "gobelin", "--nombre", "2", "--noms", *noms)

    def test_numeros_signales_puis_nommes(self):
        s = self.lancer(combat, "ajouter", "gobelin", "--modele", "gobelin", "--nombre", "2")
        self.assertIn("À nommer", s)
        self.assertNotIn("À nommer", self.lancer(combat, "nommer", "gobelin-1", "Gobelin balafré"))
        with self.assertRaises(Erreur):
            self.lancer(combat, "nommer", "gobelin-2", "gobelin balafré")
        self.assertIn("Gobelin balafré", self.lancer(combat))

    def test_reddition(self):
        self.lancer(combat, "ajouter", "gobelin", "--modele", "gobelin", "--nombre", "2", "--noms", "A", "B")
        self.assertIn("combat.py sortir QUI", self.lancer_tour("Le dernier gobelin lâche son épée et se rend."))
        self.assertNotIn("sortir QUI", self.lancer_tour("Le gobelin recule vers les ronces."))
        self.assertIn("Plus aucun adversaire", self.lancer(combat, "sortir", "gobelin-1", "gobelin-2"))
        self.assertNotIn("sortir QUI", self.lancer_tour("Ils se rendent."))

    def lancer_tour(self, *argv):
        import tour
        with contextlib.redirect_stdout(io.StringIO()) as s:
            tour.principal(list(argv))
        return s.getvalue()

    def test_chapitre_et_connu(self):
        self.lancer_tour("Une clairière.", "--chapitre", "1", "La clairière", "--fait", "Trois gobelins rôdent", "gobelins", "--connu")
        self.assertEqual(lire_json(self.c.scenario() / "scenario.json")["chapitre"], {"numero": 1, "titre": "La clairière"})
        for mauvais in (["--chapitre", "un", "Titre"], ["--chapitre", "0", "Titre"]):
            with self.assertRaises(Erreur):
                self.lancer_tour(*mauvais)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.lancer_tour("--connu")

    def test_pnj_classe_des_sa_creation(self):
        f = fiche.creer(self.c, "nilo", "garde", "Nilo", None, [("cercle", "connaissance"), ("importance", "2"), ("relation", "Un berger")])
        self.assertEqual((f["cercle"], f["importance"], f["relation"]), ("connaissance", 2, "Un berger"))
        for faux in (("cercle", "copain"), ("importance", "9")):
            with self.assertRaises(Erreur):
                fiche.creer(self.c, "autre", "garde", "Autre", None, [faux])

    def test_hauteur_de_l_attaquant(self):
        self.assertIn("attaquant surélevé", self.jeu_cas())

    def jeu_cas(self):
        return tactique.constante(self.c.jeu, "CAS", {})


if __name__ == "__main__":
    unittest.main()
