#!/usr/bin/env python3
"""Lance les dés du jeu de la campagne en cours.

  des.py libre 2d6+1      formule libre, dans tous les jeux
  des.py --help           commandes ajoutées par le jeu

Valeurs lues sur la fiche : un trait sans chiffre est cherché sur la fiche du PJ, « QUI/Trait » sur celle d'un PNJ ou d'un combattant.
  --bonus Discrétion   au lieu de --bonus Discrétion:8        --a tobie/Perception
  attaque --arme Rapière --contre garde-1   bonus et dégâts de l'arme ; défense de la cible si elle a une fiche ;
                                            dommages retirés dans le combat en cours
Une valeur donnée dans la commande l'emporte toujours sur la fiche.

Le MJ décrit, l'outil applique : états des combattants (combat.py effet), bonus de la fiche (fiche.py bonus), portée, munitions.
  --distance 12        en unités du jeu ; inutile avec un plan en cases        --cas "à couvert"   situation prévue par le jeu
  --nature gobelin     nature de la cible, si sa fiche ne la dit pas           --au-contact garde-1  ennemi au contact de qui agit, sans plan
  --depense pp=2       compteur ou jauge à payer ; les munitions partent seules
  --prevoir            ne lance rien : montre ce que l'outil appliquera, pour l'annoncer au joueur avant son jet
  --assume             agir malgré le risque annoncé                           --sans "à terre"    ne pas appliquer cette règle

Options communes : --qui NOM, --raison TEXTE, --secret (dés cachés au joueur, qui apprend seulement que Hemji a lancé), --json,
--hors-tour REGLE (attaque permise en dehors de son tour : riposte, attaque d'opportunité…).
des.py montrer : rend public le dernier jet secret, sans le relancer.
Les jets s'enregistrent dans le scénario en cours : visibles sur le site, sauf les jets secrets.
"""
import argparse
import copy
import hashlib
import json
import re
import shlex
import sys
import tempfile
from pathlib import Path

import tactique
from commun import Campagne, Erreur, de, ecrire_json, id_active, jeu_courant, lire_json, maintenant, trouver_nom


TRAITS = ("--bonus", "--trait", "--a", "--b")   # options dont la valeur peut venir d'une fiche


