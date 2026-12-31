"""Jets lus sur la fiche, dommages reportés, et tour enregistré en une commande."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.TemporaryDirectory()
BASE = Path(TMP.name)
RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "outils"), str(RACINE / "site")]

import combat  # noqa: E402
import commun  # noqa: E402
import des  # noqa: E402
import fiche  # noqa: E402
import memoire  # noqa: E402
import partie  # noqa: E402
import temps  # noqa: E402
import tour  # noqa: E402
from commun import Erreur, lire_json  # noqa: E402

# Un petit jeu inventé : un trait, une arme, des points de vie.
JEU = '''
from commun import trouver_nom, score
COMMANDES_FICHE = ("frapper", "attaque", "opposer")
COMMANDES_DEUX = ("opposer",)
def valeur(f, nom):
    nom = trouver_nom(list(f["traits"]), nom)
    return nom, f["traits"][nom]
def arme(f, nom):
    return ["--bonus", f"{nom}:4", "--degats", "3"]
def cible(f):
    return ["--ca", str(f["ca"])] if "ca" in f else []
def perte(r):
    return r["degats"]
def commandes(sp, commun):
    for nom in ("frapper", "attaque"):
        s = sp.add_parser(nom, parents=[commun])
        s.add_argument("--bonus", type=score, required=True)
        s.add_argument("--degats", type=int, default=0)
        s.add_argument("--ca", type=int, required=True)
        s.set_defaults(f=lambda a: ({"degats": a.degats if a.bonus[1] >= a.ca else 0}, f"{a.bonus} contre {a.ca}"))
    s = sp.add_parser("opposer", parents=[commun])
    for c in "ab":
        s.add_argument(f"--{c}", type=score, required=True)
        s.add_argument(f"--nom-{c}", default=c)
    s.set_defaults(f=lambda a: ({}, f"{a.nom_a} {a.a} {a.nom_b} {a.b}"))
'''


class Base(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, commun, "JEUX", commun.JEUX)
        self.addCleanup(commun._DOSSIERS.set, commun._DOSSIERS.get())
        dossier = Path(tempfile.mkdtemp(dir=BASE))
        commun.JEUX = dossier / "jeux"
        commun.utiliser_dossiers(dossier / "donnees", dossier / "secrets")
        commun.ecrire_json(commun.JEUX / "essai/jeu.json", {"nom": "Essai", "jauge_astre": "pv", "jauges": {
            "pv": {"nom": "PV", "valeur": "pv.a", "max": "pv.m", "perte_bornee": True}}})
        (commun.JEUX / "essai/jeu.py").write_text(JEU, encoding="utf-8")
        self.c = partie.creer_campagne("une", "Une", jeu="essai")
        partie.creer_scenario(self.c, "s1", "Premier")
        commun.ecrire_json(self.c.fiche_connue("pj"), {"nom": "Vala", "ca": 5, "pv": {"a": 8, "m": 8},
                                                       "traits": {"Discrétion": 8, "Tir": 2, "Tir (arc)": 6}})

    def lancer(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            des.principal(list(argv))
        return sortie.getvalue()


class Fiche(Base):
    def test_traits(self):
        t = self.lancer("opposer", "--a", "discretion", "--b", "Perception:-1", "--nom-b", "Garde")
        self.assertIn("Vala ('Discrétion', 8) Garde ('Perception', -1)", t)
        self.assertIn("[Vala]", t)
        self.assertIn("('Tir', 2)", self.lancer("opposer", "--a", "Tir", "--b", "1"))        # nom exact d'abord
        with self.assertRaisesRegex(Erreur, "absent de la fiche.*Discrétion"):
            self.lancer("opposer", "--a", "Nage", "--b", "1")

    def test_dommages(self):
        k = combat.Combat(self.c, nouveau="Rixe")
        k.ajouter("pj")
        k.ajouter("garde", figurant="Garde", vie=6)
        k.enregistrer()
        self.assertIn("garde perd 3, reste 3/6", self.lancer("frapper", "--arme", "Hache", "--contre", "garde", "--ca", "4"))
        self.assertIn("Rien à retirer", self.lancer("frapper", "--arme", "Hache", "--contre", "garde", "--ca", "9"))
        # Contre une fiche, la défense est lue ; ce que le MJ écrit l'emporte.
        self.assertIn("contre 5", self.lancer("frapper", "--bonus", "Griffe:7", "--degats", "2", "--contre", "pj"))
        self.assertIn("contre 9", self.lancer("frapper", "--bonus", "Griffe:7", "--degats", "2", "--contre", "pj", "--ca", "9"))
        self.assertEqual(lire_json(self.c.fiche_connue("pj"))["pv"]["a"], 6)
        with self.assertRaisesRegex(Erreur, "Combattant inconnu"):
            self.lancer("frapper", "--arme", "Hache", "--contre", "personne", "--ca", "4")

    def test_chacun_son_tour(self):
        """Une attaque prend le tour de celui qui la porte ; une de trop est refusée avant de lancer."""
        k = combat.Combat(self.c, nouveau="Le chien")
        k.ajouter("pj")
        k.ajouter("chien", figurant="Chien", vie=20, avec=[("ca", "4")])
        k.nouveau_round({"chien": 21, "pj": 12})
        k.enregistrer()
        mordre = ("attaque", "--bonus", "Morsure:9", "--degats", "1", "--contre", "pj", "--qui", "Chien")
        self.assertIn("pj perd 1", self.lancer(*mordre))
        with self.assertRaisesRegex(Erreur, "Vala n'a pas encore joué le round 1"):
            combat.Combat(self.c).verifier_round()
        # La défense donnée au figurant est lue, et le tour passe tout seul au PJ.
        t = self.lancer("attaque", "--arme", "Hache", "--contre", "chien")
        self.assertIn("chien perd 3, reste 17/20", t)
        self.assertIn("Au tour de Vala", t)
        with self.assertRaisesRegex(Erreur, "Chien a déjà joué le round 1"):
            self.lancer(*mordre)
        self.assertEqual(lire_json(self.c.fiche_connue("pj"))["pv"]["a"], 7)   # rien lancé, rien perdu
        self.assertIn("pj perd 1", self.lancer(*mordre, "--hors-tour", "riposte"))
        k = combat.Combat(self.c)
        k.verifier_round()
        k.ajouter("masque", figurant="Homme masqué", vie=6)
        k.nouveau_round({})
        k.enregistrer()
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            k.afficher()
        self.assertIn("Initiative jamais donnée (comptée 0) : masque", sortie.getvalue())
        with self.assertRaisesRegex(Erreur, "joue avant Homme masqué"):
            self.lancer("attaque", "--bonus", "Lame:9", "--degats", "1", "--contre", "pj", "--qui", "homme masqué")

    def test_tour_saute(self):
        """Le PJ frappe avant l'adversaire dont c'est le tour : celui-ci garde son attaque, une seule. À terre, aucune."""
        k = combat.Combat(self.c, nouveau="Rixe")
        k.ajouter("pj")
        k.ajouter("chien", figurant="Chien", vie=3, avec=[("ca", "4")])
        k.nouveau_round({"chien": 21, "pj": 12})
        k.enregistrer()
        mordre = ("attaque", "--bonus", "Morsure:1", "--contre", "pj", "--qui", "Chien")
        self.assertIn("Pas encore d'attaque ce round : Chien", self.lancer("attaque", "--arme", "Hache", "--contre", "chien", "--ca", "9"))
        self.assertIn("en retard", self.lancer(*mordre))
        with self.assertRaisesRegex(Erreur, "a déjà joué"):
            self.lancer(*mordre)
        self.lancer("attaque", "--arme", "Hache", "--contre", "chien")
        with self.assertRaisesRegex(Erreur, "hors du combat"):
            self.lancer(*mordre)

    def avec_modele(self):
        commun.ecrire_json(commun.JEUX / "essai/modeles.json", {"garde": {"nom": "Garde", "fiche": {
            "ca": 6, "pv": {"m": 5}, "traits": {"Guet": 3}}}})
        return commun.Campagne("une")

    def test_modeles(self):
        c = self.avec_modele()
        k = combat.Combat(c, nouveau="Rixe")
        k.ajouter("pj")
        k.ajouter("garde", modele="garde", nombre=2)
        k.ajouter("inconnu", modele="garde", nom="Homme masqué")
        self.assertEqual(k.trouver("inconnu")["nom"], "Homme masqué")
        k.ajouter("chef", modele="garde", figurant="Chef", avec=[("pv.m", "9"), ("ca", "8")])
        k.enregistrer()
        self.assertEqual([k.vie(k.trouver(x)) for x in ("garde-1", "garde-2", "chef")], [(5, 5), (5, 5), (9, 9)])
        # La fiche du combat sert aux jets : défense de la cible, traits et armes de l'adversaire.
        self.assertIn("contre 6", self.lancer("frapper", "--bonus", "Tir (arc)", "--degats", "2", "--contre", "garde-2"))
        self.assertIn("contre 8", self.lancer("frapper", "--bonus", "1", "--contre", "chef"))
        k = combat.Combat(c)
        self.assertEqual([k.vie(k.trouver(x))[0] for x in ("garde-1", "garde-2")], [5, 3])
        self.assertIn("Garde 1 ('Guet', 3) Vala", self.lancer("opposer", "--a", "garde-1/guet", "--b", "Discrétion"))
        with self.assertRaisesRegex(Erreur, "Combattants : pj, garde-1"):
            self.lancer("opposer", "--a", "garde/guet", "--b", "1")
        self.assertNotIn("Guet", k.public.read_text(encoding="utf-8"))   # rien de chiffré côté joueur
        with self.assertRaisesRegex(Erreur, "Modèle inconnu.*garde.*fiche.py modele"):
            k.ajouter("x", modele="ogre")
        # Un modèle propre à la campagne lève la limite, côté MJ seulement.
        fiche.ajouter_modele(c, "ogre", {"nom": "Ogre", "fiche": {"ca": 9, "pv": {"m": 30}, "traits": {"Massue": 7}}})
        k.ajouter("ogre", modele="ogre")
        self.assertEqual(k.vie(k.trouver("ogre")), (30, 30))
        self.assertEqual(set(fiche.modeles(c)), {"garde", "ogre"})
        self.assertTrue((c.secrets / "modeles.json").exists())
        for mauvais in ({}, {"nom": "Vide", "fiche": {}}, {"nom": "Texte", "fiche": "x"}):
            with self.assertRaises(Erreur):
                fiche.ajouter_modele(c, "vide", mauvais)

    def test_fiche_creee(self):
        c = self.avec_modele()
        f = fiche.creer(c, "tobie", "garde", "Tobie Rusk", "Un garde las.", [("pv.m", "8"), ("ca", "7")])
        self.assertEqual((f["nom"], f["ca"], f["pv"]), ("Tobie Rusk", 7, {"m": 8, "a": 8}))
        self.assertFalse(c.fiche_connue("tobie").exists())
        self.assertEqual(c.jeu.modeles["garde"]["fiche"]["pv"], {"m": 5})   # le modèle reste intact
        for mauvais in ([("cb", "7")], [("ca", "haute")], [("pv", "8")]):
            with self.assertRaises(Erreur):
                fiche.creer(c, "autre", "garde", "Autre", None, mauvais)
        with self.assertRaisesRegex(Erreur, "déjà une fiche"):
            fiche.creer(c, "tobie", "garde", "Tobie")
        # Un PNJ secret ne donne jamais son nom à la liste publique des jets.
        with self.assertRaisesRegex(Erreur, "ne connaît pas"):
            self.lancer("opposer", "--a", "tobie/guet", "--b", "Discrétion")
        self.assertNotIn("Tobie", self.lancer("opposer", "--a", "tobie/guet", "--b", "Discrétion", "--nom-a", "Une ombre"))
        self.assertIn("Tobie", self.lancer("opposer", "--a", "tobie/guet", "--b", "Discrétion", "--secret"))
        k = combat.Combat(c, nouveau="Rixe")
        k.ajouter("tobie", nom="Homme masqué")
        k.enregistrer()
        self.assertIn("Homme masqué", self.lancer("opposer", "--a", "tobie/guet", "--b", "Discrétion"))
        jets = (c.scenario() / "jets.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("Tobie", jets)
        self.assertIn("Une ombre", jets)

    def test_bonus_de_l_arme(self):
        """Pathfinder : un bonus conditionnel de l'arme ne s'oublie pas, ni pour toucher ni aux dégâts."""
        jeu = commun.Jeu.__new__(commun.Jeu)
        jeu.id, jeu.dossier = "pathfinder", RACINE / "jeux/pathfinder"
        commun.ecrire_json(self.c.fiche_connue("pj"), {"nom": "Vala", "armes": [
            {"nom": "Arc", "attaque": "+4", "degats": "1d8", "critique": "x3", "notes": "+1 en attaque et en dégâts à 9 m"},
            {"nom": "Dague", "attaque": "+4", "degats": "1d4", "notes": "Portée 3 m"}]})
        tir = ["attaque", "--arme", "Arc", "--ca", "1", "--mod", "bout portant:1"]
        with self.assertRaisesRegex(Erreur, "Pas encore lancé.*9 m"):
            des.completer(jeu, tir)
        for suite in (["--mod-degats", "bout portant:1"], ["--sans-note"]):
            des.analyseur(jeu).parse_args(des.completer(jeu, [*tir, *suite])[0])
        des.completer(jeu, ["attaque", "--arme", "Dague", "--ca", "1"])

    def test_vrais_jeux(self):
        """Les fiches prêtes à jouer donnent des commandes que chaque jeu accepte."""
        for ident, jets in {"pathfinder": [("test", "--bonus", "{}", "--dd", "10")], "in-nomine-satanis": [("test", "--trait", "{}")]}.items():
            sans_note = ["--sans-note"] if ident == "pathfinder" else []
            jeu = commun.Jeu.__new__(commun.Jeu)
            jeu.id, jeu.dossier = ident, RACINE / "jeux" / ident
            for chemin in (jeu.dossier / "pretires").glob("*/personnage.json"):
                f = lire_json(chemin)
                commun.ecrire_json(self.c.fiche_connue("pj"), f)
                for trait in f.get("competences") or f["talents"]:
                    for j in jets:
                        argv = des.completer(jeu, [x.format(trait) for x in j])[0]
                        des.analyseur(jeu).parse_args(argv)
                for a in f["armes"]:
                    argv = des.completer(jeu, ["attaque", "--arme", a["nom"], "--nature", "loup", "--distance", "1", *sans_note, *jeu.appeler("cible", f)])[0]
                    des.analyseur(jeu).parse_args(argv)


class Tour(Base):
    def test_combat(self):
        """Des secondes n'avancent pas l'horloge ; des chiffres montrés au joueur sont signalés."""
        temps.fixer(self.c, "2003-04-01", "10:00")
        self.assertEqual([temps.duree(x) for x in ("10sec", "15 s", "90sec", "1h")], [0, 0, 1, 60])
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            tour.principal(["Le chien rate (17 contre CA 16).", "--temps", "10sec"])
            self.assertIn("chiffres de règles", sortie.getvalue())
            sortie.truncate(0)
            tour.principal(["Le chien manque Vala.", "--temps", "10sec"])
        self.assertNotIn("chiffres de règles", sortie.getvalue())
        self.assertIn("10 h 00", temps.presenter(self.c)["texte"])

    def test_tout(self):
        temps.fixer(self.c, "2003-04-01", "10:00")
        s = self.c.scenario()
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            tour.principal(["Vala est seule.", "--journal", "Vala a fui.", "--fait", "Le duc boite", "duc, jambe",
                            "--fait-cache", "Le duc ment", "duc", "--note", "Jet raté.", "--note", "Pluie.",
                            "--objectif", "Trouver la clef", "en cours", "--temps", "10min"])
        self.assertIn("Enregistré", sortie.getvalue())
        d = lire_json(s / "scenario.json")
        self.assertEqual((d["scene"], d["journal"][0]["texte"], d["objectifs"]),
                         ("Vala est seule.", "Vala a fui.", [{"texte": "Trouver la clef", "etat": "en cours"}]))
        self.assertEqual([f["connu"] for f in memoire.lire_faits(self.c)], [True, False])
        self.assertEqual(memoire.notes_du_chapitre(self.c, s, d).read_text(encoding="utf-8"), "- Jet raté.\n- Pluie.\n")
        self.assertIn("10 h 10", temps.presenter(self.c)["texte"])
        # Rien de secret côté joueur.
        self.assertNotIn("duc ment", json.dumps(d, ensure_ascii=False))
        tour.enregistrer(self.c, objectifs=[("trouver la clef", "atteint")])
        self.assertEqual(lire_json(s / "scenario.json")["objectifs"], [{"texte": "Trouver la clef", "etat": "atteint"}])

    def test_erreur_sans_rien_ecrire(self):
        s = self.c.scenario() / "scenario.json"
        avant = s.read_text(encoding="utf-8")
        for mauvais in ({"objectifs": [("Clef", "fini")]}, {"faits": [("Le duc boite", "")]}, {"presents": "inconnu"},
                        {"duree": "10min"}):   # date de l'univers non fixée
            with self.assertRaises(Erreur):
                tour.enregistrer(self.c, scene="Autre", journal=["Trace"], **mauvais)
        self.assertEqual(s.read_text(encoding="utf-8"), avant)
        self.assertEqual(memoire.lire_faits(self.c), [])
        with mock.patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
            tour.principal([])



class SansOubli(Base):
    """La règle vient avec le jet ; une action sans jet est signalée au message suivant."""
    def setUp(self):
        super().setUp()
        d = commun.JEUX / "essai"
        commun.ecrire_json(d / "jeu.json", {**lire_json(d / "jeu.json"), "reperes": [
            {"mots": ["me cache"], "regles": ["Se cacher"], "scores": ["Discrétion"]}, {"mots": ["regarde"], "regles": ["Voir"]}]})
        (d / "regles").mkdir()
        (d / "regles/REGLES.md").write_text("- **Se cacher** : contre Perception, -2 en courant.\n- **Voir** : rien.\n", encoding="utf-8")

    def test_regle_avec_le_jet(self):
        jet = ("opposer", "--a", "Discrétion", "--b", "Garde:1")
        self.assertIn("Règle : Se cacher : contre Perception", self.lancer(*jet))
        self.assertNotIn("Règle :", self.lancer(*jet))
        self.assertNotIn("Règle :", self.lancer("opposer", "--a", "Tir", "--b", "Garde:1"))

    def test_action_sans_jet(self):
        def dire(etat, n, texte):
            return "aucun jet" in memoire.rappeler(self.c, texte, etat, n)
        etat = {}
        self.assertEqual([dire(etat, n, t) for n, t in enumerate(["Bonjour", "Je me cache", "Je regarde", "Et alors ?"], 1)], [False, False, True, False])
        etat = {}
        dire(etat, 2, "Je me cache")
        self.lancer("opposer", "--a", "Discrétion", "--b", "Garde:1")
        self.assertFalse(dire(etat, 3, "Bon"))


class Fil(Base):
    """Objets décrits une fois, fins marquées."""
    def test_enjeu_sous_un_titre(self):
        f = self.c.secrets / "scenarios" / self.c.scenario().name / "scenario.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        for texte in ("# S\n\nEnjeu : sauver le **moulin**.\n", "# S\n\n## Enjeu\n\nSauver le\nmoulin.\n\nAutre.\n", "**Enjeu :** Sauver le moulin."):
            f.write_text(texte, encoding="utf-8")
            self.assertEqual(memoire.enjeu(self.c, self.c.scenario()).lower(), "enjeu : sauver le moulin.")
        f.write_text("## Enjeu\n\n## Lieux\nLe moulin", encoding="utf-8")
        self.assertEqual(memoire.enjeu(self.c, self.c.scenario()), "")

    def test_nom_ignore_du_pj(self):
        """Un nom que seul un fait caché emploie ne doit pas s'afficher ; un fait connu lève l'alerte."""
        fuites = lambda: [x for x in memoire.controler(self.c) if "Morvane" in x]
        tour.enregistrer(self.c, scene="Une tour en ruine.", caches=[("La ruine est la Tour de Morvane", "tour")])
        self.assertEqual(fuites(), [])
        tour.enregistrer(self.c, lieu="Sous la Tour de Morvane")
        self.assertEqual(len(fuites()), 1)
        tour.enregistrer(self.c, faits=[("On nomme cette ruine la Tour de Morvane", "tour")])
        self.assertEqual(fuites(), [])

    def test_heure_du_navigateur(self):
        """Dans le navigateur, Python est à l'heure UTC : le journal ne doit pas paraître plus récent que les notes."""
        with mock.patch.object(commun.sys, "platform", "wasi"), mock.patch.dict("os.environ", HEMJI_DECALAGE_MINUTES="60"):
            tour.enregistrer(self.c, journal=["Un pas."], notes=["Fait."], faits=[("Il pleut", "pluie")])
            pb = " ".join(memoire.controler(self.c))
        self.assertNotIn("Notes en retard", pb)
        self.assertNotIn("Aucun fait inscrit", pb)

    def test_alertes_malgre_une_sortie_coupee(self):
        """Ce que temps.py et le contrôle signalent revient au message suivant, puis tant que ce n'est pas traité."""
        self.c.jeu.manifeste["rappels_temps"] = [{"jours": 1, "texte": "une nuit : guérison."}]
        temps.fixer(self.c, "2000-01-01", "08:00")
        etat = {}
        temps.avancer(self.c, "1j")
        memoire.rappeler(self.c, "Bonjour", etat, 1)
        self.assertNotIn("guérison", memoire.rappeler(self.c, "J'attends.", etat, 2))   # d'avant cette conversation
        temps.poser(self.c, "garde", "1h", "La garde arrive", False)
        tour.enregistrer(self.c, lieu="Le ruisseau", duree="1j")
        self.assertEqual(lire_json(self.c.scenario() / "scenario.json")["lieu"], "Le ruisseau")
        vus = {n: memoire.rappeler(self.c, "J'attends.", etat, n) for n in range(3, 9)}
        self.assertEqual([n for n, x in vus.items() if "guérison" in x], [3])
        self.assertEqual([n for n, x in vus.items() if "La garde arrive" in x], [3, 8])
        temps.oublier(self.c, "garde")
        self.assertNotIn("La garde arrive", memoire.rappeler(self.c, "J'attends.", etat, 13))

    def test_faits_a_comparer(self):
        """Un fait nouveau fait relire ceux qu'il pourrait contredire, et eux seuls."""
        for texte, mots in (("Le frère Anselme boite de la jambe gauche", ["anselme", "jambe"]), ("Le pont de Vire est coupé", ["pont", "vire"]),
                            ("Liane doit dix pièces au passeur", ["liane", "dette"]), ("Liane a vendu son cheval", ["liane", "cheval"])):
            memoire.ajouter_fait(self.c, texte, mots, True)
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            tour.principal(["--fait", "Anselme boite de la jambe droite", "anselme,jambe"])
        self.assertIn("1. Le frère Anselme boite de la jambe gauche", sortie.getvalue())
        self.assertNotIn("pont de Vire", sortie.getvalue())
        self.assertEqual(memoire.a_comparer(self.c, 5), [])                    # rien de neuf
        memoire.ajouter_fait(self.c, "La lune est rouge", ["lune"], False)
        self.assertEqual(memoire.a_comparer(self.c, 5), [])                    # aucun sujet commun

    def test_objet(self):
        tour.enregistrer(self.c, objets=[("Le disque", "vinyle noir, sans étiquette")])
        for n in range(35):
            memoire.ajouter_fait(self.c, f"Le disque a bougé {n} fois", ["disque"], True)
        texte = memoire.reprise(self.c)
        self.assertIn("## Objets importants", texte)
        self.assertIn("Le disque : vinyle noir", texte)            # au-delà des trente derniers faits
        self.assertIn("vinyle noir", memoire.rappeler(self.c, "Je prends le disque", {}, 2))
        with self.assertRaisesRegex(Erreur, "déjà décrit.*vinyle"):
            tour.enregistrer(self.c, scene="Changée", objets=[("disque", "CD-ROM")])
        self.assertEqual(lire_json(self.c.scenario() / "scenario.json")["scene"], "")   # rien d'écrit à moitié
        # Il évolue : l'état se remplace, la nature reste.
        tour.enregistrer(self.c, etats=[("disque", "fendu")])
        tour.enregistrer(self.c, etats=[("Le disque", "recollé, un numéro au feutre")])
        f = memoire.trouver_objet(self.c, "disque")
        self.assertEqual(f["texte"], "Le disque : vinyle noir, sans étiquette. État : recollé, un numéro au feutre.")
        self.assertEqual(len(f["anciens"]), 2)
        tour.enregistrer(self.c, objets=[("La lettre", "vélin")], etats=[("La lettre", "déchirée")])
        with self.assertRaisesRegex(Erreur, "déjà décrit"):
            tour.enregistrer(self.c, scene="Changée", etats=[("La bague", "tordue")])
        self.assertEqual(lire_json(self.c.scenario() / "scenario.json")["scene"], "")
        with self.assertRaisesRegex(Erreur, "deux fois"):
            tour.enregistrer(self.c, objets=[("La clef", "fer"), ("clef", "or")])

    def test_fin(self):
        fin = "Tous les objectifs sont réglés"
        self.assertFalse([x for x in memoire.controler(self.c) if x.startswith(fin)])
        tour.enregistrer(self.c, objectifs=[("Trouver la clef", "atteint")])
        self.assertTrue([x for x in memoire.controler(self.c) if x.startswith(fin)])
        with self.assertRaisesRegex(Erreur, "récit.*résumé"):
            partie.clore(self.c)
        self.assertEqual(self.c.lire()["scenario"], "s1")
        dossier = self.c.scenario()
        (dossier / "chroniques").mkdir()
        (dossier / "chroniques/chapitre-01.md").write_text("# Un", encoding="utf-8")
        commun.ecrire_json(dossier / "scenario.json", {**lire_json(dossier / "scenario.json"), "resume": "Fini."})
        partie.clore(self.c)
        self.assertIsNone(self.c.lire()["scenario"])
        partie.creer_scenario(self.c, "s2", "Second")
        partie.clore(self.c, "abandonné")

    def test_enjeu(self):
        (self.c.secrets / "scenarios/s1/scenario.md").write_text("# Titre\n**Enjeu** : sauver le phare.\n", encoding="utf-8")
        self.assertIn("Enjeu : sauver le phare. (SECRET", memoire.reprise(self.c))
        self.assertIn("Enjeu : sauver le phare.", memoire.rappeler(self.c, "Je marche", {}, 5))


if __name__ == "__main__":
    unittest.main()
