#!/usr/bin/env python3
"""Suit un combat du scénario en cours. Le joueur le voit en direct sur le site.

  combat.py debut "Embuscade sur le quai"
  combat.py ajouter pj                               personnage qui a une fiche
  combat.py ajouter baron --nom "Homme masqué"       identité cachée : seul ce nom est montré
  combat.py ajouter garde --figurant "Garde" --vie 9 --nombre 3 [--camp ennemi|allié|neutre]
  combat.py round pj=8 garde-1=5 …                   nouveau round, avec les initiatives de base
  combat.py suivant                                  au combattant suivant
  combat.py toucher QUI N        combat.py soigner QUI N
  combat.py effet QUI "Étourdi" [--rounds 1]         1 = jusqu'à la fin du round ; sans --rounds : durable
  combat.py effet QUI "Étourdi" --retirer
  combat.py sortir QUI                               fuite, reddition, inconscience
  combat.py                                          état complet, pour le MJ
  combat.py fin ["Résumé pour le journal"]

La vie exacte des adversaires reste côté MJ : le joueur voit « indemne », « blessé »…
Les blessures sont retirées de l'initiative si le jeu le prévoit.
"""
import argparse
import re
import sys

from commun import Campagne, Erreur, ecrire_json, lire_json, verifier_id
from fiche import ajuster, lire_champ, noter


