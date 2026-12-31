# Magie

## Principes (176-185)

- Seul un **éveillé** (attribut Magie) lance des sorts ou invoque. L'Essence perdue, au cyberware, retire autant de Magie, arrondi au-dessus.
- **Puissance** : choisie au lancement, de 1 à 2 × Magie. Elle limite les succès. Au-delà de la Magie, le Drain devient physique.
- **Lancer un sort** : action complexe, Lancement de sorts + Magie. Il faut **voir** la cible de ses yeux (un cyberœil payé en Essence compte, une caméra non) ou la toucher.
- **Drain** : après chaque sort, résister avec Volonté + Logique (hermétique) ou Volonté + Charisme (chamanique). Ce qui reste coche des cases, que la magie ne soigne pas.
- **Sort maintenu** : -2 dés à tout le reste, par sort. Plusieurs sorts à la fois : partager la réserve, +1 au Drain de chacun par sort supplémentaire.
- **Sorts de zone** : rayon égal à la Puissance, en mètres ; tous y passent, alliés et lanceur compris. Un jet du lanceur, une résistance par cible.
- **Combat direct** : résisté par la Constitution (P) ou la Volonté (M), sans armure ; dommages égaux à la Puissance. Chaque succès excédentaire ajouté aux dommages (`--surplus`) ajoute 1 au Drain. Ne touche que ce qui vit, pour un sort M.
- **Combat indirect** : résisté par la Réaction, puis encaissé avec Constitution + demi-impact ; les succès excédentaires s'ajoutent aux dommages.
- **Objets** (seuil de résistance) : naturels 1, simples 2, électronique 4, drones et véhicules 6 ou plus.
- **Contresort** : action gratuite pour protéger ses amis en vue ; ses dés s'ajoutent à leur résistance. Dissiper un sort maintenu : Contresort + Magie contre sa Puissance + la Magie de son lanceur, avec le Drain du sort.
- **Remarquer la magie** : Perception + Intuition, seuil 6 - Puissance.
- **Échec critique** : le sort se retourne, ou le Drain augmente.

## Sorts (203-212)

P/2 : moitié de la Puissance, arrondie au-dessous. Le Drain vaut 1 au moins. L'outil `sort` lit ce tableau.

