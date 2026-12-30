# Rêve de Dragon, 2e édition : règles essentielles

Résumé rédigé à partir du livre de Denis Gerfaud. Le numéro entre parenthèses est la page imprimée ; le texte se lit avec `python3 outils/livre.py --jeu reve-de-dragon "mots"`. Règles 1 à 8 : livre du voyageur ; 9 : règles additionnelles. Magie : `magie.md` et `sorts.md`. **[Interprétation]** signale un choix de maison.

## 1. Le principe (16-20)

Un jet : **caractéristique, compétence, difficulté**. Ajustement = niveau de compétence + difficulté + état général + conditions. On tire 1d100, égal ou inférieur au pourcentage : réussi. `des.py` calcule tout.

- Pourcentage : caractéristique × (ajustement + 10) / 2. À -9, la moitié de la caractéristique ; à -10, le quart. Un point d'ajustement vaut donc une demi-caractéristique.
- De -11 à -16 : seul un 01 réussit, et les échecs totaux deviennent la règle. Au-delà de -16, tout jet est un échec total.
- Au-dessus de 100 % : seul un 00 échoue, sans gravité.

| Résultat | Quand | Points de tâche | Points de qualité |
|---|---|---|---|
| Réussite particulière | le cinquième des chances | +3 | +2 |
| Réussite significative | la moitié des chances | +2 | +1 |
| Réussite normale | le reste | +1 | 0 |
| Échec | | 0 | -2 |
| Échec particulier | le haut des échecs | -2 | -4 |
| Échec total | tout en haut | -4, et -1 aux jets suivants | -6 |

| Difficulté | Ajustement |
|---|---|
| Très facile | +5 et plus |
| Facile | +2 à +3 |
| Normale | 0 |
| Un peu difficile | -1 à -2 |
| Difficile | -3 à -5 |
| Très difficile | -6 à -8 |
| Presque impossible | -9 à -10 |

- **Tâche longue** : fixer un total de points de tâche et une durée par jet (crocheter, soigner, réparer).
- **Œuvre** (cuisine, musique, dessin, objet) : qualité = niveau + points de qualité ; 0 passable, +3 plutôt mieux, +5 très bien. Reproduire une œuvre : difficulté égale à sa qualité.
- **Jet en opposition** : le plus actif joue ; s'il échoue, l'autre joue avec la difficulté inverse. `des.py oppose` pour la discrétion, le mensonge, le vol à la tire.
- **Force contre force** : les caractéristiques se comparent ; chaque point d'écart vaut ±1, sur une base de 10. **[Interprétation]**
- Une compétence absente vaut le niveau de base de sa famille : -4 générale, -6 mêlée, -8 particulière, tir et lancer, -11 spécialisée et connaissance. À **-11**, on ne peut pas s'en servir.

## 2. Le temps et l'effort

- Le jour a **douze heures**, chacune de 120 de nos minutes : Vaisseau (aube), Sirène, Faucon, Couronne (midi), Dragon, Épées, Lyre (crépuscule), Serpent, Poisson-Acrobate, Araignée (minuit), Roseau, Château-Dormant. Dans ce projet, le Vaisseau va de 6 h à 8 h, et ainsi de suite. **[Interprétation]**
- Un round dure 6 secondes. « Une heure », dans le livre, est une heure draconique.
- **Marche** : une heure draconique coûte autant de points de fatigue que l'allure (1 lente, 2 normale, soit environ 8 km, 3 rapide), davantage en terrain difficile (41-42).
- **Fatigue** : le compteur contient deux fois l'endurance, en douze segments. Malus : 0, puis -1 au quart, jusqu'à -7. L'outil lit `fatigue.cochees` et le calcule.
- Coût en fatigue : une heure de veille ou d'étude 1, de travail modéré 2, d'effort épuisant 2 à 6. **Chaque point d'endurance perdu ajoute un point de fatigue.**
- **Sommeil** : chaque heure pleine efface le segment entamé (« 1 segment »). Une nuit : quatre heures draconiques.
- **Faim et soif** : par jour, `sust` points de nourriture et autant d'eau ; un repas vaut environ 1 point. En manquer coûte de l'endurance (32-34).
- **Surencombrement** : un point de malus par point porté au-delà de l'encombrement, à écrire dans `surcharge`.
- **Ivresse** : à écrire dans `ethylisme` ; jet de Constitution à chaque dose (additionnelles, 90).

## 3. Se battre (60-68)

