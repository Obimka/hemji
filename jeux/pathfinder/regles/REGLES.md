# Pathfinder, première édition : règles essentielles

Résumé rédigé à partir du wiki de https://www.pathfinder-fr.org (règles de Paizo Publishing, traduction Black Book Editions, licence OGL). Le détail, les sorts, les dons, les monstres et les objets se lisent **sur le site** :

```bash
python3 jeux/pathfinder/wiki.py "Boule de feu"               # une page
python3 jeux/pathfinder/wiki.py "Équipement daventurier" --autour corde
python3 jeux/pathfinder/wiki.py --chercher gobelin           # retrouver un titre
```

**[Interprétation]** signale un choix de maison, pas une règle du site.

## 1. Le principe

**1d20 + bonus ≥ DD** : réussite. On arrondit toujours à l'inférieur, sauf indication contraire.

- Modificateur d'une caractéristique : (valeur - 10) / 2, arrondi à l'inférieur. 8 : -1, 10 : 0, 14 : +2, 18 : +4.
- **1 et 20 naturels** : échec et réussite automatiques pour les **attaques, manœuvres et sauvegardes** seulement. Pas pour les compétences.
- Deux bonus de même type ne s'additionnent pas (on garde le meilleur), sauf esquive et circonstances. Les malus se cumulent.

| Difficulté | DD |
|---|---|
| Très facile / facile | 0 / 5 |
| Moyenne | 10 |
| Ardue | 15 |
| Difficile | 20 |
| Très difficile / héroïque | 25 / 30 |

## 2. Compétences

Bonus = rangs + caractéristique + 3 (si compétence de classe avec au moins un rang) + divers. Rangs maximum : le niveau. Le malus d'armure s'applique aux compétences de Force et de Dextérité.

- **Faire 10** : ni danger ni distraction ; on compte 10 au dé.
- **Faire 20** : vingt fois plus de temps, et rien à perdre en cas d'échec ; on compte 20.
- **Aider** : un test à 10 ou plus donne +2 à l'allié.
- **Test opposé** : celui qui agit doit dépasser l'autre. Pour la Discrétion, c'est l'observateur qui doit dépasser le résultat de celui qui se cache.
- Formation nécessaire (au moins un rang) : Art de la magie, Connaissances au-delà de DD 10, Dressage, Escamotage, Linguistique, Profession, Sabotage, Utilisation d'objets magiques.

| Compétence | Repères de DD |
|---|---|
| Perception | conversation 0, pas 10, voix basse 15, porte cachée 15, porte secrète 20 ; +1 par 3 m, +5 à travers une porte, +5 si distrait |
| Diplomatie (1 min) | hostile 25, inamical 20, indifférent 15, amical 10, + Charisme de la cible. Un cran, puis un de plus par tranche de 5. Une fois par 24 h et par personne ; inefficace en combat |
| Demander un service | même DD, conseil simple -5, aide longue +5, dangereuse +10, punissable +15 |
| Sabotage | serrure simple 20, moyenne 25, bonne 30, excellente 40 (+10 sans outils) ; piège 20 ou plus. Rater de 5 un piège le déclenche. Test de piège en secret |
| Premiers secours | stabiliser un mourant 15 |
| Discrétion | il faut un abri ou un camouflage ; -5 au-delà de la demi-vitesse |
| Bluff, Psychologie | opposés l'un à l'autre |
| Empathie sauvage (druide, rôdeur) | 1d20 + niveau + Charisme, comme la Diplomatie : animal domestique indifférent 15, sauvage inamical 20, + Charisme de l'animal. À 9 m au plus, environ une minute : ne calme pas un animal qui attaque. Pas de limite par jour |

Autres : page de chaque compétence sur le site.

## 3. Le combat

1. **Surprise** : ceux qui ont repéré l'adversaire jouent un round de surprise, avec une seule action simple ou de mouvement.
2. **Initiative** : 1d20 + Dextérité + dons, **une fois** pour tout le combat. À égalité, le meilleur bonus.
3. Tant qu'on n'a pas agi, on est **pris au dépourvu** : pas de Dextérité à la CA.

Un round dure 6 secondes. À son tour : une action **simple** et une de **mouvement** (ou deux de mouvement), ou une action **complexe**. En plus : une action rapide, des actions libres, et un **pas de placement** d'1,50 m si on ne s'est pas déplacé autrement.

