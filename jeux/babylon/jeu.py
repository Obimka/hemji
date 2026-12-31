"""Dés et contrôles de Babylon (https://babylon.terium.org). Règles : regles/REGLES.md.

1D20 inférieur ou égal à caractéristique + compétence (+ spécialisation, métier, difficulté). Marge : total - dé.
Un trait se lit sur la fiche : « Furtivité » (sa caractéristique s'ajoute), « Force+Escalade », « Agilité » seule, une
spécialisation (« Vol à la tire »), une arme. Blessures, points de mort, armure trop lourde et métier sont déjà comptés.
Autres traits lus : Défense, Initiative.

  test --bonus Furtivité [--difficulte difficile] [--mod pluie:-1] [--destin]
  oppose --a Furtivité --b garde/Vigilance                    la plus grande marge l'emporte
  initiative --bonus Initiative [--mod "sort:-3"]             score à donner à combat.py round
  attaque --arme "Hache de guerre" --contre garde-1 [--attaques 2] [--defenses 2] [--feinte] [--charge]
  sort --bonus Vitale --sort Soin --patient pj                nv, coût et effet lus dans regles/magie.md
  sort --bonus Elémentaire --sort "Jet de Lave" --contre garde-1 [--suite]     --suite : autre cible du même sort
  intimider --bonus Intimidation --contre garde-1             aussi : railler --bonus Raillerie
  peur --niveau 9 --bonus Trempe                              malus et durée en minutes
  rage [QUI] [--fin]           Berserker ; --fin : en sortir       endurer [QUI] [--fin]   Dur à Cuire
  medecine --bonus Médecine --patient pj --blessure grave|critique
  guerir [QUI] [--nuit]        Auto-Guérison ; --nuit : six heures de repos
  mediter [QUI] --heures 2     points de magie rendus
  encaisser [QUI] --degats 4D6 [--sans-armure]                chute, feu, piège
"""
import argparse
import re
from collections import namedtuple
from pathlib import Path

from commun import Campagne, Erreur, de, ecrire_json, positif, trouver_nom
from tactique import plat

CARACS = {"agilite": "Agilité", "constitution": "Constitution", "creativite": "Créativité", "empathie": "Empathie", "essence": "Essence",
          "force": "Force", "intelligence": "Intelligence", "perception": "Perception", "presence": "Présence", "rapidite": "Rapidité",
          "volonte": "Volonté"}
COMPETENCES = {
    "agilite": "Acrobatie, Arc / Tir, Arme à 1 main, Deux Armes / Bouclier, Feinte, Furtivité",
    "constitution": "Armure, Beuverie, Course de Fond, Dur à Cuire, Encaisse, Survie",
    "creativite": "Artisanat, Flécherie, Forge Arme, Forge Armure, Tatouage, Tisserant",
    "empathie": "Divination, Dressage, Equitation, Foi, Perception des Emotions, Persuasion",
    "essence": "Elémentaire, Enchantement, Lames, Mentale, Onirique, Vitale, Air, Eau, Feu, Sang, Nécromancie",
    "force": "Arme à 2 mains, Athlétisme, Charge, Destruction, Développement Corporel, Puissance",
    "intelligence": "Cartographie, Erudition, Herboristerie, Langage, Loi, Médecine",
    "perception": "Art de la Guerre, Navigation, Pistage, Recherche, Sixième Sens, Vigilance",
    "presence": "Commerce, Intimidation, Manipulation, Meneur d'hommes, Raillerie, Séduction",
    "rapidite": "Art Martial, Esquive / Parade, Maître d'Armes, Pickpocket / Crochetage, Réflexe de Combat, Sprint",
    "volonte": "Auto-Guérison, Berserker, Méditation, Torturer, Trempe, Volonté de Fer",
}
CARAC = {n: k for k, t in COMPETENCES.items() for n in t.split(", ")}
PHYSIQUES = ("agilite", "constitution", "force", "rapidite")
# Bonus, malus, spécialisation innée (nom, compétence). regles/creation.md
RACES = {
    "Homme-Rat": ({"volonte": 1, "agilite": 1, "force": -1, "presence": -1}, ("Survivant", "Survie")),
    "Homme-Chat": ({"rapidite": 1, "perception": 1, "force": -1, "constitution": -1}, ("Pattes de Velours", "Furtivité")),
    "Homme-Loup": ({"perception": 1, "constitution": 1, "intelligence": -1, "presence": -1}, ("Flair", "Pistage")),
    "Homme-Cornu": ({"force": 2, "intelligence": -2}, ("Furie Bestiale", "Berserker")),
    "Homme-Oiseau": ({"essence": 2, "force": -2}, ("Vol", "Course de Fond")),
    "Homme-Brumeux": ({"presence": 1, "intelligence": 1, "constitution": -2}, ("Rêveur", "Onirique")),
    "Homme-Dragon": ({"creativite": 1, "volonte": 1, "agilite": -1, "rapidite": -1}, ("Force Intérieure", "Volonté de Fer")),
    "Humain": ({}, ("Destin", None)),
}
ORIGINES = {
    "Marche du Rat": ({"constitution": 2, "intelligence": -2}, ("Cavalier Né", "Equitation")),
    "Marche du Chat": ({"perception": 1, "rapidite": 1, "force": -1, "constitution": -1}, ("Equilibre", "Acrobatie")),
    "Marche du Loup": ({"perception": 1, "force": 1, "intelligence": -1, "presence": -1}, ("Bête de Guerre", "Encaisse")),
    "Marche de l'Iguane": ({"rapidite": 1, "volonte": 1, "force": -1, "constitution": -1}, ("Zen", "Méditation")),
    "Marche de l'Aigle": ({"presence": 1, "intelligence": 1, "constitution": -1, "agilite": -1}, ("Stratège", "Art de la Guerre")),
    "Marche de la Brume": ({"intelligence": 1, "volonte": 1, "force": -1, "constitution": -1}, ("Pharmatophie", "Herboristerie")),
    "Marche du Dragon": ({"creativite": 1, "presence": 1, "rapidite": -1, "agilite": -1}, ("Savant", "Erudition")),
    "Extérieur": ({"empathie": 2, "presence": -1, "volonte": -1}, ("Côterie", "Perception des Emotions")),
}
DIFFICULTES = {"enfantin": 4, "facile": 2, "moyen": 0, "difficile": -2, "extreme": -4, "legendaire": -6, "impossible": -12}
# Niveau de peur : modificateur du jet de Trempe, malus si le jet est raté.
PEUR = dict(enumerate([(4, 1), (4, 1), (2, 2), (2, 2), (2, 3), (0, 3), (0, 4), (0, 4), (-2, 5), (-2, 5), (-2, 6), (-4, 6), (-4, 7), (-4, 7),
                       (-6, 8), (-6, 8), (-6, 9), (-12, 9), (-12, 10), (-12, 10)], 1))
DOMAINES = {"Terre": "Elémentaire", "Miracles": "Foi"}          # colonne « Domaine » de regles/magie.md -> compétence, si elle diffère
IMPIES = ("Sang", "Nécromancie")

Trait = namedtuple("Trait", "nom total carac comp plus")         # plus : compétence et ses bonus, sans caractéristique ni malus


# ---------- Calculs, sans hasard donc testables ----------
def seuils(total):
    """(critique jusqu'à, maladresse à partir de) pour ce total ; None si impossible."""
    if total >= 20:
        return 4 + (total - 20) // 2, None
    return (None, 10) if total <= 1 else (None, 15) if total == 2 else (1, 18) if total < 10 else (2, 19) if total < 15 else (3, 20)


