"""Dés et contrôles de Shadowrun (quatrième édition, édition anniversaire). Règles : regles/REGLES.md.

Une réserve de d6 : 5 et 6 sont des succès. La moitié de 1 : complication ; sans aucun succès, échec critique.
Un trait se lit sur la fiche : « Pistolets » (son attribut s'ajoute), « Force+Escalade », « Volonté+Charisme ».
Les blessures sont déjà retirées. Autres traits lus : Initiative, Surprise, Encaissement, Encaissement impact, Drain,
Sang-froid, Jauger les intentions, Mémoire, Soulever.

  test --bonus Infiltration [--seuil 2] [--mod pluie:-1] [--limite 4]
  oppose --a Infiltration --b garde/Perception                 égalité : B l'emporte
  etendu --bonus Crochetage --seuil 8 --intervalle "1 tour"    jets répétés, un dé de moins à chaque fois
  pirater --bonus Piratage+Exploitation --pare-feu 4 --analyse 3 --furtivite 4 [--acces securite|admin]
  initiative --bonus Initiative                                score à donner à combat.py round
  attaque --arme "Ares Predator" --contre garde-1 [--rafale courte|longue|auto] [--large] [--vise 2] [--ignore-armure]
  sort --bonus "Lancement de sorts" --sort "Éclair mana" --puissance 5 [--contre garde-1] [--seuil N] [--surplus N] [--contresort N]
  esprit invoquer --bonus Invocation --puissance 4             aussi : lier, bannir (--lieur MAGIE si l'esprit est lié)
  cyber --bonus Cybercombat+Attaque --b 8 --degats 4 --encaissement 7      combat matriciel, dommages à reporter
  encaisser --bonus "Encaissement impact" --armure-valeur 4 --degats "6P(chute)"   chute, grenade, incendie…
  stabiliser [QUI] [--aide "Marla:7"]                          un mourant : il perd une case, ou on le soigne
  chance --bonus Chance [--relance 6]                          après un jet : dés de Chance en plus, ou manqués relancés
  budget [QUI]                                                 points de création d'une fiche

--chance (avant le jet) : ajoute l'attribut Chance, les 6 se relancent, et le point part tout seul.
--chance-b defense|encaisser : la même chose pour la cible.
"""
import argparse
import math
import re
from pathlib import Path

from commun import Campagne, Erreur, de, ecrire_json, positif, score, trouver_nom
from tactique import arme_de, plat

CARACS = {"constitution": "Constitution", "agilite": "Agilité", "reaction": "Réaction", "force": "Force",
          "charisme": "Charisme", "intuition": "Intuition", "logique": "Logique", "volonte": "Volonté"}
# Attributs hors de 1-6, dans l'ordre de CARACS puis Chance ; coût en points de création.
_BASE = {k: (1, 6) for k in [*CARACS, "chance"]}
METATYPES = {
    "Humain": (0, {**_BASE, "chance": (2, 7)}),
    "Ork": (20, {**_BASE, "constitution": (4, 9), "force": (3, 8), "charisme": (1, 5), "logique": (1, 5)}),
    "Nain": (25, {**_BASE, "constitution": (2, 7), "reaction": (1, 5), "force": (3, 8), "volonte": (2, 7)}),
    "Elfe": (30, {**_BASE, "agilite": (2, 7), "charisme": (3, 8)}),
    "Troll": (40, {**_BASE, "constitution": (5, 10), "agilite": (1, 5), "force": (5, 10), "charisme": (1, 4),
                   "intuition": (1, 5), "logique": (1, 5)}),
}
# Compétence : attribut associé. « ! » : impossible sans l'avoir apprise.
COMPETENCES = {
    "agilite": "Armes automatiques, Armes contondantes, Armes de jet, Armes de mêlée exotiques, Armes de tir exotiques, Armes lourdes, "
               "Artillerie, Combat à mains nues, Crochetage, Escamotage, Évasion, Fusils, Gymnastique, Infiltration, Lames, Pistolets, Tir à l'arc",
    "reaction": "Esquive, Pilotage (terrestre), Pilotage (aquatique), !Pilotage (aérien), !Pilotage (anthroforme), !Pilotage (exotique)",
    "constitution": "Parachutisme, Plongée", "force": "Course, Escalade, Natation",
    "charisme": "Enseignement, Escroquerie, Étiquette, Intimidation, Leadership, Négociation",
    "intuition": "!Perception astrale, Artisanat, Déguisement, Filature, Orientation, Perception, Pistage",
    "logique": "Armurerie, !Arcanes, !Chimie, Cybercombat, !Cybertechnologie, Démolition, !Électronique, !Enchantement, Falsification, "
               "!Guerre électronique, Informatique, !Logiciels, !Mécanique, !Médecine, Piratage, Premiers secours, Recherche de données",
    "volonte": "!Combat astral, Survie",
    "magie": "!Bannissement, !Contresort, !Invocation, !Lancement de sorts, !Lien, !Magie rituelle",
    "resonance": "!Compilation, !Décompilation, !Inscription",
}
ATTRIBUT = {n.strip().lstrip("!"): k for k, t in COMPETENCES.items() for n in t.split(", ")}
SANS_DEFAUT = {n.strip()[1:] for t in COMPETENCES.values() for n in t.split(", ") if n.strip().startswith("!")}
MELEE = ("Armes contondantes", "Armes de mêlée exotiques", "Combat à mains nues", "Lames")
DERIVES = {"Surprise": ("reaction", "intuition"), "Sang-froid": ("charisme", "volonte"), "Jauger les intentions": ("charisme", "intuition"),
           "Mémoire": ("logique", "volonte"), "Soulever": ("constitution", "force")}
# Portées en mètres : courte, moyenne, longue, extrême. « F » : multiplié par la Force.
PORTEES = {
    "taser": (5, 10, 15, 20), "pistolet léger": (5, 15, 30, 50), "pistolet lourd": (5, 20, 40, 60), "mitraillette": (10, 40, 80, 150),
    "fusil d'assaut": (50, 150, 350, 550), "shotgun chevrotine": (10, 25, 40, 60), "shotgun balle": (10, 40, 80, 150),
    "fusil de sport": (100, 250, 500, 750), "fusil de précision": (150, 350, 800, 1500), "mitrailleuse légère": (75, 200, 400, 800),
    "mitrailleuse": (80, 250, 750, 1200), "canon d'assaut": (100, 300, 750, 1500), "lance-grenades": (50, 100, 150, 500),
    "arc": ("F", 1, 10, 30, 60), "arbalète légère": (6, 24, 60, 120), "arbalète moyenne": (9, 36, 90, 150), "arbalète lourde": (15, 45, 120, 180),
    "couteau de jet": ("F", 1, 2, 3, 5), "shuriken": ("F", 1, 2, 5, 7), "grenade": ("F", 2, 4, 6, 10), "souffle": (5, 10, 15, 20),
}
RAFALES = {"courte": (3, 2), "longue": (6, 5), "auto": (10, 9)}      # balles, puis dommages en plus et recul


# ---------- Calculs, sans hasard donc testables ----------
def lire_degats(texte):
    """« 5P », « 6E(e) », « 8P(feu) » : (nombre, "P" ou "E", élément ou None)."""
    m = re.fullmatch(r"(\d{1,2})\s*([PEpe])\s*(?:\((e|f|feu|acide|froid|chute)\))?", str(texte))
    if not m:
        raise Erreur("Dommages attendus : 5P (physiques), 6E (étourdissants), 6E(e) (électricité), 9P(f) (fléchettes), 4P(feu), 6P(chute)…")
    return int(m[1]), m[2].upper(), m[3]


def lire_pa(texte):
    """Pénétration d'armure : « -1 », « 5 », ou « moitié »."""
    if plat(texte) in ("moitie", "-moitie"):
        return "moitié"
    if not re.fullmatch(r"[+-]?\d+", str(texte)):
        raise Erreur("Pénétration d'armure attendue : -1, 5 ou moitié.")
    return int(texte)


def armure_percee(armure, pa):
    return math.ceil(armure / 2) if pa == "moitié" else max(0, armure + (pa if armure else min(pa, 0)))


