# In Nomine Satanis / Magna Veritas, 4e édition : règles

Résumé des trois livres (Asmodée, 2003). Pages : **R** règles, **D** livre des démons, **A** livre des anges. Pour relire une page : `python3 outils/page_livre.py 43` (règles), `--livre anges 17`, `--livre demons 47` (page 44 et suivantes) ou `--livre demons-debut 14` (avant). **[Interprétation]** signale un choix fait là où le livre se tait ou se contredit.

## 1. Niveaux (R4-7)

- Tout se mesure de 0 à 6 et au-delà, avec des demi-niveaux notés « + » : 2, 2+, 3, 3+… Un **rang** = un demi-niveau = une **colonne** de la table.
- Humain moyen : 2. Maximum humain : 3+ en caractéristique, 4+ en talent. Ange ou démon débutant : 3 à 5.
- Six caractéristiques : **Force, Agilité, Perception, Volonté, Présence**, et **Foi** (anges, démons, leurs créatures) ou **Chance** (les autres).
- **Talents** : niveau de base = moitié de la caractéristique associée. Les talents *innés* s'utilisent toujours ; les *acquis* demandent au moins un rang acheté, sinon seulement des tâches simples. Sans caractéristique associée, base 1.
- **Spécialité** : Combat 2 (haches 4+) vaut 4+ avec une hache, 2 avec le reste.
- On ignore les fractions dans toutes les divisions.

| Caractéristique | Talents innés | Talents acquis |
|---|---|---|
| Force | Athlétisme, Intimidation | |
| Agilité | Acrobatie, Combat*, Corps à corps, Défense, Discrétion | Conduite, Contorsionnisme°, Pickpocket°, Prestidigitation° |
| Perception | Fouille, Tir* | Survie*, Langage animal° |
| Volonté | Discussion | Hypnotisme°, Narcolepsie° |
| Présence | Aisance sociale, Baratin, Séduction | Art* |
| Foi/Chance | Enquête | Sixième sens° |
| aucune | | Intrusion, Médecine, Culture générale*, Hobby, Informatique, Langues, Métier, Navigation, Pilotage, Savoir criminel*, d'espion*, militaire*, occulte*, Science*, Technique*, Humour°, Jeu°, Torture°, Ventriloquie° |

\* à spécialité ; ° exotique (rare). Principaux : Baratin, Combat, Corps à corps, Défense, Discrétion, Discussion, Enquête, Fouille, Intrusion, Médecine, Séduction, Tir. Descriptions : R36-39.

## 2. Le jet (R25-30)

On lance trois dés. Les deux premiers forment un nombre (« 3 » et « 5 » = 35), le troisième est le **RU**, résultat des unités. Réussite si le nombre est **inférieur ou égal au seuil** du niveau testé.

| Niveau | | | | | | 0 | 0+ | 1 | 1+ | 2 | 2+ | 3 | 3+ | 4 | 4+ | 5 | 5+ | 6 | 6+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Seuil** | x | 11 | 12 | 13 | 15 | 21 | 23 | 26 | 33 | 36 | 43 | 46 | 53 | 55 | 61 | 63 | 64 | 65 | 66 |
| Écart | -4,5 | -4 | -3,5 | -3 | -2,5 | -2 | -1,5 | -1 | -0,5 | 0 | +0,5 | +1 | +1,5 | +2 | +2,5 | +3 | +3,5 | +4 | +4,5 |

**Difficulté**, en colonnes : triviale (seuil 66), facile **+4**, difficile **0** (le cas ordinaire), très difficile **-4**, incroyable **-8**, légendaire **-12**, impossible (échec). Au-delà de 6+, les malus grignotent d'abord le niveau.

