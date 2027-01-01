"""Plans des lieux : pièces, portes, obstacles, et déplacements des combattants. Rien n'y dépend d'un jeu.

Le jeu choisit son mode dans jeu.json, clé « plan » (voir jeux/LISEZMOI.md) :
  zones   on est dans une pièce, et on passe d'une pièce à sa voisine par une porte
  cases   1 unité du plan = 1 case ; chemins et distances sont calculés ici, jamais par le MJ
Utilisé par lieu.py (installer et montrer un plan) et combat.py (placer et déplacer).
"""
import heapq
import json
import re
from math import ceil, floor, inf

from commun import Erreur, ecrire_json, lire_json

COTES = {"nord": (.5, 0, "h"), "sud": (.5, 1, "h"), "ouest": (0, .5, "v"), "est": (1, .5, "v")}
DIAGONALES = ("simple", "une-sur-deux", "interdites")
CASES_MAX = 4000
# Sols, bordures : dessinés par site/plan.js
SOLS = ("dalles", "parquet", "carrelage", "terre", "herbe", "eau", "beton", "tapis", "route", "paves", "sable", "neige", "glace", "boue", "roche",
        "metal", "grille", "marbre", "moquette", "pont", "foret", "marais", "lave", "abime", "vide")
BORDS = ("mur", "haie", "arbres", "rochers", "rive", "ouvert", "trottoir", "barriere")
FORMES = ("irreguliere", "pans", "proue-nord", "proue-est", "proue-sud", "proue-ouest")


# ---------- Le plan ----------
def nombre(o, *cles):
    for k in cles:
        if not isinstance(o.get(k), (int, float)) or isinstance(o.get(k), bool):
            raise Erreur(f"Plan : « {k} » doit être un nombre dans {json.dumps(o, ensure_ascii=False)}.")


def placer_porte(p, pieces):
    """Position d'une porte : milieu du mur commun, ou d'un côté donné."""
    if "entre" in p:
        if len(p["entre"]) != 2 or not set(p["entre"]) <= set(pieces):
            raise Erreur(f"Porte entre deux pièces existantes attendue : {p}.")
        a, b = (pieces[i] for i in p["entre"])
        for u, v, lu, lv, sens in (("x", "y", "l", "h", "v"), ("y", "x", "h", "l", "h")):
            for g, d in ((a, b), (b, a)):
                debut, fin = max(g[v], d[v]), min(g[v] + g[lv], d[v] + d[lv])
                if abs(g[u] + g[lu] - d[u]) < 1e-6 and fin > debut:
                    return {u: d[u], v: (debut + fin) / 2, "sens": sens, **({"ouvert": True, "long": fin - debut} if p.get("ouvert") else {})}
        raise Erreur(f"Les pièces {p['entre'][0]} et {p['entre'][1]} n'ont pas de mur commun.")
    if p.get("piece") not in pieces or p.get("cote") not in COTES:
        raise Erreur(f"Porte : « entre » deux pièces, ou « piece » et « cote » (nord, sud, est, ouest) : {p}.")
    q, (fx, fy, sens) = pieces[p["piece"]], COTES[p["cote"]]
    return {"x": q["x"] + fx * q["l"], "y": q["y"] + fy * q["h"], "sens": sens}


def centrer_porte(d):
    """La même porte, au milieu d'une case. Un côté ouvert garde toute sa longueur."""
    if d.get("ouvert"):
        return d
    v = "y" if d["sens"] == "v" else "x"
    return {**d, v: floor(d[v]) + .5}


def etendue(q):
    """« x de 0 à 9, y de 0 à 5 » : les coordonnées permises dans une pièce."""
    return f"x de {q['x']:g} à {q['x'] + q['l'] - 1:g}, y de {q['y']:g} à {q['y'] + q['h'] - 1:g}"


