"""Dés et contrôles de Pathfinder (première édition). Règles : regles/REGLES.md.

  test --bonus Discrétion:8 --dd 15 [--mod abri:2] [--faire 10|20]
  stabiliser [QUI] [--aide "Marla:4"]                      un mourant (pj par défaut) : son test, ou les premiers secours
                                                          de quelqu'un ; écrit la suite sur sa fiche
  sauvegarde --bonus Vigueur:6 --dd 14                    1 naturel : échec, 20 naturel : réussite
  oppose --a Perception:3 --b Discrétion:8 --nom-a X --nom-b Y    A doit DÉPASSER B
  attaque --bonus Rapière:4 --ca 15 --degats 1d6+2 [--critique 18-20x2] [--mod tenaille:2]
          [--mod-degats "bout portant:1"] [--sournoise 1d6] [--rate 20] [--reduction 5]
  manoeuvre --bonus Croc-en-jambe:2 --dmd 13
  initiative --bonus 6
  caracteristiques                                        six fois 4d6, on ôte le plus faible

--mod se répète. --sournoise : dés en plus, jamais multipliés par un critique. --rate : camouflage, en %.
"""
import math
import re

from commun import Campagne, Erreur, de, ecrire_json, positif, score, trouver_nom
from tactique import metres, plat

CARACS = ["force", "dexterite", "constitution", "intelligence", "sagesse", "charisme"]
SAUVEGARDES = ["vigueur", "reflexes", "volonte"]


# ---------- Calculs, sans hasard donc testables ----------
def modificateur(valeur):
    return (valeur - 10) // 2


def lire_degats(texte):
    """« 2d6+3 » : (nombre, faces, bonus)."""
    m = re.fullmatch(r"(\d{0,2})d(\d{1,3})([+-]\d+)?", texte)
    if not m or not int(m[1] or 1) or not int(m[2]):
        raise Erreur("Dégâts attendus : 1d8+3, 2d6, 1d4-1…")
    return int(m[1] or 1), int(m[2]), int(m[3] or 0)


def lire_critique(texte):
    """« 19-20x2 » ou « x3 » : (plus petit résultat menaçant, multiplicateur)."""
    m = re.fullmatch(r"(?:(\d\d)(?:-20)?[/ ]?)?[x×*]([2-6])", texte)
    if not m or not 2 <= int(m[1] or 20) <= 20:
        raise Erreur("Critique attendu : 19-20x2, 18-20x2, x3…")
    return int(m[1] or 20), int(m[2])


def reussit(d, total, dd, auto=True):
    """Jet d'attaque ou de sauvegarde : 1 et 20 naturels tranchent."""
    if auto and d in (1, 20):
        return d == 20
    return total >= dd


# ---------- Fiches ----------
def presentation(f):
    pv = f.get("pv")
    if not pv or pv.get("actuels", 1) > 0:
        return {}
    sous, con = pv.get("agonie", 0), f.get("caracs", {}).get("constitution")
    if not con:             # figurant
        return {"alerte": "Hors de combat"}
    if sous >= con:
        return {"alerte": "Mort"}
    if sous and pv.get("stable"):
        return {"alerte": f"Inconscient, stable : {-sous} point(s) de vie, mort à {-con}"}
    if sous:
        return {"alerte": f"Mourant : {-sous} point(s) de vie, mort à {-con}"}
    return {"alerte": "Hors de combat : une seule action par round"}


def ferocite(f):
    """Le compteur qui permet d'agir encore sous 0 point de vie, s'il en reste."""
    return next((n for n, x in f.get("compteurs", {}).items() if "ferocite" in plat(n) and x["reste"] > 0), None)


def agit(f):
    """Peut-il encore agir ? À 0 juste, oui ; en dessous, seulement par férocité."""
    pv, con = f.get("pv") or {}, f.get("caracs", {}).get("constitution")
    if pv.get("actuels", 1) > 0:
        return True
    sous = pv.get("agonie", 0)
    return bool(con) and f.get("type") in ("pj", "pnj") and sous < con and not (sous and pv.get("stable")) and (not sous or bool(ferocite(f)))