- **Dix colonnes** au plus de bonus cumulés, sauf si une seule source en donne davantage.
- **Marge de réussite (MR)** = RU + niveau (sans le « + », modificateurs compris). **Double** (les deux premiers dés égaux) : + Foi ou Chance. **Triple** : + deux fois Foi ou Chance. MR 1-3 faible, 4-6 moyenne, 7-9 forte, 10 et plus exceptionnelle.
- **Prise de risque** : avant le jet, se retirer de 1 à [niveau testé] colonnes ; en cas de réussite, autant de points de MR en plus. Au-dessus de 6+, ces colonnes se comptent depuis le seuil 66.
- **Échec** : RU 1-3 faible, 4-5 fort, 6 catastrophe.
- **111** : Dieu regarde. Réussite des anges, avec RU 12 et un triple ; échec des démons, RU 12.
- **666** : Satan regarde. Réussite des démons, avec RU 8 et un triple ; échec des anges, RU 8.
- Pour un humain, 111 et 666 sont des résultats ordinaires. Dans les deux cas, le MJ invente une intervention spectaculaire et ambiguë.

**Test en opposition** (R30) : un seul jet, celui du PJ. L'écart entre les deux niveaux donne le seuil (ligne « Écart »). À égalité : 36. Sert pour les bras de fer, mensonges, filatures. MR = RU + niveau du vainqueur **[Interprétation]**. Un PNJ qui prend des risques donne des colonnes au PJ.

**Test résisté** (R31) : chacun lance. L'attaquant rate : échec. Le défenseur rate : MR entière. Les deux réussissent : MR de l'attaquant moins celle du défenseur ; négative, c'est un échec, nulle, une réussite limitée. Sert au combat et aux pouvoirs.

## 3. Combat (R39-51)

- Un tour = une seconde, une action chacun. **Pas d'initiative** chiffrée : le camp du PJ agit, puis les PNJ. Un PNJ peut riposter aussitôt attaqué.
- **Premier tour** : le PJ teste Agilité (ou Perception, Volonté, Survie selon la situation) ; raté, il passe son premier tour. Facile s'il est avantagé, très difficile s'il est surpris ou occupé. Un cran de plus si la majorité des adversaires a 4 dans ce trait, deux crans si elle a 6. **Duel** : opposition d'Agilité. **Embuscade** : Perception contre Discrétion ; ratée, un tour gratuit pour l'embusqué.
- Se déplacer et agir : -1 à -4. Tirer en courant : -4. Charger : -2 (+2 avec une arme *adaptée à la charge*).

**Attaque** = test résisté. Corps à corps, Combat ou Tir + précision de l'arme, contre **Défense**. Un pouvoir à distance s'emploie avec Tir ou avec son propre niveau, au mieux.

> **Dommage = MR finale + puissance + Force (au contact seulement) - protection**

| Situation | Effet |
|---|---|
| Cible sans défense | pas de jet de Défense ; +4 au contact |
| De dos | Défense -4 |
| Bout portant (tir) | +6 |
| Portée dépassée d'une catégorie | -6 |
| Viser 1, 2, 3 secondes | Tir +1, +2, +3 |
| Cible mobile ; nuit | Tir -1 ; -2 |
| Avantage tactique | +2 |
| Parer avec une arme | Défense +4, attaque -4 |
| Deux armes (Force 3) | Combat +1, puissance +1, Défense -1 |
| Main gauche (Agilité 3) | Combat +1, Défense +1, puissance -1 |
| Arme de contact ou primitive, talent sous 2 | une attaque tous les deux tours |

**Une idée ou une belle description vaut jusqu'à +3 colonnes** (R42). Le livre y insiste.

**Seuils de blessure** : la **BL** dépend de la Force : + 1 pour un humain, un serviteur ou un soldat de Dieu ; + 1,5 pour un mort-vivant, un familier, un incube ; + 2 pour un démon ou un enfant de Dieu ; + 3 pour un ange. Puis BG = 2 x BL, BF = 3 x BL, MS = 4 x BL.