| Sort | Genre | Type | Portée | Durée | Drain | Effet |
|---|---|---|---|---|---|---|
| Jet d'acide | Combat indirect acide | P | vue | instantané | P/2+3 | un jet corrosif sur une cible |
| Vague toxique | Combat indirect acide | P | vue, zone | instantané | P/2+5 | la même chose, en zone |
| Coup de poing | Combat indirect étourdissant | P | contact | instantané | P/2-2 | un choc, au toucher |
| Coup de masse | Combat indirect étourdissant | P | vue | instantané | P/2 | un choc, à distance |
| Déflagration | Combat indirect étourdissant | P | vue, zone | instantané | P/2+2 | un choc, en zone |
| Toucher mortel | Combat direct | M | contact | instantané | P/2-2 | tue ce qui vit, au toucher |
| Éclair mana | Combat direct | M | vue | instantané | P/2 | tue ce qui vit |
| Boule mana | Combat direct | M | vue, zone | instantané | P/2+2 | tue ce qui vit, en zone |
| Lance-flammes | Combat indirect feu | P | vue | instantané | P/2+3 | une langue de feu |
| Boule de feu | Combat indirect feu | P | vue, zone | instantané | P/2+5 | une explosion de feu |
| Foudre | Combat indirect électricité | P | vue | instantané | P/2+3 | un arc électrique |
| Foudre en boule | Combat indirect électricité | P | vue, zone | instantané | P/2+5 | la même chose, en zone |
| Fracasser | Combat direct | P | contact | instantané | P/2-1 | brise êtres et objets, au toucher |
| Éclair de force | Combat direct | P | vue | instantané | P/2+1 | frappe êtres et objets |
| Boule de force | Combat direct | P | vue, zone | instantané | P/2+3 | la même chose, en zone |
| Assommer | Combat direct étourdissant | M | contact | instantané | P/2-3 | étourdit au toucher |
| Éclair étourdissant | Combat direct étourdissant | M | vue | instantané | P/2-1 | étourdit sans tuer |
| Boule étourdissante | Combat direct étourdissant | M | vue, zone | instantané | P/2+1 | la même chose, en zone |
| Analyser un appareil | Détection | P | contact | maintenu | P/2 | comprendre un appareil ; seuil de l'objet |
| Détecter le mensonge | Détection | M | contact | maintenu | P/2 | savoir si l'on croit ce qu'on dit ; contre Volonté |
| Clairaudience | Détection | M | contact | maintenu | P/2-1 | entendre à distance |
| Clairvoyance | Détection | M | contact | maintenu | P/2-1 | voir à distance, sans pouvoir y lancer de sort |
| Sens du combat | Détection | M | contact | maintenu | P/2+2 | un dé par succès excédentaire à la défense et à la surprise |
| Détecter les ennemis | Détection | M | contact | maintenu | P/2+1 | sentir les hostiles, à Puissance × Magie mètres |
| Détecter un individu | Détection | M | contact | maintenu | P/2-1 | trouver quelqu'un de connu dans la zone |
| Détecter la vie | Détection | M | contact | maintenu | P/2 | sentir les vivants dans la zone |
| Détecter la magie | Détection | M | contact | maintenu | P/2 | sentir sorts, focus, esprits, éveillés |
| Détecter un objet | Détection | P | contact | maintenu | P/2-1 | un genre d'objet, choisi à l'apprentissage |
| Lien mental | Détection | M | contact | maintenu | P/2+1 | parler par la pensée avec un volontaire |
| Sonde mentale | Détection | M | contact | maintenu | P/2+2 | fouiller un esprit ; contre Volonté ; la victime le sent |
| Antidote | Santé | M | contact | permanent | dommages de la toxine -2 | un dé par succès contre un poison |
| Guérir une maladie | Santé | M | contact | permanent | dommages de la maladie -2 | un dé par succès contre une maladie |
| Diminuer un attribut | Santé | P | contact | maintenu | P/2+1 | -1 par succès excédentaire ; un attribut par sort |
| Désintoxication | Santé | M | contact | permanent | dommages de la toxine -4 | ôte les effets d'une drogue ou d'un poison |
| Soins | Santé | M | contact | permanent | dommages du blessé -2 | une case physique par succès ; -1 dé par 2 points d'Essence perdus ; une seule fois par lot de blessures |
| Hibernation | Santé | M | contact | maintenu | P/2-3 | ralentit le métabolisme d'un volontaire |
| Augmenter un attribut | Santé | P | contact | maintenu | P/2-2 | +1 par succès ; la Puissance doit égaler l'attribut |
| Augmenter les réflexes | Santé | P | contact | maintenu | P/2+2 | 2 succès : +1 initiative et +1 passe ; 3 : +2 et +2 ; 4 : +3 et +3 |
| Oxygénation | Santé | P | contact | maintenu | P/2-1 | respirer sous l'eau, résister à l'asphyxie |
| Prophylaxie | Santé | M | contact | maintenu | P/2-2 | un dé par succès contre drogues, toxines et maladies |
| Résister à la douleur | Santé | M | contact | permanent | dommages du blessé -4 | ignore une case par succès pour les blessures |
| Stabilisation | Santé | M | contact | permanent | cases au-delà du moniteur -2 | arrête l'agonie ; Puissance au moins égale à ces cases |
| Confusion | Illusion | M | vue | maintenu | P/2 | -1 dé par succès excédentaire, 5 au plus ; contre Volonté |
| Confusion de masse | Illusion | M | vue, zone | maintenu | P/2+2 | la même chose, en zone |
| Chaos | Illusion | P | vue | maintenu | P/2+1 | la même chose, trompe aussi les machines ; contre Intuition |
| Monde chaotique | Illusion | P | vue, zone | maintenu | P/2+3 | la même chose, en zone |
| Invisibilité | Illusion | M | vue | maintenu | P/2 | cache aux yeux vivants ; contre Intuition, seuil égal aux succès |
| Invisibilité améliorée | Illusion | P | vue | maintenu | P/2+1 | cache aussi aux caméras |
| Masque | Illusion | M | contact | maintenu | P/2 | une autre apparence ; contre Intuition |
| Masque physique | Illusion | P | contact | maintenu | P/2+1 | la même chose, trompe les caméras |
| Fantasme | Illusion | M | vue, zone | maintenu | P/2+2 | une scène illusoire complète |
| Fantasme tridéo | Illusion | P | vue, zone | maintenu | P/2+3 | la même chose, trompe les caméras |
| Chut | Illusion | M | vue, zone | maintenu | P/2+2 | étouffe les sons pour les vivants |
| Silence | Illusion | P | vue, zone | maintenu | P/2+3 | étouffe les sons, même pour les micros |
| Furtivité | Illusion | P | vue | maintenu | P/2+1 | le sujet ne fait plus de bruit |
| Armure | Manipulation | P | vue | maintenu | P/2+3 | un point d'armure balistique et impact par succès ; elle luit |
| Contrôler les actions | Manipulation | M | vue | maintenu | P/2 | guider un corps comme une marionnette ; contre Volonté |
| Contrôler une foule | Manipulation | M | vue, zone | maintenu | P/2+2 | la même chose, en zone |
| Contrôler les émotions | Manipulation | M | vue | maintenu | P/2 | imposer une émotion ; contre Volonté |
| Contrôler les pensées | Manipulation | M | vue | maintenu | P/2+2 | donner des ordres ; contre Volonté |
| Projeter | Manipulation | P | vue | instantané | P/2+1 | lancer un objet, Force égale à la Puissance |
| Plaque de glace | Manipulation | P | vue, zone | instantané | P/2+3 | Agilité + Réaction, seuil égal aux succès, ou tomber |
| Enflammer | Manipulation | P | vue | permanent | P/2 | met le feu ; objet ou être |
| Influence | Manipulation | M | vue | permanent | P/2+1 | une suggestion ; contre Volonté |
| Lévitation | Manipulation | P | vue | maintenu | P/2+1 | déplacer 200 kg par succès, Puissance en mètres par tour |
| Lumière | Manipulation | P | vue, zone | maintenu | P/2-1 | éclaire ; ôte un malus d'obscurité par succès |
| Doigts magiques | Manipulation | P | vue | maintenu | P/2+1 | des mains à distance ; succès : leur Force et leur Agilité |
| Poltergeist | Manipulation | P | vue, zone | maintenu | P/2+3 | des débris volent : -2 dés à la vue, 2E par tour |
| Barrière mana | Manipulation | M | vue, zone | maintenu | P/2+1 | arrête sorts et esprits, un indice par succès |
| Barrière physique | Manipulation | P | vue, zone | maintenu | P/2+3 | un mur invisible : armure et structure égales aux succès |
| Pétrification | Manipulation | P | vue | maintenu | P/2+2 | change en pierre ; contre Constitution |
| Ombre | Manipulation | P | vue, zone | maintenu | P/2+1 | -1 à la vue par succès, 6 au plus |
| Métamorphose | Manipulation | P | vue | maintenu | P/2+2 | change un volontaire en animal |
| Changer en gelée | Manipulation | P | vue | maintenu | P/2+2 | change la chair en gelée ; contre Constitution |

