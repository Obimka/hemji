"""Stockage « Nextcloud » du meneur intégré au site : la partie vit dans un dossier Nextcloud, par WebDAV.

Le navigateur ne parle pas à Nextcloud (CORS, et le mot de passe resterait dans la page) : le serveur relaie.
  GET  /api/nextcloud            {configure, dossier}
  GET  /api/nextcloud/espace     donnees/ et secrets/ du dossier, en instantané hardness (comme /api/espace)
  POST /api/nextcloud/espace     les changements du navigateur, recopiés dans le dossier

Dans ce mode, la page lit la partie dans le navigateur, comme en mode local : le serveur ne garde rien.
Le dossier contient donnees/ et secrets/ : qui l'ouvre dans Nextcloud voit les secrets du MJ.

Configuration, par l'environnement :
  HEMJI_NEXTCLOUD_URL           adresse de Nextcloud (ex. https://cloud.exemple.fr), ou directement celle
                                d'un dossier WebDAV (…/remote.php/dav/files/UTILISATEUR/DOSSIER)
  HEMJI_NEXTCLOUD_UTILISATEUR   identifiant
  HEMJI_NEXTCLOUD_MOT_DE_PASSE  mot de passe d'application (Paramètres > Sécurité dans Nextcloud)
  HEMJI_NEXTCLOUD_DOSSIER       dossier de la partie (défaut : Hemji)
"""
import base64
import os
import threading
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath
from urllib.parse import quote, unquote, urlsplit

from meneur import ACCUEIL, RACINES, Refus, effacable, rangees, vers_corbeille

DAV = "{DAV:}"
PROPFIND = (b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
            b'<d:resourcetype/><d:getetag/></d:prop></d:propfind>')
VERROU = threading.Lock()
_cache = {}  # adresse du fichier -> (etag, octets) : ne relire que ce qui a changé


def _reglage(nom):
    """Le Nextcloud du compte connecté s'il en a un ; celui du serveur pour le site sans compte
    ou le compte qui a les parties du serveur."""
    import comptes
    r = comptes.reglages()
    if r.get("nextcloud_url"):
        return r.get(f"nextcloud_{nom}", ""), True
    if comptes.services_du_serveur():
        return os.environ.get(f"HEMJI_NEXTCLOUD_{nom.upper()}", ""), False
    return "", False


def _config():
    import comptes
    url, du_compte = _reglage("url")
    url, utilisateur = url.rstrip("/"), _reglage("utilisateur")[0]
    if not url or not utilisateur:
        raise Refus(503, "Nextcloud n'est pas configuré : le régler dans « Mon compte » (adresse, identifiant, "
                         "mot de passe d'application).")
    if urlsplit(url).scheme not in ("https", "http"):
        raise Refus(503, "L'adresse de Nextcloud doit commencer par https://.")
    if du_compte:
        try:
            comptes.verifier_adresse(url)
        except comptes.Refus as e:
            raise Refus(e.code, f"Nextcloud du compte : {e}")
    if "/remote.php/" not in url:
        dossier = (_reglage("dossier")[0] or "Hemji").strip("/")
        url = f"{url}/remote.php/dav/files/{quote(utilisateur)}/{quote(dossier)}"
    jeton = base64.b64encode(f"{utilisateur}:{_reglage('mot_de_passe')[0]}".encode()).decode()
    return url, {"Authorization": f"Basic {jeton}"}


def etat():
    try:
        url, _ = _config()
    except Refus:
        return {"configure": False}
    return {"configure": True, "dossier": unquote(urlsplit(url).path.rsplit("/", 1)[-1])}


def _requete(methode, url, corps=None, entetes=None, accepter=(), delai=60, auth=None):
    """auth : à passer depuis un autre fil d'exécution, qui ne connaît pas le compte de la requête."""
    if auth is None:
        _, auth = _config()
    r = urllib.request.Request(url, data=corps, method=methode, headers={**auth, **(entetes or {})})
    try:
        with urllib.request.urlopen(r, timeout=delai) as reponse:
            return reponse.status, reponse.read()
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in accepter:
            return e.code, b""
        if e.code in (401, 403):
            raise Refus(502, f"Nextcloud refuse l'accès (HTTP {e.code}) : vérifier l'identifiant et le mot de passe d'application.")
        raise Refus(502, f"Nextcloud a répondu HTTP {e.code} à {methode} {unquote(urlsplit(url).path)}.")
    except (urllib.error.URLError, TimeoutError) as e:
        raise Refus(502, f"Nextcloud injoignable : {getattr(e, 'reason', e)}")


def _adresse(base, relatif):
    return base + "".join("/" + quote(p) for p in PurePosixPath(relatif).parts)


