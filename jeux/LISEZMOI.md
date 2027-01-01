# Ajouter un jeu de rôle

Un jeu est un dossier `jeux/identifiant/`. Hemji, les outils et le site s'y adaptent sans modification. Le plus simple : demander à Claude « ajoute le jeu X », avec le livre de règles. `pathfinder/` et `in-nomine-satanis/` servent d'exemples complets.

| Fichier | Rôle | |
|---|---|---|
| `jeu.json` | Manifeste : nom, jauges, forme de la fiche, couleurs, style des portraits, livres, carte | obligatoire |
| `mj.md` | Pour Hemji : quoi lire, ton, jauges, commandes de dés, expérience. Garder une section « Ton », lue aussi par le chroniqueur, une section « Cadre » : ce que l'univers permet, et les dérives à éviter, et une section « Scénarios » : ce qu'on joue d'ordinaire dans ce jeu, comment cela finit, et ce qui est hors sujet. Ces trois sections sont rappelées à Hemji à chaque réponse | obligatoire |
| `regles/` | Règles rédigées à partir du livre | conseillé |
| `livres/LIVRE/PAGE.md` | Texte des livres, un fichier par page (`047.md`, numéro imprimé), cherché et lu par `outils/livre.py` (voir plus bas) | facultatif |
| `jeu.py` | Dés et contrôles propres au jeu | facultatif |
| `modeles.json` | Fiches types des adversaires et PNJ courants (voir plus bas) | conseillé |
| `pretires/NOM/` | `personnage.json` et `portraits/pj.jpg` | conseillé : sert de modèle de fiche |

## `jeu.json`