def verifier_plan(plan):
    if not isinstance(plan, dict) or not plan.get("pieces"):
        raise Erreur("Un plan demande au moins une pièce.")
    pieces = {}
    for q in plan["pieces"]:
        nombre(q, "x", "y", "l", "h")
        if not q.get("id") or q["id"] in pieces or q["id"] == "tout" or q["l"] <= 0 or q["h"] <= 0:
            raise Erreur(f"Pièce incorrecte ou en double : {q}.")
        if q.get("sol") not in (None, *SOLS):
            raise Erreur(f"Sol inconnu dans la pièce {q['id']} : {q['sol']}. Sols : {', '.join(SOLS)}.")
        if q.get("bord") not in (None, *BORDS):
            raise Erreur(f"Bord inconnu pour la pièce {q['id']} : {q['bord']}. Bords : {', '.join(BORDS)}.")
        if q.get("forme") not in (None, *FORMES):
            raise Erreur(f"Forme inconnue pour la pièce {q['id']} : {q['forme']}. Formes : {', '.join(FORMES)}.")
        for r in pieces.values():
            if min(q["x"] + q["l"], r["x"] + r["l"]) - max(q["x"], r["x"]) > 1e-6 \
                    and min(q["y"] + q["h"], r["y"] + r["h"]) - max(q["y"], r["y"]) > 1e-6:
                raise Erreur(f"Les pièces {q['id']} et {r['id']} se chevauchent.")
        pieces[q["id"]] = q
    for p in plan.get("portes", []):
        placer_porte(p, pieces)
    for r in plan.get("reperes", []):
        nombre(r, "x", "y")
        if r.get("piece") not in pieces:
            raise Erreur(f"Repère dans une pièce inconnue : {r}.")
    for o in plan.get("obstacles", []) + plan.get("decors", []):
        nombre({"l": 1, "h": 1, **o}, "x", "y", "l", "h")
        if o.get("piece") not in pieces:
            raise Erreur(f"Obstacle dans une pièce inconnue : {o}.")
        q, l, h = pieces[o["piece"]], o.get("l", 1), o.get("h", 1)
        if "vers" in o and not isinstance(o["vers"], str):
            raise Erreur(f"« vers » : l'identifiant du lieu où mène cet escalier : {o}.")
        if l <= 0 or h <= 0 or o["x"] < q["x"] or o["y"] < q["y"] \
                or o["x"] + l > q["x"] + q["l"] or o["y"] + h > q["y"] + q["h"]:
            raise Erreur(f"L'objet {o.get('texte') or o} sort de la pièce {q['id']} : elle va de x={q['x']:g} à "
                         f"{q['x'] + q['l']:g} et de y={q['y']:g} à {q['y'] + q['h']:g} (coordonnées du plan entier).")
    return pieces


def dedans(q, x, y):
    """Ce point est-il dans la pièce, une fois ôtés les angles d'une salle ronde ou d'une proue ?"""
    u, v = (x - q["x"]) / q["l"] * 2 - 1, (y - q["y"]) / q["h"] * 2 - 1
    if q.get("rond"):
        return u * u + v * v <= 1
    avant, cote = {"proue-est": (u, v), "proue-ouest": (-u, v), "proue-sud": (v, u), "proue-nord": (-v, u)}.get(q.get("forme"), (0, 0))
    return avant <= 0 or abs(cote) <= 1 - .6 * avant


def chemins_plan(c, ident):
    return c.secrets / "lieux" / f"{ident}.plan.json", c.donnees / "lieux" / f"{ident}.plan.json"


