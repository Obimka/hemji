"""Combats sur un plan : zones, cases, et rien de ce que le joueur n'a pas découvert."""
import json
import re
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

TMP = tempfile.TemporaryDirectory()
BASE = Path(TMP.name)
RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "outils"), str(RACINE / "site")]

import combat  # noqa: E402
import commun  # noqa: E402
import lieu  # noqa: E402
import memoire  # noqa: E402
import partie  # noqa: E402
import plan  # noqa: E402
import serveur  # noqa: E402
import tour  # noqa: E402
from commun import Erreur, ecrire_json  # noqa: E402

JAUGES = {"jauge_astre": "pv", "jauges": {"pv": {"nom": "PV", "valeur": "pv.a", "max": "pv.m", "perte_bornee": True}}}
CASES = {"mode": "cases", "case": 1.5, "unite": "m", "diagonales": "une-sur-deux", "vitesse": "vitesse", "vitesse_defaut": 9}
# La nef touche le vestibule et la crypte ; ceux-ci sont voisins, mais sans porte.
CHAPELLE = {
    "pieces": [{"id": "nef", "nom": "Nef", "x": 0, "y": 0, "l": 10, "h": 6},
               {"id": "ves", "nom": "Vestibule", "x": 0, "y": 6, "l": 4, "h": 4},
               {"id": "cry", "nom": "Crypte", "x": 4, "y": 6, "l": 6, "h": 4}],
    "portes": [{"entre": ["nef", "ves"]}, {"entre": ["nef", "cry"]}, {"piece": "ves", "cote": "sud"}],
    "obstacles": [{"piece": "nef", "x": 4, "y": 1, "l": 2, "h": 1, "texte": "Autel"},
                  {"piece": "cry", "x": 8, "y": 8, "texte": "Sarcophage"}]}


