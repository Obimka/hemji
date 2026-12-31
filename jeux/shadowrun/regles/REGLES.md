# Shadowrun : règles pour jouer

Quatrième édition, édition anniversaire (SR4A), livre de base seul. Résumé reformulé ; les numéros entre parenthèses sont ceux des pages du livre anglais. Un chiffre qui manque ici se cherche dans `livres/base`, jamais de mémoire.

## 1. Le jet (61-65)

- **Réserve de dés** : attribut + compétence, plus ou moins des modificateurs, en d6. Chaque 5 ou 6 est un **succès**.
- **Seuil** : 1 facile, 2 moyen, 4 difficile, 6 extrême. Les succès au-delà sont les **succès excédentaires**.
- **Test opposé** : le plus de succès l'emporte ; à égalité, celui qui se défend.
- **Test étendu** (seuil, intervalle) : on rejette et on additionne. 6 facile, 12 moyen, 18 difficile, 24 extrême. L'outil retire un dé par nouvel essai.
- **Par défaut** : sans la compétence, l'attribut seul, avec un dé de moins. Certaines sont impossibles sans apprentissage : magie, résonance, médecine, électronique, logiciels, mécanique, guerre électronique, chimie, arcanes. L'outil le refuse.
- **Complication** : la moitié des dés ou plus sur 1. L'action peut réussir, mais un ennui survient : arme enrayée, porte qui grince, témoin. **Échec critique** : complication sans aucun succès, l'ennui devient grave. Jamais mort sans appel sur un seul dé.
- **Réussite spectaculaire** : 4 succès excédentaires ou plus. Laisser le joueur la décrire.
- **Acheter des succès** : sans pression, 1 succès pour 4 dés, sans lancer.
- **Travail d'équipe** : chaque succès d'un assistant ajoute un dé au meneur, au plus autant que sa compétence.
- **Nouvel essai** après un échec : -2 dés, cumulatifs, jusqu'à une vraie pause.

## 2. Chance (74-75)

