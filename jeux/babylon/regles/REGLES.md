# Babylon : règles pour jouer

Résumé des règles de https://babylon.terium.org. Le texte complet est dans `livres/regles` et `livres/magie`. « [Interprétation] » marque ce que le site ne dit pas, et que cette table a tranché.

## 1. Le jet

- **Jet** : 1D20, inférieur ou égal à caractéristique + compétence. S'ajoutent la spécialisation, le métier et la difficulté. Un total nul ou négatif : impossible, pas de dé.
- **Marge** : total - dé. Plus elle est grande, plus c'est réussi.
- **Difficulté** : enfantin +4, facile +2, moyen 0, difficile -2, extrême -4, légendaire -6, impossible -12.
- **Opposition** : chacun jette ; un critique bat une réussite, puis la plus grande marge l'emporte. À égalité : la meilleure compétence, puis la caractéristique, puis l'Essence.
- **Spécialisation** : ne compte que dans son domaine précis. Celles de race et d'origine comptent toujours dans leur compétence.
- **Métier** : son bonus est déjà dans la compétence visée.

| Total | Critique | Maladresse |
|---|---|---|
| 1 | jamais | 10 ou plus |
| 2 | jamais | 15 ou plus |
| 3 à 9 | 1 | 18 ou plus |
| 10 à 14 | 1 ou 2 | 19 ou plus |
| 15 à 19 | 1 à 3 | 20 |
| 20 | 1 à 4 | jamais |
| 22, 24… | un de plus tous les 2 points | jamais |

## 2. Valeurs dérivées

| Valeur | Calcul | Détail |
|---|---|---|
| Points de vie (PV) | (Constitution + Encaisse) x 10 | à 0, mort |
| Points de magie (PM) | Essence x 2 ; Sorcier niveau 1, 2, 3 : x 3, 4, 5 | tous rendus par six heures de repos |
| Points de Foi | score de Foi | un jet par jour : +1, tous sur un critique, une semaine d'attente sur une maladresse ; un Prêtre reprend 2, 4 ou 6 par jour |
| Blessure grave | un seul coup qui retire le quart des PV | -2 à tous les jets, cumulatif, jusqu'aux soins |
| Blessure critique | un seul coup qui retire la moitié des PV | -4 à tous les jets, cumulatif, jusqu'aux soins |
| Mort | +1 à chaque mort dont on revient | autant de moins à tous les jets, pour toujours ; 5 XP l'effacent |
| Corruption, limite | (Volonté + Volonté de Fer) / 2, sans spécialisation | au-delà, le personnage devient un PNJ |

Les fractions s'arrondissent en dessous.

## 3. Combat : le round

- **Avant l'initiative** : sorts de Lames annoncés, un seul par round.
- **Initiative** : 1D20 + Rapidité + Réflexe de Combat, moins le niveau du sort que l'on va lancer.
- **Actions** : 1 + Maître d'Armes / 2. S'y ajoute Deux Armes / 2 avec deux armes, Arc-Tir / 2 à l'arc, Art Martial / 2 à mains nues.
- **Répartir** : à son tour, chacun dit combien d'actions il met dans l'attaque. Le reste sert à se défendre jusqu'à la fin du round.
- **Attaquer** : un dé par action. Arme à 1 main : Agilité ; Arme à 2 mains : Force ; Arc-Tir : Agilité ; Art Martial : Rapidité.
- **Se défendre** : une action par attaque qui touche. Rapidité + Esquive-Parade + Acrobatie / 2, et Bouclier / 2 si l'on en porte un. Il faut une marge **supérieure** à celle de l'attaque.
- **Contre un tir** : l'Esquive compte pour moitié.
- **Attaque critique** : une défense réussie la ramène à un coup normal, une seconde l'annule ; une défense critique suffit seule, si sa marge égale celle de l'attaque. Sinon les dégâts sont doublés avant l'armure [Interprétation].
- **Défenses par défaut** : une cible qui n'a pas encore joué garde la moitié de ses actions pour son tour ; ensuite tout ce qui lui reste la défend [Interprétation]. `--defenses N` en décide autrement.
- **Défendre un allié** : une défense critique peut protéger quelqu'un à côté de soi.

## 4. Combat : manœuvres