- `nom`, `style_portrait`, `style_lieu`, `style_carte` (en anglais, ajoutés à chaque description d'image), `requis` (champs exigés dans une fiche, en plus de `nom`).
- `clemence` : `{"defaut": "équilibré", "note": "…"}`. Ce que coûte une défaite (`clément`, `équilibré`, `rude`, textes dans `outils/commun.py`) si la campagne ne le dit pas, et ce que le jeu y ajoute.
- `jauges` : `{"sante": {"nom": "Santé", "valeur": "pv.actuels", "max": "pv.max"}}`. `valeur` et `max` sont des chemins dans la fiche. Options : `perte_bornee` (une perte trop grande s'arrête à zéro au lieu d'être refusée), `debordement` (chemin où compter la perte au-delà de zéro, pour des points de vie négatifs), `stable` (chemin d'un oui ou non : un soin arrête la chute, une blessure la relance), `cumul` (chemin du total gagné), `points` (`rond` ou `losange` : dessine la jauge en tête de fiche, si elle a un `max`).
- `portrait_selon` : `{"champs": ["race", "race_copiee"], "textes": {"Homme-Oiseau|Femme-Oiseau": "A bird-headed humanoid…"}}`, facultatif. Ce texte est mis en tête de chaque portrait, d'après la fiche ; `|` sépare des synonymes. Le premier champ devient exigé pour faire un portrait. Utile quand les personnages ne sont pas humains : sans cela, le générateur dessine un humain.
- `jauge_astre` : la jauge de vie, avec un `max`. Elle sert au suivi des combats et fait pâlir le disque de l'en-tête.
- `plan` : comment on se bat sur le plan d'un lieu (`combat.py plan`). Sans cette clé, le jeu est en `zones`.
  - `{"mode": "zones"}` : on est dans une pièce, sans mesure ; on passe d'une pièce à l'autre par une porte.
  - `{"mode": "cases", "case": 1.5, "unite": "m", "diagonales": "une-sur-deux", "vitesse": "vitesse", "vitesse_defaut": 9}` : 1 unité du plan = 1 case de 1,5 m. `diagonales` : `simple` (une case), `une-sur-deux` (une sur deux compte double) ou `interdites`. `vitesse` : chemin, dans la fiche, du déplacement par round (« 9 m » ou 9) ; `vitesse_defaut` pour qui n'en a pas. Sans aucune des deux, le déplacement n'est pas limité.
  - Choisir `cases` si le livre donne des distances et un déplacement en mètres, `zones` si le combat s'y raconte sans mesure. L'expliquer en une ligne dans `mj.md` : quel déplacement est compté, et ce que coûte une course (`combat.py deplacer … --max`).
  - `style`, dans l'un ou l'autre mode : l'aspect des plans. `sol` par défaut (un de ceux de `lieu.py --help` ; ceux dont `sols` ne donne pas les couleurs suivent la clarté de ses `dalles`), et des couleurs : `papier`, `hachure`, `encre`, `mur`, `joint`, `lisere` (bord des murs), `porte`, `montant`, `case` (où le personnage peut aller : à distinguer de `echec`, la couleur des ennemis), `cartouche` et `texte` (noms), `bois`, `bois_clair`, `pierre`, `pierre_claire`, `tissu`, `metal`, `feuille`, `feuille_claire`, `eau`, et `sols` (`{"dalles": [trois teintes, joints]}`). Sans `style` : un parchemin ; les valeurs par défaut sont en tête de `site/plan.js`.
- `rappels_temps` : `[{"jours": 7, "texte": "guérison"}]`, signalés au MJ quand le temps passe.
- `reperes` : `[{"mots": ["attaqu*", "tire sur"], "regles": ["Attaque : 1d20"]}]`. Quand le joueur écrit un de ces mots, les lignes de `regles/` qui commencent ainsi (sans `**` ni puce) sont jointes au message pour le MJ, quatre au plus. `*` accepte toutes les fins de mot. Préférer des expressions précises : « tire sur », pas « tire ». `"scores": ["Discrétion"]`, facultatif, y ajoute ce que vaut le personnage du joueur dans ces traits, lus par `valeur` ; un trait absent de sa fiche est passé sous silence. `"actions": ["tirer"]`, facultatif : les actions de `outils/actions.json` que ce repère couvre. Dans le site, le modèle choisi reconnaît l'action du message, et elle remplace alors les `mots` de tout repère qui a cette clé (vide : le repère ne sert plus qu'en secours). Sans la clé, les `mots` comptent toujours : à garder pour ce qui est propre au jeu. Les entrées de `regles/` (première case d'un tableau, nom en gras en début de ligne) sont reconnues sans rien déclarer, quand le joueur les nomme.
- `calendrier` : `{"mois": [["janvier", 31], …]}` si l'univers n'emploie pas nos mois. Années égales, journées de 24 heures.
- `noms` : libellés des clés, par exemple `{"dexterite": "Dextérité"}`.
- `theme` : `fond`, `panneau`, `trait`, `texte`, `discret`, `accent`, `perte`, et si besoin `succes` et `echec` (vert et rouge par défaut, pour les dés). `noir_et_blanc: true` : le site montre toutes les images de ce jeu en niveaux de gris, même si le générateur a glissé une couleur.
- `reserve` : `true` pour un jeu sous droits. Sur un site avec des comptes, seuls ceux choisis par un administrateur (« Mon compte », ou `python3 site/comptes.py ouvrir-jeu NOM JEU`) le voient ; sans compte, rien ne change.
- `livres` : `{"base": {"pdf": "chemin depuis la racine du projet", "pages": 312, "decalage": 4}}`. `decalage` = page imprimée moins page du PDF. Le premier livre est celui par défaut. Sert à `page_livre.py`, qui montre l'image d'une page, hors du site seulement.
- `carte` : `{"fichier": "carte.jpg", "titre": "…"}`. Sans elle, l'onglet disparaît.
- `essentiel` : ce que la page « En jeu » montre du personnage, à côté du plan ou de la scène. Sans cette clé, elle n'affiche que les jauges, les munitions et un lien vers la fiche.
  - `etat` : des lignes `[libellé, modèle]`, comme `["Défense", "{ca.totale}"]`.
  - `listes` : `{"titre", "champ"}`, où `champ` désigne des objets (`format`, `{nom}` par défaut, et `details`), des textes, ou des scores (triés, les meilleurs d'abord ; `signe` écrit `+8`). `nombre` limite la liste ; `"combat": true` la réserve aux combats.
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

## `modeles.json`

Des fiches types, pour que Hemji mette un adversaire en jeu en une commande et que `des.py` lise ses chiffres. Ce sont des points de départ : il peut les adapter, et en ajouter à une campagne. Sans ce fichier, tout marche encore, avec `--figurant NOM --vie N` et les valeurs données à la main.

```json
{"garde": {"nom": "Garde", "source": "Livre p. 120", "fiche": {
  "description": "Un garde en cuir clouté.", "pv": {"max": 6}, "armes": [{"nom": "Lance", "attaque": "+2", "degats": "1d8+1"}]}}}
```

- **Clé** : minuscules, chiffres et tirets. `nom` : ce que le joueur voit (« Garde 1 », « Garde 2 »). `source` : la page du livre, ou « modèle maison » si les chiffres sont inventés.
- **`fiche`** : les mêmes champs que les fiches du jeu (`pretires/`), sans `nom` ni valeurs courantes : chaque jauge qui a un `max` commence pleine. La jauge `jauge_astre` est indispensable. Y mettre ce que lisent `valeur`, `arme`, `cible` et `controler` de `jeu.py`, et le chemin `plan.vitesse` si le jeu est en cases.
- **`description`** : neutre, car le joueur la lit quand le PNJ est révélé.
- **Lesquels** : cinq à dix adversaires courants pour un personnage débutant, chiffres pris dans le livre. Inutile de viser la liste complète.
- **S'en servir** : `fiche.py modeles` les liste ; `combat.py ajouter garde --modele garde --nombre 3` pour un combat ; `fiche.py creer tobie --modele garde --nom "Tobie Rusk"` pour un PNJ nommé, rangé côté MJ. Avec les deux, `--avec pv.max=11` change une valeur simple du modèle ou remplit un champ de `requis`.
- **En ajouter à une campagne** : `fiche.py modele ID FICHIER.json` (même forme que ci-dessus, sans la clé ; `-` lit l'entrée standard). Rangé dans `secrets/JEU/CAMPAGNE/modeles.json`, il passe avant celui du jeu s'il a le même nom.
- **Depuis une source en ligne ou un bestiaire** : un script du jeu peut écrire ce JSON. Exemple : `pathfinder/wiki.py "Ogre" --modele`. Expliquer dans `mj.md` où Hemji trouve les chiffres d'un adversaire sans modèle.
- **Vérifier** : un test du jeu passe chaque modèle à `controler`, comme `test_modeles` dans les deux jeux.

## `livres/`

Le texte des livres, pour que Hemji y cherche ce que `regles/` ne dit pas, y compris dans le site, où les PDF ne sont pas envoyés. Rien à déclarer dans `jeu.json` : un dossier par livre suffit, de préférence du même nom que dans `livres` du manifeste.

- **Obtenir le texte** : `pdftotext -layout` si le PDF en contient. Sinon, reconnaissance de caractères avec Tesseract, dans Docker (voir plus bas), puis mise en Markdown. Il lit bien la prose, mal les tableaux.
- **Découper** : un fichier par page, nommé par le numéro imprimé, et non par celui du PDF. Pas de fichier pour les couvertures et les illustrations. Retirer les en-têtes et les numéros de page.
- **Structurer** : une ligne vide entre les paragraphes, qui sont l'unité de la recherche. Titres en `#`, seuls sur leur ligne : ils sont affichés avec le passage et comptent davantage. Tableaux en Markdown, sans ligne vide à l'intérieur.
- **Intitulés joints au paragraphe suivant** : `TABLE 26 : RÉINCARNATION`, et `ADHÉRENCE | physique | 1 PP` (nom en capitales, puis une barre).
- **Vérifier** : comparer les chiffres et les tableaux aux pages scannées, et les recouper avec `regles/`. Un signe moins perdu ou un 3 lu pour un 5 passe inaperçu.
- **Essayer** : `python3 outils/livre.py --jeu JEU` liste les livres, `python3 outils/livre.py --jeu JEU "mots"` cherche.

### Livre scanné : Tesseract dans Docker

Rien à installer, à part Docker et `pdftoppm` (poppler). Dans un dossier de travail hors du dépôt, avec `livre.pdf` :

```bash
printf 'FROM alpine:3.21\nRUN apk add --no-cache tesseract-ocr tesseract-ocr-data-fra\n' | docker build -q -t hemji-ocr -
```

```bash
mkdir -p images texte
```

```bash
seq -w 1 237 | xargs -P8 -I{} pdftoppm -r 300 -gray -png -f {} -l {} -singlefile livre.pdf images/p-{}
```

```bash
docker run --rm --network none -u "$(id -u):$(id -g)" -e OMP_THREAD_LIMIT=1 -v "$PWD/images:/in:ro" -v "$PWD/texte:/out" hemji-ocr sh -c 'cd /in; ls *.png | sed "s/.png$//" | xargs -P8 -I{} tesseract {}.png /out/{} -l fra --psm 3 --dpi 300'
```

- `237` : le nombre de pages (`pdfinfo livre.pdf`). `-P8` : le nombre de cœurs à occuper. Compter quelques secondes par page et par cœur.
- 300 points par pouce et `--psm 3` (colonnes trouvées seules) conviennent à une page sur deux ou trois colonnes. `--psm 1` demande en plus les données `osd`.
- Restent à faire : recoller les mots coupés en fin de ligne, retrouver les titres et les numéros imprimés, retirer les ornements lus comme du texte, et **relire les tableaux sur l'image**. Les jeux de caractères anciens trompent Tesseract (« rêve » lu « réve », « r7 » lu « 17 ») : corriger en masse, puis compter les mots pour vérifier.
- Si la numérotation se décale en cours de livre (pages de garde), déclarer dans `jeu.json` un livre par partie, avec le même PDF et son propre `decalage`. Exemple : les quatre parties de *Rêve de Dragon*.

Ces textes partent dans le navigateur des joueurs, scénarios compris, et sur GitHub si on les commite. Pour un livre sous droits, ajouter son dossier au `.gitignore`.

## `jeu.py`

Fonctions toutes facultatives. Sans ce fichier, seule la commande `des.py libre 2d6+1` existe.

- `commandes(sp, commun)` : ajoute des commandes à `des.py` (`argparse`). Chacune fixe `f`, une fonction qui reçoit les arguments et renvoie `(resultat, texte)`. `outils/commun.py` fournit `de`, `score`, `positif` et `Erreur`.
- `animation(commande, resultat)` : dés à faire rouler sur le site. `{"groupes": [{"nom", "faces", "des": [{"v": 14, "ok": true}], "texte"}], "verdict", "ton"}`. Tons : `reussite`, `triomphe`, `echec`, `desastre`, `neutre`. Pour une opposition, ajouter `gagnant` (le nom d'un des groupes) à un jet neutre : le site le montre réussi ou manqué du côté du PJ s'il y participe, sinon de `--qui`. Formes dessinées : d4, d6, d8, d10, d12, d20 ; les autres prennent celle du d10.
- Valeurs lues sur les fiches, pour que `des.py` les prenne lui-même (exemples dans les deux jeux) :
  - `COMMANDES_FICHE` : commandes concernées ; `COMMANDES_DEUX` : celles qui ont `--nom-a` et `--nom-b`.
  - `valeur(fiche, nom)` : `(nom exact, valeur)` d'un trait écrit sans chiffre après `--bonus`, `--trait`, `--a` ou `--b`. `commun.trouver_nom` aide à le retrouver.
  - `arme(fiche, nom)`, `acteur(fiche)`, `cible(fiche)` : arguments à ajouter pour `--arme`, pour celui qui agit et pour `--contre`. Ce que le MJ écrit l'emporte.
  - `perte(resultat)` : points de la jauge de vie à retirer à la cible.
  - Les fiches viennent du PJ, des PNJ (`tobie/Trait`) et du combat en cours (`garde-1/Trait`). Le nom écrit dans les jets est celui que le joueur connaît.
- Règles appliquées d'elles-mêmes par `outils/tactique.py`, qui explique ce qu'est une règle. Exemples dans les jeux publiés :
  - `ETATS`, `CAS` : règles des états d'un combattant (`combat.py effet`) et des situations dites avec `--cas`, `{"À terre": {"attaque": -2, "contre": 2}}`.
  - `situation(contexte)` : `[("moi" ou "lui", nom, règle)]` tirées de la distance, du plan, de l'arme. Lève `Erreur` si la règle interdit l'action ; `contexte.risque = (règle, [identifiants])` si elle provoque des ripostes.
  - `cible_affaiblie(contexte, regles)` : arguments à ajouter quand la cible se défend mal.
  - `genre(arme, distance)` : `melee` ou `distance`. `munitions(contexte)` : `(compteur, plein)` ou `None`. `adversaire(fiche, arme)` : arguments pour `combat.py jouer`.
  - `couts(arguments, resultat)` : `{jauge: points}` payés par celui qui agit. `consequences(contexte, fiche, resultat)` : écrit les suites sur la fiche de la cible, renvoie `(textes, [(état, rounds)])`.
  - `ALLONGE` (distance du corps à corps), `ACTIONS` (rappel pour `combat.py actions`), `RISQUE` (`(règle, phrase)` si s'éloigner permet une riposte), `RECUL` (comment s'éloigner sans riposte), `OPTIONS`, `MODS`, `COMMANDES_ATTAQUE`, `SURPRIS_AVANT_D_AGIR`.
- `agit(fiche)` : peut-il encore jouer son tour ? Par défaut, tant que sa jauge de vie n'est pas à zéro. `chute(fiche)` : phrases pour le MJ quand il tombe (ce qui lui reste, quoi lancer) ; « QUI » y devient son identifiant.
- `recuperer(fiche, r)` : ce que le temps rend (blessures, fatigue, pouvoirs), appelé par `temps.py avancer` et `tour.py --temps`. `r` (`outils/recuperation.py`) donne `minutes`, `repos`, `veille`, `nuits`, `alite`, `faveur`, et `r.periodes(nom, pas)` qui garde les minutes entamées ; `r.changer(jauge, n)` écrit, `r.jet(…)` montre un jet au joueur, `r.dire(…)` prévient le MJ. Les bonus de la fiche (`fiche.py recuperation`) s'ajoutent après ; un jet doit compter `r.mods` ([(nom, valeur)]), et `r.plafonds[jauge]` borne ce que les bonus peuvent rendre. `NUIT` : minutes d'une nuit complète (360 par défaut). `QUOTIDIENS` : expression régulière des compteurs renouvelés chaque nuit. Ne pas répéter dans `rappels_temps` ce qui est fait ici.
- Expérience : `jeu.json`, « experience » (`jauge`, `quand`, `max`, `secret`, `une_fois`, et `cases`, chacune avec `nom` et soit `points` et `fois`, soit `min` et `max`, soit `calcul`), lue par `outils/experience.py`. Pour une case `calcul` : `points_experience(fiche, case, valeur, participants, vaincus)` renvoie `(points, détail)`. `valeur_vaincu(fiche)` : ce que vaut un adversaire battu. `apres_experience(fiche)` : suites (niveau, réputation). `apprendre(fiche, arguments, resultat)` : expérience gagnée sur un jet du PJ.
- `presentation(fiche)` : `{"alerte": "texte", "reperes": {"jauge": {"5": "-2"}}}`.
- `initiative(fiche)` : `(malus, départage)`, ajouté à l'initiative donnée par le MJ, puis valeur qui tranche les égalités.
- `controler(fiche)` : liste des erreurs trouvées. Doit accepter une fiche de PNJ sans les champs réservés au PJ.

## Essayer un nouveau jeu

1. Écrire `test_jeu.py` à côté de `jeu.py` : dés imposés, cas limites du livre, modèles. Le lancer : `python3 -m unittest discover -s jeux/JEU`.
2. Créer une campagne d'essai dans des dossiers à part, sans toucher aux vraies parties : variables `JDR_DONNEES` et `JDR_SECRETS`, puis `outils/partie.py`.
3. **Plans** : choisir `plan` dans `jeu.json` (mode, `case`, `vitesse`, et un `style` accordé au `theme`). Dans la campagne d'essai, dessiner un lieu typique du jeu (`lieu.py --help`), le montrer en entier (`lieu.py plan ID --decouvrir tout`) et le regarder dans « Lieux » : noms lisibles, murs, portes et sols distincts. Y mettre le mobilier de l'univers : ce qui reste un simple bloc mérite un dessin dans `site/plan.js` (liste `MEUBLES`, et `lieu.py` qui la cite), sans rien de propre au jeu. Puis un combat dessus : `combat.py debut "Essai" --plan ID`, un déplacement, une attaque à distance.
4. Vérifier `fiche.py valider`, un jet lu sur la fiche, un combat avec un modèle, puis les pages « En jeu », « Scénarios » et « Mon personnage » du site.