## Esprits (186-188, 302-303)

- **Invoquer** : action complexe, Invocation + Magie contre la Puissance de l'esprit. Chaque succès excédentaire : un **service**, à rendre avant le prochain lever ou coucher du soleil. Un seul esprit non lié à la fois.
- **Drain** : 2 × les succès de l'esprit, 2 au moins ; physique si sa Puissance dépasse la Magie.
- **Lier** : une heure par point de Puissance, 500 nuyens de matériel par point ; Lien + Magie contre 2 × Puissance. Au plus autant d'esprits liés que de Charisme.
- **Bannir** : Bannissement + Magie contre la Puissance (plus la Magie du maître s'il est lié) ; un service de moins par succès excédentaire.
- **Services** : combattre, employer un pouvoir, une tâche, une mission au loin (qui solde les autres). Il reste à Magie × 100 m.
- Hermétique : feu, air, eau, terre, homme. Chamanique : bêtes, air, eau, terre, homme.
- Une **P** est la Puissance. Compétences égales à P. Astral : tout à P, 3 passes. Matérialisé : 2 passes, armure durcie 2 × P.

| Esprit | Constitution | Agilité | Réaction | Force | Pouvoirs notables |
|---|---|---|---|---|---|
| Air | P-2 | P+3 | P+4 | P-3 | accident, dissimulation, confusion, engloutir, mouvement |
| Bêtes | P+2 | P+1 | P+2 | P+2 | contrôle animal, peur, sens aiguisés, mouvement |
| Terre | P+4 | P-2 | P+2 | P+4 | entrave, garde, mouvement, recherche |
| Feu | P+1 | P+2 | P+3 | P-2 | attaque de feu, aura brûlante, engloutir ; craint l'eau |
| Homme | P+1 | P | P+2 | P-2 | accident, dissimulation, influence, recherche |
| Eau | P+2 | P | P+2 | P | dissimulation, engloutir, mouvement ; craint le feu |

## Astral (191-194)

- **Perception astrale** : action simple, Perception astrale + Intuition. 1 succès : éveillé ou non, état général ; 2 : humeur, cyberware voyant ; 3 : Magie et Essence comparées aux siennes, genre de magie ; 5 : tout, jusqu'aux maladies. On est alors aussi vulnérable de ce côté. -2 dés aux actions physiques.
- **Projection** : le corps reste inerte. Essence × 2 heures, puis la mort. Vitesse de la pensée, à travers la matière, pas à travers la terre ni une barrière mana.
- **Combat astral** : Combat astral + Volonté contre Intuition + Logique ; dommages Charisme / 2, encaissés à la Volonté.
- **Signature** : tout effet magique en laisse une, autant d'heures que sa Puissance. On peut l'effacer en quelques minutes par perception astrale.
- **Barrière, veilleur, loge** : l'indice s'oppose à qui veut passer.

## Focus et initiation (198-200)

- **Focus** : un objet lié avec du karma, qui ajoute sa Puissance en dés à un usage (sorts, invocation, contresort, arme). Visible dans l'astral. Pas plus de focus actifs que de Magie.
- **Initiation** : 10 + 3 × grade en karma. Chaque grade relève de 1 le maximum de Magie et donne une métamagie : centrage, masquage, signature flexible, sorts renforcés ou bouclier.
