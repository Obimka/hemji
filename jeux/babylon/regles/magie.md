# Magie de Babylon

Résumé du site, à la disposition de l'outil : `des.py sort` lit ces tableaux. Le texte complet : `livre.py --jeu babylon --livre magie "nom du sort"`.

## Lancer un sort

- **Jet** : Essence + domaine + spécialisation + bonus. Un seul sort par round, en une action ; les autres actions ne servent plus qu'à se défendre.
- **Niveau maximal** : le score de la compétence du domaine, sans la spécialisation. Vitale 8 donne les sorts Vitaux 1 à 8.
- **nv** : la puissance, c'est-à-dire compétence + spécialisations. Elle fixe dégâts, durée et portée.
- **Coût** : le niveau du sort en points de magie (PM), même si le jet échoue [Interprétation]. Les Miracles coûtent des points de Foi.
- **Initiative** : 1D20 + Rapidité + Réflexe de Combat - niveau du sort.
- **Opposition** : quand la colonne « Contre » n'est pas vide, la cible jette sa compétence ; la plus grande marge l'emporte. Un sort sans opposition touche dès que le jet réussit.
- **Armure** : la CA se retire des dégâts, sauf mention « sans armure » [Interprétation].
- **Magies impies** : Sang et Nécromancie coûtent un point de corruption à chaque sort. L'outil le compte.
- **PM rendus** : tous après six heures de repos ; un par heure de Méditation réussie, deux sur un critique, et tout est perdu sur une maladresse.
- **Pierre de Sang** : contient des PM. Son prix par PM dépend de la Marche : Rat 5, Iguane 10, Loup et Aigle 20, Chat et Brume 30, Dragon 40. S'en servir est une tare.

## Qui apprend quoi