def montrer_plan(c, ident, nouvelles=(), ici=None):
    """Recopie côté joueur les seules pièces découvertes. Rien n'y nomme les autres."""
    secret, public = chemins_plan(c, ident)
    plan = lire_json(secret)
    if not plan:
        raise Erreur(f"Aucun plan pour {ident}.")
    pieces, deja = verifier_plan(plan), lire_json(public, {"pieces": []})
    inconnues = {*nouvelles, *([ici] if ici else [])} - set(pieces) - {"tout"}
    if inconnues:
        raise Erreur(f"Pièces inconnues : {', '.join(sorted(inconnues))}. Pièces : {', '.join(pieces)}.")
    def a_vue(vues):
        """D'une zone à l'autre par un côté ouvert, rien n'arrête le regard."""
        file = list(vues)
        while file:
            a = file.pop()
            for p in plan.get("portes", []):
                if p.get("ouvert") and a in p.get("entre", []):
                    nouveaux = set(p["entre"]) - vues
                    vues |= nouveaux
                    file += nouveaux
        return vues
    vues = set(pieces) if "tout" in nouvelles else ({q["id"] for q in deja["pieces"]} | set(nouvelles) | ({ici} if ici else set())) & set(pieces)
    vues = a_vue(vues)
    if not vues:
        return
    # Un escalier ne dit où il mène que si le joueur connaît déjà cet étage.
    connu = lambda o: (c.donnees / "lieux" / f"{o.get('vers')}.json").exists()
    dessin = lambda cle: [{"l": 1, "h": 1, **{k: o[k] for k in ("x", "y", "l", "h", "rond", "texte", "comme") if k in o}, **({"vers": o["vers"]} if connu(o) else {})}
                          for o in plan.get(cle, []) if o["piece"] in vues]
    ecrire_json(public, {
        **({"ambiance": plan["ambiance"]} if plan.get("ambiance") else {}),
        "pieces": [{k: q[k] for k in ("id", "nom", "x", "y", "l", "h", "rond", "forme", "sol", "bord", "ambiance") if k in q} for q in plan["pieces"] if q["id"] in vues],
        "portes": [{**placer_porte(p, pieces), **({"seuil": True} if p.get("entre") and not p.get("ouvert") else {}),
                    **({"inconnu": True} if set(p.get("entre", [])) - vues else {})} for p in plan.get("portes", []) if vues & {p.get("piece"), *p.get("entre", [])}],
        "reperes": [{k: r.get(k) for k in ("x", "y", "texte")} for r in plan.get("reperes", []) if r["piece"] in vues],
        "obstacles": dessin("obstacles"), "decors": dessin("decors"),
        "ici": ici or (deja.get("ici") if deja.get("ici") in vues else None)})
    # Un combat sur ce plan : ceux qui se cachaient dans les pièces découvertes apparaissent.
    import combat
    combat.rafraichir(c, ident)


# ---------- Le plan de la scène ----------
def entrer(c, ident, piece=None):
    """Le PJ est dans cette pièce. Sans la dire : là où il était déjà, sinon la première du plan, celle par où l'on arrive."""
    secret, public = chemins_plan(c, ident)
    plan = lire_json(secret)
    if not plan:
        if piece:
            raise Erreur(f"{ident} n'a pas de plan. D'abord : lieu.py plan {ident} FICHIER.json")
        return
    ici = (lire_json(public) or {}).get("ici")
    montrer_plan(c, ident, ici=piece or (ici if ici in {q["id"] for q in plan["pieces"]} else plan["pieces"][0]["id"]))
    for autre in etages(plan):   # leurs escaliers savent maintenant mener ici
        if chemins_plan(c, autre)[1].exists():
            montrer_plan(c, autre)


# ---------- Le plan, pour le MJ ----------
def etages(plan):
    """Lieux où mènent les escaliers de ce plan."""
    return list(dict.fromkeys(o["vers"] for cle in ("decors", "obstacles") for o in plan.get(cle, []) if o.get("vers")))


def vers_ou(dx, dy, seuil=0):
    """« nord-est », d'après un écart (y vers le bas) ; « centre » en deçà du seuil."""
    return "-".join(filter(None, ("nord" if dy < -seuil else "sud" if dy > seuil else "", "ouest" if dx < -seuil else "est" if dx > seuil else ""))) or "centre"


def objets_de(plan, q):
    """« Autel (nord), 3 × Colonne, Tapis (centre) » : ce que le joueur voit dessiné dans la pièce."""
    groupes = {}
    for cle in ("obstacles", "decors", "reperes"):
        for o in plan.get(cle, []):
            if o["piece"] == q["id"] and o.get("texte"):
                l, h = (o.get("l", 1), o.get("h", 1)) if cle != "reperes" else (0, 0)
                ou = vers_ou((o["x"] + l / 2 - q["x"]) / q["l"] - .5, (o["y"] + h / 2 - q["y"]) / q["h"] - .5, .17)
                groupes.setdefault(o["texte"] + (f" vers {o['vers']}" if o.get("vers") else ""), []).append(ou)
    return ", ".join(f"{len(ou)} × {texte}" if len(ou) > 1 else f"{texte} ({ou[0]})" for texte, ou in groupes.items())


