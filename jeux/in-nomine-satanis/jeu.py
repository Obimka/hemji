"""Dés et contrôles d'In Nomine Satanis / Magna Veritas, 4e édition (livre des règles, p. 8-12, 25-31 et 39-51).

  test --trait "Discrétion:3+" [--difficulte tres-difficile] [--mod nuit:-2] [--risque 2] [--foi 3]
  oppose --a "Force:4" --b "Force:3" --nom-a X --nom-b Y         un seul jet, celui de A (le PJ)
  resiste --a "Charme:2" --b "Volonté:2+" --nom-a X --nom-b Y    un jet chacun
  attaque --a "Tir:3+" --precision -2 --puissance 4 --bl 5 [--b "Défense:2+"] [--force 3] [--armure 4]
          [--penetration importante] [--couverture partielle] [--multiple] [--non-letal]
  creation --profil martial --espece Démon --mod Force:2 --talent "Combat:2" --talent "Combat (épées):6"
  tirage martial --camp mal                                      pouvoir de départ au hasard
  d66

Niveaux : 3 ou 3+. --mod compte en colonnes et peut être répété. --foi : Foi ou Chance, pour les doubles et triples.
--camp mal, bien ou humain : décide de l'effet d'un 111 ou d'un 666. --bl : seuil de blessure légère de la cible.
"""
import argparse
import re
import unicodedata

from commun import Erreur, de, positif, score, trouver_nom
from tactique import plat

# Un niveau est compté en rangs : 3 = 6 rangs, 3+ = 7 rangs. Un rang = une colonne.
SEUILS = [0, 11, 12, 13, 15, 21, 23, 26, 33, 36, 43, 46, 53, 55, 61, 63, 64, 65, 66]  # table unique multiple, p. 26
ABSOLU, RELATIF, DERNIERE = 5, 9, 18
DIFFICULTES = {"triviale": None, "facile": 4, "difficile": 0, "tres-difficile": -4, "incroyable": -8,
               "legendaire": -12, "impossible": None}

CARACS = ["force", "agilite", "perception", "volonte", "presence", "foi"]
NOMS = dict(zip(CARACS, ["Force", "Agilité", "Perception", "Volonté", "Présence", "Foi"]))
# Rangs ajoutés à la Force pour le seuil de blessure légère (p. 12).
ESPECES = {"Humain": 2, "Serviteur de Dieu": 2, "Soldat de Dieu": 2, "Mort-vivant": 3, "Familier": 3,
           "Incube": 3, "Succube": 3, "Enfant de Dieu": 4, "Démon": 4, "Ange": 6}
BLESSURES = [("BL", "blessure légère", 1, 0), ("BG", "blessure grave", 2, -2),
             ("BF", "blessure fatale", 4, -4), ("MS", "mort subite", 12, -12)]

TALENTS = {
    "force": "Athlétisme, Intimidation",
    "agilite": "Acrobatie, Combat, Corps à corps, Défense, Discrétion, Conduite, Contorsionnisme, Pickpocket, Prestidigitation",
    "perception": "Fouille, Tir, Survie, Langage animal",
    "volonte": "Discussion, Hypnotisme, Narcolepsie",
    "presence": "Aisance sociale, Baratin, Séduction, Art",
    "foi": "Enquête, Sixième sens"}
INNES = ["Acrobatie", "Aisance sociale", "Athlétisme", "Baratin", "Combat", "Corps à corps", "Défense", "Discrétion", "Discussion",
         "Enquête", "Fouille", "Intimidation", "Séduction", "Tir"]
CARAC_DU_TALENT = {t: c for c, liste in TALENTS.items() for t in liste.split(", ")}

# Profils (p. 9), en rangs : caractéristiques dans l'ordre de CARACS, puis talents.
PROFILS = {
    "baroudeur": ([1, 1, 3, 1, 0, 0], {"Corps à corps": 2, "Défense": 2, "Discrétion": 2, "Fouille": 2, "Médecine": 2,
                                       "Aisance sociale": 2, "Athlétisme": 2, "Survie": 0, "Survie (au choix)": 4}),
    "sauvage": ([2, 1, 3, 1, -1, 0], {"Corps à corps": 4, "Défense": 2, "Discrétion": 2, "Fouille": 2,
                                      "Athlétisme": 2, "Intimidation": 2, "Survie": 0, "Survie (au choix)": 4}),
    "filou": ([0, 3, 2, 0, 1, 0], {"Défense": 4, "Discrétion": 4, "Intrusion": 2, "Acrobatie": 4, "Aisance sociale": 2,
                                   "Athlétisme": 2, "Savoir criminel": 0, "Savoir criminel (au choix)": 2}),
    "charmeur": ([0, 1, 0, 2, 3, 0], {"Baratin": 2, "Défense": 2, "Discussion": 2, "Séduction": 4,
                                      "Aisance sociale": 4, "Intimidation": 2}),
    "corrupteur": ([0, 1, 0, 2, 3, 0], {"Baratin": 4, "Défense": 2, "Discussion": 2, "Séduction": 2,
                                        "Aisance sociale": 4, "Intimidation": 2}),
    "erudit": ([-1, 0, 0, 3, 0, 2], {"Discussion": 2, "Médecine": 4, "Culture générale": 2, "Culture générale (au choix)": 4,
                                     "Savoir occulte": 2, "Savoir occulte (au choix)": 4, "Science": 2, "Science (au choix)": 4}),
    "martial": ([2, 2, 2, 0, 0, 0], {"Combat": 0, "Combat (au choix)": 4, "Tir": 0, "Tir (au choix)": 2, "Corps à corps": 2,
                                     "Défense": 2, "Athlétisme": 2, "Intimidation": 2, "Savoir militaire": 2,
                                     "Savoir militaire (au choix)": 4}),
    "violent": ([3, 2, 2, -1, 0, 0], {"Combat": 0, "Combat (au choix)": 4, "Tir": 0, "Tir (au choix)": 2, "Corps à corps": 2,
                                      "Défense": 2, "Athlétisme": 4, "Intimidation": 4, "Savoir militaire": 0,
                                      "Savoir militaire (au choix)": 2}),
    "missionnaire": ([0, 0, 0, 1, 2, 3], {"Baratin": 2, "Discussion": 4, "Enquête": 2, "Fouille": 2, "Aisance sociale": 4,
                                          "Intimidation": 2, "Savoir d'espion": 0, "Savoir d'espion (au choix)": 4}),
    "inquisiteur": ([0, 0, 0, 2, 1, 3], {"Discussion": 4, "Enquête": 4, "Fouille": 2, "Aisance sociale": 2,
                                         "Intimidation": 4, "Savoir d'espion": 0, "Savoir d'espion (au choix)": 4})}

