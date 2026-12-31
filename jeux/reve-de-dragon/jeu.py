"""Dés et contrôles de Rêve de Dragon, 2e édition (livre du voyageur, p. 16-20 et 41-72 ; haut-rêve, p. 102-118).

  test --trait Agilité+Escalade --difficulte -3 [--mod pluie:-2] [--significative]     lu sur la fiche
  test --trait "Mêlée:12" --niveau 3 --difficulte -3                                   chiffres donnés
  oppose --a Agilité+Discrétion --b garde/Ouïe+Vigilance --nom-b "Le garde"            le plus discret, puis l'autre
  attaque --arme "Épée sorde" --contre groin-1 --difficulte -4 [--option finesse] [--b Esquive] [--sans-defense]
          [--demi-surprise | --surprise] [--charge] [--feinte] [--retenu]
  encaissement --dom 4 --protection 2 [--non-mortel] [--endurance 20]                  chute, piège
  seuil --trait Vie | Endurance | Moral                                                1d20 égal ou inférieur
  refoulement --points 4                                                               1d20 supérieur, sinon souffle
  initiative --trait "Épée sorde"                                                      facteur + 1d6
  rencontre --case D13 [--certaine]                                                    1d7 dans les TMR
  sort --trait Rêve+Oniros --difficulte -7 --cout 6 [--bonus-case 2]                     lancer un sort
  stress --trait "Points de rêve" --points 15                                          à l'aube
  ddr                                                                                  dé draconique
  maladresse [--sans-arme]

Un trait est une caractéristique, seule ou avec une compétence (« + »). Avec deux compétences, la plus basse compte.
« Points de rêve » et « Points de chance » prennent la valeur courante. L'état général de la fiche est ajouté, sauf --sans-etat.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))     # tmr.py, à côté
from commun import Erreur, de, positif, score, trouver_nom  # noqa: E402
from fiche import ajuster
from tactique import etats, metres, plat
from tmr import CASES, HUMIDES, lire_case, nommer  # noqa: E402

CARACS = {"taille": "Taille", "apparence": "Apparence", "constitution": "Constitution", "force": "Force", "agilite": "Agilité",
          "dexterite": "Dextérité", "vue": "Vue", "ouie": "Ouïe", "odorat_gout": "Odorat-goût", "volonte": "Volonté",
          "intellect": "Intellect", "empathie": "Empathie", "reve": "Rêve", "chance": "Chance"}
DERIVEES = {"melee": "Mêlée", "tir": "Tir", "lancer": "Lancer", "derobee": "Dérobée"}

FAMILLES = {
    -4: "Bricolage, Chant, Course, Cuisine, Danse, Dessin, Discrétion, Escalade, Saut, Séduction, Vigilance",
    -6: "Bouclier, Corps à corps, Esquive, Dague, Épée à 1 main, Épée à 2 mains, Fléau, Hache à 1 main, Hache à 2 mains, Lance, "
        "Masse à 1 main, Masse à 2 mains, Arme d'hast",
    -8: "Charpenterie, Comédie, Commerce, Équitation, Maçonnerie, Musique, Pickpocket, Survie en cité, Survie en extérieur, "
        "Survie en désert, Survie en forêt, Survie dans les glaces, Survie en marais, Survie en montagne, Survie en sous-sol, "
        "Travestissement, Arbalète, Arc, Fronde, Dague de jet, Javelot, Fouet, Hache de jet",
    -11: "Acrobatie, Chirurgie, Jeu, Jonglerie, Maroquinerie, Métallurgie, Natation, Navigation, Orfèvrerie, Serrurerie, "
         "Alchimie, Astrologie, Botanique, Écriture, Légendes, Médecine, Zoologie, Oniros, Hypnos, Narcos, Thanatos",
}
BASES = {c: base for base, noms in FAMILLES.items() for c in noms.split(", ")}
CONNAISSANCES = ("Alchimie", "Astrologie", "Botanique", "Écriture", "Légendes", "Médecine", "Zoologie")
DRACONIC = ("Oniros", "Hypnos", "Narcos", "Thanatos")
TRONCS = (("Corps à corps", "Dague", "Esquive"), ("Épée à 1 main", "Hache à 1 main", "Masse à 1 main", "Fléau", "Lance"),
          ("Épée à 2 mains", "Hache à 2 mains", "Masse à 2 mains", "Arme d'hast"))
# Caractéristique qui va de soi : « --b Esquive » suffit en combat.
NATURELLES = {"Esquive": "derobee", **{c: "melee" for c in FAMILLES[-6].split(", ") if c != "Esquive"},
              "Arbalète": "tir", "Arc": "tir", "Fronde": "tir", "Dague de jet": "lancer", "Javelot": "lancer", "Fouet": "lancer", "Hache de jet": "lancer"}
LENTES = ("Épée à 2 mains", "Hache à 2 mains", "Masse à 2 mains", "Arme d'hast", "Fléau")

QUALITES = ("échec total", "échec particulier", "échec", "réussite normale", "réussite significative", "réussite particulière")
TACHES = (-4, -2, 0, 1, 2, 3)
QUALITE_OBJET = (-6, -4, -2, 0, 1, 2)
STRESS = (0, 10, 20, 50, 75, 100)
GRAVITES = ("légère", "grave", "critique")

MALADRESSES = {
    "assomme": "Assommé net : endurance à 0 et -1 point de vie.",
    "bouscule": "Compagnon bousculé : il réussit Empathie+Vigilance à -1d6, ou il est en demi-surprise jusqu'à la fin du round suivant.",
    "chute": "Chute : encaissement à -1d6 sur la table des coups non mortels.",
    "desarme": "Désarmé.",
    "choc": "Arme choquée : jet de résistance de l'arme à -2d6 ; raté, elle perd autant de points de résistance.",
    "desequilibre": "Déséquilibré : Agilité+Vigilance à -1d6, ou demi-surprise jusqu'à la fin du round suivant.",
    "faux": "Faux mouvement : perte de 2d6 points d'endurance.",
}
ARME = [(2, "assomme"), (3, "bouscule"), (4, "chute"), (5, "desarme"), (7, "choc"), (9, "desequilibre"), (12, "faux"),
        (14, "desequilibre"), (16, "choc"), (17, "desarme"), (18, "chute"), (19, "bouscule"), (20, "assomme")]
SANS_ARME = [(2, "assomme"), (3, "bouscule"), (4, "chute"), (7, "desequilibre"), (14, "faux"), (17, "desequilibre"),
             (18, "chute"), (19, "bouscule"), (20, "assomme")]

RENCONTRES = [("Messager des rêves", "2d4"), ("Passeur des rêves", "2d4"), ("Fleur des rêves", "1d6"), ("Mangeur de rêve", "1d6"),
              ("Changeur de rêve", "2d6"), ("Briseur de rêve", "2d6"), ("Reflet d'ancien rêve", "2d6"),
              ("Tourbillon blanc", "2d6"), ("Tourbillon noir", "2d8"), ("Rêve de Dragon", "7+ddr")]
# Dernier résultat de chaque rencontre, dans l'ordre ci-dessus (0 : impossible).
TABLE_RENCONTRES = {
    ("cité", "sanctuaire"): (25, 50, 65, 70, 80, 85, 90, 94, 97, 100),
    ("plaines", "pont"): (20, 40, 55, 60, 75, 82, 88, 93, 97, 100),
    ("collines", "forêt"): (15, 30, 42, 54, 69, 82, 88, 93, 97, 100),
    ("monts", "désert"): (10, 20, 26, 44, 59, 75, 85, 92, 97, 100),
    ("fleuve", "lac"): (5, 10, 13, 37, 49, 65, 79, 89, 97, 100),
    ("marais", "gouffre"): (2, 4, 5, 29, 39, 60, 75, 86, 97, 100),
    ("nécropole", "désolation"): (0, 0, 0, 20, 30, 50, 65, 80, 97, 100),
}


# ---------- Calculs, sans hasard donc testables ----------
def chances(carac, ajustement):
    """Table de résolution (p. 17). De -11 à -16, seul un 01 réussit ; au-delà, rien."""
    if ajustement <= -11:
        return 1 if ajustement >= -16 else 0
    if ajustement == -10:
        return max(1, carac // 4) if carac else 0
    if ajustement == -9:
        return max(1, carac // 2) if carac else 0
    return max(1, carac * (ajustement + 10) // 2) if carac else 0


def seuils(pc, ajustement=0):
    """(particulière jusqu'à, significative jusqu'à, échec particulier dès, échec total dès), p. 18."""
    if ajustement <= -17:
        return 0, 0, 1, 1
    if ajustement <= -11:
        return 0, 0, 2, {-11: 90, -12: 70, -13: 50, -14: 30, -15: 10, -16: 2}[ajustement]
    part, bande = -(-pc // 5), max(1, -(-pc // 5))
    if pc > 100:
        return part, pc // 2, 101, 101
    return part, pc // 2, 80 + bande, min(100, 91 + (bande + 1) // 2)


def qualite(jet, pc, ajustement=0):
    """Rang dans QUALITES."""
    part, signif, ep, et = seuils(pc, ajustement)
    if jet <= pc and not (pc >= 100 and jet == 100):
        return 5 if jet <= part else 4 if jet <= signif else 3
    return 0 if jet >= et else 1 if jet >= ep else 2


def dom_personnel(taille, force):
    """+dom selon la moyenne de Taille et Force (monde, p. 203)."""
    m = (taille + force) // 2
    table = [-5, -4, -3, -3, -2, -1, -1, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 11]
    return table[max(1, min(m, 32)) - 1]


def seuil_constitution(con):
    return next(sc for borne, sc in ((8, 2), (11, 3), (14, 4), (17, 5), (20, 6), (23, 7), (26, 8), (29, 9), (99, 10)) if con <= borne)


def seuil_sustentation(taille):
    return next(s for borne, s in ((5, 1), (9, 2), (13, 3), (16, 4), (19, 5), (21, 6), (99, 7)) if taille <= borne)


def derivees(c):
    """Caractéristiques dérivées, points et seuils d'un humanoïde (p. 11 et 26-28)."""
    tir = (c["vue"] + c["dexterite"]) // 2
    vie = -(-(c["taille"] + c["constitution"]) // 2)
    endurance = max(c["taille"] + c["constitution"], vie + c["volonte"])
    return {"derivees": {"melee": (c["force"] + c["agilite"]) // 2, "tir": tir, "lancer": (tir + c["force"]) // 2,
                         "derobee": (21 - c["taille"] + c["agilite"]) // 2},
            "vie": vie, "endurance": endurance, "fatigue": 2 * endurance, "dom": dom_personnel(c["taille"], c["force"]),
            "sc": seuil_constitution(c["constitution"]), "sust": seuil_sustentation(c["taille"]),
            "encombrement": (c["taille"] + c["force"]) / 2}


# Cases en plus selon le reste de l'endurance divisée par 6 : trois segments pour les lignes 0 et -1, un pour -2 à -7 (p. 28).
RESTES = ("000000000000", "000001000001", "001001001001", "001011001011", "011011011011", "011111011111")


def segments(endurance):
    return [endurance // 6 + int(x) for x in RESTES[endurance % 6]]


def malus_fatigue(cochees, endurance):
    reste = cochees
    if reste <= 0:
        return 0
    for i, s in enumerate(segments(endurance)):
        reste -= s
        if reste <= 0:
            return -([0, 0, 0, 1, 1, 1, 2, 3, 4, 5, 6, 7][i])
    return -7


def blessure(total, non_mortel=False):
    """Table des blessures (p. 46) : (nom, dés d'endurance ou None si elle tombe à 0, points de vie)."""
    if non_mortel:
        return (("contusion", (1, 4), 0) if total <= 10 else ("contusion", (1, 6), 0) if total <= 15
                else ("légère", (2, 6), 0) if total <= 19 else ("légère", None, 1))
    return (("contusion", (1, 4), 0) if total <= 10 else ("légère", (1, 6), 0) if total <= 15
            else ("grave", (2, 6), 2) if total <= 19 else ("critique", None, 4 + total - 20))


def cout_niveau(niveau):
    """Points d'expérience pour atteindre ce niveau depuis le précédent (p. 76)."""
    return (5 if niveau <= -8 else 10 if niveau <= -4 else 15 if niveau <= 0 else 20 if niveau <= 4 else
            30 if niveau <= 6 else 40 if niveau <= 8 else 60 if niveau <= 10 else 100)


def cout_competence(nom, niveau):
    """Depuis la base de sa famille. Thanatos coûte double."""
    return sum(cout_niveau(n) for n in range(BASES[nom] + 1, niveau + 1)) * (2 if nom == "Thanatos" else 1)


def cout_creation(f):
    """Points d'expérience d'un archétype de départ : compétences (tronc commun compté une fois) et sorts."""
    comp = f.get("competences", {})
    total = sum(cout_competence(n, v) for n, v in comp.items() if n in BASES)
    for tronc in TRONCS:
        communs = sorted((min(0, comp[n]) for n in tronc if comp.get(n, -99) > BASES[n]), reverse=True)
        total -= sum(cout_competence(tronc[0], n) for n in communs[1:])
    return total + sum(s.get("cout_xp", 10 * abs(s["difficulte"])) for s in f.get("sorts", []) if isinstance(s.get("difficulte"), int))


# ---------- Fiches ----------
def etat_general(f):
    """Malus total, et son détail."""
    vie, end = f.get("vie") or {}, (f.get("endurance") or {}).get("max")
    d = {"vie perdue": (vie.get("actuels", vie.get("max", 0)) - vie.get("max", 0)) - vie.get("en_dessous", 0),
         "fatigue": malus_fatigue((f.get("fatigue") or {}).get("cochees", 0), end) if end else 0,
         "ivresse": -abs(f.get("ethylisme") or 0), "surcharge": -abs(f.get("surcharge") or 0)}
    d = {k: v for k, v in d.items() if v}
    return sum(d.values()), d


def presentation(f):
    vie, end = f.get("vie") or {}, f.get("endurance") or {}
    alertes, sc = [], f.get("sc")
    sous = vie.get("en_dessous", 0)
    if sc is not None and sous > sc:
        return {"alerte": "Mort : son Dragon se réveille"}
    if vie.get("max") and vie.get("actuels", 1) == 0:
        alertes.append(f"Coma : {-sous} point(s) de vie" + (f", mort sous {-sc}" if sc is not None else ""))
    elif end.get("max") and end.get("actuels", 1) == 0:
        alertes.append("Évanoui")
    if (f.get("reve") or {}).get("actuels", 1) == 0:
        alertes.append("Endormi : plus de points de rêve")
    malus, detail = etat_general(f)
    if malus:
        alertes.append(f"État général {malus} ({', '.join(detail)})")
    ouvertes = [b["gravite"] for b in f.get("blessures", []) if not b.get("soignee") and b.get("gravite") in GRAVITES[1:]]
    if ouvertes:
        alertes.append("Blessure à soigner : " + ", ".join(ouvertes))
    return {"alerte": " · ".join(alertes)} if alertes else {}


def initiative(f):
    """L'état général est déjà compté par « des.py initiative ». La Mêlée départage."""
    return 0, f.get("derivees", {}).get("melee", 0)


DELAIS = {"légère": 2, "grave": 4, "critique": 6}      # jours avant le jet de guérison


def effacer_segment(cochees, endurance):
    """Fatigue après une heure draconique de sommeil : le segment entamé s'efface."""
    debut = 0
    for s in segments(endurance):
        if cochees <= debut + s:
            break
        debut += s
    return min(cochees, debut)


def recuperer(f, r):
    """Endurance, fatigue, rêve, puis la suite de l'aube (REGLES.md, sections 2, 4, 6 et 7). Appelé quand le temps passe."""
    heures = r.periodes("sommeil", 120, r.repos)       # heures draconiques
    plaies = f.setdefault("blessures", []) if f.get("blessures") else []
    con, vie = f.get("caracs", {}).get("constitution", 10), f.get("vie") or {}
    manque = max(0, vie.get("max", 0) - vie.get("actuels", vie.get("max", 0))) + (vie.get("en_dessous") or 0)
    if end := r.lu("endurance"):
        if any(b.get("gravite") in GRAVITES[1:] and not b.get("soignee") for b in plaies):
            if end[0] < end[1]:
                r.dire("l'endurance ne revient pas tant qu'une blessure grave ou critique n'est pas soignée")
        else:
            graves = {b.get("gravite") for b in plaies}
            plafond = max(0, end[1] - 2 * manque)
            plafond = min(plafond, 1) if "critique" in graves else plafond // 2 if "grave" in graves else plafond
            r.plafonds["endurance"] = plafond
            but = plafond if heures else min(plafond, end[1] // 2, end[0] + r.periodes("endurance", 5, r.veille))
            r.changer("endurance", max(0, but - end[0]))
        if r.lu("fatigue"):
            cochees = f["fatigue"]["cochees"]
            for _ in range(min(heures, 12)):
                cochees = effacer_segment(cochees, end[1])
            r.changer("fatigue", cochees - f["fatigue"]["cochees"])
    reve = f.get("reve") or {}
    for _ in range(heures):
        if reve.get("actuels", 0) >= reve.get("seuil", 0):
            break
        d, texte = faire_ddr()
        r.changer("reve", min(d["total"], reve["seuil"] - reve["actuels"]))
        r.dire(f"sommeil, {texte[0].lower()}{texte[1:]}")
    gueries = guerir_blessures(f, r, plaies, con, manque)
    for _ in range(r.nuits):
        aube(f, r, con, gueries)
    if r.nuits:
        r.dire("reste à voir : faim et soif, nouveau nombre astral")


def apprendre(f, a, r):
    """Expérience d'exercice (p. 72) : une réussite particulière sous un ajustement négatif, notée sur la fiche."""
    jet = r.get("attaque") if a.commande == "attaque" else r
    n = (jet or {}).get("experience")
    if not n or a.commande == "attaque" and not r.get("touche"):
        return []
    nom = jet["nom"].rpartition(", ")[2]
    carac, *comp = [x.strip() for x in nom.split("+")]
    if not comp:
        arme = next((x for x in f.get("armes", []) if x["nom"] == carac), {})
        carac, comp = "Caractéristique au choix", [arme.get("competence", carac)]
    x = f.setdefault("experience", {})
    for cle, gain in ((comp[-1], n - n // 2), (carac, n // 2)):
        if gain:
            x[cle] = x.get(cle, 0) + gain
    return [f"Expérience notée sur la fiche : {comp[-1]} +{n - n // 2}" + (f", {carac} +{n // 2}" if n > 1 else "") + ". Ne pas la refaire."]


def guerir_blessures(f, r, plaies, con, manque):
    """Un jet de Constitution par délai écoulé. Vrai s'il ne reste aucune blessure."""
    for b in list(plaies):
        if b.get("gravite") not in DELAIS:
            continue
        b["age"] = b.get("age", 0) + r.minutes
        while b["gravite"] in DELAIS and b["age"] >= (delai := DELAIS[b["gravite"]] * 1440 * (1 if b.get("soignee") else 3)):
            b["age"] -= delai
            x, texte = lancer("Constitution", con, b.get("bonus", 0) + sum(n for _, n in r.mods) - manque)
            r.jet("test", f"Guérison d'une blessure {b['gravite']}", x, texte)
            if x["reussi"]:
                rang = GRAVITES.index(b["gravite"])
                if not rang:
                    plaies.remove(b)
                    break
                b["gravite"] = GRAVITES[rang - 1]
    return not any(b.get("gravite") in DELAIS for b in plaies)


def aube(f, r, con, gueries):
    """Stress, points de vie, moral, chance, rêve au-dessus du seuil : dans l'ordre du livre."""
    reve, vie = f.get("reve") or {}, f.get("vie") or {}
    if f.get("stress"):
        x, texte = faire_stress(argparse.Namespace(trait=("Rêve actuel", reve.get("actuels", 0)), points=f["stress"]))
        r.changer("stress", x["reste"] - f["stress"])
        r.jet("stress", "Aube, stress", x, texte)
    manque = max(0, vie.get("max", 0) - vie.get("actuels", 0)) + (vie.get("en_dessous") or 0)
    if manque and gueries:
        x, texte = lancer("Constitution", con, sum(n for _, n in r.mods) - manque)
        r.jet("test", "Aube, points de vie", x, texte)
        r.changer("vie", 2 if x["rang"] == 5 else 1 if x["reussi"] else -1 if x["rang"] == 0 else 0)
    if isinstance(f.get("moral"), int):
        x, texte = faire_seuil(argparse.Namespace(trait=("Moral", 10 + f["moral"])))
        n = -1 if f["moral"] > 0 and not x["reussi"] else 1 if f["moral"] <= 0 and x["reussi"] else 0
        if n:
            f["moral"] += n
        r.jet("seuil", "Aube, moral", x, f"{texte} Moral : {signe(f['moral'])}.")
    if f.get("haut_revant") is False and not r.baisse("chance"):
        r.changer("chance", 1)
    if reve.get("actuels", 0) > reve.get("seuil", 99):
        r.changer("reve", -1)


def controler(f):
    err, pj, c = [], f.get("type") == "pj", f.get("caracs", {})
    err += [f"caracs.{n} : nombre attendu" for n, v in c.items() if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 40]
    err += [f"caractéristique inconnue : {n}" for n in c if n not in CARACS and n != "perception"]
    comp = f.get("competences", {})
    err += [f"compétence {n} : nombre attendu" for n, v in comp.items() if not isinstance(v, int) or isinstance(v, bool)]
    for a in f.get("armes", []):
        if not isinstance(a.get("dom"), int):
            err.append(f"arme {a.get('nom', '?')} : dom (nombre, bonus personnel compris) attendu")
        try:
            arme_chiffres(f, a)
        except Erreur as e:
            err.append(str(e))
    p = (f.get("armure") or {}).get("points", 0)
    if not isinstance(p, int):
        err.append("armure.points : nombre attendu")
    err += [f"blessure inconnue : {b.get('gravite')}" for b in f.get("blessures", []) if b.get("gravite") not in GRAVITES]
    if pj:
        err += [f"caracs.{n} manquante" for n in CARACS if n not in c]
        err += [f"compétence inconnue : {n} (voir regles/creation.md)" for n in comp if n not in BASES]
        if not err:
            attendu = derivees(c)
            for cle, v in attendu["derivees"].items():
                if f.get("derivees", {}).get(cle) != v:
                    err.append(f"derivees.{cle} : {v} attendu (creation.py --ecrire)")
            for cle, chemin in (("vie", "vie"), ("endurance", "endurance"), ("fatigue", "fatigue")):
                if (f.get(chemin) or {}).get("max") != attendu[cle]:
                    err.append(f"{chemin}.max : {attendu[cle]} attendu (creation.py --ecrire)")
            if f.get("dom") != attendu["dom"] or f.get("sc") != attendu["sc"]:
                err.append(f"dom et sc : {attendu['dom']} et {attendu['sc']} attendus (creation.py --ecrire)")
    return err


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "oppose", "attaque", "seuil", "initiative", "sort", "stress")
COMMANDES_DEUX = ("oppose", "attaque")


def signe(n):
    return f"{n:+d}"


def niveau(f, nom):
    """Niveau d'une compétence, ou celui de base si la fiche ne la donne pas."""
    comp = f.get("competences", {})
    exact = trouver_nom([*comp, *(n for n in BASES if n not in comp)], nom)
    return exact, comp.get(exact, BASES.get(exact, 0))


def caracteristiques(f):
    v = {CARACS[k]: x for k, x in f.get("caracs", {}).items() if k in CARACS}
    v |= {DERIVEES[k]: x for k, x in f.get("derivees", {}).items() if k in DERIVEES}
    if "perception" in f.get("caracs", {}):       # animaux : une seule caractéristique pour tous les sens
        v |= dict.fromkeys(("Perception", "Vue", "Ouïe", "Odorat-goût"), f["caracs"]["perception"])
    for nom, chemin in (("Points de rêve", "reve"), ("Points de chance", "points_chance"), ("Endurance", "endurance"), ("Vie", "vie")):
        j = f.get(chemin)
        if isinstance(j, dict) and isinstance(j.get("actuels"), int):
            v[nom] = j["actuels"]
    v["Moral"] = 10 + (f.get("moral") or 0)
    return v


def arme_chiffres(f, a):
    """(caractéristique, niveau) d'une arme : écrits sur elle (créatures) ou tirés de sa compétence."""
    if isinstance(a.get("carac"), int) and isinstance(a.get("niveau"), int):
        return a["carac"], a["niveau"]
    if not a.get("competence"):
        raise Erreur(f"arme {a.get('nom', '?')} : donner competence, ou carac et niveau")
    nom, n = niveau(f, a["competence"])
    if nom not in NATURELLES:
        raise Erreur(f"arme {a.get('nom', '?')} : {nom} n'est pas une compétence de combat")
    return f.get("derivees", {}).get(NATURELLES[nom], 10), n


def valeur(f, nom):
    """« Agilité+Escalade » : (« Agilité + Escalade », « 14+3 »). Une arme ou une compétence de combat suffit seule."""
    if ":" in nom:
        raise Erreur("Chiffres donnés à la main : --trait \"Mêlée:12\" --niveau 3.")
    morceaux = [x.strip() for x in nom.split("+") if x.strip()]
    c = caracteristiques(f)
    if len(morceaux) == 1:
        armes = {a["nom"]: a for a in f.get("armes", [])}
        actions = f.get("actions", {})                # créatures : {"Esquive": [11, 3]}
        exact = trouver_nom(list(dict.fromkeys([*c, *armes, *actions, *NATURELLES])), morceaux[0])
        if exact in c:
            return exact, str(c[exact])
        if exact in actions:
            carac, n = actions[exact]
        elif exact in armes:
            carac, n = arme_chiffres(f, armes[exact])
        else:
            carac, n = f.get("derivees", {}).get(NATURELLES[exact], 10), niveau(f, exact)[1]
        return exact, f"{carac}{signe(n)}"
    carac = trouver_nom(list(c), morceaux[0])
    comp = [niveau(f, x) if x.lower() not in {a.lower() for a in f.get("actions", {})}
            else next((n, v[1]) for n, v in f["actions"].items() if n.lower() == x.lower()) for x in morceaux[1:]]
    for n, v in comp:
        if n in CONNAISSANCES + DRACONIC and v == -11:
            raise Erreur(f"{f.get('nom')} ignore tout de la compétence {n} (-11) : elle ne peut pas servir.")
    return " + ".join([carac, *(n for n, _ in comp)]), f"{c[carac]}{signe(min(v for _, v in comp))}"


def trouver_arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    return armes[trouver_nom(list(armes), nom)]


def arme(f, nom):
    a = trouver_arme(f, nom)
    carac, n = arme_chiffres(f, a)
    comp = a.get("competence", "")
    genre = a.get("genre") or {"tir": "tir", "lancer": "lancer"}.get(NATURELLES.get(comp), "melee")
    return ["--a", f"{a['nom']}:{carac}", "--niveau", str(n), "--dom", str(a["dom"]), "--genre", genre,
            *(["--non-mortel"] if a.get("non_mortel") else []), *(["--lente"] if a.get("lente") or comp in LENTES else []),
            *(["--naturelle"] if a.get("naturelle") or comp == "Corps à corps" else [])]


def acteur(f):
    n, _ = etat_general(f)
    return ["--etat", str(n)] if n else []


def defenses(f):
    """[(nom, caractéristique, niveau)] : bouclier et esquive."""
    options = []
    for nom in ("Bouclier", "Esquive"):
        if nom in f.get("actions", {}):
            options.append((nom, *f["actions"][nom]))
        elif nom in f.get("competences", {}) and (nom == "Esquive" or f.get("bouclier")):
            options.append((nom, f.get("derivees", {}).get(NATURELLES[nom], 10), f["competences"][nom]))
    return options


def cible(f):
    """Protection, endurance et meilleure défense de la cible."""
    options = defenses(f)
    r = ["--protection", str((f.get("armure") or {}).get("points", 0))]
    if options:
        nom, carac, n = max(options, key=lambda o: chances(o[1], o[2]))
        r += ["--b", f"{nom}:{carac}{signe(n)}"]
    etat = etat_general(f)[0]
    end = (f.get("endurance") or {}).get("actuels")
    return r + (["--etat-b", str(etat)] if etat else []) + (["--endurance", str(end)] if isinstance(end, int) else [])


def perte(r):
    return r.get("perte_endurance", 0)


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
ALLONGE = 3            # une cible à 2 ou 3 m se rejoint sans rien perdre
_DEMI = {"resume": "demi-surprise : ses jets demandent une significative, +1 aux dommages subis ; deux causes, surprise totale",
         "surprise": True, "options": ["--attaquant-demi-surpris"], "options_tests": ["--significative"]}
ETATS = {
    "Sonné": _DEMI, "À terre": _DEMI, "Déséquilibré": _DEMI, "Demi-surprise": _DEMI,
    "Évanoui": {"interdit": "il est évanoui.", "resume": "surprise totale", "surprise_totale": True},
    "Endormi": {"interdit": "il dort.", "resume": "surprise totale", "surprise_totale": True},
    "Ligoté": {"interdit": "il est ligoté.", "resume": "surprise totale", "surprise_totale": True},
    "En charge": {"note": "ni esquive ni initiative choisie jusqu'à la fin du round"},
}
CAS = {
    "de dos": {"surprise": True}, "demi-surprise": {"surprise": True}, "surprise totale": {"surprise_totale": True},
    "charge": {"options": ["--charge"], "effet": ("En charge", 1)}, "feinte": {"options": ["--feinte"]},
    "cible active": {"attaque": {"distance": -3}}, "cible en mouvement": {"attaque": {"distance": -4}}, "cible en zigzag": {"attaque": {"distance": -5}},
    "cible immobile": {"immobile": True},
    "taille ogre": {"attaque": {"distance": 2}}, "taille chien": {"attaque": {"distance": -2}},
    "taille chat": {"attaque": {"distance": -4}}, "taille souris": {"attaque": {"distance": -8}},
}
ACTIONS = ("Une action par round : attaquer, ou se déplacer (12 m, 24 m en courant), pas les deux. Une cible à 2 ou 3 m se rejoint sans rien perdre.",
           "Défense : une parade par arme ou bouclier, une seule esquive par round. Une arme qui a paré n'attaque plus.",
           "En mêlée, l'attaquant choisit sa difficulté, de 0 à -10 ; le défenseur subit la même. Tirer sur une cible qui bouge : --cas \"cible en mouvement\".")
PORTEES = {"arc": (10, 20, 50), "arbalete": (15, 30, 70), "fronde": (8, 15, 25), "dague de jet": (3, 8, 15), "javelot": (6, 12, 20), "fouet": (2, 2, 2)}
PROJECTILES = {"Arc": -5, "Arbalète": -5, "Fronde": -4, "Dague de jet": -2, "Hache de jet": -2, "Javelot": -2, "Fouet": 0}
BOUCLIERS = {"leger": -3, "moyen": 0, "lourd": 3}


def genre(a, distance=None):
    g = a.get("genre") or NATURELLES.get(a.get("competence", ""), "melee")
    return "distance" if g in ("tir", "lancer", "distance") else "melee"


def munitions(ctx):
    voulu = ctx.arme.get("munitions") or {"Arc": "Flèches", "Arbalète": "Carreaux", "Fronde": "Pierres"}.get(ctx.arme.get("competence"))
    trouve = next((c for c in ctx.acteur.get("compteurs", {}) if voulu and plat(c).startswith(plat(voulu)[:5])), None)
    return (trouve, None) if trouve else None


def adversaire(f, a):
    """Difficulté d'attaque d'un adversaire ordinaire, quand l'outil joue son tour."""
    return ["--difficulte", "-3"] if genre(a) == "melee" else []


def deja(ctx, x):
    """Avec quoi ce combattant s'est déjà défendu ce round."""
    d = (x or {}).get("defenses") or {}
    return d.get("noms", []) if ctx.k and d.get("round") == ctx.k.d["round"] and ctx.k.d["round"] else []


def situation(ctx):
    """Portées, défense possible, une action et une esquive par round."""
    r, a = [], ctx.arme
    dites = [n for n, _ in ctx.situations_dites()]
    if ctx.x and ctx.k.d["round"]:
        pas = ctx.k.parcouru(ctx.x)["cases"] * ctx.k.reglage.case if ctx.k.reglage.cases else 0
        if pas > ALLONGE and "charge" not in dites:
            raise Erreur(f"{ctx.x['nom']} s'est déplacé de {pas:g} m ce round : pas d'attaque dans le même round, sauf --cas charge. Pas de jet.")
        if a and a["nom"] in deja(ctx, ctx.x) and "--hors-tour" not in ctx.argv:
            raise Erreur(f"{ctx.x['nom']} a paré avec {a['nom']} ce round : elle n'attaque plus. Autre arme, ou round suivant. Pas de jet.")
    distance = ctx.genre == "distance"
    if distance and a and ctx.distance is not None:
        notees = metres(a, r"port[ée]es?\s+(\d[\d\s,.etm]*m)")
        bornes = a.get("portees") or (notees if len(notees) == 3 else next((v for n, v in PORTEES.items() if plat(a["nom"]).startswith(n)), None))
        if bornes:
            if ctx.distance > bornes[2]:
                raise Erreur(f"Hors de portée : {a['nom']} porte à {bornes[2]:g} m au plus, la cible est à {ctx.distance:g} m. Pas de jet.")
            if n := 0 if ctx.distance <= bornes[0] else -3 if ctx.distance <= bornes[1] else -5:
                r.append(("moi", "Portée moyenne" if n == -3 else "Portée extrême", {"attaque": n}))
    if ctx.cible is None:
        return r
    # La défense : celle que le MJ a écrite, sinon la meilleure encore disponible.
    ecrite = ctx.argv[ctx.argv.index("--b") + 1] if "--b" in ctx.argv[:-1] else None
    prises, fleche = deja(ctx, ctx.y), distance and a and a.get("competence") in ("Arc", "Arbalète")
    en_charge = any(n == "En charge" for n, _ in etats(ctx.jeu, ctx.y))
    if ecrite:
        nom = ecrite.split(":")[0]
        if nom in prises:
            raise Erreur(f"{ctx.y['nom']} s'est déjà défendu avec {nom} ce round : une seule fois chacune. Autre défense, ou --sans-defense. Pas de jet.")
        if "esquive" in plat(nom) and (fleche or en_charge):
            raise Erreur(("Une flèche ne s'esquive pas : --b Bouclier" if fleche else "Pas d'esquive pendant une charge : --b avec une arme") + ", ou --sans-defense. Pas de jet.")
    else:
        libres = [o for o in defenses(ctx.cible) if o[0] not in prises and not (o[0] == "Esquive" and (fleche or en_charge))]
        if not libres:
            return [*r, ("moi", "Plus de défense", {"options": ["--sans-defense"], "note": "la cible n'a plus de défense connue ce round ; une arme libre peut encore parer avec --b"})]
        nom, carac, n = max(libres, key=lambda o: chances(o[1], o[2]))
        r.append(("moi", "Défense", {"options": ["--b", f"{nom}:{carac}{signe(n)}"]}))
    if en_charge:
        r.append(("moi", "Charge", {"defense": -4}))
    if distance and a and "--difficulte-b" not in ctx.argv:
        d = PROJECTILES.get(a.get("competence"), -2) + (0 if "cible immobile" in dites else -3)
        if plat(nom) == "bouclier":
            b = ctx.cible.get("bouclier")
            d += next((v for n, v in BOUCLIERS.items() if n in plat(b.get("nom") if isinstance(b, dict) else b)), 0)
        r.append(("moi", "Projectile", {"options": ["--difficulte-b", str(d)]}))
    return r


def cible_affaiblie(ctx, regles):
    """Une cause de demi-surprise, ou deux : surprise totale."""
    toutes = [*regles, *(v for n, v in ctx.situations_dites() if not ctx.ecarte(n))]
    n = sum(bool(x.get("surprise")) for x in toutes)
    if n >= 2 or any(x.get("surprise_totale") for x in toutes):
        return ["--surprise"]
    return ["--demi-surprise"] if n else []


def couts(a, r):
    """Points de rêve d'un sort."""
    return {"reve": r["cout"]} if a.commande == "sort" and r and r.get("cout") else {}


def consequences(ctx, f, r):
    """Points de vie, blessure et choc de la cible ; défense dépensée pour ce round."""
    textes, effets, d = [], [], r.get("defense")
    if d and ctx.k.d["round"] and d["rang"] != 5:
        ctx.y["defenses"] = {"round": ctx.k.d["round"], "noms": [*deja(ctx, ctx.y), d["nom"].rpartition(", ")[2]]}
    if not r.get("touche"):
        return textes, effets
    if r["perte_vie"] and (f.get("vie") or {}).get("max"):
        ajuster(ctx.jeu, f, "vie", -r["perte_vie"])
        textes.append(f"Reporté : -{r['perte_vie']} point(s) de vie, reste {f['vie']['actuels']}/{f['vie']['max']}"
                      + (f", {f['vie']['en_dessous']} sous zéro" if f["vie"].get("en_dessous") else "") + ".")
    if r["blessure"] in GRAVITES and f.get("vie"):
        f.setdefault("blessures", []).append({"gravite": r["blessure"]})
        textes.append(f"Blessure {r['blessure']} notée sur la fiche. Ne pas la refaire ; ajouter seulement son « lieu » si elle compte.")
    if r["encaissement"].get("sonne"):
        effets.append(("Sonné", 2))
    return textes, effets


# ---------- Jets ----------
def trait(texte):
    """« Agilité + Escalade:14+3 » ou « Mêlée:12 » : (nom, caractéristique, niveau ou None)."""
    m = re.fullmatch(r"(?:(.*):)?\s*(\d{1,2})([+-]\d{1,2})?", texte)
    if not m:
        raise argparse.ArgumentTypeError(f"« {texte} » : attendu Agilité+Escalade (lu sur la fiche) ou Mêlée:12 avec --niveau.")
    return m[1] or "Jet", int(m[2]), int(m[3]) if m[3] else None


def ajustement(t, a, difficulte=0, etat=0, mods=(), niv=None):
    """Ajustement final et son détail."""
    details = [("difficulté", difficulte), ("compétence", niv if niv is not None else t[2] or 0),
               ("état général", etat), *mods]
    return sum(n for _, n in details), ", ".join(f"{nom} {signe(n)}" for nom, n in details if n)


def lancer(nom, carac, aj, detail="", exige=1, bonus=0):
    """Un jet de pourcentage. exige : 1 normal, 2 significative requise, 4 significative de significative."""
    pc, jet = chances(carac, aj) + bonus, de(100)
    q = qualite(jet, pc, aj)
    obtenu, limite = q, pc // exige
    if exige > 1 and q >= 3:
        # La particulière ne s'applique pas ; une réussite trop juste est un échec.
        q = 4 if jet <= limite else 2
    r = {"nom": nom, "carac": carac, "ajustement": aj, "chances": pc, "jet": jet, "qualite": QUALITES[q], "rang": q,
         "reussi": q >= 3, "limite": limite}
    if obtenu == 5 and exige == 1 and aj < 0:
        r["experience"] = -aj
    texte = (f"{nom} : {carac} à {signe(aj)}" + (f" ({detail})" if detail else "") + f" = {pc}%"
             + (f" (dont {bonus} de case)" if bonus else "") + (f", significative exigée ({limite}%)" if exige > 1 else "") + f". D100 : {jet:02d}. {QUALITES[q].capitalize()}.")
    return r, texte


def tirer(n, faces):
    return [de(faces) for _ in range(n)]


def faire_ddr(a=None):
    des = [de(8)]
    while des[-1] == 7:
        des.append(de(8))
    total = sum(x % 8 for x in des)
    return {"des": des, "total": total}, f"Dé draconique : {' + '.join(str(x % 8) for x in des)} = {total}" + (" (un rêve de Dragon s'il s'agit de dormir)" if total >= 7 else "")


def faire_test(a):
    etat = 0 if a.sans_etat else a.etat
    aj, detail = ajustement(a.trait, a, a.difficulte, etat, a.mod, a.niveau)
    r, texte = lancer(a.trait[0], a.trait[1], aj, detail, 2 if a.significative else 1)
    r |= {"taches": TACHES[r["rang"]], "qualite_objet": QUALITE_OBJET[r["rang"]]}
    texte += f" Points de tâche {signe(r['taches'])}, de qualité {signe(r['qualite_objet'])}."
    if r.get("experience"):
        texte += f" Expérience : {r['experience']} point(s), la plus grosse moitié en compétence."
    return r, texte


def nommer_acteur(a):
    """--qui suffit à nommer un figurant qui agit."""
    if a.nom_a == "A" and a.qui:
        a.nom_a = a.qui


def faire_oppose(a):
    """A agit en secret (discrétion, mensonge…) ; B n'a son jet que si A ne réussit pas parfaitement (p. 19)."""
    nommer_acteur(a)
    aj, detail = ajustement(a.a, a, a.difficulte, 0 if a.sans_etat else a.etat, a.mod, a.niveau)
    ra, ta = lancer(f"{a.nom_a}, {a.a[0]}", a.a[1], aj, detail)
    if ra["reussi"] or ra["rang"] == 0:
        gagnant = a.nom_a if ra["reussi"] else a.nom_b
        return {"a": ra, "gagnant": gagnant}, f"{ta}\n{gagnant} l'emporte."
    ajb, detail = ajustement(a.b, a, -a.difficulte, a.etat_b, a.mod_b, a.niveau_b)
    rb, tb = lancer(f"{a.nom_b}, {a.b[0]}", a.b[1], ajb, detail)
    gagnant = a.nom_b if rb["reussi"] else a.nom_a
    return {"a": ra, "b": rb, "gagnant": gagnant}, f"{ta}\n{tb}\n{gagnant} l'emporte."


def jet_maladresse(sans_arme=False):
    des = tirer(2, 10)
    cle = next(c for borne, c in (SANS_ARME if sans_arme else ARME) if sum(des) <= borne)
    return {"des": des, "effet": MALADRESSES[cle]}, f"Maladresse {des} = {sum(des)} : {MALADRESSES[cle]}"


def faire_maladresse(a):
    return jet_maladresse(a.sans_arme)


def encaisser(dom, protection, non_mortel, endurance=None):
    """Jet d'encaissement, perte d'endurance, puis jet d'endurance si la cible est connue."""
    des = tirer(2, 10)
    total = sum(des) + dom - protection
    nom, d, vie = blessure(total, non_mortel)
    r = {"des": des, "total": total, "blessure": nom, "perte_vie": vie}
    texte = f"Encaissement : 2d10 {des} {signe(dom)} - {protection} = {total}. "
    if d:
        r["des_endurance"] = tirer(*d)
        r["perte_endurance"] = sum(r["des_endurance"])
    else:
        r["perte_endurance"] = endurance or 0
    texte += (f"{nom.capitalize() if nom == 'contusion' else f'Blessure {nom}'} : "
              + (f"-{r['perte_endurance']} endurance" if d else "endurance à 0") + (f", -{vie} vie" if vie else "") + ".")
    if endurance is None:
        if r["perte_endurance"] >= 2:
            texte += " Jet d'endurance à faire (seuil --trait Endurance)."
        return r, texte
    reste = max(0, endurance - r["perte_endurance"])
    if not endurance:
        texte += " Déjà évanoui."
    elif not reste:
        if d:      # la table compte déjà la perte des coups qui vident l'endurance
            r["perte_vie"] += 1
            texte += " Endurance à 0 : évanoui, -1 vie."
        else:
            texte += " Évanoui."
    elif r["perte_endurance"] >= 2:
        jet = de(20)
        r["jet_endurance"], r["sonne"] = jet, jet == 20 or jet > reste
        texte += f" Jet d'endurance : {jet} pour {reste} ou moins, " + ("SONNÉ jusqu'à la fin du round suivant (demi-surprise)." if r["sonne"] else "tient bon.")
        if jet == 1:
            texte += " Un 1 : +1 point d'expérience en Constitution."
    return r, texte


def faire_encaissement(a):
    r, texte = encaisser(a.dom, a.protection, a.non_mortel, a.endurance)
    return r, texte


def faire_attaque(a):
    nommer_acteur(a)
    melee = a.genre == "melee"
    if melee and not -10 <= a.difficulte <= 0:
        raise Erreur("En mêlée, l'attaquant choisit une difficulté de 0 à -10 ; le défenseur subit la même.")
    if not melee and (a.charge or a.feinte or a.retenu):
        raise Erreur("Charge, feinte et coup retenu : en mêlée seulement.")
    etat = 0 if a.sans_etat else a.etat
    mods = [*a.mod, *([("surprise", 6)] if a.surprise and melee else []), *([("charge", 4)] if a.charge else []), *([("feinte", 1)] if a.feinte else [])]
    aj, detail = ajustement(a.a, a, a.difficulte, etat, mods, a.niveau)
    ra, texte = lancer(f"{a.nom_a}, {a.a[0]}", a.a[1], aj, detail, 2 if a.attaquant_demi_surpris else 1)
    r = {"attaque": ra, "touche": False}
    if not ra["reussi"]:
        if ra["rang"] == 0 or a.attaquant_demi_surpris:
            r["maladresse"], t = jet_maladresse(a.naturelle)
            texte += "\n" + t
        return r, texte
    force = finesse = False
    if ra["rang"] == 5:
        option = a.option
        if not melee or a.difficulte == 0 or a.charge or (option == "rapidite" and a.lente):
            option = "force"
        force, finesse = option == "force", option == "finesse"
        r["option"] = option
        texte += {"force": " En force : +5 aux dommages.", "finesse": " En finesse : il faut une défense significative.",
                  "rapidite": " En rapidité : cette arme peut resservir, si c'est sa prochaine action du round."}[option]
    # Défense
    if a.b and not a.sans_defense and not a.surprise:
        exige = 2 ** (bool(finesse) + bool(a.demi_surprise))
        diff = a.difficulte if a.difficulte_b is None else a.difficulte_b
        if not melee and a.difficulte_b is None:
            raise Erreur("Tir et lancer : donner --difficulte-b, la difficulté de la défense (REGLES.md, section 4), ou --sans-defense.")
        ajb, detail = ajustement(a.b, a, diff, a.etat_b, a.mod_b, a.niveau_b)
        rb, t = lancer(f"{a.nom_b}, {a.b[0]}", a.b[1], ajb, detail, exige)
        r["defense"] = rb
        texte += "\n" + t
        if rb["reussi"]:
            texte += " L'attaque est évitée." + (" Défense particulière : elle peut resservir à la prochaine action." if rb["rang"] == 5 else "")
            if force and "esquive" not in a.b[0].lower():
                texte += f" Parade d'un coup en force : résistance du bouclier ou de l'arme à {signe(-a.dom)}, et recul possible."
            return r, texte
        if rb["rang"] == 0:
            r["maladresse_b"], t = jet_maladresse(False)
            texte += "\n" + t
    else:
        texte += " Sans défense."
    # Dommages
    dom = a.dom + 5 * force + sum(v for _, v in getattr(a, "mod_degats", []))
    if melee:
        dom += 10 * a.surprise + a.demi_surprise + 2 * a.charge + a.feinte
    re_, t = encaisser(dom, a.protection, a.non_mortel or a.retenu, a.endurance)
    r |= {"touche": True, "encaissement": re_, "perte_endurance": re_["perte_endurance"], "perte_vie": re_["perte_vie"], "blessure": re_["blessure"]}
    texte += f"\n{a.nom_b} touché. {t}"
    if re_["perte_vie"] or re_["blessure"] != "contusion":
        r["a_reporter"] = "À reporter soi-même :" + (f" vie -{re_['perte_vie']} ;" if re_["perte_vie"] else "") + (f" blessure {re_['blessure']}." if re_["blessure"] != "contusion" else "")
    if ra.get("experience"):
        texte += f"\nExpérience de l'attaquant : {ra['experience']} point(s), la plus grosse moitié dans l'arme."
    return r, texte


def faire_seuil(a):
    nom, v = a.trait[0], a.trait[1]
    jet = de(20)
    ok = jet != 20 and jet <= v
    r = {"nom": nom, "valeur": v, "jet": jet, "reussi": ok}
    texte = f"{nom} : 1d20 = {jet}, pour {v} ou moins. {'Réussi' if ok else 'Raté'}."
    if nom == "Vie":
        texte += (" Mort immédiate." if jet == 20 else " Répit : prochain jet vingt fois plus tard." if jet == 1 and v > 0 else
                  "" if ok else " Un point de vie de moins.")
        r["mort"] = jet == 20
    elif nom == "Endurance":
        texte += " +1 point d'expérience en Constitution." if jet == 1 and ok else "" if ok else " Sonné : demi-surprise jusqu'à la fin du round suivant."
    return r, texte


def faire_refoulement(a):
    jet = de(20)
    ok = jet > a.points
    return ({"points": a.points, "jet": jet, "reussi": ok},
            f"Refoulement : 1d20 = {jet}, à dépasser : {a.points}. " + ("Le mental tient ; le compteur reste." if ok else "Souffle de Dragon (haut-reve, p. 114) ; compteur remis à zéro."))


def faire_initiative(a):
    carac, niv = a.trait[1], a.niveau if a.niveau is not None else a.trait[2] or 0
    etat = 0 if a.sans_etat else a.etat
    base = carac // 2 + niv + etat + sum(n for _, n in a.mod)
    jet = de(6)
    return ({"base": base, "jet": jet, "total": base + jet},
            f"Initiative, {a.trait[0]} : {carac}/2 {signe(niv)}" + (f" {signe(etat)} (état)" if etat else "") + f" + 1d6 [{jet}] = {base + jet}")


def faire_rencontre(a):
    case = lire_case(a.case)
    genre = CASES[case][0]
    d7, texte = 7, nommer(case)
    if not a.certaine:
        while (d7 := de(8)) == 8:
            pass
        texte += f" : d7 = {d7}"
    r = {"case": case, "genre": genre, "d7": d7}
    if d7 == 7:
        table = next(v for k, v in TABLE_RENCONTRES.items() if genre in k)
        jet = de(100)
        i = next(i for i, borne in enumerate(table) if jet <= borne)
        nom, formule = RENCONTRES[i]
        if formule == "7+ddr":
            force = 7 + faire_ddr()[0]["total"]
        else:
            n, faces = map(int, formule.split("d"))
            force = sum(tirer(n, faces))
        r |= {"jet": jet, "rencontre": nom, "force": force}
        texte += f". {nom}, force {force} (D100 : {jet:02d}). Maîtriser (test --trait \"Points de rêve+VOIE\" --difficulte -{force}), se dérober ou refouler."
    else:
        texte += ", rien."
    if genre in HUMIDES:
        texte += " Case humide : à maîtriser ensuite, difficulté -7."
    return r, texte


def faire_sort(a):
    aj, detail = ajustement(a.trait, a, a.difficulte, 0 if a.sans_etat else a.etat, a.mod, a.niveau)
    r, texte = lancer(a.trait[0], a.trait[1], aj, detail, bonus=a.bonus_case)
    q = r["rang"]
    r["cout"] = max(1, a.cout // 2) if q == 5 else a.cout if q >= 3 else a.cout * 3 // 2 if q == 0 else 0
    texte += (f" Points de rêve dépensés : {r['cout']}." + ("" if q >= 3 else " Un effet erroné se produit, au choix du gardien des rêves." if q == 0 else " La concentration se rompt : hors des TMR."))
    if q >= 3:
        texte += " Effet au début du round prochain, ou mise en réserve pour 1 point de plus."
    if r.get("experience"):
        texte += f" Expérience : {r['experience']} point(s), moitié en voie, moitié en Rêve."
    return r, texte


def faire_stress(a):
    """Points actuels de rêve à zéro, sans aucun autre ajustement (p. 77-78)."""
    r, texte = lancer(a.trait[0], a.trait[1], 0)
    pct = STRESS[r["rang"]]
    if r["rang"] == 5:
        second = de(100)
        r["second"] = second
        if qualite(second, r["chances"]) >= 4:
            pct = 150
        texte += f" Second jet : {second:02d}."
    gain = a.points * pct // 100
    reste = max(0, a.points - gain - 1) if pct < 100 else 0
    r |= {"gain": gain, "reste": reste}
    return r, f"{texte} {pct} % de {a.points} : {gain} point(s) d'expérience à placer sous l'archétype ; stress restant : {reste}."


def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    def jet(s):
        s.add_argument("--niveau", type=int, help="compétence, si --trait ne donne que la caractéristique")
        s.add_argument("--mod", type=score, action="append", default=[], help="pluie:-2 (répétable)")
        s.add_argument("--etat", type=int, default=0, help="état général, lu sur la fiche")
        s.add_argument("--sans-etat", action="store_true", help="chance, résistance à la magie, guérison")

    def deux(s, requis):
        s.add_argument("--a", type=trait, required=True)
        s.add_argument("--b", type=trait, required=requis)
        s.add_argument("--nom-a", default="A")
        s.add_argument("--nom-b", default="B")
        s.add_argument("--niveau-b", type=int)
        s.add_argument("--mod-b", type=score, action="append", default=[])
        s.add_argument("--etat-b", type=int, default=0)
        jet(s)

    s = sp.add_parser("test", parents=[commun], help="caractéristique et compétence")
    s.add_argument("--trait", type=trait, required=True)
    s.add_argument("--difficulte", type=int, default=0, help="de +10 à -10")
    s.add_argument("--significative", action="store_true", help="réussite significative exigée (sonné, demi-surprise)")
    jet(s)
    s.set_defaults(f=faire_test)

    s = sp.add_parser("oppose", parents=[commun], help="agir à l'insu de quelqu'un")
    s.add_argument("--difficulte", type=int, default=0, help="pour A ; B a l'inverse")
    deux(s, True)
    s.set_defaults(f=faire_oppose)

    s = sp.add_parser("attaque", parents=[commun], help="attaque, défense, dommages")
    s.add_argument("--difficulte", type=int, default=0, help="mêlée : 0 à -10, au choix de l'attaquant")
    s.add_argument("--difficulte-b", type=int, help="de la défense ; en mêlée, celle de l'attaque")
    deux(s, False)
    s.add_argument("--genre", choices=["melee", "tir", "lancer"], default="melee")
    s.add_argument("--dom", type=int, default=0, help="arme et bonus personnel")
    s.add_argument("--mod-degats", type=score, action="append", default=[], help="lame enchantée:2 (répétable)")
    s.add_argument("--protection", type=int, default=0)
    s.add_argument("--endurance", type=positif, help="points actuels de la cible")
    s.add_argument("--option", choices=["force", "finesse", "rapidite"], default="force", help="sur une particulière")
    for o in ("--non-mortel", "--retenu", "--lente", "--naturelle", "--sans-defense", "--surprise", "--demi-surprise", "--attaquant-demi-surpris", "--charge", "--feinte"):
        s.add_argument(o, action="store_true")
    s.set_defaults(f=faire_attaque)

    s = sp.add_parser("encaissement", parents=[commun], help="chute, piège, choc")
    s.add_argument("--dom", type=int, required=True)
    s.add_argument("--protection", type=int, default=0)
    s.add_argument("--endurance", type=positif)
    s.add_argument("--non-mortel", action="store_true")
    s.set_defaults(f=faire_encaissement)

    s = sp.add_parser("seuil", parents=[commun], help="1d20 égal ou inférieur : vie, endurance, moral")
    s.add_argument("--trait", type=trait, required=True)
    s.add_argument("--etat", type=int, help=argparse.SUPPRESS)
    s.set_defaults(f=faire_seuil)

    s = sp.add_parser("refoulement", parents=[commun], help="1d20 supérieur au compteur")
    s.add_argument("--points", type=positif, required=True)
    s.set_defaults(f=faire_refoulement)

    s = sp.add_parser("initiative", parents=[commun], help="facteur d'initiative + 1d6")
    s.add_argument("--trait", type=trait, required=True)
    jet(s)
    s.set_defaults(f=faire_initiative)

    s = sp.add_parser("rencontre", parents=[commun], help="d7 de rencontre dans les TMR")
    s.add_argument("--case", required=True)
    s.add_argument("--certaine", action="store_true", help="sans tirer le d7")
    s.set_defaults(f=faire_rencontre)

    s = sp.add_parser("sort", parents=[commun], help="lancer un sort depuis la bonne case")
    s.add_argument("--trait", type=trait, required=True)
    s.add_argument("--difficulte", type=int, required=True)
    s.add_argument("--cout", type=positif, required=True, help="points de rêve")
    s.add_argument("--bonus-case", type=positif, default=0, help="en %%, pour ce sort dans cette case")
    jet(s)
    s.set_defaults(f=faire_sort)

    s = sp.add_parser("stress", parents=[commun], help="à l'aube : le stress devient expérience")
    s.add_argument("--trait", type=trait, required=True)
    s.add_argument("--points", type=positif, required=True)
    s.add_argument("--etat", type=int, help=argparse.SUPPRESS)
    s.set_defaults(f=faire_stress)

    sp.add_parser("ddr", parents=[commun], help="dé draconique").set_defaults(f=faire_ddr)
    s = sp.add_parser("maladresse", parents=[commun], help="table des maladresses")
    s.add_argument("--sans-arme", action="store_true")
    s.set_defaults(f=faire_maladresse)


# ---------- Site ----------
TONS = ("desastre", "echec", "echec", "reussite", "reussite", "triomphe")


def animation(commande, r):
    def cent(x):
        return {"nom": x["nom"], "faces": 100, "des": [{"v": x["jet"], "ok": x["reussi"]}], "texte": f"{x['limite']} %"}
    if commande in ("test", "sort", "stress"):
        return {"groupes": [cent(r)], "verdict": r["qualite"].capitalize(), "ton": TONS[r["rang"]]}
    if commande == "oppose":
        return {"groupes": [cent(r[c]) for c in ("a", "b") if c in r], "verdict": f"{r['gagnant']} l'emporte", "ton": "neutre"}
    if commande == "attaque":
        g = [cent(r[c]) for c in ("attaque", "defense") if c in r]
        if r["touche"]:
            e = r["encaissement"]
            g.append({"nom": "Encaissement", "faces": 10, "des": [{"v": v} for v in e["des"]], "texte": str(e["total"])})
            verdict = "Contusion" if e["blessure"] == "contusion" else f"Blessure {e['blessure']}"
            return {"groupes": g, "verdict": verdict, "ton": "triomphe" if e["blessure"] == "critique" else "reussite"}
        return {"groupes": g, "verdict": "Attaque évitée" if "defense" in r else r["attaque"]["qualite"].capitalize(),
                "ton": "echec" if "defense" in r else TONS[r["attaque"]["rang"]]}
    if commande == "encaissement":
        verdict = "Contusion" if r["blessure"] == "contusion" else f"Blessure {r['blessure']}"
        return {"groupes": [{"nom": "Encaissement", "faces": 10, "des": [{"v": v} for v in r["des"]], "texte": str(r["total"])}],
                "verdict": verdict, "ton": "desastre" if r["blessure"] == "critique" else "echec"}
    if commande in ("seuil", "refoulement"):
        return {"groupes": [{"nom": r.get("nom", "Refoulement"), "faces": 20, "des": [{"v": r["jet"], "ok": r["reussi"]}],
                             "texte": f"{r['valeur']} ou moins" if commande == "seuil" else f"plus de {r['points']}"}],
                "verdict": "Tient bon" if r["reussi"] else "Cède", "ton": "reussite" if r["reussi"] else "desastre" if r.get("mort") else "echec"}
    if commande == "initiative":
        return {"groupes": [{"nom": "Initiative", "faces": 6, "des": [{"v": r["jet"]}], "texte": str(r["total"])}], "verdict": str(r["total"]), "ton": "neutre"}
    if commande == "rencontre":
        g = [{"nom": r["case"], "faces": 8, "des": [{"v": r["d7"], "ok": r["d7"] != 7}]}]
        if "rencontre" in r:
            g.append({"nom": r["rencontre"], "faces": 100, "des": [{"v": r["jet"]}], "texte": f"force {r['force']}"})
        return {"groupes": g, "verdict": r.get("rencontre", "Rien ne bouge"), "ton": "neutre"}
    if commande == "ddr":
        return {"groupes": [{"nom": "Dé draconique", "faces": 8, "des": [{"v": v} for v in r["des"]]}], "verdict": str(r["total"]), "ton": "neutre"}
    if commande == "maladresse":
        return {"groupes": [{"nom": "Maladresse", "faces": 10, "des": [{"v": v} for v in r["des"]]}], "verdict": r["effet"].split(" :")[0].rstrip("."), "ton": "desastre"}
    return None