def nommer(q, vues):
    return f"{q.get('nom') or 'passage'} [{q['id']}]" + ("" if q["id"] in vues else " (inconnu du PJ)")


def sorties(plan, pieces, q):
    """[(côté, pièce derrière ou None pour dehors, salles desservies si c'est un passage sans nom)]"""
    sortie = []
    for p in plan.get("portes", []):
        if q["id"] not in (p.get("piece"), *p.get("entre", [])):
            continue
        d = placer_porte(p, pieces)
        cote = ("est" if d["x"] > q["x"] + q["l"] / 2 else "ouest") if d["sens"] == "v" else ("sud" if d["y"] > q["y"] + q["h"] / 2 else "nord")
        if p.get("piece"):
            sortie.append((cote, None, []))
            continue
        autre = pieces[next(i for i in p["entre"] if i != q["id"])]
        suite = [pieces[i] for i in voisines(plan, autre["id"]) if i != q["id"]] if not autre.get("nom") and q.get("nom") else []
        sortie.append((cote, autre, suite))
    return sortie


def decrire_piece(plan, pieces, q, vues):
    vers = " ; ".join(f"{cote} : " + (nommer(a, vues) + (f", vers {', '.join(nommer(x, vues) for x in suite)}" if suite else "") if a else "dehors")
                      for cote, a, suite in sorties(plan, pieces, q))
    return (f"{nommer(q, vues)}, {q['l']:g} × {q['h']:g}" + (f", {q['sol']}" if q.get("sol") else "")
            + f". Objets : {objets_de(plan, q) or 'aucun'}. Sorties : {vers or 'aucune'}.")


def resumer_piece(plan, pieces, q, vues):
    """Une ligne courte, pour relire tout un plan."""
    vers = ", ".join(f"{cote} {'/'.join(x['id'] for x in suite) or a['id']}" if a else f"{cote} dehors" for cote, a, suite in sorties(plan, pieces, q))
    objets = re.sub(r" \([a-z-]+\)(?=,|$)", "", objets_de(plan, q))
    return f"- {'' if q['id'] in vues else '? '}{q['id']} ({q.get('nom') or 'passage'}) {q['l']:g}×{q['h']:g} {q.get('sol', '')} : {objets or 'vide'} → {vers or 'aucune sortie'}"


def decrire(c, ident, piece=None, tout=False):
    """Ce que le joueur a sous les yeux, et ce que le MJ sait de plus : la pièce du PJ, ou tout le plan. "" sans plan."""
    secret, public = chemins_plan(c, ident)
    plan = lire_json(secret)
    if not plan:
        return ""
    pieces, vu = {q["id"]: q for q in plan["pieces"]}, lire_json(public) or {}
    vues, ici = {q["id"] for q in vu.get("pieces", [])}, piece or vu.get("ici")
    lignes = [f"Plan de {ident}, {len(vues & set(pieces))} pièces découvertes sur {len(pieces)} (le reste est SECRET)."]
    if tout:
        lignes.append("Chaque pièce : objets → sorties. « ? » : inconnue du PJ.")
        lignes += [resumer_piece(plan, pieces, q, vues) for q in plan["pieces"] if q.get("nom") or len(pieces) < 6]
    if ici in pieces:
        lignes.append(f"Le PJ est ici : {decrire_piece(plan, pieces, pieces[ici], vues)}")
    return "\n".join(lignes)


def lieu_nomme(dossiers, texte):
    """Identifiant du lieu qui a ce nom ou cet identifiant, cherché dans ces dossiers."""
    voulu = str(texte or "").strip().casefold()
    for d in dossiers if voulu else ():
        for f in sorted((d / "lieux").glob("*.json")):
            if f.name.count(".") == 1 and voulu in (f.stem, (lire_json(f).get("nom") or "").strip().casefold()):
                return f.stem


