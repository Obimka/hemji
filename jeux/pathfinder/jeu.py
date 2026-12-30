"""Dés et contrôles de Pathfinder (première édition). Règles : regles/REGLES.md.

  test --bonus Discrétion:8 --dd 15 [--mod abri:2] [--faire 10|20]
  test --bonus Constitution:3 --mod "pv négatifs:-4" --dd 10 --auto20      se stabiliser
  sauvegarde --bonus Vigueur:6 --dd 14                    1 naturel : échec, 20 naturel : réussite
  oppose --a Perception:3 --b Discrétion:8 --nom-a X --nom-b Y    A doit DÉPASSER B
  attaque --bonus Rapière:4 --ca 15 --degats 1d6+2 [--critique 18-20x2] [--mod tenaille:2]
          [--sournoise 1d6] [--rate 20] [--reduction 5]
  manoeuvre --bonus Croc-en-jambe:2 --dmd 13
  initiative --bonus 6
  caracteristiques                                        six fois 4d6, on ôte le plus faible

--mod se répète. --sournoise : dés en plus, jamais multipliés par un critique. --rate : camouflage, en %.
"""
import re

from commun import Erreur, de, positif, score, trouver_nom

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
    if sous:
        return {"alerte": f"Mourant : {-sous} point(s) de vie, mort à {-con}"}
    return {"alerte": "Hors de combat : une seule action par round"}


def initiative(f):
    """Pas de malus de blessure ; le meilleur modificateur tranche les égalités."""
    return 0, f.get("initiative", 0)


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
    x = lancer_degats(a.degats, multi if r["critique"] else 1)
    r["jet_degats"], brut = x, sum(x["des"]) + x["bonus"]
    calcul = f"{len(x['des'])}d{x['faces']} {x['des']} {x['bonus']:+d}"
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

    if commande in ("test", "sauvegarde", "manoeuvre"):
        verdict = str(r["total"]) if r["reussi"] is None else "Réussite" if r["reussi"] else "Échec"
        return {"groupes": [d20("", r, "DMD" if commande == "manoeuvre" else "DD")], "verdict": verdict,
                "ton": ton(r, commande != "test")}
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

    s = sp.add_parser("oppose", parents=[commun], help="A doit dépasser B")
    for c in "ab":
        s.add_argument(f"--{c}", type=score, required=True, help="Perception:3")
        s.add_argument(f"--mod-{c}", type=score, action="append", default=[])
        s.add_argument(f"--nom-{c}", default=c.upper())
    s.set_defaults(f=faire_oppose)

    s = jet_simple("attaque", "attaque complète : toucher, critique, dégâts", faire_attaque, "--ca")
    s.add_argument("--degats", type=lire_degats, required=True, help="1d8+3")
    s.add_argument("--critique", type=lire_critique, default=(20, 2), help="19-20x2 (x2 par défaut)")
    s.add_argument("--sournoise", type=lire_degats, help="dés non multipliés : 1d6")
    s.add_argument("--rate", type=pourcentage, default=0, help="camouflage : 20 ou 50")
    s.add_argument("--reduction", type=positif, default=0, help="réduction de dégâts de la cible")

    s = sp.add_parser("initiative", parents=[commun], help="une fois par combat")
    s.add_argument("--bonus", type=int, required=True)
    s.set_defaults(f=faire_initiative)
    s = sp.add_parser("caracteristiques", parents=[commun], help="4d6, on ôte le plus faible, six fois")
    s.set_defaults(f=faire_caracteristiques)