def drain(puissance, mod, surplus=0):
    return max(1, puissance // 2 + mod + surplus)


def portee(categorie, distance, force=1):
    """Malus de portée, ou Erreur au-delà."""
    p = PORTEES[categorie]
    if p[0] == "F":
        p = [n * force for n in p[1:]]
    for maxi, malus in zip(p, (0, -1, -3, -6)):
        if distance <= maxi:
            return malus
    raise Erreur(f"Hors de portée : {p[3]} m au plus, la cible est à {distance:g} m. Pas de jet.")


def recul(balles, deja, compensation):
    """(malus de cette action, recul accumulé dans la phase). La compensation sert une seule fois par phase."""
    n = {1: 0, 3: 2, 6: 5, 10: 9}[balles] + (1 if deja is not None else 0)
    avant = deja or 0
    return max(0, avant + n - compensation) - max(0, avant - compensation), avant + n


def moniteur(attribut):
    return 8 + math.ceil(attribut / 2)


# ---------- Fiches ----------
def carac(f, nom):
    if nom == "chance":
        return (f.get("chance") or {}).get("max", 0)
    if nom in ("magie", "resonance"):
        return f.get(nom) or 0
    return (f.get("caracs_augmentees") or {}).get(nom) or f.get("caracs", {}).get(nom, 0)


def perdues(f, piste):
    m = f.get(piste) or {}
    return max(0, m.get("max", 0) - m.get("actuels", m.get("max", 0)))


def blessures(f):
    """Malus : un dé par tranche de trois cases, sur chaque moniteur."""
    ignore = f.get("douleur_ignoree") or 0
    n = 0
    for piste in ("physique", "etourdissant"):
        n += max(0, perdues(f, piste) - ignore) // 3
    return n


def niveau(f, nom):
    """Niveau d'une compétence ; None si elle manque."""
    return (f.get("competences") or {}).get(nom)


def presentation(f):
    phys, etou = f.get("physique") or {}, f.get("etourdissant")
    if not phys:
        return {}
    if phys.get("actuels", 1) <= 0:
        sous, con = phys.get("debordement", 0), carac(f, "constitution")
        if not etou:
            return {"alerte": "Hors de combat"}
        if sous > con:
            return {"alerte": "Mort"}
        if phys.get("stable"):
            return {"alerte": f"Inconscient, stable : {sous} case(s) au-delà du moniteur"}
        return {"alerte": f"Mourant : {sous} case(s) au-delà du moniteur, mort après {con}"}
    if etou and etou.get("actuels", 1) <= 0:
        return {"alerte": "Inconscient"}
    n = blessures(f)
    return {"alerte": f"Blessé : -{n} dé(s) à toutes ses actions"} if n else {}


def agit(f):
    return (f.get("physique") or {}).get("actuels", 1) > 0 and (f.get("etourdissant") or {}).get("actuels", 1) > 0


def chute(f):
    phys = f.get("physique") or {}
    if phys.get("actuels", 1) > 0 or not f.get("etourdissant"):
        return []
    con, chance = carac(f, "constitution"), (f.get("chance") or {}).get("max", 0)
    if phys.get("debordement", 0) > con:
        return ["Mort." + (" Brûler un point de Chance, définitivement, permet d'y échapper : le proposer avant de raconter." if chance else "")]
    if phys.get("stable"):
        return ["Inconscient mais stable : son état ne s'aggrave plus."]
    return [f"Mourant, inconscient : une case de plus tous les {con} tours de combat (« des.py stabiliser QUI »), jusqu'à "
            "« des.py stabiliser QUI --aide \"Nom:réserve\" » (Premiers secours ou Médecine + Logique, seuil 2). L'outil écrit la fiche."]


def initiative(f):
    """Les blessures baissent le score ; à égalité, Chance, puis Réaction."""
    return -blessures(f), carac(f, "chance") * 10 + carac(f, "reaction")


def apres_experience(f):
    """La réputation de rue suit le karma total (p. 265)."""
    f["reputation"] = (f.get("karma_total") or 0) // 10
    return [f"Réputation de rue : {f['reputation']}. Karma à dépenser avec le joueur (REGLES.md, section 10)."]


def guerison_rapide(f):
    """Le trait donne 2 dés, le pouvoir d'adepte un par niveau."""
    mods = []
    for liste in ("traits", "pouvoirs"):
        for x in f.get(liste) or []:
            m = re.match(r"guerison rapide\D*(\d*)", plat(x.get("nom", "")))
            if m:
                mods.append(("guérison rapide", 2 if liste == "traits" else int(x.get("niveau") or m[1] or 1)))
    return mods


def recuperer(f, r):
    """Guérison par le repos et Chance (p. 74 et 252). Seules comptent les heures et les journées entières de repos."""
    c, v = carac(f, "constitution"), carac(f, "volonte")
    mods = guerison_rapide(f) + r.mods
    for piste, pas, nom, n in (("etourdissant", 60, "Constitution + Volonté", c + v), ("physique", 1440, "Constitution × 2", 2 * c)):
        if not r.lu(piste) or not perdues(f, piste):
            r.oublier(piste)
            continue
        if piste == "physique" and perdues(f, "etourdissant"):
            break                    # l'étourdissant d'abord
        attente = r.memo.setdefault("attente", {})
        for _ in range(r.periodes(piste, pas, r.repos)):
            if not perdues(f, piste):
                break
            if attente.get(piste):   # complication au jet précédent : ce repos-ci compte pour rien
                attente[piste] -= 1
                continue
            j = jet((nom, n), mods)
            r.changer(piste, min(j["succes"], perdues(f, piste)))
            r.jet("test", "Récupération" if piste == "etourdissant" else "Guérison", j, texte_jet(j))
            if j["critique"]:
                r.dire("échec critique : la blessure s'aggrave, à décider (p. 252)")
            if j["complication"]:
                attente[piste] = 1
    if r.nuits:
        r.remplir("chance")


def controler(f):
    err = [f"caracs.{n} absente ou incorrecte" for n in CARACS
           if not isinstance(f.get("caracs", {}).get(n), int) or not 0 <= f["caracs"][n] <= 60]
    arm = f.get("armure") or {}
    if not all(isinstance(arm.get(k), int) and arm[k] >= 0 for k in ("balistique", "impact")):
        err.append("armure : balistique et impact attendues")
    if arm.get("durcie") not in (None, "physique", "magie"):
        err.append("armure.durcie : physique (drone, véhicule) ou magie (esprit)")
    if f.get("type") == "pj":
        if f.get("metatype") not in METATYPES:
            err.append(f"metatype : {', '.join(METATYPES)}")
        for k in ("physique", "etourdissant", "chance"):
            if not isinstance((f.get(k) or {}).get("max"), int):
                err.append(f"{k}.max : nombre attendu")
        if not isinstance(f.get("essence"), (int, float)) or not 0 <= f["essence"] <= 6:
            err.append("essence : de 0 à 6")
    for n in f.get("competences") or {}:
        if n not in ATTRIBUT:
            err.append(f"compétence inconnue : {n} (connaissances et langues ont leur propre champ)")
    for a in f.get("armes", []):
        try:
            lire_degats(a.get("degats", ""))
            lire_pa(a.get("pa", 0))
        except Erreur as e:
            err.append(f"arme {a.get('nom', '?')} : {e}")
        if "des" not in a and a.get("competence") not in ATTRIBUT:
            err.append(f"arme {a.get('nom', '?')} : competence inconnue, ou des (réserve) manquant")
        if a.get("portees") and a["portees"] not in PORTEES:
            err.append(f"arme {a.get('nom', '?')} : portees parmi {', '.join(PORTEES)}")
    for a in f.get("sorts") or []:
        if plat(a.get("nom", "")) not in {plat(n) for n in table_sorts()}:
            err.append(f"sort inconnu de regles/magie.md et extensions.md : {a.get('nom', '?')}")
    return err


# ---------- Points de création ----------
def budget(f):
    """[(poste, points)] d'une fiche, d'après ses valeurs naturelles."""
    cout, bornes = METATYPES[f["metatype"]]
    postes = [("Métatype", cout)]

    def attribut(k, v):
        mini, maxi = bornes[k]
        if not mini <= v <= maxi:
            raise Erreur(f"{k} : de {mini} à {maxi} pour ce métatype.")
        return 10 * (v - mini) + (15 if v == maxi else 0)
    postes.append(("Attributs", sum(attribut(k, f["caracs"][k]) for k in CARACS)))
    postes.append(("Chance", attribut("chance", f["chance"]["max"])))
    for k in ("magie", "resonance"):
        if f.get(k):
            postes.append((k.capitalize(), 10 * (f[k] - 1) + (15 if f[k] == 6 else 0)))
    groupes = f.get("groupes") or {}
    seules = sum(v for n, v in (f.get("competences") or {}).items() if not any(n in g["competences"] for g in groupes.values()))
    postes.append(("Compétences", 4 * seules + sum(10 * g["niveau"] for g in groupes.values()) + 2 * len(f.get("specialisations") or {})))
    savoir = sum((f.get("connaissances") or {}).values()) + sum(v for v in (f.get("langues") or {}).values() if isinstance(v, int))
    gratuit = 3 * (f["caracs"]["logique"] + f["caracs"]["intuition"])
    postes.append(("Connaissances en plus", 2 * max(0, savoir - gratuit)))
    postes.append(("Traits", sum(t.get("pc", 0) for t in f.get("traits") or [])))
    postes.append(("Sorts", 3 * len(f.get("sorts") or [])))
    postes.append(("Équipement", math.ceil((f.get("nuyens_depenses") or 0) / 5000)))
    postes.append(("Contacts", sum(c["connexion"] + c["loyaute"] for c in f.get("contacts") or [])))
    return postes


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "oppose", "etendu", "pirater", "initiative", "attaque", "sort", "esprit", "cyber", "encaisser", "chance")
COMMANDES_DEUX = ("oppose",)
MODS = {"oppose": ("--mod-a", "--mod-b"), "initiative": (None, None), "encaisser": (None, None), "chance": (None, None)}