def chute(f):
    """Ce que le MJ doit savoir et dire quand un personnage est à 0 point de vie ou moins."""
    pv, con = f.get("pv") or {}, f.get("caracs", {}).get("constitution")
    if pv.get("actuels", 1) > 0 or not con or f.get("type") not in ("pj", "pnj"):
        return []
    sous, heros = pv.get("agonie", 0), (f.get("heros") or {}).get("actuels", 0)
    if sous >= con:
        return ["Mort." + (" Deux points héroïques permettent de tromper la mort : le proposer avant de raconter." if heros >= 2 else "")]
    seule = "une seule action par round, simple (elle coûte ensuite 1 pv) ou de mouvement ; ni charge ni retraite. Reculer est cette action : inutile d'y dépenser un point héroïque."
    if not sous:
        return [f"À 0 point de vie, il agit encore : {seule}"]
    if pv.get("stable"):
        return ["Inconscient mais stable : il ne perd plus de points de vie. Une heure après, test de Constitution pour se réveiller."]
    if nom := ferocite(f):
        return [f"{nom} : il ne tombe pas encore. À annoncer au joueur maintenant, et lui demander ce qu'il fait : à son prochain tour, {seule} "
                f"Ce tour joué : fiche.py compteur QUI \"{nom}\" -1, puis il s'écroule, mourant."]
    return ["Mourant, inconscient : à chacun de ses tours, « des.py stabiliser QUI » ; si quelqu'un le soigne, « des.py stabiliser QUI --aide \"Nom:bonus\" ». L'outil écrit la fiche."]


def initiative(f):
    """Pas de malus de blessure ; le meilleur modificateur tranche les égalités."""
    return 0, f.get("initiative", 0)


FP = ["1/8", "1/6", "1/4", "1/3", "1/2", *map(str, range(1, 13))]
PX = dict(zip(FP, [50, 65, 100, 135, 200, 400, 600, 800, 1200, 1600, 2400, 3200, 4800, 6400, 9600, 12800, 19200]))
NIVEAUX = [0, 1300, 3300, 6000, 10000, 15000, 23000, 34000, 50000, 71000]      # progression rapide


def valeur_vaincu(f):
    """Facteur de puissance d'un adversaire battu, ou None."""
    fp = str(f.get("fp", ""))
    return fp if fp in PX else None


def points_experience(f, case, n, participants, vaincus):
    """PX d'une case du barème (REGLES.md, section 8), partagés entre les participants."""
    if case == "vaincus":
        total = sum(PX[v["valeur"]] // (participants or v["allies"]) for v in vaincus)
        return total, ", ".join(f"{v['nom']} FP {v['valeur']}" for v in vaincus)
    p = participants or 1
    if case == "fp":
        if n not in PX:
            raise Erreur(f"Facteur de puissance attendu : fp=1/3. Connus : {', '.join(FP)}.")
        return PX[n] // p, f"FP {n}, {p} participant(s)"
    if n and not re.fullmatch(r"[1-9]", n):
        raise Erreur("Nombre d'objectifs attendu : objectif=2.")
    rang = FP.index("1") + max(1, f.get("niveau") or 1) - 1 - (3 if p == 1 else 2)
    fp = FP[max(0, min(rang, len(FP) - 1))]
    return PX[fp] // p * int(n or 1), f"{n or 1} fois une rencontre moyenne, FP {fp}"


def apres_experience(f):
    niveau, px = f.get("niveau") or 1, f.get("px") or 0
    atteint = sum(px >= x for x in NIVEAUX)
    if atteint > niveau:
        return [f"NIVEAU {niveau + 1} ATTEINT : à passer avec le joueur, pendant un repos (REGLES.md, section 9). Puis niveau et px_suivant"
                + (f" ({NIVEAUX[niveau + 1]})." if niveau + 1 < len(NIVEAUX) else ".")]
    return [f"Niveau {niveau + 1} à {NIVEAUX[niveau]} PX."] if niveau < len(NIVEAUX) else []


NUIT = 480
# Compteurs renouvelés chaque jour, reconnus à leur nom. Un autre : fiche.py compteur QUI NOM N/N --nuit.
QUOTIDIENS = r"^sorts? |^canalisation|^toucher |^férocité|^projectile de force|^rage|imposition|châtiment|par jour|quotidien|représentation"


def recuperer(f, r):
    """Points de vie et dégâts non létaux (REGLES.md, section 5). Appelé quand le temps passe."""
    niveau, pv = max(1, f.get("niveau") or 1), f.get("pv", {})
    if r.lu("nonletal") and f.get("nonletal"):
        r.changer("nonletal", -min(f["nonletal"], niveau * r.periodes("nonletal", 60)))
    if r.nuits and r.lu("pv"):
        if pv.get("agonie") and not pv.get("stable"):
            r.dire("mourant : le stabiliser d'abord, le repos ne rend rien")
        else:
            r.changer("pv", niveau * r.nuits * (2 if r.alite else 1))
    if r.nuits and f.get("type") == "pj":
        r.dire(f"caractéristiques affaiblies : +{r.nuits} chacune, à reporter s'il y en a. Sorts à préparer de nouveau")


def controler(f):
    err = [f"caracs.{n} absente ou incorrecte" for n in CARACS
           if not isinstance(f.get("caracs", {}).get(n), int) or not 0 <= f["caracs"][n] <= 60]
    err += [f"sauvegardes.{n} : nombre attendu" for n in SAUVEGARDES if not isinstance(f.get("sauvegardes", {}).get(n), int)]
    ca = [f.get("ca", {}).get(n) for n in ("totale", "contact", "depourvu")]
    if not all(isinstance(x, int) for x in ca):
        err.append("ca : totale, contact et depourvu attendues")
    elif ca[0] < max(ca[1:]):
        err.append("ca : la totale ne peut pas être inférieure aux deux autres")
    if f.get("type") == "pj" and not isinstance(f.get("niveau"), int):
        err.append("niveau : nombre attendu")
    for a in f.get("armes", []):
        try:
            lire_degats(a.get("degats", ""))
            lire_critique(a.get("critique", ""))
        except Erreur as e:
            err.append(f"arme {a.get('nom', '?')} : {e}")
    return err


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "sauvegarde", "manoeuvre", "oppose", "attaque")
COMMANDES_DEUX = ("oppose",)
NOMS_CARACS = dict(zip(CARACS, ["Force", "Dextérité", "Constitution", "Intelligence", "Sagesse", "Charisme"]))
NOMS_SAUVEGARDES = dict(zip(SAUVEGARDES, ["Vigueur", "Réflexes", "Volonté"]))