class Combat:
    def __init__(self, c, nouveau=None):
        self.c, self.jeu = c, c.jeu
        dossier = c.scenario()
        self.public = dossier / "combat.json"
        self.secret = c.secrets / "scenarios" / dossier.name / "combat.json"
        self.vitale = self.jeu.manifeste.get("jauge_astre")
        jauge = self.jeu.manifeste.get("jauges", {}).get(self.vitale, {})
        if not jauge.get("max"):
            raise Erreur("Le jeu doit définir « jauge_astre » : une jauge de vie avec un maximum.")
        self.jauge = jauge
        self.d = lire_json(self.secret)
        if nouveau:
            if self.d:
                raise Erreur(f"Un combat est en cours : {self.d['titre']}. Le clore avec « combat.py fin ».")
            self.d = {"titre": nouveau, "round": 0, "tour": None, "combattants": []}
        elif not self.d:
            raise Erreur("Aucun combat en cours.")

    # ---------- Combattants ----------
    def trouver(self, ident):
        for x in self.d["combattants"]:
            if x["id"] == ident:
                return x
        raise Erreur(f"Combattant inconnu : {ident}. Présents : {', '.join(x['id'] for x in self.d['combattants']) or 'aucun'}.")

    def fiche(self, x):
        """(chemin, fiche) ; chemin None pour un figurant, dont la fiche minimale vit dans le combat."""
        return (None, x["fiche"]) if "fiche" in x else self.c.charger_fiche(x["id"])

    def vie(self, x):
        f = self.fiche(x)[1]
        return lire_champ(f, self.jauge["valeur"]), lire_champ(f, self.jauge["max"])

    def ajouter(self, ident, nom=None, camp=None, figurant=None, vie=None, nombre=1):
        presents = {x["id"] for x in self.d["combattants"]}
        if figurant:
            if not vie or vie < 1 or not 1 <= nombre <= 20:
                raise Erreur("Un figurant demande --vie, et --nombre entre 1 et 20.")
            verifier_id(ident)
            if ident == "pj" or self.c.fiche_connue(ident).exists() or (self.c.secrets / "pnj" / f"{ident}.json").exists():
                raise Erreur(f"« {ident} » a déjà une fiche : l'ajouter sans --figurant.")
            nouveaux = []
            for i in range(1, nombre + 1):
                f = {"nom": figurant if nombre == 1 else f"{figurant} {i}"}
                for champ in ("valeur", "max"):
                    o, (*parents, cle) = f, self.jauge[champ].split(".")
                    for p in parents:
                        o = o.setdefault(p, {})
                    o[cle] = vie
                nouveaux.append({"id": ident if nombre == 1 else f"{ident}-{i}", "nom": f["nom"],
                                 "camp": camp or "ennemi", "fiche": f})
        else:
            f = self.c.charger_fiche(ident)[1]
            connu = self.c.fiche_connue(ident).exists()
            if not connu and not nom:
                raise Erreur(f"Le joueur ne connaît pas {f['nom']} : donner --nom (ce qu'il voit), ou d'abord fiche.py reveler {ident}.")
            nouveaux = [{"id": ident, "nom": nom or f["nom"], "camp": camp or ("allié" if ident == "pj" else "ennemi"),
                         "masque": bool(nom)}]
        doubles = presents & {x["id"] for x in nouveaux}
        if doubles:
            raise Erreur(f"Déjà dans le combat : {', '.join(sorted(doubles))}.")
        for x in nouveaux:
            if self.vie(x)[1] is None:
                raise Erreur(f"{x['nom']} n'a pas de jauge {self.jauge['nom']}.")
            self.d["combattants"].append({**x, "initiative": 0, "effets": [], "sorti": False})

    # ---------- Déroulement ----------
    def initiative(self, x):
        """(initiative réelle, départage) : le jeu peut retirer les blessures et départager les égalités."""
        malus, departage = self.jeu.appeler("initiative", self.fiche(x)[1], defaut=(0, 0))
        return x["initiative"] + malus, departage

    def ordre(self):
        return sorted((x for x in self.d["combattants"] if not x["sorti"]), key=self.initiative, reverse=True)

    def nouveau_round(self, initiatives):
        for ident, n in initiatives.items():
            self.trouver(ident)["initiative"] = n
        if not self.ordre():
            raise Erreur("Plus personne ne combat : « combat.py fin ».")
        self.d["round"] += 1
        if self.d["round"] > 1:
            for x in self.d["combattants"]:
                for e in x["effets"]:
                    if e["rounds"]:
                        e["rounds"] -= 1
                x["effets"] = [e for e in x["effets"] if e["rounds"] != 0]
        # L'ordre se fige au début du round : une blessure compte à partir du suivant.
        self.d["ordre"] = [x["id"] for x in self.ordre()]
        self.d["tour"] = self.d["ordre"][0]

    def suivant(self):
        if not self.d["round"]:
            raise Erreur("Commencer par « combat.py round QUI=N … ».")
        ordre = self.d["ordre"]
        reste = ordre[ordre.index(self.d["tour"]) + 1:] if self.d["tour"] else []
        self.d["tour"] = next((i for i in reste if not self.trouver(i)["sorti"]), None)

    def modifier_vie(self, ident, delta):
        x = self.trouver(ident)
        chemin, f = self.fiche(x)
        ajuster(self.jeu, f, self.vitale, delta)
        if chemin:
            ecrire_json(chemin, f)
        if self.vie(x)[0] == 0 and ident != "pj":
            x["sorti"] = True

    def effet(self, ident, texte, rounds=None, retirer=False):
        x = self.trouver(ident)
        reste = [e for e in x["effets"] if e["texte"].lower() != texte.lower()]
        if retirer and len(reste) == len(x["effets"]):
            raise Erreur(f"{x['nom']} n'a pas l'effet « {texte} ».")
        if rounds is not None and rounds < 1:
            raise Erreur("--rounds : au moins 1.")
        x["effets"] = reste if retirer else [*reste, {"texte": texte, "rounds": rounds}]

    # ---------- Enregistrement ----------
    def etat_visible(self, x):
        v, m = self.vie(x)
        if v == 0:
            return "hors de combat"
        if x["sorti"]:
            return "sorti du combat"
        return "indemne" if v >= m else "blessé" if v * 2 > m else "mal en point"

    def enregistrer(self):
        ecrire_json(self.secret, self.d)
        rang = {i: n for n, i in enumerate(self.d.get("ordre", []))}
        visibles = sorted(self.d["combattants"], key=lambda x: (x["sorti"], rang.get(x["id"], 99)))
        # Numéros neutres : l'identifiant d'un PNJ masqué trahirait son identité.
        cles = {x["id"]: x["id"] if self.c.fiche_connue(x["id"]).exists() and "fiche" not in x and not x.get("masque") else f"c{n}"
                for n, x in enumerate(self.d["combattants"], 1)}
        ecrire_json(self.public, {
            "titre": self.d["titre"], "round": self.d["round"], "tour": cles.get(self.d["tour"]),
            "combattants": [{"id": cles[x["id"]], "nom": x["nom"], "camp": x["camp"], "etat": self.etat_visible(x),
                             "effets": x["effets"], "sorti": x["sorti"]} for x in visibles]})

    def fin(self, resume):
        self.secret.unlink()
        self.public.unlink(missing_ok=True)
        if resume:
            noter(self.c, self.c.scenario(), resume)

    def afficher(self):
        print(f"{self.d['titre']} - round {self.d['round'] or 'pas commencé'}")
        rang = self.d.get("ordre", [])
        for x in sorted(self.d["combattants"], key=lambda x: (x["sorti"], rang.index(x["id"]) if x["id"] in rang else 99)):
            v, m = self.vie(x)
            alerte = self.jeu.appeler("presentation", self.fiche(x)[1], defaut={}).get("alerte")
            details = [f"init. {self.initiative(x)[0]}", f"{self.jauge['nom']} {v}/{m}", x["camp"], alerte,
                       *(e["texte"] + (f" ({e['rounds']} round)" if e["rounds"] else "") for e in x["effets"]),
                       x["sorti"] and "SORTI"]
            print(f"{'->' if x['id'] == self.d['tour'] else '  '} {x['nom']} [{x['id']}] : " + ", ".join(d for d in details if d))
        if self.d["round"] and not self.d["tour"]:
            print("Round terminé : annoncer les actions, puis « combat.py round QUI=N … ».")