Round : déclarations, magie, tir, lancer, mêlée, mouvements, santé. **On ne se déplace pas et on n'attaque pas dans le même round** : 12 m, ou 24 m en courant.

- **Initiative** : facteur + 1d6 = (caractéristique d'attaque / 2) + niveau + état général. Premier round de mêlée : l'arme la plus longue frappe d'abord, puis l'initiative se tire à chaque round.
- **Attaque** : Mêlée + arme, avec une difficulté de **0 à -10 au choix de l'attaquant**. Le défenseur subit la même. Plus on vise dur, plus la parade est dure.
- **Défense** : une parade par arme ou bouclier, une seule esquive par round. Une arme qui a paré n'attaque plus, sauf particulière.
- **Dommages** : 2d10 + dommages de l'arme + bonus personnel - protection, sur la table des blessures (section 4).
- **Attaque particulière** : au choix, `force` (+5 aux dommages), `finesse` (défense significative exigée) ou `rapidite` (l'arme resservira ; difficulté d'au moins -1, jamais pour une arme lourde). À difficulté 0 ou en charge : force d'office.
- **Défense particulière** : la même parade ou esquive peut resservir, si c'est l'action suivante.
- **Échec total** : maladresse, tirée par l'outil.
- **Surprise totale** : attaque +6, dommages +10, pas de défense. Dormeur, victime ligotée, coup dans le dos d'un inconscient du danger.
- **Demi-surprise** : tout jet demande une significative, +1 aux dommages subis, jamais l'initiative ; en attaque, tout échec est une maladresse. Sonné, à terre, déséquilibré, pris de dos en plein combat. Deux causes à la fois : surprise totale.
- **Charge** : attaque +4, dommages +2, initiative au hasard ; jusqu'à la fin du round, parade -4 et pas d'esquive.
- **Feinte** (duel) : +1 à l'attaque et aux dommages, en laissant l'initiative.
- **À plusieurs contre un** : on ne pare qu'autant de fois qu'on a d'actions ; +1 d'initiative par membre du groupe, à partir de deux contre un (61).
- **Coup retenu** : `--retenu`, table des coups non mortels. Poings, gourdin et fouet l'emploient toujours.
- **Coup de grâce** sur une victime sans défense : +10 aux dommages, touche d'office.
- **Désarmer, saisir, renverser, empoigner** : 66-67.
- **Rompre le combat** : se désengager occupe le round, en ne faisant que se défendre ; fuir offre le dos (67).
- **Déplacement en combat** : voir plus haut ; l'adversaire engagé peut vous retenir.

| Tir et lancer | Attaque |
|---|---|
| Portée courte, moyenne, extrême | 0, -3, -5 |
| Cible immobile, active, en mouvement, en zigzag | 0, -3, -4, -5 |
| Taille : ogre, humain, chien, chat, souris | +2, 0, -2, -4, -8 |

| Se défendre d'un projectile | Difficulté (`--difficulte-b`), somme des trois |
|---|---|
| Défenseur immobile, autre | 0, -3 |
| Projectile : flèche ou carreau, pierre de fronde, dague ou javelot, fouet | -5, -4, -2, 0 |
| Bouclier : léger, moyen, lourd | -3, 0, +3 |

Une flèche ne s'esquive pas, elle se pare au bouclier. Au tir, seul le bonus de l'arme compte ; au lancer, le bonus personnel s'ajoute, sans dépasser le double de celui de l'arme.

## 4. Blessures (46-51)

| Encaissement | Blessure | Endurance | Vie | Nombre maximum |
|---|---|---|---|---|
| 10 ou moins | Contusion | 1d4 | 0 | sans limite |
| 11-15 | Légère | 1d6 | 0 | 5 |
| 16-19 | Grave | 2d6 | -2, et -1 endurance par round | 2 |
| 20 et plus | Critique | tombe à 0 | -4, et -1 par point au-delà de 20 | 1 |

- Coups non mortels : 10 ou moins 1d4 ; 11-15 1d6 ; 16-19 légère et 2d6 ; 20 et plus légère, endurance à 0, -1 vie.
- Case pleine : la blessure passe au niveau au-dessus. Une seconde critique tue.
- **Jet d'endurance** : après une perte de 2 points ou plus dans le round, 1d20 égal ou inférieur à l'endurance restante, ou **sonné** (demi-surprise) jusqu'à la fin du round suivant. L'outil le joue.
- **Endurance à zéro** : évanoui, et -1 point de vie.
- **Points de vie** : chaque point manquant vaut -1 d'état général. Sous zéro : coma ; au-delà du seuil de constitution (`sc`) : mort.
- **Jet de Vie** : 1d20 égal ou inférieur aux points de vie. Critique non soignée : à chaque round ; grave dont l'endurance est à zéro : toutes les `sc` minutes. Raté : -1 vie ; 20 : mort ; 1 : répit vingt fois plus long.
- **Premiers soins** : Dextérité + Chirurgie, un jet par round : légère -2 et 2 points de tâche, grave -4 et 4 points, critique -6 et 6 points. Ils arrêtent l'hémorragie et les jets de Vie. Puis soins complets, même difficulté, au calme.
- **Guérison** : après 2 jours (légère), 4 (grave), 6 (critique), jet de Constitution, avec les vies manquantes, la qualité des soins et l'herbe. Réussi : la blessure descend d'un niveau. Sans soins, trois fois plus long.
- **Retrouver l'endurance** : éveillé, 1 point par 5 minutes jusqu'à la moitié ; une heure de sommeil rend tout, moins 2 par vie manquante ; avec une grave, la moitié ; avec une critique, 1.
- **Retrouver la vie** : blessures guéries, un jet de Constitution à l'aube : particulière 2 points, réussite 1, échec total -1.
- **Chute** : dommages selon la hauteur (52) ; de sa propre hauteur, `encaissement` non mortel à -1d6.

| Herbe de soin | Bonus de guérison | Prix du brin |
|---|---|---|
| Fausse suppure, Suppure, Méritoine | +1, +2, +3 | 2, 3, 6 deniers |
| Ortigal, Ortigal noir, Bélidane | +4, +5, +6 | 10, 20, 30 deniers |
| Faux murus, Murus | +7, +8 | 40, 60 deniers |
| Tanemiel, Tanemiel doré | +9, +10 | 90 deniers, 1 sol |

Deux brins pour une légère, quatre pour une grave, six pour une critique. Poisons et maladies : 53-56.

## 5. Armes et armures (69-71)

Deux nombres : une main, puis deux mains. Force minimale : chaque point manquant vaut -1. Résistance : solidité de l'arme.

| Arme | Compétence | Dommages | Force | Enc. | Rés. | Sols |
|---|---|---|---|---|---|---|
| Mains nues | Corps à corps | 0, non mortel | | | | |
| Dague | Dague | +1 | 7 | 0,5 | 8 | 3 |
| Épée gnome | Épée à 1 main | +2 | 8 | 1 | 12 | 12 |
| Esparlongue | Épée à 1 main | +3 | 10 | 1,5 | 9 | 20 |
| Épée cyane | Épée à 1 main | +3 | 11 | 2 | 12 | 25 |
| Épée dragonne | Épée à 1 main | +3 | 11 | 2 | 12 | 20 |
| Épée sorde | Épée à 1 ou 2 mains | +3 / +4 | 12 / 11 | 2 | 15 | 20 |
| Épée bâtarde | Épée à 1 ou 2 mains | +4 / +5 | 13 / 12 | 3 | 14 | 30 |
| Double dragonne | Épée à 2 mains | +5 | 13 | 4 | 13 | 50 |
| Hachette | Hache à 1 main | +2 | 8 | 1 | 6 | 4 |
| Hache de bataille | Hache à 1 ou 2 mains | +3 / +4 | 12 / 11 | 2 | 8 | 10 |
| Grande hache | Hache à 2 mains | +4 | 13 | 3 | 8 | 15 |
| Gourdin | Masse à 1 main | +1, non mortel | 7 | 1 | 8 | |
| Bâton | Masse à 2 mains | +1 | 9 | 2 | 8 | 0,5 |
| Massette | Masse à 1 main | +2 | 9 | 1 | 8 | 2 |
| Masse lourde | Masse à 1 ou 2 mains | +3 / +4 | 12 / 11 | 3 | 10 | 4 |
| Fléau léger, lourd | Fléau | +3, +4 | 12, 13 | 2, 3 | 10 | 12, 15 |
| Lance courte | Lance | +2 | 8 | 2 | 5 | 3 |
| Arme d'hast | Arme d'hast | +4 | 12 | 4 | 8 | 10 |
| Bouclier léger, moyen, lourd | Bouclier | | 8, 11, 13 | 1, 2, 3 | 13, 15, 20 | 4, 6, 8 |

| Arme à distance | Dommages | Portées (m) | Sols |
|---|---|---|---|
| Arc | +2 | 10, 20, 50 | 10 |
| Arbalète | +3 | 15, 30, 70 | 30 |
| Fronde | +1 | 8, 15, 25 | 0,6 |
| Dague de jet | +1 | 3, 8, 15 | 3 |
| Javelot | +1 | 6, 12, 20 | 1 |
| Fouet | +2, non mortel | 2 | 1 |

| Armure | Protection | Enc. | Malus d'Agilité | Sols |
|---|---|---|---|---|
| Drap matelassé | 1 | 0 | 0 | 4 |
| Cuir souple | 2 | 0 | 0 | 6 |
| Cuir épais | 3 | 2 | -1 | 10 |
| Cuir et métal | 4 | 4 | -2 | 20 |
| Mailles | 5 | 6 | -4 | 50 |
| Plaques | 6 | 8 | -6 | 100 |

Monnaie : 1 sol = 100 deniers. Un repas à l'auberge coûte quelques deniers, une nuit en dortoir aussi. Marchandises et services : 35-39.

## 6. Chance, destinée, moral (81-92)

- **Appel à la chance** : pour rejouer un jet d'action physique ou de perception volontaire qui vient de rater. D'abord un jet de Points de chance à 0, `--sans-etat`. Réussi : 1 point de chance en moins, et on rejoue. Raté : rien de perdu, mais plus d'appel pour cette action. Jamais pour Constitution, Volonté, Intellect, Rêve, Vie, endurance, initiative, stress ou moral.
- **Destinée** : 7 points au plus. Le meneur en donne un à une grande étape de l'histoire. En dépenser un remplace l'appel à la chance et le jet réussit d'office ; ou transforme un jet de Vie en 1, un 20 en 19 ; ou rend tous les points de chance. On commence avec 1. **[Interprétation]**
- **Retrouver la chance** : un vrai-rêvant regagne 1 point par jour sans appel ; un haut-rêvant, seulement par la destinée.
- **Moral** : de -3 à +3, ajouté à tous les jets de Volonté (`--mod moral:+1`). Jet de moral : `seuil --trait Moral` (10 + moral). Situation heureuse : réussi, +1. Malheureuse : raté, -1. Chaque matin, jet neutre : raté avec un moral positif, -1 ; réussi avec un moral de 0 ou moins, +1.
- **Astrologie** : le meneur tire 1d12 en secret chaque jour, le nombre astral. L'heure de naissance plus ce nombre donne l'heure très favorable : +4 aux jets de chance et aux rituels. L'heure opposée : -4. À quatre heures de l'une ou l'autre : +2 ; à trois heures : -2 (84-85). Une Intellect + Astrologie, la nuit, révèle le nombre.

## 7. Expérience (72-78)

- **Exercice** : une réussite **particulière** avec un ajustement final négatif rapporte autant de points que cet ajustement, moitié (la plus grosse) en compétence, moitié en caractéristique. En combat : seulement si le coup porte. L'outil l'annonce.
- **Stress** : le meneur en donne à la fin d'une épreuve : combat facile 6 à 8, difficile 10 à 12, désastre 18 à 20, et jusqu'à 20 pour une grande peur ou une belle découverte. À l'aube suivante : `des.py stress`. Les points gagnés vont aux compétences que le voyageur **connaissait dans ses vies antérieures** (son archétype), librement réparties.
- **Archétype** : tableau secret du passé, une compétence à +11, une à +10, deux à +9, trois à +8, quatre à +7… Le stress ne fait pas dépasser ce niveau. Le voyageur le découvre en s'en souvenant. **[Interprétation]** : noter dans `archetype` les cinq ou six meilleures ; toute autre compétence est plafonnée à +3.
- **Progression d'une compétence**, par niveau atteint : jusqu'à -8 5 points ; -7 à -4 10 ; -3 à 0 15 ; +1 à +4 20 ; +5 et +6 30 ; +7 et +8 40 ; +9 et +10 60 ; au-delà 100.
- **Progression d'une caractéristique**, par valeur atteinte : 7-8 6 points ; 9-10 7 ; 11-12 8 ; 13-14 9 ; 15 10 ; 16 20 ; 17 30 ; 18 40 ; 19 50 ; 20 60. Taille : jamais.
- **Apprendre** d'un maître ou s'entraîner : 77.
- **Mourir** : le Dragon se réveille, et rêve le voyageur ailleurs. Mêmes caractéristiques, compétences refaites avec 3000 points, équipement et souvenirs perdus, sauf des bribes (78).