def lire_trait(texte):
    """« Furtivité:14 », ou ce que donne la fiche : « Furtivité:10+8+5-2 » (caractéristique, compétence, bonus, malus)."""
    nom, _, valeur = texte.rpartition(":")
    if not re.fullmatch(r"[+-]?\d+([+-]\d+)*", valeur):
        raise argparse.ArgumentTypeError("format attendu : 14 ou Furtivité:14")
    n = [int(x) for x in re.findall(r"[+-]?\d+", valeur)]
    if len(n) == 1:
        return Trait(nom.strip(), n[0], 0, n[0], n[0])
    return Trait(nom.strip(), sum(n), n[0], n[1], sum(x for x in n[1:] if x > 0))


def lire_mod(texte):
    nom, _, valeur = texte.rpartition(":")
    try:
        return nom.strip() or "divers", int(valeur)
    except ValueError:
        raise argparse.ArgumentTypeError("format attendu : pluie:-1")


def lire_degats(texte):
    """« 4D6+20 » -> (4, 20)."""
    m = re.fullmatch(r"(\d{1,3})[dD]6([+-]\d+)?", str(texte).replace(" ", ""))
    if not m:
        raise argparse.ArgumentTypeError("dégâts attendus : 2D6 ou 4D6+20")
    return int(m[1]), int(m[2] or 0)


def difficulte(texte):
    try:
        return DIFFICULTES[trouver_nom(list(DIFFICULTES), texte)]
    except Erreur:
        raise argparse.ArgumentTypeError(f"difficultés : {', '.join(DIFFICULTES)}")


# ---------- Fiches ----------
def carac(f, nom):
    return (f.get("caracs") or {}).get(nom, 0)


def niveau(f, comp):
    return (f.get("competences") or {}).get(comp, 0)


def specs(f, comp):
    return [s for s in f.get("specialisations") or [] if s.get("competence") == comp]


def total_comp(f, comp, nom=None, toutes=False):
    """Compétence, métier et spécialisations. Celles de race et d'origine jouent toujours, une autre si on la nomme."""
    metier = ((f.get("metier") or {}).get("bonus") or {}).get(comp, 0)
    return niveau(f, comp) + metier + sum(s["niveau"] for s in specs(f, comp)
                                          if toutes or s.get("innee") or (nom and plat(s["nom"]) == plat(nom)))


def malus_blessures(f):
    return 2 * f.get("graves", 0) + 4 * f.get("critiques", 0)


def malus(f):
    """Ce que tous les jets perdent : blessures non ignorées, et points de mort."""
    return (0 if f.get("rage") else max(0, malus_blessures(f) - f.get("endure", 0))) + f.get("mort", 0)


def encombrement(f):
    a = f.get("armure") or {}
    return 0 if a.get("enchantee") or not f.get("caracs") else max(0, a.get("ca", 0) - total_comp(f, "Armure", toutes=True))


def bonus_degats(f, deux_mains=False):
    puissance = total_comp(f, "Puissance", toutes=True) + (total_comp(f, "Berserker") if f.get("rage") else 0)
    return (carac(f, "force") + puissance) // 2 + (total_comp(f, "Arme à 2 mains", toutes=True) if deux_mains else 0)


