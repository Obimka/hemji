# Créer un personnage

`python3 jeux/babylon/creation.py FICHE.json` compte les points et vérifie les limites ; `--ecrire` calcule PV, PM, corruption et jauges.

1. **Race** et **origine** : bonus, malus, et une spécialisation de niveau 5 chacune, imposée. Demande aussi ce qu'il fuit et ce qu'il veut atteindre plus haut.
2. **Maximum** de chaque caractéristique : 10 + bonus - malus.
3. **Caractéristiques** : 55 points pour les onze, puis bonus et malus. Résultat entre 1 et le maximum.
4. **Langage** : 1 point offert, le Tréfonds, langue commune.
5. **Compétences** : 100 points. 10 au plus par compétence, 5 au plus par spécialisation.
6. **Corruption**, au choix : commencer avec une tare donne 1 point de caractéristique et 5 de compétence.
7. **Métier** de niveau 1 : caractéristique à 6 et compétence à 7 au moins. Un métier par personnage.
8. **Équipement** : celui du métier, et les pièces d'or du tableau.
9. **Valeurs dérivées** : `REGLES.md`, section 2.

**Conseils pour un joueur seul** : Esquive - Parade 5 et Maître d'Armes 4 au moins, Encaisse 5, une compétence sociale, une pour s'échapper. Un personnage à 100 PV et trois actions tient un combat contre deux hommes.

## Races

Toutes vivent dans toutes les Marches.

| Race | Bonus | Malus | Spécialisation | Ce qu'on en voit |
|---|---|---|---|---|
| Homme-Rat | Volonté +1, Agilité +1 | Force -1, Présence -1 | Survivant : Survie +5 | petit, nerveux, voit dans le noir |
| Homme-Chat | Rapidité +1, Perception +1 | Force -1, Constitution -1 | Pattes de Velours : Furtivité +5 | élancé, griffes rétractables |
| Homme-Loup | Perception +1, Constitution +1 | Intelligence -1, Présence -1 | Flair : Pistage +5 | massif, crocs, odorat redoutable |
| Homme-Cornu | Force +2 | Intelligence -2 | Furie Bestiale : Berserker +5 | colosse à cornes |
| Homme-Oiseau | Essence +2 | Force -2 | Vol : Course de Fond +5 | plumes, os creux, plane sans voler longtemps |
| Homme-Brumeux | Présence +1, Intelligence +1 | Constitution -2 | Rêveur : Onirique +5 | traits fins, contours flous, vit des siècles |
| Homme-Dragon | Créativité +1, Volonté +1 | Agilité -1, Rapidité -1 | Force Intérieure : Volonté de Fer +5 | écailles, queue, longue mémoire |
| Humain | - | - | Destin : +5 à un jet physique, 5 fois par jour | un habitant sur deux à cette table |
| Extérieur | ceux de la race copiée | ceux de la race copiée | CopyCat : celle de la race copiée | copie d'une autre race, pierre au front |

## Origines

| Origine | Bonus | Malus | Spécialisation |
|---|---|---|---|
| Marche du Rat | Constitution +2 | Intelligence -2 | Cavalier Né : Equitation +5 |
| Marche du Chat | Perception +1, Rapidité +1 | Force -1, Constitution -1 | Equilibre : Acrobatie +5 |
| Marche du Loup | Perception +1, Force +1 | Intelligence -1, Présence -1 | Bête de Guerre : Encaisse +5 |
| Marche de l'Iguane | Rapidité +1, Volonté +1 | Force -1, Constitution -1 | Zen : Méditation +5 |
| Marche de l'Aigle | Présence +1, Intelligence +1 | Constitution -1, Agilité -1 | Stratège : Art de la Guerre +5 |
| Marche de la Brume | Intelligence +1, Volonté +1 | Force -1, Constitution -1 | Pharmatophie : Herboristerie +5 |
| Marche du Dragon | Créativité +1, Présence +1 | Rapidité -1, Agilité -1 | Savant : Erudition +5 |
| Extérieur | Empathie +2 | Présence -1, Volonté -1 | Côterie : Perception des Emotions +5 |

## Caractéristiques et compétences

| Caractéristique | Compétences |
|---|---|
| Agilité | Acrobatie, Arc / Tir, Arme à 1 main, Deux Armes / Bouclier, Feinte, Furtivité |
| Constitution | Armure, Beuverie, Course de Fond, Dur à Cuire, Encaisse, Survie |
| Créativité | Artisanat, Flécherie, Forge Arme, Forge Armure, Tatouage, Tisserant |
| Empathie | Divination, Dressage, Equitation, Foi, Perception des Emotions, Persuasion |
| Essence | Elémentaire, Enchantement, Lames, Mentale, Onirique, Vitale ; pour les initiés Air, Eau, Feu, Sang, Nécromancie |
| Force | Arme à 2 mains, Athlétisme, Charge, Destruction, Développement Corporel, Puissance |
| Intelligence | Cartographie, Erudition, Herboristerie, Langage, Loi, Médecine |
| Perception | Art de la Guerre, Navigation, Pistage, Recherche, Sixième Sens, Vigilance |
| Présence | Commerce, Intimidation, Manipulation, Meneur d'hommes, Raillerie, Séduction |
| Rapidité | Art Martial, Esquive / Parade, Maître d'Armes, Pickpocket / Crochetage, Réflexe de Combat, Sprint |
| Volonté | Auto-Guérison, Berserker, Méditation, Torturer, Trempe, Volonté de Fer |