def reserve_competence(f, nom, seule=True):
    """Dés d'une compétence : son attribut (si elle est seule) et son niveau, -1 par défaut."""
    n = niveau(f, nom)
    if n is None:
        if nom in SANS_DEFAUT:
            raise Erreur(f"{nom} : impossible sans avoir appris cette compétence. Pas de jet.")
        n = -1
    return n + (carac(f, ATTRIBUT[nom]) if seule else 0)


def attribut_drain(f):
    return {"chamanique": "charisme", "hermetique": "logique"}.get(plat(f.get("tradition") or ""), "charisme" if f.get("resonance") else "logique")


def valeur(f, nom):
    fixes = {n: sum(carac(f, k) for k in ks) for n, ks in DERIVES.items()}
    fixes["Surprise"] += f.get("bonus_defense") or 0
    fixes |= {"Initiative": f.get("initiative") or carac(f, "reaction") + carac(f, "intuition")}
    arm = f.get("armure") or {}
    plus = carac(f, "constitution") + (f.get("bonus_encaissement") or 0)
    resiste = {"Encaissement": plus + arm.get("balistique", 0), "Encaissement impact": plus + arm.get("impact", 0),
               "Drain": carac(f, "volonte") + carac(f, attribut_drain(f))}
    attributs = {**CARACS, "chance": "Chance", **({"magie": "Magie"} if f.get("magie") else {}), **({"resonance": "Résonance"} if f.get("resonance") else {})}
    attributs = {v: k for k, v in attributs.items()}
    armes = {a["nom"]: a for a in f.get("armes", [])}
    siens = [*attributs, *(f.get("competences") or {}), *(f.get("programmes") or {}), *(f.get("matrice") or {}), *(f.get("connaissances") or {})]
    total, noms, seul = 0, [], "+" not in nom
    for morceau in [m.strip() for m in nom.split("+")]:
        if seul and plat(morceau) in {plat(n) for n in [*fixes, *resiste]}:
            n = trouver_nom([*fixes, *resiste], morceau)
            if n in resiste or n == "Initiative":       # ni l'un ni l'autre ne souffre des blessures ici
                return n, resiste.get(n, fixes.get(n))
            total, noms = fixes[n], [n]
            continue
        try:
            n = trouver_nom([*siens, *(armes if seul else [])], morceau)
        except Erreur:
            n = trouver_nom(list(ATTRIBUT), morceau)
        if n in attributs:
            total += carac(f, attributs[n])
        elif n in ATTRIBUT:
            total += reserve_competence(f, n, seul)
        elif n in armes:
            total += reserve_arme(f, armes[n])
        else:
            total += next(d[n] for d in (f.get("programmes") or {}, f.get("matrice") or {}, f.get("connaissances") or {}) if n in d)
            if seul and n in (f.get("connaissances") or {}):
                total += carac(f, "logique")
        noms.append(n)
    m = blessures(f)
    return " + ".join(noms) + (f", blessures -{m}" if m else ""), max(0, total - m)


def reserve_arme(f, a):
    n = a["des"] if "des" in a else reserve_competence(f, a["competence"])
    return n + (2 if a.get("specialisation") else 0)


def chargeur(a):
    return a.get("munitions") or f"Chargeur ({a['nom']})"


def arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    m = blessures(f)
    r = ["--bonus", f"{a['nom']}{f', blessures -{m}' if m else ''}:{max(0, reserve_arme(f, a) - m)}", "--degats", a["degats"], "--pa", str(a.get("pa", 0))]
    if a.get("chargeur"):
        r += ["--chargeur", chargeur(a)]
    if a.get("magique"):
        r += ["--magique"]
    return r + (["--armure", a.get("armure") or "impact"] if a.get("armure") or genre(a) == "melee" else [])


def restes(f):
    """Cases encore libres : « étourdissant:physique ». Un moniteur unique (figurant) compte 0 et la suite va au physique."""
    e, p = f.get("etourdissant"), f.get("physique") or {}
    return f"{e.get('actuels', e.get('max', 0)) if e else 0}:{p.get('actuels', p.get('max', 0))}"


def acteur(f):
    ch = f.get("chance") or {}
    r = ["--chance-des", str(ch.get("max", 0)), "--chance-reste", str(ch.get("actuels", ch.get("max", 0))), "--restes", restes(f)]
    if f.get("magie"):
        r += ["--magie", str(f["magie"]), "--drain", str(carac(f, "volonte") + carac(f, attribut_drain(f)))]
    return r


def cible(f):
    ch, arm = f.get("chance") or {}, f.get("armure") or {}
    r = ["--con-b", str(carac(f, "constitution")), "--vol-b", str(carac(f, "volonte")), "--balistique-b", str(arm.get("balistique", 0)),
         "--impact-b", str(arm.get("impact", 0)), "--restes-b", restes(f), "--rea-b", str(max(0, carac(f, "reaction") - blessures(f))),
         "--chance-des-b", str(ch.get("max", 0)), "--chance-reste-b", str(ch.get("actuels", ch.get("max", 0)))]
    if n := niveau(f, "Contresort"):
        r += ["--contresort", str(n)]
    if n := f.get("bonus_encaissement"):
        r += ["--encaisse-plus", str(n)]
    if arm.get("durcie"):
        r += ["--durcie-b", arm["durcie"]]
    return r


def perte(r):
    return r.get("physique", 0)


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
# Clés propres à ce jeu : dés de défense, défense nulle, Esquive ajoutée, malus de vue (normale, nocturne, thermographique).
CLES = ("esquive", "sans_defense", "defense_totale", "vue")
RISQUE = ("interception", "Quitter le corps à corps, ou passer à 1 m d'un adversaire armé pour la mêlée, permet une interception (attaque gratuite) à")
RECUL = "Une interception qui blesse arrête le mouvement."
ALLONGE = 1.5
_INERTE = {"sans_defense": True, "resume": "aucune défense"}
ETATS = {
    "À terre": {"contre": {"melee": 3}, "note": "se relever : action simple ; ses défenses contre un tir à moins de 5 m perdent 2 dés"},
    "Inconscient": {"interdit": "il est inconscient.", **_INERTE},
    "Paralysé": {"interdit": "il ne peut pas agir.", **_INERTE},
    "Surpris": {"interdit": "surpris, il n'agit pas à cette passe.", **_INERTE},
    "Secoué": {"attaque": -2, "tests": -2, "esquive": -2},
    "Aveuglé": {"attaque": -6, "note": "la vue seule est perdue : ouïe et odorat restent"},
    "Défense totale": {"defense_totale": True, "resume": "son Esquive s'ajoute à ses défenses", "note": "il a dépensé sa prochaine action"},
    "En course": {"attaque": -2, "tests": -2, "esquive": {"distance": 2}},
    "À couvert": {"esquive": {"distance": 4}},
    "À couvert partiel": {"esquive": {"distance": 2}},
    "Immobilisé": {"interdit": "il est maîtrisé : seulement se dégager.", "esquive": -2},
}


def _def(nom, n):
    return {"options": ["--mod-b", f"{nom}:{n}"], "resume": f"défense de la cible {n:+d}"}