def premier(texte):
    """« +6/+1 » : l'attaque principale."""
    m = re.match(r"\s*([+-]?\d+)", str(texte))
    if not m:
        raise Erreur(f"Bonus illisible sur la fiche : « {texte} ».")
    return int(m[1])


def valeur(f, nom):
    v = {NOMS_CARACS[k]: modificateur(x) for k, x in f.get("caracs", {}).items() if k in NOMS_CARACS}
    v |= {NOMS_SAUVEGARDES[k]: x for k, x in f.get("sauvegardes", {}).items() if k in NOMS_SAUVEGARDES}
    v |= {a["nom"]: a.get("attaque", "") for a in f.get("armes", [])}
    if "bmo" in f:
        v["Manœuvre"] = f["bmo"]
    v |= f.get("competences", {})
    nom = trouver_nom(list(v), nom)
    return nom, premier(v[nom])


def arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    return ["--bonus", f"{a['nom']}:{premier(a.get('attaque', ''))}", "--degats", a["degats"], "--critique", a.get("critique", "x2")]


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
RISQUE = ("attaque d'opportunité", "Tirer, lancer un sort, boire, ramasser, se relever ou s'éloigner provoque une attaque d'opportunité de")
RECUL = "Sans riposte : un pas de 1,50 m s'il ne bouge pas autrement, ou la retraite (action complexe, impossible à 0 point de vie)."
SURPRIS_AVANT_D_AGIR = True      # pris au dépourvu tant qu'il n'a pas joué au premier round
ALLONGE = 1.5
COMMANDES_ATTAQUE = ("manoeuvre",)
MODS = {"oppose": ("--mod-a", "--mod-b")}
_DEPOURVU = {"depourvu": True, "resume": "sans Dextérité à la CA"}
ETATS = {
    "À terre": {"attaque": {"melee": -4}, "contre": {"melee": 4, "distance": -4}, "note": "se relever est une action de mouvement"},
    "Agrippé": {"attaque": -2, "contre": 2, "note": "il ne peut pas se déplacer"},
    "Aveuglé": {"contre": 2, **_DEPOURVU, "options": ["--rate", "50"]},
    "Ébloui": {"attaque": -1},
    "Enchevêtré": {"attaque": {"melee": -2, "distance": -4}, "contre": 2, "note": "vitesse divisée par deux"},
    "Secoué": {"attaque": -2, "tests": -2},
    "Effrayé": {"attaque": -2, "tests": -2, "note": "il fuit s'il le peut"},
    "Paniqué": {"interdit": "il lâche tout et fuit.", "tests": -2},
    "Étourdi": {"interdit": "il lâche ce qu'il tient et n'agit pas.", "contre": 2, **_DEPOURVU},
    "Hébété": {"interdit": "il n'agit pas."},
    "Nauséeux": {"interdit": "seulement une action de mouvement."},
    "Fiévreux": {"attaque": -2, "degats": -2, "tests": -2},
    "Fatigué": {"attaque": -1, "degats": {"melee": -1}, "contre": 1, "note": "-1 aux jets de Force et de Dextérité ; ni course ni charge"},
    "Épuisé": {"attaque": -3, "degats": {"melee": -3}, "contre": 3, "note": "-3 aux jets de Force et de Dextérité ; demi-vitesse"},
    # Sans défense : +4 au contact, et une Dextérité comptée 0 (-5).
    "Paralysé": {"interdit": "il ne peut pas bouger.", "contre": {"melee": 9, "distance": 5}, **_DEPOURVU},
    "Inconscient": {"interdit": "il est inconscient.", "contre": {"melee": 9, "distance": 5}, **_DEPOURVU},
    "Sans défense": {"interdit": "il est sans défense.", "contre": {"melee": 9, "distance": 5}, **_DEPOURVU},
    "Pris au dépourvu": _DEPOURVU,
    "En charge": {"contre": 2},
    "Défense totale": {"contre": -4},
    "Sur la défensive": {"contre": -2},
}
CAS = {
    "prise en tenaille": {"attaque": {"melee": 2}, "avantage": True},
    "attaquant surélevé": {"attaque": {"melee": 1}},
    "charge": {"attaque": {"melee": 2}, "effet": ("En charge", "tour")},
    "sur la défensive": {"attaque": -4, "effet": ("Sur la défensive", "tour")},
    "à couvert": {"attaque": -4}, "à couvert partiel": {"attaque": -2},
    "camouflage": {"options": ["--rate", "20"]}, "camouflage total": {"options": ["--rate", "50"]},
    "invisible": {"attaque": 2, "avantage": True, **_DEPOURVU},
    "au dépourvu": {"avantage": True, **_DEPOURVU},
    "tir dans la mêlée": {"attaque": {"distance": -4}},
    "non létal": {"attaque": -4, "note": "ces dégâts sont non létaux : les reporter par fiche.py ajuster nonletal=+N, pas en points de vie"},
}
ACTIONS = ("À son tour : une action simple et une de mouvement, ou deux de mouvement, ou une action complexe ; plus un pas de 1,50 m s'il n'a pas bougé autrement.",
           "Simple : attaquer une fois, lancer un sort, boire, aider, défense totale. Mouvement : se déplacer, dégainer, se relever, ramasser, recharger une arbalète légère.",
           "Complexe : toutes ses attaques, charge, retraite, course, coup de grâce.")
