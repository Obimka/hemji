# Créer un voyageur (9-28)

On en parle d'abord : qui est-il, que sait-il faire, qu'a-t-il laissé derrière lui ? Puis on chiffre. `python3 jeux/reve-de-dragon/creation.py FICHE.json` compte les points et signale les erreurs ; avec `--ecrire`, il remplit tout ce qui se calcule.

## 1. Caractéristiques

**160 points** entre quatorze caractéristiques, chacune de **6 à 15** (moyenne humaine : 10). Force : au plus Taille + 4. Beauté : 10 gratuits, jusqu'à 16, un point pour un.

Taille, Apparence, Constitution, Force, Agilité, Dextérité, Vue, Ouïe, Odorat-goût, Volonté, Intellect, Empathie, Rêve, Chance.

- **Mêlée** = (Force + Agilité) / 2. **Tir** = (Vue + Dextérité) / 2. **Lancer** = (Tir + Force) / 2. **Dérobée** = (21 - Taille + Agilité) / 2. Arrondi à l'inférieur.
- Vie = (Taille + Constitution) / 2, arrondi au supérieur. Endurance = Taille + Constitution, ou Vie + Volonté si c'est mieux.

## 2. Haut-rêvant ou vrai-rêvant

- **Haut-rêvant** : il peut entrer éveillé dans les Terres Médianes du Rêve et y jeter des sorts. Un Rêve de 13 ou plus est presque nécessaire.
- **Vrai-rêvant** : pas de magie, mais la chance lui revient, et il rêve ses vies passées sans risque. Plus simple pour débuter.

## 3. Compétences

**3000 points d'expérience**, aucun niveau au-dessus de **+3**. Coût total depuis le niveau de base :

| Famille | Base | -3 | 0 | +1 | +2 | +3 |
|---|---|---|---|---|---|---|
| Générales | -4 | 15 | 60 | 80 | 100 | 120 |
| Mêlée | -6 | 35 | 80 | 100 | 120 | 140 |
| Particulières, tir, lancer | -8 | 55 | 100 | 120 | 140 | 160 |
| Spécialisées, connaissances, Draconic | -11 | 70 | 115 | 135 | 155 | 175 |

- **Compétences générales** : Bricolage, Chant, Course, Cuisine, Danse, Dessin, Discrétion, Escalade, Saut, Séduction, Vigilance.
- **Compétences de mêlée** : Bouclier, Corps à corps, Esquive, Dague, Épée à 1 main, Épée à 2 mains, Fléau, Hache à 1 main, Hache à 2 mains, Lance, Masse à 1 main, Masse à 2 mains, Arme d'hast.
- **Compétences particulières** : Charpenterie, Comédie, Commerce, Équitation, Maçonnerie, Musique, Pickpocket, Survie en cité, Survie en extérieur, Survie en désert, Survie en forêt, Survie dans les glaces, Survie en marais, Survie en montagne, Survie en sous-sol, Travestissement.
- **Tir et lancer** : Arbalète, Arc, Fronde, Dague de jet, Javelot, Fouet.
- **Compétences spécialisées** : Acrobatie, Chirurgie, Jeu, Jonglerie, Maroquinerie, Métallurgie, Natation, Navigation, Orfèvrerie, Serrurerie.
- **Connaissances** : Alchimie, Astrologie, Botanique, Écriture, Légendes, Médecine, Zoologie.
- **Draconic**, haut-rêvants seulement : Oniros, Hypnos, Narcos, Thanatos. Thanatos coûte double, et n'est pas pour un voyageur ordinaire.
- **Tronc commun** : jusqu'à 0, on ne paie qu'une fois pour Dague, Corps à corps et Esquive ; de même pour les armes à une main (épée, hache, masse, fléau, lance) et pour les armes à deux mains.
- Les Survies, sauf en cité, ne dépassent pas Survie en extérieur tant que celle-ci est sous 0.
- Sans Écriture, on ne lit pas. Vigilance, Course et Survie en extérieur servent à tout voyageur.

## 4. Sorts

**300 points au plus**, pris sur les 3000. Un sort coûte dix fois sa difficulté, qui ne dépasse pas le niveau de la voie de plus de 3. Jusqu'à deux niveaux de mieux : 20 points de plus chacun, grâce à un grimoire. Liste : `sorts.md`. Un débutant prend une voie à +3 et trois à six sorts.

## 5. Le reste

- **50 sols** d'équipement (REGLES.md, section 5, et livre 35-39), vêtements et sac compris. Un voyageur a de quoi dormir dehors, faire du feu, et manger trois jours.
- **Heure de naissance** : une des douze heures, au hasard (`des.py libre 1d12`) ou au choix.
- **Archétype** : ses cinq ou six meilleures compétences de toujours, au-dessus de +3, dont une à +11 (`archetype`). Le joueur peut en choisir deux ; le meneur garde les autres pour plus tard.
- Un goût, une manie, un objet auquel il tient. Un voyageur n'a pas besoin de passé dramatique.
- **Autres peuples** : gnome, groin, cyan, saure, ogre… (monde, 202-212). Pour un premier personnage, humain ou gnome. Leurs modificateurs s'ajoutent aux caractéristiques choisies.

## 6. La fiche

Champs : ceux des personnages de `pretires/`. Une arme s'écrit avec `competence` et `dom_arme` ; `creation.py --ecrire` calcule `dom`, bonus personnel compris. Sort : `nom`, `voie`, `case`, `difficulte` (négative), `cout`, `notes`, et `cout_xp` s'il vient d'un grimoire.
