# Ajouter un jeu de rôle

Un jeu est un dossier `jeux/identifiant/`. Hemji, les outils et le site s'y adaptent sans modification. Le plus simple : demander à Claude « ajoute le jeu X », avec le livre de règles. `pathfinder/` et `in-nomine-satanis/` servent d'exemples complets.

| Fichier | Rôle | |
|---|---|---|
| `jeu.json` | Manifeste : nom, jauges, forme de la fiche, couleurs, style des portraits, livres, carte | obligatoire |
| `mj.md` | Pour Hemji : quoi lire, ton, jauges, commandes de dés, expérience. Garder une section « Ton », lue aussi par le chroniqueur, et une section « Cadre » : ce que l'univers permet, et les dérives à éviter | obligatoire |
| `regles/` | Règles rédigées à partir du livre | conseillé |
| `jeu.py` | Dés et contrôles propres au jeu | facultatif |
| `pretires/NOM/` | `personnage.json` et `portraits/pj.jpg` | conseillé : sert de modèle de fiche |

## `jeu.json`

- `nom`, `style_portrait`, `style_lieu`, `style_carte` (en anglais, ajoutés à chaque description d'image), `requis` (champs exigés dans une fiche, en plus de `nom`).
- `jauges` : `{"sante": {"nom": "Santé", "valeur": "pv.actuels", "max": "pv.max"}}`. `valeur` et `max` sont des chemins dans la fiche. Options : `perte_bornee` (une perte trop grande s'arrête à zéro au lieu d'être refusée), `debordement` (chemin où compter la perte au-delà de zéro, pour des points de vie négatifs), `cumul` (chemin du total gagné), `points` (`rond` ou `losange` : dessine la jauge en tête de fiche, si elle a un `max`).
- `jauge_astre` : la jauge de vie, avec un `max`. Elle sert au suivi des combats et fait pâlir le disque de l'en-tête.
- `rappels_temps` : `[{"jours": 7, "texte": "guérison"}]`, signalés au MJ quand le temps passe.
- `calendrier` : `{"mois": [["janvier", 31], …]}` si l'univers n'emploie pas nos mois. Années égales, journées de 24 heures.
- `noms` : libellés des clés, par exemple `{"dexterite": "Dextérité"}`.
- `theme` : `fond`, `panneau`, `trait`, `texte`, `discret`, `accent`, `perte`, et si besoin `succes` et `echec` (vert et rouge par défaut, pour les dés).
- `livres` : `{"base": {"pdf": "chemin depuis la racine du projet", "pages": 312, "decalage": 4}}`. `decalage` = page imprimée moins page du PDF. Le premier livre est celui par défaut.
- `carte` : `{"fichier": "carte.jpg", "titre": "…"}`. Sans elle, l'onglet disparaît.
- `fiche.identite` et `fiche.resume` : modèles comme `"{age} ans"`, ignorés si une valeur manque.
- `fiche.blocs` : `{"titre": "…", "contenu": […], "pj": true}` (`pj` : caché pour les PNJ). Contenus possibles, avec `champ` et `titre` facultatif :

| `type` | Affiche |
|---|---|
| `scores` | un objet `{nom: valeur}` ; `marques` (champ contenant des clés) et `marque` (mot ajouté) |
| `liste` | une liste de textes |
| `objets` | une liste d'objets, avec `format`, `details` et `note` (modèles) |
| `valeurs` | des `lignes` `[libellé, valeur]` (modèles), sans `champ` |
| `texte`, `recit` | un texte |

Le site affiche aussi, dans tous les jeux : `nom`, `portrait`, `description`, `citation`, et pour les PNJ `relation`, `statut`, `lieu`. Les PNJ sont classés par `cercle` (`proche`, `allie`, `connaissance`, `adversaire`), puis par `importance` (5 à 1). Le PJ peut avoir des `possessions` (vaisseau, domaine) : voir `.claude/agents/hemji.md`.

## `jeu.py`

Fonctions toutes facultatives. Sans ce fichier, seule la commande `des.py libre 2d6+1` existe.

- `commandes(sp, commun)` : ajoute des commandes à `des.py` (`argparse`). Chacune fixe `f`, une fonction qui reçoit les arguments et renvoie `(resultat, texte)`. `outils/commun.py` fournit `de`, `score`, `positif` et `Erreur`.
- `animation(commande, resultat)` : dés à faire rouler sur le site. `{"groupes": [{"nom", "faces", "des": [{"v": 14, "ok": true}], "texte"}], "verdict", "ton"}`. Tons : `reussite`, `triomphe`, `echec`, `desastre`, `neutre`. Pour une opposition, ajouter `gagnant` (le nom d'un des groupes) à un jet neutre : le site le montre réussi ou manqué selon le côté de `--qui`. Formes dessinées : d4, d6, d8, d10, d12, d20 ; les autres prennent celle du d10.
- `presentation(fiche)` : `{"alerte": "texte", "reperes": {"jauge": {"5": "-2"}}}`.
- `initiative(fiche)` : `(malus, départage)`, ajouté à l'initiative donnée par le MJ, puis valeur qui tranche les égalités.
- `controler(fiche)` : liste des erreurs trouvées.