CAS = {
    "cible à couvert": _def("abri", 4), "cible à couvert partiel": _def("abri partiel", 2), "cible qui court": _def("elle court", 2),
    "cible en mêlée": _def("elle se bat au contact", -3), "cible en véhicule": _def("véhicule", 3),
    "surprise": {"sans_defense": True, "resume": "la cible ne se défend pas"},
    "en courant": {"attaque": -2, "tests": -2}, "depuis un abri": {"attaque": {"distance": -2}}, "depuis un véhicule": {"attaque": {"distance": -3}},
    "main gauche": {"attaque": -2}, "autre cible": {"attaque": -2},
    "charge": {"attaque": {"melee": 2}}, "position dominante": {"attaque": {"melee": 2}}, "toucher seulement": {"attaque": {"melee": 2}},
    "à l'aveugle": {"attaque": -6, "note": "Intuition au lieu d'Agilité"},
    "obscurité": {"vue": (-6, -6, -3)}, "pénombre": {"vue": (-2, 0, -2)}, "éblouissement": {"vue": (-1, -1, -1)},
    "brume": {"vue": (-2, -1, 0)}, "fumée": {"vue": (-4, -2, -2)}, "fumée thermique": {"vue": (-4, -2, -6)},
}
for _r in CAS.values():
    if "vue" in _r:
        _r["resume"] = "attaque {} ; vision nocturne {} ; thermographique {}".format(*_r["vue"])
ACTIONS = ("Un tour (3 s) : une passe d'initiative, plus celles de ses améliorations (--hors-tour \"passe 2\"). À chaque passe : une action gratuite et deux simples, ou une complexe.",
           "Simple : tirer (coup par coup ou rafale), viser (+1 dé), dégainer, changer de chargeur, se mettre à couvert, se relever.",
           "Complexe : frapper au contact, tir automatique (10 balles), lancer un sort, invoquer, pirater, sprinter, défense totale.")


def genre(a, distance=None):
    return a.get("genre") or ("melee" if a.get("competence") in MELEE else "distance")


def munitions(ctx):
    return (chargeur(ctx.arme), ctx.arme["chargeur"]) if ctx.arme and ctx.arme.get("chargeur") else None


def phase(ctx):
    """[round, passe] : « --hors-tour "passe 2, deuxième tir" » est la passe 2 ; sans numéro, la première."""
    v = ctx.argv
    m = re.search(r"passe\s*(\d)", v[v.index("--hors-tour") + 1]) if "--hors-tour" in v[:-1] else None
    return [ctx.k.d["round"], int(m[1]) if m else 1] if ctx.k else None


def rafale(argv):
    return argv[argv.index("--rafale") + 1] if "--rafale" in argv[:-1] else None


def situation(ctx):
    """Portée, recul, lumière, mêlée, allonge et défenses répétées."""
    r, a, moi = [], ctx.arme or {}, ctx.acteur or {}
    tir = rafale(ctx.argv)
    if ctx.genre == "distance":
        if ctx.distance is not None and a.get("portees") and (m := portee(a["portees"], ctx.distance, carac(moi, "force") or 1)):
            r.append(("moi", "Portée", {"attaque": m}))
        if ctx.distance is not None and ctx.distance <= 1 and ctx.y:
            r.append(("moi", "Bout portant", {"attaque": 2}))
        if any(ctx.combattant(i) is not ctx.y for i in ctx.menacants()) if ctx.x else False:
            r.append(("moi", "Pris au corps à corps", {"attaque": -3}))
        if a.get("modes"):
            modes = {m.strip() for m in a["modes"].split("/")}
            if tir and not modes & {"courte": {"TR", "TA"}, "longue": {"TA"}, "auto": {"TA"}}.get(tir, set()):
                raise Erreur(f"{a['nom']} ne tire pas ainsi : modes {a['modes']}. Pas de jet.")
            vus = (ctx.x or {}).get("recul") or {}
            deja = vus.get("total") if ctx.x and vus.get("phase") == phase(ctx) else None
            malus, total = recul(RAFALES[tir][0] if tir in RAFALES else 1, deja, a.get("recul", 0))
            if ctx.x:
                ctx.x["recul_prevu"] = {"phase": phase(ctx), "total": total}
            if malus:
                r.append(("moi", "Recul", {"attaque": -malus * (2 if a.get("lourde") else 1)}))
    elif tir:
        raise Erreur("--rafale : seulement avec une arme à feu.")
    elif ctx.cible is not None:
        sienne = arme_de(ctx.jeu, ctx.cible, "melee") or {}
        n = (a.get("allonge", 0) + moi.get("allonge", 0)) - (sienne.get("allonge", 0) + ctx.cible.get("allonge", 0))
        if n:
            r.append(("moi", "Allonge", {"attaque": n}))
    vision = plat(" ".join(moi.get("vision") or []))
    for nom, regle in ctx.situations_dites():
        if "vue" in regle and not ctx.ecarte(nom):
            n = max(regle["vue"][0], regle["vue"][1] if "nocturne" in vision else -99, regle["vue"][2] if "thermo" in vision else -99)
            if n:
                r.append(("moi", "Vue gênée", {"attaque": n}))
    return r


def cible_affaiblie(ctx, regles):
    """Réserve de défense de la cible : Réaction contre un tir ; au contact, la meilleure de ses parades ou l'esquive."""
    f = ctx.cible
    if any(x.get("sans_defense") for x in [*regles, *(v for n, v in ctx.situations_dites() if not ctx.ecarte(n))]):
        return ["--b", "sans défense:0"]
    rea, m, choix = carac(f, "reaction"), blessures(f), {"Réaction": 0}
    if ctx.genre == "melee":
        connues = {n: niveau(f, n) for n in ("Esquive", "Combat à mains nues") if niveau(f, n)}
        connues |= {a["competence"]: niveau(f, a["competence"]) or 0 for a in f.get("armes", []) if a.get("competence") in MELEE}
        choix = {f"Réaction + {n}": v for n, v in connues.items()} or {"Réaction, par défaut": -1}
    nom = max(choix, key=choix.get)
    r = ["--b", f"{nom}{f', blessures -{m}' if m else ''}:{max(0, rea + choix[nom] - m)}"]

    def mod(texte, n):
        if n:
            r.extend(["--mod-b", f"{texte}:{n}"])
    mod("vigilance", f.get("bonus_defense") or 0)
    for x in regles:
        e = x.get("esquive")
        mod("état", e.get(ctx.genre, 0) if isinstance(e, dict) else e or 0)
        if x.get("defense_totale"):
            mod("défense totale", niveau(f, "Esquive") or 0)
    deja = (ctx.y or {}).get("defenses") or {}
    if ctx.k and deja.get("round") == ctx.k.d["round"] and not ctx.ecarte("défenses répétées"):
        mod("défenses répétées", -deja["n"])
    return r


def consequences(ctx, f, r):
    """Moniteur étourdissant, chute, électricité, Chance de la cible ; compte ses défenses et le recul du tireur."""
    textes, effets = [], []
    if ctx.commande == "attaque":
        if ctx.y:
            d = ctx.y.get("defenses") or {}
            ctx.y["defenses"] = {"round": ctx.k.d["round"], "n": d.get("n", 0) + 1 if d.get("round") == ctx.k.d["round"] else 1}
        if ctx.x:
            ctx.x.pop("defenses", None)       # il a agi : ses défenses repartent de zéro
            if ctx.x.get("recul_prevu"):
                ctx.x["recul"] = ctx.x.pop("recul_prevu")
    if r.get("chance_b") and f.get("chance"):
        f["chance"]["actuels"] = max(0, f["chance"].get("actuels", 0) - 1)
        textes.append(f"Chance de la cible : {f['chance']['actuels']}/{f['chance']['max']}.")
    m, n = f.get("etourdissant"), r.get("etourdissant", 0)
    if m and n:
        m["actuels"] = max(0, m.get("actuels", m["max"]) - n)
        textes.append(f"Reporté : {n} case(s) étourdissantes, reste {m['actuels']}/{m['max']}. Ne pas le refaire.")
        if not m["actuels"]:
            textes.append("Moniteur étourdissant plein : inconscient, même s'il lui reste des cases physiques.")
            effets.append(("Inconscient", None))
    if r.get("a_terre") and agit(f):
        effets.append(("À terre", None))
    if r.get("electrocute"):
        effets.append(tuple(r["electrocute"]))
    return textes, effets


def couts(a, r):
    """Ce que l'action coûte à celui qui agit : Chance, balles d'une rafale, Drain ou dommages encaissés."""
    d = {}
    if getattr(a, "chance", False):
        d["chance"] = 1
    if getattr(a, "rafale", None) and getattr(a, "chargeur", None):
        d[a.chargeur] = RAFALES[a.rafale][0] - 1
    for piste, n in ((r or {}).get("sur_soi") or {}).items():
        if n:
            d[piste] = n
    return d


