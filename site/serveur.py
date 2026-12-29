#!/usr/bin/env python3
"""Site de suivi des campagnes : python3 site/serveur.py [--port 8765]

Accessible seulement depuis cette machine. Ne lit et n'écrit que donnees/, jamais secrets/.

API (JSON, en-tête Content-Type: application/json obligatoire pour écrire).
C = identifiant de campagne ou « active », S = scénario ou « actif », QUI = pj ou un PNJ rencontré.
  GET   /api/etat                                campagnes et scénarios
  GET   /api/campagnes/C                         tout ce que le joueur connaît de la campagne
  PATCH /api/campagnes/C                         titre, resume, cadre {ton, eviter[]}
  PATCH /api/campagnes/C/scenarios/S             titre, lieu, chapitre, scene, presents, objectifs, resume, precedemment
  PUT   /api/campagnes/C/documents/ID           {titre, texte, type, provenance} : document trouvé par le PJ
  POST  /api/campagnes/C/scenarios/S/journal     {"texte": "..."}
  PATCH /api/campagnes/C/fiches/QUI              fusionne des champs (null efface, une liste est remplacée)
  PUT   /api/campagnes/C/fiches/QUI              crée ou remplace la fiche entière
  POST  /api/campagnes/C/fiches/QUI/ajuster      {"jauge": -3, ...} selon les jauges du jeu
  GET   /api/campagnes/C/notes                   notes du joueur
  PUT   /api/campagnes/C/notes                   {"texte": "...", "version": "..."} (page « Mes notes »)
Créer ou clore une campagne ou un scénario : outils/partie.py. Combats, temps, lieux : combat.py, temps.py, lieu.py.
"""
import argparse
import hashlib
import json
import re
import sys
import threading
from datetime import datetime
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE = Path(__file__).resolve().parent
sys.path.insert(0, str(SITE.parent / "outils"))
from commun import (Campagne, Erreur, Jeu, ecrire_json, ecrire_texte, id_active, lire_json,  # noqa: E402
                    liste_campagnes, verifier_id)
from fiche import ajuster, controler, marquer_scenario, noter, valeurs  # noqa: E402
import temps  # noqa: E402

FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/des.js": ("des.js", "text/javascript; charset=utf-8")}
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
          ".svg": "image/svg+xml"}
PORTRAIT = re.compile(r"/campagnes/([a-z0-9-]+)/(portraits|lieux)/([a-z0-9-]+\.(?:jpg|jpeg|png|webp|svg))")
CARTE = re.compile(r"/jeux/([a-z0-9-]+)/carte")
CACHES = ("portrait_description", "image_description", "carte_description", "secret", "secrets")
JETS_AFFICHES = 40
TAILLE_MAX = 1_000_000
CHAMPS_CAMPAGNE = {"titre", "resume", "cadre"}
CHAMPS_SCENARIO = {"titre", "lieu", "chapitre", "scene", "presents", "objectifs", "resume", "precedemment"}
CHAMPS_DOCUMENT = {"titre", "texte", "type", "provenance"}
# Ce que la page doit savoir du jeu ; le reste du manifeste ne sert qu'aux outils.
CHAMPS_JEU = ("nom", "theme", "jauge_astre", "jauges", "noms", "fiche")
VERROU = threading.Lock()


class Refus(Exception):
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code, self.corps = code, {"erreur": message, **details}


def fusionner(cible, ajout):
    """Fusion JSON (RFC 7396) : objets fusionnés, null efface, le reste est remplacé."""
    if not isinstance(ajout, dict):
        return ajout
    sortie = dict(cible) if isinstance(cible, dict) else {}
    for k, v in ajout.items():
        if v is None:
            sortie.pop(k, None)
        else:
            sortie[k] = fusionner(sortie.get(k), v)
    return sortie


# ---------- Écriture ----------
def lire_notes(c):
    chemin = c.donnees / "notes.md"
    texte = chemin.read_text(encoding="utf-8") if chemin.exists() else ""
    return {"texte": texte, "version": hashlib.sha256(texte.encode()).hexdigest()[:16]}


def ecrire_notes(c, corps):
    texte = corps.get("texte")
    if not isinstance(texte, str):
        raise Refus(400, "Champ « texte » attendu.")
    actuelles = lire_notes(c)
    # Deux onglets ouverts : ne jamais écraser des notes que celui-ci n'a pas vues.
    if corps.get("version") != actuelles["version"]:
        raise Refus(409, "Les notes ont changé ailleurs.", **actuelles)
    ecrire_texte(c.donnees / "notes.md", texte)
    return lire_notes(c)