Spécialisations libres : un domaine précis d'une compétence (Épée, Escalade, Mensonge, Vol à la tire…).

## Métiers

Bonus : +2 au niveau 1, +4 au niveau 2 (caractéristique 7, compétence 8), +6 au niveau 3 (8 et 9).

| Métier | Caractéristique | Compétence requise | Bonus à | Équipement de départ | PO |
|---|---|---|---|---|---|
| Assassin | Agilité | Furtivité | Feinte | Dague, poison, vêtements discrets, sac à dos | 2 000 |
| Bretteur | Agilité | Arme à 1 main | Arme à 1 main | Épée, armure légère, sac à dos | 1 800 |
| Danseur de Corde | Agilité | Acrobatie | Acrobatie | Corde, grappin, sac à dos | 1 200 |
| Éclaireur | Agilité | Arc / Tir | Arc / Tir | Arc court, 15 flèches, sac à dos | 1 500 |
| Ombre | Agilité | Furtivité | Sixième Sens | Dague, grappin, corde 15m, sac à dos | 1 500 |
| Rusé | Agilité | Feinte | Intimidation | Épée fine, cape, sac à dos | 1 800 |
| Téméraire | Agilité | Deux Armes / Bouclier | Deux Armes / Bouclier | Deux épées courtes, armure légère, sac à dos | 2 000 |
| Boucher | Constitution | Dur à Cuire | Survie | Armure légère, sac à dos | 1 200 |
| Chasseur | Constitution | Survie | Dressage | Arc court, 15 flèches, sac à dos | 1 200 |
| Coursier | Constitution | Course de Fond | Course de Fond | Sac à dos, gamelle, gourde | 800 |
| Déchiré | Constitution | Encaisse | Développement Corporel | Vêtements usés, couteau, sac à dos | 200 |
| Forteresse | Constitution | Armure | Armure | Armure (CA 4), bouclier, sac à dos | 2 500 |
| Gladiateur | Constitution | Dur à Cuire | Encaisse | Armure (CA 3), bouclier, sac à dos | 2 000 |
| Sentinelle | Constitution | Encaisse | Dur à Cuire | Armure (CA 3), bouclier, sac à dos | 2 000 |
| Tavernier | Constitution | Beuverie | Beuverie | Tonneau, gamelle, sac à dos | 800 |
| Artisan | Créativité | Artisanat | Artisanat | Outils d'artisanat, matières premières, sac à dos | 1 500 |
| Forgeron d'Arme | Créativité | Forge Arme | Forge Arme | Enclume portable, marteau, sac à dos | 2 500 |
| Forgeron d'Armure | Créativité | Forge Armure | Forge Armure | Enclume portable, marteau, sac à dos | 2 500 |
| Tatoueur | Créativité | Tatouage | Tatouage | Aiguilles, encre, sac à dos | 1 000 |
| Tisserand | Créativité | Tisserant | Tisserant | Métier à tisser, fil, sac à dos | 800 |
| Aumônier | Empathie | Foi | Foi | Symbole sacré, herbes, sac à dos | 800 |
| Prêtre | Empathie | Foi | 2, 4, 6 points de Foi par jour | Symbole sacré, grimoire, bâton de signalisation, sac à dos | 1 200 |
| Sorcier | Essence | une magie | PM : Essence x 3, 4, 5 | Grimoire, bâton de signalisation, 3 composants magiques, sac à dos | 1 200 |
| Athlète | Force | Athlétisme | Charge | Armure légère, sac à dos | 1 500 |
| Cavalier | Force | Charge | Equitation | Lance, armure (CA 3), sac à dos | 2 200 |
| Champion | Force | Puissance | Arme à 2 mains | Hache de guerre, armure (CA 4), sac à dos | 3 000 |
| Goliath | Force | Arme à 2 mains | Puissance | Hache de guerre, armure (CA 3), sac à dos | 2 500 |
| Lutteur | Force | Développement Corporel | Athlétisme | Armure légère, sac à dos | 1 000 |
| Sapeur | Force | Destruction | Destruction | Pioche, corde, sac à dos | 1 500 |
| Alchimiste | Intelligence | Médecine | Herboristerie | Kit d'alchimie, herbes, grimoire, sac à dos | 2 000 |
| Cartographe | Intelligence | Survie | Cartographie | Carte, parchemin, encre, plume, sac à dos | 1 500 |
| Chirurgien | Intelligence | Herboristerie | Médecine | Kit de soins, grimoire, sac à dos | 2 000 |
| Historien | Intelligence | Erudition | Loi | Grimoire, parchemin, encre, plume, sac à dos | 1 800 |
| Juriste | Intelligence | Loi | Erudition | Parchemin, encre, plume, sac à dos | 1 500 |
| Traducteur | Intelligence | Langage | Persuasion | Parchemin, encre, plume, sac à dos | 1 200 |
| Détective | Perception | Recherche | Vigilance | Lanterne, parchemin, encre, plume, sac à dos | 1 500 |
| Explorateur | Perception | Navigation | Recherche | Carte, boussole, sac à dos | 1 500 |
| Général | Perception | Art de la Guerre | Meneur d'hommes | Carte, parchemin, encre, plume, sac à dos | 1 500 |
| Pilote | Perception | Navigation | Art de la Guerre | Boussole, parchemin, sac à dos | 1 200 |
| Trappeur | Perception | Pistage | Pistage | Arc court, 15 flèches, sac à dos | 1 500 |
| Veilleur | Perception | Vigilance | Langage | Lanterne, sac à dos | 800 |
| Voyant | Perception | Sixième Sens | Divination | Boule de cristal, tarot, sac à dos | 1 200 |
| Agent | Présence | Manipulation | Perception des Emotions | Vêtements discrets, couteau, sac à dos | 1 500 |
| Barde | Présence | Séduction | Navigation | Luth, vêtements colorés, sac à dos | 1 200 |
| Marchand | Présence | Persuasion | Commerce | Parchemin, encre, plume, sac à dos | 3 000 |
| Négociateur | Présence | Commerce | Séduction | Parchemin, encre, plume, sac à dos | 5 000 |
| Officier | Présence | Meneur d'hommes | Commerce | Épée, armure (CA 3), sac à dos | 2 500 |
| Plaisantin | Présence | Raillerie | Manipulation | Cloche, vêtements colorés, sac à dos | 800 |
| Séducteur | Présence | Séduction | Intimidation | Vêtements à la mode, parfum, maquillage, sac à dos | 2 000 |
| Seigneur | Présence | Intimidation | Raillerie | Armure, arme, sac à dos | 2 000 |
| Bouclier | Rapidité | Esquive / Parade | Maître d'Armes | Épée, bouclier, armure légère, sac à dos | 1 800 |
| Contrebandier | Rapidité | Réflexe de Combat | Esquive / Parade | Épée, armure légère, sac à dos | 1 500 |
| Dueliste | Rapidité | Maître d'Armes | Réflexe de Combat | Épée, armure légère, sac à dos | 2 000 |
| Escroc | Rapidité | Pickpocket / Crochetage | Pickpocket / Crochetage | Dague, grappin, corde 15m, sac à dos | 1 800 |
| Messager | Rapidité | Sprint | Sprint | Sac à dos, gamelle, gourde | 800 |
| Moine | Rapidité | Art Martial | Art Martial | Armure légère (CA 1), sac à dos | 800 |
| Voleur | Rapidité | Pickpocket / Crochetage | Furtivité | Dague, grappin, corde 15m, sac à dos | 1 500 |
| Ascète | Volonté | Méditation | Méditation | Armure légère (CA 1), sac à dos | 800 |
| Furieux | Volonté | Berserker | Trempe | Hache, armure légère, sac à dos | 1 500 |
| Gardien Mental | Volonté | Volonté de Fer | Torturer | Armure, sac à dos | 1 200 |
| Guérisseur | Volonté | Auto-Guérison | Auto-Guérison | Kit de soins, herbes, sac à dos | 1 000 |
| Inébranlable | Volonté | Trempe | Berserker | Armure, sac à dos | 1 200 |
| Interrogateur | Volonté | Torturer | Volonté de Fer | Couteau, sac à dos, kit de torture basique | 1 000 |

## La fiche

- `race`, `origine`, `race_copiee` (Extérieur), `age`, `metier` {nom, niveau, bonus}, `caracs` (valeurs finales), `competences` (celles qui ne sont pas à 0).
- `specialisations` : {nom, competence, niveau}, plus `innee: true` pour celles de race et d'origine. Destin : `competence` à `null`, et un compteur « Destin » 5/5.
- `armes` : {nom, competence, degats, specialisation, portee, deux_armes, critique}. Seulement les dés de l'arme : l'outil ajoute Force, Puissance et le reste ; `creation.py --ecrire` note le total dans `degats_totaux`, pour l'affichage. Toujours « Poings », Art Martial, 1D6.
- `armure` {nom, ca, enchantee}, `bouclier` {nom}, `sorts` {nom, notes}, `tares` (liste), `po`, `equipement`.
- `python3 outils/fiche.py valider` signale ce qui manque.
