#!/usr/bin/env python3
"""Comptes du site : connexion, réglages de chacun (IA, Nextcloud), administration.

Sans compte, le site reste celui d'une seule personne, sur cette machine, comme avant. Dès le premier
compte, il faut se connecter pour tout ce qui touche aux parties, et le serveur peut écouter ailleurs
que sur 127.0.0.1 (serveur.py --hote). Chaque compte a ses parties : comptes/ID/donnees et
comptes/ID/secrets ; un compte créé avec --parties-du-serveur reprend donnees/ et secrets/.

  python3 site/comptes.py ajouter NOM [--admin] [--parties-du-serveur]   (demande le mot de passe)
  python3 site/comptes.py liste
  python3 site/comptes.py mot-de-passe NOM
  python3 site/comptes.py supprimer NOM                                  (ses parties restent sur le disque)
  python3 site/comptes.py ouvrir-jeu NOM JEU                             (aussi dans « Mon compte », administrateur)
  python3 site/comptes.py fermer-jeu NOM JEU

Réglages d'un compte (page « Mon compte ») : son IA (adresse, clé, modèles) et son Nextcloud. Sans IA à
lui, un compte utilise celle du serveur (HEMJI_IA_*), sauf avec HEMJI_IA_PERSONNELLE=1 : chacun sa clé. Le Nextcloud du serveur (HEMJI_NEXTCLOUD_*) ne sert
qu'aux comptes qui ont les parties du serveur, ou au site sans compte.

Fichiers : HEMJI_COMPTES (défaut : comptes/ à la racine), jamais publiés.
  comptes.json   comptes, mots de passe hachés (scrypt), réglages (les clés en clair : le serveur s'en sert)
  sessions.json  sessions ouvertes, par empreinte du jeton (le jeton lui-même ne vit que dans le cookie)
"""
import argparse
import base64
import contextvars
import getpass
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent
sys.path.insert(0, str(SITE.parent / "outils"))
from commun import DONNEES, RACINE, SECRETS, Erreur  # noqa: E402

COOKIE = "hemji_session"
DUREE_SESSION = 30 * 24 * 3600
ID_COMPTE = re.compile(r"[a-z0-9][a-z0-9-]{1,31}")
MOT_DE_PASSE_MIN = 10
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}
ESSAIS = (10, 15 * 60)  # échecs de connexion permis par adresse, et sur combien de secondes
# Réglages qu'un compte peut changer ; les secrets ne sont jamais renvoyés à la page.
REGLAGES = {"ia_url", "ia_cle", "ia_modele", "ia_modeles",
            "nextcloud_url", "nextcloud_utilisateur", "nextcloud_mot_de_passe", "nextcloud_dossier"}
SECRETS_REGLAGES = {"ia_cle", "nextcloud_mot_de_passe"}
VERROU = threading.RLock()
_COURANT = contextvars.ContextVar("hemji_compte", default=None)
_echecs = {}
_HACHAGES = threading.BoundedSemaphore(4)  # scrypt prend 16 Mo à chaque fois : pas plus de quatre ensemble
_cache = {"cle": None, "valeur": None}