def refuser_inconnus(corps, permis):
    inconnus = set(corps) - permis
    if inconnus:
        raise Refus(400, f"Champs inconnus : {', '.join(sorted(inconnus))}. Permis : {', '.join(sorted(permis))}.")
    if "titre" in corps and not (isinstance(corps["titre"], str) and corps["titre"].strip()):
        raise Refus(400, "Le titre ne peut pas être vide.")


def ecrire_campagne(c, corps):
    refuser_inconnus(corps, CHAMPS_CAMPAGNE)
    d = fusionner(c.lire(), corps)
    cadre = d.get("cadre", {})
    if not isinstance(cadre, dict) or not isinstance(cadre.get("eviter", []), list):
        raise Refus(400, "Attendu : cadre {ton, eviter: [\"…\"]}.")
    ecrire_json(c.fichier, d)
    return {"ok": True}


def ecrire_scenario(c, ident, corps):
    refuser_inconnus(corps, CHAMPS_SCENARIO)
    fichier = c.scenario(ident) / "scenario.json"
    s = fusionner(lire_json(fichier), corps)
    if "lieu" in corps:
        s.pop("lieu_id", None)   # lieu écrit à la main : l'illustration ne correspond plus
    objectifs = s.get("objectifs", [])
    presents = s.get("presents", [])
    if not isinstance(presents, list) or not all(isinstance(x, str) for x in presents):
        raise Refus(400, "Attendu : presents [\"identifiant\", …], les PNJ dans la scène.")
    for qui in corps.get("presents") or []:
        # Un PNJ encore secret ne doit pas apparaître, même par son identifiant.
        if not c.fiche_connue(qui).is_file():
            raise Refus(400, f"PNJ inconnu du joueur : {qui}. Le révéler d'abord (fiche.py reveler).")
    if not isinstance(s.get("chapitre", {}), dict) or not isinstance(objectifs, list) \
            or not all(isinstance(o, dict) and o.get("texte") for o in objectifs):
        raise Refus(400, "Attendu : chapitre {numero, titre} et objectifs [{texte, etat}].")
    ecrire_json(fichier, s)
    return {"ok": True}


def ecrire_journal(c, ident, corps):
    texte = corps.get("texte")
    if not isinstance(texte, str) or not texte.strip():
        raise Refus(400, "Champ « texte » attendu.")
    noter(c, c.scenario(ident), texte.strip())
    return {"ok": True}


def ecrire_document(c, ident, corps):
    refuser_inconnus(corps, CHAMPS_DOCUMENT)
    for champ in ("titre", "texte"):
        if not isinstance(corps.get(champ), str) or not corps[champ].strip():
            raise Refus(400, f"Champ « {champ} » attendu.")
    if any(not isinstance(corps.get(k, ""), str) for k in ("type", "provenance")):
        raise Refus(400, "« type » et « provenance » sont des textes.")
    chemin = c.donnees / "documents" / f"{verifier_id(ident)}.json"
    ancien = lire_json(chemin) or {}
    # Trouvé une fois pour toutes : une correction garde le scénario et le moment d'origine.
    origine = {k: ancien[k] for k in ("scenario", "date", "moment") if k in ancien} or {
        "scenario": c.lire().get("scenario"), "date": datetime.now().isoformat(timespec="seconds"),
        "moment": (temps.presenter(c) or {}).get("texte")}
    ecrire_json(chemin, {**corps, **origine})
    return {"ok": True}


def ecrire_fiche(methode, c, qui, corps):
    # fiche_connue ne regarde jamais dans secrets/, contrairement à charger_fiche.
    chemin = c.fiche_connue(qui)
    f = lire_json(chemin)
    if f is None and methode != "PUT":
        raise Refus(404, f"Aucune fiche « {qui} » connue du joueur.")
    if methode == "POST":
        if not corps:
            raise Refus(400, "Indiquer au moins une jauge.")
        for cle, delta in corps.items():
            ajuster(c.jeu, f, cle, delta)
    elif methode == "PATCH":
        f = fusionner(f, corps)
    else:
        nouvelle = f is None
        f = {**corps, "portrait": corps.get("portrait") or (f or {}).get("portrait")}
        if nouvelle and qui != "pj":
            marquer_scenario(c, f)
    if {"secret", "secrets"} & set(f):
        raise Refus(400, "Aucun secret dans une fiche visible du joueur.")
    if not isinstance(f.get("nom"), str) or not f["nom"].strip():
        raise Refus(400, "La fiche doit avoir un nom.")
    try:
        avertissements = controler(c.jeu, qui, f, c.donnees)
        jauges = valeurs(c.jeu, f)
    except (AttributeError, TypeError, KeyError):
        raise Refus(400, "Structure de fiche incorrecte : suivre un modèle de pretires/.")
    ecrire_json(chemin, f)
    return {"ok": True, "jauges": jauges, "avertissements": avertissements}


