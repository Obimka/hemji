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
JEU = "site-essai"  # campagnes rangées par jeu : donnees/JEU/ID
JSON = {"Content-Type": "application/json"}


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ecrire_json(commun.JEUX / "site-essai/jeu.json", {"nom": "Essai du site"})
        ecrire_json(commun.DONNEES / JEU / ID / "campagne.json", {"titre": "Essai", "jeu": "site-essai"})
        ecrire_json(commun.DONNEES / JEU / ID / "scenarios/s1/scenario.json", {"titre": "Premier", "numero": 1})
        ecrire_json(commun.DONNEES / JEU / ID / "personnage.json", {"nom": "Ada"})
        ecrire_json(commun.SECRETS / JEU / ID / "pnj/bob.json", {"nom": "Bob le Traître"})
        (commun.SECRETS / JEU / ID / "portraits").mkdir(parents=True)
        (commun.SECRETS / JEU / ID / "portraits/bob.jpg").write_bytes(b"secret")
        (commun.DONNEES / JEU / ID / "portraits").mkdir(parents=True)
        (commun.DONNEES / JEU / ID / "portraits/pj.jpg").write_bytes(b"public")
        cls.serveur = serveur.Serveur(("127.0.0.1", 0), serveur.Requete)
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
        self.assertEqual(lire_json(commun.DONNEES / JEU / ID / "campagne.json")["titre"], "Essai")

    def test_ecriture_controlee(self):
        chemin = f"/api/campagnes/{ID}"
        self.assertEqual(self.requete("PATCH", chemin, {"titre": "x"}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.requete("PATCH", chemin, entetes={**JSON, "Content-Length": "2000000"}, brut=b"{}")[0], 413)
        self.assertEqual(self.requete("PATCH", chemin, entetes=JSON, brut=b"{pas du json")[0], 400)
        self.assertEqual(self.requete("PATCH", chemin, [1, 2], JSON)[0], 400)
        self.assertEqual(self.requete("PATCH", chemin, {"inconnu": 1}, JSON)[0], 400)
        self.assertEqual(self.requete("PATCH", chemin + "/scenarios/s1", {"lieu_id": "x"}, JSON)[0], 400)
        self.assertEqual(self.requete("DELETE", chemin)[0], 415)  # DELETE ne sert qu'aux comptes, en JSON
        code, _, corps = self.requete("PATCH", chemin + "/scenarios/s1", {"scene": "Il pleut.", "precedemment": "Ada a fui."}, JSON)
        self.assertEqual((code, json.loads(corps)), (200, {"ok": True}))
        scenario = json.loads(self.requete("GET", chemin)[2])["scenarios"][0]
        self.assertEqual((scenario["scene"], scenario["precedemment"]), ("Il pleut.", "Ada a fui."))

    def test_faits_connus(self):
        """Du fichier du MJ ne sortent que les faits connus, sans sujets, ni nom encore secret."""
        fichier = commun.SECRETS / JEU / ID / "faits.json"
        self.addCleanup(fichier.unlink)
        base = {"sujets": ["sujet-caché"], "scenario": "s1", "date": "2026-01-01T10:00:00", "moment": None}
        ecrire_json(fichier, [{**base, "n": 1, "texte": "Le pont est coupé.", "connu": True, "anciens": ["Version ratée."]},
                              {**base, "n": 2, "texte": "Le pont est piégé.", "connu": False},
                              {**base, "n": 3, "texte": "BOB a payé.", "connu": True}, {**base, "n": 4, "texte": "Douteux.", "connu": "non"}])
        texte = self.requete("GET", f"/api/campagnes/{ID}")[2].decode()
        self.assertEqual([f["texte"] for f in json.loads(texte)["faits"]], ["Le pont est coupé."])
        for cache in ("piégé", "BOB", "Douteux", "sujet-caché", "ratée"):
            self.assertNotIn(cache, texte)
        import memoire
        c = commun.Campagne(ID)
        self.assertTrue(any("non montrés au joueur" in x and " : 3." in x for x in memoire.controler(c)))
        fichier.write_text("{abîmé", encoding="utf-8")
        d = json.loads(self.requete("GET", f"/api/campagnes/{ID}")[2])
        self.assertEqual((d["faits"], d["erreurs"]), ([], ["Les faits connus sont illisibles."]))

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
        self.assertEqual(lire_json(commun.SECRETS / JEU / ID / "pnj/bob.json"), {"nom": "Bob le Traître"})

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
        (commun.DONNEES / JEU / ID / "portraits/ada.svg").write_bytes(octets)
        code, entetes, _ = self.requete("GET", f"/campagnes/{ID}/portraits/ada.svg")
        self.assertEqual((code, entetes["Content-Type"]), (200, "image/svg+xml"))

    def test_presents(self):
        ecrire_json(commun.DONNEES / JEU / ID / "pnj/ami.json", {"nom": "Ami"})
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
        premier = lire_json(commun.DONNEES / JEU / ID / "documents/lettre.json")
        self.assertEqual(self.requete("PUT", chemin + "lettre", {**lettre, "texte": "Rendez-vous au phare, minuit."}, JSON)[0], 200)
        doc = json.loads(self.requete("GET", f"/api/campagnes/{ID}")[2])["documents"][0]
        self.assertEqual((doc["id"], doc["texte"], doc["date"]), ("lettre", "Rendez-vous au phare, minuit.", premier["date"]))

    # ---------- Meneur intégré (site/meneur.py) ----------
    def test_meneur_espace(self):
        import base64
        import meneur
        b64 = lambda t: base64.b64encode(t.encode()).decode()
        chemins = {e["path"]: e for e in meneur.instantane()["entries"]}
        self.assertIn(f"/home/user/secrets/{JEU}/{ID}/pnj/bob.json", chemins)  # le meneur, lui, reçoit les secrets
        (commun.DONNEES / JEU / ID / "notes.md").write_text("Mes notes", encoding="utf-8")
        r = meneur.appliquer({"removed": [], "upserts": [
            {"path": f"/home/user/donnees/{JEU}/{ID}/neuf", "is_dir": True},
            {"path": f"/home/user/donnees/{JEU}/{ID}/neuf/a.json", "data": b64("{}")},
            {"path": f"/home/user/donnees/{JEU}/{ID}/notes.md", "data": b64("écrasées")},
            {"path": "/home/user/outils/commun.py", "data": b64("x")},
            {"path": "/home/user/donnees/../outils/x.py", "data": b64("x")},
            {"path": "donnees/relatif.json", "data": b64("x")}]})
        self.assertEqual((r["ecrits"], r["ignores"]), (2, 4))
        self.assertTrue((commun.DONNEES / JEU / ID / "neuf/a.json").is_file())
        self.assertEqual((commun.DONNEES / JEU / ID / "notes.md").read_text(encoding="utf-8"), "Mes notes")
        r = meneur.appliquer({"removed": [f"/home/user/donnees/{JEU}/{ID}", "/home/user/donnees",
                                          f"/home/user/donnees/{JEU}/{ID}/notes.md", f"/home/user/donnees/{JEU}/{ID}/neuf"],
                              "upserts": []})
        self.assertEqual((r["ecrits"], r["ignores"]), (1, 3))
        self.assertFalse((commun.DONNEES / JEU / ID / "neuf").exists())
        self.assertTrue((commun.DONNEES / JEU / ID / "campagne.json").is_file())
        # Une autre page ne peut ni lire ni écrire l'espace.
        autre = {"Origin": "http://exemple.fr", **JSON}
        self.assertEqual(self.requete("POST", "/api/espace", {"removed": [], "upserts": []}, autre)[0], 403)
        self.assertEqual(self.requete("GET", "/api/espace", entetes={"Origin": "http://exemple.fr"})[0], 403)

    def test_nextcloud(self):
        import base64
        import nuage
        from http.server import BaseHTTPRequestHandler
        from urllib.parse import quote, unquote
        R = "/remote.php/dav/files/ada/Hemji"
        fichiers = {"/remote.php/dav/files/ada": None, R: None}  # chemin -> octets, None pour un dossier
        vus = []

        class Dav(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def repondre(self, code, corps=b""):
                self.send_response(code)
                self.send_header("Content-Length", str(len(corps)))
                self.end_headers()
                self.wfile.write(corps)

            def lire(self):
                return self.rfile.read(int(self.headers.get("Content-Length") or 0))

            def do_PROPFIND(self):
                self.lire()
                chemin = unquote(self.path).rstrip("/")
                vus.append(("PROPFIND", self.headers["Authorization"]))
                if chemin not in fichiers:
                    return self.repondre(404)
                enfants = [c for c in fichiers if c.rsplit("/", 1)[0] == chemin]
                rep = "".join(
                    f"<d:response><d:href>{quote(c)}{'/' if fichiers[c] is None else ''}</d:href><d:propstat><d:prop>"
                    + ("<d:resourcetype><d:collection/></d:resourcetype>" if fichiers[c] is None
                       else f"<d:resourcetype/><d:getetag>\"{hash(fichiers[c])}\"</d:getetag>")
                    + "</d:prop></d:propstat></d:response>" for c in [chemin, *enfants])
                self.repondre(207, f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">{rep}</d:multistatus>'.encode())

            def do_GET(self):
                vus.append(("GET", unquote(self.path)))
                o = fichiers.get(unquote(self.path))
                self.repondre(200, o) if o is not None else self.repondre(404)

            def do_PUT(self):
                chemin = unquote(self.path)
                if chemin.rsplit("/", 1)[0] not in fichiers:
                    return self.repondre(409)
                fichiers[chemin] = self.lire()
                self.repondre(201)

            def do_MKCOL(self):
                chemin = unquote(self.path).rstrip("/")
                if chemin in fichiers:
                    return self.repondre(405)
                fichiers[chemin] = None
                self.repondre(201)

            def do_DELETE(self):
                chemin = unquote(self.path)
                for c in [c for c in fichiers if c == chemin or c.startswith(chemin + "/")]:
                    del fichiers[c]
                self.repondre(204)

        dav = ThreadingHTTPServer(("127.0.0.1", 0), Dav)
        threading.Thread(target=dav.serve_forever, daemon=True).start()
        env = {"HEMJI_NEXTCLOUD_URL": f"http://127.0.0.1:{dav.server_address[1]}",
               "HEMJI_NEXTCLOUD_UTILISATEUR": "ada", "HEMJI_NEXTCLOUD_MOT_DE_PASSE": "essai"}
        sauve = {k: os.environ.get(k) for k in env}
        try:
            for k in env:
                os.environ.pop(k, None)
            self.assertEqual(json.loads(self.requete("GET", "/api/nextcloud")[2]), {"configure": False})
            self.assertEqual(self.requete("GET", "/api/nextcloud/espace")[0], 503)
            os.environ.update(env)
            self.assertEqual(json.loads(self.requete("GET", "/api/nextcloud")[2]), {"configure": True, "dossier": "Hemji"})
            b64 = lambda t: base64.b64encode(t.encode()).decode()
            r = nuage.appliquer({"removed": [], "upserts": [
                {"path": "/home/user/donnees/jeu/la-foire", "is_dir": True},
                {"path": "/home/user/donnees/jeu/la-foire/scenarios/un été/scenario.json", "data": b64("{}")},
                {"path": "/home/user/donnees/jeu/la-foire/notes.md", "data": b64("Mes notes")},
                {"path": "/home/user/secrets/jeu/la-foire/pnj/bob.json", "data": b64("traître")},
                {"path": "/home/user/outils/commun.py", "data": b64("x")},
                {"path": "/home/user/donnees/../outils/x.py", "data": b64("x")}]})
            self.assertEqual((r["ecrits"], r["ignores"]), (4, 2))
            self.assertEqual(fichiers[R + "/donnees/jeu/la-foire/scenarios/un été/scenario.json"], b"{}")
            self.assertNotIn(R + "/outils", fichiers)
            vus.clear()
            entrees = {e["path"]: e for e in json.loads(self.requete("GET", "/api/nextcloud/espace")[2])["entries"]}
            self.assertEqual(base64.b64decode(entrees["/home/user/secrets/jeu/la-foire/pnj/bob.json"]["data"]), "traître".encode())
            self.assertTrue(entrees["/home/user/donnees/jeu/la-foire/scenarios/un été"]["is_dir"])
            self.assertEqual(vus[0][1], "Basic " + base64.b64encode(b"ada:essai").decode())
            # Relu sans changement : rien n'est retéléchargé.
            vus.clear()
            nuage.instantane()
            self.assertFalse([v for v in vus if v[0] == "GET"])
            # Une campagne entière ne s'efface pas ; un fichier, si.
            r = nuage.appliquer({"removed": ["/home/user/donnees/jeu/la-foire", "/home/user/donnees/jeu/la-foire/notes.md"],
                                 "upserts": []})
            self.assertEqual((r["ecrits"], r["ignores"]), (1, 1))
            self.assertNotIn(R + "/donnees/jeu/la-foire/notes.md", fichiers)
            self.assertIn(R + "/donnees/jeu/la-foire/scenarios/un été/scenario.json", fichiers)
            # Une campagne supprimée sur la page part à la corbeille de Nextcloud : sa copie dans .corbeille
            # n'est pas envoyée. Une campagne rangée dans son jeu (ancienne organisation) quitte l'ancien dossier.
            fichiers[R + "/donnees/vieille/campagne.json"] = b"{}"
            r = nuage.appliquer({"removed": ["/home/user/donnees/jeu/la-foire", "/home/user/secrets/jeu/la-foire",
                                             "/home/user/donnees/vieille", "/home/user/donnees/actif.json"], "upserts": [
                {"path": "/home/user/donnees/.corbeille/la-foire-20261229-120000/campagne.json", "data": b64("{}")},
                {"path": "/home/user/secrets/.corbeille/la-foire-20261229-120000/pnj/bob.json", "data": b64("{}")},
                {"path": "/home/user/donnees/jeu/vieille/campagne.json", "data": b64("{}")}]})
            self.assertEqual((r["ecrits"], r["ignores"]), (5, 2))
            self.assertFalse([f for f in fichiers if "la-foire" in f or "/donnees/vieille/" in f or ".corbeille" in f])
            self.assertIn(R + "/donnees/jeu/vieille/campagne.json", fichiers)
            for d in ("/donnees/jeu/la-foire", "/donnees/jeu/la-foire/scenarios", "/donnees/jeu/la-foire/scenarios/un été"):
                fichiers[R + d] = None
            fichiers[R + "/donnees/jeu/la-foire/scenarios/un été/scenario.json"] = b"{}"
            # Une autre page ne peut ni lire ni écrire.
            self.assertEqual(self.requete("GET", "/api/nextcloud/espace", entetes={"Origin": "http://exemple.fr"})[0], 403)
            # Le Nextcloud d'un compte, réglé dans « Mon compte » : les fichiers se lisent en parallèle,
            # dans des fils qui ne connaissent pas le compte.
            import comptes
            os.environ["HEMJI_COMPTES"] = str(Path(TMP.name) / "comptes-nuage")
            for k in env:
                os.environ.pop(k, None)
            try:
                comptes.creer("ada", "un mot de passe", admin=True)
                comptes.modifier_reglages(comptes._comptes()["ada"], {
                    "nextcloud_url": env["HEMJI_NEXTCLOUD_URL"], "nextcloud_utilisateur": "ada",
                    "nextcloud_mot_de_passe": "essai"})
                cookie = self.requete("POST", "/api/connexion", {"id": "ada", "mot_de_passe": "un mot de passe"}, JSON)[1]["Set-Cookie"]
                code, _, corps = self.requete("GET", "/api/nextcloud/espace", entetes={"Cookie": cookie.split(";")[0]})
                self.assertEqual(code, 200, corps)
                self.assertIn("/home/user/donnees/jeu/la-foire/scenarios/un été/scenario.json",
                              [e["path"] for e in json.loads(corps)["entries"]])
            finally:
                os.environ.pop("HEMJI_COMPTES", None)
                import shutil
                shutil.rmtree(Path(TMP.name) / "comptes-nuage", ignore_errors=True)
                comptes.utiliser(None)
        finally:
            for k, v in sauve.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            dav.shutdown()
            dav.server_close()

    def test_comptes(self):
        import comptes
        dossier = Path(TMP.name) / "comptes"
        os.environ["HEMJI_COMPTES"] = str(dossier)
        try:
            self.assertEqual(json.loads(self.requete("GET", "/api/compte")[2]), {"comptes": False, "connecte": False})
            self.assertEqual(self.requete("POST", "/api/connexion", {"id": "x"}, JSON)[0], 404)
            comptes.creer("ada", "un mot de passe", admin=True, parties="serveur")
            comptes.creer("bob", "autre mot de passe")
            # Sans session : la page de connexion, rien des parties.
            code, entetes, corps = self.requete("GET", "/")
            self.assertIn(b"connexion.js", corps)
            self.assertEqual(self.requete("GET", "/api/etat")[0], 401)
            self.assertEqual(self.requete("GET", f"/campagnes/{ID}/portraits/pj.jpg")[0], 401)
            self.assertEqual(self.requete("GET", "/api/espace")[0], 401)
            self.assertEqual(self.requete("PATCH", f"/api/campagnes/{ID}", {"resume": "x"}, JSON)[0], 401)
            self.assertEqual(self.requete("POST", "/api/connexion", {"id": "ada", "mot_de_passe": "faux"}, JSON)[0], 401)
            self.assertEqual(self.requete("POST", "/api/connexion", {"id": "zoe", "mot_de_passe": "faux"}, JSON)[0], 401)

            def connecter(ident, mot):
                code, entetes, _ = self.requete("POST", "/api/connexion", {"id": ident, "mot_de_passe": mot}, JSON)
                self.assertEqual(code, 200)
                self.assertIn("HttpOnly", entetes["Set-Cookie"])
                self.assertIn("SameSite=Strict", entetes["Set-Cookie"])
                return {"Cookie": entetes["Set-Cookie"].split(";")[0]}
            ada, bob = connecter("ada", "un mot de passe"), connecter("bob", "autre mot de passe")
            # Chacun ses parties : ada a celles du serveur, bob les siennes, vides.
            ids = lambda qui: [c["id"] for c in json.loads(self.requete("GET", "/api/etat", entetes=qui)[2])["campagnes"]]
            self.assertIn(ID, ids(ada))
            self.assertEqual(ids(bob), [])
            self.assertEqual(self.requete("GET", f"/api/campagnes/{ID}", entetes=bob)[0], 404)
            self.assertTrue((dossier / "bob" / "donnees").is_dir())
            # Réglages : les secrets ne reviennent jamais à la page.
            r = json.loads(self.requete("PATCH", "/api/compte/reglages", {"ia_url": "https://ia.exemple.fr/v1", "ia_cle": "sk-secret"},
                                        {**JSON, **bob})[2])
            self.assertEqual(r["secrets_definis"], ["ia_cle"])
            self.assertNotIn("sk-secret", self.requete("GET", "/api/compte", entetes=bob)[2].decode())
            self.assertEqual(self.requete("PATCH", "/api/compte/reglages", {"inconnu": "x"}, {**JSON, **bob})[0], 400)
            # Une IA de compte vers le réseau privé est refusée.
            self.requete("PATCH", "/api/compte/reglages", {"ia_url": "https://127.0.0.1/v1"}, {**JSON, **bob})
            code, _, corps = self.requete("GET", "/api/ia/modeles", entetes=bob)
            self.assertEqual(code, 400, corps)
            # Le Nextcloud du serveur n'est pas pour bob.
            os.environ["HEMJI_NEXTCLOUD_URL"], os.environ["HEMJI_NEXTCLOUD_UTILISATEUR"] = "https://nc.exemple.fr", "ada"
            try:
                self.assertFalse(json.loads(self.requete("GET", "/api/nextcloud", entetes=bob)[2])["configure"])
                self.assertTrue(json.loads(self.requete("GET", "/api/nextcloud", entetes=ada)[2])["configure"])
            finally:
                del os.environ["HEMJI_NEXTCLOUD_URL"], os.environ["HEMJI_NEXTCLOUD_UTILISATEUR"]
            # Administration.
            self.assertEqual(self.requete("GET", "/api/comptes", entetes=bob)[0], 403)
            self.assertEqual(self.requete("POST", "/api/comptes", {"id": "eve", "mot_de_passe": "court"}, {**JSON, **ada})[0], 400)
            self.assertEqual(self.requete("POST", "/api/comptes", {"id": "eve", "mot_de_passe": "assez long !"}, {**JSON, **ada})[0], 200)
            self.assertEqual(len(json.loads(self.requete("GET", "/api/comptes", entetes=ada)[2])["comptes"]), 3)
            self.assertEqual(self.requete("DELETE", "/api/comptes/ada", {}, {**JSON, **ada})[0], 400)
            # Mot de passe changé : les autres sessions sont fermées, pas celle-ci.
            bob2 = connecter("bob", "autre mot de passe")
            self.assertEqual(self.requete("POST", "/api/compte/mot-de-passe", {"actuel": "faux", "nouveau": "nouveau mot de passe"},
                                          {**JSON, **bob})[0], 403)
            self.assertEqual(self.requete("POST", "/api/compte/mot-de-passe", {"actuel": "autre mot de passe", "nouveau": "nouveau mot de passe"},
                                          {**JSON, **bob})[0], 200)
            self.assertEqual(self.requete("GET", "/api/etat", entetes=bob)[0], 200)
            self.assertEqual(self.requete("GET", "/api/etat", entetes=bob2)[0], 401)
            # Supprimé : sa session ne vaut plus rien.
            self.assertEqual(self.requete("DELETE", "/api/comptes/bob", {}, {**JSON, **ada})[0], 200)
            self.assertEqual(self.requete("GET", "/api/etat", entetes=bob)[0], 401)
            # Déconnexion.
            self.assertEqual(self.requete("POST", "/api/deconnexion", {}, {**JSON, **ada})[0], 200)
            self.assertEqual(self.requete("GET", "/api/etat", entetes=ada)[0], 401)
            # Une autre page ne peut pas se connecter à la place du joueur.
            self.assertEqual(self.requete("POST", "/api/connexion", {"id": "ada", "mot_de_passe": "un mot de passe"},
                                          {**JSON, "Origin": "http://exemple.fr"})[0], 403)
            if os.name != "nt":  # Windows n'a pas ces droits
                self.assertEqual(oct((dossier / "comptes.json").stat().st_mode & 0o777), "0o600")
        finally:
            os.environ.pop("HEMJI_COMPTES", None)
            import shutil
            shutil.rmtree(dossier, ignore_errors=True)
        self.assertEqual(self.requete("GET", "/api/etat")[0], 200)

    def test_ia_personnelle(self):
        """HEMJI_IA_PERSONNELLE : chacun sa clé, celle du serveur ne part jamais ; les images restent à tous."""
        import comptes
        import meneur
        import shutil
        from http.server import BaseHTTPRequestHandler
        recues = []

        class IA(BaseHTTPRequestHandler):
            def do_GET(self):
                recues.append(self.headers.get("Authorization"))
                corps = b'{"data": [{"id": "m1"}, {"id": "m2"}]}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(corps)))
                self.end_headers()
                self.wfile.write(corps)

            def log_message(self, *_):
                pass
        ia = ThreadingHTTPServer(("127.0.0.1", 0), IA)
        threading.Thread(target=ia.serve_forever, daemon=True).start()
        dossier = Path(TMP.name) / "comptes-ia"
        env = {"HEMJI_COMPTES": str(dossier), "HEMJI_IA_PERSONNELLE": "1", "HEMJI_IA_CLE": "cle-du-serveur",
               "HEMJI_IA_URL": f"http://127.0.0.1:{ia.server_address[1]}/v1", "HEMJI_IA_MODELE": "m2"}
        os.environ.update(env)
        try:
            for nom, admin in (("ada", True), ("bob", False)):
                comptes.creer(nom, "un mot de passe", admin=admin, parties="serveur" if admin else "compte")
                comptes.utiliser(comptes._comptes()[nom])
                for appel in (meneur.modeles, lambda: meneur.discuter({"model": "m1", "messages": []})):
                    with self.assertRaises(meneur.Refus) as refus:
                        appel()
                    self.assertEqual(refus.exception.code, 503)
            self.assertEqual(recues, [])
            comptes.modifier_reglages(comptes._comptes()["bob"], {"ia_cle": "cle-de-bob"})
            comptes.utiliser(comptes._comptes()["bob"])
            self.assertEqual(meneur.modeles(), {"modeles": ["m1", "m2"], "defaut": "m2"})
            self.assertEqual(recues, ["Bearer cle-de-bob"])
            self.assertNotIn("cle-d", json.dumps(comptes.public(comptes._comptes()["bob"])))
        finally:
            comptes.utiliser(None)
            for cle in env:
                os.environ.pop(cle, None)
            ia.shutdown()
            ia.server_close()
            shutil.rmtree(dossier, ignore_errors=True)

    def test_consignes_sans_claude_code(self):
        """Les passages « claude-code » de hemji.md sont fermés, et le site n'en garde pas de trace (agent.js, sansEntete)."""
        import re
        texte = (RACINE / ".claude/agents/hemji.md").read_text(encoding="utf-8")
        reste = re.sub(r"<!-- claude-code -->.*?<!-- /claude-code -->", "", re.sub(r"^---\n.*?\n---\n", "", texte, flags=re.S), flags=re.S)
        for mot in ("claude-code", "/jouer", "curl", "page_livre", "127.0.0.1", "uvre l'image"):
            self.assertNotIn(mot, reste)

    def test_pannes_de_l_ia(self):
        """Une panne passagère se dit « à réessayer » ; une erreur de demande, non. La page web d'un relais n'est pas montrée."""
        import meneur
        from http.server import BaseHTTPRequestHandler
        cas = [(502, "<html>Bad gateway</html>", None), (429, '{"error": {"message": "Trop de demandes"}}', "7"),
               (400, '{"error": {"message": "Demande incorrecte"}}', None), (200, None, None)]

        class IA(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                code, corps, attente = cas[IA.n]
                self.send_response(code)
                if attente:
                    self.send_header("Retry-After", attente)
                self.send_header("Content-Length", str(len(corps or "") or 50))  # le dernier est coupé en route
                self.end_headers()
                self.wfile.write((corps or "{").encode())

            def log_message(self, *_):
                pass
        ia = ThreadingHTTPServer(("127.0.0.1", 0), IA)
        threading.Thread(target=ia.serve_forever, daemon=True).start()
        vrai, meneur._config = meneur._config, lambda: (f"http://127.0.0.1:{ia.server_address[1]}", "", [])
        vus = []
        try:
            for IA.n in range(len(cas)):
                with self.assertRaises(meneur.Refus) as refus:
                    meneur.discuter({"model": "m", "messages": []})
                vus.append((str(refus.exception), refus.exception.details))
            ia.shutdown()
            ia.server_close()
            with self.assertRaises(meneur.Refus) as refus:
                meneur.discuter({"model": "m", "messages": []})
            self.assertTrue(refus.exception.details["reessayer"])
        finally:
            meneur._config = vrai
        self.assertEqual([d["reessayer"] for _, d in vus], [True, True, False, True])
        self.assertEqual(vus[1][1]["attente"], 7)
        self.assertNotIn("<html>", vus[0][0])

    def test_reflexion_du_modele(self):
        """« reflexion » : false ne coupe la réflexion que chez DeepSeek, et n'est jamais transmis tel quel."""
        import meneur
        envois, vrais = [], (meneur._api, meneur._config)
        meneur._api = lambda _m, _c, corps=None, **_: envois.append(corps)
        meneur._config = lambda: ("", "", [])
        try:
            for modele, reflexion in (("x/DeepSeek-v4", False), ("x/deepseek-v4", True), ("claude-haiku", False)):
                meneur.discuter({"model": modele, "messages": [], "reflexion": reflexion})
        finally:
            meneur._api, meneur._config = vrais
        self.assertEqual([e.get("thinking") for e in envois], [{"type": "disabled"}, None, None])
        self.assertFalse(any("reflexion" in e for e in envois))

    def test_acces_directs(self):
        """Hébergé : ni par un autre nom que le sien, ni gros envois sans session, ni essais simultanés."""
        import comptes
        import shutil
        from concurrent.futures import ThreadPoolExecutor
        dossier = Path(TMP.name) / "comptes-acces"
        os.environ["HEMJI_COMPTES"] = str(dossier)
        os.environ["HEMJI_DOMAINE"] = "jdr.exemple.fr"
        comptes._echecs.clear()
        bon = {"id": "ada", "mot_de_passe": "un mot de passe"}
        try:
            comptes.creer("ada", bon["mot_de_passe"], admin=True)
            site = {"Host": "jdr.exemple.fr"}
            self.assertEqual(self.requete("GET", "/", entetes=site)[0], 200)
            self.assertEqual(self.requete("GET", "/logo.svg")[0], 200)  # contrôle de santé, depuis la machine
            for autre in ("192.0.2.4", "autre.exemple.fr", "jdr.exemple.fr.mal.fr", ""):
                self.assertEqual(self.requete("GET", "/", entetes={"Host": autre})[0], 403, autre)
                self.assertEqual(self.requete("POST", "/api/connexion", bon, {**JSON, "Host": autre})[0], 403, autre)
            # Refusé sur la taille annoncée, sans attendre ni lire le corps.
            enorme = {**JSON, **site, "Content-Length": "60000000"}
            self.assertEqual(self.requete("POST", "/api/espace", entetes=enorme, brut=b"{}")[0], 401)
            self.assertEqual(self.requete("POST", "/api/connexion", entetes=enorme, brut=b"{}")[0], 413)
            # Une connexion réussie ne compte pas comme un échec.
            for _ in range(comptes.ESSAIS[0] + 1):
                self.assertEqual(self.requete("POST", "/api/connexion", bon, {**JSON, **site})[0], 200)
            self.assertEqual(comptes._echecs, {})
            with ThreadPoolExecutor(8) as groupe:  # même simultanées
                list(groupe.map(lambda _: self.requete("POST", "/api/connexion", bon, {**JSON, **site}), range(8)))
            self.assertEqual(comptes._echecs, {})
            faux = {**bon, "mot_de_passe": "faux"}
            with ThreadPoolExecutor(20) as groupe:
                codes = list(groupe.map(lambda _: self.requete("POST", "/api/connexion", faux, {**JSON, **site})[0], range(20)))
            self.assertEqual((codes.count(401), codes.count(429)), (comptes.ESSAIS[0], 20 - comptes.ESSAIS[0]))
            self.assertEqual(self.requete("POST", "/api/connexion", bon, {**JSON, **site})[0], 429)
        finally:
            comptes._echecs.clear()
            os.environ.pop("HEMJI_COMPTES", None)
            os.environ.pop("HEMJI_DOMAINE", None)
            shutil.rmtree(dossier, ignore_errors=True)

    def test_redirection_refusee(self):
        """Une IA qui redirige n'emmène pas le serveur, ni sa clé, vers une autre adresse."""
        import meneur
        from http.server import BaseHTTPRequestHandler
        atteints = []

        class Redirige(BaseHTTPRequestHandler):
            def do_GET(self):
                atteints.append(self.path)
                self.send_response(302)
                self.send_header("Location", "/interne")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_):
                pass
        ia = ThreadingHTTPServer(("127.0.0.1", 0), Redirige)
        threading.Thread(target=ia.serve_forever, daemon=True).start()
        os.environ["HEMJI_IA_URL"] = f"http://127.0.0.1:{ia.server_address[1]}/v1"
        try:
            with self.assertRaises(meneur.Refus) as refus:
                meneur.modeles()
            self.assertEqual(refus.exception.code, 502)
            self.assertEqual(atteints, ["/v1/models"])
        finally:
            del os.environ["HEMJI_IA_URL"]
            ia.shutdown()
            ia.server_close()

    def test_suppression_campagne(self):
        import meneur
        ident = "a-jeter"
        ecrire_json(commun.DONNEES / JEU / ident / "campagne.json", {"titre": "À jeter", "jeu": "site-essai"})
        ecrire_json(commun.SECRETS / JEU / ident / "pnj/x.json", {"nom": "X"})
        chemin = f"/api/campagnes/{ident}"
        self.assertEqual(self.requete("DELETE", chemin, {}, JSON)[0], 400)
        self.assertEqual(self.requete("DELETE", chemin, {"confirmation": "a-jeter"}, JSON)[0], 400)
        self.assertTrue((commun.DONNEES / JEU / ident).is_dir())
        code, _, corps = self.requete("DELETE", chemin, {"confirmation": "À jeter "}, JSON)
        self.assertEqual(code, 200, corps)
        nom = json.loads(corps)["corbeille"].split("/")[-1]
        self.assertFalse((commun.DONNEES / JEU / ident).exists())
        self.assertTrue((commun.DONNEES / ".corbeille" / nom / "campagne.json").is_file())
        self.assertTrue((commun.SECRETS / ".corbeille" / nom / "pnj/x.json").is_file())
        self.assertNotIn(ident, [c["id"] for c in json.loads(self.requete("GET", "/api/etat")[2])["campagnes"]])
        self.assertFalse([e for e in meneur.instantane()["entries"] if ".corbeille" in e["path"]])
        # Depuis le navigateur : effacer une campagne n'est permis que si elle part à la corbeille.
        ecrire_json(commun.DONNEES / JEU / ident / "campagne.json", {"titre": "À jeter", "jeu": "site-essai"})
        r = meneur.appliquer({"removed": [f"/home/user/donnees/{JEU}/{ident}"], "upserts": []})
        self.assertEqual(r["ignores"], 1)
        self.assertTrue((commun.DONNEES / JEU / ident).is_dir())
        r = meneur.appliquer({"removed": [f"/home/user/donnees/{JEU}/{ident}"], "upserts": [
            {"path": f"/home/user/donnees/.corbeille/{ident}-20261229-120000/campagne.json", "data": "e30="}]})
        self.assertEqual(r["ignores"], 0)
        self.assertFalse((commun.DONNEES / JEU / ident).exists())

    def test_meneur_base_et_ia(self):
        import io
        import tarfile
        import meneur
        code, entetes, corps = self.requete("GET", "/api/espace/base.tar.gz")
        noms = tarfile.open(fileobj=io.BytesIO(corps)).getnames()
        self.assertIn("outils/commun.py", noms)
        self.assertIn("site/meneur.md", noms)
        self.assertIn("site/subagent.md", noms)
        self.assertNotIn("outils/test_site.py", noms)
        self.assertFalse([n for n in noms if n.endswith(".pdf") or "__pycache__" in n])
        self.assertIn("wasm-unsafe-eval", entetes["Content-Security-Policy"])
        os.environ.pop("HEMJI_IA_URL", None)
        self.assertEqual(self.requete("GET", "/api/ia/modeles")[0], 503)
        self.assertEqual({c["name"] for c in meneur.liste_commandes()}, {"image", "wiki"})
        r = meneur.lancer_commande("wiki", {"args": ["--jeu", "../x"]})
        self.assertEqual(r["exit_code"], 1)

    def test_jeux_disponibles(self):
        jeu = commun.JEUX / "site-essai"
        self.assertTrue(all("theme" in c for c in json.loads(self.requete("GET", "/api/etat")[2])["campagnes"]))
        ecrire_json(jeu / "pretires/ada/personnage.json", {"nom": "Ada", "description": "Une voleuse.", "portrait": "pj.jpg",
                                                          "age": 30, "histoire": "Née un lundi."})
        (jeu / "pretires/ada/portraits").mkdir(parents=True, exist_ok=True)
        (jeu / "pretires/ada/portraits/pj.jpg").write_bytes(b"\xff\xd8ada")
        jeux = {j["id"]: j for j in json.loads(self.requete("GET", "/api/jeux")[2])["jeux"]}
        self.assertEqual(jeux["site-essai"]["pretires"],
                         [{"id": "ada", "nom": "Ada", "description": "Une voleuse.", "identite": "", "histoire": "Née un lundi.",
                           "portrait": "/jeux/site-essai/pretires/ada/portrait"}])
        self.assertEqual(serveur.presentation({"fiche": {"identite": ["{metier}", "{age} ans", "niveau {n.x}"]}},
                                              {"age": 30, "n": {"x": 0}}), "30 ans, niveau 0")
        self.assertEqual(self.requete("GET", "/jeux/site-essai/pretires/ada/portrait")[2], b"\xff\xd8ada")
        for chemin in ("/jeux/site-essai/pretires/..%2F..%2Fx/portrait", "/jeux/site-essai/pretires/bob/portrait"):
            self.assertEqual(self.requete("GET", chemin)[0], 404, chemin)

    def test_api_en_ligne_de_commande(self):
        import subprocess
        serveur_py = str(RACINE / "site/serveur.py")
        r = subprocess.run([sys.executable, serveur_py, "--api", "GET", "/api/etat"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(ID, [c["id"] for c in json.loads(r.stdout)["campagnes"]])
        r = subprocess.run([sys.executable, serveur_py, "--api", "PATCH", f"/api/campagnes/{ID}/scenarios/s1"],
                           input='{"scene": "Au phare."}', capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(lire_json(commun.DONNEES / JEU / ID / "scenarios/s1/scenario.json")["scene"], "Au phare.")
        r = subprocess.run([sys.executable, serveur_py, "--api", "PATCH", f"/api/campagnes/{ID}/scenarios/s1"],
                           input='{"inconnu": 1}', capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("HTTP 400", r.stderr)


if __name__ == "__main__":
    unittest.main()