| Simple | Mouvement | Complexe |
|---|---|---|
| Attaquer une fois, lancer un sort, boire une potion, canaliser, aider, défense totale (+4 CA) | Se déplacer, dégainer, se relever, ramasser, ouvrir, recharger une arbalète légère | Attaque à outrance (toutes ses attaques), charge, retraite, courir, coup de grâce |

**Attaque** : 1d20 + bonus ≥ **CA** (10 + armure + bouclier + Dex + taille + divers).

- Corps à corps : bonus de base + Force + taille. Distance : bonus de base + Dextérité + taille, -2 par facteur de portée au-delà du premier, -4 si la cible est au contact d'un allié.
- **CA de contact** : sans armure, bouclier ni armure naturelle. **Dépourvu** : sans Dextérité ni esquive.
- **Critique** : si le dé est dans la zone de l'arme et touche, second jet identique. S'il touche aussi, les dégâts (dés **et** bonus) se lancent deux fois, trois fois… Les dés supplémentaires, comme l'attaque sournoise, ne se multiplient pas.
- Dégâts : Force entière à une main, une fois et demie à deux mains, moitié en main secondaire. Un coup au but fait au moins 1 dégât non létal.

| Situation | Effet |
|---|---|
| Prise en tenaille (allié à l'opposé) | +2 pour toucher |
| Attaquant plus haut que sa cible | +1 au corps à corps |
| Charge (ligne droite, 3 m au moins) | +2 pour toucher, -2 CA jusqu'au prochain tour |
| Attaquant à terre | -4 au corps à corps |
| Cible à terre | -4 CA au corps à corps, +4 à distance |
| Abri / abri partiel | +4 CA, +2 Réflexes / +2 CA, +1 Réflexes |
| Camouflage (pénombre, brouillard) / total | 20 % / 50 % de rater (`--rate`), pas d'attaque sournoise |
| Attaquant invisible | +2, et la cible perd sa Dextérité à la CA |
| Cible sans défense | -4 CA au corps à corps, Dextérité 0 (-5). Coup de grâce : critique automatique, puis Vigueur DD 10 + dégâts ou mort |
| Dégâts non létaux avec une arme ordinaire | -4 pour toucher |

**Attaque d'opportunité** : une par round, gratuite, contre qui **sort** d'une case contrôlée ou y fait une action imprudente : lancer un sort, tirer, boire, ramasser, se relever, attaquer à mains nues. Le pas de placement et la retraite (première case) l'évitent.

**Manœuvres** : 1d20 + **BMO** (base + Force + taille) contre **DMD** (10 + base + Force + Dex + taille). Bousculade, croc-en-jambe, désarmement, destruction, lutte, renversement, sale coup… Sans le don adapté, elles provoquent une attaque d'opportunité. Rater de 10 un croc-en-jambe ou un désarmement se retourne contre soi. Détail : page « Manœuvres offensives ».

## 4. Sauvegardes et états

**Vigueur** (Constitution), **Réflexes** (Dextérité), **Volonté** (Sagesse). DD d'un sort : 10 + niveau du sort + caractéristique du lanceur.

| État | Effet |
|---|---|
| À terre | voir ci-dessus ; se relever = mouvement, attaque d'opportunité |
| Agrippé | immobile, -4 Dex, -2 attaques et manœuvres |
| Aveuglé | -2 CA, sans Dex, 50 % de rater |
| Chancelant | une seule action, simple ou de mouvement |
| Ébloui | -1 attaque et Perception |
| Enchevêtré | demi-vitesse, -2 attaque, -4 Dex |
| Secoué | -2 attaques, sauvegardes, compétences, caractéristiques |
| Effrayé / paniqué | comme secoué, et fuit / lâche tout et fuit |
| Étourdi | lâche tout, n'agit pas, -2 CA, sans Dex |
| Fatigué / épuisé | -2 / -6 en Force et Dextérité ; ni course ni charge |
| Fiévreux | -2 à presque tout, dégâts compris |
| Hébété | n'agit pas |
| Nauséeux | seulement une action de mouvement |
| Paralysé, inconscient | sans défense |

## 5. Blessures et repos

- Au-dessus de 0 point de vie, aucune gêne.
- **0** : hors de combat. Une seule action, simple ou de mouvement ; une action simple coûte 1 pv.
- **En dessous de 0** : inconscient et **mourant**. À chaque tour, test de Constitution DD 10, moins ses points négatifs (20 naturel : réussite). Raté : 1 pv de moins. Réussi : stable.
- **Mort** quand les points négatifs atteignent la valeur de Constitution.
- On stabilise avec Premiers secours DD 15, le sort stabilisation, ou n'importe quelle guérison. Une heure après, même test pour se réveiller.
- **Dégâts non létaux** : comptés à part. Égaux aux pv actuels : chancelant ; supérieurs : inconscient. Ils partent de 1 par heure et par niveau, et toute guérison en ôte autant.
- **Nuit de 8 h** : pv rendus = niveau (le double pour un jour et une nuit au lit), 1 point par caractéristique affaiblie.

## 6. Magie

- Un **emplacement** de sort par sort lancé. Les sorts de niveau 0 sont illimités. Prêtre, druide, magicien, paladin et rôdeur **préparent** leurs sorts le matin (une heure) ; barde et ensorceleur choisissent sur le moment.
- Un prêtre bon peut changer un sort préparé (ni oraison ni sort de domaine) en sort de **soins** du même niveau ou moins.
- Lancer un sort au contact d'un ennemi provoque une attaque d'opportunité, sauf **sur la défensive**.
- **Concentration** : 1d20 + niveau de lanceur + caractéristique de magie.

| Cas | DD |
|---|---|
| Sur la défensive | 15 + 2 x niveau du sort |
| Blessé pendant l'incantation | 10 + dégâts + niveau du sort |
| Agrippé | 10 + BMO adverse + niveau du sort |
| Enchevêtré | 15 + niveau du sort |
| Secoué par le transport | 10 + niveau du sort |

- **Résistance à la magie** : 1d20 + niveau de lanceur ≥ RM.
- Magie profane en armure : risque d'échec, en pourcentage.

## 7. Points héroïques (règle facultative, conseillée en solo)

Un au départ, un par niveau, d'autres pour un exploit ou un chapitre accompli. Maximum 3. Un par round au plus :

- +8 à un d20 **avant** de lancer, +4 **après** ;
- relancer un d20 et garder le second ;
- une action simple ou de mouvement de plus ;
- un indice du MJ ;
- **deux points** : tromper la mort. Le personnage survit, mal en point (page « Points héroïques »).

## 8. Rencontres, expérience et trésor

PX totaux d'une rencontre selon son facteur de puissance (FP) :

| FP | 1/4 | 1/3 | 1/2 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PX | 100 | 135 | 200 | 400 | 600 | 800 | 1 200 | 1 600 | 2 400 | 3 200 | 4 800 |

Ces PX se partagent entre les participants. Deux créatures identiques : FP +2 ; trois, +3 ; quatre, +4.

| Niveau | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| PX (progression rapide) | 1 300 | 3 300 | 6 000 | 10 000 | 15 000 | 23 000 | 34 000 | 50 000 | 71 000 |

**Pour un joueur seul [Interprétation]** : les règles de rencontre supposent quatre personnages.

| Rencontre | Un PJ seul de niveau N | PJ et un compagnon |
|---|---|---|
| Facile | FP N - 4 | FP N - 3 |
| Moyenne | FP N - 3 | FP N - 2 |
| Dangereuse | FP N - 2 | FP N - 1 |
| À fuir | FP N ou plus | FP N + 1 ou plus |

En dessous de FP 1, on descend dans l'ordre 1/2, 1/3, 1/4, 1/6, 1/8. Au niveau 1, seul : **un gobelin** (FP 1/3) est déjà un adversaire sérieux. Éviter les groupes : le nombre d'actions tue plus que le FP. Négocier, contourner ou piéger rapporte autant de PX que vaincre.

**Trésor** : équipement des adversaires, revendu à moitié prix. Pages « Rencontres » et « Argent et richesse ».

## 9. Passer un niveau

Dans l'ordre : caractéristique (+1 aux niveaux 4, 8, 12…), aptitudes de la classe, points de vie (dé de vie, ou sa moyenne arrondie au-dessus **[Interprétation]**, + Constitution), rangs de compétence (classe + Intelligence), +1 pv ou +1 rang de prédilection, don aux niveaux impairs, sorts, un point héroïque. Tableau de la classe : `wiki.py "Roublard"`. Puis `fiche.py valider`.