- **Profanes**, ouvertes à tous : Élémentaire (la Terre), Enchantement, Lames, Mentale, Onirique, Vitale.
- **Oubliées**, réservées aux initiés : Air (Enfants des Nuages), Feu (Culte des Flammes Éternelles), Eau (Culte de Selene, sept personnes dans tout Babylon), Sang (Culte de l'Œil Unique), Nécromancie (Clan des Os), Fer (Milice de Fer), Miracles (Oracles et grands prêtres).
- **Essence Primordiale** : les huit Oracles réunis, avec leurs clés. Un mythe, pas un sort.

## Terre (Élémentaire)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Fertilité | Terre | 1 | toucher | - | - | - | une graine pousse jusqu'à nv x 2 m, ou une zone de nv x 4 m fleurit |
| Mur de Pierre | Terre | 2 | proche | - | - | - | mur de 30 cm, longueur + hauteur = nv x 2 m, pendant nv x 10 min |
| Armure de Pierre | Terre | 3 | toucher | - | - | - | CA nv x 2, sans encombrement, pour le combat |
| Pluie de Pierre | Terre | 4 | nv x 5 m | - | nv x 1D6 | - | zone de nv x 3 m |
| Fissure | Terre | 5 | proche | Esquive | - | - | longueur + hauteur + largeur = nv x 4 m ; chute de 2D6 par mètre de hauteur ; en sortir : Athlétisme - hauteur |
| Communion | Terre | 6 | soi | - | - | - | se fondre dans la pierre nv x 10 min : immobile, protégé, peut lancer des sorts |
| Jet de Lave | Terre | 7 | proche | Esquive | nv x 10 (sans armure) | - | un jet de lave en pleine face |
| Déplacement dans la Terre | Terre | 8 | soi | - | - | - | avancer dans la pierre à 10 km/h, nv x 10 min |
| Tremblement de Terre | Terre | 9 | nv x 10 m | - | nv x 2D6 | - | tout ce qui est dans la zone souffre, murs compris |
| Pétrification | Terre | 10 | proche | Volonté de Fer | - | Pétrifié | pierre pendant nv x 10 min ; un critique en sort |

## Vitale

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Soin | Vitale | 1 | toucher | - | soin nv x 2D6 | - | rend des PV, sans refermer une blessure grave ou critique |
| Polymorphie | Vitale | 2 | toucher | - | - | - | change l'apparence nv x 30 min, taille à nv cm près |
| Transfert d'Énergie | Vitale | 3 | toucher | - | - | - | échange nv caractéristiques entre deux cibles, d'au plus nv / 2 points |
| Chirurgie | Vitale | 4 | toucher | - | - | - | referme une blessure critique |
| Soin de Groupe | Vitale | 5 | nv m | - | soin nv x 2D6 | - | nv / 2 cibles, à moins de nv mètres |
| Amélioration Physique | Vitale | 6 | toucher | - | - | - | +nv / 2 à une caractéristique physique, nv minutes |
| Croissance ou Réduction | Vitale | 7 | toucher | - | - | - | nv / 2 en Force et Constitution contre autant en Agilité et Rapidité, ou l'inverse, nv minutes |
| Repousse de Membres | Vitale | 8 | toucher | - | - | - | un membre coupé depuis moins de nv heures |
| Résurrection | Vitale | 9 | toucher | - | - | - | un mort de moins de nv x 10 min revient, avec un point de mort de plus |
| Amélioration de Groupe | Vitale | 10 | nv m | - | - | - | +nv / 2 à une caractéristique pour plusieurs cibles, nv minutes |

## Mentale

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Télépathie | Mentale | 1 | nv km | - | - | - | converser en pensée, sans lire l'esprit |
| Lecture des Émotions | Mentale | 2 | proche | - | - | - | +nv en Perception des Emotions |
| Insuffler des Émotions | Mentale | 3 | proche | Volonté de Fer | - | - | impose une émotion : +nv en Présence pour un jet |
| Douleur Mentale | Mentale | 4 | nv m | Volonté de Fer | - | Gêné -nv | malus de -nv à nv / 2 cibles |
| Bouclier Psychique | Mentale | 5 | toucher | - | - | - | +nv en Volonté de Fer, nv x 10 min |
| Contrôle Mental | Mentale | 6 | nv m | Volonté de Fer | - | - | la cible obéit nv x 10 min |
| Télékinésie | Mentale | 7 | vue | Esquive | nv x 1D6 | - | déplace nv x 100 kg ; en projectile, nv cibles qui peuvent esquiver |
| Lecture des Pensées | Mentale | 8 | nv m | Volonté de Fer | - | - | lire l'esprit comme un livre ouvert |
| Magnificence | Mentale | 9 | soi | - | - | - | +nv en Présence et en Meneur d'hommes, nv x 10 min |
| Contrôle de Population | Mentale | 10 | nv x 5 m | Volonté de Fer | - | - | nv x 2 personnes qui écoutent et regardent, nv x 10 min |

## Onirique

Porte des Rêves, Passage Onirique et Porte des Cauchemars demandent une cible déjà liée.

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Sommeil | Onirique | 1 | nv m | Volonté de Fer | - | Endormi | nv / 2 cibles s'endorment d'un sommeil naturel |
| Lié par les Rêves | Onirique | 2 | toucher | Volonté de Fer | - | - | lien permanent : parler dans les rêves de la cible, à toute distance |
| Vivre dans un Rêve | Onirique | 3 | soi | - | - | - | les autres vous oublient, nv x 10 min ; le combat y met fin ; traces et odeur restent |
| Coma | Onirique | 4 | nv m | Volonté de Fer | - | Endormi | nv / 2 cibles tombent dans un sommeil dont rien ne les tire ; durée à convenir |
| Illusion | Onirique | 5 | vue | Volonté de Fer | - | - | nv mètres cubes de faux, nv x 10 min |
| Aura Féerique | Onirique | 6 | toucher | - | - | - | +nv en Présence, nv x 10 min |
| Porte des Rêves | Onirique | 7 | proche | - | - | - | entrer dans le Monde des Rêves avec nv / 2 personnes liées |
| Passage Onirique | Onirique | 8 | illimitée | - | - | - | ressortir près d'une personne liée qui dort |
| Porte des Cauchemars | Onirique | 9 | illimitée | Volonté de Fer | - | - | rêveur et cible disparaissent dans un cauchemar : tout s'y joue en Onirique |
| Tout ceci n'était qu'un rêve | Onirique | 10 | soi | - | - | - | revenir au plus nv heures en arrière ; chaque heure effacée coûte 10 XP à chacun |

## Lames

Se déclare avant l'initiative, dure nv / 2 rounds, se cumule. Seulement avec une lame tranchante à une main, liée pendant une heure au moins.

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Lame liée | Lames | 1 | soi | - | - | - | la lame apparaît ou disparaît, pour 1 PM et une action |
| Lame de Feinte | Lames | 2 | soi | - | - | - | +nv en Feinte |
| Lame d'Acrobatie | Lames | 3 | soi | - | - | - | +nv en Acrobatie, donc nv / 2 en défense |
| Lame de Parade | Lames | 4 | soi | - | - | - | +nv en Esquive / Parade |
| Deux Armes Liées | Lames | 5 | soi | - | - | - | une seconde lame liée, appelée pour 5 PM |
| Lame de Puissance | Lames | 6 | soi | - | - | - | +nv en Puissance, donc nv / 2 aux dégâts |
| Lame de Réflexe | Lames | 7 | soi | - | - | - | +nv en Réflexe de Combat |
| Lame de Maître | Lames | 8 | soi | - | - | - | +nv en Maître d'Armes, donc nv / 2 actions |
| Grand Stratège | Lames | 9 | soi | - | - | - | +nv en Art de la Guerre, en tours de bataille |
| Fou de Guerre | Lames | 10 | soi | - | - | - | double le nombre d'attaques |

## Enchantement

L'œuvre doit être de la main de l'enchanteur, et l'enchantement suit aussitôt le jet d'artisanat. Un effet n'entre qu'une fois dans un objet ; le second coûte le double. Hors du tableau, un sort **connu** de niveau N s'implante avec un Enchantement de niveau N : une fois par jour, deux sur un critique. En hâte : un seul usage, niveau d'Enchantement / 2.

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Armure Enchantée | Enchantement | 1 | objet | - | - | - | +nv en CA, sans encombrement ; critique : le double |
| Arme Enchantée | Enchantement | 2 | objet | - | - | - | +nv aux dégâts ; critique : le double |
| Arme Tranchante | Enchantement | 3 | objet | - | - | - | critique élargi de nv / 2 ; critique : de nv |
| Arme Rapide | Enchantement | 4 | objet | - | - | - | +nv en initiative ; critique : le double |

## Air (oubliée)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Sifflement | Air | 1 | nv x 5 m | - | nv x 1D6 | - | trait de vent ; -nv à la prochaine attaque de la cible |
| Résonance | Air | 2 | nv x 3 m | - | - | Gêné -nv, nv | onde qui traverse les murs : -nv à tous les jets, nv rounds |
| Lévitation | Air | 3 | soi | - | - | - | vol à nv x 5 km/h, nv x 2 min ; +nv en esquive au-dessus de 3 m |
| Étouffement | Air | 4 | nv x 2 m | Athlétisme | nv x 1D6 (sans armure) | - | par round, nv rounds : ni sort, ni cri |
| Chaîne Foudre | Air | 5 | 5 m entre rebonds | - | nv x 2D6 | - | -1D6 par rebond, six au plus ; Volonté ou paralysé un round |
| Cyclone personnel | Air | 6 | soi | - | - | - | annule mêlée et projectiles nv rounds ; nv x 1D6 à qui frappe au contact |
| Vent Horizontal | Air | 7 | nv x 10 m | Athlétisme | nv x 1D6 | - | projette à nv x 5 m |
| Immersion | Air | 8 | soi | - | - | - | invisible et intangible, nv minutes, 20 km/h |
| Tempête de Grêle | Air | 9 | nv x 5 m | - | nv x 2D6 | Gêné -nv, nv | par round, nv x 3 rounds |
| Jugement des Étheres | Air | 10 | nv x 10 m | - | nv x 4D6 | - | aspire et jette dans le vide ; sacrilège |

## Feu (oubliée)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Brûlure | Feu | 1 | toucher | - | nv x 1D6 | Gêné -nv, nv | puis nv x 1D6 par round, nv rounds ; Athlétisme pour éteindre |
| Verre | Feu | 2 | nv x 3 m | Esquive | nv x 1D6 | - | sol de verre brûlant nv x 10 min ; qui glisse se brûle |
| Souffle du Dragon | Feu | 3 | cône nv x 2 m | Esquive | nv x 2D6 | - | repousse de nv x 2 m, puis nv x 1D6 par round |
| Transmutation | Feu | 4 | toucher | - | - | - | réduit en cendres un objet de nv x 10 kg |
| Couronne de Flammes | Feu | 5 | nv x 2 m | - | nv x 1D6 | Gêné -nv, nv | aveugle qui regarde le mage, brûle les proches, nv rounds |
| Fonte | Feu | 6 | nv x 5 m | Volonté de Fer | nv x 2D6 (sans armure) | - | l'armure perd nv points de CA jusqu'à réparation |
| Éruption | Feu | 7 | nv x 4 m | - | nv x 3D6 | - | lave au sol nv x 5 min : nv x 1D6 par round |
| Métamorphose | Feu | 8 | soi | - | nv x 2D6 | - | corps de feu nv rounds : immunisé au feu, eau double, traverse les murs et brûle qui il traverse |
| Fournaise | Feu | 9 | nv x 5 m | Volonté de Fer | nv x 3D6 | Entravé, nv | par round, nv rounds ; la cible est immobile |
| Jugement des Flammes Éternelles | Feu | 10 | nv x 10 m | - | nv x 4D6 | - | tout est cendre ; sacrilège |

## Eau (oubliée)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Baume | Eau | 1 | toucher | - | soin nv x 1D6 | - | referme les plaies légères |
| Larme | Eau | 2 | nv x 5 m | - | nv x 1D6 (sans armure) | Gêné -nv, 1 | goutte qui perce ; -nv dégâts contre une armure lourde |
| Glace | Eau | 3 | nv x 3 m | - | - | Entravé, nv | prison de glace ; Athlétisme (malus nv x 2) pour en sortir |
| Peau d'Eau | Eau | 4 | soi | - | - | - | immunisé aux coups nv rounds, sans pouvoir attaquer ; feu et froid doublés |
| Remous | Eau | 5 | nv x 4 m | Athlétisme | nv x 1D6 | - | nv x 2 rounds ; nv x 2D6 au second round |
| Régénération | Eau | 6 | toucher | - | - | - | nv PV par round, nv x 10 min ; membres, poisons, maladies |
| Marée | Eau | 7 | nv x 5 m | - | nv x 1D6 (sans armure) | - | noyade, par round, nv x 3 rounds |
| Miroir | Eau | 8 | lieu connu | - | - | - | voir et parler au loin, nv x 5 min |
| Vague Chronologique | Eau | 9 | nv x 5 m | Volonté de Fer | - | Gêné -nv, nv | vieillit de nv ans, perd nv PV au maximum |
| Jugement des Profondeurs | Eau | 10 | nv x 10 m | - | nv x 4D6 | - | Volonté de Fer ou perdu entre les dimensions ; sacrilège |

## Sang (oubliée, impie)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Transfusion | Sang | 1 | soi | - | - | - | 2 PV donnent 1 PM, au plus nv x 2 PM, une fois par jour |
| Griffe de Terre | Sang | 2 | nv x 2 m | Esquive | nv x 1D6 | Entravé | jusqu'à un jet d'Athlétisme (malus nv x 2) |
| Voile de l'Œil | Sang | 3 | nv x 3 m | Volonté de Fer | - | Aveuglé | nv / 2 cibles, nv minutes, -5 à tous les jets |
| Mur de Chairs | Sang | 4 | proche | - | - | - | longueur + hauteur = nv x 4 m, nv x 20 PV, nv x 10 min ; -2 en Volonté de Fer à moins de 5 m |
| Sang de la Terre | Sang | 5 | toucher | - | soin nv x 1D6 | - | laisse une marque noire |
| Gueule des Profondeurs | Sang | 6 | nv x 2 m | Force | nv x 2D6 | Entravé | enterré : 1D6 par round ; il faut un sol qui s'ouvre |
| Corruption de la Chair | Sang | 7 | nv x 2 m | Volonté de Fer | - | - | un membre devient pierre toutes les nv x 10 min |
| Vision des Profondeurs | Sang | 8 | nv x 10 m | - | - | - | voir à travers la pierre, nv minutes ; yeux orange |
| Pacte de Sang | Sang | 9 | soi | - | - | - | nv heures : retire nv x 5 à tout dégât, pas de peur ; plus de sommeil |
| Le Dernier Regard | Sang | 10 | nv x 10 m | Volonté de Fer | - | Paralysé, nv | malus de -nv à la résistance ; le mage perd nv x 1D6 PV et la vue |

## Nécromancie (oubliée, impie)

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| Sentir la Mort | Nécromancie | 1 | nv x 10 m | - | - | - | sent les morts et les morts-vivants |
| Ossements Animés | Nécromancie | 2 | cadavre | - | - | - | nv / 2 serviteurs de nv x 2 PV, 1D6 de dégâts, nv x 10 min |
| Siphon d'Âme | Nécromancie | 3 | nv m | Volonté de Fer | nv x 2 (sans armure) | - | rend au mage autant de PV ; une fois par combat |
| Murs d'Os | Nécromancie | 4 | nv m | - | - | - | mur de nv m, nv x 5 PV ; sur un ennemi : nv x 2 dégâts |
| Esprit Vengeur | Nécromancie | 5 | cadavre | - | - | - | spectre : attaque nv, 2D6 + nv, nv heures ; à congédier avant la fin |
| Décrépitude | Nécromancie | 6 | nv m | Volonté de Fer | - | - | -nv en Force, Agilité ou Constitution, nv minutes |
| Armée des Morts | Nécromancie | 7 | nv x 5 m | - | - | - | tous les morts se lèvent : nv x 3 PV, 1D6, nv heures ; une fois par jour |
| Transfert d'Esprit | Nécromancie | 8 | cadavre | - | - | - | habiter un corps mort, nv heures |
| Malédiction de la Tombe | Nécromancie | 9 | nv m | Volonté de Fer | nv x 1D6 (sans armure) | Gêné -nv | dégâts par round, nv minutes |
| Résurrection Inversée | Nécromancie | 10 | cadavre | - | - | - | fait un liche, au prix d'un sacrifice volontaire |

## Miracles

Se paient en points de Foi. Jet : Empathie + Foi. En abuser attire la colère divine.

| Sort | Domaine | Niv | Portée | Contre | Dégâts | État | Effet |
|---|---|---|---|---|---|---|---|
| La Voie de Dieu | Miracles | 1 | soi | - | - | - | +nv en Persuasion et en Meneur d'hommes |
| Œil Intérieur | Miracles | 2 | soi | - | - | - | +nv en Divination |
| Courage de la Foi | Miracles | 3 | fidèles | - | - | - | +nv / 2 en Trempe aux croyants |
| Multiplication des Pains | Miracles | 4 | toucher | - | - | - | nourriture multipliée par nv x 2 |
| Bénédiction | Miracles | 5 | toucher | - | - | - | purifie nv litres d'eau |
| Guérison des Maladies | Miracles | 6 | toucher | - | - | - | une maladie de virulence nv au plus |
| Élévation du Corps | Miracles | 7 | soi | - | - | - | voler à nv km/h |
| Source Miraculeuse | Miracles | 8 | proche | - | - | - | eau pure pendant nv minutes |
| Résurrection du Prophète | Miracles | 9 | soi | - | - | - | revenir après une nuit, sans point de mort |
| Sainteté | Miracles | 10 | soi | - | - | - | invulnérable nv minutes |

## Fer (Milice de Fer)

Pas un sort : une greffe par niveau de la spécialisation « Armure Milicien de Fer », et un point de corruption chacune.

| Greffe | Bienfait |
|---|---|
| Plaque torsale | double la CA, sans encombrement |
| Œil de fer, bras mécanique, main de fer | +2 en Vigilance, Puissance ou Destruction |
| Prothèse de hanche, genoux sur vérin, coudes sur vérin | +2 en Athlétisme, Sprint ou Arme à 1 main |
| Plaque frontale, harnais dorsal, côtes d'acier | +2 en Volonté de Fer, Deux Armes / Bouclier ou Constitution |
| Main outils, sonde cérébrale, voix de fer, peau synthétique | +2 en Forge, Cartographie et Erudition, Intimidation ou Séduction |
| Pompe cœur | multiplicateur de PM +1 |
| Jambes de fer | +2 en Sprint, -2 sur la distance |
| Visage de fer | +4 en Vigilance ; Esprit Machine : il obéit à la Milice |