def rappel_scene(c, s):
    """Pour le MJ : ce qui manque pour que la scène ait son plan sur le site. None si elle l'a."""
    ident = s.get("lieu_id")
    if not ident:
        connu = lieu_nomme((c.donnees, c.secrets), s.get("lieu"))
        if connu:
            return f"La scène n'est pas reliée au lieu {connu}, donc sans image ni plan : lieu.py aller {connu}"
        return ("Scène sans plan : ce lieu n'a pas de fiche. Tout en une commande : lieu.py creer ID --nom \"…\" --description \"…\" "
                "--aller --plan - <<'FIN' (modèle : lieu.py --help). Seul un trajet sans arrêt s'en passe.")
    secret, public = chemins_plan(c, ident)
    if not secret.exists() and (c.donnees / "lieux" / f"{ident}.ville.json").exists():
        return   # en chemin d'un quartier à l'autre : la carte de la ville en tient lieu
    if not secret.exists():
        return f"Scène sans plan. Le dessiner maintenant, à la taille du lieu : lieu.py plan {ident} - <<'FIN' (modèle : lieu.py --help)"
    if not (lire_json(public) or {}).get("ici"):
        return f"Le plan de la scène est encore caché au joueur : lieu.py aller {ident} --piece PIECE"


# ---------- Réglages du jeu ----------
class Reglage:
    """Clé « plan » de jeu.json. Un jeu qui ne déclare rien joue en zones."""

    def __init__(self, jeu):
        r = jeu.manifeste.get("plan") or {}
        self.mode = r.get("mode", "zones")
        self.case, self.unite = r.get("case", 1), r.get("unite", "cases")
        self.diagonales = r.get("diagonales", "simple")
        self.vitesse, self.vitesse_defaut = r.get("vitesse"), r.get("vitesse_defaut")
        if self.mode not in ("zones", "cases") or self.diagonales not in DIAGONALES or not self.case > 0:
            raise Erreur("jeu.json, « plan » : mode « zones » ou « cases », case > 0, "
                         f"diagonales parmi {', '.join(DIAGONALES)}.")

    @property
    def cases(self):
        return self.mode == "cases"

    def mesure(self, cases):
        return f"{cases * self.case:g}".replace(".", ",") + f" {self.unite}"

    def en_cases(self, distance):
        """Nombre de cases entières dans une distance : « 9 m », « 9,5 » ou 9."""
        m = re.match(r"\s*(\d+(?:[.,]\d+)?)", str(distance))
        return floor(float(m[1].replace(",", ".")) / self.case + 1e-9) if m else None


# ---------- Zones ----------
def voisines(plan, piece):
    """Pièces reliées par une porte, dans l'ordre du plan."""
    sortie = []
    for p in plan.get("portes", []):
        if piece in p.get("entre", []):
            sortie += [i for i in p["entre"] if i != piece and i not in sortie]
    return sortie