def completer(jeu, argv):
    """Remplace ce qui est à lire sur les fiches et applique les règles du jeu. Renvoie (arguments, cible touchée ou None, contexte)."""
    import combat
    argv = list(argv)
    if not argv or argv[0] not in getattr(jeu.module, "COMMANDES_FICHE", ()):
        return argv, None, None
    ecrit = list(argv)
    c = Campagne("active") if id_active() else None

    def fiche(qui):
        """La fiche, sous le nom que le joueur connaît : les jets sont publics. nom None : il ne le connaît pas."""
        if not c:
            raise Erreur("Aucune campagne en cours : donner les valeurs, par exemple Discrétion:8.")
        try:
            en_cours = combat.Combat(c)
        except Erreur:   # aucun combat
            en_cours = None
        x = next((x for x in en_cours.d["combattants"] if x["id"] == qui), None) if en_cours else None
        if x:
            return {**en_cours.fiche(x)[1], "nom": x["nom"]}
        try:
            f = c.charger_fiche(qui)[1]
        except Erreur as e:
            presents = ", ".join(x["id"] for x in en_cours.d["combattants"]) if en_cours else ""
            raise Erreur(f"{e}{f' Combattants : {presents}.' if presents else ''}")
        return f if "--secret" in argv or c.fiche_connue(qui).exists() else {**f, "nom": None}

    def public(f, option):
        if f["nom"] is None:
            raise Erreur(f"Le joueur ne connaît pas ce personnage : dire ce qu'il voit avec {option} \"…\", ou, si le personnage du joueur n'y est pour rien, lancer avec --secret.")
        return f["nom"]

    def prendre(option):
        if option not in argv:
            return None
        i = argv.index(option)
        if i + 1 >= len(argv):
            raise Erreur(f"{option} : valeur manquante.")
        valeur = argv[i + 1]
        del argv[i:i + 2]
        return valeur

    def tous(option):
        valeurs = []
        while (v := prendre(option)) is not None:
            valeurs.append(v)
        return valeurs

    def separer(texte):
        qui, _, nom = texte.rpartition("/")
        return qui or "pj", nom

    try:
        k = combat.Combat(c) if c else None
    except Erreur:   # aucun combat
        k = None
    ctx = tactique.Contexte(jeu, k, argv[0])
    ctx.cas, ctx.sans, ctx.espece, ctx.au_contact = tous("--cas"), tous("--sans"), prendre("--nature"), tous("--au-contact")
    depenses, distance = tous("--depense"), prendre("--distance")
    if distance is not None:
        if not re.fullmatch(r"\d+([.,]\d+)?", distance):
            raise Erreur("--distance : un nombre, par exemple 9 ou 1.5.")
        ctx.distance_dite = float(distance.replace(",", "."))
    if "--assume" in argv:
        argv.remove("--assume")
        ctx.assume = True
    for ident in ctx.au_contact:
        if not ctx.combattant(ident):
            raise Erreur(f"--au-contact {ident} : pas dans le combat.")

    lus, ajouts = {}, []      # ajouts : placés avant ce que le MJ a écrit, qui l'emporte
    arme, contre = prendre("--arme"), prendre("--contre")
    if arme:
        qui, nom = separer(arme)
        f = fiche(qui)
        jeu.appeler("verifier_arme", f, nom, argv)   # avant de lancer : un bonus oublié ne se rattrape pas
        ajouts += jeu.appeler("arme", f, nom) or []
        lus["--bonus" if "--bonus" in ajouts else "--a"] = f
        ctx.acteur_id, armes = qui, {a["nom"]: a for a in f.get("armes", []) if a.get("nom")}
        ctx.arme = armes[trouver_nom(list(armes), nom)] if armes else None
    for i, x in enumerate(argv[:-1]):
        # Avec un chiffre (« 8 », « 3+ », « Discrétion:8 »), rien à chercher.
        if x in TRAITS and not re.search(r"(^|:)[+-]?\d+\+?$", argv[i + 1]):
            qui, nom = separer(argv[i + 1])
            lus[x] = fiche(qui)
            if x != "--b":
                ctx.acteur_id = qui
            else:
                ctx.cible_id = qui
            nom, valeur = jeu.appeler("valeur", lus[x], nom)
            argv[i + 1] = f"{nom}:{valeur}"
    acteur = next((lus[x] for x in TRAITS[:3] if x in lus), None)
    if acteur:
        ajouts += jeu.appeler("acteur", acteur, defaut=[])
        if "--qui" not in argv:
            ajouts += ["--qui", argv[argv.index("--nom-a") + 1] if "--nom-a" in argv[:-1] else public(acteur, "--qui")]
    if argv[0] in getattr(jeu.module, "COMMANDES_DEUX", ()):
        for x, option in (("--a", "--nom-a"), ("--b", "--nom-b")):
            if x in lus and option not in argv:
                ajouts += [option, public(lus[x], option)]
    cible = None
    if contre:
        cible = k or combat.Combat(c or Campagne("active"))
        x = cible.trouver(contre)
        ctx.cible_id, ctx.cible = contre, cible.fiche(x)[1]
        ajouts += jeu.appeler("cible", ctx.cible, defaut=[])
        if argv[0] in getattr(jeu.module, "COMMANDES_DEUX", ()) and "--nom-b" not in argv and "--nom-b" not in ajouts:
            ajouts += ["--nom-b", x["nom"]]
        cible = (cible, contre)
    if not ctx.acteur_id and k:
        ctx.acteur_id = attaquant(ecrit, k.d["combattants"])
    ctx.acteur = acteur or (k.fiche(ctx.combattant(ctx.acteur_id))[1] if ctx.acteur_id and ctx.combattant(ctx.acteur_id) else None)
    ctx.x, ctx.y, ctx.argv, ctx.options = ctx.combattant(ctx.acteur_id), ctx.combattant(ctx.cible_id), argv, ajouts
    ajouts += ctx.appliquer()
    ctx.prevoir(depenses)
    return [argv[0], *ajouts, *argv[1:]], cible, ctx


