"""Le site, par HTTP : ce qu'il refuse, et qu'il ne sert jamais secrets/."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

# Lancé seul, ce fichier crée son dossier ; avec test_partie, il partage le sien (déjà importé).
TMP = tempfile.TemporaryDirectory()
for cle, dossier in (("JDR_JEUX", "jeux"), ("JDR_DONNEES", "donnees"), ("JDR_SECRETS", "secrets")):
    os.environ.setdefault(cle, str(Path(TMP.name) / dossier))
RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "outils"), str(RACINE / "site")]

import commun  # noqa: E402
import images  # noqa: E402
import serveur  # noqa: E402
from commun import ecrire_json, lire_json  # noqa: E402

ID = "site-essai"
JSON = {"Content-Type": "application/json"}


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ecrire_json(commun.JEUX / "site-essai/jeu.json", {"nom": "Essai du site"})
        ecrire_json(commun.DONNEES / ID / "campagne.json", {"titre": "Essai", "jeu": "site-essai"})
        ecrire_json(commun.DONNEES / ID / "scenarios/s1/scenario.json", {"titre": "Premier", "numero": 1})
        ecrire_json(commun.DONNEES / ID / "personnage.json", {"nom": "Ada"})
        ecrire_json(commun.SECRETS / ID / "pnj/bob.json", {"nom": "Bob le Traître"})
        (commun.SECRETS / ID / "portraits").mkdir(parents=True)
        (commun.SECRETS / ID / "portraits/bob.jpg").write_bytes(b"secret")
        (commun.DONNEES / ID / "portraits").mkdir(parents=True)
        (commun.DONNEES / ID / "portraits/pj.jpg").write_bytes(b"public")
        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), serveur.Requete)
        cls.port = cls.serveur.server_address[1]
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def requete(self, methode, chemin, corps=None, entetes=None, brut=None):
        entetes = {"Host": f"127.0.0.1:{self.port}", **(entetes or {})}
        donnees = brut if brut is not None else (None if corps is None else json.dumps(corps).encode())
        if donnees is not None:
            entetes.setdefault("Content-Length", str(len(donnees)))
        cx = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            cx.request(methode, chemin, body=donnees, headers=entetes)
            r = cx.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            cx.close()

    def test_lecture(self):
        code, entetes, corps = self.requete("GET", "/api/etat")
        self.assertEqual(code, 200)
        self.assertIn(ID, corps.decode())
        self.assertEqual(entetes["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", entetes["Content-Security-Policy"])
        self.assertEqual(self.requete("GET", f"/campagnes/{ID}/portraits/pj.jpg")[2], b"public")

    def test_faux_nom_de_domaine(self):
        for entetes in ({"Host": "attaquant.example"}, {"Host": f"attaquant.example:{self.port}"}):
            self.assertEqual(self.requete("GET", "/api/etat", entetes=entetes)[0], 403)
        autre_site = {**JSON, "Origin": "http://attaquant.example"}
        self.assertEqual(self.requete("PATCH", f"/api/campagnes/{ID}", {"titre": "x"}, autre_site)[0], 403)
        self.assertEqual(lire_json(commun.DONNEES / ID / "campagne.json")["titre"], "Essai")

    def test_ecriture_controlee(self):
        chemin = f"/api/campagnes/{ID}"
        self.assertEqual(self.requete("PATCH", chemin, {"titre": "x"}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.requete("PATCH", chemin, entetes={**JSON, "Content-Length": "2000000"}, brut=b"{}")[0], 413)
        self.assertEqual(self.requete("PATCH", chemin, entetes=JSON, brut=b"{pas du json")[0], 400)
        self.assertEqual(self.requete("PATCH", chemin, [1, 2], JSON)[0], 400)
        self.assertEqual(self.requete("PATCH", chemin, {"inconnu": 1}, JSON)[0], 400)
        self.assertEqual(self.requete("PATCH", chemin + "/scenarios/s1", {"lieu_id": "x"}, JSON)[0], 400)
        self.assertEqual(self.requete("DELETE", chemin)[0], 501)
        code, _, corps = self.requete("PATCH", chemin + "/scenarios/s1", {"scene": "Il pleut.", "precedemment": "Ada a fui."}, JSON)
        self.assertEqual((code, json.loads(corps)), (200, {"ok": True}))
        scenario = json.loads(self.requete("GET", chemin)[2])["scenarios"][0]
        self.assertEqual((scenario["scene"], scenario["precedemment"]), ("Il pleut.", "Ada a fui."))

    def test_secrets_jamais_servis(self):
        tout = self.requete("GET", f"/api/campagnes/{ID}")[2].decode()
        self.assertNotIn("Bob", tout)
        for chemin in (f"/campagnes/{ID}/portraits/bob.jpg",
                       f"/campagnes/{ID}/portraits/..%2F..%2F..%2Fsecrets%2F{ID}%2Fportraits%2Fbob.jpg",
                       f"/campagnes/{ID}/../../secrets/{ID}/portraits/bob.jpg",
                       "/api/campagnes/..%2F..%2Fsecrets",
                       "/api/campagnes/Site-Essai"):
            code, _, corps = self.requete("GET", chemin)
            self.assertIn(code, (403, 404), chemin)
            self.assertNotIn(b"secret", corps)
        # Un PNJ encore secret ne se modifie pas par le site, et aucun secret n'entre dans une fiche visible.
        fiches = f"/api/campagnes/{ID}/fiches/"
        self.assertEqual(self.requete("PATCH", fiches + "bob", {"nom": "x"}, JSON)[0], 404)
        self.assertEqual(self.requete("PATCH", fiches + "pj", {"secret": "x"}, JSON)[0], 400)
        for qui in ("..%2Fbob", "..%2F..%2F..%2Fsecrets%2F" + ID + "%2Fpnj%2Fbob", "Bob"):
            self.assertIn(self.requete("PUT", fiches + qui, {"nom": "x"}, JSON)[0], (400, 404), qui)
        self.assertEqual(lire_json(commun.SECRETS / ID / "pnj/bob.json"), {"nom": "Bob le Traître"})

    def test_portrait_d_attente(self):
        self.assertEqual([images.initiales(n) for n in ("Frère Anselme", "Ada", "Jeanne d'Arc", "x", "")],
                         ["FA", "A", "JA", "X", "?"])
        jeu = type("J", (), {"manifeste": {"theme": {"fond": '"><script>', "accent": "#123456"}}})
        extension, octets = images.remplacant(jeu, "Évrard <Noir>")
        svg = octets.decode()
        self.assertEqual(extension, ".svg")
        self.assertIn("#123456", svg)
        self.assertIn(">ÉN</text>", svg)
        self.assertNotIn("<script", svg)
        (commun.DONNEES / ID / "portraits/ada.svg").write_bytes(octets)
        code, entetes, _ = self.requete("GET", f"/campagnes/{ID}/portraits/ada.svg")
        self.assertEqual((code, entetes["Content-Type"]), (200, "image/svg+xml"))

    def test_presents(self):
        ecrire_json(commun.DONNEES / ID / "pnj/ami.json", {"nom": "Ami"})
        chemin = f"/api/campagnes/{ID}/scenarios/s1"
        for mauvais in (["bob"], "ami", [1], ["../bob"]):
            self.assertEqual(self.requete("PATCH", chemin, {"presents": mauvais}, JSON)[0], 400, mauvais)
        self.assertEqual(self.requete("PATCH", chemin, {"presents": ["ami"]}, JSON)[0], 200)
        etat = json.loads(self.requete("GET", f"/api/campagnes/{ID}")[2])
        self.assertEqual(etat["scenarios"][0]["presents"], ["ami"])
        self.assertNotIn("bob", json.dumps(etat))

    def test_documents(self):
        chemin = f"/api/campagnes/{ID}/documents/"
        lettre = {"titre": "Lettre", "texte": "Rendez-vous au phare.", "type": "lettre", "provenance": "Poche du noyé"}
        for qui, corps in (("lettre", {"titre": "x"}), ("lettre", {**lettre, "secret": "x"}),
                           ("lettre", {**lettre, "type": 3}), ("Lettre", lettre)):
            self.assertEqual(self.requete("PUT", chemin + qui, corps, JSON)[0], 400, corps)
        self.assertEqual(self.requete("PUT", chemin + "lettre", lettre, JSON)[0], 200)
        premier = lire_json(commun.DONNEES / ID / "documents/lettre.json")
        self.assertEqual(self.requete("PUT", chemin + "lettre", {**lettre, "texte": "Rendez-vous au phare, minuit."}, JSON)[0], 200)
        doc = json.loads(self.requete("GET", f"/api/campagnes/{ID}")[2])["documents"][0]
        self.assertEqual((doc["id"], doc["texte"], doc["date"]), ("lettre", "Rendez-vous au phare, minuit.", premier["date"]))


if __name__ == "__main__":
    unittest.main()