C = r"/api/campagnes/([^/]+)"
ROUTES = [
    ("PATCH", C, ecrire_campagne),
    ("PUT", C + "/notes", ecrire_notes),
    ("PATCH", C + "/scenarios/([^/]+)", ecrire_scenario),
    ("POST", C + "/scenarios/([^/]+)/journal", ecrire_journal),
    ("PUT", C + "/documents/([^/]+)", ecrire_document),
    ("PATCH", C + "/fiches/([^/]+)", partial(ecrire_fiche, "PATCH")),
    ("PUT", C + "/fiches/([^/]+)", partial(ecrire_fiche, "PUT")),
    ("POST", C + "/fiches/([^/]+)/ajuster", partial(ecrire_fiche, "POST")),
]


# ---------- Lecture ----------
def adresse_image(c, dossier, nom):
    image = c.donnees / dossier / (nom or "-")
    # La date dans l'adresse force le navigateur à recharger un portrait refait.
    return f"/campagnes/{c.id}/{dossier}/{image.name}?v={image.stat().st_mtime_ns}" if image.is_file() else None


def presenter(c, f):
    return {**{k: v for k, v in f.items() if k not in CACHES}, "portrait": adresse_image(c, "portraits", f.get("portrait")),
            "presentation": c.jeu.appeler("presentation", f, defaut={})}


def lire_jets(dossier):
    chemin = dossier / "jets.jsonl"
    if not chemin.exists():
        return []
    sortie = []
    lignes = chemin.read_text(encoding="utf-8").splitlines()
    for n, ligne in list(enumerate(lignes, 1))[-JETS_AFFICHES:]:
        try:
            j = json.loads(ligne)
        except ValueError:
            continue
        # Oppositions enregistrées avant que l'animation ne porte le gagnant.
        gagnant = (j.get("resultat") or {}).get("gagnant")
        if j.get("animation") and gagnant:
            j["animation"].setdefault("gagnant", gagnant)
        sortie.append({"n": n, **{k: j.get(k) for k in ("date", "qui", "raison", "texte", "animation")}})
    return sortie[::-1]


def etat():
    campagnes, erreurs = [], []
    for ident in liste_campagnes():
        try:
            c = Campagne(ident)
            d, pj = c.lire(), lire_json(c.fiche_connue("pj"))
            campagnes.append({
                "id": ident, "titre": d["titre"], "resume": d.get("resume"), "jeu": c.jeu.manifeste["nom"],
                "scenarios": [{"id": x.name, **{k: s.get(k) for k in ("titre", "numero", "etat")}} for s, x in c.scenarios()],
                "personnage": pj and {"nom": pj.get("nom"), "portrait": adresse_image(c, "portraits", pj.get("portrait"))}})
        except Exception as e:  # une campagne abîmée ne doit pas cacher les autres
            erreurs.append(f"{ident} : {e}")
    return {"active": id_active(), "campagnes": campagnes, "erreurs": erreurs}


def etat_campagne(c):
    erreurs = []

    def fiche(chemin):
        """Un fichier abîmé ne doit pas empêcher d'afficher les autres."""
        try:
            f = lire_json(chemin)
            return f and presenter(c, f)
        except Exception as e:
            erreurs.append(f"{chemin.name} : {e}")

    def lieu(chemin):
        d = lire_json(chemin)
        return {**{k: v for k, v in d.items() if k not in CACHES}, "id": chemin.stem,
                "image": adresse_image(c, "lieux", d.get("image")), "carte": adresse_image(c, "lieux", d.get("carte")),
                "plan": lire_json(chemin.with_suffix(".plan.json"))}

    d, manifeste = c.lire(), c.jeu.manifeste
    scenarios = [{**s, "id": x.name, "jets": lire_jets(x), "combat": lire_json(x / "combat.json"),
                  "chroniques": [{"id": m.stem, "texte": m.read_text(encoding="utf-8")}
                                 for m in sorted((x / "chroniques").glob("chapitre-*.md"))]}
                 for s, x in c.scenarios()]
    pnj = [{**f, "id": x.stem} for x in sorted((c.donnees / "pnj").glob("*.json")) if (f := fiche(x))]
    carte = manifeste.get("carte")
    return {"id": c.id, "titre": d["titre"], "resume": d.get("resume"), "scenario": d.get("scenario"),
            "jeu": {**{k: manifeste.get(k) for k in CHAMPS_JEU},
                    "carte": carte and {"titre": carte.get("titre", "Carte"), "adresse": f"/jeux/{c.jeu.id}/carte"}},
            "personnage": fiche(c.fiche_connue("pj")), "pnj": pnj, "scenarios": scenarios, "temps": temps.presenter(c),
            "documents": [{**{k: v for k, v in lire_json(x).items() if k not in CACHES}, "id": x.stem}
                          for x in sorted((c.donnees / "documents").glob("*.json"))],
            "lieux": [lieu(x) for x in sorted((c.donnees / "lieux").glob("*.json")) if not x.name.endswith(".plan.json")],
            "erreurs": erreurs}


