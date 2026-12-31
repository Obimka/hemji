"""Règles utiles à ce que le joueur vient d'écrire, jointes au rappel de memoire.py. Réservé au MJ.

Deux déclencheurs, volontairement étroits : une recherche libre dans les livres sur une phrase de joueur ramène
surtout du bruit, et des passages de scénario.
- les « reperes » de jeu.json : des mots du joueur, les lignes de regles/ qu'ils appellent, et les traits du PJ à joindre ;
- le nom d'une entrée de regles/ (pouvoir, supérieur…), avec son texte complet si un livre en a la notice.
"""
import re

import livre

EXTRAIT = 700      # caractères par ligne de règle
NOTICE = 900       # caractères par notice du livre


def aplatir(texte):
    """« J'attaque, là ! » donne « j attaque la »."""
    return " ".join(re.findall(r"\w+", livre.simplifier(texte)))


def cellules(ligne):
    return [x.strip() for x in ligne.strip().strip("|").split("|")]


def entrees(jeu):
    """[(clé, nom ou "", texte)] de chaque ligne de regles/, sans balisage. Une ligne de tableau reprend ses en-têtes."""
    sortie = []
    for f in sorted((jeu.dossier / "regles").glob("*.md")):
        lignes, tete = f.read_text(encoding="utf-8").splitlines(), []
        for i, ligne in enumerate(lignes):
            nu = ligne.replace("**", "").strip()
            nom = ""
            if ligne.startswith("|"):
                if i + 1 < len(lignes) and re.match(r"\|[\s:|-]+$", lignes[i + 1]):
                    tete = cellules(nu)
                    continue
                if re.match(r"\|[\s:|-]+$", ligne):
                    continue
                cases = cellules(nu)
                nom = cases[0]
                nu = " ; ".join([nom, *(f"{t} : {x}" if t else x for t, x in zip(tete[1:], cases[1:]) if x)])
            elif not nu or nu.startswith("#"):
                continue
            else:
                nu = re.sub(r"^([-*>]|\d+\.)\s+", "", nu)
                m = re.match(r"\s*(?:- )?\*\*([^*]+)\*\*", ligne)
                nom = m[1] if m else ""
            nom = re.split(r"\s*[(;/=:,]", nom)[0].strip("°* ")
            sortie.append((f"{f.name}:{i}", nom, nu))
    return sortie


def appele(mots, dit):
    """Un des mots ou expressions est dans le message ; « attaqu* » accepte toutes les fins."""
    return any(re.search(rf"\b{aplatir(m)}{'' if m.endswith('*') else chr(92) + 'b'}", dit) for m in mots)


def textes(valeur):
    if isinstance(valeur, dict):
        valeur = list(valeur.values())
    if isinstance(valeur, list):
        return [t for v in valeur for t in textes(v)]
    return [valeur] if isinstance(valeur, str) else []


def nomme(nom, message, dit, fiche):
    """Le joueur parle-t-il de cette entrée ? « Vol » ou « Charme » sont aussi des mots ordinaires : un mot seul compte
    s'il est sur la fiche du PJ, ou écrit avec une majuscule ailleurs qu'en début de phrase."""
    plat = aplatir(nom)
    if len(plat) < 3 or not re.search(rf"\b{plat}\b", dit):
        return False
    if len(re.findall(r"\w{3,}", plat)) > 1 or plat in fiche:
        return True
    return any(aplatir(m[1]) == plat for m in re.finditer(r"(?<![.!?…«\"\n-])[ '’]+([A-ZÀ-ÝŒ][\w-]*)", message))


def notice(jeu, nom):
    """Le texte du livre dont l'intitulé est exactement ce nom : « ADHÉRENCE | physique | … »."""
    try:
        tous = livre.livres(jeu)
    except livre.Erreur:
        return ""
    for titre, pages in tous.items():
        for page, f in pages.items():
            for _, bloc in livre.passages(f.read_text(encoding="utf-8")):
                if livre.POUVOIR.match(bloc) and aplatir(bloc.split("|")[0]) == aplatir(nom):
                    return f"  Livre ({titre}, page {page}) : {couper(' '.join(bloc.split()), NOTICE)}"
    return ""


def couper(texte, maximum):
    return texte if len(texte) <= maximum else texte[:maximum].rsplit(" ", 1)[0] + "…"


def attendus(jeu, message):
    """Traits que l'action du message met à l'épreuve : là où la règle demande d'ordinaire un jet."""
    dit = aplatir(message)
    return list(dict.fromkeys(t for r in jeu.manifeste.get("reperes", []) if r.get("scores") and appele(r["mots"], dit) for t in r["scores"][:1]))


def du_trait(jeu, noms):
    """[(clé, texte)] des règles attachées à ces traits par les « scores » des reperes, pour les redire quand on les lance."""
    cherches, toutes, trouve = {aplatir(n) for n in noms}, None, {}
    for r in jeu.manifeste.get("reperes", []):
        if cherches & {aplatir(t) for t in r.get("scores", [])}:
            toutes = toutes or entrees(jeu)
            for debut in r["regles"]:
                trouve.update([(cle, couper(texte, EXTRAIT)) for cle, _, texte in toutes if texte.startswith(debut)][:1])
    return list(trouve.items())


def scores(jeu, message, fiche):
    """« Infiltration : 8 » : ce que vaut le PJ dans les traits que son action appelle (« scores » des reperes)."""
    dit, trouves = aplatir(message), {}
    for r in jeu.manifeste.get("reperes", []) if fiche else []:
        for trait in r.get("scores", []) if appele(r["mots"], dit) else []:
            try:
                nom, valeur = jeu.appeler("valeur", fiche, trait)
            except Exception:  # noqa: BLE001 : le PJ n'a pas ce trait, ou sa fiche est incomplète ; le reste du rappel compte plus
                continue
            trouves[trait] = f"{nom} : {valeur}"
    return list(dict.fromkeys(trouves.values()))


def utiles(jeu, message, fiche):
    """[(clé, nom ou "", texte)] des règles que le message appelle, les entrées nommées d'abord. `fiche` : celle du PJ, ou None."""
    dit, toutes, trouve = aplatir(message), entrees(jeu), {}
    sur_fiche = {aplatir(re.split(r"\s*\d", t)[0]) for t in textes(fiche)}
    for cle, nom, texte in toutes:
        if nom and nomme(nom, message, dit, sur_fiche):
            trouve[cle] = (nom, texte)
    for r in jeu.manifeste.get("reperes", []):
        if appele(r["mots"], dit):
            for debut in r["regles"]:
                for cle, _, texte in toutes:
                    if texte.startswith(debut):
                        trouve.setdefault(cle, ("", texte))
                        break
    return [(cle, nom, f"- {couper(texte, EXTRAIT)}") for cle, (nom, texte) in trouve.items()]