# ---------- Jets ----------
def lancer(n, explose=False):
    """n dés ; avec la règle des six, chaque 6 relance un dé."""
    des, reste = [], n
    while reste:
        lot = [de(6) for _ in range(reste)]
        des += lot
        reste = lot.count(6) if explose else 0
    return des


def jet(bonus, mods=(), chance=0, limite=None):
    """Jet de réserve. chance : attribut Chance ajouté avant le jet, 0 si on n'en dépense pas."""
    nom, n = bonus
    base = max(0, n + sum(v for _, v in mods))
    detail = f"{nom} {n}" + "".join(f" {v:+d} ({m})" for m, v in mods)
    if chance:
        detail += f", Chance +{chance}" if base else f", coup de chance : {chance} dé(s)"
    reserve = base + chance
    des = lancer(reserve, bool(chance and base))
    succes = sum(d >= 5 for d in des)
    uns = des[:reserve].count(1)
    complication = bool(reserve) and uns * 2 >= reserve
    j = {"des": des, "reserve": reserve, "succes": succes if limite is None else min(succes, limite), "detail": detail,
         "complication": complication, "critique": complication and not succes}
    if limite is not None and succes > limite:
        j["detail"] += f", {succes} succès limités à {limite}"
    return j


def texte_jet(j):
    s = f"{j['reserve']}d6 ({j['detail']}) {j['des']} : {j['succes']} succès" if j["reserve"] else f"aucun dé ({j['detail']}) : 0 succès"
    return s + (" - ÉCHEC CRITIQUE" if j["critique"] else " - complication" if j["complication"] else "")


def chance_de(a):
    """Dés de Chance ajoutés avant le jet."""
    if not getattr(a, "chance", False):
        return 0
    if not a.chance_reste:
        raise Erreur("Plus de point de Chance à dépenser. Pas de jet.")
    return a.chance_des


def chance_cible(a, quoi):
    if a.chance_b != quoi:
        return 0
    if not a.chance_reste_b:
        raise Erreur("La cible n'a plus de point de Chance. Pas de jet.")
    return a.chance_des_b


def verdict_seuil(j, seuil):
    if seuil is None:
        return {**j, "seuil": None, "reussi": None}
    return {**j, "seuil": seuil, "reussi": j["succes"] >= seuil and not j["critique"], "nets": j["succes"] - seuil}


def faire_test(a):
    r = verdict_seuil(jet(a.bonus, a.mod, chance_de(a), a.limite), a.seuil)
    if a.seuil is None:
        return r, texte_jet(r)
    fin = f"RÉUSSITE, {r['nets']} succès excédentaire(s)" if r["reussi"] else "ÉCHEC"
    return r, f"{texte_jet(r)}\n=> seuil {a.seuil} : {fin}"


def faire_oppose(a):
    ja, jb = jet(a.a, a.mod_a, chance_de(a)), jet(a.b, a.mod_b, chance_cible(a, "defense"))
    nets = ja["succes"] - jb["succes"]
    gagnant = a.nom_a if nets > 0 else a.nom_b
    r = {"noms": [a.nom_a, a.nom_b], "a": ja, "b": jb, "nets": abs(nets), "gagnant": gagnant, "chance_b": bool(a.chance_b)}
    if a.chance_b:
        r["a_reporter"] = f"Chance de {a.nom_b} à retirer : fiche.py ajuster QUI chance=-1"
    return r, f"{a.nom_a} - {texte_jet(ja)}\n{a.nom_b} - {texte_jet(jb)}\n=> {gagnant} l'emporte, {abs(nets)} succès excédentaire(s)" + (" (égalité : au défenseur)" if not nets else "")


def faire_etendu(a):
    total, jets, lignes, maxi = 0, [], [], a.max or a.bonus[1]
    for i in range(max(1, maxi)):
        mods = [*a.mod, *([("essais", -i)] if i else [])]
        if a.bonus[1] + sum(v for _, v in mods) <= 0:
            break
        j = jet(a.bonus, mods, chance_de(a) if not i else 0)
        jets.append(j)
        total += j["succes"]
        if j["complication"] and not j["critique"]:
            j["perdus"] = de(6)
            total = max(0, total - j["perdus"])
        lignes.append(f"{i + 1}. {texte_jet(j)}" + (f", {j['perdus']} succès perdus" if "perdus" in j else "") + f" ; total {total}/{a.seuil}")
        if j["critique"] or total >= a.seuil:
            break
    reussi = total >= a.seuil and bool(jets) and not jets[-1]["critique"]
    duree = f"{len(jets)} × {a.intervalle}" if a.intervalle else f"{len(jets)} intervalle(s)"
    return ({"jets": jets, "total": total, "seuil": a.seuil, "reussi": reussi, "duree": duree},
            "\n".join([*lignes, f"=> {'RÉUSSITE' if reussi else 'ÉCHEC'} en {duree}"]))


def faire_pirater(a):
    """Piratage à la volée : test étendu, et à chaque passe le nœud cherche l'intrus."""
    seuil = a.pare_feu + {"utilisateur": 0, "securite": 3, "admin": 6}[a.acces]
    total, vus, jets, lignes, alerte = 0, 0, [], [], False
    for i in range(a.max or max(1, a.bonus[1])):
        mods = [*a.mod, *([("essais", -i)] if i else [])]
        if a.bonus[1] + sum(v for _, v in mods) <= 0:
            break
        j = jet(a.bonus, mods, chance_de(a) if not i else 0)
        g = jet(("Analyse + Pare-feu", a.analyse + a.pare_feu))
        total, vus = total + j["succes"], vus + g["succes"]
        alerte = alerte or vus >= max(1, a.furtivite)
        jets += [j, g]
        lignes += [f"Passe {i + 1} - {texte_jet(j)} ; total {total}/{seuil}", f"  Le nœud - {texte_jet(g)} ; total {vus}/{max(1, a.furtivite)}"]
        if total >= seuil or j["critique"] or (alerte and a.prudent):
            break
    reussi = total >= seuil
    return ({"jets": jets, "total": total, "seuil": seuil, "reussi": reussi, "alerte": alerte},
            "\n".join([*lignes, f"=> {'ACCÈS OBTENU' if reussi else 'PAS D’ACCÈS'}, compte {a.acces}" + (" ; ALERTE : le nœud a repéré l'intrus" if alerte else " ; sans alerte")]))


def faire_initiative(a):
    j = jet(a.bonus, a.mod, chance_de(a))
    j["score"] = a.bonus[1] + j["succes"]
    return j, f"{texte_jet(j)}\n=> initiative {j['score']} (blessures non comptées : combat.py les retire)"


def repartir(n, genre, restes):
    """Cases à cocher : (étourdissantes, physiques). Ce qui dépasse le moniteur étourdissant devient physique."""
    if genre == "P":
        return 0, n
    e = min(n, restes[0])
    return e, n - e


def nom_cases(e, p):
    morceaux = ([f"{e} étourdissante(s)"] if e else []) + ([f"{p} physique(s)"] if p else [])
    return " et ".join(morceaux) or "aucune"


def encaisse(nom, vd, genre, con, armure, a, sans_ajout=None, chance=0):
    """Jet de résistance : (jet, dommages restants, "P" ou "E"). sans_ajout : valeur comparée à l'armure, sans la rafale."""
    if genre == "P" and (vd if sans_ajout is None else sans_ajout) <= armure:
        genre = "E"
    j = jet((nom, con + armure), a, chance)
    return j, max(0, vd - j["succes"]), genre