- La réserve de **Chance** vaut l'attribut. Un point au plus par test. Elle revient au début de chaque scénario, ou d'une nuit vraiment tranquille au choix du meneur.
- **Avant le jet** : ajouter l'attribut Chance en dés, et chaque 6 relance un dé (`--chance`). Si la réserve était à zéro, on lance quand même la Chance seule, sans relance des 6.
- **Après le jet** : ajouter les dés de Chance (`des.py chance`), ou relancer tous les dés manqués (`des.py chance --relance N`).
- **Autres dépenses** : agir en premier dans une passe ; gagner une passe d'initiative ce tour-ci ; annuler une complication, ou ramener un échec critique à une complication.
- **Brûler un point** (l'attribut baisse pour de bon) : échapper à une mort certaine, ou réussir de façon spectaculaire une action que l'on pouvait tenter.

## 3. Compétences courantes (118-138)

| Situation | Test | Détail |
|---|---|---|
| Perception | Perception + Intuition | seuil 1 évident, 2 ordinaire, 3 petit ou étouffé, 4 caché ; distrait -2, cherche activement +3, loin -2 ou -3, bruit gênant -2 |
| Se cacher, passer sans bruit | Infiltration + Agilité contre Perception + Intuition | le guetteur subit les malus de vue |
| Filature | Filature + Intuition contre Perception + Intuition | repérer un suiveur : la même chose dans l'autre sens |
| Escamoter, cacher sur soi | Escamotage + Agilité contre Perception + Intuition | petite arme : -2 à -4 pour le guetteur |
| Mentir, baratiner | Escroquerie + Charisme contre Escroquerie ou Négociation + Charisme | preuve plausible +1 ou +2 ; cible qui a le temps de réfléchir -1 |
| Négocier | Négociation + Charisme contre la même chose | chaque succès excédentaire déplace le prix d'environ 5 à 10 % |
| Intimider | Intimidation + Charisme contre Intimidation + Volonté | arme ou magie visible +2, en nombre +2, douleur +2 |
| Étiquette | Étiquette + Charisme, seuil 1 à 4 | mauvaise tenue -2, nervosité -2 |
| Commander | Leadership + Charisme contre Leadership + Volonté | rang supérieur +1 à +3 |
| Jauger quelqu'un | Jauger les intentions contre Sang-froid | Charisme + Intuition contre Charisme + Volonté |
| Garder son sang-froid | Sang-froid, seuil 1 à 4 | peur, horreur, piège social |
| Escalader | Escalade + Force, étendu | seuil : les mètres à gravir (1,5 fois sans matériel) ; matériel +2, grillage +1, mur lisse -4, mouillé -2 ; une complication fait glisser |
| Sauter | Gymnastique + Agilité | avec élan, 2 m par succès ; sans élan, 1 m ; en hauteur, la moitié |
| Se rappeler | Mémoire, seuil 1 à 4 | Logique + Volonté |
| Soulever | Soulever | 15 kg par point de Force sans jet ; +15 kg par succès |
| Crocheter une serrure mécanique | Crochetage + Agilité, étendu (indice, 1 tour) | autocrochet : son indice s'ajoute |
| Ouvrir un maglock | Électronique + Logique, étendu (2 × indice, 1 tour), deux fois | une fois pour le boîtier, une fois pour le clavier ou le lecteur ; un passe-partout ou un séquenceur jette son indice contre celui du verrou ; l'antivandalisme demande un test à part |
| Chercher une information | Recherche de données + programme Navigation, étendu | seuil 2 public, 4 restreint, 8 rare, 16 caché ; 1 tour, 1 minute ou plus |

**Attitude d'un PNJ** aux tests sociaux : amical +2, neutre 0, soupçonneux -1, prévenu contre lui -2, hostile -3, ennemi -4. **Ce qu'on lui demande** : avantageux +1, gênant -1, nuisible -3, désastreux -4.

## 4. Le tour de combat (144-149)

- Un **tour** dure 3 secondes. Chacun lance Initiative (Réaction + Intuition) : score = attribut + succès. Les blessures le baissent.
- **Passes d'initiative** : tout le monde agit à la première passe, du plus haut au plus bas. Ceux qui ont des réflexes améliorés agissent encore à la passe 2, puis 3, puis 4.
- **À chaque passe** : une action gratuite, plus deux actions simples ou une complexe.
- **Gratuite** : lâcher un objet, dire une phrase, se jeter à terre, changer de mode, contresort.
- **Simple** : tirer un coup ou une rafale, viser (+1 dé par action, au plus la moitié de la compétence), dégainer, changer de chargeur, observer, se relever, ramasser, lancer une arme, appeler un esprit.
- **Complexe** : frapper au contact, tir automatique, lancer un sort, invoquer, pirater, sprinter, se mettre en défense totale, recharger un magasin interne.
- **Se déplacer** : humain, elfe et ork, 10 m en marchant ou 25 m en courant par tour ; nain 8 ou 20 ; troll 15 ou 35. Courir coûte une action gratuite et 2 dés à ses autres jets. Sprint : Course + Force, 2 m de plus par succès.
- **Interception** : qui passe à 1 m d'un adversaire armé pour la mêlée, ou quitte le contact, subit une attaque gratuite. Si elle blesse, il s'arrête.
- **Défense totale** : dépenser sa prochaine action pour ajouter Esquive à toutes ses défenses jusqu'à son tour suivant. `combat.py effet QUI "Défense totale" --rounds 1`.
- **Surprise** : tous testent Réaction + Intuition ; l'embusqué a +6, celui qu'on a alerté +3. Qui fait moins bien n'agit pas contre ceux qui ont fait mieux, et ne se défend pas contre eux, à la première passe.

## 5. Tirer (149-155)

Tir : Agilité + compétence de l'arme contre Réaction. `des.py attaque` compte la portée, le recul, la défense, l'armure et l'encaissement.

- **Portée** : courte 0, moyenne -1, longue -3, extrême -6. À bout portant (1 m), +2.
- **Modes** : CC coup par coup lent (un par passe), SA semi-automatique (deux par passe), TR tir en rafale, TA tir automatique.
- **Rafale courte** (3 balles, action simple) : recul -2, puis -3 pour la seconde. **Longue** (6 balles, une par passe) : -5, puis -6. **Automatique** (10 balles, action complexe) : -9.
- **Rafale serrée** : +2, +5 ou +9 aux dommages, sans compter pour percer l'armure. **Large** (`--large`) : autant de dés en moins à la défense.
- **Recul** : le deuxième tir d'une passe perd un dé. La compensation de l'arme (champ `recul`) l'absorbe une fois par passe. Doublé pour les armes lourdes et les shotguns en rafale.
- **Tir de couverture** (20 balles, action complexe) : Agilité + compétence. Qui bouge dans la zone teste Réaction + Chance contre ce nombre de succès, ou encaisse les dommages de base.
- **Gênes** : en courant -2, depuis un abri -2, depuis un véhicule -3, pris au corps à corps -3, mauvaise main -2, à l'aveugle -6, deuxième cible dans la passe -2.
- **Aides** : smartlink +2, ou visée laser +1. Les ranger dans les bonus de la fiche, l'outil les ajoute.
- **Défense de la cible** : court +2, abri partiel +2, bon abri +4, dans un véhicule +3, déjà en mêlée -3, une défense de moins par attaque subie depuis sa dernière action. Sans voir venir le coup : aucune défense.

| Vue gênée | Vision normale | Nocturne | Thermographique | Ultrasons |
|---|---|---|---|---|
| Obscurité totale | -6 | -6 | -3 | -3 |
| Pénombre | -2 | 0 | -2 | -1 |
| Éblouissement | -1 | -1 | -1 | 0 |
| Brume, pluie, fumée légère | -2 | -1 | 0 | -1 |
| Fumée épaisse | -4 | -2 | -2 | -2 |
| Fumée thermique | -4 | -2 | -6 | -2 |

- **Coup visé** : ignorer l'armure en perdant autant de dés qu'elle a de points (`--ignore-armure`), ou +1 à +4 aux dommages pour -1 à -4 dés (`--vise N`) ; désarmer, -4 dés.
- **Grenade** : Armes de jet + Agilité ; elle dévie de 1d6 m moins un mètre par succès (2d6 pour une aérodynamique, 3d6 au lance-grenades). Dommages réduits selon la distance (`equipement.md`). Chacun encaisse avec `des.py encaisser`.

## 6. Au contact (156-161)

- Agilité + compétence de l'arme contre Réaction + la meilleure parade connue (arme de mêlée, Combat à mains nues) ou Esquive. L'armure d'**impact** protège.
- **Allonge** : un dé par point d'écart, pour qui l'a la plus longue. Un troll a +1.
- Charge +2, position dominante +2, adversaire à terre +3, un ami au contact +1 chacun (4 au plus), juste toucher +2, mauvaise main -2.
- **Maîtriser** (à mains nues) : si Force + succès excédentaires dépassent la Constitution, l'autre est « Immobilisé ». Se dégager : action complexe, Force + Combat à mains nues, seuil égal aux succès excédentaires.
- **Renverser** : attaque à mains nues ; Force + succès excédentaires au-dessus de la Constitution : « À terre », sans dommages.

## 7. Dommages (161-166)

- **Dommages** = valeur de l'arme + succès excédentaires. P : physiques. E : étourdissants.
- **Armure** : balistique contre les balles, impact contre le reste, modifiée par la pénétration (PA). Si les dommages ne dépassent pas l'armure, des dommages physiques deviennent étourdissants.
- **Encaissement** : Constitution + armure ; chaque succès retire un point. Ce qui reste coche des cases.
- **Moniteurs** : physique 8 + Constitution / 2, étourdissant 8 + Volonté / 2, arrondis au-dessus. Un figurant n'a qu'un moniteur.
- **Blessures** : un dé de moins à tout, sauf l'encaissement, par tranche de 3 cases sur chaque moniteur. L'outil le fait.
- **Mise à terre** : autant de cases d'un coup que sa Constitution, ou 10.
- **Étourdissant plein** : inconscient, et le surplus passe en physique.
- **Physique plein** : mourant. Une case de plus tous les « Constitution » tours ; au-delà de la Constitution, la mort. On stabilise avec Premiers secours ou Médecine + Logique, seuil 2.
- **Électricité** : demi-impact, étourdissants. Constitution + Volonté + demi-impact, seuil 3, sinon à terre et incapable d'agir (2 tours, plus les succès excédentaires) ; réussi, -2 dés aussi longtemps.
- **Feu, acide, froid** : demi-impact ; le feu peut continuer à brûler.
- **Chute** : 1-2 m 2P, 3-4 m 4P, 5-6 m 6P, 7-8 m 8P, puis +1 par mètre ; Constitution + demi-impact.
- **Fatigue, noyade, faim** : dommages étourdissants, répétés.
- **Trop d'armure** : armure au-delà de 2 × Constitution, -1 en Agilité et en Réaction par tranche de 2.

| Obstacle | Armure | Structure |
|---|---|---|
| Vitre | 1 | 1 |
| Cloison, porte d'appartement | 2 | 3 |
| Porte solide, plâtre, bois | 4 | 5 |
| Porte de sécurité, vitre blindée | 6 | 7 |
| Brique, plasbéton | 8 | 9 |
| Béton, structure | 12 | 11 |
| Béton armé | 16 | 13 |
| Blindage, chambre forte | 24 | 15 |

## 8. Soins (252-253)

- **Premiers secours** + Logique, seuil 2, une seule fois par lot de blessures, dans les 12 heures. Chaque succès excédentaire soigne une case, au plus le niveau de la compétence. Autant de tours que de cases soignées.
- Medkit : son indice s'ajoute, ou remplace la compétence. Sans matériel -3 ; mauvais endroit -1 à -4 ; soigner un éveillé -2 ; -1 par 2 points d'Essence perdus.
- **Repos, étourdissant** : Constitution + Volonté, par heure ; un succès, une case.
- **Repos, physique** : Constitution × 2, par jour, une fois l'étourdissant guéri. Médecine : les succès du soignant s'ajoutent aux dés.
- **Magie** : sort Soins, une seule fois par lot de blessures. Le Drain ne se soigne pas par magie.
- **Une complication** double la durée ; un échec critique ajoute aussi 1d3 cases.

## 9. Véhicules et drones (167-171, 245-249)

- Test de pilotage : Réaction + Pilotage + maniabilité ; terrain ouvert 0, léger 1, difficile 2, dangereux 4 (seuil 1 à 4).
- Poursuite : test opposé de pilotage à chaque tour ; l'écart change d'un cran par succès excédentaire.
- Percuter : dommages selon la vitesse : Constitution / 2 à 20 m par tour, Constitution jusqu'à 60, × 1,5 jusqu'à 200, × 2 au-delà.
- **Drone** livré à lui-même : Autopilote + autosoft. Interfacé en RV : compétence + programme Commandement, ou compétence + Réponse en « plongeant » dedans ; le rigger encaisse alors avec lui.
- Un véhicule n'a pas de moniteur étourdissant ; des dommages sous son armure ne lui font rien.

## 10. Karma et réputation (265-270)

- **Gains en fin de scénario** : survivre 1 ; objectifs aux deux tiers 1 ; affaire vraiment dure 1 ; courage ou astuce 1 ou 2 ; bien joué son personnage 1 ou 2 ; avoir fait avancer l'histoire 1 ; la bonne compétence au bon moment 1 ; avoir fait rire ou frémir 1 ou 2. En moyenne 4 à 5, jamais plus de 10.
- **Dépenses** :

| Progrès | Karma |
|---|---|
| Compétence de connaissance ou langue nouvelle | 2 |
| L'augmenter | nouveau niveau |
| Compétence active nouvelle | 4 |
| L'augmenter | 2 × nouveau niveau |
| Groupe nouveau | 10 |
| L'augmenter | 5 × nouveau niveau |
| Spécialisation | 2 |
| Attribut, Magie, Chance | 5 × nouveau niveau |
| Trait avantageux, ou se défaire d'un défaut | 2 × ses points de création |
| Sort | 5 |
| Initiation | 10 + 3 × grade |

- **Réputation de rue** : karma total gagné / 10. Elle s'ajoute aux jets d'intimidation et aux premières rencontres dans le milieu. **Infamie** : un point par trahison, échec retentissant ou bavure. **Notoriété publique** : (réputation + infamie) / 3 ; à partir de 4, les médias s'en mêlent.
- **Train de vie, par mois** : rue 0, squat 500, modeste 2 000, confortable 5 000, aisé 10 000, luxueux 100 000 nuyens.

## 11. Contacts (285-289)

- **Connexion** (1 à 6) : ce qu'il peut. **Loyauté** (1 à 6) : ce qu'il fera pour toi.
- Savoir : il jette sa connaissance + un attribut ; ou il demande autour de lui, Connexion × 2 dés, étendu, une heure par jet.
- Trouver du matériel : Négociation + Charisme, étendu (disponibilité, intervalle selon le prix : 12 h jusqu'à 100 nuyens, 1 jour jusqu'à 1 000, 2 jours jusqu'à 10 000, 1 semaine au-delà). Un contact ajoute sa Connexion.
- Service rendu : gratuit si son risque (1 à 6) ne dépasse pas la Loyauté. Au-delà, Négociation, et on lui doit une faveur.
- Revendre du butin : environ 30 % du prix.

## 12. Adversaires (280-285)

- **Professionnalisme** 0 à 6 : la Chance commune du groupe, et ses dés en plus contre les pressions sociales.

| Indice | Qui | Quand ils rompent |
|---|---|---|
| 0 | Badauds armés, vigiles bas de gamme | un quart hors de combat |
| 1-2 | Gangers, police de quartier, sécurité de bureau | la moitié |
| 3-4 | Gardes du corps, police d'élite, mercenaires | les trois quarts |
| 5-6 | Forces spéciales corporatistes | sur ordre |

- **Esprit matérialisé** : armure durcie égale à 2 × sa Puissance contre toute arme ordinaire. Les attaques magiques et les adeptes à mains nues l'ignorent.
- **Pouvoirs** : peur (Volonté + Magie contre Volonté, il fuit un tour par succès) ; dissimulation (Perception -Magie) ; confusion (Magie + Volonté contre Volonté, malus égal aux succès) ; attaque élémentaire (dommages = Magie, demi-impact) ; engloutir (au contact, dommages = Magie à chaque passe).
