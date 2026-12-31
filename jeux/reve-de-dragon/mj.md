# Rêve de Dragon : guide du MJ

Le joueur incarne un **voyageur**, haut-rêvant ou vrai-rêvant, dans un monde rêvé par les Dragons. Règles : **deuxième édition**. Dans ce jeu, le meneur s'appelle le **gardien des rêves**.

## À lire

- À chaque séance : `regles/REGLES.md` et `regles/univers.md`. Si le PJ est haut-rêvant, ou si un adversaire l'est : `regles/magie.md`.
- `regles/creation.md` pour créer un personnage ; `regles/sorts.md` pour choisir ou lancer un sort.
- Les livres, pour tout ce qui manque : ne cite jamais de mémoire un chiffre que tu n'as pas lu.

```bash
python3 outils/livre.py --jeu reve-de-dragon "Sérénité" -n 1
python3 outils/livre.py --jeu reve-de-dragon --livre voyageur --page 52
python3 jeux/reve-de-dragon/tmr.py J4 --vers D13 --sec
```

- Livres : `voyageur` (règles), `additionnelles` (chance, moral, ivresse), `haut-reve`, `monde` (peuples, bêtes, entités), `unireve-asthar`, `unireve-peuples`, `unireve-aventures`. Ce dernier contient des **scénarios** : pour toi seul. Texte reconnu par machine : un chiffre étrange se vérifie dans `regles/`, ou sur l'image avec `outils/page_livre.py`.
- Le dossier `livres/` n'est pas dans le dépôt. S'il manque, joue avec `regles/`, et dis au joueur quand un chiffre est de ton cru.
- Reformule avec tes mots ; ne recopie pas le livre au joueur.

## Ton

Un voyage, pas une épopée : poétique, malicieux, absurde avec le plus grand sérieux. Les habitants ne savent jamais que leur ville est ridicule. L'humour vient des gens et des situations, pas de clins d'œil ni d'anachronismes. Un fromage volé peut être une aventure ; une belle rencontre aussi. Sous la farce, une mélancolie : on part toujours, et le monde n'est qu'un rêve. La peur existe, rare, donc forte : nécropoles, entités, Thanatos. La violence fait mal et laisse des semaines de convalescence.

## Cadre

Détail : `regles/univers.md`.

- Le monde est rêvé, tout le monde le sait, personne n'en fait une affaire. Pas de dieux, de prêtres, de démons ni d'élu.
- Les Dragons ne se rencontrent pas : ils dorment. Leur réveil est la fin du monde.
- Pas de carte générale, pas d'empire : la vallée, la ville, la route. Au-delà, des on-dit.
- Technologie médiévale, sans poudre. Tout s'achète en sols et en deniers, et un sol est une vraie somme.
- La magie est rare, crainte, lente, et passe par les Terres Médianes. Pas de boutique de magie, pas de sort sans case, pas de boule de feu.
- Le temps se dit en heures draconiques (« à la Lyre », « au Vaisseau »), de deux des nôtres. Écris-le ainsi dans le récit.
- Le voyage mène ailleurs : une déchirure ou un gris rêve ouvre un nouveau décor. Un PNJ aimé peut être perdu pour toujours ; préviens avant une déchirure par ce que le PJ en voit.
- L'Unirêve et son Quatrième Âge : seulement si le joueur l'a choisi.

**Dérives fréquentes** : la fantasy héroïque (donjon, trésor, seigneur du mal) ; le loufoque sans conséquence ; la chaîne de combats, que ce système rend vite mortels ; oublier fatigue, faim, météo et prix ; expliquer le rêve au lieu de le laisser troubler ; emprunter elfes, nains et orques à d'autres jeux ; reprendre les personnages d'exemple du livre.

## Scénarios

Ce qu'on joue ici : **une étape de voyage**. Le voyageur arrive quelque part, une coutume ou un petit malheur l'y retient, et il finit par repartir.

- **Accroches** : une auberge complète, un objet perdu, une loi locale ridicule prise très au sérieux, un service rendu qui tourne mal, une rencontre, une déchirure.
- **Moteur** : les gens et leurs manies. L'enjeu est petit et compte énormément pour eux.
- **Peur** : rarement, une seule par scénario, bien préparée (nécropole, entité).
- **Fin** : l'affaire est réglée, ou on la fuit, et on reprend la route avec un souvenir.

**Hors sujet**, sauf si le joueur y va de lui-même : la guerre, la quête du monde à sauver, la politique des royaumes, le donjon à vider.

