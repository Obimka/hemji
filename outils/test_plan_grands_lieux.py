"""Grands lieux bâtis par l'outil, étages reliés, villes par quartiers, et ce que le MJ relit du plan.

À charger après test_partie.py, qui choisit les dossiers temporaires avant d'importer les outils : d'où le nom du fichier."""
import random
import re
import unicodedata
import unittest

import test_plan
from test_plan import CASES, RACINE

import batisseur
import lieu
import memoire
import plan
import serveur
import tour
import ville
from commun import Erreur, lire_json

NOMS = ["a", "a-2", "a-3"]
CITE = {"style": "medievale", "quartiers": [
    {"id": "marche", "nom": "Place du Marché", "genre": "marche", "connu": True, "lieux": [{"id": "auberge", "nom": "Le Chien jaune", "connu": True}, {"id": "cave", "nom": "La cave aux voleurs"}]},
    {"id": "port", "nom": "Le Port", "genre": "port"}, {"id": "forges", "nom": "Les Forges", "genre": "artisans"},
    {"id": "boue", "nom": "La Boue", "genre": "pauvre"}, {"id": "cultes", "nom": "Quartier des Masques", "genre": "temple"}]}


class GrandsLieux(unittest.TestCase):
    setUp, partie, scene = test_plan.Plan.setUp, test_plan.Plan.partie, test_plan.Plan.scene

    def test_themes(self):
        """Chaque thème tient dans un plan valide, aux bonnes tailles, avec des escaliers qui se répondent."""
        for theme, t in batisseur.THEMES.items():
            for tirage in range(3):
                with self.subTest(theme=theme, tirage=tirage):
                    etages = batisseur.batir(theme, 9, 3, tirage, None, NOMS)   # batir vérifie que tout s'atteint à pied
                    for n, p in enumerate(etages):
                        plan.verifier_plan(p)
                        self.assertEqual(len([q for q in p["pieces"] if q["nom"]]), 9 + (not n and "proue" in t))
                        self.assertEqual(set(plan.etages(p)), {NOMS[k] for k in (n - 1, n + 1) if 0 <= k < 3})
                        self.assertEqual([q["nom"] for q in p["pieces"] if q["nom"]].count(""), 0)
                    self.assertEqual(batisseur.batir(theme, 9, 3, tirage, None, NOMS), etages)   # même tirage, même lieu
        with self.assertRaises(Erreur):
            batisseur.batir("hotel", 21)
        with self.assertRaises(Erreur):
            batisseur.batir("lune", 8)

    def test_salles_uniques(self):
        for tirage in range(6):
            noms = [q["nom"] for q in batisseur.batir("donjon", 30, 1, tirage)[0]["pieces"]]
            self.assertLessEqual(noms.count("Salle du trône"), 1)

    def test_objets_dessines(self):
        """Le site a un dessin pour chaque objet des thèmes."""
        js = (RACINE / "site/plan.js").read_text(encoding="utf-8")
        table = lambda nom: js.split(f"const {nom} = [")[1].split("\n  ];")[0]
        motifs = [re.compile(m) for m in re.findall(r"^    \[/(.+?)/, \"", table("FORMES"), re.M) + re.findall(r"\[/(.+?)/, \w+\]", table("MEUBLES"))]
        nu = lambda mot: "".join(c for c in unicodedata.normalize("NFD", mot.lower()) if not unicodedata.combining(c))
        noms = set()
        for t in batisseur.THEMES.values():
            for m in [s for k in ("entree", "salles", "haut", "proue") if k in t for s in batisseur.lire_salles(t[k])]:
                noms |= {o[0] for o in m["meubles"] + m["decors"]}
            noms |= {t["escalier"], t["retour"]}
        self.assertEqual(sorted(n for n in noms if not any(m.search(nu(n)) for m in motifs)), [])

    def test_batir_et_monter(self):
        self.partie(CASES)
        idents, _ = lieu.batir(self.c, "crypte", "La crypte", "Des marches.", "crypte", 8, 2, tirage=5)
        self.assertEqual(idents, ["crypte", "crypte-2"])
        with self.assertRaises(Erreur):
            lieu.batir(self.c, "crypte", "Autre", "…", "crypte", 8)
        lieu.reveler(self.c, "crypte", aller=True)
        plan.entrer(self.c, "crypte")
        public = plan.chemins_plan(self.c, "crypte")[1]
        secret = lire_json(plan.chemins_plan(self.c, "crypte")[0])
        marches = next(o for o in secret["decors"] if o.get("vers"))
        plan.montrer_plan(self.c, "crypte", ici=marches["piece"])
        self.assertNotIn("crypte-2", public.read_text(encoding="utf-8"))       # le joueur voit un escalier, pas où il mène
        lieu.reveler(self.c, "crypte-2", aller=True)
        plan.entrer(self.c, "crypte-2")
        self.assertIn('"crypte-2"', public.read_text(encoding="utf-8"))
        self.assertEqual(lire_json(self.c.donnees / "lieux/crypte-2.json")["etage_de"], "crypte")
        self.assertEqual(lire_json(plan.chemins_plan(self.c, "crypte-2")[1])["ici"], lire_json(plan.chemins_plan(self.c, "crypte-2")[0])["pieces"][0]["id"])

    def test_modifier(self):
        self.partie(CASES)
        lieu.modifier_piece(self.c, "chapelle", "nef", nom="Chœur", objets=["Banc 3 1"], decors=["Tapis 2 2"], retirer=["autel"])
        d = lire_json(plan.chemins_plan(self.c, "chapelle")[0])
        plan.verifier_plan(d)
        self.assertEqual([o["texte"] for o in d["obstacles"] if o["piece"] == "nef"], ["Banc"])
        self.assertEqual((d["pieces"][0]["nom"], d["decors"][0]["texte"]), ("Chœur", "Tapis"))
        for erreur in (dict(piece="lune"), dict(piece="nef", retirer=["Piano"]), dict(piece="nef", objets=["Navire 12 9"])):
            with self.assertRaises(Erreur):
                lieu.modifier_piece(self.c, "chapelle", **erreur)
        self.assertEqual(lire_json(plan.chemins_plan(self.c, "chapelle")[0]), d)   # une erreur ne change rien

    def test_plan_relu(self):
        """Ce que le MJ relit : la pièce du PJ, ses objets et ses sorties, et ce qui est encore inconnu."""
        self.partie(CASES)
        plan.entrer(self.c, "chapelle", "nef")
        texte = plan.decrire(self.c, "chapelle")
        for attendu in ("Le PJ est ici : Nef [nef]", "Autel (nord)", "sud : Crypte [cry] (inconnu du PJ)", "1 pièces découvertes sur 3"):
            self.assertIn(attendu, texte)
        self.assertNotIn("Sarcophage", texte)
        self.assertIn("? cry (Crypte) 6×4  : Sarcophage → nord nef", plan.decrire(self.c, "chapelle", tout=True))
        self.assertIn("Le PJ est ici : Nef", memoire.reprise(self.c))
        # Dans une longue conversation : redit une fois, puis seulement si la pièce change.
        etat = {}
        memoire.rappeler(self.c, "Je prie.", etat, 1)
        self.assertIn("Nef [nef]", memoire.rappeler(self.c, "Je prie.", etat, 2))
        self.assertNotIn("Nef [nef]", memoire.rappeler(self.c, "Je prie.", etat, 3))
        tour.enregistrer(self.c, scene="Une cave froide.", piece="cry")
        self.assertIn("Le PJ est ici : Crypte", memoire.rappeler(self.c, "Je regarde.", etat, 4))

    # ---------- Villes ----------
    def cite(self, v=CITE, tirage=4):
        self.partie()
        lieu.creer(self.c, "lutece", "Lutèce", "Une cité.")
        ville.installer(self.c, "lutece", v, tirage)
        lieu.reveler(self.c, "lutece", aller=True)
        return ville.chemins_ville(self.c, "lutece")

    def test_ville_cachee(self):
        """Ni nom, ni genre, ni nombre de lieux des quartiers inconnus ; et la carte tient lieu de plan en chemin."""
        secret, public = self.cite()
        texte = public.read_text(encoding="utf-8")
        for mot in ("Port", "port", "Masques", "temple", "voleurs", "cave", "voisins"):
            self.assertNotIn(mot, texte)
        self.assertEqual(lire_json(public)["quartiers"][1:], [{}] * 4)
        self.assertIsNone(plan.rappel_scene(self.c, self.scene()))
        vu = serveur.etat_campagne(self.c)["lieux"]
        self.assertEqual([x["id"] for x in vu if x["ville"]], ["lutece"])
        self.assertEqual({x["id"] for x in vu}, {"chapelle", "lutece"})
        ville.modifier(self.c, "lutece", ["port"])
        self.assertEqual(lire_json(public)["quartiers"][1]["nom"], "Le Port")
        with self.assertRaises(Erreur):
            ville.modifier(self.c, "lutece", ["lune"])

    def test_ville_suit_le_pj(self):
        secret, public = self.cite()
        lieu.rattacher(self.c, "temple", "Le temple", "lutece/cultes")
        lieu.batir(self.c, "temple", "Le temple", "Un seuil.", "crypte", 6, 2, tirage=1)
        self.assertNotIn("Masques", public.read_text(encoding="utf-8"))
        lieu.reveler(self.c, "temple")               # il en entend parler
        self.assertNotIn("ici", lire_json(public))
        lieu.reveler(self.c, "temple-2", aller=True)   # un étage compte pour son lieu
        d = lire_json(public)
        self.assertEqual(d["ici"], {"quartier": "cultes", "lieu": "temple"})
        self.assertEqual(d["quartiers"][4]["lieux"], [{"id": "temple", "nom": "Le temple", "rang": 0, "fiche": True}])
        texte = ville.decrire(self.c, "temple-2")
        self.assertIn("Le PJ est dans ce quartier : Quartier des Masques", texte)
        self.assertIn("Voisins :", texte)

    def test_ville_trace(self):
        """Un tracé stable, des quartiers qui se touchent, et rien sous la mer."""
        secret, _ = self.cite()
        avant = lire_json(secret)
        ville.installer(self.c, "lutece", {**CITE, "quartiers": [{**q, "connu": False} for q in CITE["quartiers"]]})
        self.assertEqual(lire_json(secret)["trace"], avant["trace"])
        self.assertTrue(lire_json(secret)["quartiers"][0]["connu"])     # ce que le joueur connaît le reste
        r = random.Random(1)
        for style in ville.STYLES[1:]:
            for eau in ville.EAUX:
                for n in (3, 9, 18):
                    genres = ["place", "port", "gare"] + [r.choice(ville.GENRES) for _ in range(n - 3)]
                    t = ville.tracer({"style": style, "eau": eau, "quartiers": [{"genre": g} for g in genres]}, n)
                    self.assertTrue(all(len(c) > 2 for c in t["cellules"]), (style, eau, n))
                    self.assertTrue(all(t["voisins"]), (style, eau, n))
                    self.assertTrue(all(i in t["voisins"][j] for i in range(n) for j in t["voisins"][i]))

    def test_ville_refusee(self):
        q = CITE["quartiers"]
        for v in ({"style": "lunaire", "quartiers": q}, {**CITE, "quartiers": q[:2]}, {**CITE, "quartiers": [*q, q[0]]}, {**CITE, "eau": "lac"},
                  {**CITE, "quartiers": [*q[:3], {"id": "x", "nom": "X", "genre": "lune"}]}, {"style": "village", "quartiers": q}, []):
            with self.assertRaises(Erreur):
                ville.verifier_ville(v)
        ville.verifier_ville({"style": "village", "quartiers": [{"id": "v", "nom": "Vernay", "lieux": []}]})

    def test_site(self):
        """Le site sait dessiner chaque style et chaque genre."""
        js = (RACINE / "site/ville.js").read_text(encoding="utf-8")
        for style in ville.STYLES[1:]:
            self.assertIn(f"\n  {style}: {{", js)
        for genre in set(ville.GENRES) - {"residence", "artisans", "riche", "pauvre", "parc"}:
            self.assertRegex(js, rf"\n      {genre}: \[")


if __name__ == "__main__":
    unittest.main()