def faire_attaque(a):
    base, genre_d, element = a.degats
    if a.b is None:
        raise Erreur("Défense de la cible inconnue : --contre QUI, ou --b Réaction:4 (0 si elle ne se défend pas).")
    plus = RAFALES[a.rafale][1] if a.rafale else 0
    mods, mods_b = list(a.mod), list(a.mod_b)
    if a.vise:
        mods.append(("coup visé", -a.vise))
    pa = a.pa
    if element in ("e", "feu", "acide", "froid"):
        pa = "moitié"
    blindage = armure_percee(a.impact_b if a.armure == "impact" or element else a.balistique_b, pa)
    durcie = a.durcie_b and not (a.durcie_b == "magie" and a.magique)
    if a.durcie_b and not durcie:       # l'immunité d'un esprit aux armes ordinaires est toute son armure
        blindage = 0
    if a.ignore_armure and durcie:
        raise Erreur("Une armure durcie n'a pas de défaut à viser. Pas de jet.")
    if a.ignore_armure:
        mods.append(("viser un défaut de l'armure", -blindage))
        blindage = 0
    if plus and a.large:
        mods_b.append(("rafale large", -plus))
    ja = jet(a.bonus, mods, chance_de(a))
    jb = jet(a.b, mods_b, chance_cible(a, "defense")) if a.b[1] or chance_cible(a, "defense") else jet((a.b[0], 0))
    nets = ja["succes"] - jb["succes"]
    r = {"attaque": ja, "defense": jb, "nets": nets, "touche": nets > 0 and not ja["critique"], "physique": 0, "etourdissant": 0, "chance_b": bool(a.chance_b)}
    lignes = [f"Attaque - {texte_jet(ja)}", f"Défense - {texte_jet(jb)}"]
    if not r["touche"]:
        return r, "\n".join([*lignes, "=> manqué"])
    vd = base + nets + a.vise + sum(v for _, v in a.mod_degats)
    serree = plus if plus and not a.large else 0
    if durcie and vd <= blindage:
        r["touche"] = False
        return r, "\n".join([*lignes, f"=> touché, mais {vd} de dommages ne passent pas une armure durcie de {blindage} : aucun effet"])
    je, reste, genre_f = encaisse("Constitution + armure", vd + serree, genre_d, a.con_b + a.encaisse_plus, blindage, a.mod_encaisse, vd, chance_cible(a, "encaisser"))
    e, p = repartir(reste, genre_f, a.restes_b)
    r |= {"encaisse": je, "vd": f"{vd + serree}{genre_f}", "etourdissant": e, "physique": p, "a_terre": reste >= max(1, min(a.con_b or 1, 10)) and a.durcie_b != "physique"}
    calcul = f"{base}" + "".join(f" {v:+d} ({m})" for m, v in a.mod_degats) + (f" +{a.vise} (visé)" if a.vise else "") + f" +{nets} (nets)" + (f" +{serree} (rafale)" if serree else "")
    lignes += [f"Dommages : {calcul} = {vd + serree}{genre_f}" + (f" ; l'armure ({blindage}) les rend étourdissants" if genre_f != genre_d else f" contre armure {blindage}"),
               f"Encaissement - {texte_jet(je)}", f"=> touché, cases : {nom_cases(e, p)}"]
    if element == "e":
        s = jet(("Constitution + Volonté + demi-impact", a.con_b + a.vol_b + armure_percee(a.impact_b, "moitié")))
        tours = 2 + nets
        r["choc"], r["electrocute"] = s, ("Secoué" if s["succes"] >= 3 else "Paralysé", tours)
        lignes.append(f"Décharge, seuil 3 - {texte_jet(s)} : {'-2 dés' if s['succes'] >= 3 else 'à terre, incapable d’agir'} pendant {tours} tours")
    return r, "\n".join(lignes)


def table_sorts():
    """{nom: {categorie, type, portee, duree, drain, effet}} d'après les tableaux de regles/."""
    if not table_sorts.lus:
        regles = Path(__file__).parent / "regles"
        for ligne in "\n".join((regles / n).read_text(encoding="utf-8") for n in ("magie.md", "extensions.md")).splitlines():
            c = [x.strip() for x in ligne.strip().strip("|").split("|")]
            if ligne.startswith("|") and len(c) == 7 and c[2] in ("P", "M"):
                table_sorts.lus[c[0]] = dict(zip(("categorie", "type", "portee", "duree", "drain", "effet"), c[1:]))
    return table_sorts.lus


table_sorts.lus = {}


def valeur_drain(texte):
    m = re.match(r"P/2\s*(?:([+-])\s*(\d+))?", texte.replace("−", "-"))
    return None if not m else int((m[1] or "+") + (m[2] or "0"))


def resister_drain(a, vd, physique):
    """(jet, texte, cases pour celui qui agit)."""
    if a.drain is None:
        raise Erreur("Réserve de Drain inconnue : lire le lanceur sur sa fiche (--bonus QUI/Invocation), ou --drain N.")
    j = jet(("Drain", a.drain))
    reste = max(0, vd - j["succes"])
    e, p = repartir(reste, "P" if physique else "E", a.restes)
    sur_soi = {"etourdissant": min(e, a.restes[0]), "physique": min(p, a.restes[1])}
    texte = f"Drain {vd}{'P' if physique else 'E'} - {texte_jet(j)}, cases : {nom_cases(e, p)}"
    if p > a.restes[1]:
        texte += f"\nATTENTION : {p - a.restes[1]} case(s) au-delà du moniteur physique : fiche.py ajuster QUI physique=-{p - a.restes[1]}"
    if e and e == a.restes[0]:
        texte += "\nMoniteur étourdissant plein : le lanceur s'évanouit."
    return j, texte, sur_soi


def faire_sort(a):
    sorts = table_sorts()
    nom = trouver_nom(list(sorts), a.sort)
    s, f = sorts[nom], a.puissance
    if a.magie is None:
        raise Erreur("Magie inconnue : lire le lanceur sur sa fiche, ou --magie N.")
    if not 1 <= f <= 2 * a.magie:
        raise Erreur(f"Puissance de 1 à {2 * a.magie} (deux fois la Magie).")
    mod = valeur_drain(s["drain"]) if a.vd is None else None
    if a.vd is None and mod is None:
        raise Erreur(f"Le Drain de ce sort dépend de l'état du sujet ({s['drain']}) : donner --vd N.")
    ja = jet(a.bonus, a.mod, chance_de(a), f)
    r = {"sort": nom, "puissance": f, "jet": ja, "physique": 0, "etourdissant": 0, "chance_b": bool(a.chance_b)}
    lignes, surplus, cat = [f"{nom}, puissance {f} - {texte_jet(ja)}"], 0, plat(s["categorie"])
    if cat.startswith("combat"):
        if a.con_b is None:
            raise Erreur("Sort de combat : --contre QUI, ou --con-b, --vol-b et --rea-b.")
        direct = "direct" in cat.split()
        attribut = ("Volonté", a.vol_b) if s["type"] == "M" else ("Constitution", a.con_b)
        if not direct:
            attribut = ("Réaction", a.rea_b or 0)
        jb = jet((attribut[0] + (" + Contresort" if a.contresort else ""), attribut[1] + a.contresort), a.mod_b, chance_cible(a, "defense"))
        nets = ja["succes"] - jb["succes"]
        r |= {"resiste": jb, "nets": nets, "touche": nets > 0 and not ja["critique"]}
        lignes.append(f"Résistance - {texte_jet(jb)}")
        genre_d = "E" if "etourdissant" in cat else "P"
        if r["touche"]:
            if direct:
                surplus = min(a.surplus, nets)
                reste = f + surplus
            else:
                je, reste, genre_d = encaisse("Constitution + demi-impact", f + nets, genre_d, a.con_b + a.encaisse_plus,
                                            0 if a.durcie_b == "magie" else armure_percee(a.impact_b, "moitié"), a.mod_encaisse, chance=chance_cible(a, "encaisser"))
                r["encaisse"] = je
                lignes.append(f"Encaissement de {f + nets} - {texte_jet(je)}")
            e, p = repartir(reste, genre_d, a.restes_b)
            r |= {"etourdissant": e, "physique": p, "a_terre": reste >= max(1, min(a.con_b or 1, 10))}
            lignes.append(f"=> touché, cases : {nom_cases(e, p)}")
        else:
            lignes.append("=> sans effet")
    else:
        if a.b:
            jb = jet(a.b, a.mod_b)
            r["resiste"], r["nets"] = jb, ja["succes"] - jb["succes"]
            lignes.append(f"Résistance - {texte_jet(jb)}")
        else:
            r["nets"] = ja["succes"] - (a.seuil or 1) + 1
        r["touche"] = r["nets"] > 0 and not ja["critique"]
        lignes.append(f"=> {'le sort prend' if r['touche'] else 'sans effet'}, {ja['succes']} succès" + (f" (seuil {a.seuil})" if a.seuil else "") + f" : {s['effet']}")
        if r["touche"] and plat(s["duree"]).startswith("maint"):
            lignes.append("Sort maintenu : -2 dés à tous les autres jets du lanceur tant qu'il dure.")
    vd = max(1, a.vd + surplus) if a.vd is not None else drain(f, mod, surplus)
    r["drain"], texte, r["sur_soi"] = resister_drain(a, vd, f > a.magie)
    return r, "\n".join([*lignes, texte])