def attaquant(argv, combattants):
    """Identifiant de celui qui attaque, d'après la commande ; None si elle ne le dit pas."""
    options = dict(zip(argv, argv[1:]))
    for x in ("--arme", *TRAITS[:3]):
        if x in options and (x == "--arme" or not re.search(r"(^|:)[+-]?\d+\+?$", options[x])):
            return options[x].rpartition("/")[0] or "pj"
    nom = (options.get("--qui") or options.get("--nom-a") or "").casefold()
    memes = [x["id"] for x in combattants if nom and x["nom"].casefold() == nom]
    return memes[0] if len(memes) == 1 else None


def riposter(ctx):
    """Joue les ripostes que l'action provoque, avant elle. Renvoie faux si celui qui agit n'est plus en état de le faire."""
    import combat
    def alerte(k, x):
        return ctx.jeu.appeler("presentation", k.fiche(x)[1], defaut={}).get("alerte")
    regle, qui = ctx.risque
    noms = ", ".join(ctx.combattant(i)["nom"] for i in qui)
    if ctx.acteur_id == "pj" and not ctx.assume:
        raise Erreur(f"Pas encore lancé. Cette action provoque une riposte ({regle}) de : {noms}. Prévenir le joueur ; s'il maintient, "
                     "relancer la même commande avec --assume : l'outil jouera la riposte d'abord.")
    for ident in qui:
        k = combat.Combat(Campagne("active"))
        x, moi = k.trouver(ident), k.trouver(ctx.acteur_id)
        avant = (k.vie(moi)[0], alerte(k, moi))
        a = tactique.arme_de(ctx.jeu, k.fiche(x)[1], "melee")
        commande = ["attaque", "--arme", f"{ident}/{a['nom']}", "--contre", ctx.acteur_id, "--hors-tour", regle, "--raison", regle[0].upper() + regle[1:]]
        if ident == "pj":
            print(f"{x['nom']} a droit à une riposte ({regle}), si son arme de mêlée est en main. La proposer au joueur : "
                  f"des.py {' '.join(json.dumps(m, ensure_ascii=False) if ' ' in m else m for m in commande)}")
            continue
        try:
            principal(commande)
        except Erreur as e:
            print(f"Riposte de {x['nom']} à jouer à la main : {e}")
        k = combat.Combat(Campagne("active"))
        k.trouver(ident)["riposte"] = k.d["round"]
        k.enregistrer()
        moi = k.trouver(ctx.acteur_id)
        apres = (k.vie(moi)[0], alerte(k, moi))
        if moi["sorti"] or not k.agit(moi) or apres[0] == 0 and apres != avant:
            print(f"{moi['nom']} est hors de combat : son action n'a pas lieu." + (" Il peut encore agir : redemander au joueur ce qu'il fait." if k.agit(moi) and not moi["sorti"] else ""))
            return False
    return True