def _lister(base, relatif):
    """(dossiers, {fichier: etag}) sous base/relatif, récursivement (Depth: 1, que Nextcloud permet toujours)."""
    dossiers, fichiers, a_voir = [], {}, [relatif]
    racine = unquote(urlsplit(base).path).rstrip("/")
    while a_voir:
        courant = a_voir.pop()
        code, xml = _requete("PROPFIND", _adresse(base, courant), PROPFIND,
                             {"Depth": "1", "Content-Type": "application/xml"}, accepter=(404,))
        if code == 404:
            continue
        try:
            racine_xml = ET.fromstring(xml)
        except ET.ParseError:
            raise Refus(502, "Nextcloud n'a pas répondu en WebDAV : vérifier son adresse (celle du site, "
                             "ex. https://cloud.exemple.fr).")
        for reponse in racine_xml.iter(DAV + "response"):
            chemin = unquote(urlsplit(reponse.findtext(DAV + "href") or "").path).rstrip("/")
            if not chemin.startswith(racine + "/"):
                continue
            rel = chemin[len(racine) + 1:]
            if rel == courant:
                continue
            if PurePosixPath(rel).name == ".corbeille":
                continue  # la corbeille reste dans Nextcloud, sans être chargée
            if reponse.find(f".//{DAV}collection") is not None:
                dossiers.append(rel)
                a_voir.append(rel)
            else:
                fichiers[rel] = reponse.findtext(f".//{DAV}getetag") or ""
    return dossiers, fichiers


def instantane():
    base, auth = _config()
    entrees = [{"path": "/home", "is_dir": True}, {"path": str(ACCUEIL), "is_dir": True}]
    tous = {}
    for nom in RACINES:
        entrees.append({"path": str(ACCUEIL / nom), "is_dir": True})
        dossiers, fichiers = _lister(base, nom)
        entrees += [{"path": str(ACCUEIL / d), "is_dir": True} for d in sorted(dossiers)]
        tous.update(fichiers)

    def lire(rel):
        url, etag = _adresse(base, rel), tous[rel]
        with VERROU:
            connu = _cache.get(url)
        if connu and etag and connu[0] == etag:
            return rel, connu[1]
        _, octets = _requete("GET", url, auth=auth)  # fil du groupe : le compte n'y est pas connu
        with VERROU:
            _cache[url] = (etag, octets)
        return rel, octets

    with ThreadPoolExecutor(8) as groupe:
        for rel, octets in sorted(groupe.map(lire, tous)):
            entrees.append({"path": str(ACCUEIL / rel), "data": base64.b64encode(octets).decode()})
    return {"cwd": str(ACCUEIL), "entries": entrees}


def _relatif(chemin):
    """/home/user/donnees/x -> "donnees/x", ou None hors de donnees/ et secrets/."""
    p = PurePosixPath(chemin)
    if not p.is_absolute() or ".." in p.parts or p.parts[:3] != ("/", "home", "user") or len(p.parts) < 4:
        return None
    return str(PurePosixPath(*p.parts[3:])) if p.parts[3] in RACINES else None


def _creer_dossiers(base, rel, faits):
    """MKCOL de chaque dossier du chemin, du haut vers le bas (405 : il existe déjà)."""
    parties = PurePosixPath(rel).parts
    for i in range(0, len(parties) + 1):
        d = "/".join(parties[:i])
        if d not in faits:
            _requete("MKCOL", _adresse(base, d) if d else base, accepter=(405,))
            faits.add(d)


def appliquer(changements):
    """Recopie les changements du navigateur dans le dossier. Ici notes.md s'écrit : la page du joueur
    le modifie dans le navigateur, comme en mode local. Une campagne entière ne s'efface que supprimée
    depuis sa page."""
    if not isinstance(changements, dict):
        raise Refus(400, "Changements attendus : {removed, upserts}.")
    base, _ = _config()
    ecrits, ignores, faits = 0, 0, set()
    # Une campagne supprimée sur la page part à la corbeille de Nextcloud, qui la garde (30 jours par
    # défaut) et sait la restaurer : sa copie dans .corbeille n'est pas envoyée, la campagne est effacée.
    corbeille, rangement = vers_corbeille(changements), rangees(changements)
    for entree in changements.get("upserts") or []:
        rel = _relatif(entree.get("path", ""))
        if not rel or "/.corbeille/" in entree.get("path", ""):
            ignores += 1
            continue
        if entree.get("is_dir"):
            _creer_dossiers(base, rel, faits)
        else:
            _creer_dossiers(base, str(PurePosixPath(rel).parent), faits)
            octets = base64.b64decode(entree.get("data") or "")
            _requete("PUT", _adresse(base, rel), octets, {"Content-Type": "application/octet-stream"})
            with VERROU:
                _cache.pop(_adresse(base, rel), None)
        ecrits += 1
    for chemin in changements.get("removed") or []:
        rel = _relatif(chemin)
        parties = PurePosixPath(rel).parts if rel else ()
        if not rel or not effacable(parties, changements, corbeille, rangement):
            ignores += 1
            continue
        _requete("DELETE", _adresse(base, rel), accepter=(404,))
        with VERROU:
            for url in [u for u in _cache if u == _adresse(base, rel) or u.startswith(_adresse(base, rel) + "/")]:
                del _cache[url]
        ecrits += 1
    return {"ok": True, "ecrits": ecrits, "ignores": ignores}