class Requete(BaseHTTPRequestHandler):
    def hote_local(self):
        """Refuse les pages d'autres sites qui viseraient ce serveur par un faux nom de domaine."""
        hote = self.headers.get("Host") or ""
        origine = self.headers.get("Origin")
        return (hote.rsplit(":", 1)[0] in ("127.0.0.1", "localhost")
                and origine in (None, f"http://{hote}"))

    def json(self, code, valeur):
        self.envoyer(code, "application/json; charset=utf-8", json.dumps(valeur, ensure_ascii=False).encode())

    def ecrire(self):
        try:
            if not self.hote_local():
                raise Refus(403, "Accès refusé.")
            # Ce type oblige un navigateur à demander l'accord du serveur, qui ne le donne pas aux autres sites.
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                raise Refus(415, "En-tête Content-Type: application/json attendu.")
            taille = self.headers.get("Content-Length") or ""
            if not taille.isdigit() or int(taille) > TAILLE_MAX:
                raise Refus(413, "Contenu absent ou trop volumineux.")
            try:
                corps = json.loads(self.rfile.read(int(taille)))
            except ValueError:
                raise Refus(400, "JSON incorrect.")
            if not isinstance(corps, dict):
                raise Refus(400, "Objet JSON attendu.")
            chemin = unquote(urlsplit(self.path).path)
            for methode, motif, fonction in ROUTES:
                m = re.fullmatch(motif, chemin)
                if m and methode == self.command:
                    with VERROU:
                        campagne, *suite = m.groups()
                        return self.json(200, fonction(Campagne(campagne), *suite, corps))
            raise Refus(404, "Adresse ou méthode inconnue. Voir l'en-tête de site/serveur.py.")
        except Refus as e:
            self.close_connection = True
            self.json(e.code, e.corps)
        except Erreur as e:
            self.json(400, {"erreur": str(e)})
        except (OSError, ValueError) as e:
            self.json(500, {"erreur": f"Écriture impossible : {e}"})

    do_POST = do_PUT = do_PATCH = ecrire

    def do_GET(self):
        if not self.hote_local():
            return self.envoyer(403, "text/plain; charset=utf-8", "Accès refusé".encode())
        chemin = unquote(urlsplit(self.path).path)
        try:
            if chemin == "/api/etat":
                return self.json(200, etat())
            m = re.fullmatch(C + "(/notes)?", chemin)
            if m:
                return self.json(200, (lire_notes if m[2] else etat_campagne)(Campagne(m[1])))
            if chemin in FICHIERS:
                nom, mime = FICHIERS[chemin]
                return self.envoyer(200, mime, (SITE / nom).read_bytes())
            m = PORTRAIT.fullmatch(chemin)
            image = Campagne(m[1]).donnees / m[2] / m[3] if m else None
            m = CARTE.fullmatch(chemin)
            if m and Jeu(m[1]).manifeste.get("carte"):
                image = Jeu(m[1]).dossier / Jeu(m[1]).manifeste["carte"]["fichier"]
            if image and image.is_file() and image.suffix in IMAGES:
                return self.envoyer(200, IMAGES[image.suffix], image.read_bytes())
        except Erreur as e:
            return self.json(404, {"erreur": str(e)})
        except (OSError, ValueError, KeyError) as e:
            return self.json(500, {"erreur": f"Lecture impossible : {e}"})
        self.envoyer(404, "text/plain; charset=utf-8", "Page introuvable".encode())

    def envoyer(self, code, mime, corps):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8765)
    port = p.parse_args().port
    try:
        serveur = ThreadingHTTPServer(("127.0.0.1", port), Requete)
    except OSError as e:
        raise SystemExit(f"Port {port} indisponible ({e.strerror}). Essayer --port {port + 1}.")
    print(f"Site des campagnes : http://127.0.0.1:{port}  (Ctrl+C pour arrêter)", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