class Refus(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def dossier():
    return Path(os.environ.get("HEMJI_COMPTES", RACINE / "comptes"))


# ---------- Fichiers ----------
def _lire(nom):
    f = dossier() / nom
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _ecrire(nom, valeur):
    d = dossier()
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = d / f".{nom}.{os.getpid()}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(valeur, f, ensure_ascii=False, indent=2)
    os.replace(tmp, d / nom)


def _comptes():
    f = dossier() / "comptes.json"
    try:
        cle = (str(f), f.stat().st_mtime_ns)
    except FileNotFoundError:
        return {}
    with VERROU:
        if _cache["cle"] != cle:
            _cache.update(cle=cle, valeur=_lire("comptes.json").get("comptes", {}))
        return _cache["valeur"]


def _enregistrer(comptes):
    with VERROU:
        _ecrire("comptes.json", {"comptes": comptes})
        _cache["cle"] = None


def actifs():
    """Le site a-t-il des comptes ? Sinon, il reste réservé à cette machine, sans connexion."""
    return bool(_comptes())


# ---------- Mots de passe ----------
def _hacher(mot_de_passe, sel=None):
    sel = sel or secrets.token_bytes(16)
    h = hashlib.scrypt(mot_de_passe.encode(), salt=sel, **SCRYPT, dklen=32)
    return "scrypt${n}${r}${p}$".format(**SCRYPT) + base64.b64encode(sel).decode() + "$" + base64.b64encode(h).decode()


def _verifier_hache(mot_de_passe, hache):
    try:
        _algo, n, r, p, sel, attendu = hache.split("$")
        h = hashlib.scrypt(mot_de_passe.encode(), salt=base64.b64decode(sel), n=int(n), r=int(r), p=int(p), dklen=32)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(h, base64.b64decode(attendu))


LEURRE = _hacher(secrets.token_hex(16))


def _controler_mot_de_passe(mot_de_passe):
    if not isinstance(mot_de_passe, str) or len(mot_de_passe) < MOT_DE_PASSE_MIN:
        raise Refus(400, f"Mot de passe de {MOT_DE_PASSE_MIN} caractères au moins.")


# ---------- Le compte de la requête ----------
def utiliser(compte):
    """Pour la suite de la requête : le compte connecté, et ses dossiers de parties."""
    import commun
    _COURANT.set(compte)
    commun.lecture_seule(False)
    # Un jeu réservé ne s'ouvre qu'aux comptes choisis, administrateurs compris ; à personne sans connexion.
    # Un administrateur peut aussi fermer un jeu ordinaire à un compte.
    commun.ouvrir_jeux((compte.get("jeux") or []) if compte else [] if actifs() else None,
                       (compte or {}).get("jeux_fermes") or [])
    if compte:
        commun.utiliser_dossiers(*dossiers_parties(compte))
    else:
        commun._DOSSIERS.set(None)


def observer(ident):
    """Un administrateur regarde les parties d'un autre compte : les dossiers et les jeux de ce compte, pour la
    suite de la requête, sans rien pouvoir écrire. Le compte courant ne change pas : ni l'IA, ni le Nextcloud,
    ni les réglages de l'autre ne servent."""
    import commun
    if not (courant() or {}).get("admin"):
        raise Refus(403, "Réservé aux administrateurs.")
    cible = _comptes().get(ident)
    if cible is None:
        raise Refus(404, f"Compte inconnu : {ident}.")
    commun.lecture_seule(True)
    commun.ouvrir_jeux(cible.get("jeux") or [], cible.get("jeux_fermes") or [])
    commun.utiliser_dossiers(*dossiers_parties(cible))


def courant():
    return _COURANT.get()


def dossiers_parties(compte):
    if compte.get("parties") == "serveur":
        return DONNEES, SECRETS
    return dossier() / compte["id"] / "donnees", dossier() / compte["id"] / "secrets"


def reglages():
    """Réglages du compte connecté ({} sans compte)."""
    c = courant()
    return dict((c or {}).get("reglages") or {})


def services_du_serveur():
    """Le Nextcloud du serveur : au site sans compte, ou au compte qui a les parties du serveur."""
    c = courant()
    return c is None or c.get("parties") == "serveur"


def ia_personnelle():
    """HEMJI_IA_PERSONNELLE=1 : chaque compte donne sa clé d'IA, celle du serveur ne sert à personne."""
    return courant() is not None and os.environ.get("HEMJI_IA_PERSONNELLE") == "1"


def verifier_adresse(url):
    """Une adresse donnée par un compte : https, et pas une machine du réseau privé du serveur.
    Les administrateurs choisissent librement (ils ont déjà la main sur le serveur)."""
    p = urlsplit(url)
    c = courant()
    if c and c.get("admin"):
        if p.scheme not in ("http", "https") or not p.hostname:
            raise Refus(400, f"Adresse incorrecte : {url}")
        return
    if p.scheme != "https" or not p.hostname:
        raise Refus(400, f"Adresse en https:// attendue : {url}")
    try:
        adresses = {a[4][0] for a in socket.getaddrinfo(p.hostname, p.port or 443, proto=socket.IPPROTO_TCP)}
    except OSError:
        raise Refus(502, f"Adresse introuvable : {p.hostname}")
    if not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in adresses):
        raise Refus(400, f"Adresse refusée (réseau privé) : {p.hostname}")