# Pouvoirs aléatoires (p. 10-11). « * » : +2 PP ; « ! » : interdit aux anges ; « ? » : interdit aux démons.
TIRAGES = {
    "baroudeur": "11 Adhérence 1*|12 Anaérobiose et Immunité contre les maladies et les poisons*|13-14 Armure corporelle 1*|"
                 "15-16 Arts martiaux 1*|21-22 Augmentation de Force 1*|23-24 Augmentation d'Agilité 1*|25-31 Augmentation de Perception 1*|"
                 "32-33 Caméléon 1*|34 Champ de force 1*|35-36 Contrôle des animaux 1*|41 Conversion physique 1|42 Détection du danger 1*|"
                 "43-44 Éventration 1*!|45 Invisibilité 1|46 Membre blindé*|51 Membre exotique : griffes*!|52 Onde de choc 1*|"
                 "53 Paralysie 1*|54-55 Peur 1*|56 Poison 1*!|61-62 Régénération 1*|63-64 Sens surdéveloppés*|65 Vitesse 1*|"
                 "66 Volonté supra-normale 1*",
    "filou": "11 Adhérence 1*|12 Armure corporelle 1*|13 Arts martiaux 1*|14-16 Augmentation d'Agilité 1*|21 Augmentation de Perception 1*|"
             "22-23 Augmentation de Présence 1*|24 Aura de confusion 1*|25 Aura d'inattention 1*|26 Caméléon 1*|31 Champ magnétique 1*|"
             "32 Charme 1*|33 Corps gazeux*|34 Décharge électrique 1*|35 Déguisement superficiel 1*|36 Déphasage 1|41 Détection du danger 1*|"
             "42-43 Esquive acrobatique 1*|44-45 Invisibilité 1|46 Lire les pensées 1*|51 Non-détection 1|52-53 Obscurité 1*|54 Rebond 1|"
             "55 Réduction 1*|56 Sommeil 1*|61-62 Télékinésie 1*|63-64 Vitesse 1*|65 Vol 1*|66 Volonté supra-normale 1*",
    "charmeur": "11 Absorption d'amour (ange) ou d'énergie sexuelle (démon) 1*|12 Absorption de présence 1|13 Arts martiaux 1*|"
                "14 Augmentation de Volonté 1*|15-21 Augmentation de Présence 1*|22-23 Aura de pacification 1 (anges +2 PP)|"
                "24 Aura d'inattention 1*|25 Cauchemar 1|26 Champ magnétique 1*|31-33 Charme 1*|34 Déguisement superficiel 1*|"
                "35 Détection des ennemis 1*|36 Détection du mensonge 1|41 Langage universel (+3 PP)|42-43 Lire les pensées 1*|44 Onde de choc 1*|"
                "45-46 Paralysie 1*|51-53 Peur 1*|54 Psychométrie 1*|55 Rêve 1|56-61 Sommeil 1*|62-63 Télépathie 1*|64 Trait d'énergie 1*|"
                "65-66 Volonté supra-normale 1*",
    "erudit": "11 Absorption de gentillesse 1, +2 PP (ange) ou de douleur 1 (démon)|12 Arts martiaux 1*|13 Augmentation de Perception 1*|"
              "14-15 Augmentation de Volonté 1*|16 Augmentation de Foi 1*|21 Aura de pacification 1 (anges +2 PP)|22 Cauchemar 1|23 Charme 1*|"
              "24 Décharge électrique 1*|25 Détection des créatures invisibles 1*|26 Détection des ennemis 1*|31 Détection du danger 1*|"
              "32-33 Détection du mensonge 1|34 Invisibilité 1|35-36 Langage universel (+3 PP)|41-42 Lire les pensées 1*|43 Non-détection 1|"
              "44-45 Protection de l'esprit*|46-51 Psychométrie 1*|52 Rêve 1|53 Sommeil 1*|54-55 Télékinésie 1*|56-62 Télépathie 1*|"
              "63 Trait d'énergie 1*|64-66 Volonté supra-normale 1*",
    "martial": "11 Absorption de violence 1|12-14 Arme exaltée 1*|15-21 Armure corporelle 1*|22-23 Arts martiaux 1*|24-26 Augmentation de Force 1*|"
               "31-32 Augmentation d'Agilité 1*|33-34 Augmentation de Perception 1*|35 Aura de courage 1*|36-41 Champ de force 1*|"
               "42 Conversion physique 1|43 Décharge électrique 1*|44 Éclats de glace 1*|45 Esquive acrobatique 1*|46 Éventration 1*!|"
               "51 Jet d'eau du robinet 1*|52 Jet de flammes 1*|53 Membre blindé*|54 Membre exotique : dents de sabre*!|"
               "55 Membre exotique : grandes cornes*!|56 Membre exotique : sabots*!|61 Onde de choc 1*|62 Peur 1*|63 Régénération 1*|"
               "64 Trait d'énergie 1*|65 Vitesse 1*|66 Volonté supra-normale 1*",
    "missionnaire": "11-12 Absorption du mal (ange) ou du bien (démon) 1*|13 Arme exaltée 1*|14 Armure corporelle 1*|15 Arts martiaux 1*|"
                    "16 Augmentation de Force 1*|21 Augmentation de Perception 1*|22-23 Augmentation de Volonté 1*|24-26 Augmentation de Foi 1*|"
                    "31 Cauchemar 1|32 Champ de force 1*|33 Charme 1*|34 Détection des créatures invisibles 1*|35 Détection des ennemis 1*|"
                    "36-41 Détection du mal (ange) ou du bien (démon) 1|42 Douleur 1*!|43-45 Jet d'acide 1, +2 PP (démon) ou d'eau bénite 1 (ange)|"
                    "46 Langage universel (+3 PP)|51 Lueur insoutenable 1*?|52 Non-détection 1|53 Paralysie 1*|54 Peur 1*|55 Protection de l'âme*|"
                    "56 Psychométrie 1*|61 Rêve 1|62 Télékinésie 1*|63 Télépathie 1*|64 Trait d'énergie 1*|65-66 Volonté supra-normale 1*"}
