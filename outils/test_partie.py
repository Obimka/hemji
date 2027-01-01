"""Campagnes, scénarios et séparation des secrets, dans un dossier temporaire et avec un jeu minimal."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = tempfile.TemporaryDirectory()
BASE = Path(TMP.name)
os.environ.update(JDR_JEUX=str(BASE / "jeux"), JDR_DONNEES=str(BASE / "donnees"), JDR_SECRETS=str(BASE / "secrets"))
RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "outils"), str(RACINE / "site")]

import combat  # noqa: E402
import des  # noqa: E402
import fiche  # noqa: E402
import lieu  # noqa: E402
import memoire  # noqa: E402
import partie  # noqa: E402
import regles  # noqa: E402
import serveur  # noqa: E402
import temps  # noqa: E402
from commun import Campagne, Erreur, Jeu, charger_module, ecrire_json, lire_json  # noqa: E402

MANIFESTE = {"nom": "Jeu d'essai", "jauge_astre": "pv", "rappels_temps": [{"jours": 7, "texte": "repos"}], "jauges": {
    "pv": {"nom": "PV", "valeur": "pv.a", "max": "pv.m", "perte_bornee": True},
    "or": {"nom": "Or", "valeur": "or"}, "xp": {"nom": "XP", "valeur": "xp.d", "cumul": "xp.t"}}}


class Partie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ecrire_json(BASE / "jeux/essai/jeu.json", MANIFESTE)
        cls.c = partie.creer_campagne("une", "Une")
        partie.creer_scenario(cls.c, "s1", "Premier")
        ecrire_json(cls.c.fiche_connue("pj"), {"nom": "Ada", "pv": {"a": 5, "m": 8}, "or": 3})
        ecrire_json(cls.c.secrets / "pnj/bob.json", {"nom": "Bob"})

    def test_rangement_par_jeu(self):
        self.assertEqual(self.c.donnees, BASE / "donnees/essai/une")
        self.assertEqual(self.c.secrets, BASE / "secrets/essai/une")
        with self.assertRaises(Erreur):  # identifiant unique, tous jeux confondus
            partie.creer_campagne("une", "Encore", jeu="essai")
        # Une campagne de l'ancienne organisation (donnees/ID) est rangée dans son jeu, notes du joueur
        # comprises, la première fois qu'on la cherche. Même si elle porte le nom de son jeu.
        for ident in ("vieille", "essai"):
            ecrire_json(BASE / f"donnees/{ident}/campagne.json", {"titre": "Vieille", "jeu": "essai"})
            (BASE / f"donnees/{ident}/notes.md").write_text("Mes notes", encoding="utf-8")
            ecrire_json(BASE / f"secrets/{ident}/pnj/x.json", {"nom": "X"})
        self.assertIn("vieille", partie.liste_campagnes())
        for ident in ("vieille", "essai"):
            c = Campagne(ident)
            self.assertEqual(c.donnees, BASE / f"donnees/essai/{ident}")
            self.assertEqual((c.donnees / "notes.md").read_text(encoding="utf-8"), "Mes notes")
            self.assertTrue((c.secrets / "pnj/x.json").is_file())
            self.assertFalse((BASE / f"secrets/{ident}/pnj").exists())
        self.assertEqual(sorted(partie.liste_campagnes()), ["essai", "une", "vieille"])
        import shutil
        for ident in ("vieille", "essai"):
            shutil.rmtree(BASE / f"donnees/essai/{ident}")
            shutil.rmtree(BASE / f"secrets/essai/{ident}")
        ecrire_json(BASE / "donnees/actif.json", {"campagne": "une"})

    def test_rappel(self):
        c = partie.creer_campagne("rappel", "Rappel")
        partie.creer_scenario(c, "r1", "Rappels")
        ecrire_json(c.donnees / "pnj/anselme.json", {"nom": "Frère Anselme", "relation": "méfiant", "cercle": "allie"})
        ecrire_json(c.donnees / "pnj/lea.json", {"nom": "Léa Roc", "cercle": "allie"})
        ecrire_json(c.secrets / "pnj/ivo.json", {"nom": "Ivo Tarn"})
        memoire.ajouter_fait(c, "Il boite", ["anselme"], connu=False)
        etat = {}
        self.assertEqual(memoire.rappeler(c, "Je reprends avec Anselme", etat, 1), "")  # début de séance
        self.assertEqual(memoire.rappeler(c, "Mon frère regarde la mer", etat, 2), "")  # « frère » ne désigne personne
        texte = memoire.rappeler(c, "je retourne voir ANSELME", etat, 3)
        self.assertIn("Frère Anselme : méfiant", texte)
        self.assertIn("Il boite [anselme] (IGNORÉ DU PJ)", texte)
        self.assertNotIn("Léa", texte)
        self.assertEqual(memoire.rappeler(c, "Anselme, réponds !", etat, 4), "")  # déjà dit
        texte = memoire.rappeler(c, "Qui est Ivo ?", etat, 5)
        self.assertIn("Ivo Tarn (SECRET", texte)
        self.assertIn("- Cap :", texte)  # tous les cinq messages
        serveur_scenario = c.scenario() / "scenario.json"
        ecrire_json(serveur_scenario, {**lire_json(serveur_scenario), "presents": ["lea"]})
        self.assertIn("Léa Roc", memoire.rappeler(c, "J'attends.", etat, 6))
        # Les notes en retard se signalent au bout de huit messages, puis tous les quatre ; pas en plein combat.
        dits = {n: "sans note" in memoire.rappeler(c, "J'attends.", etat, n) for n in range(7, 15)}
        self.assertEqual([n for n, x in dits.items() if x], [9, 13])
        ecrire_json(c.scenario() / "combat.json", {"titre": "Rixe"})
        self.assertNotIn("sans note", memoire.rappeler(c, "J'attends.", etat, 17))
        (c.scenario() / "combat.json").unlink()
        memoire.ajouter_fait(c, "Le pont est coupé", ["pont"], connu=True)
        self.assertNotIn("sans note", memoire.rappeler(c, "J'attends.", etat, 21))
        self.assertIn("Anselme", memoire.rappeler(c, "Anselme ?", etat, 22))  # redonné après douze messages
        for i in range(60):
            memoire.ajouter_fait(c, "x" * 600, ["anselme"], connu=True)
        self.assertLess(len(memoire.rappeler(c, "Anselme ?", {"empreinte": "x"}, 3)), memoire.RAPPEL_MAX + 700)
        (c.secrets / ".sans-rappel").write_text("")
        self.assertEqual(memoire.rappeler(c, "Anselme ?", {}, 3), "")
        import shutil
        shutil.rmtree(c.donnees)
        shutil.rmtree(c.secrets)
        ecrire_json(BASE / "donnees/actif.json", {"campagne": "une"})

    def test_regles_du_rappel(self):
        import shutil
        c = partie.creer_campagne("regles", "Règles")
        partie.creer_scenario(c, "g1", "Règles")
        jeu, manifeste = BASE / "jeux/essai", BASE / "jeux/essai/jeu.json"
        ecrire_json(manifeste, {**MANIFESTE, "reperes": [{"mots": ["attaqu*", "tire sur"], "regles": ["Attaque : 2d6"]}]})
        (jeu / "regles").mkdir()
        (jeu / "regles/REGLES.md").write_text("# Règles\n\n- **Attaque** : 2d6 contre la défense.\n\n| Pouvoir | Coût |\n|---|---|\n"
                                              "| Vol | 3 |\n| Charme | 4 |\n| Corps de feu | 5 |\n", encoding="utf-8")
        (jeu / "livres/base").mkdir(parents=True)
        (jeu / "livres/base/007.md").write_text("CHARME | mental | 4 PP\n\nTexte complet du charme.\n\nAttaque secrète du scénario.\n", encoding="utf-8")
        ecrire_json(c.fiche_connue("pj"), {"nom": "Ada", "pv": {"a": 5, "m": 8}, "pouvoirs": ["Charme 2"]})
        c = Campagne("regles")
        try:
            etat = {}
            self.assertEqual(memoire.rappeler(c, "J'attaque !", etat, 1), "")  # début de séance
            texte = memoire.rappeler(c, "Je l'ATTAQUE, puis je prends la fuite.", etat, 2)
            self.assertIn("- Attaque : 2d6 contre la défense.", texte)
            self.assertNotIn("scénario", texte.split("\n", 1)[1])
            self.assertEqual(memoire.rappeler(c, "J'attaque encore", etat, 3), "")  # déjà donné
            # Un mot ordinaire ne désigne pas une entrée ; la fiche du PJ, une majuscule ou plusieurs mots, si.
            self.assertEqual(memoire.rappeler(c, "Je signale un vol. Vol à la tire !", etat, 4), "")
            texte = memoire.rappeler(c, "j'use de mon charme", etat, 6)
            self.assertIn("- Charme ; Coût : 4", texte)
            self.assertIn("Livre (base, page 7) : CHARME | mental | 4 PP Texte complet du charme.", texte)
            self.assertIn("- Vol ; Coût : 3", memoire.rappeler(c, "J'active Vol", etat, 7))
            self.assertIn("- Corps de feu", memoire.rappeler(c, "je prends mon corps de feu", etat, 8))
        finally:
            ecrire_json(manifeste, MANIFESTE)
            shutil.rmtree(jeu / "regles")
            shutil.rmtree(jeu / "livres")
            shutil.rmtree(c.donnees)
            shutil.rmtree(c.secrets)
            ecrire_json(BASE / "donnees/actif.json", {"campagne": "une"})

    def test_scores_du_rappel(self):
        """Les scores du PJ accompagnent la règle, et reviennent dès qu'ils changent."""
        def valeur(f, nom):
            return nom, f["talents"][nom]
        module = type("Module", (), {"valeur": staticmethod(valeur)})
        jeu = type("JeuFictif", (), {"module": module, "appeler": Jeu.appeler, "manifeste": {"reperes": [
            {"mots": ["me cache"], "regles": [], "scores": ["Discrétion", "Magie"]}, {"mots": ["ombre"], "regles": [], "scores": ["Discrétion"]}]}})()
        ada = {"nom": "Ada", "talents": {"Discrétion": 4}}
        self.assertEqual(regles.scores(jeu, "Je me cache dans l'ombre", ada), ["Discrétion : 4"])   # une fois, sans le trait absent
        self.assertEqual(regles.scores(jeu, "J'attends", ada), [])
        self.assertEqual(regles.scores(jeu, "Je me cache", None), [])
        c = type("CampagneFictive", (), {"jeu": jeu, "fiche_connue": lambda self, qui: qui})()
        dits, nouveau = {}, lambda cle: cle not in dits
        with mock.patch.object(regles, "utiles", return_value=[]), mock.patch.object(memoire, "lire_json", side_effect=lambda _: ada):
            dire = lambda: " ".join(memoire.regles_du_message(c, "Je me cache", dits, 2, nouveau))
            self.assertIn("Fiche de Ada : Discrétion : 4.", dire())
            self.assertEqual(dire(), "")
            ada["talents"]["Discrétion"] = 3
            self.assertIn("Discrétion : 3", dire())

    def test_actions_reconnues(self):
        """L'action reconnue remplace les mots des reperes qui en déclarent ; les autres gardent leurs mots."""
        jeu = type("JeuFictif", (), {"manifeste": {"reperes": [
            {"mots": ["tire"], "actions": ["tirer"], "regles": [], "scores": ["Tir"]},
            {"mots": ["balle"], "actions": [], "regles": [], "scores": ["Vieux"]},
            {"mots": ["rafale"], "regles": [], "scores": ["Recul"]},
            {"mots": [], "actions": ["soigner"], "regles": [], "scores": ["Médecine"]}]}})()
        dit = "Je lui tire la balle du bras, après cette rafale"
        self.assertEqual(regles.attendus(jeu, dit), ["Tir", "Vieux", "Recul"])
        self.assertEqual(regles.attendus(jeu, dit, regles.lire_actions("soigner")), ["Recul", "Médecine"])
        self.assertEqual(regles.attendus(jeu, dit, regles.lire_actions("aucune")), ["Recul"])
        self.assertEqual(regles.lire_actions("mentir, fuir,mentir,rien"), ["mentir", "fuir"])
        self.assertIsNone(regles.lire_actions(""))
        self.assertIsNone(regles.lire_actions("je ne sais pas"))

    def test_actions_des_jeux(self):
        """Les actions et les lignes de règles nommées dans chaque jeu.json existent."""
        connues = set(json.loads((RACINE / "outils/actions.json").read_text(encoding="utf-8"))) - {"aucune"}
        for f in sorted((RACINE / "jeux").glob("*/jeu.json")):
            jeu = type("JeuLu", (), {"dossier": f.parent})()
            textes = [t for _, _, t in regles.entrees(jeu)]
            for r in json.loads(f.read_text(encoding="utf-8")).get("reperes", []):
                with self.subTest(jeu=f.parent.name, repere=r):
                    self.assertLessEqual(set(r.get("actions", [])), connues)
                    self.assertEqual([d for d in r["regles"] if not any(t.startswith(d) for t in textes)], [])

    def test_scores_des_jeux(self):
        """Chaque trait nommé dans jeu.json existe pour au moins un personnage prêt à jouer."""
        for f in sorted((RACINE / "jeux").glob("*/jeu.json")):
            manifeste, module = json.loads(f.read_text(encoding="utf-8")), charger_module(f.parent / "jeu.py")
            fiches = [json.loads(x.read_text(encoding="utf-8")) for x in f.parent.glob("pretires/*/personnage.json")]
            for trait in {t for r in manifeste.get("reperes", []) for t in r.get("scores", [])}:
                def lisible(fiche):
                    try:
                        return bool(module.valeur(fiche, trait))
                    except Erreur:
                        return False
                with self.subTest(jeu=f.parent.name, trait=trait):
                    self.assertTrue(any(map(lisible, fiches)))

    def test_cadre(self):
        d = self.c.lire()
        ecrire_json(self.c.donnees / "campagne.json", {**d, "cadre": {"ton": "sombre", "eviter": ["araignées"]}})
        mj = self.c.jeu.dossier / "mj.md"
        avant = mj.read_bytes() if mj.exists() else None
        try:
            mj.write_text("# Guide\n\n## À lire\n\nTout.\n\n## Ton\n\nGrave.\n\n## Cadre\n\nPas de poudre.\n\n"
                          "### Détail\n\nNi moteur.\n\n## Scénarios\n\nUne quête.\n\n## Dés\n\nd6\n", encoding="utf-8")
            texte = memoire.cadre(self.c)
            for attendu in ("Grave.", "Pas de poudre.", "Ni moteur.", "Une quête.", "Ton : sombre", "araignées"):
                self.assertIn(attendu, texte)
            for absent in ("Tout.", "d6"):
                self.assertNotIn(absent, texte)
            mj.unlink()
            self.assertIn("Ton : sombre", memoire.cadre(self.c))
        finally:
            ecrire_json(self.c.donnees / "campagne.json", d)
            if avant is not None:
                mj.write_bytes(avant)

    def test_reveler_retrouve_le_bon_portrait(self):
        (self.c.secrets / "portraits").mkdir(parents=True, exist_ok=True)
        (self.c.secrets / "portraits" / "copie.jpg").write_bytes(b"x")
        ecrire_json(self.c.secrets / "pnj" / "copie.json", {"nom": "Copie", "type": "pnj", "portrait": "pj.jpg"})
        fiche.reveler(self.c, "copie")
        self.assertEqual(lire_json(self.c.fiche_connue("copie"))["portrait"], "copie.jpg")
        self.assertTrue((self.c.donnees / "portraits" / "copie.jpg").is_file())

    def test_chercher_sans_mot(self):
        with self.assertRaises(Erreur):
            memoire.chercher(self.c, [""])

    def test_clemence(self):
        """Celle de la campagne, sinon celle du jeu ; toujours avec ses garde-fous."""
        d = self.c.lire()
        self.addCleanup(ecrire_json, self.c.donnees / "campagne.json", d)
        self.assertIn("Clémence : équilibré", memoire.cadre(self.c))
        with mock.patch.dict(self.c.jeu.manifeste, {"clemence": {"defaut": "rude", "note": "Il fait froid."}}):
            texte = memoire.cadre(self.c)
            for attendu in ("Clémence : rude", "Il fait froid.", "Jamais d'échec sur échec"):
                self.assertIn(attendu, texte)
            ecrire_json(self.c.donnees / "campagne.json", {**d, "cadre": {"clemence": "clément"}})
            self.assertIn("Clémence : clément", memoire.cadre(self.c))
            ecrire_json(self.c.donnees / "campagne.json", {**d, "cadre": {"clemence": "inconnue"}})
            self.assertIn("Clémence : rude", memoire.cadre(self.c))

    def test_clemence_par_l_api(self):
        d = self.c.lire()
        self.addCleanup(ecrire_json, self.c.donnees / "campagne.json", d)
        adresse = f"/api/campagnes/{self.c.id}"
        self.assertEqual(serveur.appeler("PATCH", adresse, {"cadre": {"clemence": "sadique"}})[0], 400)
        self.assertEqual(serveur.appeler("PATCH", adresse, {"cadre": {"clemence": "rude"}})[0], 200)
        self.assertEqual(self.c.lire()["cadre"]["clemence"], "rude")

    def test_conversations_hors_de_la_memoire(self):
        gardee = self.c.secrets / ".conversations/123.json"
        ecrire_json(gardee, {"messages": [{"content": "ornithorynque"}]})
        try:
            self.assertEqual(memoire.chercher(self.c, ["ornithorynque"]), [])
        finally:
            gardee.unlink()

    def test_rappel_ne_bloque_jamais(self):
        import subprocess
        for entree in ("", "pas du JSON", '{"prompt": 3}'):
            r = subprocess.run([sys.executable, str(RACINE / "outils/memoire.py"), "rappel", "--hook", "agent"], input=entree,
                               capture_output=True, text=True, env={**os.environ, "JDR_DONNEES": str(BASE / "vide"), "TMPDIR": TMP.name})
            self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_rappel_hooks(self):
        import io
        from contextlib import redirect_stdout
        from unittest import mock
        ecrire_json(self.c.donnees / "pnj/ulric.json", {"nom": "Ulric", "cercle": "allie"})

        def lancer(session, crochet, **plus):
            sortie = io.StringIO()
            entree = json.dumps({"prompt": "Ulric ?", "session_id": session, **plus})
            with mock.patch.object(sys, "stdin", io.StringIO(entree)), redirect_stdout(sortie), \
                    mock.patch.object(tempfile, "tempdir", TMP.name):
                memoire.rappel("", None, crochet)
            return sortie.getvalue()

        try:
            self.assertEqual(lancer("a", "agent"), "")  # ouverture de séance
            self.assertIn("Ulric", json.loads(lancer("a", "agent"))["hookSpecificOutput"]["additionalContext"])
            self.assertIn("Ulric", lancer("b", "skill"))  # /jouer a déjà ouvert la séance
            self.assertEqual(lancer("c", "skill", agent_type="hemji"), "")  # l'agent a son propre hook
        finally:
            (self.c.donnees / "pnj/ulric.json").unlink()

    def test_jauges(self):
        f = {"nom": "Ada", "pv": {"a": 5, "m": 8}, "or": 3}
        jeu = self.c.jeu
        fiche.ajuster(jeu, f, "pv", -9)
        fiche.ajuster(jeu, f, "xp", 4)
        fiche.ajuster(jeu, f, "xp", -1)
        self.assertEqual((f["pv"]["a"], f["xp"]), (0, {"d": 3, "t": 4}))
        fiche.ajuster(jeu, f, "pv", 99)
        self.assertEqual(f["pv"]["a"], 8)
        for cle, n in (("or", -4), ("inconnue", 1), ("or", True), ("or", 1.5)):
            with self.assertRaises(Erreur):
                fiche.ajuster(jeu, f, cle, n)

    def test_debordement(self):
        jeu = type("J", (), {"manifeste": {"jauges": {"pv": {"nom": "PV", "valeur": "pv.a", "max": "pv.m",
                                                            "debordement": "pv.sous", "perte_bornee": True}}}})
        f = {"nom": "X", "pv": {"a": 5, "m": 9}}
        for delta, attendu in ((-3, (2, 0)), (-6, (0, 4)), (-1, (0, 5)), (3, (0, 2)), (6, (4, 0)), (50, (9, 0))):
            fiche.ajuster(jeu, f, "pv", delta)
            self.assertEqual((f["pv"]["a"], f["pv"]["sous"]), attendu)

    def test_un_seul_scenario_en_cours(self):
        with self.assertRaises(Erreur):
            partie.creer_scenario(self.c, "s2", "Second")
        for mauvais in ("actif", "../x", "Été"):
            with self.assertRaises(Erreur):
                partie.creer_scenario(self.c, mauvais, "x")

    def test_secrets_invisibles(self):
        des.principal(["libre", "1d6", "--secret", "--raison", "cache"])
        des.principal(["libre", "1d6", "--raison", "public"])
        etat = json.dumps(serveur.etat_campagne(self.c))
        self.assertIn("public", etat)
        self.assertNotIn("cache", etat)
        self.assertNotIn("Bob", etat)
        with self.assertRaises(serveur.Refus):
            serveur.ecrire_fiche("PATCH", self.c, "bob", {"nom": "x"})
        fiche.reveler(self.c, "bob")
        self.assertEqual(lire_json(self.c.fiche_connue("bob"))["scenarios"], ["s1"])
        self.assertIn("Bob", json.dumps(serveur.etat_campagne(self.c)))

    def test_jet_cache_annonce(self):
        """Le joueur sait que Hemji a lancé des dés, jamais lesquels ni pourquoi."""
        public, cache = self.c.scenario() / "jets.jsonl", self.c.secrets / "scenarios/s1/jets.jsonl"
        for f in (public, cache):
            f.unlink(missing_ok=True)
        for _ in range(2):
            des.principal(["libre", "1d20", "--secret", "--qui", "Zorn", "--raison", "Embuscade"])
        jets = [json.loads(x) for x in public.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([j["texte"][:14] for j in jets], ["Jet caché n° 1", "Jet caché n° 2"])
        for interdit in ("Zorn", "Embuscade", "1d20"):
            self.assertNotIn(interdit, public.read_text(encoding="utf-8"))
        self.assertEqual((jets[0]["resultat"], jets[0]["animation"]), ({}, None))
        self.assertEqual(len(cache.read_text(encoding="utf-8").splitlines()), 2)
        public.unlink()
        cache.unlink()

    def test_point(self):
        """Ce que le site redonne en abrégeant une conversation : la reprise et les textes de début de séance."""
        intrigue = self.c.secrets / "intrigue.md"
        avant = intrigue.read_bytes() if intrigue.exists() else None
        intrigue.write_text("Le duc ment.", encoding="utf-8")
        try:
            texte = memoire.point(self.c)
        finally:
            intrigue.unlink() if avant is None else intrigue.write_bytes(avant)
        self.assertTrue(texte.startswith(memoire.reprise(self.c)))
        self.assertIn("Le duc ment.", texte)

    def test_montrer_un_jet(self):
        """Lancé caché par erreur, un jet passe chez le joueur avec les mêmes dés ; jamais s'il nomme un secret."""
        public, cache = self.c.scenario() / "jets.jsonl", self.c.secrets / "scenarios/s1/jets.jsonl"
        for f in (public, cache):
            f.unlink(missing_ok=True)
        with self.assertRaisesRegex(Erreur, "Aucun jet"):
            des.principal(["montrer"])
        des.principal(["libre", "1d20", "--secret", "--raison", "Guetter"])
        jet = json.loads(cache.read_text(encoding="utf-8"))
        self.assertNotIn("Guetter", public.read_text(encoding="utf-8"))
        des.principal(["montrer"])
        self.assertEqual(json.loads(public.read_text(encoding="utf-8").splitlines()[-1])["resultat"], jet["resultat"])
        self.assertEqual(cache.read_text(encoding="utf-8"), "")
        ecrire_json(self.c.secrets / "pnj/zorn.json", {"nom": "Zorn"})
        des.principal(["libre", "1d20", "--secret", "--raison", "Zorn guette"])
        with self.assertRaisesRegex(Erreur, "secret"):
            des.principal(["montrer"])
        self.assertNotIn("Zorn", public.read_text(encoding="utf-8"))
        (self.c.secrets / "pnj/zorn.json").unlink()
        cache.unlink()
        public.unlink()

    def test_notes_sans_ecrasement(self):
        v = serveur.lire_notes(self.c)["version"]
        serveur.ecrire_notes(self.c, {"texte": "a", "version": v})
        with self.assertRaises(serveur.Refus):
            serveur.ecrire_notes(self.c, {"texte": "b", "version": v})
        self.assertEqual(serveur.lire_notes(Campagne("active"))["texte"], "a")

    def test_combat(self):
        ecrire_json(self.c.secrets / "pnj/traitre.json", {"nom": "Traitre", "pv": {"a": 4, "m": 4}})
        k = combat.Combat(self.c, nouveau="Duel")
        k.ajouter("pj")
        with self.assertRaises(Erreur):
            k.ajouter("traitre")
        k.ajouter("traitre", nom="Inconnu")
        k.ajouter("garde", figurant="Garde", vie=6, nombre=2)
        k.nouveau_round({"traitre": 9, "pj": 5, "garde-1": 3, "garde-2": 1})
        k.effet("garde-1", "Aveuglé", rounds=1)
        k.modifier_vie("garde-2", -99)
        k.modifier_vie("garde-1", -4)
        k.enregistrer()
        public = json.dumps(serveur.etat_campagne(self.c)["scenarios"][0]["combat"]).lower()
        self.assertNotIn("traitre", public)
        self.assertNotIn('"pv"', public)
        self.assertIn("mal en point", public)
        tours = [k.d["tour"]]
        while k.d["tour"]:
            k.suivant()
            tours.append(k.d["tour"])
        self.assertEqual(tours, ["traitre", "pj", "garde-1", None])   # garde-2 est tombé
        k.nouveau_round({"pj": 12})
        self.assertEqual((k.d["tour"], k.trouver("garde-1")["effets"]), ("pj", []))
        k.fin(None)
        self.assertFalse(k.public.exists() or k.secret.exists())

    def test_temps(self):
        temps.fixer(self.c, "4999-12-31", "23:00")
        temps.poser(self.c, "piege", "2j", "Le piège se referme", public=False)
        temps.poser(self.c, "depart", "3j", "Le navire part", public=True)
        self.assertEqual(temps.avancer(self.c, "1h"), [])
        self.assertEqual(temps.presenter(self.c), {"texte": "1er janvier 5000, 0 h 00",
                                                   "echeances": [{"texte": "Le navire part", "reste": "dans 3 jours"}]})
        self.assertNotIn("piège", json.dumps(serveur.etat_campagne(self.c), ensure_ascii=False))
        self.assertEqual(len(temps.avancer(self.c, "1sem")), 3)   # deux échéances et un rappel
        for mauvais in ("4999-02-29", "4999-13-01", "x"):
            with self.assertRaises(Erreur):
                temps.fixer(self.c, mauvais, "10:00")

    def test_lieux(self):
        lieu.creer(self.c, "fort", "Le fort", "Des murs.")
        plan = {"pieces": [{"id": "cour", "nom": "Cour", "x": 0, "y": 0, "l": 6, "h": 4},
                           {"id": "cache", "nom": "Salle au trésor", "x": 6, "y": 1, "l": 3, "h": 5}],
                "portes": [{"entre": ["cour", "cache"]}],
                "reperes": [{"piece": "cache", "x": 7, "y": 2, "texte": "Or"}]}
        fichier = BASE / "plan.json"
        ecrire_json(fichier, plan)
        lieu.installer_plan(self.c, "fort", fichier)
        self.assertNotIn("Le fort", json.dumps(serveur.etat_campagne(self.c)))
        lieu.reveler(self.c, "fort", aller=True)
        lieu.montrer_plan(self.c, "fort", ["cour"])
        vu = serveur.etat_campagne(self.c)["lieux"][0]
        self.assertEqual(vu["plan"]["portes"], [{"x": 6, "y": 2.5, "sens": "v", "seuil": True, "inconnu": True}])
        self.assertNotIn("cache", json.dumps(vu))
        self.assertNotIn("Or", json.dumps(vu["plan"]))
        ecrire_json(self.c.donnees / "pnj/ami.json", {"nom": "Ami", "lieu": "Le fort"})
        lieu.renommer(self.c, "fort", "Le Phare")
        etat = serveur.etat_campagne(self.c)
        self.assertEqual((etat["scenarios"][0]["lieu"], etat["pnj"][0]["lieu"]), ("Le Phare", "Le Phare"))
        ecrire_json(fichier, {"pieces": plan["pieces"] + [{"id": "z", "x": 5, "y": 0, "l": 2, "h": 2}]})
        with self.assertRaises(Erreur):
            lieu.installer_plan(self.c, "fort", fichier)

    def test_memoire(self):
        ecrire_json(self.c.secrets / "pnj/espion.json", {"nom": "Évrard Noir"})
        f = memoire.ajouter_fait(self.c, "Évrard doit trente pièces à Ada", ["evrard", "dette"], connu=False)
        self.assertEqual(len([x for x in memoire.chercher(self.c, ["evrard", "trente"]) if x[0] == "faits"]), 1)
        self.assertEqual(memoire.chercher(self.c, ["introuvable"]), [])
        memoire.modifier_fait(self.c, f["n"], texte="Évrard doit vingt pièces à Ada")
        self.assertIn("vingt", memoire.reprise(self.c))
        self.assertNotIn("trente", memoire.reprise(self.c))
        fuite = "FUITE possible : « Évrard Noir »"
        self.assertFalse(any(x.startswith(fuite) for x in memoire.controler(self.c)))
        fiche.noter(self.c, self.c.scenario(), "On parle d'un certain evrard noir.")
        self.assertTrue(any(x.startswith(fuite) for x in memoire.controler(self.c)))
        self.assertNotIn("vingt", json.dumps(serveur.etat_campagne(self.c)))


if __name__ == "__main__":
    unittest.main()