| Dommage atteint | Blessure | Fatigue perdue | Ouverte, elle donne | Refermer : 1 min + Médecine | ou 1 s |
|---|---|---|---|---|---|
| BL | légère | 1 | rien | facile | 1 PP |
| BG | grave | 2 | -2 | difficile | 2 PP |
| BF | fatale | 4 | -4 | très difficile | 4 PP |
| MS | mort subite | 12 | -12 | incroyable | 12 PP |

- **Mort subite** : un humain meurt. Une créature surnaturelle réussit un test de Force ou disparaît ; chaque MS déjà ouverte durcit le test d'un cran.
- Les blessures ne s'additionnent pas en une plus grave ; leurs malus et pertes de fatigue, si.
- Graves et pires : **1 chance sur 6 d'hémorragie** ; la blessure empire d'un cran après 2d6 + Force secondes si elle n'est pas refermée. Un humain perd aussi son prochain tour.
- La fatigue perdue par une blessure ouverte ne revient pas avant sa fermeture. Attaque *non-létale* : blessure déjà fermée, jamais pire que fatale.
- **Points de fatigue (PF)** = Force + Volonté. À 0, un humain s'évanouit (coma si les blessures sont ouvertes). Un esprit incarné est **étourdi** : il ne peut plus agir de son corps, mais garde ses pouvoirs mentaux et spirituels ; à **-5**, il est assommé, pouvoirs spirituels seulement.
- Récupération : ange ou démon, 1 PF par minute, ou 1 PF par seconde contre 1 PP. Humain, 1 PF par heure de repos.
- Guérison naturelle d'un humain soigné, Force 2 : BL 2 jours, BG 1 semaine, BF 1 mois ; de moitié par point de Force en plus (table R45). Un ange ou un démon qui referme une blessure la garde visible autant de temps, sans effet de jeu.
- Le PJ surnaturel connaît son état en une seconde de concentration. Décris d'abord (« une balle à l'épaule »), chiffre ensuite (R47).

### Qualités (R46)

*Pénétration importante* : protection divisée par deux. *Réduite* : doublée. *Intangible* : ignore armure et parade. *Multiple* : deux coups sur un double, trois sur un triple, +4 de dommage par coup supplémentaire ; ou jusqu'à trois cibles proches à -2 en précision et puissance. *Aire d'effet* : cibles proches à -2 / -2 ; *explosive* : -2 par catégorie de portée. *Inévitable* : une défense meilleure ramène seulement la MR à 0. *Dangereuse* : sur un triple raté, l'arme se retourne. *Couverture partielle* : armure ignorée sur un double ou un triple ; *importante* : sur un triple. *Renforcée* : insensible à la pénétration. *Mentale* et *spirituelle* : touchent sans Tir et sans armure ; on résiste par la Volonté ou la Foi/Chance.

Portées : combat moins de 2 m, très courte 4, courte 10, moyenne 20, longue 100, extrême 1 km x Perception, mentale 10 km x Volonté, spirituelle 100 km x Foi.

### Armes (R48-50) : précision / puissance

- **Mains nues**, non-létales : poing 0/-3, poing américain 0/-2, pied -1/-2, coup de boule -2/0 (dangereux), lutte 0/-4, étranglement -1/-1.
- **Contact** : cran d'arrêt -1/-1, poignard 0/0, rapière ou épée courte +1/+1, épée longue 0/+2, espadon ou katana -1/+3, hachette -1/+2, hache de bataille 0/+3, bâton +1/0, matraque 0/+1 (non-létale), batte -1/+2, marteau de guerre -2/+3, lance -1/+1, chaise -4/+1, tronçonneuse -4/+4.
- **Feu**, pénétration importante sauf fusil à pompe et canon scié : petit calibre -2/+3 (moyenne), gros calibre -2/+4 (moyenne), pompe -2/+5 (moyenne), canon scié -3/+6 (très courte), carabine -1/+4 (longue), lunette 0/+5 (extrême), pistolet-mitrailleur -2/+4 (moyenne, multiple), fusil-mitrailleur -2/+5 (longue, multiple).
- **Autres** : grenade -4/+4 (courte, explosive), cocktail Molotov -4/+5 (courte), dague de lancer -3/-1, pierre -4/-2 (très courte), arc long -4/+2 (moyenne), arbalète -4/+3 (longue).
- **Protections** : cuir 1 (partielle, cassante), mailles 3 (importante), Kevlar 4 (partielle, renforcé), plates 6. Bouclier anti-émeute 8, petit bouclier 2, si la Défense réussit.