def faire_esprit(a):
    if a.magie is None:
        raise Erreur("Magie inconnue : lire l'invocateur sur sa fiche, ou --magie N.")
    f = a.puissance
    if not 1 <= f <= 2 * a.magie:
        raise Erreur(f"Puissance de 1 à {2 * a.magie} (deux fois la Magie).")
    ja = jet(a.bonus, a.mod, chance_de(a))
    jb = jet(("Esprit", f * 2 if a.action == "lier" else f + a.lieur))
    nets = ja["succes"] - jb["succes"]
    r = {"a": ja, "b": jb, "nets": nets, "reussi": nets > 0 and not ja["critique"]}
    fin = {"invoquer": f"l'esprit vient et doit {nets} service(s), jusqu'au prochain lever ou coucher du soleil",
           "lier": f"l'esprit est lié : {nets} service(s) de plus, sans limite de temps", "bannir": f"l'esprit perd {nets} service(s) ; à zéro, il s'en va"}[a.action]
    r["drain"], texte, r["sur_soi"] = resister_drain(a, max(2, 2 * jb["succes"]), f > a.magie)
    return r, "\n".join([f"{a.action.capitalize()}, puissance {f} - {texte_jet(ja)}", f"Esprit - {texte_jet(jb)}", f"=> {fin if r['reussi'] else 'échec'}", texte])


def faire_cyber(a):
    if a.b is None:
        raise Erreur("--b : Réponse + Pare-feu de la cible.")
    ja, jb = jet(a.bonus, a.mod, chance_de(a)), jet(a.b, a.mod_b)
    nets = ja["succes"] - jb["succes"]
    r = {"a": ja, "b": jb, "nets": nets, "touche": nets > 0, "cases": 0}
    lignes = [f"Attaque - {texte_jet(ja)}", f"Défense - {texte_jet(jb)}"]
    if nets > 0:
        je = jet(("Encaissement", a.encaissement))
        r["encaisse"], r["cases"] = je, max(0, a.degats + nets - je["succes"])
        r["a_reporter"] = f"{r['cases']} case(s) à cocher : moniteur matriciel de l'icone (combat.py toucher, ou fiche), ou celui de l'utilisateur si c'est une CI noire."
        lignes += [f"Encaissement de {a.degats + nets} - {texte_jet(je)}", f"=> touché, {r['cases']} case(s)"]
    else:
        lignes.append("=> manqué")
    return r, "\n".join(lignes)


def faire_encaisser(a):
    vd, genre_d, element = a.degats
    vd += sum(v for _, v in a.mod_degats)
    if vd <= 0:
        raise Erreur("Aucun dommage à encaisser.")
    if a.con_b is not None:
        con, armure = a.con_b + a.encaisse_plus, a.balistique_b if a.armure == "balistique" else a.impact_b
    elif a.bonus:                               # « Encaissement » lu sur la fiche : armure comprise
        con, armure = a.bonus[1], 0
    else:
        raise Erreur("Qui encaisse ? --contre QUI en combat, sinon --bonus QUI/Encaissement.")
    if a.con_b is None:
        if a.armure_valeur is None and (a.pa or genre_d == "P"):
            raise Erreur("Hors combat, donner aussi --armure-valeur N (l'armure seule), pour savoir si les dommages deviennent étourdissants.")
        armure = a.armure_valeur or 0
        con = max(0, con - armure)
    blindage = armure // 2 if element == "chute" else armure_percee(armure, "moitié" if element and element != "f" else a.pa)
    j, reste, genre_f = encaisse("Constitution + armure", vd, genre_d, con, blindage, a.mod)
    restes_ = a.restes_b if a.con_b is not None else a.restes
    e, p = repartir(reste, genre_f, restes_)
    r = {"encaisse": j, "vd": f"{vd}{genre_f}", "a_terre": reste >= max(1, min(con or 1, 10))}
    r |= {"etourdissant": e, "physique": p} if a.con_b is not None else {"sur_soi": {"etourdissant": e, "physique": min(p, restes_[1])}}
    if a.con_b is None and p > restes_[1]:
        r["a_reporter"] = f"{p - restes_[1]} case(s) au-delà du moniteur physique : fiche.py ajuster QUI physique=-{p - restes_[1]}"
    return r, f"Encaissement de {vd}{genre_f} - {texte_jet(j)}\n=> cases : {nom_cases(e, p)}"


def faire_chance(a):
    a.chance = True
    n = chance_de(a)
    des = lancer(a.relance) if a.relance else lancer(n, True)
    s = sum(d >= 5 for d in des)
    quoi = f"{a.relance} dé(s) manqué(s) relancé(s)" if a.relance else f"{n} dé(s) de Chance, les 6 relancés"
    return {"des": des, "succes": s, "reussi": None}, f"{quoi} {des}\n=> {s} succès à AJOUTER au jet précédent, puis refaire son bilan"


def faire_stabiliser(a):
    if a.secret:
        raise Erreur("Ce jet se fait au grand jour : relancer sans --secret.")
    c = Campagne("active")
    chemin, f = c.charger_fiche(a.cible)
    phys, con = f.get("physique") or {}, carac(f, "constitution")
    if phys.get("actuels", 1) > 0 or phys.get("stable") or phys.get("debordement", 0) > con:
        raise Erreur(f"{f['nom']} n'est pas mourant : {presentation(f).get('alerte', 'il tient debout')}.")
    if not a.qui:
        if a.cible != "pj" and not c.fiche_connue(a.cible).exists():
            raise Erreur("Le joueur ne connaît pas ce personnage : dire ce qu'il voit avec --qui \"…\".")
        a.qui = a.aide[0] if a.aide else f["nom"]
    a.raison = a.raison or (f"Stabiliser {f['nom']}" if a.aide else "Entre la vie et la mort")
    if a.aide:
        r = verdict_seuil(jet((a.aide[0], a.aide[1]), a.mod), 2)
        if r["reussi"]:
            phys["stable"] = True
        texte = texte_jet(r) + (" : RÉUSSITE" if r["reussi"] else " : ÉCHEC (nouvel essai : --mod \"essai:-2\")")
    else:
        phys["debordement"] = phys.get("debordement", 0) + 1
        r, texte = {"des": [], "succes": 0, "reussi": None}, f"Son état s'aggrave d'une case ({con} tours ont passé)."
    ecrire_json(chemin, f)
    return r, f"{texte}\n=> {presentation(f)['alerte']}"


def faire_budget(a):
    f = Campagne("active").charger_fiche(a.cible)[1]
    postes = budget(f)
    total = sum(n for _, n in postes)
    return {"postes": dict(postes), "total": total}, "\n".join([*(f"{n} : {v}" for n, v in postes), f"=> {total} points de création sur 400"])


# ---------- Site ----------
def animation(commande, r):
    def groupe(nom, j):
        return {"nom": nom, "faces": 6, "des": [{"v": d, "ok": d >= 5} for d in j["des"]], "texte": f"{j['succes']} succès"}

    def ton(reussi, j, triomphe=False):
        if j.get("critique"):
            return "desastre"
        return "neutre" if reussi is None else ("triomphe" if triomphe else "reussite") if reussi else "echec"

    if commande in ("test", "stabiliser", "chance", "initiative"):
        if commande == "initiative":
            return {"groupes": [groupe("Initiative", r)], "verdict": str(r["score"]), "ton": "neutre"}
        if commande == "chance":
            return {"groupes": [groupe("Chance", r)], "verdict": f"+{r['succes']} succès", "ton": "neutre"}
        if not r["des"]:
            return None
        ok = r.get("reussi")
        verdict = "Échec critique" if r.get("critique") else f"{r['succes']} succès" if ok is None else "Réussite" if ok else "Échec"
        return {"groupes": [groupe("", r)], "verdict": verdict + (", complication" if r.get("complication") and not r.get("critique") else ""),
                "ton": ton(ok, r, r.get("nets", 0) >= 4)}
    if commande == "oppose":
        return {"groupes": [groupe(n, r[c]) for n, c in zip(r["noms"], "ab")], "ton": "neutre", "gagnant": r["gagnant"], "verdict": f"{r['gagnant']} l'emporte"}
    if commande in ("etendu", "pirater"):
        noms = [("Essai" if commande == "etendu" or not i % 2 else "Le nœud") for i in range(len(r["jets"]))]
        fin = f"{'Réussite' if r['reussi'] else 'Échec'}, {r['total']}/{r['seuil']}" + (", alerte" if r.get("alerte") else "")
        return {"groupes": [groupe(n, j) for n, j in zip(noms, r["jets"])], "verdict": fin, "ton": "reussite" if r["reussi"] else "echec"}
    if commande == "budget":
        return None
    cles = {"attaque": "Attaque", "jet": "Sort", "a": "Jet", "defense": "Défense", "resiste": "Résistance", "b": "Opposition",
            "encaisse": "Encaissement", "choc": "Décharge", "drain": "Drain"}
    groupes = [groupe(nom, r[k]) for k, nom in cles.items() if isinstance(r.get(k), dict)]
    premier = next(r[k] for k in ("attaque", "jet", "a", "encaisse") if k in r)
    if commande == "encaisser":
        soi = r.get("sur_soi") or r
        n = soi.get("etourdissant", 0) + soi.get("physique", 0)
        return {"groupes": groupes, "verdict": f"{n} case(s)" if n else "Rien", "ton": "echec" if n else "reussite"}
    ok = r.get("touche", r.get("reussi"))
    cases = r.get("physique", 0) + r.get("etourdissant", 0) + r.get("cases", 0)
    if commande == "esprit":
        verdict = f"{r['nets']} service(s)" if ok else "Échec"
    elif not ok:
        verdict = "Échec critique" if premier.get("critique") else "Manqué" if commande != "sort" else "Sans effet"
    else:
        verdict = f"Touché, {cases} case(s)" if cases or commande != "sort" else "Le sort prend"
    return {"groupes": groupes, "verdict": verdict, "ton": ton(bool(ok), premier, r.get("nets", 0) >= 4)}


