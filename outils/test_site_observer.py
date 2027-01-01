"""Un administrateur regarde les parties d'un autre compte : lui seul, sans rien pouvoir écrire, ni voir les
secrets du MJ ou les notes du joueur. Ses conversations avec Hemji se lisent, sans leurs coulisses."""
import base64
import gzip
import json
import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import test_site
from test_site import JSON, commun, ecrire_json, serveur

JEU, RESERVE = "jeu-observe", "jeu-observe-reserve"
MOT = "un mot de passe"
SECRETS = ("Traître caché", "NOTE INTIME", "COULISSES", "CLE-DE-BOB")


CONVERSATION = {"session": "1000", "fin": 2000, "messages": [
    {"role": "user", "content": "J'ouvre la porte.", "rappel": "COULISSES rappel", "point": "COULISSES point", "session": "1000"},
    {"role": "assistant", "content": "COULISSES : le Traître caché attend.",
     "tool_calls": [{"id": "a", "function": {"name": "shell", "arguments": "{\"script\": \"cat COULISSES\"}"}}]},
    {"role": "tool", "tool_call_id": "a", "content": "COULISSES sortie"},
    {"role": "system", "content": "COULISSES consignes"},
    {"role": "assistant", "content": "La porte grince.", "propositions": ["COULISSES"]}]}


def archive(valeur):
    """Comme ecrireArchive dans site/agent.js."""
    return base64.b64encode(gzip.compress(json.dumps(valeur).encode()))


def contenu(racine):
    """Tous les fichiers et dossiers, avec leur contenu et leur date : rien ne doit bouger."""
    return {str(f.relative_to(racine)): (f.stat().st_mtime_ns, f.read_bytes() if f.is_file() else None)
            for f in racine.rglob("*")}