## 4. Pouvoirs (R53-86)

- **PP** = Volonté + Foi + bonus de création (15 au plus au grade 0). Ils reviennent à raison de **1 toutes les 6 heures sans pouvoir utilisé** ; 3 heures ou 2 heures dans les conditions propres au supérieur (`superieurs.md`).
- Activer prend une seconde. Le coût est payé même en cas d'échec. Un pouvoir *constant* se prolonge en repayant ; un *permanent* est gratuit ; un *spécial* se déclenche au bon moment.
- Pouvoir utilisé sans autre précision : pas de jet. Sinon, test du **niveau du pouvoir**.
- **Communs à tous les anges et démons** : faire flamboyer son *aura* (bleue ou rouge, visible des seules créatures surnaturelles), parler la *langue* de son camp, *invoquer* son supérieur.
- Liste : `pouvoirs.md`. **Pouvoirs de grade** (R81-84) : gratuits, deux niveaux par grade dans les domaines du supérieur. 1 détecter, 2 créer un petit rien, tenter ou sermonner, 3 percevoir au loin, 4 créer vraiment, 5 savoir, 6 contrôler.

## 5. Hiérarchie (R22-23, 90-95)

**Points d'administration (PA)** : la note du dossier. Fin de mission : +1 à +3 si elle réussit, -1 à -3 sinon, puis +2 à -2 selon les goûts du supérieur et ses primes. Le PJ connaît l'appréciation (« passable », « très bien »), **jamais le total** : il reste dans les notes du MJ.

- **Demander** une récompense : une semaine ; accordée si le total est positif. Total négatif : le MJ lance 1d6, refus si le résultat est inférieur aux points manquants. Tirage D66 : 11-13 pouvoir mental amélioré, 14-16 physique, 21-23 spirituel (3 PA) ; 24-26 rang de Volonté, Présence ou Foi, 31-33 de Force, Agilité ou Perception (2 PA) ; 34-35 couverture ou avantage matériel ; 36 objet magique ; 41-42 nouveau pouvoir mental, 43-44 physique, 45-46 spirituel (6 PA) ; 51-54 un PP (1 PA) ; 55-56 serviteur ; 61-65 rang de talent principal et un de secondaire (1 PA) ; 66 au choix.
- **Exiger** une récompense précise : coût double, et le total doit le couvrir.
- **Avertissement** dès -5 PA, retiré à 0. D66 : 11-14 trait angélique ou démoniaque visible, 15-16 corps asexué, 21-22 bafouillage, 23-26 peau, yeux ou cheveux d'une couleur absurde, 31-34 élans du camp adverse, 35-42 interdit (le briser vide les PP), 43-44 crier le nom de ses pouvoirs, 45-52 peur irraisonnée, 53-56 restriction, 61-62 tic immonde, 63-66 travers.
- **Blâme** : infligé par le supérieur en personne pour une vraie faute, tiré sur 1d6 dans sa description (R96-119). Levé après réparation.
- **Entraînement** : 1 PA par an en caractéristiques ou talents, 2 en cours intensifs.