class Plan(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, commun, "JEUX", commun.JEUX)
        self.addCleanup(commun._DOSSIERS.set, commun._DOSSIERS.get())

    def partie(self, reglage=None, chapelle=CHAPELLE):
        self.dossier = Path(tempfile.mkdtemp(dir=BASE))
        commun.JEUX = self.dossier / "jeux"
        commun.utiliser_dossiers(self.dossier / "donnees", self.dossier / "secrets")
        ecrire_json(commun.JEUX / "essai/jeu.json", {"nom": "Essai", **JAUGES, **({"plan": reglage} if reglage else {})})
        self.c = partie.creer_campagne("une", "Une", jeu="essai")
        partie.creer_scenario(self.c, "s1", "Premier")
        ecrire_json(self.c.fiche_connue("pj"), {"nom": "Vala", "vitesse": "9 m", "pv": {"a": 8, "m": 8}})
        ecrire_json(self.c.secrets / "pnj/goule.json", {"nom": "Goule", "pv": {"a": 9, "m": 9}})
        lieu.creer(self.c, "chapelle", "La chapelle", "Des ruines.")
        ecrire_json(self.dossier / "plan.json", chapelle)
        self.avis = lieu.installer_plan(self.c, "chapelle", self.dossier / "plan.json")
        lieu.reveler(self.c, "chapelle", aller=True)

    def test_mobilier(self):
        """Le site a un dessin pour chaque objet que lieu.py annonce."""
        js = (RACINE / "site/plan.js").read_text(encoding="utf-8")
        table = lambda nom: js.split(f"const {nom} = [")[1].split("\n  ];")[0]
        decrits = [(re.compile(m), m) for m in re.findall(r"^    \[/(.+?)/, \"", table("FORMES"), re.M)]
        fonctions = [(re.compile(m), f) for m, f in re.findall(r"\[/(.+?)/, (\w+)\]", table("MEUBLES"))]
        dessins = decrits + fonctions   # même ordre de recherche que le site
        def dessin(mot):
            nu = "".join(c for c in unicodedata.normalize("NFD", mot.lower()) if not unicodedata.combining(c))
            return min(((m.search(nu).start(), i, f) for i, (m, f) in enumerate(dessins) if m.search(nu)), default=(0, 0, None))[2]
        noms = lieu.__doc__.split("« texte » :")[1].split(". Les autres")[0].replace("\n", " ").split(",")
        self.assertGreater(len(noms), 160)
        self.assertEqual([m.strip() for m in noms if not dessin(m.strip())], [])
        self.assertEqual([dessin(m) for m in ("Camion", "Camionnette", "Table basse", "Terminal", "Bar", "Comptoir grillagé", "Pot de fleurs")],
                         ["camion", "voiture", "table", "console", "comptoir", "comptoir", "plante"])
        self.assertEqual({f for _, f in fonctions if f"function {f}(" not in js and f"const {f} = o =>" not in js}, set())
        self.assertEqual([x for x in re.findall(r'^    \[/.+?/, "[^"]*", "(.+?)"\],?$', table("FORMES"), re.M)
                          if not all(re.fullmatch(r"[RrCcOoL]( \d+(\.\d+)?)+ [a-zB-Z]( \d+(\.\d+)?)?|[Pp] [a-zA-Z]( \d+ \d+){3,}", f.strip()) for f in x.split(";"))], [])

    def test_rappel_du_plan(self):
        """Un combat ouvert sans plan : l'outil dit au MJ s'il y en a un, ou comment en faire un."""
        self.partie()
        k = combat.Combat(self.c, nouveau="Alerte")
        self.assertIn("combat.py plan chapelle", k.rappel_plan())
        plan.chemins_plan(self.c, "chapelle")[0].unlink()
        self.assertIn("lieu.py plan chapelle FICHIER.json", k.rappel_plan())

    def scene(self):
        return commun.lire_json(self.c.scenario() / "scenario.json")

    def test_plan_de_la_scene(self):
        """Hors combat : le lieu s'affiche avec sa première pièce, puis celles où passe le PJ, jamais les autres."""
        self.partie()
        self.assertIn("aller chapelle --piece", plan.rappel_scene(self.c, self.scene()))
        plan.entrer(self.c, "chapelle")
        self.assertIsNone(plan.rappel_scene(self.c, self.scene()))
        vu = lambda: serveur.etat_campagne(self.c)["lieux"][0]["plan"]
        self.assertEqual(([q["id"] for q in vu()["pieces"]], vu()["ici"]), (["nef"], "nef"))
        tour.enregistrer(self.c, "Vala recule.", piece="ves")
        self.assertEqual(([q["id"] for q in vu()["pieces"]], vu()["ici"]), (["nef", "ves"], "ves"))
        plan.entrer(self.c, "chapelle")   # revenir sans rien dire : là où il était
        self.assertEqual(vu()["ici"], "ves")
        with self.assertRaisesRegex(Erreur, "Pièce inconnue"):
            tour.enregistrer(self.c, "Perdue.", piece="grenier")
        self.assertEqual(self.scene()["scene"], "Vala recule.")

    def test_rappel_de_la_scene(self):
        self.partie()
        plan.chemins_plan(self.c, "chapelle")[0].unlink()
        self.assertIn("lieu.py plan chapelle -", plan.rappel_scene(self.c, self.scene()))
        self.assertTrue(any("Scène sans plan" in x for x in memoire.controler(self.c)))
        lieu.creer(self.c, "crypte", "La crypte", "Noire.")
        patch = lambda nom: serveur.appeler("PATCH", "/api/campagnes/une/scenarios/actif", {"lieu": nom})
        # Un lieu connu, écrit à la main : relié. Un lieu encore secret : non, mais le MJ est prévenu.
        patch("chapelle")
        self.assertEqual((self.scene()["lieu"], self.scene()["lieu_id"]), ("La chapelle", "chapelle"))
        patch("crypte")
        self.assertNotIn("lieu_id", self.scene())
        self.assertIn("lieu.py aller crypte", plan.rappel_scene(self.c, self.scene()))
        patch("Sur la route")
        self.assertIn("pas de fiche", plan.rappel_scene(self.c, self.scene()))

    def test_sol(self):
        self.partie(chapelle={**CHAPELLE, "pieces": [{**CHAPELLE["pieces"][0], "sol": "parquet"}, *CHAPELLE["pieces"][1:]]})
        lieu.montrer_plan(self.c, "chapelle", ["nef"])
        vues = commun.lire_json(plan.chemins_plan(self.c, "chapelle")[1])["pieces"]
        self.assertEqual([(q["id"], q.get("sol")) for q in vues], [("nef", "parquet")])
        with self.assertRaisesRegex(Erreur, "Sol inconnu"):
            plan.verifier_plan({"pieces": [{**CHAPELLE["pieces"][0], "sol": "nuage"}]})

    def test_sols_dessines(self):
        """Le site sait dessiner chaque sol que lieu.py accepte."""
        js = (RACINE / "site/plan.js").read_text(encoding="utf-8")
        self.assertEqual([b for b in plan.BORDS if b != "mur" and f'"{b}"' not in js], [])
        sols = js[js.index("sols: {"):js.index("const style")]
        self.assertEqual([s for s in plan.SOLS if f"{s}: [" not in sols], [])

    def test_formes(self):
        """Une proue perd les cases de ses angles, des deux côtés (site et outils) ; les autres formes gardent toutes les leurs."""
        piece = lambda forme: {"pieces": [{"id": "a", "x": 0, "y": 0, "l": 8, "h": 6, "forme": forme}]}
        cases = {f: plan.Grille(piece(f)).sol for f in plan.FORMES}
        self.assertEqual([len(cases[f]) for f in ("irreguliere", "pans")], [48, 48])
        self.assertTrue((0, 0) in cases["proue-est"] and (7, 0) not in cases["proue-est"] and (7, 3) in cases["proue-est"])
        self.assertTrue((7, 0) in cases["proue-ouest"] and (0, 0) not in cases["proue-ouest"])
        self.assertTrue((0, 5) in cases["proue-nord"] and (0, 0) not in cases["proue-nord"] and (0, 5) not in cases["proue-sud"])
        with self.assertRaisesRegex(Erreur, "Forme inconnue"):
            plan.verifier_plan(piece("étoile"))
        js = (RACINE / "site/plan.js").read_text(encoding="utf-8")
        self.assertEqual([f for f in plan.FORMES if f'"{f}"' not in js and f.split("-")[-1] + ":" not in js], [])

    def test_cote_ouvert(self):
        """Deux zones ouvertes l'une sur l'autre : on y passe partout, on s'y voit, et rien d'autre ne se découvre."""
        rue = {"ambiance": "nuit", "pieces": [{"id": "rue", "x": 0, "y": 0, "l": 8, "h": 3, "sol": "route"}, {"id": "parc", "x": 0, "y": 3, "l": 5, "h": 4, "sol": "herbe", "bord": "haie"},
                          {"id": "cave", "x": 5, "y": 3, "l": 3, "h": 4}],
               "portes": [{"entre": ["rue", "parc"], "ouvert": True}, {"entre": ["rue", "cave"]}],
               "obstacles": [{"piece": "parc", "x": 1, "y": 3, "texte": "Machin", "comme": "table"}], "decors": [{"piece": "rue", "x": 2, "y": 1, "l": 2, "texte": "Flaque"}]}
        self.partie(CASES, rue)
        g = plan.Grille(rue)
        self.assertTrue(all(g.contact((x, 2), (x, 3)) for x in range(5)) and g.contact((2, 2), (3, 3)) and g.contact((3, 3), (2, 2)))
        self.assertFalse(g.contact((5, 2), (5, 3)) or g.contact((4, 2), (5, 3)) or g.libre((1, 3)))
        self.assertTrue(g.libre((2, 1)))   # un décor ne bloque pas
        plan.entrer(self.c, "chapelle")
        vu = commun.lire_json(plan.chemins_plan(self.c, "chapelle")[1])
        self.assertEqual(([q["id"] for q in vu["pieces"]], vu["ambiance"], vu["obstacles"][0]["comme"], len(vu["decors"])), (["rue", "parc"], "nuit", "table", 1))
        self.assertEqual([p.get("seuil", False) for p in vu["portes"]], [False, True])   # une porte vers l'inconnu se voit de la rue
        k = combat.Combat(self.c, nouveau="Rixe")
        k.lier("chapelle")
        k.ajouter("pj", piece="rue")
        k.enregistrer()
        public = self.public()[0]["plan"]
        self.assertEqual((public["ambiance"], public["portes"][0]["long"], len(public["decors"])), ("nuit", 5, 1))
        with self.assertRaisesRegex(Erreur, "Bord inconnu"):
            plan.verifier_plan({"pieces": [{**CHAPELLE["pieces"][0], "bord": "douves"}]})

    def combat(self):
        """Vala au vestibule, un garde dans la nef, une goule masquée dans la crypte encore cachée."""
        k = combat.Combat(self.c, nouveau="Embuscade")
        k.lier("chapelle")
        k.ajouter("pj", piece="ves")
        k.ajouter("goule", nom="Forme pâle", piece="cry")
        k.ajouter("garde", figurant="Garde", vie=6, piece="nef")
        lieu.montrer_plan(self.c, "chapelle", ["nef"])
        k.enregistrer()
        return k

    def public(self):
        etat = serveur.etat_campagne(self.c)
        return etat["scenarios"][0]["combat"], json.dumps(etat, ensure_ascii=False).lower()

    def test_cache_puis_decouvert(self):
        for reglage in ({"mode": "zones"}, CASES):
            with self.subTest(reglage["mode"]):
                self.partie(reglage)
                k = self.combat()
                k.nouveau_round({"garde": 9, "goule": 7, "pj": 3})
                k.effet("goule", "Affamée")
                k.suivant()
                k.enregistrer()
                self.assertEqual(k.d["tour"], "goule")
                vu, texte = self.public()
                for secret in ("goule", "forme pâle", "affamée", '"cry"', "crypte", "sarcophage"):
                    self.assertNotIn(secret, texte)
                # Ni par un tour vide, ni par un numéro manquant.
                self.assertEqual((vu["tour"], [x["id"] for x in vu["combattants"]]), ("c2", ["c2", "pj"]))
                lieu.montrer_plan(self.c, "chapelle", ["cry"])   # sans autre commande de combat.py
                vu, texte = self.public()
                goule = next(x for x in vu["combattants"] if x["nom"] == "Forme pâle")
                self.assertEqual((goule["id"], vu["tour"], goule["position"]["piece"]), ("c3", "c3", "cry"))
                self.assertNotIn("goule", texte)   # toujours masquée

    def test_premier_cache(self):
        self.partie(CASES)
        k = self.combat()
        k.nouveau_round({"goule": 9, "garde": 5, "pj": 3})
        k.enregistrer()
        self.assertEqual(self.public()[0]["tour"], "c2")

    def test_zones(self):
        self.partie()   # un jeu qui ne déclare rien est en zones
        k = self.combat()
        self.assertEqual(self.public()[0]["plan"]["mode"], "zones")
        with self.assertRaisesRegex(Erreur, "Pas de porte entre ves et cry.*nef"):
            k.deplacer("pj", "cry")
        with self.assertRaisesRegex(Erreur, "Pièce inconnue"):
            k.placer("garde", "grenier")
        k.deplacer("pj", "nef")
        self.assertIn("avec garde ; pièces voisines : ves, cry (cachée, goule)", k.situer(k.trouver("pj")))
        k.deplacer("goule", "pj")   # rejoindre quelqu'un, c'est aller dans sa pièce
        k.enregistrer()
        self.assertEqual(k.trouver("goule")["position"], {"piece": "nef"})
        self.assertIn("forme pâle", self.public()[1])
        k.deplacer("garde", "cry")
        k.enregistrer()
        self.assertNotIn("garde", self.public()[1])
        k.deplacer("pj", "cry")   # le PJ découvre la pièce où il entre
        k.enregistrer()
        vu, texte = self.public()
        self.assertIn("garde", texte)
        self.assertEqual(vu["plan"]["ici"], "cry")
        k.placer("pj", "nef", (2.5, 3))
        self.assertEqual(k.trouver("pj")["position"], {"piece": "nef", "x": 2.5, "y": 3})

    def test_cases(self):
        self.partie(CASES)
        k = self.combat()
        k.placer("pj", "ves", (0, 9))
        k.placer("garde", "nef", (9, 0))
        for xy in ((4, 1), (0, 9), (12, 3)):   # obstacle, autre pièce, hors du plan
            with self.assertRaisesRegex(Erreur, "pas une case libre de nef"):
                k.placer("garde", "nef", xy)
        k.nouveau_round({"pj": 5, "garde": 3})
        with self.assertRaisesRegex(Erreur, "Trop loin.*il reste 9 m") as refus:
            k.deplacer("pj", "garde")
        self.assertEqual(k.trouver("pj")["position"], {"piece": "ves", "x": 0, "y": 9})
        # La commande proposée marche, et rapproche sans dépasser la vitesse.
        k.deplacer("pj", str(refus.exception).split("--vers ")[1].split(". ")[0])
        self.assertLessEqual(k.reste(k.trouver("pj")), 1)
        k.nouveau_round({})
        self.assertEqual(k.reste(k.trouver("pj")), 6)
        self.assertIn("avance de", k.deplacer("pj", "garde", "30"))
        self.assertIn("au contact : garde", k.situer(k.trouver("pj")))
        self.assertIn("y est déjà", k.deplacer("pj", "garde"))

    def test_accessibles(self):
        self.partie(CASES)
        k = self.combat()
        k.placer("pj", "nef", (7, 4))
        k.placer("garde", "nef", (5, 4))
        k.nouveau_round({"pj": 5, "garde": 3})
        k.enregistrer()
        vu = self.public()[0]["plan"]
        cases = {tuple(x) for x in vu["accessibles"]}
        self.assertEqual(vu["reste"], "9 m")
        self.assertTrue({(9, 0), (6, 5)} <= cases)
        # Ni obstacle, ni case prise, ni la pièce cachée derrière la porte, pourtant à portée.
        self.assertFalse({(4, 1), (5, 4), (7, 4)} & cases)
        self.assertFalse([c for c in cases if c[1] >= 6 and c[0] >= 4])
        k.suivant()   # le PJ a joué
        k.enregistrer()
        self.assertNotIn("accessibles", self.public()[0]["plan"])

    def test_joueur_sur_la_carte(self):
        self.partie(CASES)
        k = self.combat()
        k.placer("pj", "nef", (6, 4))
        k.placer("garde", "nef", (9, 0))
        k.nouveau_round({"garde": 9, "pj": 3})
        k.enregistrer()

        def toucher(vers, essai=False):
            return serveur.appeler("POST", "/api/campagnes/une/combat/deplacer", {"vers": vers, "essai": essai})
        self.assertIn("attends ton tour", toucher("6,5")[1]["erreur"])   # le garde joue
        k.nouveau_round({"pj": 9, "goule": 7, "garde": 3})
        k.enregistrer()
        avant = k.secret.read_text(encoding="utf-8")
        code, r = toucher("4,4", essai=True)
        self.assertEqual((code, r["distance"], r["chemin"]), (200, "3 m", [(6, 4), (5, 4), (4, 4)]))
        self.assertEqual(k.secret.read_text(encoding="utf-8"), avant)
        # Une case de la pièce cachée, celle de la goule ou une case hors du plan : même refus.
        refus = {toucher(v)[1]["erreur"] for v in ("7,6", "7,7", "50,50", "goule", "cry")}
        self.assertEqual(refus, {"Cette case n'est pas à ta portée."})
        self.assertEqual(toucher("4,4")[0], 200)
        k = combat.Combat(self.c)
        self.assertEqual((k.case(k.trouver("pj")), k.reste(k.trouver("pj"))), ((4, 4), 4))
        # Hemji l'apprend une fois, dès le message suivant.
        etat = {}
        self.assertIn("De nef 6,4 à nef 4,4", memoire.rappeler(self.c, "j'attaque", etat, 1))
        self.assertNotIn("sur la carte", memoire.rappeler(self.c, "encore", etat, 2))
        # La goule joue, cachée : pour le joueur, c'est toujours son tour, et l'API ne dit rien d'autre.
        k.suivant()
        k.enregistrer()
        self.assertEqual(toucher("4,5")[0], 200)
        k = combat.Combat(self.c)
        k.suivant()
        k.enregistrer()
        self.assertIn("attends ton tour", toucher("4,4")[1]["erreur"])

    def test_avant_le_premier_round(self):
        """L'approche : le joueur bouge librement, d'une vitesse à la fois, sans que rien ne s'additionne."""
        self.partie(CASES)
        k = self.combat()
        k.placer("pj", "nef", (0, 5))
        k.enregistrer()
        self.assertTrue(self.public()[0]["plan"]["a_toi"])
        for vers in ("6,5", "0,5"):
            self.assertEqual(serveur.appeler("POST", "/api/campagnes/une/combat/deplacer", {"vers": vers})[1]["distance"], "9 m")
        k = combat.Combat(self.c)
        with self.assertRaisesRegex(Erreur, "Trop loin"):
            k.deplacer("pj", "9,5")
        k.nouveau_round({"pj": 5})
        self.assertEqual(k.reste(k.trouver("pj")), 6)
        self.partie({"mode": "zones"})
        k = self.combat()
        for piece in ("nef", "ves", "nef"):
            k.deplacer_joueur(piece)

    def test_joueur_en_zones(self):
        self.partie({"mode": "zones"})
        k = self.combat()
        k.nouveau_round({"pj": 9, "garde": 3})
        k.enregistrer()
        self.assertEqual(self.public()[0]["plan"]["voisines"], ["nef"])
        k.deplacer_joueur("nef")
        self.assertNotIn("voisines", self.public()[0]["plan"])   # une pièce par round
        k.nouveau_round({})
        k.enregistrer()
        self.assertEqual(self.public()[0]["plan"]["voisines"], ["ves"])   # la crypte reste inconnue
        with self.assertRaisesRegex(Erreur, "pas aller dans cette pièce"):
            k.deplacer_joueur("cry")

    def test_chemins(self):
        salle = {"pieces": [{"id": "s", "x": 0, "y": 0, "l": 9, "h": 9}]}
        for diagonales, attendu in (("simple", 4), ("une-sur-deux", 6), ("interdites", 8)):
            self.assertEqual(plan.Grille(salle, diagonales).explorer((0, 0))[4, 4], attendu)
        # La parité continue d'un déplacement à l'autre : la deuxième diagonale compte double.
        self.assertEqual(plan.Grille(salle, "une-sur-deux").explorer((0, 0), parite=1)[1, 1], 2)
        # On ne coupe pas l'angle d'un pilier, et un adversaire barre un couloir.
        g = plan.Grille({**salle, "obstacles": [{"piece": "s", "x": 1, "y": 0}]})
        self.assertEqual(g.explorer((0, 0))[1, 1], 2)
        couloir = plan.Grille({"pieces": [{"id": "s", "x": 0, "y": 0, "l": 5, "h": 1}]})
        self.assertNotIn((4, 0), couloir.explorer((0, 0), bloquees={(2, 0)}))
        with self.assertRaisesRegex(Erreur, "bouche la porte"):
            plan.Grille({**CHAPELLE, "obstacles": [{"piece": "nef", "x": 7, "y": 5}]})
        with self.assertRaisesRegex(Erreur, "sort de la pièce"):
            plan.Grille({**CHAPELLE, "obstacles": [{"piece": "cry", "x": 0, "y": 0}]})
        ronde = {"pieces": [{"id": "a", "x": 0, "y": 0, "l": 4, "h": 2}, {"id": "b", "x": 0, "y": 2, "l": 12, "h": 12, "rond": True}],
                 "portes": [{"entre": ["a", "b"]}]}
        self.assertIn((2, 2), plan.Grille(ronde).explorer((0, 0)))   # un seuil hors du cercle

    def test_allies_et_foule(self):
        self.partie(CASES, {"pieces": [{"id": "s", "x": 0, "y": 0, "l": 4, "h": 1}]})
        k = combat.Combat(self.c, nouveau="Couloir")
        k.lier()   # le lieu de la scène
        k.ajouter("pj", piece="s")
        k.placer("pj", "s", (0, 0))
        k.ajouter("ami", figurant="Ami", vie=3, camp="allié", piece="s")
        k.placer("ami", "s", (1, 0))
        k.ajouter("garde", figurant="Garde", vie=3, piece="s")
        k.placer("garde", "s", (3, 0))
        k.deplacer("pj", "garde")   # à travers son allié
        self.assertEqual(k.case(k.trouver("pj")), (2, 0))
        with self.assertRaisesRegex(Erreur, "Aucun chemin"):
            k.deplacer("garde", "ami")
        k.modifier_vie("garde", -9)
        k.deplacer("pj", "3,0")   # un corps ne bloque pas
        k.ajouter("foule", figurant="Foule", vie=1, nombre=2, piece="s")
        with self.assertRaisesRegex(Erreur, "Plus de case libre"):
            k.ajouter("intrus", figurant="Intrus", vie=1, piece="s")

    def test_liaison(self):
        self.partie(CASES)
        k = combat.Combat(self.c, nouveau="Embuscade")
        k.ajouter("pj")
        k.ajouter("garde", figurant="Garde", vie=6)
        k.enregistrer()
        vu = self.public()[0]
        self.assertFalse("plan" in vu or "position" in vu["combattants"][0])   # sans plan, rien ne change
        for geste in (k.placer, k.deplacer):
            with self.assertRaisesRegex(Erreur, "pas de plan"):
                geste("pj", "nef")
        lieu.creer(self.c, "grange", "La grange", "Du foin.")
        with self.assertRaisesRegex(Erreur, "lieu.py aller grange"):
            k.lier("grange")
        k.lier("chapelle")
        with self.assertRaisesRegex(Erreur, "--piece"):   # sinon, un guetteur se verrait avant d'être placé
            k.ajouter("goule", nom="Forme pâle")
        k.placer("garde", "cry")
        k.enregistrer()
        self.assertNotIn("garde", self.public()[1])
        # Le plan disparaît : le combat continue et se clôt, sans montrer ceux qui étaient cachés.
        plan.chemins_plan(self.c, "chapelle")[0].unlink()
        k = combat.Combat(self.c)
        k.nouveau_round({"pj": 5})
        k.enregistrer()
        self.assertIn("PAS SUR LE PLAN", k.situer(k.trouver("garde")))
        self.assertNotIn("garde", self.public()[1])
        k.fin(None)

    def test_changer_de_plan(self):
        self.partie(CASES)
        k = self.combat()
        lieu.creer(self.c, "cour", "La cour", "Des pavés.")
        ecrire_json(self.dossier / "cour.json", {"pieces": [{"id": "pave", "x": 0, "y": 0, "l": 5, "h": 5}]})
        lieu.installer_plan(self.c, "cour", self.dossier / "cour.json")
        lieu.reveler(self.c, "cour")
        k.lier("cour")
        k.placer("pj", "pave")
        k.enregistrer()
        self.assertNotIn("forme pâle", self.public()[1])
        self.assertIn("garde", self.public()[1])

    def test_plan_sans_cases_entieres(self):
        self.partie(CASES, {"pieces": [{"id": "s", "x": 0, "y": 0, "l": 4.5, "h": 1}]})
        self.assertIn("inutilisable en combat", self.avis)   # il reste un décor valable
        lieu.montrer_plan(self.c, "chapelle", ["s"])
        with self.assertRaisesRegex(Erreur, "nombres entiers"):
            combat.Combat(self.c, nouveau="Duel").lier("chapelle")


if __name__ == "__main__":
    unittest.main()