def reporter(ctx, c, a, resultat, cible):
    """Écrit les suites du jet : munitions, dépenses, blessures, états. Renvoie les lignes à dire au MJ."""
    jeu, lignes = ctx.jeu, []
    if ctx.acteur_id and ctx.acteur is not None:
        couts = [*ctx.depenses, *(jeu.appeler("couts", a, resultat, defaut={}) or {}).items()]
        if couts:
            def payer(f):
                for nom, x in ctx.acteur.get("compteurs", {}).items():   # chargeur compté pour la première fois
                    f.setdefault("compteurs", {}).setdefault(nom, dict(x))
                return ctx.payer(f, couts)
            lignes.append("Décompté : " + ", ".join(ctx.ecrire(c, ctx.acteur_id, payer)) + ". Ne pas le refaire.")
    if ctx.acteur_id == "pj" and getattr(jeu.module, "apprendre", None):
        lignes += ctx.ecrire(c, "pj", lambda f: jeu.appeler("apprendre", f, a, resultat))
    if ctx.x and a.commande == "attaque":
        ctx.x["arme_genre"] = ctx.genre
        if ctx.y and ctx.genre == "melee":   # au corps à corps : s'éloigner s'expose à une riposte
            ctx.x.setdefault("melee", {})[ctx.cible_id] = ctx.k.d["round"]
        if not a.hors_tour:
            avant = ctx.x.get("attaques") or {}
            n = avant.get("n", 0) + 1 if avant.get("round") == ctx.k.d["round"] else 1
            ctx.x["attaques"] = {"round": ctx.k.d["round"], "n": n}
            if n > 1 and ctx.k.d["round"]:
                lignes.append(f"Attaque n° {n} de {ctx.x['nom']} ce round : seulement si une règle le permet.")
    for texte, rounds in ctx.effets:
        if ctx.x:
            ctx.k.effet(ctx.acteur_id, texte, rounds)
            lignes.append(f"État posé : {ctx.x['nom']}, {texte}.")
    if cible and ctx.y:
        textes, effets = ctx.ecrire(c, ctx.cible_id, lambda f: jeu.appeler("consequences", ctx, f, resultat, defaut=([], [])))
        lignes += textes
        for texte, rounds in effets:
            ctx.k.effet(ctx.cible_id, texte, rounds)
            lignes.append(f"État posé : {ctx.y['nom']}, {texte}.")
    elif resultat.get("a_reporter"):
        lignes.append(resultat["a_reporter"])
    if ctx.k:
        ctx.k.enregistrer()
    return lignes + [f"À appliquer : {n}" for n in ctx.notes]


def prendre_tour(argv, a, cible, essai=False):
    """Dans un combat, chacun attaque à son tour, une fois par round."""
    if a.commande != "attaque" or a.hors_tour or not id_active():
        return ""
    import combat
    try:
        k = cible[0] if cible else combat.Combat(Campagne("active"))
    except Erreur:   # aucun combat
        return ""
    qui = attaquant(argv, k.d["combattants"])
    if essai:
        k.d = copy.deepcopy(k.d)
    message = k.prendre_tour(qui) if qui else ""
    if qui and not essai:
        k.enregistrer()
    return message


def faire_libre(a):
    m = re.fullmatch(r"(\d{0,2})d(\d{1,3})([+-]\d+)?", a.formule)
    if not m or not int(m[1] or 1) or not int(m[2]):
        raise Erreur("Formule attendue : 2d6+1, d20, 3d10-2…")
    des = [de(int(m[2])) for _ in range(int(m[1] or 1))]
    total = sum(des) + int(m[3] or 0)
    return ({"formule": a.formule, "des": des, "total": total,
             "animation": {"groupes": [{"nom": a.formule, "faces": int(m[2]), "des": [{"v": x} for x in des]}],
                           "verdict": str(total), "ton": "neutre"}},
            f"{a.formule} {des} = {total}")