| Grade | Conditions | Maximum : caractéristique, talent, pouvoir, PP |
|---|---|---|
| 0 | | 5+, 7+, 2+, 15 |
| 1 | plus de 0 PA depuis un mois, aucun blâme | 5+, 8+, 4+, 25 |
| 2 | plus de 10 PA depuis un an, Foi 3, plus de 20 PP, aucun blâme | 6+, 9+, 6+, 40 |
| 3 | plus de 20 PA depuis cinq ans, Foi 5, plus de 30 PP, un coup d'éclat | 7+, 10+, 8+, 60 |

**Invocation** (R91-92) : une seconde, à voix haute, nom, fonction et titres du supérieur. Test de **Foi**, difficulté propre au supérieur. Modificateurs : futile -3 ou pire, vie ou mort +1, supérieur adverse présent +1, ennemi personnel du supérieur +2, deuxième essai dans l'heure -4, dernière réussite de moins d'un mois -4, de moins de six mois -2, de plus d'un an +1, grade +1 à +3 ; PA : sous -10, -8 ; de -9 à 0, -4 ; de 1 à 10, -2 ; de 21 à 30, +1 ; au-delà, +2. MR 0-3 : aide ponctuelle (20 PP, 5 PF, une blessure guérie, ou un pouvoir à 6+ pour un temps) ; 4-6 : un grade 3 arrive en 1d6 secondes ; 7-9 : intervention à distance ; 10 et plus : il vient. Et il se souviendra du motif.

**Mourir** (R51) : le corps s'évapore (« plop »), l'âme rentre chez elle. Retour selon Foi + grade + 1d6 : 0-2 jamais, 3-5 millénaires, 6-7 siècles, 8-9 décennies, 10-11 années, 12 et plus mois. En solo, propose plutôt une reprise : le supérieur renvoie le PJ plus tôt, avec un blâme et une dette **[Interprétation]**.

**Avantages matériels** (R87-89) : lieu 4 PA ; couverture de prestige, contact humain, groupe de dix humains, familier, dix morts-vivants ou serviteur de Dieu 6 PA ; six soldats de Dieu 12 PA. Arme ou armure magique : à partir de 10 PA.

## 6. PNJ types (R88-89, 124-127)

| | Fo | Ag | Pe | Vo | Pr | Foi | Talents utiles | PF | BL/BG/BF/MS |
|---|---|---|---|---|---|---|---|---|---|
| Passant | 2 | 2 | 2 | 2 | 2 | 2 | base 1 | 4 | 3/6/9/12 |
| Policière | 2 | 2+ | 2 | 2+ | 3 | 2 | Défense 2+, Enquête 3+, Tir (poing) 2 | 4 | 3/6/9/12 |
| Serviteur de Dieu | 2 | 3 | 3 | 2+ | 2 | 2+ | Corps à corps 2, Discrétion 2, un pouvoir utile | 4 | 3/6/9/12 |
| Soldat de Dieu | 3 | 2+ | 2 | 2+ | 1+ | 3 | Combat 2, Défense 2+, Tir 3, deux pouvoirs, pistolet-mitrailleur | 5 | 4/8/12/16 |
| Mort-vivant | 2+ | 2+ | 2 | 1+ | 3 | 2+ | Corps à corps 3, Défense 2, Apparence horrifique 3 | 4 | 4/8/12/16 |
| Familier humain | 3+ | 2+ | 2+ | 1+ | 1+ | 2+ | Combat 2 (3+), Défense 2+, trois pouvoirs | 5 | 5/10/15/20 |
| Familier animal | 1+ | 3+ | 4 | 2+ | 1+ | 2+ | Corps à corps 2, Défense 2+, griffes +0/+4 | 4 | 3/6/9/12 |
| Démon ou ange sans grade | 3 | 3 | 3 | 3 | 3 | 3 | meilleurs talents 5 à 7, quatre pouvoirs à 1 | 6 | 5/10/15/20 (ange 6/12/18/24) |

Pour un seul PJ : un ou deux adversaires à la fois, et les surnaturels de même force un par un **[Interprétation]**.