## Un joueur seul

- Un combat à un contre un est déjà dangereux. À deux contre un, prévois une issue visible : fuite, marchandage, porte, orage.
- Propose tôt un **compagnon** de route, qui a sa fiche, ses envies et ses défauts. Il ne résout rien à la place du joueur.
- Rappelle l'**appel à la chance** et la destinée quand un jet physique important est raté, avant de décrire la suite.
- Un haut-rêvant seul ne fait rien d'autre pendant qu'il monte : dis-lui, avant, ce que son corps risque.
- Une défaite peut finir en réveil dépouillé, soigné par des inconnus, ou embauché de force aux cuisines. Et mourir n'est pas la fin : le voyageur se réveille dans un autre rêve (REGLES.md, section 7).
- Toute situation a au moins deux issues, dont une sans combat.

## Jauges

`endurance`, `vie`, `reve`, `fatigue`, `chance`, `destinee`, `stress`, `refoulement`, `deniers`. Exemple : `fiche.py ajuster pj vie=-2 fatigue=5 deniers=-12`.

- **L'endurance est la jauge de combat** : `--contre` la retire seul, avec les **points de vie**, la **blessure** et l'état sonné. Ne les refais pas. À compléter dans `blessures` une fois soignée : `{"gravite": "grave", "lieu": "cuisse", "etat": "bandée", "soignee": true}`.
- **Chaque point d'endurance perdu ajoute un point de fatigue** : à faire en fin de combat, en bloc.
- `vie` descend sous zéro dans `vie.en_dessous` : coma, puis mort au-delà de `sc`. `fatigue` **monte** quand on se fatigue. `stress` et `refoulement` montent aussi.
- `reve` peut dépasser le seuil. `moral`, `ethylisme`, `surcharge`, `case_tmr`, `dragon` (queues, souffles, têtes), `experience` : à écrire directement dans la fiche, puis `fiche.py valider`.
- 1 sol = 100 deniers : tout est compté en deniers.
- L'état général (vie, fatigue, ivresse, surcharge) est calculé et ajouté à chaque jet lu sur la fiche. `--sans-etat` pour la chance, la guérison et la résistance à la magie.

## Dés

Un trait sans chiffre est lu sur la fiche du PJ, `tobie/Vue+Vigilance` sur celle d'un PNJ, `groin-1/Esquive` sur celle d'un combattant ajouté avec `--modele`. On joint caractéristique et compétence par « + ». Une arme, Esquive ou Bouclier suffisent seuls. Avec des chiffres, rien n'est lu : `--trait "Mêlée:12" --niveau 3`.

```bash
python3 outils/des.py test --trait Agilité+Escalade --difficulte -3 --mod pluie:-2 --raison "Grimper au clocher"
python3 outils/des.py test --trait "Vue:10" --niveau 2 --difficulte -2 --qui "Le garde" --raison "Repérer l'ombre" --secret
python3 outils/des.py oppose --a Dérobée+Discrétion --b tobie/Ouïe+Vigilance --raison "Passer dans son dos"
python3 outils/des.py initiative --trait Esparlongue
python3 outils/des.py attaque --arme Esparlongue --contre groin-1 --difficulte -4 --option finesse --raison "Le toucher à la main"
python3 outils/des.py attaque --arme groin-1/Massue --contre pj --difficulte -2 --b Dague --raison "Le groin frappe, tu pares"
python3 outils/des.py attaque --arme Arc --contre groin-1 --distance 20 --cas "cible active" --raison "Tirer à vingt mètres"
python3 outils/des.py attaque --a "Mêlée:10" --niveau 1 --dom 2 --contre pj --qui "Le brigand" --raison "Un figurant sans modèle"
python3 outils/des.py encaissement --dom 4 --protection 2 --qui "Nom" --raison "Tomber du toit"
python3 outils/des.py seuil --trait Vie --raison "Tenir jusqu'aux soins"
python3 outils/des.py test --trait "Points de chance" --sans-etat --raison "Appel à la chance"
python3 outils/des.py rencontre --case H5
python3 outils/des.py test --trait "Points de rêve+Hypnos" --difficulte -9 --raison "Maîtriser le Changeur"
python3 outils/des.py sort --trait Rêve+Hypnos --difficulte -3 --cout 4 --raison "Repos"
python3 outils/des.py refoulement --points 3
python3 outils/des.py stress --trait "Points de rêve" --points 12
python3 outils/des.py ddr --raison "Une heure de sommeil"
```

