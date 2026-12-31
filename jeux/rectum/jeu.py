"""Dés et contrôles de C.E.R.F.A. & DÉBRIS, le jeu de rôle de Rectum (https://rectum.terium.org/cerfa).

  test --trait "Bluff Absurde" [--difficulte formalite|normale|difficile] [--mod "néon en panne:-1"]
  oppose --a "Jargon Administratif" --b garde-1/Tampon        un jet chacun, le plus de dés réussis l'emporte
  attaque --arme "Agrafeuse Industrielle Lourde" --contre garde-1
  jus --trait "Métabolisme du Jus"                            une dose : Transit, tic, illumination
  magouille --trait "Bricolage de Tuyauterie"                 entre deux scénarios ; la compétence choisit la magouille
  debit                                                       le Débit de Rectum, en début de séance

3d6 : chaque dé inférieur ou égal au seuil est réussi, il en faut deux. Seuil = caractéristique + compétence + modificateurs,
ramené entre 1 et 5. --garde 2 5 : dés conservés d'un jet précédent, les autres sont relancés (Point d'Agrafe).
"""
from commun import Erreur, de, positif, score, trouver_nom

CARACS = {"tampon": "Tampon", "secateur": "Sécateur", "elastique": "Élastique", "transit": "Transit"}
COMPETENCES = {
    "tampon": ["Jargon Administratif", "Falsification & Agrafage", "Lecture de Marc de Café", "Piratage de Guichet"],
    "secateur": ["Bagarre de Cantine", "Bricolage de Tuyauterie", "Rodéo sur Vermine", "Botanique Mutante"],
    "elastique": ["Infiltration par Conduit", "Bluff Absurde", "Tir à l'Élastique", "Fouille de Poubelles"],
    "transit": ["Estomac en Béton", "Apnée Olfactive", "Rétention Héroïque", "Métabolisme du Jus"]}
CARAC_DE = {nom: c for c, noms in COMPETENCES.items() for nom in noms}
JOUABLES = ["BTN", "SLIP", "Éboueurs", "G.L.A.I.R.E.", "Fan Clowns", "Faux Super-Héros", "Service Sanitaire", "Rubicon", "A.C.R.E.T.",
            "Contremerdiers", "Noblesse", "Automate", "Citoyen Lambda"]
DIFFICULTES = {"formalite": 1, "normale": 0, "difficile": -1}
CONTAMINATION_MAX = 20

TICS = ["agrafe ensemble tout ce qui lui passe sous la main", "parle avec une voix de soprano", "se prend pour l'Empereur Chiasme III",
        "numérote ses phrases à voix haute", "exige un reçu de chaque personne à qui il parle", "salue les tuyaux par leur matricule"]
INCIDENTS = ["l'outil ou l'arme rend l'âme", "le document essentiel part dans un conduit d'aération", "le ventre proteste : +2 à la jauge de Transit",
             "un robot a tout vu et réclame le formulaire", "la mauvaise personne prend l'action pour un ordre", "quelque chose fuit, et c'est tiède"]
DEBITS = [("Constipation Impériale", "conduits à sec, Jus de Réf à prix double"), ("Flux Réglementaire", "cendres et trombones, tout le monde tousse"),
          ("Purge de l'Empereur", "avalanche, alarmes, réquisitions, et un objet venu de loin traverse le plafond")]
# compétence : (nom, R.C. fixes, dé ajouté, R.C. si échec, Transit si échec)
MAGOUILLES = {
    "Falsification & Agrafage": ("Détourner des fournitures", 2, 6, -2, 0),
    "Bricolage de Tuyauterie": ("Siphonner un tuyau", 6, 0, 0, 3),
    "Fouille de Poubelles": ("Fouiller les décharges", 0, 6, -1, 0),
    "Estomac en Béton": ("Heures sup' à l'incinérateur", 5, 0, 2, 2)}


# ---------- Jets ----------
def seuil(valeur, mods=()):
    """Un 1 passe toujours, un 6 jamais."""
    return max(1, min(5, valeur + sum(mods)))


def chances(s):
    p = s / 6
    return round(100 * (p ** 3 + 3 * p * p * (1 - p)))