# ---------- Sessions ----------
def _empreinte(jeton):
    return hashlib.sha256(jeton.encode()).hexdigest()


def connexion(corps, adresse_ip):
    """{id, mot_de_passe} -> (jeton, compte). Trop d'échecs depuis une adresse : refus temporaire."""
    maintenant = time.time()
    with VERROU:
        recents = [t for t in _echecs.get(adresse_ip, []) if t > maintenant - ESSAIS[1]]
        _echecs[adresse_ip] = recents
        if len(recents) >= ESSAIS[0]:
            raise Refus(429, "Trop d'essais : réessayer dans un quart d'heure.")
        # Compté avant de vérifier, retiré si c'est bon : des essais simultanés ne dépassent pas la limite.
        recents.append(maintenant)
        for ip in [ip for ip, essais in _echecs.items() if essais[-1] <= maintenant - ESSAIS[1]]:
            del _echecs[ip]
    ident = str(corps.get("id") or "").strip().lower()
    mot_de_passe = corps.get("mot_de_passe")
    compte = _comptes().get(ident)
    # Même travail pour un compte inconnu : ne pas laisser deviner qui existe.
    hache = compte["mot_de_passe"] if compte else LEURRE
    with _HACHAGES:
        bon = isinstance(mot_de_passe, str) and _verifier_hache(mot_de_passe, hache) and compte
    if not bon:
        raise Refus(401, "Identifiant ou mot de passe incorrect.")
    jeton = secrets.token_urlsafe(32)
    with VERROU:
        essais = _echecs.get(adresse_ip, [])  # relu : un essai simultané a pu remplacer la liste
        if maintenant in essais:
            essais.remove(maintenant)
        if not essais:
            _echecs.pop(adresse_ip, None)
        sessions = {k: v for k, v in _lire("sessions.json").items() if v.get("expire", 0) > maintenant}
        sessions[_empreinte(jeton)] = {"compte": ident, "expire": maintenant + DUREE_SESSION}
        _ecrire("sessions.json", sessions)
    return jeton, compte


def session(jeton):
    """Le compte d'un jeton de session valide, ou None."""
    if not jeton:
        return None
    s = _lire("sessions.json").get(_empreinte(jeton))
    if not s or s.get("expire", 0) < time.time():
        return None
    return _comptes().get(s["compte"])


def deconnexion(jeton):
    with VERROU:
        sessions = _lire("sessions.json")
        if sessions.pop(_empreinte(jeton or ""), None):
            _ecrire("sessions.json", sessions)


def _fermer_sessions(ident, sauf=None):
    with VERROU:
        sessions = _lire("sessions.json")
        garder = {k: v for k, v in sessions.items() if v.get("compte") != ident or k == sauf}
        if len(garder) != len(sessions):
            _ecrire("sessions.json", garder)


# ---------- Ce que la page voit ----------
def public(compte):
    r = compte.get("reglages") or {}
    return {"id": compte["id"], "admin": bool(compte.get("admin")), "parties": compte.get("parties", "compte"),
            "jeux": compte.get("jeux") or [], "jeux_fermes": compte.get("jeux_fermes") or [],
            "reglages": {k: v for k, v in r.items() if k not in SECRETS_REGLAGES},
            "secrets_definis": sorted(k for k in SECRETS_REGLAGES if r.get(k)),
            "ia_personnelle": os.environ.get("HEMJI_IA_PERSONNELLE") == "1",
            "ia_defaut": {"url": os.environ.get("HEMJI_IA_URL", ""), "modele": os.environ.get("HEMJI_IA_MODELE", "")}}


