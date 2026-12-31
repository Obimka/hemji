# Extensions

Facultatif : un choix tiré de *Street Magic*, *Arsenal* et *Augmentation*. Les règles du livre de base suffisent pour jouer. Pour tout le reste : `livres/magie`, `livres/arsenal`, `livres/augmentation`, avec `outils/livre.py --livre magie` (ou `arsenal`, `augmentation`). Le numéro entre parenthèses est la page du livre anglais.

## Street Magic

### Sorts de plus (164-174)

Même tableau que `magie.md` ; l'outil `sort` lit les deux.

| Sort | Genre | Type | Portée | Durée | Drain | Effet |
|---|---|---|---|---|---|---|
| Briser un objet | Combat direct | P | vue | instantané | P/2 | un genre d'objet choisi : armes, serrures, drones ; seuil de l'objet |
| Eau ardente | Combat indirect feu | P | vue | instantané | P/2+5 | un liquide qui colle et brûle |
| Pourfendre | Combat direct | M | vue | instantané | P/2-1 | un métatype ou une espèce choisis ; sans effet sur les autres |
| Analyser la magie | Détection | M | contact | maintenu | P/2 | comprendre un sort, un esprit, un focus |
| Emprunter un sens | Détection | M | contact | maintenu | P/2 | percevoir par les sens d'un autre |
| Diagnostic | Détection | M | contact | instantané | P/2 | l'état de santé d'un sujet |
| Œil de faucon | Détection | P | contact | maintenu | P/2-1 | un dé de Perception visuelle par succès |
| Améliorer la visée | Détection | P | contact | maintenu | P/2-1 | réduit les malus de portée d'un volontaire |
| Vision nocturne | Détection | P | contact | maintenu | P/2-1 | voir dans la pénombre |
| Vision thermographique | Détection | P | contact | maintenu | P/2-1 | voir la chaleur |
| Réseau mental | Détection | M | contact, zone | maintenu | P/2+3 | relier par la pensée plusieurs volontaires |
| Traduction | Détection | M | contact | maintenu | P/2+2 | se comprendre sans langue commune |
| Ivresse | Santé | M | contact | maintenu | P/2 | enivre ; contre Constitution |
| Diminuer les réflexes | Santé | P | contact | maintenu | P/2+1 | initiative et passes en baisse |
| Souffrance | Illusion | M | vue | maintenu | P/2-2 | une douleur imaginaire, -1 dé par succès ; contre Volonté |
| Insectes | Illusion | M | vue | maintenu | P/2 | des bêtes rampantes sur la peau ; contre Volonté |
| Camouflage | Illusion | M | vue | maintenu | P/2-2 | se fondre dans le décor, pour les vivants |
| Leurre | Illusion | P | vue | maintenu | P/2 | brouille un capteur, -1 dé par succès |
| Double image | Illusion | M | contact | maintenu | P/2-3 | un double du sujet |
| Malaise | Illusion | M | vue, zone | maintenu | P/2+2 | un pressentiment qui fait fuir le lieu |
| Mur de silence | Illusion | P | vue, zone | maintenu | P/2+3 | aucun son ne franchit le périmètre |
| Puanteur | Illusion | M | vue | maintenu | P/2-2 | -1 dé par succès ; contre Volonté |
| Modifier la mémoire | Manipulation | M | vue | permanent | P/2+2 | changer un souvenir ; contre Volonté |
| Animer | Manipulation | P | vue | maintenu | P/2 | faire bouger un objet articulé ; seuil de l'objet |
| Calmer un animal | Manipulation | M | vue | maintenu | P/2-1 | l'apaiser ; contre Volonté |
| Entraver | Manipulation | P | vue | maintenu | P/2+1 | des liens invisibles ; -1 en Agilité par succès |
| Chute de chat | Manipulation | P | vue | maintenu | P/2 | ralentit une chute |
| Forcer la vérité | Manipulation | M | vue | maintenu | P/2-1 | le sujet ne peut que dire vrai ou se taire |
| Déviation | Manipulation | P | vue | maintenu | P/2+1 | un dé de défense contre les tirs par succès |
| Réparer | Manipulation | P | contact | permanent | P/2+1 | réparer un objet, un drone |
| Interférences | Manipulation | P | vue, zone | maintenu | P/2+3 | brouille le sans-fil, un indice par succès |
| Verrouiller | Manipulation | P | vue | maintenu | P/2 | bloque une porte |
| Marche de gecko | Manipulation | P | contact | maintenu | P/2-1 | marcher aux murs et aux plafonds |
| Métamorphoser le visage | Manipulation | P | contact | permanent | P/2 | coiffure, teint, maquillage d'un volontaire |
| Brume épaisse | Manipulation | P | vue, zone | maintenu | P/2+3 | un brouillard dense |
| Impulsion | Manipulation | P | vue, zone | instantané | P/2+3 | efface les puces, grille l'électronique fragile |
| Barrière contre les esprits | Manipulation | M | vue, zone | maintenu | P/2 | arrête les esprits, un indice par succès |