PORTEES = {"arc long": 30, "arc court": 18, "arbalete legere": 24, "arbalete lourde": 36, "arbalete de poing": 9, "fronde": 15,
           "javeline": 9, "dague": 3, "lance": 6, "hachette": 3, "marteau leger": 6, "flechette": 6, "shuriken": 3, "gourdin": 3}
_TIR = re.compile(r"\b(arc|arbalete|fronde|javeline|flechette|shuriken|sarbacane|pistolet|mousquet)\b")


def genre(a, distance=None):
    if a.get("genre"):
        return a["genre"]
    if _TIR.search(plat(a["nom"])):
        return "distance"
    lancable = any(plat(a["nom"]).startswith(n) for n in PORTEES) or "lancée" in (a.get("notes") or "").lower()
    return "distance" if lancable and distance is not None and distance > max(3, a.get("allonge") or 0) else "melee"


def portee(a):
    """Facteur de portée, en mètres : de la fiche, de sa note, sinon de la table."""
    note = metres(a, r"(?:port[ée]e|lancée[^0-9]*?)\s*(\d+(?:[.,]\d+)?\s*m)")
    return a.get("portee") or (note[0] if note else next((n for nom, n in PORTEES.items() if plat(a["nom"]).startswith(nom)), None))


def munitions(ctx):
    """Le compteur de munitions de l'arme, s'il est sur la fiche."""
    nom = plat(ctx.arme["nom"])
    voulu = ctx.arme.get("munitions") or next((c for a, c in (("arc", "Flèches"), ("arbalete", "Carreaux"), ("fronde", "Billes")) if re.match(rf"{a}\b", nom)), None)
    trouve = next((c for c in ctx.acteur.get("compteurs", {}) if voulu and plat(c).startswith(plat(voulu)[:5])), None)
    return (trouve, None) if trouve else None


