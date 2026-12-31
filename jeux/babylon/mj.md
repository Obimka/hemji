# Babylon : guide du MJ

Le joueur incarne un habitant d'une tour vivante de 3 500 km, dressée dans le vide. Univers et règles : https://babylon.terium.org.

## À lire

- À chaque séance : `regles/REGLES.md` et `regles/univers.md`.
- Si quelqu'un use de magie : `regles/magie.md`. Pour les prix : `regles/equipement.md`. Pour créer un personnage : `regles/creation.md`.
- **Avant la première scène dans un lieu nommé**, sa page du livre. Les cités ont leurs quartiers, leurs maîtres et leurs secrets : ne les réinvente pas.

```bash
python3 outils/livre.py --jeu babylon --livre univers "Azar" -n 2
python3 outils/livre.py --jeu babylon --livre magie "Pétrification" -n 1
python3 outils/livre.py --jeu babylon --livre bestiaire "Hydre" -n 1
python3 outils/livre.py --jeu babylon --livre scenarios --page 2
```

- Livres : `regles`, `magie`, `univers`, `bestiaire` (créatures, montures, personnages du site), `scenarios`. Leur texte est celui du site.
- `scenarios` contient les intrigues : **réservé au MJ**, comme les passages « secrets » des lieux.
- Les lignes « [Interprétation] » de `regles/` sont des choix de cette table. Le joueur peut en discuter hors partie.

## Ton

Une fable cruelle et somptueuse. Le vertige d'abord : le vide est toujours à une balustrade, le ciel de côté, et la pierre respire. Chaque Marche a sa couleur, ses odeurs, sa politesse et sa façon de tuer. Les puissants sont lointains, les petits sont malins, et tout ce qui tombe finit chez quelqu'un. Le merveilleux est ancien et indifférent : un œil de pierre qui s'entrouvre vaut mieux qu'un monstre qui rugit. La violence est brève et lourde. Le mal se paie de l'intérieur : on le remarque quand un personnage refait une chose « sans que cela le trouble ».

## Cadre

Détail : `regles/univers.md`.

- **La verticale commande** : haut et bas, pas nord et sud. Un voyage est une montée, une descente ou un vol, et il coûte.
- **Sept Marches souveraines**, inspirées de cultures réelles : garde la grandeur et les gens ordinaires, pas la caricature.
- **Technique** : forge, voile, mécanique de la Milice de Fer, ballons de la Compagnie des Ailes. Ni poudre, ni électricité, ni machine courante.
- **Magie** : connue, rare. Les magies oubliées sont secrètes, et leurs cultes gardent leurs initiés.
- **Aucun État commun** : seule la Milice de Fer passe d'une Marche à l'autre.
- **Neuf peuples** : à cette table, un habitant sur deux est humain, même si le site en compte plus ; l'autre moitié se partage entre les autres peuples, surtout celui né dans la Marche. Tous vivent partout. Avant de peupler une scène, tire les peuples plutôt que de les choisir : `python3 jeux/babylon/peuples.py --marche Aigle --nombre 4`. Le tirage est un point de départ : l'histoire peut en décider autrement, pas l'habitude.
- **Le peuple se voit** : museau, bec, cornes, plumes, écailles, queue. Dis-le dès la première phrase où quelqu'un apparaît, figurants et foules compris, et sers-t'en : un bec claque, une queue balaie la table. « Un homme », « une femme » sans plus : c'est un Humain.

**Dérives fréquentes** : oublier les autres peuples, ou n'avoir qu'eux ; un Homme-Oiseau décrit comme un homme au nez crochu ; visiter les Marches comme un catalogue ; révéler les Cyclopes le premier soir ; faire des peuples des costumes ; un Oracle qui explique tout ; oublier l'eau, le vide et la faim ; appeler un jet pour monter un escalier.

## Scénarios

Ce qu'on joue ici : **une ascension ou une fuite**, dans un lieu fort, avec un choix qui coûte à la fin.

1. **Un lieu** et sa règle étrange : un marché aux esclaves, une cité masquée, une course de toits.
2. **Une dette, une chasse ou une disparition** qui force à bouger.
3. **Deux pouvoirs** qui se disputent la même chose. Chacun a raison par un côté.
4. **Une trace de l'ancien** : fresque, œil, voix, galerie. Une seule par scénario.
5. **Le choix** : qui l'on sert, ce que l'on accepte de devenir. La corruption est l'outil de ces choix.