### Pouvoirs d'adepte de plus (174-180)

| Pouvoir d'extension | Coût | Effet |
|---|---|---|
| Combat aveugle | 0,5 | se battre sans voir |
| Sang-froid surnaturel | 0,25 par niveau | aplomb dans les échanges sociaux |
| Contre-attaque | 0,5 par niveau | rendre le coup après une parade réussie |
| Frappe à distance | 2 | un coup à mains nues porté à quelques mètres |
| Frappe élémentaire | 0,5 | un élément ajouté aux Mains mortelles, qu'il faut avoir |
| Chute libre | 0,25 par niveau | 2 m de chute en moins par niveau |
| Volonté de fer | 0,25 par niveau | +1 dé contre les influences mentales |
| Maîtrise des projectiles | 1 | tout petit objet devient une arme |
| Frappe nerveuse | 1 | paralyser au lieu de blesser |
| Frappe pénétrante | 0,25 par niveau, 3 au plus | un point d'armure en moins |
| Coup dévastateur | 1 | dommages doublés contre un obstacle |
| Marche sans trace | 1 | ni empreinte ni bruit |
| Course murale | 1 | courir sur un mur, le temps d'une course |
| Sens de la magie | 0,5 | sentir la magie autour de soi |

### Métamagies de plus (53-61)

Une par grade d'initiation. Purification (dissiper un fond magique), divination, géomancie, psychométrie (lire le passé d'un objet), invocation supérieure (esprits de grande forme), grand rituel, sensibilité. Avancées, avec prérequis : absorption et réflexion (après bouclier), ancrage (après sorts renforcés), masquage étendu (après masquage). Lire la page avant d'en accorder une.

**Fond magique** (117-120) : un lieu de tragédie, de foi ou de vide trouble la magie. Selon son indice, il gêne qui y lance des sorts. Rare, et annoncé par une sensation.

## Arsenal

### Armes à feu de plus (22-30, 175-177)