def possede(f, texte):
    dons = f.get("dons") or []
    return any(plat(texte) in plat(d if isinstance(d, str) else d.get("nom", "")) for d in dons)


def situation(ctx):
    """Portée, mêlée, tenaille, dépourvu et attaques d'opportunité, d'après le plan et la distance."""
    r, a = [], ctx.arme
    if ctx.genre == "distance" and a:
        if ctx.distance is not None and (p := portee(a)):
            facteurs = max(1, math.ceil(ctx.distance / p - 1e-9))
            limite = 10 if re.match(r"(arc|arbalete|fronde)\b", plat(a["nom"])) else 5
            if facteurs > limite:
                raise Erreur(f"Hors de portée : {a['nom']} porte à {limite * p:g} m au plus, la cible est à {ctx.distance:g} m. Pas de jet.")
            if facteurs > 1:
                r.append(("moi", "Portée", {"attaque": -2 * (facteurs - 1)}))
        if ctx.y and any(ctx.touche(z, ctx.y) for z in ctx.contre_moi(ctx.y) if z is not ctx.x) and not possede(ctx.acteur, "Tir de précision"):
            r.append(("moi", "Tir dans la mêlée", CAS["tir dans la mêlée"]))
    imprudent = ctx.genre == "distance" or (a and re.search(r"\b(poings?|mains? nues?)\b", plat(a["nom"])) and not possede(ctx.acteur, "mains nues"))
    if ctx.x and imprudent and a:
        qui = [i for i in ctx.menacants() if ctx.combattant(i).get("riposte") != ctx.k.d["round"] and (ctx.genre == "distance" or i == ctx.cible_id)]
        if qui:
            ctx.risque = (RISQUE[0], qui)
    if ctx.x and ctx.y and ctx.genre == "melee" and ctx.touche(ctx.x, ctx.y):
        (ax, ay), (cx, cy) = ctx.k.case(ctx.x), ctx.k.case(ctx.y)
        if any(ctx.k.case(z) == (2 * cx - ax, 2 * cy - ay) and ctx.touche(z, ctx.y) for z in ctx.contre_moi(ctx.y) if z is not ctx.x and ctx.menace(z)):
            r.append(("moi", "Prise en tenaille", CAS["prise en tenaille"]))
            ctx.avantage = True
    if ctx.y and ctx.k.d["round"] == 1 and not ctx.joue(ctx.y) and "esquive instinctive" not in plat(ctx.cible.get("capacites")):
        r.append(("lui", "Pris au dépourvu", _DEPOURVU))
    return r


def cible_affaiblie(ctx, regles):
    """Sans Dextérité à la CA. Une attaque sournoise profite aussi d'une prise en tenaille."""
    dites = [v for n, v in ctx.situations_dites() if not ctx.ecarte(n)]
    depourvu = any(x.get("depourvu") for x in [*regles, *dites])
    ctx.avantage = ctx.avantage or depourvu or any(x.get("avantage") for x in dites)
    ca = (ctx.cible.get("ca") or {}).get("depourvu")
    return ["--ca", str(ca)] if depourvu and ca is not None else []


def consequences(ctx, f, r):
    """Dégâts non létaux : comptés à part."""
    if not r.get("non_letal") or not r.get("degats"):
        return [], []
    f["nonletal"] = (f.get("nonletal") or 0) + r["degats"]
    pv = (f.get("pv") or {}).get("actuels", 0)
    texte = f"Reporté : {r['degats']} dégât(s) non létal, total {f['nonletal']}."
    return [texte + (" Il s'évanouit." if f["nonletal"] > pv else " Il chancelle." if f["nonletal"] == pv else "")], []


def verifier_arme(f, nom, argv):
    """Un bonus écrit dans la note de l'arme (don, ennemi juré) dépend de la situation : le MJ doit trancher avant le jet."""
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    note = a.get("notes") or ""
    if "--sans-note" in argv or not re.search(r"[+-]\d", note):
        return
    # Un bonus rangé sur la fiche s'applique tout seul : la note ne fait que le rappeler.
    if any(plat(a["nom"]).startswith(plat((b.get("si") or {}).get("arme") or a["nom"])) for b in f.get("bonus", [])):
        return
    if "--mod-degats" not in argv and ("dégât" in note.lower() or "--mod" not in argv):
        raise Erreur(f"Pas encore lancé. Note de l'arme {a['nom']} : « {note} ». Relancer avec tout ce qui s'applique ici : "
                     "--mod \"nom:N\" pour toucher, --mod-degats \"nom:N\" pour les dégâts ; ou --sans-note si rien ne s'applique. "
                     "Pour que l'outil le fasse seul désormais : fiche.py bonus (détail : fiche.py --help).")