def principal():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")
    sp.add_parser("debut").add_argument("titre")
    s = sp.add_parser("ajouter")
    s.add_argument("qui")
    s.add_argument("--nom")
    s.add_argument("--camp", choices=["allié", "ennemi", "neutre"])
    s.add_argument("--figurant", metavar="NOM")
    s.add_argument("--vie", type=int)
    s.add_argument("--nombre", type=int, default=1)
    sp.add_parser("round").add_argument("initiatives", nargs="*", metavar="QUI=N")
    sp.add_parser("suivant")
    for nom in ("toucher", "soigner"):
        s = sp.add_parser(nom)
        s.add_argument("qui")
        s.add_argument("nombre", type=int)
    s = sp.add_parser("effet")
    s.add_argument("qui")
    s.add_argument("texte")
    s.add_argument("--rounds", type=int)
    s.add_argument("--retirer", action="store_true")
    sp.add_parser("sortir").add_argument("qui")
    sp.add_parser("fin").add_argument("resume", nargs="?")
    a = p.parse_args()
    k = Combat(Campagne("active"), nouveau=a.titre if a.cmd == "debut" else None)
    if a.cmd == "ajouter":
        k.ajouter(a.qui, a.nom, a.camp, a.figurant, a.vie, a.nombre)
    elif a.cmd == "round":
        initiatives = {}
        for x in a.initiatives:
            m = re.fullmatch(r"([a-z0-9-]+)=(-?\d+)", x)
            if not m:
                raise Erreur(f"Format attendu : qui=nombre, et non {x!r}.")
            initiatives[m[1]] = int(m[2])
        k.nouveau_round(initiatives)
    elif a.cmd == "suivant":
        k.suivant()
    elif a.cmd in ("toucher", "soigner"):
        if a.nombre < 0:
            raise Erreur("Nombre positif attendu.")
        k.modifier_vie(a.qui, -a.nombre if a.cmd == "toucher" else a.nombre)
    elif a.cmd == "effet":
        k.effet(a.qui, a.texte, a.rounds, a.retirer)
    elif a.cmd == "sortir":
        k.trouver(a.qui)["sorti"] = True
    elif a.cmd == "fin":
        k.fin(a.resume)
        print("Combat terminé.")
        return
    if a.cmd:
        k.enregistrer()
    k.afficher()


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Erreur as e:
        sys.exit(str(e))
