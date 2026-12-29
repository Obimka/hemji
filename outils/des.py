#!/usr/bin/env python3
"""Lance les dés du jeu de la campagne en cours.

  des.py libre 2d6+1      formule libre, dans tous les jeux
  des.py --help           commandes ajoutées par le jeu

Options communes : --qui NOM, --raison TEXTE, --secret (jet caché au joueur), --json.
Les jets s'enregistrent dans le scénario en cours : visibles sur le site, sauf les jets secrets.
"""
import argparse
import json
import re
import sys
from datetime import datetime

from commun import Campagne, Erreur, de, id_active, jeu_courant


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


def principal(argv=None):
    jeu = jeu_courant()
    a = analyseur(jeu).parse_args(argv)
    resultat, texte = a.f(a)
    # Description des dés pour le site, qui les fait rouler sans connaître le jeu.
    animation = resultat.pop("animation", None) or jeu.appeler("animation", a.commande, resultat)
    entree = {"date": datetime.now().isoformat(timespec="seconds"), "type": a.commande,
              "qui": a.qui, "raison": a.raison, "texte": texte, "resultat": resultat,
              "animation": animation}
    fichier = journal(a.secret)
    if fichier:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with fichier.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entree, ensure_ascii=False) + "\n")
    if a.json:
        print(json.dumps(entree, ensure_ascii=False))
        return
    entete = " - ".join(x for x in (a.qui, a.raison) if x)
    print((f"[{entete}]\n" if entete else "") + texte)
    if not fichier:
        print("(jet non enregistré : aucun scénario en cours)")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
