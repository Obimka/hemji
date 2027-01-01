"""Villes et villages vus de haut, par quartiers. Rien n'y dépend d'un jeu. Utilisé par lieu.py ville.

Le MJ donne un style et une liste de quartiers ; le tracé (enceinte, eau, voies, contour de chaque quartier) est calculé ici, une
fois pour toutes. site/ville.js y dessine rues et maisons. Le joueur ne reçoit que les quartiers et les lieux qu'il connaît.
"""
import random
import re
from math import cos, hypot, pi, sin

from commun import Erreur, ecrire_json, lire_json
from plan import vers_ou

STYLES = ("village", "medievale", "victorienne", "moderne", "futuriste")
EAUX = ("fleuve", "mer", "aucune")
GENRES = ("marche", "place", "residence", "artisans", "riche", "pauvre", "temple", "chateau", "caserne", "savoir", "parc", "cimetiere", "port",
          "usine", "gare", "stade", "hopital", "affaires", "spatioport", "dome", "arcologie")
CENTRE, RAYONS = (600, 400), (470, 330)     # sur une feuille de 1200 × 800
QUARTIERS_MAX = 18


def chemins_ville(c, ident):
    return c.secrets / "lieux" / f"{ident}.ville.json", c.donnees / "lieux" / f"{ident}.ville.json"


# ---------- Ce que le MJ donne ----------
def verifier_ville(v):
    """Le MJ écrit les quartiers ; le reste a des valeurs par défaut."""
    if not isinstance(v, dict) or v.get("style") not in STYLES:
        raise Erreur(f"Ville : « style » parmi {', '.join(STYLES)}.")
    if v.get("eau", "fleuve") not in EAUX:
        raise Erreur(f"Ville : « eau » parmi {', '.join(EAUX)}.")
    quartiers, village = v.get("quartiers"), v["style"] == "village"
    if not isinstance(quartiers, list) or not (1 if village else 3) <= len(quartiers) <= (1 if village else QUARTIERS_MAX):
        raise Erreur("Un village a un seul quartier, qui porte ses lieux." if village else f"Une ville a de 3 à {QUARTIERS_MAX} quartiers.")
    vus, lieux = set(), set()
    for q in quartiers:
        if not isinstance(q, dict) or not re.fullmatch(r"[a-z0-9-]+", str(q.get("id", ""))) or not q.get("nom") or q["id"] in vus:
            raise Erreur(f"Quartier : un « id » (minuscules, chiffres, tirets) différent pour chacun, et un « nom » : {q}.")
        vus.add(q["id"])
        if not village and q.get("genre") not in GENRES:
            raise Erreur(f"Genre inconnu pour le quartier {q['id']} : {q.get('genre')}. Genres : {', '.join(GENRES)}.")
        for x in q.get("lieux", []):
            if not isinstance(x, dict) or not re.fullmatch(r"[a-z0-9-]+", str(x.get("id", ""))) or not x.get("nom") or x["id"] in lieux:
                raise Erreur(f"Lieu du quartier {q['id']} : un « id » différent pour chacun, et un « nom » : {x}.")
            lieux.add(x["id"])
    return v


# ---------- Géométrie ----------
def couper(p, a, n):
    """La part du polygone du côté de a opposé à n."""
    sortie = []
    for i, q in enumerate(p):
        z = p[(i + 1) % len(p)]
        u, v = ((k[0] - a[0]) * n[0] + (k[1] - a[1]) * n[1] for k in (q, z))
        if u <= 0:
            sortie.append(q)
        if u * v < 0:
            t = u / (u - v)
            sortie.append((q[0] + (z[0] - q[0]) * t, q[1] + (z[1] - q[1]) * t))
    return sortie