- **Feinte** : une action, jet de Feinte. Réussie, la prochaine défense de la cible perd Feinte / 2.
- **Charge** : 5 m d'élan et deux actions. Charge s'ajoute à l'attaque, et compte double aux dégâts.
- **Sprint** : avec cette compétence, arriver au contact d'un adversaire à plus de 5 m ne coûte pas d'action, sur un jet réussi.
- **Se déplacer** [Interprétation] : 10 m par round sans perdre d'action. Atteindre un adversaire à plus de 5 m coûte une action, sauf Sprint.
- **Tirer** : jamais à moins de 5 m. Arc court 30 m, arc long 60 m.
- **Intimider en combat** : une action, Intimidation contre Trempe. Réussite : -2 aux défenses de la cible ; critique, ou maladresse de la cible : -4 et elle cherche à fuir ; maladresse : -2 aux siennes.
- **Railler en combat** : une action, Raillerie contre Trempe. Réussite : -2 aux attaques ; critique : -4 ; maladresse de la cible : hors de combat ; maladresse du railleur : -2 aux siennes.
- **Entrer en rage** : jet de Berserker où les malus de blessure deviennent des bonus. Les blessures ne gênent plus, Berserker s'ajoute à Puissance pour les dégâts. En sortir : jet de Trempe, blessures comptées.
- **Serrer les dents** : jet de Dur à Cuire, blessures comptées. Chaque réussite efface une blessure grave pour ce combat ; une critique en vaut deux.

## 5. Dégâts et armure

- **Dégâts** : dés de l'arme + (Force + Puissance) / 2. À deux mains, s'ajoute Arme à 2 mains. À mains nues : 1D6 + Art Martial + ce bonus.
- **Armure** : la CA se retire de chaque coup [Interprétation]. La blessure grave ou critique se mesure sur ce qui passe.
- **Porter une armure** : CA égale à la Constitution au plus. Au-dessus du score d'Armure, la différence est un malus aux compétences de Force, Agilité, Constitution et Rapidité.
- **Armure enchantée** : ne gêne pas.
- **Chute** : 2D6 par mètre au-delà du deuxième, sans armure [Interprétation] ; Acrobatie réussie : moitié.
- **Feu, éboulement, poison** : de 2D6 à 8D6 selon le danger, `des.py encaisser`.

## 6. Peur

Le MJ choisit un niveau de 1 à 20 ; au-delà de 10, c'est presque insurmontable. Jet de Volonté + Trempe avec le modificateur. Raté : malus à tous les jets, pendant autant de minutes que la marge d'échec.

| Niveau | Modificateur | Malus si raté |
|---|---|---|
| 1-2 | +4 | -1 |
| 3-4 | +2 | -2 |
| 5 | +2 | -3 |
| 6 | 0 | -3 |
| 7-8 | 0 | -4 |
| 9-10 | -2 | -5 |
| 11 | -2 | -6 |
| 12 | -4 | -6 |
| 13-14 | -4 | -7 |
| 15-16 | -6 | -8 |
| 17 | -6 | -9 |
| 18 | -12 | -9 |
| 19-20 | -12 | -10 |

## 7. Soins

- **Médecine** : il faut de bonnes conditions. Un jet par durée de soin, une blessure par réussite ; les malus des graves et des critiques s'additionnent.

| Blessures | Malus | Durée | Délai |
|---|---|---|---|
| 1 grave | 0 | 1 h | dans la journée |
| 2 graves | -2 | 2 h | dans la journée |
| 3 graves | -4 | 4 h | dans la journée |
| 1 critique | -4 | 6 h | dans l'heure |
| 2 critiques | -6 | 12 h | dans l'heure |

- **Critique en Médecine** : durée divisée par deux, pas de séquelle. **Maladresse** : une grave devient critique, une critique tue.
- **Poison, maladie** : malus égal à la virulence. -2 : une heure pour un poison, un jour pour une maladie ; -4 : un jour, une semaine ; -6 : une semaine, un mois ; -12 : un mois, un an.
- **Dormir** : six heures rendent 1D6 PV et toute la magie.
- **Auto-Guérison** : toutes les deux heures, jet diminué d'1D6. Réussite 1D6 PV, critique 2D6, maladresse -1D6.
- **Méditation** : une heure rend 1 PM, 2 sur un critique ; une maladresse vide la réserve.
- **Potion de soin** : 1D6 à 6D6 PV, de 50 à 1 500 PO.
- **Magie** : Soin (Vitale 1) rend des PV, Chirurgie (Vitale 4) referme une critique, Résurrection (Vitale 9) ramène un mort.

## 8. Corruption