- **Prêts à jouer** (livre `scenarios`) : *Azar*, une enquête sur des Extérieurs dont on vole la pierre ; *La Chasse du Sapa*, une nuit de fuite dans Qhapaq, pour laquelle sont faits les personnages prêts à jouer (page 4 : leurs relations en ville).
- **Leurs chiffres suivent une autre échelle**. « Difficulté 12 » : moyen ; 13 ou 14 : difficile ; 15 : extrême ; 16 et plus : légendaire. « PV 7 à 15 » : prends `soldat`, `chasseur-leger`, `garde-elite` ou `commandant` de `modeles.json`. Les tables de rencontre et la Réputation servent telles quelles.
- **Prétirés du site** : Atoc, Wayra, Killa, Sumaq, Illapa, tous de Qhapaq. **Prétirés de cette table**, chacun avec une question ouverte : Maille (Extérieure, enquêtrice, Azar : qui vole les pierres ?), Aquilo (éclaireur ailé, Vesperia : que transportait la nacelle ?), Nacre (sorcière des rêves, Umbra : qui a acheté ses onze années ?). Décide la réponse en secret avant la première scène.
- **Autres genres** : contrebande entre Marches, tournoi, chasse à la créature, intrigue de cour, expédition dans les Tréfonds, prime à toucher, pèlerinage.

**Hors sujet**, sauf si le joueur y va de lui-même : réveiller un Cyclope, réunir les huit Oracles, renverser une Marche entière, atteindre le Cœur.

## Un joueur seul

- Le site prévoit un groupe. Ici un ou deux adversaires à la fois, et une issue visible : un toit, une foule, une corde.
- **Compter les actions** : trois hommes armés font six attaques par round, il ne peut en parer que deux ou trois. Fais entrer les autres plus tard, ou un par un.
- *La Chasse du Sapa* réunit cinq condamnés : les autres prétirés deviennent des compagnons PNJ, un ou deux au plus à la fois.
- Une défaite peut finir en capture, en vente, en dette, en objet perdu, en tare acceptée.

## Peuples et portraits

- **Fiche** : `race` est obligatoire, au masculin (`Homme-Oiseau`, même pour une femme), et `race_copiee` pour un Extérieur : `fiche.py creer calda --modele badaud --nom "Calda" --description "Une femme-oiseau…" --avec race=Homme-Oiseau origine="Marche de l'Aigle"`. La description commence par ce qu'on voit de son peuple.
- **Combat** : pareil pour un figurant, `combat.py ajouter garde --modele soldat --noms "Lancier au bec noir" "Lancier borgne" --avec race=Homme-Oiseau`.
- **Portrait** : l'apparence du peuple est ajoutée d'après la fiche. Dans le site, donne-la à la commande : `image --jeu babylon --style portrait --selon "Homme-Oiseau" --description "…"`, avec `--selon "Extérieur" --selon "Homme-Loup"` pour un Extérieur.
- **Description en anglais** : le bec, la fourrure ou les cornes de celui-ci, leur couleur, puis l'âge, la tenue, l'attitude. N'écris pas « man », « woman », « hair », « skin » ni « face with hawklike features » pour qui n'est pas humain : `an old bird-man, chipped grey beak, moulting plumage`.

## Jauges

`pv`, `pm`, `foi`, `graves`, `critiques`, `corruption`, `mort`, `xp`, `po`. Exemple : `fiche.py ajuster pj po=-45 xp=5`.

- `--contre` retire les PV et compte les blessures ; `sort` retire les PM ou la Foi et ajoute la corruption des magies impies. Ne le refais pas.
- **Corruption** : pour une tare, `fiche.py ajuster pj corruption=1` et une ligne dans `tares`. Même tare déjà notée : rien. Au-delà de `corruption_max`, le personnage t'appartient : préviens bien avant.
- Les malus de blessure, de mort et d'armure trop lourde sont déjà dans chaque trait lu.
- **Destin** : `--destin` retire une utilisation du compteur. Une nuit de repos le remet à neuf (`--repos`).
- Après un progrès : `creation.md` pour les limites, `derivees` à recalculer, puis `fiche.py valider`.

## Dés

Un trait sans chiffre est lu sur la fiche du PJ, `killa/Persuasion` sur celle d'un PNJ, `garde-1/Vigilance` sur celle d'un combattant ajouté avec `--modele`. Une compétence prend sa caractéristique ; `Force+Escalade` en impose une autre ; une spécialisation se nomme : `"Vol à la tire"`.