def distance(ligne, z):
    """Du point à la ligne brisée."""
    mieux = 1e9
    for p, q in zip(ligne, ligne[1:]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        t = max(0, min(1, ((z[0] - p[0]) * dx + (z[1] - p[1]) * dy) / (dx * dx + dy * dy or 1)))
        mieux = min(mieux, hypot(z[0] - p[0] - dx * t, z[1] - p[1] - dy * t))
    return mieux


def tracer(v, tirage):
    """{enceinte, eau, rail, autoroute, cellules, voisins} ; un village n'a que son tirage."""
    if v["style"] == "village":
        return {"tirage": tirage}
    r, (cx, cy), (rx, ry), n = random.Random(f"ville/{tirage}"), CENTRE, RAYONS, len(v["quartiers"])
    phase, genres = r.random() * 6, [q["genre"] for q in v["quartiers"]]
    eau = v.get("eau", "fleuve")
    ligne = [] if eau == "aucune" else [(round(i * 145 - 420), 545 + sin(i * .6 + phase) * 62 - i * 7) if eau == "fleuve"
                                        else (round(i * 145 - 420), 610 + sin(i * .9 + phase) * 30) for i in range(15)]
    rail = [(i * 140 - 170, 235 + sin(i / 2.6 + phase) * 44) for i in range(12)] if v["style"] in ("victorienne", "moderne") or "gare" in genres else []
    autoroute = [(215 + sin(i / 2.2 + phase) * 40 + i * 7, i * 140 - 180) for i in range(9)] if v["style"] == "moderne" else []
    cote = lambda x: 610 + sin((x + 420) / 145 * .9 + phase) * 30
    enceinte = []
    for i in range(26):
        k = 1 + (r.random() - .5) * .1
        x, y = cx + cos(i / 26 * 2 * pi) * rx * k, cy + sin(i / 26 * 2 * pi) * ry * k
        enceinte.append((x, min(y, cote(x) - 12) if eau == "mer" else y))
    graines, ecart, essais = [(cx, cy - 20)], 190, 0
    while len(graines) < n:
        essais += 1
        if essais % 400 == 0:
            ecart *= .95
        a, k = r.random() * 2 * pi, r.random() ** .5
        z = (cx + cos(a) * 420 * k, cy + sin(a) * 290 * k)
        if (eau != "mer" or z[1] < cote(z[0]) - 50) and all(hypot(g[0] - z[0], (g[1] - z[1]) * 1.25) > ecart for g in graines):
            graines.append(z)
    cellules = []
    for a in graines:
        p = enceinte
        for b in graines:
            if b is not a and len(p) > 2:
                p = couper(p, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (b[0] - a[0], b[1] - a[1]))
        cellules.append(p)
    # Le premier quartier est au centre, le port au bord de l'eau, la gare au bord du rail ; les autres suivent, du centre vers les bords.
    reste = sorted(range(1, n), key=lambda i: hypot(graines[i][0] - cx, graines[i][1] - cy))
    places = {0: 0}
    for i, genre in enumerate(genres):
        bord = {"port": ligne, "gare": rail}.get(genre)
        if bord and i:
            places[i] = min(reste, key=lambda k: distance(bord, graines[k]))
            reste.remove(places[i])
    for i in range(n):
        if i not in places:
            places[i] = reste.pop(0)
    voisins = []
    for i in range(n):
        a = places[i]
        voisins.append([j for j in range(n) if j != i and sum(
            any(hypot(x[0] - y[0], x[1] - y[1]) < .5 for y in cellules[places[j]]) for x in cellules[a]) >= 2])
    rond = lambda l: [[round(x, 1), round(y, 1)] for x, y in l]
    return {"tirage": tirage, "eau": eau, "ligne": rond(ligne), "rail": rond(rail), "autoroute": rond(autoroute), "enceinte": rond(enceinte),
            "cellules": [rond(cellules[places[i]]) for i in range(n)], "voisins": voisins}


# ---------- Sur le disque ----------
def installer(c, ident, v, tirage=None):
    """Réinstallée avec les mêmes quartiers, la ville garde ses rues."""
    verifier_ville(v)
    secret, _ = chemins_ville(c, ident)
    avant = lire_json(secret) or {}
    cles = lambda x: [x.get("style"), x.get("eau", "fleuve"), [(q["id"], q.get("genre")) for q in x.get("quartiers", [])]]
    garder = avant.get("trace") and tirage is None and cles(avant) == cles(v)
    trace = avant["trace"] if garder else tracer(v, tirage if tirage is not None else random.randrange(1, 10000))
    deja = {x["id"] for q in avant.get("quartiers", []) for x in (q, *q.get("lieux", [])) if x.get("connu")}
    quartiers = [{**q, "connu": bool(q.get("connu")) or q["id"] in deja, "lieux": [{**x, "connu": bool(x.get("connu")) or x["id"] in deja} for x in q.get("lieux", [])]}
                 for q in v["quartiers"]]
    d = {"style": v["style"], "eau": v.get("eau", "fleuve"), **({"murs": bool(v["murs"])} if "murs" in v else {}), "quartiers": quartiers, "trace": trace,
         **({"ici": avant["ici"]} if (avant.get("ici") or {}).get("quartier") in {q["id"] for q in quartiers} else {})}
    ecrire_json(secret, d)
    montrer(c, ident)


def montrer(c, ident):
    """Recopie côté joueur ce qu'il connaît. Un quartier inconnu n'y a ni nom ni genre, seulement son contour."""
    secret, public = chemins_ville(c, ident)
    d = lire_json(secret)
    if not d:
        raise Erreur(f"{ident} n'est pas une ville. Pour en faire une : lieu.py ville {ident} - <<'FIN' (modèle : lieu.py --help)")
    if not (c.donnees / "lieux" / f"{ident}.json").exists():
        return
    def lieu(x, rang):
        fiche = lire_json(c.donnees / "lieux" / f"{x['id']}.json")
        if fiche or x.get("connu"):
            return {"id": x["id"], "nom": (fiche or x)["nom"], "rang": rang, **({"fiche": True} if fiche else {})}
    quartiers = []
    for q in d["quartiers"]:
        lieux = [y for i, x in enumerate(q.get("lieux", [])) if (y := lieu(x, i))]
        connu = q.get("connu") or lieux or d["style"] == "village"
        quartiers.append({"id": q["id"], "nom": q["nom"], "genre": q.get("genre"), "lieux": lieux} if connu else {})
    trace = {k: v for k, v in d["trace"].items() if k != "voisins"}
    ecrire_json(public, {**{k: d[k] for k in ("style", "murs", "ici") if k in d}, "trace": trace, "quartiers": quartiers})


def villes(c):
    for f in sorted((c.secrets / "lieux").glob("*.ville.json")):
        yield f.name.split(".")[0], lire_json(f)


def situer(c, ident):
    """Le PJ vient d'arriver dans ce lieu, ou de l'apprendre : toute ville qui le contient le sait. Son étage compte pour lui."""
    ident = (lire_json(c.donnees / "lieux" / f"{ident}.json") or {}).get("etage_de") or ident
    actif = c.lire().get("scenario")
    present = actif and lire_json(c.scenario() / "scenario.json").get("lieu_id")
    present = (lire_json(c.donnees / "lieux" / f"{present}.json") or {}).get("etage_de") or present
    for nom, d in villes(c):
        for q in d["quartiers"]:
            if ident in {x["id"] for x in q.get("lieux", [])}:
                q["connu"] = True
                if present == ident:
                    d["ici"] = {"quartier": q["id"], "lieu": ident}
                ecrire_json(chemins_ville(c, nom)[0], d)
        montrer(c, nom)


def modifier(c, ident, decouvrir=(), ici=None, ajouter=None):
    """Montrer des quartiers, dire dans lequel est le PJ, ajouter un lieu (quartier, identifiant, nom)."""
    secret, _ = chemins_ville(c, ident)
    montrer(c, ident)    # vérifie que c'est une ville
    d = lire_json(secret)
    quartiers = {q["id"]: q for q in d["quartiers"]}
    inconnus = {*decouvrir, *([ici] if ici else []), *([ajouter[0]] if ajouter else [])} - set(quartiers) - {"tout"}
    if inconnus:
        raise Erreur(f"Quartiers inconnus : {', '.join(sorted(inconnus))}. Quartiers : {', '.join(quartiers)}.")
    for i, q in quartiers.items():
        q["connu"] = q.get("connu") or i in decouvrir or "tout" in decouvrir or i == ici
    if ici:
        d["ici"] = {"quartier": ici}
    if ajouter and ajouter[1] not in {x["id"] for q in d["quartiers"] for x in q.get("lieux", [])}:
        quartiers[ajouter[0]].setdefault("lieux", []).append({"id": ajouter[1], "nom": ajouter[2]})
    ecrire_json(secret, d)
    montrer(c, ident)


# ---------- Pour le MJ ----------
def centre(p):
    return sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)