# ---------- Commandes ----------
def couple(texte):
    m = re.fullmatch(r"(\d+):(\d+)", texte)
    if not m:
        raise argparse.ArgumentTypeError("étourdissant:physique, par exemple 10:9")
    return int(m[1]), int(m[2])


def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    # Remplis par la lecture des fiches ; à donner à la main seulement pour un figurant sans fiche.
    fiche = argparse.ArgumentParser(add_help=False)
    fiche.add_argument("--chance", action="store_true", help="dépenser un point de Chance avant le jet")
    fiche.add_argument("--chance-b", choices=["defense", "encaisser"], help="la cible dépense un point de Chance")
    for o, defaut in (("--chance-des", 0), ("--chance-reste", 0), ("--chance-des-b", 0), ("--chance-reste-b", 0), ("--magie", None), ("--drain", None),
                      ("--con-b", None), ("--vol-b", 0), ("--rea-b", None), ("--balistique-b", 0), ("--impact-b", 0), ("--contresort", 0)):
        fiche.add_argument(o, type=positif, default=defaut, help="lu sur la fiche")
    for o in ("--restes", "--restes-b"):
        fiche.add_argument(o, type=couple, default=(99, 99), help="cases libres, étourdissant:physique, lues sur la fiche")
    fiche.add_argument("--encaisse-plus", type=int, default=0, help="dés en plus pour encaisser, lus sur la fiche")
    fiche.add_argument("--durcie-b", choices=["physique", "magie"], help="armure durcie, lue sur la fiche ; magie : seulement contre les armes ordinaires")
    fiche.add_argument("--magique", action="store_true", help="arme qui atteint les esprits, lu sur la fiche")
    fiche.add_argument("--chargeur", help="compteur de munitions, lu sur la fiche")

    def ajoute(nom, aide, f, bonus=True):
        s = sp.add_parser(nom, parents=[commun, fiche], help=aide)
        if bonus:
            s.add_argument("--bonus", type=score, required=bonus is True, help="Infiltration, Force+Escalade ou Nom:8")
            s.add_argument("--mod", type=score, action="append", default=[], help="pluie:-1 (répétable)")
        s.set_defaults(f=f)
        return s

    def contre(s):
        s.add_argument("--b", type=score, help="réserve de défense, lue sur la fiche de la cible")
        s.add_argument("--mod-b", type=score, action="append", default=[], help="abri:4 (répétable)")
        s.add_argument("--mod-encaisse", type=score, action="append", default=[], help="pour l'encaissement")

    s = ajoute("test", "test simple", faire_test)
    s.add_argument("--seuil", type=positif)
    s.add_argument("--limite", type=positif, help="nombre maximal de succès")

    s = ajoute("oppose", "test opposé ; égalité : B l'emporte", faire_oppose, bonus=False)
    for c in "ab":
        s.add_argument(f"--{c}", type=score, required=True)
        s.add_argument(f"--mod-{c}", type=score, action="append", default=[])
        s.add_argument(f"--nom-{c}", default=c.upper())

    s = ajoute("etendu", "test étendu, jusqu'au seuil", faire_etendu)
    s.add_argument("--seuil", type=positif, required=True)
    s.add_argument("--intervalle", default="", help="1 tour, 10 minutes, 1 heure…")
    s.add_argument("--max", type=positif, help="nombre de jets permis")

    s = ajoute("pirater", "piratage à la volée d'un nœud", faire_pirater)
    s.add_argument("--pare-feu", type=positif, required=True)
    s.add_argument("--analyse", type=positif, default=0, help="programme Analyse du nœud")
    s.add_argument("--furtivite", type=positif, default=0, help="programme Furtivité du pirate")
    s.add_argument("--acces", choices=["utilisateur", "securite", "admin"], default="utilisateur")
    s.add_argument("--max", type=positif, help="nombre de passes")
    s.add_argument("--prudent", action="store_true", help="s'arrêter à la première alerte")

    ajoute("initiative", "au début de chaque tour de combat", faire_initiative)

    s = ajoute("attaque", "attaque complète : toucher, défense, encaissement", faire_attaque)
    contre(s)
    s.add_argument("--degats", type=lire_degats, required=True, help="5P, 6E(e)")
    s.add_argument("--mod-degats", type=score, action="append", default=[], help="balles explosives:1 (répétable)")
    s.add_argument("--pa", type=lire_pa, default=0, help="-1, 5 ou moitié")
    s.add_argument("--armure", choices=["balistique", "impact"], default="balistique")
    s.add_argument("--rafale", choices=list(RAFALES), help="3, 6 ou 10 balles")
    s.add_argument("--large", action="store_true", help="rafale large : gêne la défense au lieu d'ajouter aux dommages")
    s.add_argument("--vise", type=int, choices=[1, 2, 3, 4], default=0, help="coup visé : autant de dés en moins que de dommages en plus")
    s.add_argument("--ignore-armure", action="store_true", help="coup visé : autant de dés en moins que d'armure")

    s = ajoute("sort", "lancer un sort et résister au Drain", faire_sort)
    contre(s)
    s.add_argument("--sort", required=True, help="nom du sort dans regles/magie.md")
    s.add_argument("--puissance", type=positif, required=True)
    s.add_argument("--seuil", type=positif)
    s.add_argument("--surplus", type=positif, default=0, help="sort direct : succès excédentaires ajoutés aux dommages et au Drain")
    s.add_argument("--vd", type=positif, help="valeur de Drain, si elle ne dépend pas de la puissance")

    s = ajoute("esprit", "invoquer, lier ou bannir un esprit", faire_esprit)
    s.add_argument("action", choices=["invoquer", "lier", "bannir"])
    s.add_argument("--puissance", type=positif, required=True)
    s.add_argument("--lieur", type=positif, default=0, help="bannir un esprit lié : Magie de son maître")

    s = ajoute("cyber", "attaque matricielle", faire_cyber)
    contre(s)
    s.add_argument("--degats", type=positif, required=True, help="indice du programme")
    s.add_argument("--encaissement", type=positif, required=True, help="Système + Armure ; CI noire : Volonté + Filtre de biofeedback")

    s = ajoute("encaisser", "chute, explosion, feu : résister à des dommages", faire_encaisser, bonus="facultatif")
    s.add_argument("--degats", type=lire_degats, required=True)
    s.add_argument("--mod-degats", type=score, action="append", default=[], help="à 3 m:-3")
    s.add_argument("--pa", type=lire_pa, default=0)
    s.add_argument("--armure", choices=["balistique", "impact"], default="impact")
    s.add_argument("--armure-valeur", type=positif, help="hors combat : l'armure comprise dans le trait Encaissement")

    s = ajoute("chance", "après un jet : un point de Chance", faire_chance)
    s.add_argument("--relance", type=positif, default=0, help="nombre de dés sans succès à relancer")

    s = sp.add_parser("stabiliser", parents=[commun], help="un mourant : il s'aggrave, ou on le soigne")
    s.add_argument("cible", nargs="?", default="pj", metavar="QUI")
    s.add_argument("--aide", type=score, metavar="NOM:RÉSERVE", help="Premiers secours ou Médecine + Logique")
    s.add_argument("--mod", type=score, action="append", default=[])
    s.set_defaults(f=faire_stabiliser)

    s = sp.add_parser("budget", parents=[commun], help="points de création d'une fiche")
    s.add_argument("cible", nargs="?", default="pj", metavar="QUI")
    s.set_defaults(f=faire_budget)
