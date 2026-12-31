#!/usr/bin/env python3
"""Lance les dés du jeu de la campagne en cours.

  des.py libre 2d6+1      formule libre, dans tous les jeux
  des.py --help           commandes ajoutées par le jeu

Valeurs lues sur la fiche : un trait sans chiffre est cherché sur la fiche du PJ, « QUI/Trait » sur celle d'un PNJ ou d'un combattant.
  --bonus Discrétion   au lieu de --bonus Discrétion:8        --a tobie/Perception
  attaque --arme Rapière --contre garde-1   bonus et dégâts de l'arme ; défense de la cible si elle a une fiche ;
                                            dommages retirés dans le combat en cours
Une valeur donnée dans la commande l'emporte toujours sur la fiche.

Options communes : --qui NOM, --raison TEXTE, --secret (dés cachés au joueur, qui apprend seulement que Hemji a lancé), --json.
des.py montrer : rend public le dernier jet secret, sans le relancer.
Les jets s'enregistrent dans le scénario en cours : visibles sur le site, sauf les jets secrets.
"""
import argparse
import json
import re
import sys

from commun import Campagne, Erreur, de, id_active, jeu_courant, maintenant


TRAITS = ("--bonus", "--trait", "--a", "--b")   # options dont la valeur peut venir d'une fiche


def completer(jeu, argv):
    """Remplace ce qui est à lire sur les fiches. Renvoie (arguments, cible touchée ou None)."""
    import combat
    argv = list(argv)
    if not argv or argv[0] not in getattr(jeu.module, "COMMANDES_FICHE", ()):
        return argv, None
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

    def separer(texte):
        qui, _, nom = texte.rpartition("/")
        return qui or "pj", nom

    lus, ajouts = {}, []      # ajouts : placés avant ce que le MJ a écrit, qui l'emporte
    arme, contre = prendre("--arme"), prendre("--contre")
    if arme:
        qui, nom = separer(arme)
        f = fiche(qui)
        ajouts += jeu.appeler("arme", f, nom) or []
        lus["--bonus" if "--bonus" in ajouts else "--a"] = f
    for i, x in enumerate(argv[:-1]):
        # Avec un chiffre (« 8 », « 3+ », « Discrétion:8 »), rien à chercher.
        if x in TRAITS and not re.search(r"(^|:)[+-]?\d+\+?$", argv[i + 1]):
            qui, nom = separer(argv[i + 1])
            lus[x] = fiche(qui)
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
        cible = combat.Combat(c or Campagne("active"))
        x = cible.trouver(contre)
        ajouts += jeu.appeler("cible", cible.fiche(x)[1], defaut=[])
        if argv[0] in getattr(jeu.module, "COMMANDES_DEUX", ()) and "--nom-b" not in argv and "--nom-b" not in ajouts:
            ajouts += ["--nom-b", x["nom"]]
        cible = (cible, contre)
    return [argv[0], *ajouts, *argv[1:]], cible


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
    commun.add_argument("--json", action="store_true")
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


def principal(argv=None):
    jeu = jeu_courant()
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["montrer"]:
        return montrer()
    argv, cible = completer(jeu, argv)
    a = analyseur(jeu).parse_args(argv)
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
        else:
            suite = f"Rien à retirer à {qui}."
    if a.json:
        print(json.dumps(entree, ensure_ascii=False))
        return
    entete = " - ".join(x for x in (a.qui, a.raison) if x)
    print((f"[{entete}]\n" if entete else "") + texte)
    if suite:
        print(suite)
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