def cible(f):
    ca = f.get("ca", {}).get("totale")
    return [] if ca is None else ["--ca", str(ca)]


def perte(r):
    """Points de vie à retirer ; les dégâts non létaux se comptent à part."""
    return 0 if r.get("non_letal") else r.get("degats", 0)


# ---------- Commandes ----------
def somme(bonus, mods):
    """(total des bonus, calcul lisible)."""
    nom, n = bonus
    texte = f"{nom} {n:+d}".strip()
    texte += "".join(f" {v:+d}" + (f" ({m})" if m else "") for m, v in mods)
    return n + sum(v for _, v in mods), texte


def jet(bonus, mods, cible=None, auto=False, impose=None):
    b, detail = somme(bonus, mods)
    d = impose or de(20)
    return {"d": d, "bonus": b, "total": d + b, "cible": cible, "detail": detail, "impose": bool(impose),
            "reussi": None if cible is None else reussit(d, d + b, cible, auto)}


def texte_jet(j, nom="DD"):
    s = f"{'dé fixé à' if j['impose'] else 'd20 ='} {j['d']}, {j['detail']} : total {j['total']}"
    if j["cible"] is None:
        return s
    ecart = j["total"] - j["cible"]
    return f"{s} contre {nom} {j['cible']} : {'RÉUSSITE' if j['reussi'] else 'ÉCHEC'} (écart {ecart:+d})"


def faire_test(a):
    j = jet(a.bonus, a.mod, a.dd, impose=a.faire)
    if a.auto20 and j["d"] == 20 and not a.faire:
        j["reussi"] = True
    return j, texte_jet(j)


def faire_stabiliser(a):
    if a.secret:
        raise Erreur("Ce jet se fait au grand jour : relancer sans --secret.")
    c = Campagne("active")
    chemin, f = c.charger_fiche(a.cible)
    pv, con = f.get("pv") or {}, f.get("caracs", {}).get("constitution")
    sous = pv.get("agonie", 0)
    if not sous or not con or pv.get("stable") or sous >= con:
        raise Erreur(f"{f['nom']} n'est pas mourant : {presentation(f).get('alerte', 'plus de 0 point de vie')}.")
    if not a.qui:
        if a.cible != "pj" and not c.fiche_connue(a.cible).exists():
            raise Erreur("Le joueur ne connaît pas ce personnage : dire ce qu'il voit avec --qui \"…\".")
        a.qui = a.aide[0] if a.aide else f["nom"]
    a.raison = a.raison or (f"Premiers secours à {f['nom'] if a.qui != f['nom'] else 'soi-même'}" if a.aide else "Se stabiliser")
    if a.aide:
        j = jet(("Premiers secours", a.aide[1]), [], 15)
    else:
        j = jet(("Constitution", modificateur(con)), [("pv négatifs", -sous)], 10)
        j["reussi"] = j["reussi"] or j["d"] == 20
    if j["reussi"]:
        pv["stable"] = True
    elif not a.aide:
        pv["agonie"] = sous + 1
    ecrire_json(chemin, f)
    return j, f"{texte_jet(j)}\n=> {presentation(f)['alerte']}"


def faire_sauvegarde(a):
    j = jet(a.bonus, a.mod, a.dd, auto=True)
    return j, texte_jet(j) + {1: " - 1 naturel", 20: " - 20 naturel"}.get(j["d"], "")


def faire_manoeuvre(a):
    j = jet(a.bonus, a.mod, a.dmd, auto=True)
    return j, texte_jet(j, "DMD") + {1: " - 1 naturel", 20: " - 20 naturel"}.get(j["d"], "")


def faire_oppose(a):
    ja, jb = jet(a.a, a.mod_a), jet(a.b, a.mod_b)
    gagnant = a.nom_a if ja["total"] > jb["total"] else a.nom_b
    return ({"noms": [a.nom_a, a.nom_b], "a": ja, "b": jb, "gagnant": gagnant},
            f"{a.nom_a} - {texte_jet(ja)}\n{a.nom_b} - {texte_jet(jb)}\n=> {gagnant} l'emporte")