def analyseur(jeu):
    commun = argparse.ArgumentParser(add_help=False)
    commun.add_argument("--qui", default="")
    commun.add_argument("--raison", default="")
    commun.add_argument("--secret", action="store_true", help="ne pas montrer au joueur")
    commun.add_argument("--hors-tour", metavar="REGLE", help="attaque en dehors de son tour : la règle qui la permet")
    commun.add_argument("--json", action="store_true")
    # Lues par completer() ; déclarées ici pour l'aide, et pour les commandes qui n'en tiennent pas compte.
    for option, aide in (("--distance", "entre celui qui agit et sa cible"), ("--cas", "situation prévue par le jeu (répétable)"),
                         ("--nature", "nature de la cible"), ("--au-contact", "ennemi au contact de celui qui agit (répétable)"),
                         ("--depense", "NOM ou NOM=2 : compteur ou jauge (répétable)"), ("--sans", "règle à ne pas appliquer (répétable)")):
        commun.add_argument(option, action="append", help=aide)
    commun.add_argument("--prevoir", action="store_true", help="montrer les règles appliquées, sans lancer")
    commun.add_argument("--assume", action="store_true", help="agir malgré la riposte annoncée")
    p = argparse.ArgumentParser(description=__doc__ + f"\nJeu : {jeu.manifeste['nom']}\n" + (getattr(jeu.module, "__doc__", "") or ""),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="commande", required=True)
    s = sp.add_parser("libre", parents=[commun], help="formule libre")
    s.add_argument("formule")
    s.set_defaults(f=faire_libre)
    jeu.appeler("commandes", sp, commun)
    return p


def journal(secret):
    """Fichier où enregistrer le jet, ou None hors scénario."""
    if not id_active():
        return None
    c = Campagne("active")
    if not c.lire().get("scenario"):
        return None
    dossier = c.scenario()
    return (c.secrets / "scenarios" / dossier.name if secret else dossier) / "jets.jsonl"


def annoncer_cache():
    """Le joueur sait qu'un jet caché a eu lieu, sans en savoir plus. Le numéro le relie à sa place dans la conversation."""
    public = journal(False)
    public.parent.mkdir(parents=True, exist_ok=True)
    avant = public.read_text(encoding="utf-8").splitlines() if public.is_file() else []
    numero = 1 + sum('"type": "secret"' in x for x in avant)
    texte = f"Jet caché n° {numero} : Hemji a lancé des dés sans les montrer."
    with public.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"date": maintenant().isoformat(timespec="seconds"), "type": "secret", "qui": "Hemji",
                            "raison": "jet caché", "texte": texte, "resultat": {}, "animation": None}, ensure_ascii=False) + "\n")
    return texte


def montrer():
    """Un jet lancé caché par erreur passe chez le joueur : mêmes dés, à l'heure d'aujourd'hui pour qu'ils roulent."""
    from memoire import noms_secrets
    cache, public = journal(True), journal(False)
    lignes = cache.read_text(encoding="utf-8").splitlines() if cache and cache.is_file() else []
    if not lignes:
        raise Erreur("Aucun jet secret à montrer.")
    entree = json.loads(lignes[-1])
    texte = json.dumps(entree, ensure_ascii=False)
    if caches := [n for n in noms_secrets(Campagne("active")) if n in texte]:
        raise Erreur(f"Ce jet nomme quelqu'un ou un lieu encore secret ({', '.join(caches)}) : il reste caché.")
    public.parent.mkdir(parents=True, exist_ok=True)
    with public.open("a", encoding="utf-8") as f:
        f.write(json.dumps({**entree, "date": maintenant().isoformat(timespec="seconds")}, ensure_ascii=False) + "\n")
    cache.write_text("".join(x + "\n" for x in lignes[:-1]), encoding="utf-8")
    print(f"Montré au joueur : {entree['texte']}")


REDIRE_APRES = 12   # jets avant de redire la même règle


def regles_du_jet(jeu, argv):
    """La règle des traits lancés, dite avec le jet : le MJ ne compte pas sur sa mémoire. Ne gêne jamais le jet."""
    import regles
    noms = [m.strip() for x, v in zip(argv, argv[1:]) if x in TRAITS and ":" not in v for m in (v.rpartition("/")[2], *v.rpartition("/")[2].split("+"))]
    if not noms or not id_active():
        return []
    try:
        fichier = Path(tempfile.gettempdir()) / f"hemji-regles-{hashlib.sha256(str(Campagne('active').secrets).encode()).hexdigest()[:16]}.json"
        dites = lire_json(fichier) or {"n": 0, "vues": {}}
        dites["n"] += 1
        nouvelles = [(cle, t) for cle, t in regles.du_trait(jeu, noms) if dites["n"] - dites["vues"].get(cle, -REDIRE_APRES) >= REDIRE_APRES][:2]
        dites["vues"].update({cle: dites["n"] for cle, _ in nouvelles})
        ecrire_json(fichier, dites)
        return [f"Règle : {t}" for _, t in nouvelles]
    except (OSError, ValueError, Erreur):
        return []