def lire(des, s):
    """Lecture de trois dés. Fonction pure, donc testable."""
    n = sum(d <= s for d in des)
    return {"des": des, "seuil": s, "reussis": n, "reussi": n >= 2, "critique": des.count(1) >= 2, "erreur": des.count(6) >= 2}


def degats(r, bonus=0, armure=0):
    """Dés réussis, +1 sur un Tampon Critique, moins la protection : un coup qui porte fait toujours 1 au moins."""
    return max(1, r["reussis"] + r["critique"] + bonus - armure) if r["reussi"] else 0


def lancer(s, garde=()):
    return lire([*garde, *(de(6) for _ in range(3 - len(garde)))], s)


def verdict(r):
    return ("Tampon Critique" if r["critique"] else "Erreur 404" if r["erreur"] else
            "Validé" if r["reussi"] else "Rejeté")


def calcul(trait, mods, s):
    nom, v = trait
    detail = "".join(f", {n} {x:+d}" if n else f", {x:+d}" for n, x in mods if x)
    return f"{nom or 'Seuil'} {v}{detail} : {s} ou moins sur deux dés ({chances(s)} %)"


def texte_jet(r):
    s = f"3d6 = {r['des'][0]}, {r['des'][1]}, {r['des'][2]} : {verdict(r).upper()} ({r['reussis']} sur 3)"
    if r["erreur"]:
        r.setdefault("incident", INCIDENTS[de(6) - 1])
        s += f"\nIdée d'incident : {r['incident']}."
    return s


def faire_test(a):
    mods = [*a.mod, (a.difficulte.replace("formalite", "formalité"), DIFFICULTES[a.difficulte])]
    s = seuil(a.trait[1], [v for _, v in mods])
    r = lancer(s, a.garde)
    return r, f"{calcul(a.trait, mods, s)}\n{texte_jet(r)}"


def comparer(ra, rb):
    """Vrai si A l'emporte. Un Tampon Critique bat tout ; à égalité, rien ne change : B tient."""
    return ra["reussi"] and (ra["critique"], ra["reussis"]) > (rb["critique"] and rb["reussi"], rb["reussis"] if rb["reussi"] else 0)


def faire_oppose(a):
    sa, sb = seuil(a.a[1], [v for _, v in a.mod]), seuil(a.b[1], [v for _, v in a.mod_b])
    ra, rb = lancer(sa, a.garde), lancer(sb)
    gagnant = a.nom_a if comparer(ra, rb) else a.nom_b
    return ({"a": ra, "b": rb, "noms": [a.nom_a, a.nom_b], "gagnant": gagnant, "critique": ra["critique"]},
            f"{a.nom_a} - {calcul(a.a, a.mod, sa)}\n  {texte_jet(ra)}\n{a.nom_b} - {calcul(a.b, a.mod_b, sb)}\n  {texte_jet(rb)}\n=> {gagnant} l'emporte")


def faire_attaque(a):
    s = seuil(a.a[1], [v for _, v in a.mod])
    r = lancer(s, a.garde)
    lignes = [f"{a.nom_a} contre {a.nom_b} - {calcul(a.a, a.mod, s)}", texte_jet(r)]
    r.update(degats=0, jauge="transit" if a.toxique and not a.sans_transit else "conformite", panne=a.panne and 6 in r["des"])
    if r["panne"]:
        r["reussi"] = False
        lignes.append("=> panne sèche : un 6 est sorti, rien ne part")
    elif r["reussi"]:
        r["degats"] = degats(r, sum(v for _, v in a.mod_degats), a.armure)
        protege = f" (protection {a.armure})" if a.armure else ""
        lignes.append(f"=> touché : {'+' if r['jauge'] == 'transit' else '-'}{r['degats']} "
                      f"{'à la jauge de Transit' if r['jauge'] == 'transit' else 'en Conformité'}{protege}")
    else:
        lignes.append("=> manqué")
    return r, "\n".join(lignes)


def faire_jus(a):
    s = seuil(a.trait[1], [v for _, v in a.mod])
    r = lancer(s, a.garde)
    r.update(transit=0 if r["reussi"] else 2, tic=TICS[de(6) - 1])
    return r, (f"{calcul(a.trait, a.mod, s)}\n{texte_jet(r)}\n=> " + ("encaissé, Transit inchangé" if r["reussi"] else "+2 à la jauge de Transit")
               + f"\nTic bureaucratique : {r['tic']}.\nIllumination : donner maintenant un indice crucial.")