JUMEAUX = {"sauvage": "baroudeur", "corrupteur": "charmeur", "violent": "martial", "inquisiteur": "missionnaire"}


# ---------- Niveaux ----------
def rangs(v):
    """3 -> 6, "3+" -> 7."""
    m = re.fullmatch(r"(\d{1,2})(\+?)", str(v).strip()) if not isinstance(v, bool) else None
    if not m:
        raise Erreur(f"Niveau attendu : 3 ou 3+, pas « {v} ».")
    return 2 * int(m[1]) + bool(m[2])


def niveau(r):
    return f"{r // 2}{'+' if r % 2 else ''}"


def lire_rangs(texte):
    try:
        return rangs(texte)
    except Erreur as e:
        raise argparse.ArgumentTypeError(str(e))


def trait(texte):
    """« Tir:3+ » -> ("Tir", 7) ; « 3+ » seul est accepté."""
    nom, _, v = texte.rpartition(":")
    return nom, lire_rangs(v)


def seuils_blessure(bl):
    """Quatre seuils à partir de la blessure légère en rangs ; le « + » compte dans la multiplication (p. 12)."""
    return [bl * k // 2 for k in (1, 2, 3, 4)]


# ---------- Jets ----------
def cumul(mods):
    """Dix colonnes de bonus au plus, sauf si un seul bonus dépasse déjà cette limite (p. 28)."""
    bonus = [v for v in mods if v > 0]
    return min(sum(bonus), max([10] + bonus)) + sum(v for v in mods if v < 0)


def seuil(r, colonnes=0, risque=0, depart=ABSOLU):
    return SEUILS[max(0, min(DERNIERE, depart + r + colonnes) - risque)]


def chances(s):
    """Nombre de résultats favorables sur les 36 du D66."""
    return sum(10 * x + y <= s for x in range(1, 7) for y in range(1, 7))


def resoudre(des, s, base=0, risque=0, foi=0, camp="mal"):
    """Lecture d'un D666 (p. 27-30). Fonction pure, donc testable. base : niveau modifié, en rangs."""
    x, y, ru = des
    reussi, special = 10 * x + y <= s, None
    if camp != "humain" and des in ([1, 1, 1], [6, 6, 6]):
        special = "dieu" if x == 1 else "satan"
        reussi = (camp == "bien") == (special == "dieu")
        ru = 12 if special == "dieu" else 8
    multiple = 3 if x == y == des[2] else 2 if x == y else 1
    mr = ru + max(0, base) // 2 + risque + (multiple - 1) * (foi // 2) if reussi else None
    return {"des": des, "seuil": s, "reussi": reussi, "ru": ru, "mr": mr, "multiple": multiple, "special": special,
            "camp": camp}


def qualite(mr):
    return "faible" if mr < 4 else "moyenne" if mr < 7 else "forte" if mr < 10 else "exceptionnelle"


def echec(ru):
    return "échec faible" if ru < 4 else "échec fort" if ru < 6 else "catastrophe"


def comparer(a, b):
    """Test résisté (p. 31) : MR finale de l'attaquant, ou None s'il échoue."""
    if not a["reussi"]:
        return None
    mr = a["mr"] - (b["mr"] if b and b["reussi"] else 0)
    return mr if mr >= 0 else None


def dommages(mr, puissance=0, force=0, armure=0, multiple=1, qualites=()):
    """(dommage, protection retenue) d'une attaque réussie (p. 43 et 46). qualites : voir options d'attaque."""
    if "partielle" in qualites and multiple > 1 or "importante" in qualites and multiple == 3:
        armure = 0
    elif "penetrante" in qualites and "renforcee" not in qualites:
        armure //= 2
    elif "peu-penetrante" in qualites:
        armure *= 2
    coups = (multiple - 1) * 4 if "multiple" in qualites else 0
    return mr + puissance + force // 2 + coups - armure, armure


def blessure(dommage, bl, non_letal=False):
    """Indice de la blessure dans BLESSURES, ou None."""
    n = sum(dommage >= s for s in seuils_blessure(bl))
    return None if not n else min(n, 3 if non_letal else 4) - 1


# ---------- Fiches ----------
def somme(f, a, b):
    """Somme de deux caractéristiques : deux « + » font un point, un seul est ignoré."""
    c = f.get("caracs", {})
    return (rangs(c.get(a, 0)) + rangs(c.get(b, 0))) // 2


def seuils_attendus(f):
    e = ESPECES.get(f.get("espece"))
    return None if e is None else seuils_blessure(rangs(f.get("caracs", {}).get("force", 0)) + e)


def malus(f):
    """Colonnes de malus dues aux blessures ouvertes (p. 44)."""
    par = {code: m for code, _, _, m in BLESSURES}
    return sum(par.get(b.get("gravite"), 0) for b in f.get("blessures", []) if b.get("etat", "ouverte") == "ouverte")


def presentation(f):
    pf = f.get("pf")
    if not pf:
        return {}
    alertes, dessous = [], pf.get("en_dessous", 0)
    if pf["actuels"] == 0:
        if f.get("espece") in ("Ange", "Démon"):
            alertes.append("Assommé : pouvoirs spirituels seulement" if dessous >= 5 else
                           "Étourdi : pouvoirs mentaux et spirituels seulement")
        else:
            alertes.append("Évanoui")
    m = malus(f)
    if m:
        alertes.append(f"Blessures ouvertes : {m} colonnes, sauf actions spirituelles")
    return {"alerte": ". ".join(alertes)} if alertes else {}


# Supérieurs dont les PP reviennent plus vite en dormant (superieurs.md). Les autres conditions : --faveur 2 ou 3.
SOMMEIL = {"Beleth": 2, "Blandine": 2, "Nog": 3}
GUERISON = {"BL": 2, "BG": 7, "BF": 30}   # jours, pour une Force de 2 (p. 45)


def regenerer(f, r, n):
    """Pouvoir Régénération (p. 77) : chaque heure, un test par blessure pour la réduire d'un cran."""
    codes, difficultes = [b[0] for b in BLESSURES], {"BL": "facile", "BG": "difficile", "BF": "tres-difficile"}
    for _ in range(r.periodes("régénération", 60)):
        plaies = [b for b in f.get("blessures", []) if b.get("gravite") in difficultes and b.get("etat", "ouverte") == "ouverte"]
        if not plaies:
            break
        for b in plaies:
            x, texte = faire_test(argparse.Namespace(trait=trait(f"Régénération:{n}"), mod=list(r.mods), difficulte=difficultes[b["gravite"]],
                                                     risque=0, foi=0, camp="humain"))
            r.jet("test", f"Régénération, blessure {b['gravite']}", x, texte)
            if x["reussi"]:
                if b["gravite"] == "BL":
                    f["blessures"].remove(b)
                else:
                    b["gravite"] = codes[codes.index(b["gravite"]) - 1]


def recuperer(f, r):
    """PP, fatigue et blessures refermées (p. 44-45 et 53). Appelé quand le temps passe."""
    esprit, sup = f.get("espece") in ("Ange", "Démon"), f.get("superieur", "")
    if r.lu("pp") and f.get("espece") != "Humain":
        if r.baisse("pp"):
            r.oublier("pp")          # il a usé d'un pouvoir : les six heures repartent de zéro
        sommeil = max([r.faveur, *(n for nom, n in SOMMEIL.items() if re.match(rf"{nom}\b", sup))])
        n = r.periodes("pp", 360, r.veille * r.faveur + r.repos * sommeil)
        if re.match(r"Dominique\b", sup):
            n += r.periodes("dominique", 1440)
        r.changer("pp", n)
    regeneration = next((p.get("niveau") or 1 for p in f.get("pouvoirs", []) if p.get("nom") == "Régénération"), None)
    if regeneration:
        regenerer(f, r, regeneration)
    if v := r.lu("pf"):
        perte = {code: n for code, _, n, _ in BLESSURES}
        ouvertes = sum(perte.get(b.get("gravite"), 0) for b in f.get("blessures", []) if b.get("etat", "ouverte") == "ouverte")
        manque = v[1] - ouvertes - v[0] + (f["pf"].get("en_dessous") or 0)
        r.plafonds["pf"] = v[1] - ouvertes
        n = manque if regeneration and r.minutes else r.minutes if esprit else r.periodes("pf", 60, r.repos)
        r.changer("pf", max(0, min(n, manque)))
        if ouvertes and manque <= 0:
            r.dire("fatigue bloquée par les blessures ouvertes, à refermer d'abord")
    force, restent = rangs(f.get("caracs", {}).get("force", 2)) // 2, []
    for b in f.get("blessures", []):
        if b.get("etat", "ouverte") != "ouverte" and b.get("gravite") in GUERISON:
            b["guerie_depuis"] = b.get("guerie_depuis", 0) + r.minutes
            if b["guerie_depuis"] >= GUERISON[b["gravite"]] * 1440 / 2 ** max(0, force - 2):
                r.dire(f"blessure {b['gravite']} guérie, plus aucune trace")
                continue
        restent.append(b)
    if "blessures" in f:
        f["blessures"] = restent


def controler(f):
    err, limite = [], f.get("espece") in ("Ange", "Démon") and f.get("grade") == "Sans grade"
    groupes = [("caracs", {c: f.get("caracs", {}).get(c) for c in CARACS}, 11), ("talents", f.get("talents", {}), 15)]
    for groupe, valeurs, maxi in groupes:
        for n, v in valeurs.items():
            try:
                if limite and rangs(v) > maxi:
                    err.append(f"{groupe} {n} : {niveau(maxi)} au plus sans grade")
            except Erreur as e:
                err.append(f"{groupe} {n} : {e}")
    if f.get("espece") not in ESPECES:
        err.append(f"espèce attendue : {', '.join(ESPECES)}")
    if err:
        return err
    for b in f.get("blessures", []):
        if b.get("gravite") not in [x[0] for x in BLESSURES]:
            err.append("blessures : gravite attendue BL, BG, BF ou MS")
        if b.get("etat", "ouverte") not in ("ouverte", "fermée"):
            err.append("blessures : etat attendu « ouverte » ou « fermée »")
    pf = somme(f, "force", "volonte")
    if f.get("pf", {}).get("max") != pf:
        err.append(f"PF max devrait être {pf} (Force + Volonté)")
    if f.get("seuils") and list(f["seuils"].values()) != seuils_attendus(f):
        err.append(f"seuils de blessure attendus : {seuils_attendus(f)}")
    if f.get("pp") and f["espece"] in ("Ange", "Démon"):
        pp = somme(f, "volonte", "foi") + f["pp"].get("bonus", 0)
        pp = min(pp, 15) if limite else pp
        if f["pp"].get("max") != pp:
            err.append(f"PP max devrait être {pp} (Volonté + Foi + pp.bonus)")
    return err


# ---------- Commandes ----------
def lire_jet(t, mods, difficulte="difficile", risque=0):
    """(seuil, niveau modifié en rangs, calcul lisible)."""
    nom, r = t
    dif = DIFFICULTES[difficulte]
    colonnes = cumul([v for _, v in mods] + [dif or 0])
    base = r + colonnes
    if risque > max(0, base) // 2:
        raise Erreur(f"Prise de risque : {max(0, base) // 2} colonne(s) au plus à ce niveau.")
    s = {"triviale": 66, "impossible": 0}.get(difficulte, seuil(r, colonnes, risque))
    texte = f"{nom or 'Niveau'} {niveau(r)}, {difficulte.replace('-', ' ').replace('tres', 'très').replace('legendaire', 'légendaire')}"
    if mods:
        texte += ", colonnes " + ", ".join(f"{v:+d}" + (f" ({n})" if n else "") for n, v in mods)
    if risque:
        texte += f", risque {risque}"
    fin = f"{s} ou moins ({chances(s)} chances sur 36)" if s else "échec, sauf miracle"
    return s, base, f"{texte} : {fin}"


def lancer(s, base, risque, foi, camp):
    return resoudre([de(6) for _ in range(3)], s, base, risque, foi, camp)


def texte_jet(r):
    x, y, z = r["des"]
    s = f"D666 = {x}{y}{z} : "
    s += f"RÉUSSITE {qualite(r['mr'])}, MR {r['mr']}" if r["reussi"] else f"ÉCHEC, {echec(r['ru'])} (RU {r['ru']})"
    if r["reussi"] and r["multiple"] > 1:
        s += ", " + ("double" if r["multiple"] == 2 else "triple")
    return s + {"dieu": " - 111, DIEU INTERVIENT", "satan": " - 666, SATAN INTERVIENT"}.get(r["special"], "")


def faire_test(a):
    s, base, detail = lire_jet(a.trait, a.mod, a.difficulte, a.risque)
    r = lancer(s, base, a.risque, a.foi, a.camp)
    return {**r, "detail": detail}, f"{detail}\n{texte_jet(r)}"


def faire_oppose(a):
    (na, ra), (nb, rb) = a.a, a.b
    ecart = ra - rb + cumul([v for _, v in a.mod])
    if a.risque > ra // 2:
        raise Erreur(f"Prise de risque : {ra // 2} colonne(s) au plus à ce niveau.")
    s = seuil(ecart, risque=a.risque, depart=RELATIF)
    r = lancer(s, ra, a.risque, a.foi, a.camp)
    signe = "-" if ecart < 0 else "+"
    detail = (f"{a.nom_a} {na} {niveau(ra)} contre {a.nom_b} {nb} {niveau(rb)}, écart {signe}{niveau(abs(ecart))} : "
              f"{s} ou moins ({chances(s)} chances sur 36)")
    if r["reussi"]:
        gagnant, mr = a.nom_a, r["mr"]
    else:
        gagnant, mr = a.nom_b, r["ru"] + rb // 2 + (r["multiple"] - 1) * (a.foi_b // 2)
    texte = {"dieu": "\n111, DIEU INTERVIENT", "satan": "\n666, SATAN INTERVIENT"}.get(r["special"], "")
    return ({**r, "gagnant": gagnant, "marge": mr},
            f"{detail}\nD666 = {''.join(map(str, r['des']))}{texte}\n=> {gagnant} l'emporte, MR {mr} ({qualite(mr)})")


def duel(a):
    """Les deux jets d'un test résisté. Le second est absent si la cible ne peut pas résister."""
    mods = list(a.mod) + ([("arme", a.precision)] if getattr(a, "precision", 0) else [])
    if getattr(a, "sans_defense", False):
        a.b = None
    s, base, detail = lire_jet(a.a, mods, risque=a.risque)
    ra = lancer(s, base, a.risque, a.foi, a.camp)
    lignes, rb = [f"{a.nom_a} - {detail}", "  " + texte_jet(ra)], None
    if a.b and ra["reussi"]:
        s, base, detail = lire_jet(a.b, a.mod_b)
        rb = lancer(s, base, 0, a.foi_b, a.camp_b)
        lignes += [f"{a.nom_b} - {detail}", "  " + texte_jet(rb)]
    return ra, rb, comparer(ra, rb), lignes


def faire_resiste(a):
    ra, rb, mr, lignes = duel(a)
    if mr is None:
        lignes.append(f"=> {a.nom_b} résiste" if ra["reussi"] else "=> rien ne se passe")
    else:
        lignes.append(f"=> {a.nom_a} l'emporte, MR finale {mr}" + (" (réussite limitée)" if not mr else f" ({qualite(mr)})"))
    return {"noms": [a.nom_a, a.nom_b], "a": ra, "b": rb, "mr": mr}, "\n".join(lignes)


def faire_attaque(a):
    a.puissance += sum(v for _, v in getattr(a, "mod_degats", []))
    ra, rb, mr, lignes = duel(a)
    sortie = {"noms": [a.nom_a, a.nom_b], "a": ra, "b": rb, "mr": mr, "blessure": None, "pf": 0}
    if mr is None:
        return sortie, "\n".join(lignes + ["=> " + ("attaque évitée" if ra["reussi"] else "attaque manquée")])
    qualites = {a.couverture, {"importante": "penetrante", "reduite": "peu-penetrante"}.get(a.penetration),
                "renforcee" if a.renforcee else None, "multiple" if a.multiple else None}
    n, armure = dommages(mr, a.puissance, a.force, a.armure, ra["multiple"], qualites)
    calcul = f"MR {mr} {a.puissance:+d} (puissance)" + (f" +{a.force // 2} (Force)" if a.force else "")
    if a.multiple and ra["multiple"] > 1:
        calcul += f" +{4 * (ra['multiple'] - 1)} ({ra['multiple']} coups)"
    calcul += f" -{armure} (protection)" if a.armure else ""
    lignes.append(f"Dommage : {calcul} = {n}, seuils {'/'.join(map(str, seuils_blessure(a.bl)))}")
    b = blessure(n, a.bl, a.non_letal)
    sortie["dommage"] = n
    if b is None:
        return sortie, "\n".join(lignes + ["=> touché, sans blessure"])
    code, nom, pf, m = BLESSURES[b]
    fin = f"=> {nom} ({code}), {pf} PF perdus" + (", fermée" if a.non_letal else f", ouverte : {m} colonnes" if m else ", ouverte")
    sortie.update(blessure=code, nom=nom, pf=pf, ouverte=not a.non_letal, hemorragie=False)
    if b and not a.non_letal and de(6) == 1:
        sortie["hemorragie"] = True
        fin += ". HÉMORRAGIE : empire d'un cran dans 2d6 + Force secondes"
    if code == "MS":
        fin += ". Un humain meurt ; une créature surnaturelle teste sa Force ou disparaît"
    return sortie, "\n".join(lignes + [fin])


def composer(profil, espece, mods, talents, pp):
    """Fiche chiffrée de la création rapide (p. 8-19)."""
    profil_caracs, profil_talents = PROFILS[profil]
    par_nom = {v.lower(): k for k, v in NOMS.items()}
    c = {k: 4 + n for k, n in zip(CARACS, profil_caracs)}
    for nom, n in mods:
        if nom.lower() not in par_nom:
            raise Erreur(f"Caractéristique inconnue : {nom}. Attendu : {', '.join(NOMS.values())}.")
        c[par_nom[nom.lower()]] += n
    acquis = {**dict.fromkeys(INNES, 0), **profil_talents}
    for nom, n in talents:
        # « Combat (haches) » précise la spécialité laissée au choix par le profil.
        libre = f"{nom.split(' (')[0]} (au choix)"
        if "(" in nom and nom not in acquis and libre in acquis:
            acquis[nom] = acquis.pop(libre)
        acquis[nom] = acquis.get(nom, 0) + n
    t = {}
    for nom, n in acquis.items():
        carac = CARAC_DU_TALENT.get(nom.split(" (")[0])
        t[nom] = niveau((c[carac] // 2 if carac else 2) + n)
    f = {"espece": espece, "grade": "Sans grade", "caracs": {k: niveau(max(0, v)) for k, v in c.items()},
         "talents": dict(sorted(t.items(), key=lambda x: unicodedata.normalize("NFD", x[0])))}
    maxi = min(15, somme(f, "volonte", "foi") + pp)
    pf = somme(f, "force", "volonte")
    return {**f, "seuils": dict(zip(("BL", "BG", "BF", "MS"), seuils_attendus(f))),
            "pf": {"max": pf, "actuels": pf, "en_dessous": 0}, "pp": {"max": maxi, "actuels": maxi, "bonus": pp}}


def faire_creation(a):
    f = composer(a.profil, a.espece, a.mod, a.talent, a.pp)
    lignes = [" | ".join(f"{NOMS[k]} {v}" for k, v in f["caracs"].items()),
              f"PF {f['pf']['max']} | PP {f['pp']['max']} | seuils {'/'.join(map(str, f['seuils'].values()))}",
              ", ".join(f"{k} {v}" for k, v in f["talents"].items())]
    return {"fiche": f, "animation": {"groupes": [], "verdict": "Personnage calculé", "ton": "neutre"}}, "\n".join(lignes)


def table(profil):
    """[(premier, dernier, texte)] d'un profil."""
    lignes = []
    for ligne in TIRAGES[JUMEAUX.get(profil, profil)].split("|"):
        plage, texte = ligne.split(" ", 1)
        debut, _, fin = plage.partition("-")
        lignes.append((int(debut), int(fin or debut), texte))
    return lignes


def faire_tirage(a):
    relances = []
    while True:
        des = [de(6), de(6)]
        n = 10 * des[0] + des[1]
        texte = next(t for d, f, t in table(a.profil) if d <= n <= f)
        if ("!" in texte and a.camp == "bien") or ("?" in texte and a.camp == "mal"):
            relances.append(n)
            continue
        nom = texte.rstrip("*!?") + (", +2 PP" if "*" in texte else "")
        detail = f" (relancé : {', '.join(map(str, relances))}, interdit à ce camp)" if relances else ""
        return {"des": des, "nom": nom}, f"D66 = {n} : {nom}{detail}"


def faire_d66(a):
    des = [de(6), de(6)]
    return {"des": des, "total": des[0] * 10 + des[1]}, f"D66 = {des[0]}{des[1]}"


def animation(commande, r):
    """Dés à faire rouler sur le site, dans l'ordre, puis verdict et ton."""
    def d666(nom, j):
        x, y, z = j["des"]
        limite = f"{x}{y} contre {j['seuil']}" if j["seuil"] else "échec automatique"
        return {"nom": nom, "faces": 6, "des": [{"v": v, "ok": j["reussi"]} for v in j["des"]],
                "texte": f"{x}{y}{z}, {limite}" + (f", MR {j['mr']}" if j["reussi"] else f", RU {j['ru']}")}

    def ton(j):
        if j["special"]:
            return "triomphe" if j["reussi"] else "desastre"
        return "reussite" if j["reussi"] else "echec"

    cri = {"dieu": "111 ! Dieu intervient", "satan": "666 ! Satan intervient"}
    if commande == "test":
        verdict = f"Réussite {qualite(r['mr'])}, MR {r['mr']}" if r["reussi"] else echec(r["ru"]).capitalize()
        return {"groupes": [d666("", r)], "ton": ton(r), "verdict": cri.get(r["special"], verdict)}
    if commande == "oppose":
        return {"groupes": [d666("", r)], "ton": ton(r), "gagnant": r["gagnant"],
                "verdict": cri.get(r["special"], f"{r['gagnant']} l'emporte, MR {r['marge']}")}
    if commande in ("resiste", "attaque"):
        groupes = [d666(n, j) for n, j in zip(r["noms"], (r["a"], r["b"])) if j]
        if r["mr"] is None:
            verdict = ("Évité" if commande == "attaque" else "Résisté") if r["a"]["reussi"] else "Manqué"
        elif commande == "resiste":
            verdict = f"{r['noms'][0]} l'emporte, MR {r['mr']}"
        else:
            verdict = f"{r['nom'].capitalize()}, {r['pf']} PF" if r["blessure"] else "Touché, sans blessure"
        return {"groupes": groupes, "verdict": verdict,
                "ton": ton(r["a"]) if r["mr"] is not None or r["a"]["special"] else "echec"}
    return {"groupes": [{"nom": "Pouvoir" if commande == "tirage" else "D66", "faces": 6, "des": [{"v": v} for v in r["des"]]}],
            "verdict": str(r.get("nom") or r["total"]), "ton": "neutre"}


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "oppose", "resiste", "attaque")
COMMANDES_DEUX = ("oppose", "resiste", "attaque")


def valeur(f, nom):
    v = {NOMS[k]: x for k, x in f.get("caracs", {}).items() if k in NOMS} | f.get("talents", {})
    nom = trouver_nom(list(v), nom)
    return nom, str(v[nom])


def arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    talent, niveau_talent = valeur(f, a["jet"])
    contact = [] if talent.startswith("Tir") else ["--force", str(f["caracs"]["force"])]   # au contact seulement
    ferme = ["--non-letal"] if a.get("non_letal", re.search(r"non[- ]l[ée]tal", a.get("notes") or "", re.I)) else []
    note = plat(a.get("notes"))
    feu = [*(["--penetration", m[1]] if (m := re.search(r"penetration (importante|reduite)", note)) else []),
           *(["--multiple"] if re.search(r"\bmultiple\b", note) else [])]
    return [*contact, *ferme, *feu, "--a", f"{talent}:{niveau_talent}", "--precision", str(int(a.get("precision", 0))), "--puissance", str(int(a.get("puissance", 0)))]


def acteur(f):
    """Foi, camp et malus de blessure de celui qui agit."""
    camp = {"Ange": "bien", "Soldat de Dieu": "bien", "Serviteur de Dieu": "bien", "Enfant de Dieu": "bien",
            "Humain": "humain"}.get(f.get("espece"), "mal")
    m = malus(f)
    return ["--foi", str(f.get("caracs", {}).get("foi", 0)), "--camp", camp, *(["--mod", f"blessures:{m}"] if m else [])]


def cible(f):
    bl = f.get("seuils", {}).get("BL")
    defense = f.get("talents", {}).get("Défense")
    return ([] if bl is None else ["--bl", str(bl)]) + ([] if defense is None else ["--b", f"Défense:{defense}"]) + (["--armure", str(f["armure"]["points"])] if (f.get("armure") or {}).get("points") else [])


def perte(r):
    return r.get("pf", 0)


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
ETATS = {
    "Étourdi": {"interdit": "il ne peut plus agir de son corps ; pouvoirs mentaux et spirituels seulement."},
    "Assommé": {"interdit": "pouvoirs spirituels seulement."},
    "Évanoui": {"interdit": "il est évanoui."},
    "Parade": {"attaque": -4},          # posé par le MJ sur qui pare avec son arme
}
CAS = {
    "de dos": {"defense": -4},
    "sans défense": {"attaque": {"melee": 4}, "options": ["--sans-defense"]},
    "bout portant": {"attaque": {"distance": 6}},
    "portée dépassée": {"attaque": {"distance": -6}},
    "viser 1 seconde": {"attaque": {"distance": 1}}, "viser 2 secondes": {"attaque": {"distance": 2}}, "viser 3 secondes": {"attaque": {"distance": 3}},
    "cible mobile": {"attaque": {"distance": -1}}, "nuit": {"attaque": {"distance": -2}},
    "avantage tactique": {"attaque": 2},
    "cible qui pare": {"defense": 4, "note": "qui pare avec une arme a -4 à ses propres attaques : combat.py effet QUI \"Parade\" --rounds 1"},
    "deux armes": {"attaque": {"melee": 1}, "degats": {"melee": 1}, "note": "Force 3 exigée ; Défense -1 tant qu'il combat ainsi"},
    "main gauche": {"attaque": {"melee": 1}, "degats": {"melee": -1}, "note": "Agilité 3 exigée ; Défense +1 tant qu'il combat ainsi"},
}
ACTIONS = ("Un round dure une seconde : une attaque, un pouvoir, un déplacement ou une visée (+1 au tir par seconde, jusqu'à +3).",
           "Une bonne idée ou une belle description vaut jusqu'à +3 colonnes (--mod \"idée:2\"). Prise de risque : --risque N. Payer un pouvoir : --depense pp=N.")
PORTEES = (("tres courte", 4), ("courte", 10), ("moyenne", 20), ("longue", 100))


def genre(a, distance=None):
    return a.get("genre") or ("distance" if a.get("jet", "").startswith("Tir") else "melee")


def situation(ctx):
    """Bout portant, portée de l'arme, et rythme des armes de contact mal maîtrisées."""
    a, d, r = ctx.arme, ctx.distance, []
    if not a:
        return r
    if ctx.genre == "distance" and d is not None:
        categorie = re.search(r"portee (tres courte|courte|moyenne|longue|extreme)", plat(a.get("notes")))
        rang = next((i for i, (n, _) in enumerate(PORTEES) if categorie and n == categorie[1]), None)
        if d < 2:
            r.append(("moi", "Bout portant", CAS["bout portant"]))
        elif rang is not None and d > PORTEES[rang][1]:
            suivante = PORTEES[rang + 1][1] if rang + 1 < len(PORTEES) else 1000
            if d > suivante:
                raise Erreur(f"Hors de portée : {a['nom']} tire à {PORTEES[rang][1]} m, {suivante} m au plus. Pas de jet.")
            r.append(("moi", "Portée dépassée", CAS["portée dépassée"]))
    avant = (ctx.x or {}).get("attaques") or {}
    if a["jet"].startswith("Combat") and avant and avant["round"] == ctx.k.d["round"] - 1 and rangs(valeur(ctx.acteur, a["jet"])[1]) < 4:
        raise Erreur(f"{ctx.x['nom']} manie mal {a['nom']} (talent sous 2) : une attaque tous les deux tours. Il ne fait rien ce round, ou change d'arme. Pas de jet.")
    return r


def munitions(ctx):
    """Seulement si le MJ les compte : champ « munitions » de l'arme, nom d'un compteur de la fiche."""
    nom = ctx.arme.get("munitions")
    return (nom, ctx.arme.get("chargeur")) if nom else None


def consequences(ctx, f, r):
    """La blessure va sur la fiche : son malus s'applique ensuite tout seul."""
    if not r.get("blessure"):
        return [], []
    f.setdefault("blessures", []).append({"gravite": r["blessure"], "etat": "ouverte" if r["ouverte"] else "fermée"})
    textes = [f"Blessure notée sur la fiche : {r['nom']}. Ne pas la refaire ; ajouter seulement son « lieu » si elle compte."]
    if r["blessure"] == "MS" and f.get("espece", "Humain") == "Humain":
        ctx.y["sorti"] = True
        textes.append("Un humain meurt sur le coup : sorti du combat.")
    return textes, []


def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    camps, zero = ["mal", "bien", "humain"], lire_rangs("0")

    def jet(s):
        s.add_argument("--mod", type=score, action="append", default=[], help="nuit:-2 (colonnes, répétable)")
        s.add_argument("--risque", type=positif, default=0, help="colonnes retirées au seuil, ajoutées à la MR")
        s.add_argument("--foi", type=lire_rangs, default=zero, help="Foi ou Chance, pour les doubles et les triples")
        s.add_argument("--camp", choices=camps, default="mal")

    def deux(s, b_requis=True):
        s.add_argument("--a", type=trait, required=True, help='qui agit, "Tir:3+"')
        s.add_argument("--b", type=trait, required=b_requis, help='qui résiste, "Défense:2"')
        s.add_argument("--nom-a", default="A")
        s.add_argument("--nom-b", default="B")
        s.add_argument("--foi-b", type=lire_rangs, default=zero)
        jet(s)

    s = sp.add_parser("test", parents=[commun], help="test standard")
    s.add_argument("--trait", type=trait, required=True, help='"Discrétion:3+"')
    s.add_argument("--difficulte", choices=DIFFICULTES, default="difficile")
    jet(s)
    s.set_defaults(f=faire_test)

    s = sp.add_parser("oppose", parents=[commun], help="test en opposition, un seul jet")
    deux(s)
    s.set_defaults(f=faire_oppose)

    for nom, aide, f in (("resiste", "test résisté, un jet chacun", faire_resiste), ("attaque", "attaque complète", faire_attaque)):
        s = sp.add_parser(nom, parents=[commun], help=aide)
        deux(s, nom == "resiste")
        s.add_argument("--mod-b", type=score, action="append", default=[], help="colonnes de celui qui résiste")
        s.add_argument("--camp-b", choices=camps, default="humain")
        s.set_defaults(f=f)
    s.add_argument("--precision", type=int, default=0, help="de l'arme")
    s.add_argument("--puissance", type=int, default=0, help="de l'arme")
    s.add_argument("--mod-degats", type=score, action="append", default=[], help="ajouté à la puissance : deux armes:1 (répétable)")
    s.add_argument("--sans-defense", action="store_true", help="la cible ne peut pas se défendre")
    s.add_argument("--force", type=lire_rangs, default=zero, help="Force de l'attaquant, au contact seulement")
    s.add_argument("--bl", type=lire_rangs, required=True, help="seuil de blessure légère de la cible")
    s.add_argument("--armure", type=positif, default=0, help="protection de la cible")
    s.add_argument("--couverture", choices=["partielle", "importante"], help="de l'armure")
    s.add_argument("--renforcee", action="store_true", help="armure insensible à la pénétration")
    s.add_argument("--penetration", choices=["importante", "reduite"])
    s.add_argument("--multiple", action="store_true", help="rafale : 2 coups sur un double, 3 sur un triple")
    s.add_argument("--non-letal", action="store_true", help="blessure fermée, fatale au pire")

    s = sp.add_parser("creation", parents=[commun], help="additionne profil et supérieur")
    s.add_argument("--profil", choices=PROFILS, required=True)
    s.add_argument("--espece", choices=["Ange", "Démon"], required=True)
    s.add_argument("--mod", type=score, action="append", default=[], help="Force:2, rangs du supérieur")
    s.add_argument("--talent", type=score, action="append", default=[], help='"Combat (épées):6", rangs du supérieur')
    s.add_argument("--pp", type=positif, default=0, help="PP bonus du supérieur et des tirages")
    s.set_defaults(f=faire_creation)

    s = sp.add_parser("tirage", parents=[commun], help="pouvoir de départ au hasard")
    s.add_argument("profil", choices=PROFILS)
    s.add_argument("--camp", choices=["mal", "bien"], required=True)
    s.set_defaults(f=faire_tirage)

    s = sp.add_parser("d66", parents=[commun], help="D66 simple")
    s.set_defaults(f=faire_d66)