def modifier_reglages(compte, corps):
    """Champs absents : inchangés ; "" ou null : effacés."""
    inconnus = set(corps) - REGLAGES
    if inconnus:
        raise Refus(400, f"Réglages inconnus : {', '.join(sorted(inconnus))}.")
    for k, v in corps.items():
        if v is not None and not isinstance(v, str):
            raise Refus(400, f"{k} : texte attendu.")
        if k.endswith("_url") and v:
            if urlsplit(v.strip()).scheme not in ("http", "https"):
                raise Refus(400, f"{k} : adresse en https:// attendue.")
    with VERROU:
        comptes = dict(_comptes())
        c = dict(comptes[compte["id"]])
        r = dict(c.get("reglages") or {})
        for k, v in corps.items():
            if v is None or not v.strip():
                r.pop(k, None)
            else:
                r[k] = v.strip()
        c["reglages"] = r
        comptes[c["id"]] = c
        _enregistrer(comptes)
    return public(c)


def changer_mot_de_passe(compte, corps, jeton):
    if not _verifier_hache(str(corps.get("actuel") or ""), compte["mot_de_passe"]):
        raise Refus(403, "Mot de passe actuel incorrect.")
    _controler_mot_de_passe(corps.get("nouveau"))
    with VERROU:
        comptes = dict(_comptes())
        comptes[compte["id"]] = {**comptes[compte["id"]], "mot_de_passe": _hacher(corps["nouveau"])}
        _enregistrer(comptes)
    _fermer_sessions(compte["id"], sauf=_empreinte(jeton))  # les autres appareils devront se reconnecter
    return {"ok": True}


# ---------- Administration ----------
def liste():
    return [public(c) for _i, c in sorted(_comptes().items())]


def creer(ident, mot_de_passe, admin=False, parties="compte"):
    ident = str(ident or "").strip().lower()
    if not ID_COMPTE.fullmatch(ident):
        raise Refus(400, "Identifiant : 2 à 32 caractères, minuscules, chiffres et tirets.")
    _controler_mot_de_passe(mot_de_passe)
    if parties not in ("compte", "serveur"):
        raise Refus(400, "parties : compte ou serveur.")
    with VERROU:
        comptes = dict(_comptes())
        if ident in comptes:
            raise Refus(409, f"Le compte {ident} existe déjà.")
        comptes[ident] = {"id": ident, "admin": bool(admin), "parties": parties,
                          "mot_de_passe": _hacher(mot_de_passe), "cree": time.strftime("%Y-%m-%dT%H:%M:%S"),
                          "reglages": {}}
        _enregistrer(comptes)
    for d in dossiers_parties(comptes[ident]):
        d.mkdir(parents=True, exist_ok=True)
    return public(comptes[ident])


def supprimer(ident, par=None):
    """Retire le compte et ferme ses sessions ; ses parties restent sur le disque."""
    with VERROU:
        comptes = dict(_comptes())
        if ident not in comptes:
            raise Refus(404, f"Compte inconnu : {ident}.")
        if par and ident == par["id"]:
            raise Refus(400, "On ne supprime pas son propre compte.")
        if comptes[ident].get("admin") and sum(1 for c in comptes.values() if c.get("admin")) == 1:
            raise Refus(400, "C'est le dernier administrateur.")
        del comptes[ident]
        _enregistrer(comptes)
    _fermer_sessions(ident)
    return {"ok": True}


def redefinir_mot_de_passe(ident, mot_de_passe):
    _controler_mot_de_passe(mot_de_passe)
    with VERROU:
        comptes = dict(_comptes())
        if ident not in comptes:
            raise Refus(404, f"Compte inconnu : {ident}.")
        comptes[ident] = {**comptes[ident], "mot_de_passe": _hacher(mot_de_passe)}
        _enregistrer(comptes)
    _fermer_sessions(ident)


