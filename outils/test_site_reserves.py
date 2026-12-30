"""Jeux réservés : invisibles, par toutes les adresses du site, aux comptes qui n'y ont pas droit."""
import gzip
import io
import json
import os
import shutil
import tarfile
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

import test_site
from test_site import commun, ecrire_json, serveur

LIBRE, RESERVE = "jeu-libre", "jeu-reserve"
MOT = "un mot de passe"


class JeuxReserves(unittest.TestCase):
    requete = test_site.Site.requete

    @classmethod
    def setUpClass(cls):
        for jeu in (LIBRE, RESERVE):
            d = commun.JEUX / jeu
            ecrire_json(d / "jeu.json", {"nom": jeu, "carte": {"fichier": "carte.jpg"},
                                         **({"reserve": True} if jeu == RESERVE else {})})
            ecrire_json(d / "pretires/eva/personnage.json", {"nom": "Eva", "portrait": "pj.jpg"})
            (d / "pretires/eva/portraits").mkdir(parents=True, exist_ok=True)
            (d / "pretires/eva/portraits/pj.jpg").write_bytes(b"portrait")
            (d / "carte.jpg").write_bytes(b"carte")
            (d / "livres/base").mkdir(parents=True, exist_ok=True)
            (d / "livres/base/001.md").write_text(f"texte de {jeu}", encoding="utf-8")
            (d / "wiki.py").write_text("print('wiki')", encoding="utf-8")
        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), serveur.Requete)
        cls.port = cls.serveur.server_address[1]
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()
        for jeu in (LIBRE, RESERVE):
            shutil.rmtree(commun.JEUX / jeu)

    def vu(self, entetes):
        """Les jeux visibles par chaque adresse, et les fichiers reçus par le navigateur."""
        _c, _e, corps = self.requete("GET", "/api/jeux", entetes=entetes)
        liste = {j["id"] for j in json.loads(corps).get("jeux", [])}
        code, _e, corps = self.requete("GET", "/api/espace/base.tar.gz", entetes=entetes)
        noms = tarfile.open(fileobj=io.BytesIO(gzip.decompress(corps))).getnames() if code == 200 else []
        images = {j for j in (LIBRE, RESERVE) for a in ("carte", "pretires/eva/portrait")
                  if self.requete("GET", f"/jeux/{j}/{a}", entetes=entetes)[0] == 200}
        return liste, {n.split("/")[1] for n in noms if n.startswith("jeux/")}, images

    def test_sans_compte_tout_est_ouvert(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, HEMJI_COMPTES=t):
            for vus in self.vu({}):
                self.assertLessEqual({LIBRE, RESERVE}, vus)

    def test_seulement_les_comptes_choisis(self):
        import comptes
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, HEMJI_COMPTES=t):
            cookies = {}
            for nom in ("ada", "bob"):
                comptes.creer(nom, MOT, admin=nom == "bob")
                jeton, _ = comptes.connexion({"id": nom, "mot_de_passe": MOT}, "192.0.2.1")
                cookies[nom] = {"Cookie": f"{comptes.COOKIE}={jeton}"}
            comptes.regler_jeux("ada", {RESERVE: True})
            for _ in range(2):  # chacun son archive, même après celle de l'autre
                for vus in self.vu(cookies["ada"]):
                    self.assertLessEqual({LIBRE, RESERVE}, vus)
                for vus in self.vu(cookies["bob"]):  # administrateur, mais pas choisi
                    self.assertIn(LIBRE, vus)
                    self.assertNotIn(RESERVE, vus)
            _l, _f, images = self.vu({})  # sans connexion
            self.assertEqual(images, {LIBRE})
            # Une campagne fabriquée pour ce jeu, ou une commande du meneur, n'en montrent rien.
            ecrire_json(comptes.dossiers_parties(comptes._comptes()["bob"])[0] / RESERVE / "ruse/campagne.json",
                        {"titre": "Ruse", "jeu": RESERVE})
            code, _e, corps = self.requete("GET", "/api/campagnes/ruse", entetes=cookies["bob"])
            self.assertEqual(code, 404)
            self.assertIn("Jeu inconnu", corps.decode())
            self.assertEqual(self.requete("GET", "/api/etat", entetes=cookies["bob"])[0], 200)
            wiki = {}
            for nom in cookies:
                _c, _e, corps = self.requete("POST", "/api/commandes/wiki", {"args": ["--jeu", RESERVE, "x"]},
                                             {**cookies[nom], "Content-Type": "application/json"})
                wiki[nom] = json.loads(corps)["exit_code"]
            self.assertEqual(wiki, {"ada": 0, "bob": 1})
            comptes.regler_jeux("ada", {RESERVE: False})
            for vus in self.vu(cookies["ada"]):
                self.assertNotIn(RESERVE, vus)
            with self.assertRaises(comptes.Refus):
                comptes.regler_jeux("ada", {"jeu-absent": True})

    def test_reglage_par_un_administrateur(self):
        import comptes
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, HEMJI_COMPTES=t):
            entetes = {}
            for nom in ("ada", "bob"):
                comptes.creer(nom, MOT, admin=nom == "bob")
                jeton, _ = comptes.connexion({"id": nom, "mot_de_passe": MOT}, "192.0.2.1")
                entetes[nom] = {"Cookie": f"{comptes.COOKIE}={jeton}", "Content-Type": "application/json"}

            def regler(qui, jeux):
                return self.requete("PATCH", "/api/comptes/ada", {"jeux": jeux}, entetes[qui])[0]

            # L'administrateur voit au catalogue même le jeu réservé qui lui est fermé.
            corps = json.loads(self.requete("GET", "/api/comptes", entetes=entetes["bob"])[2])
            self.assertIn({"id": RESERVE, "nom": RESERVE, "reserve": True}, corps["jeux"])
            self.assertEqual(regler("ada", {RESERVE: True}), 403)
            for faux in ({"jeu-absent": True}, {"../x": False}, {RESERVE: "oui"}, None, [RESERVE]):
                self.assertEqual(regler("bob", faux), 400)
            ecrire_json(comptes.dossiers_parties(comptes._comptes()["ada"])[0] / LIBRE / "foire/campagne.json",
                        {"titre": "Foire", "jeu": LIBRE})

            def campagnes():
                etat = json.loads(self.requete("GET", "/api/etat", entetes=entetes["ada"])[2])
                self.assertEqual(etat["erreurs"], [])
                return [c["id"] for c in etat["campagnes"]]

            self.assertEqual(campagnes(), ["foire"])
            self.assertEqual(regler("bob", {RESERVE: True, LIBRE: False}), 200)
            for vus in self.vu(entetes["ada"]):
                self.assertIn(RESERVE, vus)
                self.assertNotIn(LIBRE, vus)
            self.assertEqual(campagnes(), [])
            for vus in self.vu(entetes["bob"]):
                self.assertIn(LIBRE, vus)
            self.assertEqual(regler("bob", {RESERVE: False, LIBRE: True}), 200)
            for vus in self.vu(entetes["ada"]):
                self.assertIn(LIBRE, vus)
                self.assertNotIn(RESERVE, vus)
            self.assertEqual(campagnes(), ["foire"])


if __name__ == "__main__":
    unittest.main()