def principal(argv=None, riposte=True):
    jeu = jeu_courant()
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["montrer"]:
        return montrer()
    if prevoir := "--prevoir" in argv:
        argv = [x for x in argv if x != "--prevoir"]
    ecrit = argv
    argv, cible, ctx = completer(jeu, argv)
    a = analyseur(jeu).parse_args(argv)
    if prevoir:
        print(f"Rien n'est lancé. Avec les règles : des.py {shlex.join(argv)}")
        for x in ctx.notes if ctx else []:
            print(f"À appliquer : {x}")
        if ctx and ctx.depenses:
            print("Sera décompté : " + ", ".join(f"{nom} -{n}" for nom, n in ctx.depenses))
        if ctx and ctx.risque:
            print(f"Risque : {ctx.risque[0]} de {', '.join(ctx.combattant(i)['nom'] for i in ctx.risque[1])}.")
        return None
    if ctx and ctx.acteur_id and ctx.acteur is not None:
        ctx.payer(copy.deepcopy(ctx.acteur), [*ctx.depenses, *(jeu.appeler("couts", a, None, defaut={}) or {}).items()])
    if riposte and ctx and ctx.risque:
        # Vérifié avant la riposte, enregistré après : un tour refusé ne doit rien provoquer.
        prendre_tour(ecrit, a, cible, essai=True)
        return principal(ecrit, riposte=False) if riposter(ctx) else None
    tour = prendre_tour(ecrit, a, cible)
    resultat, texte = a.f(a)
    # Description des dés pour le site, qui les fait rouler sans connaître le jeu.
    animation = resultat.pop("animation", None) or jeu.appeler("animation", a.commande, resultat)
    entree = {"date": maintenant().isoformat(timespec="seconds"), "type": a.commande,
              "qui": a.qui, "raison": a.raison, "texte": texte, "resultat": resultat,
              "animation": animation}
    fichier = journal(a.secret)
    if fichier:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with fichier.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entree, ensure_ascii=False) + "\n")
    annonce = annoncer_cache() if a.secret and fichier else ""
    suite = ""
    if cible:
        combat_en_cours, qui = cible
        perte = jeu.appeler("perte", resultat, defaut=0)
        if perte:
            combat_en_cours.modifier_vie(qui, -perte)
            combat_en_cours.enregistrer()
            vie, maxi = combat_en_cours.vie(combat_en_cours.trouver(qui))
            suite = f"Reporté : {qui} perd {perte}, reste {vie}/{maxi}. Ne pas le refaire avec « toucher »."
            if vie == 0:
                suite = "\n".join([suite, *combat_en_cours.chute(combat_en_cours.trouver(qui))])
        else:
            suite = f"Rien à retirer à {qui}."
    suites = [suite, *(reporter(ctx, Campagne("active"), a, resultat, cible) if ctx and id_active() else [])]
    if a.json:
        print(json.dumps(entree, ensure_ascii=False))
        return
    entete = " - ".join(x for x in (a.qui, a.raison) if x)
    print((f"[{entete}]\n" if entete else "") + texte)
    for x in (*suites, tour):
        if x:
            print(x)
    for x in regles_du_jet(jeu, ecrit):
        print(x)
    if annonce:
        print(f"{annonce}\nLe joueur ne sait rien d'autre : ne donne ni les chiffres ni la raison. "
              "S'il s'agit d'une action de son personnage : « des.py montrer », sans relancer.")
    if not fichier:
        print("(jet non enregistré : aucun scénario en cours)")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