def faire_magouille(a):
    if a.trait[0] not in MAGOUILLES:
        raise Erreur(f"Magouille inconnue. Compétences possibles : {', '.join(MAGOUILLES)}.")
    nom, fixe, faces, rate, transit = MAGOUILLES[a.trait[0]]
    s = seuil(a.trait[1], [v for _, v in a.mod])
    r = lancer(s, a.garde)
    gain = fixe + (de(faces) if faces else 0) if r["reussi"] else max(rate, -a.rc)
    r.update(rc=gain, transit=0 if r["reussi"] else transit, nom=nom)
    suite = f", +{r['transit']} à la jauge de Transit" if r["transit"] else ""
    return r, f"{nom} - {calcul(a.trait, a.mod, s)}\n{texte_jet(r)}\n=> {gain:+d} R.C.{suite}"


def faire_debit(a):
    n = de(6)
    nom, effet = DEBITS[(n - 1) // 2]
    return {"des": [n], "nom": nom}, f"Débit de Rectum, 1d6 = {n} : {nom}, {effet}."


def animation(commande, r):
    """Dés à faire rouler sur le site, dans l'ordre, puis verdict et ton."""
    def groupe(nom, j):
        return {"nom": nom, "faces": 6, "des": [{"v": v, "ok": v <= j["seuil"]} for v in j["des"]], "texte": f"{j['seuil']} ou moins, deux dés sur trois"}

    if commande == "debit":
        return {"groupes": [{"nom": "Débit de Rectum", "faces": 6, "des": [{"v": r["des"][0]}]}], "verdict": r["nom"], "ton": "neutre"}
    if commande == "oppose":
        return {"groupes": [groupe(n, j) for n, j in zip(r["noms"], (r["a"], r["b"]))], "verdict": f"{r['gagnant']} l'emporte",
                "gagnant": r["gagnant"], "ton": "neutre"}
    ton = "triomphe" if r["critique"] else "desastre" if r["erreur"] else "reussite" if r["reussi"] else "echec"
    dit = verdict(r)
    if commande == "attaque":
        ton = "echec" if r["panne"] and not r["erreur"] else ton
        dit = "Panne sèche" if r["panne"] else f"{dit}, {r['degats']} de {'Transit' if r['jauge'] == 'transit' else 'Conformité'}" if r["degats"] else dit
    if commande == "magouille":
        dit = f"{dit}, {r['rc']:+d} R.C."
    return {"groupes": [groupe("", r)], "verdict": dit, "ton": ton}


# ---------- Valeurs lues sur les fiches (outils/des.py) ----------
COMMANDES_FICHE = ("test", "oppose", "attaque", "jus", "magouille")
COMMANDES_DEUX = ("oppose", "attaque")


def valeur(f, nom):
    """Caractéristique seule, ou compétence avec sa caractéristique. Sans la compétence, il reste la caractéristique."""
    nom = trouver_nom([*CARACS.values(), *CARAC_DE], nom)
    carac = CARAC_DE.get(nom) or next(c for c, n in CARACS.items() if n == nom)
    return nom, str(f.get("caracs", {}).get(carac, 1) + f.get("competences", {}).get(nom, 0))


def arme(f, nom):
    armes = {a["nom"]: a for a in f.get("armes", [])}
    a = armes[trouver_nom(list(armes), nom)]
    trait, v = valeur(f, a["jet"])
    bonus, plus = int(a.get("bonus", 0)), int(a.get("degats", 0))
    return ["--a", f"{trait}:{v}", *(["--mod", f"{a['nom']}:{bonus}"] if bonus else []), *(["--mod-degats", f"{a['nom']}:{plus}"] if plus else []),
            *(["--toxique"] if a.get("toxique") else []), *(["--panne"] if a.get("panne_sur_6") else [])]


def acteur(f):
    """Seul un personnage du joueur gagne des Points d'Agrafe."""
    return (["--agrafe"] if "agrafe" in f else []) + ["--rc", str(f.get("rc") or 0)]


def cible(f):
    points = (f.get("armure") or {}).get("points", 0)
    return [*(["--armure", str(points)] if points else []), *([] if (f.get("transit") or {}).get("max") else ["--sans-transit"]),
            *(["--mod", "cible vive:-1"] if f.get("caracs", {}).get("elastique", 1) >= 4 else [])]


def perte(r):
    return r.get("degats", 0) if r.get("jauge") == "conformite" else 0


# ---------- Règles appliquées d'elles-mêmes (outils/tactique.py) ----------
OPTIONS = {"defense": None}
ETATS = {
    "Agrafé": {"interdit": "ses vêtements sont agrafés au décor, il passe son tour à se décrocher."},
    "Fou rire": {"interdit": "il rit trop pour frapper ou donner l'alerte."},
    "Paperasse": {"interdit": "il cherche dans ses poches un justificatif qui n'existe pas."},
    "Plâtré": {"attaque": -2, "tests": -1, "resume": "la tête prise dans une tarte au plâtre"},
}
CAS = {
    "à couvert": {"attaque": -1}, "pénombre": {"attaque": -1}, "surprise": {"attaque": 1},
    "deux contre un": {"attaque": 1}, "idée absurde": {"attaque": 1, "tests": 1},
}
ACTIONS = ("À son tour : un déplacement et une action (frapper, tamponner, ramper, embobiner, fuir). Une solution ridicule mais logique : --cas \"idée absurde\".",
           "Un Point d'Agrafe relance un dé : même commande avec --garde et les deux dés conservés, --depense agrafe=1, et --hors-tour \"Point d'Agrafe\" pour une attaque.")


def genre(a, distance=None):
    return a.get("genre") or ("distance" if a.get("jet") in ("Élastique", "Tir à l'Élastique", "Jargon Administratif") else "melee")


def initiative(f):
    return 0, f.get("caracs", {}).get("elastique", 1)


def couts(a, r):
    """Payé par celui qui agit ; un coût négatif est un gain."""
    if not r:
        return {}
    sortie = {"agrafe": -1} if r.get("critique") and a.agrafe else {}
    if r.get("transit") and a.agrafe:
        sortie["transit"] = -r["transit"]
    if r.get("rc"):
        sortie["rc"] = -r["rc"]
    return sortie


def consequences(ctx, f, r):
    textes, effets = [], []
    if r.get("degats") and r["jauge"] == "transit":
        t = f["transit"]
        t["actuels"] = min(t["max"], t.get("actuels", 0) + r["degats"])
        textes.append(f"Jauge de Transit de {f['nom']} : {t['actuels']}/{t['max']}. Ne pas le refaire.")
        if t["actuels"] >= t["max"]:
            textes += urgence()
    if r.get("reussi") and (ctx.arme or {}).get("effet"):
        effets.append((ctx.arme["effet"], ctx.arme.get("effet_rounds", 1)))
    return textes, effets


def urgence():
    return ["Urgence d'Évacuation : il quitte la scène vers les sanitaires les plus proches. Ensuite : Transit à 0, Contamination +1."]


def deborde(f):
    t = f.get("transit") or {}
    return bool(t.get("max")) and t.get("actuels", 0) >= t["max"]


def agit(f):
    return (f.get("conformite") or {}).get("actuels", 1) > 0 and not deborde(f)


def chute(f):
    if (f.get("conformite") or {}).get("actuels", 1) > 0:
        return urgence() if deborde(f) else []
    if f.get("type") == "pj" or "agrafe" in f:
        return ["Crise d'Agagax : dix minutes en boule sous un meuble, à réciter l'article 42. Ensuite : Conformité 3, et une suite administrative (REGLES.md, « La défaite »)."]
    return ["Hors de combat : crise d'Agagax, fuite, sommeil ou démission. La mort seulement si le joueur l'a voulue. combat.py sortir QUI."]


def presentation(f):
    alertes = []
    if (f.get("conformite") or {}).get("actuels", 1) == 0:
        alertes.append("Crise d'Agagax")
    if deborde(f):
        alertes.append("Urgence d'Évacuation")
    c = f.get("contamination") or 0
    if c >= 11:
        alertes.append("Contamination critique : 20/20" if c >= CONTAMINATION_MAX else "À RECYCLER (19/20)" if c == 19 else "Sujet surveillé : brassard jaune")
    return {"alerte": ". ".join(alertes)} if alertes else {}


def recuperer(f, r):
    """Une vraie nuit (REGLES.md, section 3). Le bon moment entre amis et les toilettes tranquilles restent au MJ."""
    r.changer("conformite", r.nuits)
    r.changer("transit", -r.nuits)


def controler(f):
    err, caracs = [], f.get("caracs") or {}
    if set(caracs) != set(CARACS):
        err.append(f"caracs attendues : {', '.join(CARACS)}")
    err += [f"{CARACS.get(c, c)} : de 1 à 5" for c, v in caracs.items() if not isinstance(v, int) or not 1 <= v <= 5]
    for nom, v in (f.get("competences") or {}).items():
        if nom not in CARAC_DE:
            err.append(f"compétence inconnue : {nom}")
        elif v not in (1, 2):
            err.append(f"{nom} : 1 ou 2")
    for a in f.get("armes", []):
        if a.get("jet") not in [*CARACS.values(), *CARAC_DE]:
            err.append(f"arme {a.get('nom')} : « jet » doit être une caractéristique ou une compétence")
    if not 0 <= (f.get("contamination") or 0) <= CONTAMINATION_MAX:
        err.append("contamination : de 0 à 20")
    if f.get("type") == "pj":
        if f.get("affiliation") not in JOUABLES:
            err.append(f"affiliation attendue : {', '.join(JOUABLES)}")
        err += [f"{j}.max devrait être 10" for j in ("conformite", "transit") if (f.get(j) or {}).get("max") != 10]
        err += [f"champ « {c} » manquant" for c in ("agrafe", "rc", "pa", "contamination") if not isinstance(f.get(c), int)]
    return err


def trait(texte):
    nom, _, v = texte.rpartition(":")
    return nom, int(v)


def commandes(sp, commun):
    """Ajoute à des.py les commandes du jeu."""
    def jet(s):
        s.add_argument("--mod", type=score, action="append", default=[], help='"néon en panne:-1" (répétable)')
        s.add_argument("--garde", type=int, choices=range(1, 7), nargs="+", default=[], help="dés conservés, les autres sont relancés")
        s.add_argument("--agrafe", action="store_true", help="un Tampon Critique rapporte un Point d'Agrafe (ajouté d'après la fiche)")
        s.add_argument("--rc", type=positif, default=0, help="R.C. en poche (ajouté d'après la fiche)")

    for nom, aide, f in (("test", "jet en triple exemplaire", faire_test), ("jus", "shoot au Jus de Réf", faire_jus),
                         ("magouille", "entre deux scénarios", faire_magouille)):
        s = sp.add_parser(nom, parents=[commun], help=aide)
        s.add_argument("--trait", type=trait, required=True, help='"Bluff Absurde" ou "Bluff Absurde:4"')
        jet(s)
        s.set_defaults(f=f)
        if nom == "test":
            s.add_argument("--difficulte", choices=DIFFICULTES, default="normale")

    for nom, aide, f in (("oppose", "un jet chacun", faire_oppose), ("attaque", "attaque complète", faire_attaque)):
        s = sp.add_parser(nom, parents=[commun], help=aide)
        s.add_argument("--a", type=trait, required=True, help="qui agit")
        s.add_argument("--nom-a", default="A")
        s.add_argument("--nom-b", default="B")
        jet(s)
        s.set_defaults(f=f)
        if nom == "oppose":
            s.add_argument("--b", type=trait, required=True, help="qui résiste")
            s.add_argument("--mod-b", type=score, action="append", default=[])
    s.add_argument("--mod-degats", type=score, action="append", default=[])
    s.add_argument("--armure", type=positif, default=0, help="protection de la cible")
    s.add_argument("--toxique", action="store_true", help="monte la jauge de Transit au lieu d'entamer la Conformité")
    s.add_argument("--sans-transit", action="store_true", help="la cible n'a pas de jauge de Transit")
    s.add_argument("--panne", action="store_true", help="panne sèche si un 6 sort")

    s = sp.add_parser("debit", parents=[commun], help="Débit de Rectum")
    s.set_defaults(f=faire_debit)