| Arme d'extension | Compétence | Dommages | PA | Modes | Recul | Chargeur | Prix |
|---|---|---|---|---|---|---|---|
| Cavalier Deputy (revolver lourd) | Pistolets | 5P | -1 | SA | 0 | 7 | 225 |
| Colt Government 2066 (lourd) | Pistolets | 5P | -1 | SA | 1 | 14 | 500 |
| Morrissey Alta (lourd) | Pistolets | 5P | -1 | SA | 0 | 12 | 850 |
| Savalette Guardian (lourd) | Pistolets | 5P | -1 | SA/TR | 1 | 12 | 800 |
| Eichiro Hatamoto II (un coup) | Pistolets | 7P | -1 | CC | 0 | 1 | 800 |
| Remington 750 (fusil de sport) | Fusils | 7P | -1 | CC | 0 | 5 | 500 |
| Sernopal vz/88V (fusil d'assaut) | Armes automatiques | 6P | -1 | SA/TR/TA | 2 | 35 | 1 650 |
| Nitama Optimum II (fusil d'assaut) | Armes automatiques | 6P | -1 | SA/TR/TA | 1 | 30 | 2 200 |
| RPK (mitrailleuse lourde) | Armes lourdes | 7P | -3 | TA | 6 | 40 | 6 000 |

### Armes blanches de plus (14-16, 172)

| Arme blanche d'extension | Allonge | Dommages | PA | Prix |
|---|---|---|---|---|
| Couteau de céramique (invisible aux détecteurs de métal) | 0 | Force/2 +1 P | 0 | 75 |
| Nodachi | 2 | Force/2 +4 P | -2 | 2 500 |
| Lance | 2 | Force/2 +2 P | 0 | 150 |

### Protections de plus (46-51, 181-182)

| Armure d'extension | Balistique | Impact | Prix |
|---|---|---|---|
| Veste courte habillée | 2 | 2 | 500 |
| Vêtements blindés renforcés | 4 | 2 | 600 |
| Manteau long habillé | 4 | 1 | 1 000 |
| Veste de camouflage | 6 | 4 | 1 000 |
| Armure militaire moyenne (interdite) | 14 | 12 | 16 000 |

### Explosifs (88-95, 191)

Dynamite, explosif commercial : 50 nuyens. TNT : 75. Plastic : indice × 150. Se procurer : disponibilité 5 à 8, avec licence pour les plus puissants. Poser une charge : Démolition + Logique. Les dommages dépendent de l'indice et de la masse : lire les pages 88 à 95 avant tout usage.

### Arts martiaux (156-160)

Un trait à 5 PC par avantage (10 karma en jeu), pris dans le style. L'écrire dans `traits`, et en `bonus` sur la fiche.

| Style | Avantages au choix |
|---|---|
| Aïkido | +1 dé en défense totale, pour maîtriser ou pour renverser |
| Arnis | +1 dé pour désarmer ; +1 aux dommages au bâton ou à la lame |
| Boxe | +1 aux dommages à mains nues, deux fois au plus ; +1 dé de défense à mains nues, deux fois au plus |
| Karaté | +1 aux dommages à mains nues ; +1 dé de parade |
| Krav maga | +1 dé pour désarmer ; viser ou dégainer en action gratuite ; -1 au malus de tir en mêlée |
| Muay thaï | +1 aux dommages à mains nues, deux fois au plus ; +1 dé de défense à mains nues |
| Ninjutsu | +1 dé de surprise à l'attaque ; +1 dé d'Infiltration |
| Tae kwon do | +1 dé en charge ; +1 aux dommages à mains nues ; +1 dé pour renverser |
| Lutte | +1 dé pour renverser ; +1 dé pour maîtriser, deux fois au plus |

## Augmentation

### Implants de plus (36-71, 165-170)

| Implant d'extension | Essence | Prix | Effet |
|---|---|---|---|
| Coprocesseur d'attention, 1 à 3 | 0,3 | indice × 3 000 | +1 dé de Perception par indice |
| Masque vocal | 0,1 | 3 000 | voix méconnaissable |
| Radar implanté, 1 à 4 | 0,3 | indice × 3 000 | « voir » à travers des cloisons |
| Biomoniteur | 0,3 | 1 000 | suit l'état du corps |
| Os renforcés, kevlar | 1 | 10 000 | page 41 |
| Os renforcés, céramique | 1,2 | 22 500 | page 41 |
| Pistolet léger implanté | 0,35 | 1 500 | page 42 |
| Yeux de troll (bioware) | 0,1 | 8 000 | vision thermographique |
| Peau caméléon (bioware) | 0,2 | 4 000 | change lentement de couleur |
| Filtre rénal, 1 à 4 (bioware) | 0,1 par indice | indice × 10 000 | +1 dé par indice contre toxines et maladies |
| Régulateur métabolique (bioware) | 0,3 | 10 000 | ralentit l'agonie, page 64 |

### Modifications génétiques (86-93)

Des semaines en clinique (de deux semaines à un mois), rarement pour un débutant.

| Modification | Essence | Prix | Effet |
|---|---|---|---|
| Adapsine | 0,2 | 30 000 | cyberware posé ensuite : 10 % d'Essence en moins |
| Dynomitan | 0,2 | 25 000 | sens aiguisés, page 90 |
| Néo-EPO | 0,2 | 25 000 | +1 dé aux compétences d'athlétisme et contre la fatigue |
| PuSHeD | 0,1 | 15 000 | +1 dé aux compétences de Logique |
| Qualia | 0,4 | 25 000 | +1 dé aux compétences d'Intuition |
| Reakt | 0,4 | 30 000 | +2 dés de défense (`bonus_defense`) |
| Synch | 0,3 | 30 000 | +1 dé de Perception |

### Se faire opérer (120-128)

| Où | Consultation | Opération, par jour |
|---|---|---|
| Clinique de rue | 100 | |
| Hôpital public | 250 | 500 |
| Doc des rues | 500 | 1 000 |
| Clinique clandestine de luxe | 2 000 | 4 000 |

Poser un implant prend du temps et laisse sans défense : c'est une scène, ou un scénario. Cyberware d'occasion : moins cher, plus d'Essence (31).