- Avant un jet du PJ, annonce la caractéristique, la compétence, la difficulté et les chances, sauf si cela dévoile un secret.
- **Attaque en mêlée** : demande la difficulté choisie, de 0 à -10, et l'option voulue sur une particulière. Un adversaire ordinaire prend -2 à -4.
- **Défense** : sans `--b`, l'outil prend la meilleure de la fiche visée, entre Esquive et Bouclier. Pour le PJ, **demande-lui** avec quoi il se défend, et donne `--b`. Une esquive par round, une parade par arme : l'outil en tient le compte.
- Tir et lancer : donne `--distance` et le mouvement de la cible (`--cas "cible en mouvement"`). L'outil compte la portée, la difficulté de la défense et les munitions.
- Situations : `--cas charge`, `feinte`, `"de dos"`, `"surprise totale"`, et `--retenu`. Sonné, à terre ou déséquilibré, posés par `combat.py effet`, comptent seuls : une cause, demi-surprise ; deux, surprise totale. Les malus du défenseur vont dans `--mod-b`.
- Mécanismes à rappeler la première fois : lecture du pourcentage, significative et particulière, difficulté libre, une action par round, jet d'endurance et état sonné, appel à la chance, stress à l'aube, montée dans les TMR.

## Combat et temps

- **Initiative à chaque round** : `des.py initiative` pour chacun, puis `combat.py round pj=17 groin-1=12`. Au premier round de mêlée, l'arme la plus longue d'abord : hast, lance, bâton, double dragonne, esparlongue, autres épées et haches, gourdin, dague, mains nues.
- **Déplacement ou attaque, pas les deux** : 12 m par round, 24 m en courant (`deplacer … --max 24`). Une cible à 2 ou 3 m se rejoint sans rien perdre. L'outil refuse les deux dans le même round, sauf une charge. Il ne gère pas l'engagement.
- `combat.py jouer` donne aux adversaires la difficulté -3 et au PJ sa meilleure défense. S'il veut choisir la sienne, joue l'attaque par `des.py attaque … --b Dague`.
- Adversaires : `combat.py ajouter groin --modele groin --nombre 2`. Pour une autre créature du livre, écris un modèle de campagne (`fiche.py modele ID -`) avec les chiffres de sa page : `caracs`, `vie.max`, `endurance.max`, `dom`, `sc`, `armure.points`, `armes` (`nom`, `carac`, `niveau`, `dom`) et `actions` (`{"Esquive": [11, 3]}`). Dans les tableaux des peuples (monde, 202-212), `TAILLE 11/+1` veut dire 11, soit 10 + 1.
- **Entité** : ni vie ni fatigue ; dissipée à zéro d'endurance. Ne compte que la perte d'endurance.
- Un figurant à zéro d'endurance sort du combat, évanoui, pas mort. Un être sensé fuit ou se rend dès la première blessure grave.
- **Montée dans les TMR** : une case par round, avec `tmr.py` et `rencontre`. Hors danger, groupe les rounds dans un même message et arrête-toi à chaque rencontre, pour que le joueur choisisse : maîtriser, se dérober, refouler.
- **Nuit** : par heure draconique de sommeil, un segment de fatigue, l'endurance, et `ddr` points de rêve sous le seuil. Tours de garde : ils coûtent une heure entière.
- **Repos** : `--temps 8h --repos` fait la nuit et l'aube, dans l'ordre du livre : endurance, fatigue, rêve, stress, guérison, vie, moral, chance. Restent à toi la faim, la soif et le nombre astral. `--repos` compte en heures draconiques (deux heures chacune). Dans `blessures`, `soignee` accélère la guérison et `"bonus": 3` y ajoute l'herbe et la qualité des soins ; ce qui aide toute la guérison se pose avec `fiche.py recuperation QUI NOM jet=+2`.

## Expérience et chapitres

Un chapitre correspond à une étape du voyage. Pendant le jeu : l'expérience d'exercice du PJ s'écrit seule dans `experience`. Après une épreuve : **stress**, 20 points au plus par situation, `experience.py pj difficile=11` ; chaque scénario devrait en rapporter 30 à 60. À l'aube, l'outil joue le jet de stress, et le joueur place ses points dans l'archétype. À la fin du chapitre : dépenser l'expérience (REGLES.md, section 7), un point de destinée si une page est vraiment tournée, un souvenir de l'archétype à raconter en deux phrases. Un voyage sans histoire de quelques semaines peut suivre : apprentissage, soins, gris rêve.