# ---------- Cases ----------
class Grille:
    """Cases praticables d'un plan, ou des seules pièces données. Une case se nomme par son coin haut gauche."""

    def __init__(self, plan, diagonales="simple", seulement=None):
        pieces = verifier_plan(plan)
        for q in pieces.values():
            if any(q[k] != int(q[k]) for k in ("x", "y", "l", "h")):
                raise Erreur(f"Plan en cases : x, y, l et h de la pièce {q['id']} doivent être des nombres entiers.")
        if sum(q["l"] * q["h"] for q in pieces.values()) > CASES_MAX:
            raise Erreur(f"Plan trop grand pour un combat : {CASES_MAX} cases au plus, et 1 unité = 1 case.")
        self.diagonales, self.sol, self.obstacles, self.passages = diagonales, {}, set(), set()
        for q in pieces.values():
            for x in range(int(q["x"]), int(q["x"] + q["l"])):
                for y in range(int(q["y"]), int(q["y"] + q["h"])):
                    if dedans(q, x + .5, y + .5):
                        self.sol[x, y] = q["id"]
        for o in plan.get("obstacles", []):
            self.obstacles |= set(self.cases_de(o))
        for p in plan.get("portes", []):
            if "entre" not in p:
                continue
            d = centrer_porte(placer_porte(p, pieces))
            if d.get("ouvert"):   # tout le côté commun : on passe partout, en biais aussi
                v, w = ("y", "x") if d["sens"] == "v" else ("x", "y")
                rang, debut, fin = int(d[w]), int(d[v] - d["long"] / 2), int(d[v] + d["long"] / 2)
                case = (lambda r, k: (r, k)) if d["sens"] == "v" else (lambda r, k: (k, r))
                for k in range(debut, fin):
                    for j in (k - 1, k, k + 1):
                        if debut <= j < fin:
                            self.passages |= {(case(rang - 1, k), case(rang, j)), (case(rang, j), case(rang - 1, k))}
                continue
            x, y = floor(d["x"]), floor(d["y"])
            a, b = ((x - 1, y), (x, y)) if d["sens"] == "v" else ((x, y - 1), (x, y))
            if {a, b} & self.obstacles:
                raise Erreur(f"Un obstacle bouche la porte entre {p['entre'][0]} et {p['entre'][1]} : le déplacer.")
            for i in p["entre"]:   # le seuil d'une pièce ronde fait partie de son sol
                q = pieces[i]
                self.sol[next(k for k in (a, b) if q["x"] <= k[0] < q["x"] + q["l"] and q["y"] <= k[1] < q["y"] + q["h"])] = i
            self.passages |= {(a, b), (b, a)}
        if seulement is not None:
            self.sol = {k: i for k, i in self.sol.items() if i in seulement}

    @staticmethod
    def cases_de(o):
        """Cases touchées par un obstacle, même en partie."""
        return [(x, y) for x in range(floor(o["x"]), ceil(o["x"] + o.get("l", 1)))
                for y in range(floor(o["y"]), ceil(o["y"] + o.get("h", 1)))]

    def libre(self, case):
        return case in self.sol and case not in self.obstacles

    def contact(self, a, b):
        """Deux cases côte à côte, sans mur entre elles."""
        return (a, b) in self.passages or (a != b and self.sol.get(a) == self.sol.get(b) is not None
                                           and max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1)

    def autour(self, case):
        x, y = case
        return [k for k in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) if self.libre(k) and self.contact(case, k)]

    def pas(self, a):
        """(case, en diagonale) à un pas de a. Une diagonale ne coupe ni un mur ni l'angle d'un obstacle."""
        for b in self.autour(a):
            diagonale = a[0] != b[0] and a[1] != b[1]
            if not diagonale:
                yield b, False
            elif self.diagonales != "interdites" and self.libre((a[0], b[1])) and self.libre((b[0], a[1])):
                yield b, True

    def explorer(self, depart, bloquees=(), limite=inf, parite=0):
        """{case: distance en cases} de tout ce qu'on peut atteindre. `chemin` donne ensuite le détail."""
        bloquees, file, self.faits, self.arrivees = set(bloquees), [(0, parite, depart, None)], {}, {}
        while file:
            cout, k, case, avant = heapq.heappop(file)
            if (case, k) in self.faits:
                continue
            self.faits[case, k] = (cout, avant)
            self.arrivees.setdefault(case, (case, k))
            for b, diagonale in self.pas(case):
                # « une-sur-deux » : la deuxième, la quatrième… comptent double. k retient où l'on en est.
                prix = 1 + k if diagonale and self.diagonales == "une-sur-deux" else 1
                suivant = (b, 1 - k if diagonale else k)
                if b not in bloquees and suivant not in self.faits and cout + prix <= limite:
                    heapq.heappush(file, (cout + prix, suivant[1], b, (case, k)))
        return {case: self.faits[etat][0] for case, etat in self.arrivees.items()}

    def chemin(self, case):
        """[(case, distance, parité), …] du départ à cette case, d'après la dernière exploration."""
        etapes, etat = [], self.arrivees[case]
        while etat:
            cout, avant = self.faits[etat]
            etapes.append((etat[0], cout, etat[1]))
            etat = avant
        return etapes[::-1]