def lancer_degats(formule, fois=1):
    n, faces, bonus = formule
    return {"faces": faces, "des": [de(faces) for _ in range(n * fois)], "bonus": bonus * fois}


def faire_attaque(a):
    menace, multi = a.critique
    j = jet(a.bonus, a.mod, a.ca, auto=True)
    r = {"attaque": j, "touche": j["reussi"], "critique": False, "degats": 0}
    lignes = ["Attaque - " + texte_jet(j, "CA") + {1: " - 1 naturel", 20: " - 20 naturel"}.get(j["d"], "")]
    if j["reussi"] and a.rate:
        d = de(100)
        r["camouflage"] = {"d": d, "rate": a.rate}
        r["touche"] = d > a.rate
        lignes.append(f"Camouflage {a.rate} % : {d}, {'touché' if r['touche'] else 'raté'}")
    if not r["touche"]:
        return r, "\n".join([*lignes, "=> manqué"])
    if j["d"] >= menace:
        c = jet(a.bonus, a.mod, a.ca, auto=True)
        r["confirmation"], r["critique"] = c, c["reussi"]
        lignes.append(f"Critique possible, confirmation - {texte_jet(c, 'CA')}")
    n, faces, bonus = a.degats
    mods = getattr(a, "mod_degats", [])
    x = lancer_degats((n, faces, bonus + sum(v for _, v in mods)), multi if r["critique"] else 1)
    r["jet_degats"], brut = x, sum(x["des"]) + x["bonus"]
    calcul = f"{len(x['des'])}d{x['faces']} {x['des']} {x['bonus']:+d}"
    if mods:
        calcul += f" (dont {', '.join(f'{m} {v:+d}'.strip() for m, v in mods)}{', multipliés' if r['critique'] else ''})"
    if a.sournoise and not a.rate:
        s = lancer_degats(a.sournoise)
        r["jet_sournoise"] = s
        brut += sum(s["des"]) + s["bonus"]
        calcul += f", sournoise {s['des']}" + (f" {s['bonus']:+d}" if s["bonus"] else "")
    elif a.sournoise:
        lignes.append("Pas d'attaque sournoise contre une cible camouflée.")
    r["degats"] = max(1, brut)
    r["non_letal"] = brut < 1
    if a.reduction:
        r["degats"] = max(0, r["degats"] - a.reduction)
        calcul += f", réduction {a.reduction}"
    fin = "CRITIQUE, " if r["critique"] else ""
    return r, "\n".join([*lignes, f"Dégâts : {calcul}",
                         f"=> touché, {fin}{r['degats']} point(s) de dégâts" + (" non létaux" if r["non_letal"] else "")])


def faire_initiative(a):
    j = jet(("Initiative", a.bonus), [])
    return j, texte_jet(j)


def faire_caracteristiques(a):
    tirages = [sorted((de(6) for _ in range(4)), reverse=True) for _ in range(6)]
    totaux = [sum(t[:3]) for t in tirages]
    return ({"tirages": tirages, "totaux": totaux},
            "\n".join(f"{t[:3]} (ôté : {t[3]}) = {n}" for t, n in zip(tirages, totaux)))