def decrire_quartier(d, i, connus):
    q, t = d["quartiers"][i], d["trace"]
    lieux = ", ".join(f"{x['nom']} [{x['id']}]" + ("" if x["id"] in connus else " (inconnu du PJ)") for x in q.get("lieux", []))
    texte = f"{q['nom']} [{q['id']}]" + (f", {q['genre']}" if q.get("genre") else "") + ("" if q["id"] in connus else " (inconnu du PJ)") + f". Lieux : {lieux or 'aucun'}."
    if t.get("voisins"):
        a = centre(t["cellules"][i])
        vers = [f"{vers_ou(b[0] - a[0], b[1] - a[1], 45)} {d['quartiers'][j]['nom']} [{d['quartiers'][j]['id']}]" for j in t["voisins"][i] if (b := centre(t["cellules"][j]))]
        texte += f" Voisins : {', '.join(vers)}."
        if t["ligne"] and min(distance(t["ligne"], z) for z in t["cellules"][i]) < 40:
            texte += " Au bord de la mer." if t["eau"] == "mer" else " Au bord du fleuve."
    return texte


def decrire(c, lieu, tout=False):
    """La ville où est ce lieu (ou qu'il est) : le quartier du PJ et ses voisins, ou tous. "" hors d'une ville."""
    lieu = (lire_json(c.donnees / "lieux" / f"{lieu}.json") or {}).get("etage_de") or lieu
    for ident, d in villes(c):
        if ident != lieu and lieu not in {x["id"] for q in d["quartiers"] for x in q.get("lieux", [])}:
            continue
        vus = (lire_json(chemins_ville(c, ident)[1]) or {}).get("quartiers", [])
        connus = {x["id"] for q in vus if q for x in (q, *q["lieux"])}
        nom = (lire_json(c.donnees / "lieux" / f"{ident}.json") or lire_json(c.secrets / "lieux" / f"{ident}.json") or {}).get("nom", ident)
        ici = (d.get("ici") or {}).get("quartier")
        lignes = [f"Ville : {nom} [{ident}], {d['style']}, {len([q for q in vus if q])} quartiers connus du PJ sur {len(d['quartiers'])}."]
        if tout:
            lignes += [f"- {decrire_quartier(d, i, connus)}" for i in range(len(d["quartiers"]))]
        lignes += [f"Le PJ est dans ce quartier : {decrire_quartier(d, i, connus)}" for i, q in enumerate(d["quartiers"]) if q["id"] == ici]
        return "\n".join(lignes)
    return ""