def catalogue():
    """Tous les jeux installés, même ceux que l'administrateur ne voit pas lui-même."""
    from commun import JEUX, lire_json
    return [{"id": f.parent.name, "nom": d.get("nom") or f.parent.name, "reserve": bool(d.get("reserve"))}
            for f in sorted(JEUX.glob("*/jeu.json")) if (d := lire_json(f))]


def regler_jeux(ident, choix):
    """{jeu: visible ou non} pour un compte. Un jeu réservé est fermé tant qu'on ne l'ouvre pas (« jeux ») ; les
    autres sont ouverts tant qu'on ne les ferme pas (« jeux_fermes »), y compris ceux installés plus tard."""
    if not isinstance(choix, dict) or not all(isinstance(v, bool) for v in choix.values()):
        raise Refus(400, "jeux : {jeu: true ou false} attendu.")
    reserves = {j["id"]: j["reserve"] for j in catalogue()}
    with VERROU:
        comptes = dict(_comptes())
        if ident not in comptes:
            raise Refus(404, f"Compte inconnu : {ident}.")
        ouverts, fermes = (set(comptes[ident].get(k) or []) for k in ("jeux", "jeux_fermes"))
        for jeu, visible in choix.items():
            if jeu not in reserves and (visible or jeu not in ouverts | fermes):
                raise Refus(400, f"Jeu inconnu : {jeu}. Jeux installés : {', '.join(reserves) or 'aucun'}.")
            ouverts.discard(jeu)
            fermes.discard(jeu)
            if reserves.get(jeu) and visible:
                ouverts.add(jeu)
            elif reserves.get(jeu) is False and not visible:
                fermes.add(jeu)
        comptes[ident] = {**comptes[ident], "jeux": sorted(ouverts), "jeux_fermes": sorted(fermes)}
        _enregistrer(comptes)
    return public(comptes[ident])


# ---------- Ligne de commande ----------
def _demander():
    mot = getpass.getpass("Mot de passe : ")
    if mot != getpass.getpass("Encore : "):
        raise SystemExit("Les deux mots de passe diffèrent.")
    return mot


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest="commande", required=True)
    a = sous.add_parser("ajouter")
    a.add_argument("nom")
    a.add_argument("--admin", action="store_true")
    a.add_argument("--parties-du-serveur", action="store_true", help="reprendre donnees/ et secrets/")
    sous.add_parser("liste")
    sous.add_parser("mot-de-passe").add_argument("nom")
    sous.add_parser("supprimer").add_argument("nom")
    for commande in ("ouvrir-jeu", "fermer-jeu"):
        a = sous.add_parser(commande)
        a.add_argument("nom")
        a.add_argument("jeu")
    args = p.parse_args()
    try:
        if args.commande == "ajouter":
            c = creer(args.nom, _demander(), args.admin, "serveur" if args.parties_du_serveur else "compte")
            print(f"Compte {c['id']} créé{' (administrateur)' if c['admin'] else ''}.")
        elif args.commande == "liste":
            for c in liste():
                print(f"{c['id']}{'  administrateur' if c['admin'] else ''}"
                      f"{'  parties du serveur' if c['parties'] == 'serveur' else ''}"
                      f"{'  jeux réservés : ' + ', '.join(c['jeux']) if c['jeux'] else ''}"
                      f"{'  jeux fermés : ' + ', '.join(c['jeux_fermes']) if c['jeux_fermes'] else ''}")
        elif args.commande == "mot-de-passe":
            redefinir_mot_de_passe(args.nom, _demander())
            print("Mot de passe changé ; ses sessions sont fermées.")
        elif args.commande == "supprimer":
            supprimer(args.nom)
            print(f"Compte {args.nom} supprimé ; ses parties restent dans {dossier() / args.nom}.")
        else:
            regler_jeux(args.nom, {args.jeu: args.commande == "ouvrir-jeu"})
            print(f"Jeu {args.jeu} {'ouvert' if args.commande == 'ouvrir-jeu' else 'fermé'} pour {args.nom}.")
    except (Refus, Erreur) as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