def animation(commande, r):
    """Dés à faire rouler sur le site, dans l'ordre, puis verdict et ton."""
    def d20(nom, j, cible="DD"):
        fin = f", {cible} {j['cible']}" if j["cible"] is not None else ""
        return {"nom": nom, "faces": 20, "des": [{"v": j["d"], "ok": j["reussi"]}],
                "texte": f"{j['d']} {j['bonus']:+d} = {j['total']}{fin}"}

    def ton(j, extremes=True):
        if j["reussi"] is None:
            return "neutre"
        if extremes and j["d"] in (1, 20) and j["reussi"] == (j["d"] == 20):
            return "triomphe" if j["reussi"] else "desastre"
        return "reussite" if j["reussi"] else "echec"

    if commande in ("test", "sauvegarde", "manoeuvre", "stabiliser"):
        verdict = str(r["total"]) if r["reussi"] is None else "Réussite" if r["reussi"] else "Échec"
        return {"groupes": [d20("", r, "DMD" if commande == "manoeuvre" else "DD")], "verdict": verdict,
                "ton": ton(r, commande in ("sauvegarde", "manoeuvre"))}
    if commande == "oppose":
        return {"groupes": [d20(n, r[c]) for n, c in zip(r["noms"], "ab")], "ton": "neutre", "gagnant": r["gagnant"],
                "verdict": f"{r['gagnant']} l'emporte"}
    if commande == "attaque":
        groupes = [d20("Attaque", r["attaque"], "CA")]
        if "confirmation" in r:
            groupes.append(d20("Confirmation", r["confirmation"], "CA"))
        for cle, nom in (("jet_degats", "Dégâts"), ("jet_sournoise", "Sournoise")):
            if cle in r:
                x = r[cle]
                groupes.append({"nom": nom, "faces": x["faces"], "des": [{"v": v} for v in x["des"]],
                                "texte": f"{sum(x['des']) + x['bonus']}"})
        if r["touche"]:
            return {"groupes": groupes, "ton": "triomphe" if r["critique"] else "reussite",
                    "verdict": f"{'Coup critique' if r['critique'] else 'Touché'}, {r['degats']} dégâts"}
        return {"groupes": groupes, "ton": "desastre" if r["attaque"]["d"] == 1 else "echec", "verdict": "Manqué"}
    if commande == "initiative":
        return {"groupes": [d20("Initiative", r)], "verdict": str(r["total"]), "ton": "neutre"}
    return {"groupes": [{"nom": str(n), "faces": 6, "des": [{"v": v} for v in t]} for t, n in zip(r["tirages"], r["totaux"])],
            "verdict": ", ".join(map(str, r["totaux"])), "ton": "neutre"}


def pourcentage(texte):
    n = positif(texte)
    if n > 99:
        raise Erreur("--rate : de 0 à 99.")
    return n


def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    def jet_simple(nom, aide, f, cible, requis=True):
        s = sp.add_parser(nom, parents=[commun], help=aide)
        s.add_argument("--bonus", type=score, required=True, help="Discrétion:8")
        s.add_argument("--mod", type=score, action="append", default=[], help="abri:2 (répétable)")
        s.add_argument(cible, type=int, required=requis)
        s.set_defaults(f=f)
        return s

    s = jet_simple("test", "compétence, caractéristique, concentration", faire_test, "--dd", False)
    s.add_argument("--faire", type=int, choices=[10, 20], help="faire 10 ou faire 20")
    s.add_argument("--auto20", action="store_true", help="20 naturel : réussite (stabilisation)")
    jet_simple("sauvegarde", "Vigueur, Réflexes ou Volonté", faire_sauvegarde, "--dd")
    jet_simple("manoeuvre", "manœuvre offensive (BMO contre DMD)", faire_manoeuvre, "--dmd")

    s = sp.add_parser("stabiliser", parents=[commun], help="un mourant : son test, ou les premiers secours d'un autre")
    s.add_argument("cible", nargs="?", default="pj", metavar="QUI")
    s.add_argument("--aide", type=score, metavar="NOM:BONUS", help="celui qui soigne, et son bonus de Premiers secours")
    s.set_defaults(f=faire_stabiliser)

    s = sp.add_parser("oppose", parents=[commun], help="A doit dépasser B")
    for c in "ab":
        s.add_argument(f"--{c}", type=score, required=True, help="Perception:3")
        s.add_argument(f"--mod-{c}", type=score, action="append", default=[])
        s.add_argument(f"--nom-{c}", default=c.upper())
    s.set_defaults(f=faire_oppose)

    s = jet_simple("attaque", "attaque complète : toucher, critique, dégâts", faire_attaque, "--ca")
    s.add_argument("--degats", type=lire_degats, required=True, help="1d8+3")
    s.add_argument("--critique", type=lire_critique, default=(20, 2), help="19-20x2 (x2 par défaut)")
    s.add_argument("--mod-degats", type=score, action="append", default=[], help="bout portant:1 (répétable)")
    s.add_argument("--sans-note", action="store_true", help="aucun bonus de la note de l'arme ne s'applique")
    s.add_argument("--sournoise", type=lire_degats, help="dés non multipliés : 1d6")
    s.add_argument("--rate", type=pourcentage, default=0, help="camouflage : 20 ou 50")
    s.add_argument("--reduction", type=positif, default=0, help="réduction de dégâts de la cible")

    s = sp.add_parser("initiative", parents=[commun], help="une fois par combat")
    s.add_argument("--bonus", type=int, required=True)
    s.set_defaults(f=faire_initiative)
    s = sp.add_parser("caracteristiques", parents=[commun], help="4d6, on ôte le plus faible, six fois")
    s.set_defaults(f=faire_caracteristiques)