class Observer(unittest.TestCase):
    requete = test_site.Site.requete

    @classmethod
    def setUpClass(cls):
        for jeu in (JEU, RESERVE):
            ecrire_json(commun.JEUX / jeu / "jeu.json", {"nom": jeu, "carte": {"fichier": "carte.jpg"},
                                                         **({"reserve": True} if jeu == RESERVE else {})})
            (commun.JEUX / jeu / "carte.jpg").write_bytes(b"carte")
        cls.serveur = serveur.Serveur(("127.0.0.1", 0), serveur.Requete)
        cls.port = cls.serveur.server_address[1]
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()
        for jeu in (JEU, RESERVE):
            shutil.rmtree(commun.JEUX / jeu)

    def setUp(self):
        import comptes
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        env = mock.patch.dict(os.environ, HEMJI_COMPTES=t.name)
        env.start()
        self.addCleanup(env.stop)
        self.cookies = {}
        for nom in ("ada", "bob", "eve"):
            comptes.creer(nom, MOT, admin=nom == "ada")
            jeton, _ = comptes.connexion({"id": nom, "mot_de_passe": MOT}, "192.0.2.1")
            self.cookies[nom] = {"Cookie": f"{comptes.COOKIE}={jeton}"}
        comptes.regler_jeux("bob", {RESERVE: True})
        comptes.modifier_reglages(comptes._comptes()["bob"], {"ia_cle": "CLE-DE-BOB"})
        self.bob = Path(t.name) / "bob"
        d, s = self.bob / "donnees", self.bob / "secrets"
        for jeu, ident in ((JEU, "quete"), (RESERVE, "cachee")):
            c = d / jeu / ident
            ecrire_json(c / "campagne.json", {"titre": f"Titre {ident}", "jeu": jeu, "scenario": "s1"})
            ecrire_json(c / "scenarios/s1/scenario.json", {"titre": "Premier", "numero": 1, "etat": "en cours"})
            ecrire_json(c / "personnage.json", {"nom": "Zoé", "portrait": "pj.jpg"})
            (c / "portraits").mkdir()
            (c / "portraits/pj.jpg").write_bytes(b"portrait de Zoe")
            (c / "notes.md").write_text("NOTE INTIME", encoding="utf-8")
            ecrire_json(s / jeu / ident / "pnj/traitre.json", {"nom": "Traître caché"})
            (s / jeu / ident / "portraits").mkdir()
            (s / jeu / ident / "portraits/traitre.jpg").write_bytes(b"secret")
            (s / jeu / ident / ".conversations").mkdir()
            (s / jeu / ident / ".conversations/1000.b64").write_bytes(archive(CONVERSATION))
        ecrire_json(d / "actif.json", {"campagne": "quete"})

    def lire(self, chemin, qui="ada"):
        code, _e, corps = self.requete("GET", chemin, entetes=self.cookies.get(qui))
        return code, corps

    def test_administrateur_voit_comme_le_joueur(self):
        code, corps = self.lire("/api/comptes/bob/etat")
        self.assertEqual(code, 200)
        vues = json.loads(corps)["campagnes"]
        # Le jeu réservé est ouvert à bob, pas à ada : elle voit ce que voit bob.
        self.assertEqual({c["id"] for c in vues}, {"quete", "cachee"})
        for ident in ("quete", "cachee", "active"):
            code, corps = self.lire(f"/api/comptes/bob/campagnes/{ident}")
            self.assertEqual(code, 200)
            camp = json.loads(corps)
            self.assertEqual(camp["personnage"]["nom"], "Zoé")
            for secret in SECRETS:
                self.assertNotIn(secret, corps.decode())
            self.assertEqual(self.lire(camp["personnage"]["portrait"]), (200, b"portrait de Zoe"))
            self.assertEqual(self.lire(camp["jeu"]["carte"]["adresse"]), (200, b"carte"))
        # Ses propres parties ne sont pas mêlées à celles de bob, avant comme après.
        self.assertEqual(json.loads(self.lire("/api/etat")[1])["campagnes"], [])
        self.assertEqual(self.lire("/api/campagnes/quete")[0], 404)
        # Chez bob, les adresses des images n'ont pas changé.
        self.assertTrue(json.loads(self.lire("/api/campagnes/quete", "bob")[1])["personnage"]["portrait"].startswith("/campagnes/"))

    def test_page_sans_le_meneur(self):
        code, corps = self.lire("/joueurs/bob/")
        self.assertEqual(code, 200)
        self.assertIn(b'data-joueur="bob"', corps)
        self.assertIn(b"/app.js", corps)
        self.assertNotIn(b"/agent.js", corps)
        self.assertIn(b"/agent.js", self.lire("/")[1])

    def test_refuse_aux_autres(self):
        chemins = ["/joueurs/bob/", "/joueurs/bob/campagnes/quete/portraits/pj.jpg", f"/joueurs/bob/jeux/{JEU}/carte",
                   "/api/comptes/bob/etat", "/api/comptes/bob/campagnes/quete", "/api/comptes/bob/campagnes/quete/notes",
                   "/api/comptes/inconnu/etat"]
        for chemin in chemins:
            self.assertEqual(self.lire(chemin, "eve")[0], 403, chemin)
            self.assertEqual(self.lire(chemin, "bob")[0], 403, chemin)
            self.assertEqual(self.lire(chemin, None)[0], 401, chemin)

    def test_conversations(self):
        base = "/api/comptes/bob/campagnes/quete/conversations"
        code, corps = self.lire(base)
        self.assertEqual((code, json.loads(corps)), (200, {"illisibles": 0, "conversations": [
            {"id": "1000", "fin": 2000, "nombre": 2, "debut": "J'ouvre la porte."}]}))
        code, corps = self.lire(base + "/1000")
        self.assertEqual((code, json.loads(corps)["messages"]), (200, [
            {"de": "joueur", "texte": "J'ouvre la porte."}, {"de": "hemji", "texte": "La porte grince."}]))
        for chemin in (base, base + "/1000"):
            self.assertEqual(self.lire(chemin, "eve")[0], 403)
            self.assertEqual(self.lire(chemin, "bob")[0], 403)
            self.assertEqual(self.lire(chemin, None)[0], 401)
            for methode in ("POST", "PUT", "PATCH", "DELETE"):
                self.assertEqual(self.requete(methode, chemin, {}, {**JSON, **self.cookies["ada"]})[0], 403)
        for suite in ("/999", "/..", "/%2e%2e%2f1000", "/erreurs", "/1000.b64", "/1000/x"):
            self.assertEqual(self.lire(base + suite)[0], 404, suite)
        # Un fichier abîmé, piégé ou trop gros ne cache pas les autres.
        d = self.bob / "secrets" / JEU / "quete/.conversations"
        for n, brut in enumerate((b"pas du base64", archive([1]), archive({"messages": [3]}), archive({"messages": None}),
                                  base64.b64encode(gzip.compress(b"[" * 200_000)))):
            (d / f"{n}.b64").write_bytes(brut)
        (d / "erreurs.jsonl").write_text("COULISSES", encoding="utf-8")
        r = json.loads(self.lire(base)[1])
        self.assertEqual((r["illisibles"], [c["id"] for c in r["conversations"]]), (5, ["1000"]))
        with mock.patch("meneur.CONVERSATION_MAX", 50):
            (d / "3000.b64").write_bytes(archive(CONVERSATION))
            self.assertEqual(self.lire(base + "/3000")[0], 404)
        # Jeu fermé à ce joueur : ses conversations aussi.
        import comptes
        comptes.regler_jeux("bob", {JEU: False})
        self.assertEqual(self.lire(base)[0], 404)

    def test_conversation_comme_a_l_ecran(self):
        """Mêmes règles que montrer() dans agent.js."""
        import meneur
        outil = [{"id": "a"}]
        vus = meneur._visibles([{"role": "user", "content": "a"}, {"role": "assistant", "content": "# Titre", "tool_calls": outil},
                                {"role": "assistant", "content": "récit", "tool_calls": outil}, {"role": "assistant", "content": ""},
                                {"role": "user", "content": "b"}, {"role": "assistant", "content": "secret", "tool_calls": outil},
                                {"role": "user", "content": "c"}, {"role": "assistant", "content": ""}])
        self.assertEqual([m["texte"] for m in vus], ["a", "# Titre", "récit", "b", "c"])

    def test_droit_retire(self):
        """Le droit se lit à chaque requête : une session ouverte avant ne suffit pas."""
        import comptes
        self.assertEqual(self.lire("/api/comptes/bob/etat")[0], 200)
        tous = dict(comptes._comptes())
        tous["ada"] = {**tous["ada"], "admin": False}
        comptes._enregistrer(tous)
        self.assertEqual(self.lire("/api/comptes/bob/etat")[0], 403)

    def test_intime_et_detours_refuses(self):
        for chemin in ("/api/comptes/bob/campagnes/quete/notes", "/api/comptes/bob/espace", "/api/comptes/bob/nextcloud/espace",
                       "/api/comptes/bob/", "/api/comptes/bob/campagnes/", "/api/comptes/zoe/etat", "/api/comptes/../etat",
                       "/api/comptes/%2e%2e/etat", "/api/comptes/bob%2f..%2feve/etat", "/api/comptes/BOB/etat",
                       "/api/comptes/bob/campagnes/..", "/api/comptes/bob/campagnes/%2e%2e%2fquete", "/api/comptes/bob%0a/etat",
                       "/joueurs/zoe/", "/joueurs/bob/campagnes/quete/portraits/traitre.jpg",
                       "/joueurs/bob/campagnes/quete/portraits/../notes.md", "/joueurs/bob/campagnes/quete/notes.md",
                       "/joueurs/bob/campagnes/quete/portraits/%2e%2e%2f%2e%2e%2f%2e%2e%2f%2e%2e%2fsecrets/x.jpg",
                       "/joueurs/bob/secrets/quete/portraits/traitre.jpg", "/joueurs/bob/app.js",
                       "/joueurs/../comptes.json", "/joueurs/bob/../../comptes.json"):
            code, corps = self.lire(chemin)
            self.assertEqual(code, 404, chemin)
            for secret in SECRETS:
                self.assertNotIn(secret, corps.decode(), chemin)

    def test_aucune_ecriture(self):
        avant = contenu(self.bob)
        base = "/api/comptes/bob"
        for methode, suite, corps in (
                ("PATCH", "/campagnes/quete", {"titre": "Volé"}), ("DELETE", "/campagnes/quete", {"confirmation": "Titre quete"}),
                ("PUT", "/campagnes/quete/notes", {"texte": "x", "version": ""}), ("PATCH", "/campagnes/quete/scenarios/s1", {"titre": "x"}),
                ("POST", "/campagnes/quete/scenarios/s1/journal", {"texte": "x"}), ("PATCH", "/campagnes/quete/fiches/pj", {"nom": "x"}),
                ("PUT", "/campagnes/quete/documents/d", {"titre": "x", "texte": "x"}),
                ("POST", "/campagnes/quete/combat/deplacer", {"vers": "1,1"}), ("POST", "/espace", {"removed": [], "upserts": []}),
                ("POST", "/nextcloud/espace", {}), ("POST", "/ia/chat", {"messages": []}), ("POST", "/commandes/image", {"args": []}),
                ("PATCH", "/reglages", {"ia_url": "https://exemple.fr"})):
            for qui in ("ada", "eve"):
                with mock.patch("meneur.discuter") as ia:
                    code, _e, _c = self.requete(methode, base + suite, corps, {**JSON, **self.cookies[qui]})
                    self.assertEqual(code, 403, (qui, methode, suite))
                    ia.assert_not_called()
            # Ni par l'adresse de la page.
            self.assertGreaterEqual(self.requete(methode, "/joueurs/bob" + suite, corps, {**JSON, **self.cookies["ada"]})[0], 400)
        self.assertEqual(contenu(self.bob), avant)

    def test_lire_ne_range_rien(self):
        """Une campagne de l'ancienne organisation (donnees/ID) se range quand son joueur vient, pas avant."""
        ecrire_json(self.bob / "donnees/vieille/campagne.json", {"titre": "Vieille", "jeu": JEU})
        avant = contenu(self.bob)
        self.assertEqual(self.lire("/api/comptes/bob/etat")[0], 200)
        self.assertEqual(self.lire("/api/comptes/bob/campagnes/vieille")[0], 404)
        self.assertEqual(contenu(self.bob), avant)
        self.assertIn("vieille", {c["id"] for c in json.loads(self.lire("/api/etat", "bob")[1])["campagnes"]})

    def test_ecriture_impossible_pendant_la_lecture(self):
        """Même une fonction de lecture qui voudrait écrire en est empêchée."""
        import comptes
        try:
            comptes.utiliser(comptes._comptes()["ada"])
            comptes.observer("bob")
            with self.assertRaises(commun.Erreur):
                ecrire_json(self.bob / "donnees/actif.json", {})
            self.assertEqual(comptes.courant()["id"], "ada")  # ni l'IA, ni le Nextcloud de bob
            comptes.utiliser(comptes._comptes()["eve"])
            with self.assertRaises(comptes.Refus):
                comptes.observer("bob")
            ecrire_json(self.bob.parent / "eve/donnees/essai.json", {})  # la requête suivante écrit de nouveau
        finally:
            comptes.utiliser(None)
            commun.ouvrir_jeux(None)  # les autres tests, dans ce même fil, n'ont pas de compte


if __name__ == "__main__":
    unittest.main()