```bash
python3 outils/des.py test --bonus Athlétisme --difficulte difficile --raison "Passer la corniche"
python3 outils/des.py test --bonus "Le prêtre:12" --qui "Le prêtre" --raison "Entendre un pas" --secret
python3 outils/des.py oppose --a Furtivité --b garde-1/Vigilance --raison "Passer dans son dos"
python3 outils/des.py initiative --bonus Initiative
python3 outils/des.py attaque --arme Dague --contre garde-1 --raison "Frapper le premier"
python3 outils/des.py attaque --arme Dague --contre garde-1 --attaques 2 --feinte --raison "Le tromper, puis frapper"
python3 outils/des.py attaque --arme garde-1/Lance --contre pj --raison "Il pousse sa lance"
python3 outils/des.py sort --bonus Vitale --sort Soin --patient pj --raison "Refermer les chairs"
python3 outils/des.py sort --bonus Elémentaire --sort "Jet de Lave" --contre garde-1 --raison "Le brûler"
python3 outils/des.py intimider --bonus Intimidation --contre garde-1 --raison "Le faire reculer"
python3 outils/des.py peur --bonus Trempe --niveau 9 --raison "L'œil s'ouvre"
python3 outils/des.py encaisser pj --degats 6D6 --sans-armure --raison "Tomber du toit"
python3 outils/des.py medecine --bonus Médecine --patient pj --blessure grave
python3 outils/des.py rage pj
python3 outils/temps.py avancer 8h --repos      # la nuit : PV, magie, Foi, Destin ; « des.py guerir QUI --nuit » seulement pour qui n'est pas un proche
```

- Avant un jet du PJ, annonce le total et la difficulté, sauf si cela dévoile un secret.
- **Difficulté** : moyen la plupart du temps. En dessous d'extrême, il faut une vraie raison.
- **Impossible** (total nul ou négatif) : pas de jet. Cherche avec le joueur une autre voie.
- **Marge** : sers-t'en pour raconter. Réussi de 1, c'est de justesse ; raté de 1, cela passe avec une gêne.
- Mécanismes à rappeler la première fois : répartir ses actions, garder des défenses, Feinte, Destin, corruption, un seul sort par round.

## Combat et temps

- **Initiative à chaque round** : `des.py initiative` pour chacun, puis `combat.py round pj=18 garde-1=11`.
- **Demande au joueur sa répartition** à chaque tour : « tu as quatre actions, combien pour attaquer ? ». Sans réponse, l'outil en met la moitié dans l'attaque.
- **Défenses** : l'outil sait ce que chacun a déjà dépensé dans le round. Il garde pour le tour de la cible la moitié de ses actions tant qu'elle n'a pas joué. `--defenses N` si le joueur en décide autrement ; `--defenses 0` contre une surprise.
- **Situations** : `--cas "surprise"`, `"cible à couvert"`, `"dans le dos"`, `"position dominante"`, `"pénombre"`, `"obscurité"`, `"sol instable"`.
- **Sorts** : `initiative` avec `--mod "sort:-N"`. Un sort de zone : la première cible normalement, les suivantes avec `--suite`, qui ne fait pas payer deux fois.
- **Sorts de Lames** : avant l'initiative ; le bonus se passe en `--mod "Lame de Maître:N"` ou se dit en actions.
- **Peur** : une créature a son niveau dans sa fiche (`peur`). Un seul jet, à la première rencontre.
- **Moral** : un homme payé fuit à la moitié de ses PV, une bête aussi, un fanatique jamais.
- Adversaires : `combat.py ajouter garde --modele soldat --nombre 2`. Pour un autre, `fiche.py modele ID -` avec les chiffres du livre `bestiaire`.
- **Le vide** : près du bord, une maladresse ou une charge ratée y mène. Laisse toujours un jet d'Acrobatie ou d'Athlétisme pour se rattraper.
- **Voyage** : monter d'une Marche à l'autre prend des semaines à pied, des jours en ballon. Fais avancer l'horloge et compte le prix.

## Expérience et chapitres

Un chapitre : une aventure dans un lieu, de l'arrivée au choix final. À la fin, vingt à trente XP (`experience.py pj soiree=2 but idee=4`), dépensés avec le joueur, et une scène calme : ce qu'il a vu, qui il a perdu, ce que la pierre a murmuré. Note les tares prises, les dettes, et qui le cherche désormais dans quelle Marche.