- Un point par **tare** : un crime ou une habitude que l'on s'est permis une fois. Une fois notée, la même tare ne coûte plus rien ; il peut la refaire « sans que cela le trouble ».
- **Exemples** : voleur, tueur, assassin, tortionnaire, cannibale, insensible, utilisateur de Pierre de Sang, magie impie.
- **Magies impies** : Sang et Nécromancie coûtent un point à chaque sort, Fer un par greffe.
- **S'amender** : effacer une tare coûte 3 XP par point de corruption actuel, et une scène qui le montre.
- Préviens le joueur **avant** l'acte qui ajoute une tare, et à deux points de la limite.

## 9. Compétences courantes

| Situation | Jet | Détail |
|---|---|---|
| Se cacher, suivre sans bruit | Furtivité contre Vigilance | foule ou nuit : facile |
| Guetter, sentir une embuscade | Vigilance ; Sixième Sens pour ce qui ne se voit pas | surpris : pas de défense contre la première attaque |
| Fouiller, enquêter | Recherche | secret bien caché : difficile ou extrême |
| Pister | Pistage | après la pluie, ou un jour plus tard : difficile |
| Grimper, sauter, nager | Athlétisme | s'équilibrer, retomber : Acrobatie |
| Courir longtemps | Course de Fond, un jet par heure | jamais plus d'heures que la compétence |
| Vider une poche, ouvrir une serrure, désamorcer | Pickpocket - Crochetage | une victime attentive oppose sa Vigilance |
| Mentir | Manipulation contre Perception des Emotions | mensonge énorme : -4 |
| Convaincre | Persuasion contre Volonté de Fer | +2 si l'on a d'abord lu ses émotions |
| Menacer | Intimidation contre Trempe | arme en main : +2 [Interprétation] |
| Séduire | Séduction contre Volonté de Fer | jamais une obligation : une faveur, une information |
| Marchander | Commerce contre Commerce | 5 % du prix par point d'écart, 30 % au plus [Interprétation] |
| Lire quelqu'un | Perception des Emotions | critique : la cause, le souvenir ou le secret |
| Monter une bête | Equitation | combattre en selle : le plus bas des deux scores |
| Dresser | Dressage contre la Volonté de la bête | -2 à sa Volonté par semaine réussie ; dressée à 0 |
| Briser une porte, un mur | Destruction | outil adapté : +2 |
| Vivre dehors | Survie, un jet par jour | raté : 1D6 à 3D6 PV perdus |
| Piloter, s'orienter dans le vide | Navigation | mongolfière, bateau volant, radeau |
| Savoir une légende, une créature | Erudition | la loi : Loi ; les cartes : Cartographie |
| Tenir l'alcool | Beuverie | un jet par tournée sérieuse |
| Faire parler | Torturer contre Trempe | c'est une tare |
| Lire l'avenir | Divination | plus c'est proche et précis, plus c'est dur : de +2 à -12 |

- **Herboristerie** : un jet par quatre heures de recherche ; marge x 10 PO d'herbes. Créer une potion : de +4 à -12 selon sa force.
- **Forge, artisanat** : la matière coûte la moitié du prix de l'objet ; un critique donne une pièce ouvragée.
- **Langues** : Tréfonds (tous), Moyeu, Brume, Haut Parlé, Dragon.

## 10. Destin et dons innés

- **Destin** (Humain) : +5 à un jet physique (Agilité, Constitution, Force, Rapidité), autant de fois par jour que le niveau de la spécialisation. `--destin` dépense le compteur ; le remettre à neuf chaque matin.
- **Autres races** : +5 permanent dans une compétence. **Origine** : pareil. Détail dans `creation.md`.
- **Homme-Oiseau** : ses ailes planent, elles ne volent pas longtemps.

## 11. Expérience

| Progrès | Coût en XP |
|---|---|
| Caractéristique | niveau visé x 5 |
| Compétence ou spécialisation | niveau visé x 2 |
| Métier | niveau visé x 20, si les conditions sont remplies |
| Un point de mort en moins | 5 |

- Une spécialisation ne dépasse jamais 10 ; le maximum d'une caractéristique est celui de la création, et monte d'un point par niveau en Développement Corporel pour les physiques.
- **Gain** [Interprétation] : 5 XP par soirée, 5 de plus pour un but atteint, jusqu'à 5 pour une belle idée ou un beau revers. Vingt à trente par chapitre.

## 12. Batailles

Le commandant jette Art de la Guerre + Meneur d'hommes / 2. Critique : +3 aux troupes ; réussite : +2 ; échec : 0 ; maladresse : -1. Puis chaque personnage jette une attaque (réussite : 1D6 + Art de la Guerre à l'armée adverse, critique : 2D6) et une défense. Une armée a de 50 PV (vingt hommes) à 800 PV (plus de cinq cents).