def score_defense(f, distance=False):
    """Total de défense, sans les malus. À distance, l'Esquive ne compte que pour moitié."""
    if "defense" in f:
        return f["defense"]
    esquive = total_comp(f, "Esquive / Parade", toutes=True)
    return (carac(f, "rapidite") + (esquive // 2 if distance else esquive) + total_comp(f, "Acrobatie", toutes=True) // 2
            + (total_comp(f, "Deux Armes / Bouclier", toutes=True) // 2 if f.get("bouclier") else 0))


def score_initiative(f):
    return f["initiative"] if "initiative" in f else carac(f, "rapidite") + total_comp(f, "Réflexe de Combat", toutes=True)


def nombre_actions(f, a=None):
    """Actions par round, selon l'arme tenue."""
    if "actions" in f:
        return f["actions"]
    a = a or {}
    style = {"Arc / Tir": "Arc / Tir", "Art Martial": "Art Martial"}.get(a.get("competence")) or ("Deux Armes / Bouclier" if a.get("deux_armes") else None)
    return 1 + total_comp(f, "Maître d'Armes", toutes=True) // 2 + (total_comp(f, style, toutes=True) // 2 if style else 0)


def pv_max(f):
    return 10 * (carac(f, "constitution") + total_comp(f, "Encaisse", toutes=True))


def pm_max(f):
    m = f.get("metier") or {}
    return carac(f, "essence") * (2 + m.get("niveau", 1) if m.get("nom") == "Sorcier" else 2)


def corruption_max(f):
    """Volonté et Volonté de Fer nues : ni métier ni spécialisation."""
    return (carac(f, "volonte") + niveau(f, "Volonté de Fer")) // 2


def presentation(f):
    if (f.get("pv") or {}).get("actuels", 1) <= 0:
        return {"alerte": "Mort"}
    if f.get("corruption_max") is not None and f.get("corruption", 0) > f["corruption_max"]:
        return {"alerte": "Corruption au-delà de la limite : le personnage échappe au joueur"}
    n, texte = malus(f), []
    if n:
        texte.append(f"malus de {n} à tous ses jets")
    if f.get("graves") or f.get("critiques"):
        texte.append(f"blessures graves : {f.get('graves', 0)}, critiques : {f.get('critiques', 0)}")
    if f.get("rage"):
        texte.append("en rage : ne sent pas ses blessures")
    return {"alerte": " ; ".join(texte)} if texte else {}


def agit(f):
    return (f.get("pv") or {}).get("actuels", 1) > 0


def chute(f):
    if not f.get("caracs"):
        return []
    return ["Mort : à 0 PV, pas d'agonie. Un sort de Résurrection (Vitale 9, sous nv × 10 minutes ; Miracles 9) peut le ramener, avec un point "
            "de mort de plus : « fiche.py ajuster QUI mort=1 ». Avant de raconter, relis la clémence de la partie."]


def initiative(f):
    return -malus(f), carac(f, "rapidite")


def controler(f):
    err = []
    if "defense" in f:
        err += [f"{k} : nombre attendu" for k in ("defense", "initiative", "actions") if not isinstance(f.get(k), int)]
    else:
        err += [f"caracs.{n} absente ou incorrecte" for n in CARACS if not isinstance(carac(f, n), int) or not 0 < carac(f, n) <= 30]
    err += [f"compétence inconnue : {n}" for n in f.get("competences") or {} if n not in CARAC]
    for s in f.get("specialisations") or []:
        if not s.get("nom") or not isinstance(s.get("niveau"), int) or s.get("competence") not in (*CARAC, None):
            err.append(f"spécialisation {s.get('nom', '?')} : nom, competence et niveau attendus")
    err += [f"métier : compétence inconnue {n}" for n in (f.get("metier") or {}).get("bonus") or {} if n not in CARAC]
    if not isinstance((f.get("armure") or {}).get("ca", 0), int):
        err.append("armure.ca : nombre attendu")
    for a in f.get("armes", []):
        try:
            lire_degats(a.get("degats", ""))
        except argparse.ArgumentTypeError as e:
            err.append(f"arme {a.get('nom', '?')} : {e}")
        if "attaque" not in a and a.get("competence") not in ("Arme à 1 main", "Arme à 2 mains", "Arc / Tir", "Art Martial"):
            err.append(f"arme {a.get('nom', '?')} : competence de combat, ou attaque (total) manquante")
    connus = {plat(n) for _, n in table_sorts()}
    err += [f"sort inconnu de regles/magie.md : {s.get('nom', '?')}" for s in f.get("sorts") or [] if plat(s.get("nom", "")) not in connus]
    if f.get("type") == "pj":
        if f.get("race") not in RACES and f.get("race") != "Extérieur":
            err.append(f"race : {', '.join(RACES)}, Extérieur")
        if f.get("origine") not in ORIGINES:
            err.append(f"origine : {', '.join(ORIGINES)}")
        for k, attendu in (("pv", pv_max), ("pm", pm_max)):
            if (f.get(k) or {}).get("max") != attendu(f):
                err.append(f"{k}.max : {attendu(f)} attendu")
        if f.get("corruption_max") != corruption_max(f):
            err.append(f"corruption_max : {corruption_max(f)} attendu")
        a = f.get("armure") or {}
        if a.get("ca", 0) > carac(f, "constitution") and not a.get("enchantee"):
            err.append("armure : sa CA dépasse la Constitution")
    return err


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "oppose", "initiative", "attaque", "sort", "intimider", "railler", "peur", "medecine")
COMMANDES_DEUX = ("oppose",)
MODS = {"oppose": ("--mod-a", "--mod-b"), "initiative": (None, None)}


def ecrire_valeur(*n):
    """Caractéristique, compétence, bonus, malus : « 10+8+5-2 »."""
    return f"{n[0]}+{n[1]}" + "".join(f"{x:+d}" for x in n[2:] if x)


def valeur(f, nom):
    m = malus(f)
    armes = {a["nom"]: a for a in f.get("armes", [])}
    noms = {**{v: ("carac", k) for k, v in CARACS.items()}, **{n: ("comp", n) for n in [*CARAC, "Défense", "Initiative"]},
            **{n: ("arme", n) for n in armes}}
    for s in f.get("specialisations") or []:
        if s.get("competence"):
            noms.setdefault(s["nom"], ("spec", s))
    directs = {n: v for n, v in (f.get("scores") or {}).items()}
    suffixe = f" (malus -{m})" if m else ""
    if "defense" in f or nom in directs:                       # créature : totaux tout faits
        directs = {"Volonté": 0, "Défense": f.get("defense", 0), "Initiative": f.get("initiative", 0), **directs}
        if plat(nom) in ("volonte de fer", "trempe") and nom not in directs:
            nom = "Volonté"
        n = trouver_nom([*directs, *armes], nom)
        if n in armes:
            return n + suffixe, ecrire_valeur(0, armes[n]["attaque"], -m)
        return n + (suffixe if n != "Initiative" else ""), ecrire_valeur(0, directs[n], -m if n != "Initiative" else 0)
    force = None
    if "+" in nom:                                             # « Force+Escalade » : une autre caractéristique
        premier, _, nom = nom.partition("+")
        force = {v: k for k, v in CARACS.items()}[trouver_nom(list(CARACS.values()), premier.strip())]
    n = trouver_nom(list(noms), nom.strip())
    genre, x = noms[n]
    if genre == "carac":
        return n + suffixe, ecrire_valeur(carac(f, x), 0, -m)
    if genre == "arme":
        return n + suffixe, valeur_arme(f, armes[n], m)
    if n == "Défense":
        return n + suffixe, ecrire_valeur(0, score_defense(f), -m)
    if n == "Initiative":                                      # combat.py retire lui-même les malus
        return n, ecrire_valeur(0, score_initiative(f))
    comp = x["competence"] if genre == "spec" else x
    k = force or CARAC[comp]
    lourd = encombrement(f) if CARAC[comp] in PHYSIQUES and comp not in ("Armure", "Encaisse") else 0
    return (f"{CARACS[k]} + {n}" if force else n) + suffixe, ecrire_valeur(
        carac(f, k), niveau(f, comp), total_comp(f, comp, n if genre == "spec" else None) - niveau(f, comp), -m - lourd)


def valeur_arme(f, a, m):
    if "attaque" in a:
        return ecrire_valeur(0, a["attaque"], -m)
    comp = a["competence"]
    return ecrire_valeur(carac(f, CARAC[comp]), niveau(f, comp), total_comp(f, comp, a.get("specialisation")) - niveau(f, comp), -m - encombrement(f))


def degats_arme(f, a):
    """Dés et bonus : la fiche ne porte que les dés de l'arme ; une attaque de créature est déjà complète."""
    n, plus = lire_degats(a["degats"])
    if "attaque" not in a:
        plus += bonus_degats(f, a["competence"] == "Arme à 2 mains")
        if a["competence"] == "Art Martial":
            plus += total_comp(f, "Art Martial", toutes=True)
    return f"{n}D6{plus:+d}" if plus else f"{n}D6"


def arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    m = malus(f)
    r = ["--bonus", f"{a['nom']}{f' (malus -{m})' if m else ''}:{valeur_arme(f, a, m)}", "--degats", degats_arme(f, a),
         "--actions", str(nombre_actions(f, a))]
    if a.get("critique"):
        r += ["--arme-critique", str(a["critique"])]
    if a.get("munitions"):
        r += ["--fleches", a["munitions"]]
    if f.get("caracs"):
        r += ["--feinte-trait", f"Feinte:{valeur(f, 'Feinte')[1]}", "--charge-niveau", str(total_comp(f, "Charge", toutes=True))]
    return r


def cible(f):
    pv, m = f.get("pv") or {}, malus(f)
    r = ["--ca-b", str((f.get("armure") or {}).get("ca", 0)), "--pv-b", str(pv.get("max", 0)), "--actions-b", str(nombre_actions(f, (f.get("armes") or [None])[0])),
         "--defense-b", f"Défense:{ecrire_valeur(0, score_defense(f), -m - encombrement(f))}"]
    for option, nom in (("--volonte-b", "Volonté de Fer"), ("--trempe-b", "Trempe"), ("--athletisme-b", "Athlétisme"), ("--force-b", "Force")):
        try:
            r += [option, "{}:{}".format(*valeur(f, nom))]
        except Erreur:      # créature sans ce score : sa Volonté, pour ce qui s'y ramène
            pass
    return r


def perte(r):
    return r.get("total_degats", 0)


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
CLES = ("esquive", "sans_defense")       # malus de défense de la cible ; aucune défense
_INERTE = {"sans_defense": True, "resume": "aucune défense"}
ETATS = {
    "Intimidé": {"esquive": -2, "resume": "-2 à ses défenses"},
    "Terrifié": {"esquive": -4, "resume": "-4 à ses défenses", "note": "il cherche à fuir"},
    "Raillé": {"attaque": -2}, "Humilié": {"attaque": -4},
    "Hors combat": {"interdit": "il est hors de combat.", **_INERTE},
    "Aveuglé": {"attaque": -5, "tests": -5, "esquive": -5},
    "Entravé": {"interdit": "il est entravé : se dégager d'abord (Athlétisme).", **_INERTE},
    "Paralysé": {"interdit": "il ne peut pas agir.", **_INERTE},
    "Pétrifié": {"interdit": "il est de pierre.", **_INERTE},
    "Endormi": {"interdit": "il dort.", **_INERTE},
    "À terre": {"contre": {"melee": 2}, "note": "[Interprétation] se relever coûte une action"},
    **{f"{nom} -{n}": {"attaque": -n, "tests": -n, "esquive": -n} for nom in ("Peur", "Gêné") for n in range(1, 11)},
}


def _def(nom, n):
    return {"options": ["--mod-b", f"{nom}:{n}"], "resume": f"défense de la cible {n:+d}"}


CAS = {
    "surprise": {"sans_defense": True, "resume": "la cible ne se défend pas"},
    "cible à couvert": _def("abri", 4), "cible à couvert partiel": _def("abri partiel", 2),
    "dans le dos": _def("dans le dos", -2), "position dominante": {"attaque": 2}, "pénombre": {"attaque": -2}, "obscurité": {"attaque": -4},
    "sol instable": {"attaque": -2, "tests": -2},
}
ACTIONS = ("Un round : une initiative, puis chacun répartit ses actions entre attaques, défenses, Feinte, Intimidation ou Raillerie.",
           "Attaquer avec N actions lance N dés. Une action de défense ne contre qu'une attaque. Un seul sort par round ; le reste ne sert alors qu'à se défendre.")


def genre(a, distance=None):
    return "distance" if a.get("competence") == "Arc / Tir" or a.get("genre") == "distance" else "melee"


def munitions(ctx):
    return (ctx.arme["munitions"], ctx.arme.get("carquois", 0)) if ctx.arme and ctx.arme.get("munitions") else None


def faites(ctx, x):
    """Actions déjà dépensées ce round par un combattant."""
    d = (x or {}).get("actions_faites") or {}
    return d["n"] if ctx.k and d.get("round") == ctx.k.d["round"] else 0


def depenser(ctx, x, n):
    if x and n:
        x["actions_faites"] = {"round": ctx.k.d["round"], "n": faites(ctx, x) + n}


def situation(ctx):
    """Portée des tirs, et actions déjà dépensées ce round."""
    r, a = [], ctx.arme or {}
    if ctx.genre == "distance" and ctx.distance is not None:
        if ctx.distance < 5 and a.get("competence") == "Arc / Tir":
            raise Erreur("Un arc ne sert à rien à moins de 5 m. Pas de jet.")
        if a.get("portee") and ctx.distance > a["portee"]:
            raise Erreur(f"Hors de portée : {a['portee']} m au plus, la cible est à {ctx.distance:g} m. Pas de jet.")
    if n := faites(ctx, ctx.x):
        r.append(("moi", "Actions déjà faites", {"options": ["--faites", str(n)]}))
    return r


def cible_affaiblie(ctx, regles):
    f = ctx.cible
    if any(x.get("sans_defense") for x in [*regles, *(v for n, v in ctx.situations_dites() if not ctx.ecarte(n))]):
        return ["--defenses", "0"]
    m, tir = malus(f), ctx.genre == "distance"
    r = ["--defense-b", f"Défense{' (tir)' if tir and 'defense' not in f else ''}{f' (malus -{m})' if m else ''}:"
                        f"{ecrire_valeur(0, score_defense(f, tir), -m - encombrement(f))}"]
    # Tant qu'elle n'a pas joué, la cible garde la moitié de ses actions pour attaquer.
    r += ["--faites-b", str(faites(ctx, ctx.y))] + (["--a-joue-b"] if ctx.joue(ctx.y) else [])
    for x in regles:
        if x.get("esquive"):
            r += ["--mod-b", f"état:{x['esquive']}"]
    return r


def consequences(ctx, f, r):
    """Blessures graves et critiques, actions dépensées de part et d'autre, états posés par un sort ou une menace."""
    textes, effets = [], [tuple(e) for e in r.get("etats", [])]
    depenser(ctx, ctx.x, r.get("actions", 0))
    depenser(ctx, ctx.y, r.get("defenses_faites", 0))
    for cle, nom in (("graves", "grave"), ("critiques", "critique")):
        if n := r.get(cle):
            f[cle] = f.get(cle, 0) + n
            textes.append(f"Reporté : {n} blessure(s) {nom}(s). Ne pas le refaire.")
    if textes and agit(f):
        textes.append(f"Malus de la cible : -{malus(f)} à tous ses jets.")
    if r.get("etat_soi") and ctx.x:
        ctx.k.effet(ctx.acteur_id, *r["etat_soi"])
        textes.append(f"État posé : {ctx.x['nom']}, {r['etat_soi'][0]}.")
    return textes, effets if agit(f) else []


def repartition(a):
    """(actions encore libres, actions en plus pour Feinte ou Charge, nombre d'attaques)."""
    libres = max(0, a.actions - a.faites) if a.actions is not None else None
    en_plus = (1 if a.feinte else 0) + (1 if a.charge else 0)
    return libres, en_plus, a.attaques or max(1, ((libres if libres is not None else 1) + 1) // 2 - en_plus)


def couts(a, r):
    """Points de magie ou de foi, corruption des magies impies, Destin, flèches au-delà de la première."""
    d = {"Destin": 1} if getattr(a, "destin", False) else {}
    if a.commande == "attaque" and a.fleches and repartition(a)[2] > 1:
        d[a.fleches] = repartition(a)[2] - 1
    if a.commande == "sort" and not a.suite:
        s = sort_choisi(a)
        d["foi" if s["domaine"] == "Miracles" else "pm"] = s["niveau"]
        if r and s["domaine"] in IMPIES:
            d["corruption"] = -1
    return d


# ---------- Jets ----------
def jet(t, mods=()):
    total = t.total + sum(v for _, v in mods)
    detail = f"{t.nom or 'Total'} {t.total}" + "".join(f" {v:+d} ({m})" for m, v in mods)
    if total <= 0:
        return {"de": None, "total": total, "marge": total - 20, "reussi": False, "critique": False, "maladresse": False, "detail": detail}
    crit, rate = seuils(total)
    d = de(20)
    return {"de": d, "total": total, "marge": total - d, "reussi": d <= total and not (rate and d >= rate), "critique": bool(crit and d <= crit),
            "maladresse": bool(rate and d >= rate), "detail": detail}


def mot(j):
    return ("impossible" if j["de"] is None else "MALADRESSE" if j["maladresse"] else "CRITIQUE" if j["critique"]
            else f"réussi de {j['marge']}" if j["reussi"] else f"raté de {-j['marge']}" if j["marge"] < 0 else "raté")


def texte_jet(j):
    return f"({j['detail']}) = {j['total']} : " + (f"d20 {j['de']}, {mot(j)}" if j["de"] is not None else "impossible, pas de dé")


def bat(ja, jb, ta=None, tb=None):
    """Vrai si A l'emporte sur B. Critique, marge, puis compétence et caractéristique ; sinon B."""
    cle = [(j["reussi"], j["critique"], j["marge"], t.plus if t else 0, t.carac if t else 0) for j, t in ((ja, ta), (jb, tb))]
    return cle[0] > cle[1]


def destin(a):
    return [("Destin", 5)] if getattr(a, "destin", False) else []


def faire_test(a):
    j = jet(a.bonus, [*([("difficulté", a.difficulte)] if a.difficulte else []), *a.mod, *destin(a)])
    return j, f"{texte_jet(j)}"


def faire_oppose(a):
    ja, jb = jet(a.a, [*a.mod_a, *destin(a)]), jet(a.b, a.mod_b)
    aucun = not ja["reussi"] and not jb["reussi"]
    gagnant = a.nom_a if bat(ja, jb, a.a, a.b) else a.nom_b
    r = {"noms": [a.nom_a, a.nom_b], "a": ja, "b": jb, "gagnant": gagnant, "deux_echecs": aucun, "ecart": abs(ja["marge"] - jb["marge"])}
    return r, f"{a.nom_a} {texte_jet(ja)}\n{a.nom_b} {texte_jet(jb)}\n=> " + (
        f"deux échecs : rien ne se passe comme prévu ; s'il faut un vainqueur, {gagnant}" if aucun else f"{gagnant} l'emporte")


def faire_initiative(a):
    d = de(20)
    score = d + a.bonus.total + sum(v for _, v in a.mod)
    return {"de": d, "score": score}, f"d20 {d} + {a.bonus.total}" + "".join(f" {v:+d} ({m})" for m, v in a.mod) + f"\n=> initiative {score} (blessures non comptées : combat.py les retire)"


def blessure(perdus, pv):
    """« critique », « grave » ou None, selon ce qu'un seul coup a fait perdre."""
    return None if not pv or not perdus else "critique" if perdus * 2 >= pv else "grave" if perdus * 4 >= pv else None


def frapper(degats, ca, pv, plus=0, double=False):
    """Un coup : dés, bonus, critique doublé, armure retirée. [Interprétation] pour ces deux derniers points."""
    n, bonus = degats
    des = [de(6) for _ in range(n)]
    brut = max(0, sum(des) + bonus + plus) * (2 if double else 1)
    net = max(0, brut - ca)
    return {"des": des, "brut": brut, "net": net, "blessure": blessure(net, pv), "double": double}


def texte_coup(c, ca):
    return (f"{sum(c['des'])} aux dés, " if c["des"] else "") + f"{c['brut']}{' (doublé)' if c['double'] else ''} - CA {ca} = {c['net']} PV" + (f", blessure {c['blessure'].upper()}" if c["blessure"] else "")


def bilan(coups):
    return {"coups": coups, "total_degats": sum(c["net"] for c in coups), "graves": sum(c["blessure"] == "grave" for c in coups),
            "critiques": sum(c["blessure"] == "critique" for c in coups)}


def faire_attaque(a):
    if a.defense_b is None and a.defenses != 0:
        raise Erreur("Défense inconnue : --contre QUI, ou --defense-b 15 --actions-b 2, ou --defenses 0 si la cible ne se défend pas.")
    libres, en_plus, n = repartition(a)
    if libres is not None and n + en_plus > libres:
        raise Erreur(f"{n + en_plus} action(s) demandée(s), il en reste {libres} sur {a.actions} ce round. Pas de jet.")
    mods, plus = [*a.mod, *destin(a)], sum(v for _, v in a.mod_degats)
    if a.charge:
        mods.append(("charge", a.charge_niveau))
        plus += 2 * a.charge_niveau
    actions_b = a.actions_b if a.actions_b is not None else max(1, a.defenses or 0)
    dispo = max(0, actions_b - a.faites_b)
    voulues = a.defenses if a.defenses is not None else dispo if a.a_joue_b else max(0, (actions_b + 1) // 2 - a.faites_b)
    defenses = min(dispo, voulues)
    r = {"attaques": [], "defenses": [], "actions": n + en_plus}
    lignes, coups, mods_b = [], [], list(a.mod_b)
    if a.feinte:
        if not a.feinte_trait:
            raise Erreur("Feinte inconnue : lire l'arme sur une fiche, ou --feinte-trait Feinte:12.")
        jf = jet(a.feinte_trait, a.mod)
        r["feinte"] = jf
        gene = a.feinte_trait.plus // 2 if jf["reussi"] else 0
        lignes.append(f"Feinte {texte_jet(jf)}" + (f" ; -{gene} à la première défense" if gene else ""))
    else:
        gene = 0
    faites_ici = 0

    def defendre():
        nonlocal faites_ici, gene
        faites_ici += 1
        jd = jet(a.defense_b, [*mods_b, *([("feinte", -gene)] if gene else [])])
        gene = 0
        r["defenses"].append(jd)
        lignes.append(f"  Défense {texte_jet(jd)}")
        return jd
    for i in range(n):
        ja = jet(a.bonus, mods)
        if a.arme_critique and ja["de"] and not ja["maladresse"] and ja["de"] <= (seuils(ja["total"])[0] or 0) + a.arme_critique:
            ja["critique"] = ja["reussi"] = True
        r["attaques"].append(ja)
        lignes.append(f"Attaque {i + 1} {texte_jet(ja)}")
        if not ja["reussi"]:
            continue
        critique, touche = ja["critique"], True
        if faites_ici < defenses:
            jd = defendre()
            if critique:
                if jd["critique"]:
                    touche = not (jd["marge"] >= ja["marge"])
                elif jd["reussi"]:                    # une réussite ramène le critique à un coup normal, une seconde l'annule
                    critique = False
                    if faites_ici < defenses and defendre()["reussi"]:
                        touche = False
            else:
                touche = not (jd["reussi"] and (jd["critique"] or jd["marge"] > ja["marge"]))
        if touche:
            c = frapper(a.degats, a.ca_b, a.pv_b, plus, critique)
            coups.append(c)
            lignes.append(f"  Touché : {texte_coup(c, a.ca_b)}")
        else:
            lignes.append("  Paré")
    r |= bilan(coups) | {"touche": bool(coups), "defenses_faites": faites_ici}
    reste = f" ; actions restantes : {libres - n - en_plus}" if libres is not None else ""
    lignes.append(f"=> {len(coups)} coup(s) au but, {r['total_degats']} PV perdus" + reste)
    if any(j["maladresse"] for j in r["attaques"]):
        lignes.append("Maladresse : invente la gêne (arme lâchée, garde ouverte, chute).")
    return r, "\n".join(lignes)


# ---------- Magie ----------
def table_sorts():
    """{(domaine, nom): {niveau, portee, contre, degats, etat, effet}} d'après regles/magie.md."""
    if not table_sorts.lus:
        for ligne in (Path(__file__).parent / "regles" / "magie.md").read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in ligne.strip().strip("|").split("|")]
            if ligne.startswith("|") and len(c) == 8 and c[2].isdigit():
                table_sorts.lus[(c[1], c[0])] = {"nom": c[0], "domaine": c[1], "niveau": int(c[2]),
                                                 **{k: "" if v == "-" else v for k, v in zip(("portee", "contre", "degats", "etat", "effet"), c[3:])}}
    return table_sorts.lus


table_sorts.lus = {}


def sort_choisi(a):
    """Le sort, cherché d'abord dans le domaine du trait : « Résurrection » existe dans deux domaines."""
    tous = table_sorts()
    trait = plat(re.sub(r" \(malus.*", "", a.bonus.nom))
    siens = {n: s for (d, n), s in tous.items() if plat(DOMAINES.get(d, d)) == trait}
    if not siens:
        raise Erreur(f"--bonus : un domaine de magie, parmi {', '.join(dict.fromkeys(DOMAINES.get(d, d) for d, _ in tous))}.")
    return siens[trouver_nom(list(siens), a.sort)]


def des_sort(texte, nv):
    """« nv x 2D6 », « nv x 10 », « 2D6 » -> (dés, fixe)."""
    m = re.match(r"(nv x )?(?:(\d+)D6|(\d+))", texte)
    k = nv if m[1] else 1
    return (int(m[2]) * k, 0) if m[2] else (0, int(m[3]) * k)


RESISTE = {"Esquive": "defense_b", "Volonté de Fer": "volonte_b", "Trempe": "trempe_b", "Athlétisme": "athletisme_b", "Force": "force_b"}


def faire_sort(a):
    s = sort_choisi(a)
    if a.nv is None and s["niveau"] > a.bonus.comp:
        raise Erreur(f"{s['nom']} est de niveau {s['niveau']}, sa compétence de {a.bonus.comp} : hors d'atteinte. Pas de jet.")
    nv = a.nv or a.bonus.plus
    j = jet(a.bonus, a.mod)
    r = {"sort": s["nom"], "nv": nv, "jet": j, "actions": 1}
    lignes = [f"{s['nom']} (niveau {s['niveau']}, nv {nv}) {texte_jet(j)}"]
    if not j["reussi"]:
        return r | {"touche": False}, "\n".join([*lignes, "=> le sort échoue, les points sont perdus" + (" ; maladresse : la magie se retourne, à toi de dire comment" if j["maladresse"] else "")])
    r["touche"] = True
    soin = s["degats"].startswith("soin ")
    visee = a.ca_b is not None or a.b is not None
    if s["contre"] and visee:
        t = a.b or getattr(a, RESISTE[s["contre"]])
        if t is None:
            raise Erreur(f"Résistance inconnue : --b \"{s['contre']}:12\".")
        jb = jet(t, a.mod_b)
        r["resiste"], r["touche"] = jb, bat(j, jb, a.bonus, t) or not jb["reussi"]
        r["defenses_faites"] = 1 if s["contre"] == "Esquive" else 0
        lignes.append(f"{s['contre']} {texte_jet(jb)}")
    elif s["contre"]:
        lignes.append(f"À opposer à : {s['contre']} de la cible (--contre QUI).")
    if not r["touche"]:
        return r, "\n".join([*lignes, "=> la cible résiste"])
    if s["degats"]:
        n, fixe = des_sort(s["degats"].removeprefix("soin "), nv)
        ca = 0 if soin or "sans armure" in s["degats"] else a.ca_b or 0
        c = frapper((n, fixe), ca, 0 if soin else a.pv_b)
        r |= {"coups": [c]} if soin else bilan([c])
        lignes.append(f"  Soin : {c['net']} PV" if soin else f"  Dégâts : {texte_coup(c, ca)}")
        if soin and a.patient:
            with Fiche(a.patient) as p:
                p.ajuster("pv", c["net"])
                lignes.append(f"  Reporté sur {p.f['nom']} : {p.f['pv']['actuels']}/{p.f['pv']['max']} PV. Ne pas le refaire.")
    if s["etat"] and visee:
        nom, _, duree = s["etat"].partition(",")
        r["etats"] = [(nom.replace("nv", str(min(nv, 10))), nv if "nv" in duree else int(duree) if duree.strip().isdigit() else None)]
    lignes.append(f"=> le sort prend : {s['effet'].replace('nv', f'nv ({nv})', 1)}")
    return r, "\n".join(lignes)


def faire_menace(a):
    """Intimidation : la défense en souffre. Raillerie : l'attaque."""
    peur = a.commande == "intimider"
    if a.trempe_b is None and a.b is None:
        raise Erreur("Contre qui ? --contre QUI, ou --b Trempe:9.")
    ja, jb = jet(a.bonus, a.mod), jet(a.b or a.trempe_b, a.mod_b)
    gagne = ja["reussi"] and bat(ja, jb, a.bonus, a.b or a.trempe_b)
    r, fin = {"a": ja, "b": jb, "actions": 1, "touche": gagne or jb["maladresse"]}, "sans effet"
    if jb["maladresse"]:
        r["etats"] = [("Terrifié" if peur else "Hors combat", None)]
    elif gagne:
        r["etats"] = [(("Terrifié" if ja["critique"] else "Intimidé") if peur else ("Humilié" if ja["critique"] else "Raillé"), 2)]
    elif ja["maladresse"]:
        r["etat_soi"] = ("Intimidé" if peur else "Raillé", 2)
        fin = "le ridicule se retourne : -2 pour lui"
    if r.get("etats"):
        fin = f"{r['etats'][0][0].lower()}" + (" (deux rounds, [Interprétation])" if r["etats"][0][1] else "")
    return r, f"{a.bonus.nom} {texte_jet(ja)}\nTrempe {texte_jet(jb)}\n=> {fin}"


def faire_peur(a):
    mod, effet = PEUR[a.niveau]
    j = jet(a.bonus, [*([(f"peur {a.niveau}", mod)] if mod else []), *a.mod])
    if j["reussi"]:
        return j, f"{texte_jet(j)}\n=> il tient bon"
    duree = max(1, -j["marge"])
    j |= {"malus": effet, "minutes": duree, "a_reporter": f"Dans un combat : combat.py effet QUI \"Peur -{effet}\". Sinon --mod peur:-{effet} pendant {duree} minute(s)."}
    return j, f"{texte_jet(j)}\n=> -{effet} à tous ses jets pendant {duree} minute(s)"


# ---------- Commandes qui écrivent la fiche ----------
class Fiche:
    """Une fiche de la campagne, ou celle d'un figurant du combat ; enregistrée à la sortie."""

    def __init__(self, qui):
        self.qui, self.c = qui, Campagne("active")

    def __enter__(self):
        import combat
        self.k, self.chemin = None, None
        try:
            self.chemin, self.f = self.c.charger_fiche(self.qui)
        except Erreur:
            self.k = combat.Combat(self.c)
            self.chemin, self.f = self.k.fiche(self.k.trouver(self.qui))
        return self

    def ajuster(self, cle, n):
        from fiche import ajuster
        ajuster(self.c.jeu, self.f, cle, n)

    def nommer(self, a, raison):
        """Qui et pourquoi, pour le journal que lit le joueur."""
        if not a.qui:
            if not self.k and self.qui != "pj" and not self.c.fiche_connue(self.qui).exists() and not a.secret:
                raise Erreur("Le joueur ne connaît pas ce personnage : dire ce qu'il voit avec --qui \"…\", ou --secret.")
            a.qui = self.f["nom"]
        a.raison = a.raison or raison

    def __exit__(self, genre_erreur, *_):
        if genre_erreur is None:
            if self.chemin:
                ecrire_json(self.chemin, self.f)
            if self.k:
                self.k.enregistrer()


def trait_de(f, nom, blessures=True, plus=0):
    """Trait lu sur la fiche ; blessures=False : sans leur malus."""
    nu = f if blessures else {**f, "graves": 0, "critiques": 0}
    t = lire_trait("{}:{}".format(*valeur(nu, nom)))
    return t._replace(total=t.total + plus)


def faire_rage(a):
    with Fiche(a.cible) as p:
        p.nommer(a, "Reprendre ses esprits" if a.fin else "Entrer en rage")
        if a.fin:
            if not p.f.get("rage"):
                raise Erreur(f"{p.f['nom']} n'est pas en rage.")
            j = jet(trait_de({**p.f, "rage": False}, "Trempe"), a.mod)
            p.f["rage"] = not j["reussi"]
            return j, f"Trempe {texte_jet(j)}\n=> " + ("la rage retombe ; les blessures comptent de nouveau" if j["reussi"] else "la rage continue")
        n = malus_blessures(p.f)
        j = jet(trait_de(p.f, "Berserker", False), [*([("blessures", n)] if n else []), *a.mod])
        if j["reussi"]:
            p.f["rage"] = True
        return j, f"Berserker {texte_jet(j)}\n=> " + ("en rage : blessures ignorées, Berserker ajouté aux dégâts. En sortir : « rage --fin »" if j["reussi"] else "la rage ne vient pas")


def faire_endurer(a):
    with Fiche(a.cible) as p:
        if a.fin:
            p.f.pop("endure", None)
            return {"de": None}, f"{p.f['nom']} sent de nouveau ses blessures : -{malus(p.f)} à tous ses jets."
        p.nommer(a, "Serrer les dents")
        n, tenu = malus_blessures(p.f), p.f.get("endure", 0)
        if n <= tenu:
            raise Erreur(f"{p.f['nom']} n'a pas de blessure qui le gêne.")
        j = jet(trait_de(p.f, "Dur à Cuire", False, -n), a.mod)
        if j["reussi"]:
            p.f["endure"] = n if j["critique"] else tenu + 2
        return j, f"Dur à Cuire {texte_jet(j)}\n=> malus restant : {malus(p.f)}, pour ce combat (« endurer --fin » après)"


def faire_medecine(a):
    with Fiche(a.patient) as p:
        g, c = p.f.get("graves", 0), p.f.get("critiques", 0)
        cle, n = ("critiques", c) if a.blessure == "critique" else ("graves", g)
        if not n:
            raise Erreur(f"{p.f['nom']} n'a pas de blessure {a.blessure}.")
        gene = 2 * max(0, g - 1) + (2 + 2 * c if c else 0)
        heures = {1: 6}.get(n, 12) if a.blessure == "critique" else {1: 1, 2: 2}.get(n, 4)
        j = jet(a.bonus, [*([("blessures à soigner", -gene)] if gene else []), *a.mod])
        a.raison = a.raison or f"Soigner {p.f['nom']}"
        duree = f"{heures / 2 if j['critique'] else heures:g} h"
        if j["reussi"]:
            p.f[cle] -= 1
            fin = f"une blessure {a.blessure} soignée en {duree}" + (", sans séquelle" if j["critique"] and a.blessure == "critique" else "")
        elif j["maladresse"] and a.blessure == "grave":
            p.f["graves"], p.f["critiques"] = g - 1, c + 1
            fin = "la blessure grave devient CRITIQUE"
        elif j["maladresse"]:
            fin = "maladresse sur une blessure critique : le patient meurt (« fiche.py ajuster », après avoir relu la clémence)"
        else:
            fin = f"rien, après {duree} de soins"
        return j, f"{texte_jet(j)}\n=> {fin} ; malus du patient : {malus(p.f)}"


def lancer_d6(n):
    return [de(6) for _ in range(n)]


def dormir(f, ajuster, foi_permise=True, mods=()):
    """Six heures de repos : 1D6 PV, toute la magie, un jet de Foi par jour. Renvoie (résultat, lignes)."""
    des = lancer_d6(1)
    ajuster("pv", des[0])
    f.pop("endure", None)
    f["rage"] = False
    if (pm := f.get("pm") or {}).get("max"):
        pm["actuels"] = pm["max"]
    r, lignes = {"de": None, "des": des}, [f"Six heures de repos : +{des[0]} PV, magie pleine"]
    foi, metier = f.get("foi") or {}, f.get("metier") or {}
    if foi.get("max") and foi_permise:
        if metier.get("nom") == "Prêtre":
            ajuster("foi", 2 * metier.get("niveau", 1))
        else:
            j = jet(trait_de(f, "Foi"), mods)
            r |= j
            ajuster("foi", foi["max"] if j["critique"] else 1 if j["reussi"] else 0)
            lignes.append(f"Foi {texte_jet(j)}" + (" : une semaine avant de réessayer" if j["maladresse"] else ""))
        lignes.append(f"Foi : {foi['actuels']}/{foi['max']}")
    return r, lignes


QUOTIDIENS = r"^destin$"


def recuperer(f, r):
    """Le repos (REGLES.md, section 7). Appelé quand le temps passe."""
    if not r.lu("pv"):
        return
    r.memo["foi"] = max(0, r.memo.get("foi", 0) - r.minutes)      # minutes à attendre après une maladresse
    for _ in range(r.nuits):
        x, lignes = dormir(f, r.changer, not r.memo["foi"], r.mods)
        if x.get("maladresse"):
            r.memo["foi"] = 7 * 1440
        r.jet("guerir", "Une nuit de repos", x, ". ".join(lignes))
    n = r.periodes("auto-guérison", 120)
    if n and f["pv"]["actuels"] < f["pv"]["max"] and "Auto-Guérison" in {**f.get("competences", {}), **{s["nom"]: 1 for s in f.get("specialisations", [])}}:
        r.dire(f"Auto-Guérison possible, {n} jet(s) au choix du joueur : des.py guerir")


def faire_guerir(a):
    with Fiche(a.cible) as p:
        f = p.f
        p.nommer(a, "Une nuit de repos" if a.nuit else "Auto-Guérison")
        if a.nuit:
            r, lignes = dormir(f, p.ajuster)
        else:
            gene = lancer_d6(1)
            j = jet(trait_de(f, "Auto-Guérison"), [("1D6", -gene[0]), *a.mod])
            des = lancer_d6(2 if j["critique"] else 1) if j["reussi"] or j["maladresse"] else []
            p.ajuster("pv", -sum(des) if j["maladresse"] else sum(des))
            r, lignes = {**j, "des": des}, [texte_jet(j), f"{'-' if j['maladresse'] else '+'}{sum(des)} PV" if des else "aucun soin", "Prochain jet dans deux heures."]
        return r, "\n".join([*lignes, f"=> {f['pv']['actuels']}/{f['pv']['max']} PV"])


def faire_mediter(a):
    with Fiche(a.cible) as p:
        p.nommer(a, f"Méditer {a.heures} h")
        j = jet(trait_de(p.f, "Méditation"), a.mod)
        pm = p.f["pm"]
        pm["actuels"] = 0 if j["maladresse"] else min(pm["max"], pm["actuels"] + (a.heures * (2 if j["critique"] else 1) if j["reussi"] else 0))
        return j, f"{texte_jet(j)}\n=> magie {pm['actuels']}/{pm['max']}"


def faire_encaisser(a):
    with Fiche(a.cible) as p:
        p.nommer(a, "Encaisser")
        ca = 0 if a.sans_armure else (p.f.get("armure") or {}).get("ca", 0)
        c = frapper(a.degats, ca, p.f["pv"]["max"])
        p.ajuster("pv", -c["net"])
        if c["blessure"]:
            cle = c["blessure"] + "s"
            p.f[cle] = p.f.get(cle, 0) + 1
        suite = [ligne.replace("QUI", a.cible) for ligne in chute(p.f)] if not agit(p.f) else []
        return {"de": None, **bilan([c])}, "\n".join([texte_coup(c, ca), f"=> reporté : {p.f['pv']['actuels']}/{p.f['pv']['max']} PV. Ne pas le refaire.", *suite])


# ---------- Site ----------
def animation(commande, r):
    def groupe(nom, j):
        return {"nom": nom, "faces": 20, "des": [{"v": j["de"], "ok": j["reussi"]}], "texte": f"{mot(j)}, sur {j['total']}"}

    def six(nom, des):
        return {"nom": nom, "faces": 6, "des": [{"v": d} for d in des], "texte": str(sum(des))}

    def ton(j, ok=None):
        ok = j["reussi"] if ok is None else ok
        return "desastre" if j["maladresse"] else ("triomphe" if j["critique"] else "reussite") if ok else "echec"

    def lances(liste):
        return [g for g in liste if g["des"] and g["des"][0]["v"] is not None]
    if commande == "initiative":
        return {"groupes": [{"nom": "Initiative", "faces": 20, "des": [{"v": r["de"]}]}], "verdict": str(r["score"]), "ton": "neutre"}
    if commande == "oppose":
        return {"groupes": lances(groupe(n, r[c]) for n, c in zip(r["noms"], "ab")), "ton": "neutre", "gagnant": r["gagnant"], "verdict": f"{r['gagnant']} l'emporte"}
    if commande in ("intimider", "railler"):
        return {"groupes": lances([groupe("Jet", r["a"]), groupe("Trempe", r["b"])]), "verdict": "Touché" if r["touche"] else "Sans effet", "ton": ton(r["a"], r["touche"])}
    coups = [six("Dégâts", c["des"]) for c in r.get("coups", []) if c["des"]]
    if commande == "attaque":
        groupes = lances([*([groupe("Feinte", r["feinte"])] if "feinte" in r else []), *(groupe("Attaque", j) for j in r["attaques"]),
                          *(groupe("Défense", j) for j in r["defenses"])])
        premier = min(r["attaques"], key=lambda j: j["de"] or 99)
        return {"groupes": groupes + coups, "verdict": f"Touché, {r['total_degats']} PV" if r["touche"] else "Manqué",
                "ton": ton({**premier, "maladresse": premier["maladresse"] and not r["touche"]}, r["touche"])}
    if commande == "sort":
        groupes = lances([groupe("Sort", r["jet"]), *([groupe("Résistance", r["resiste"])] if "resiste" in r else [])])
        return {"groupes": groupes + coups, "verdict": "Le sort prend" if r["touche"] else "Sans effet", "ton": ton(r["jet"], r["touche"])}
    if commande == "encaisser":
        return {"groupes": coups, "verdict": f"{r['total_degats']} PV" if r["total_degats"] else "Rien", "ton": "echec" if r["total_degats"] else "reussite"}
    groupes = ([groupe("", r)] if r.get("de") is not None else []) + ([six("PV", r["des"])] if r.get("des") else [])
    if not groupes:
        return {"groupes": [], "verdict": "Impossible", "ton": "echec"} if "reussi" in r else None
    if "reussi" not in r:
        return {"groupes": groupes, "verdict": f"+{sum(r['des'])} PV", "ton": "neutre"}
    return {"groupes": groupes, "verdict": "Maladresse" if r["maladresse"] else "Critique" if r["critique"] else "Réussite" if r["reussi"] else "Échec", "ton": ton(r)}


# ---------- Commandes ----------
def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    lus = argparse.ArgumentParser(add_help=False)          # remplis par la lecture des fiches
    for o in ("--defense-b", "--volonte-b", "--trempe-b", "--athletisme-b", "--force-b", "--feinte-trait"):
        lus.add_argument(o, type=lire_trait, help="lu sur la fiche")
    for o, defaut in (("--ca-b", None), ("--pv-b", 0), ("--actions", None), ("--faites", 0), ("--faites-b", 0), ("--charge-niveau", 0), ("--arme-critique", 0)):
        lus.add_argument(o, type=int, default=defaut, help="lu sur la fiche")
    lus.add_argument("--fleches", help="compteur de munitions, lu sur la fiche")
    lus.add_argument("--actions-b", type=positif, help="actions de la cible par round")
    lus.add_argument("--a-joue-b", action="store_true", help="la cible a déjà joué : tout ce qui lui reste sert à se défendre")

    def ajoute(nom, aide, f, bonus=True, qui=False):
        s = sp.add_parser(nom, parents=[commun, lus], help=aide)
        if bonus:
            s.add_argument("--bonus", type=lire_trait, required=True, help="Furtivité, Force+Escalade ou Nom:14")
        if qui:
            s.add_argument("cible", nargs="?", default="pj")
        if nom != "oppose":
            s.add_argument("--mod", type=lire_mod, action="append", default=[], help="pluie:-1 (répétable)")
        s.set_defaults(f=f)
        return s
    s = ajoute("test", "un jet de compétence", faire_test)
    s.add_argument("--difficulte", type=difficulte, default=0, help=", ".join(DIFFICULTES))
    s.add_argument("--destin", action="store_true", help="Humain : +5 à un jet physique, dépense le compteur Destin")
    s = ajoute("oppose", "deux jets, la plus grande marge gagne", faire_oppose, bonus=False)
    for x in "ab":
        s.add_argument(f"--{x}", type=lire_trait, required=True)
        s.add_argument(f"--mod-{x}", type=lire_mod, action="append", default=[])
        s.add_argument(f"--nom-{x}", default=x.upper())
    s.add_argument("--destin", action="store_true", help="Humain : +5 au jet physique de A")
    ajoute("initiative", "1D20 + Rapidité + Réflexe de Combat", faire_initiative)
    s = ajoute("attaque", "une ou plusieurs attaques, défenses et dégâts", faire_attaque)
    s.add_argument("--degats", type=lire_degats, required=True, help="4D6+20, bonus compris")
    s.add_argument("--mod-degats", type=lire_mod, action="append", default=[])
    s.add_argument("--mod-b", type=lire_mod, action="append", default=[], help="à chaque défense")
    s.add_argument("--attaques", type=positif, help="actions consacrées à l'attaque ; par défaut la moitié, arrondie au-dessus")
    s.add_argument("--defenses", type=positif, help="actions que la cible consacre à se défendre")
    s.add_argument("--feinte", action="store_true", help="une action de plus : gêne la première défense")
    s.add_argument("--charge", action="store_true", help="une action de plus, avec 5 m d'élan")
    s.add_argument("--destin", action="store_true", help="Humain : +5 à ces attaques")
    s = ajoute("sort", "lancer un sort ou un miracle", faire_sort)
    s.add_argument("--sort", required=True)
    s.add_argument("--nv", type=positif, help="puissance, si le trait est donné à la main")
    s.add_argument("--b", type=lire_trait, help="résistance de la cible, à la main")
    s.add_argument("--mod-b", type=lire_mod, action="append", default=[])
    s.add_argument("--patient", help="qui reçoit le soin")
    s.add_argument("--suite", action="store_true", help="autre cible du même sort : rien à payer")
    for nom, aide in (("intimider", "la cible se défend moins bien"), ("railler", "la cible attaque moins bien")):
        s = ajoute(nom, aide, faire_menace)
        s.add_argument("--b", type=lire_trait, help="Trempe de la cible, à la main")
        s.add_argument("--mod-b", type=lire_mod, action="append", default=[])
    ajoute("peur", "jet de Trempe devant l'horreur", faire_peur).add_argument("--niveau", type=int, choices=range(1, 21), required=True, metavar="1-20")
    s = ajoute("medecine", "soigner une blessure", faire_medecine)
    s.add_argument("--patient", required=True)
    s.add_argument("--blessure", choices=["grave", "critique"], default="grave")
    ajoute("rage", "Berserker", faire_rage, False, True).add_argument("--fin", action="store_true")
    ajoute("endurer", "Dur à Cuire : ignorer une blessure", faire_endurer, False, True).add_argument("--fin", action="store_true")
    ajoute("guerir", "Auto-Guérison ou nuit de repos", faire_guerir, False, True).add_argument("--nuit", action="store_true")
    ajoute("mediter", "retrouver des points de magie", faire_mediter, False, True).add_argument("--heures", type=positif, default=1)
    s = ajoute("encaisser", "dégâts sans attaquant", faire_encaisser, False, True)
    s.add_argument("--degats", type=lire_degats, required=True)
    s.add_argument("--sans-armure", action="store_true")
