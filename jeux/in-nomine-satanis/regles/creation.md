# Créer un personnage (R6-21)

`des.py creation` et `des.py tirage` font les additions et les tirages.

## Méthode rapide, conseillée

1. **Le camp**. Démon : l'hôte vient de mourir. Ange : l'hôte, croyant, a offert sa place. Toujours un adulte. Qui était-ce, que faisait cette personne, qui la fréquente encore ?
2. **Le supérieur** : `superieurs.md`. Présenter trois ou quatre idées de jeu, pas la liste. Il donne aussi le **profil**.
3. **Calcul** : les modificateurs du supérieur se lisent page R13-19 (`livre.py --livre regles --page 13` ; page exacte dans `superieurs.md`). L'outil additionne la base (2 partout), le profil et le supérieur, puis donne PF, PP et seuils. Tout s'exprime en **rangs** : +3 rangs sur 2 font 3+. « Combat +2 (au choix +6) » s'écrit en deux fois, général puis spécialité :

   `python3 outils/des.py creation --profil martial --espece Démon --mod Force:2 --mod Agilité:1 --talent "Combat:2" --talent "Combat (haches):6" --pp 4`
   - Le joueur choisit les spécialités et peut échanger un talent contre un autre, justifié par le métier de l'hôte (principal contre principal, secondaire contre secondaire).
4. **Pouvoirs** : les deux du supérieur, plus **deux tirages** : `des.py tirage martial --camp mal`. Un résultat déjà obtenu ou interdit se relance.
5. **PP** : Volonté + Foi + bonus du supérieur et des tirages (`--pp`), 15 au plus.
6. **Biens** : l'argent, le logement et les papiers de l'hôte. Démon : ce que l'hôte possédait. Ange : tout le reste est à demander par formulaire.
7. Nom, histoire, tic, entourage. Portrait. `fiche.py valider`.

## Profils (R9), en rangs

| Profil | Force | Agilité | Perception | Volonté | Présence | Foi |
|---|---|---|---|---|---|---|
| Baroudeur / Sauvage | +1 / +2 | +1 | +3 | +1 | 0 / -1 | 0 |
| Filou | 0 | +3 | +2 | 0 | +1 | 0 |
| Charmeur / Corrupteur | 0 | +1 | 0 | +2 | +3 | 0 |
| Érudit | -1 | 0 | 0 | +3 | 0 | +2 |
| Martial / Violent | +2 / +3 | +2 | +2 | 0 / -1 | 0 | 0 |
| Missionnaire / Inquisiteur | 0 | 0 | 0 | +1 / +2 | +2 / +1 | +3 |

Supérieurs de chaque profil : R9. Anges : charmeur Blandine, Didier, Francis, Marc ; érudit Guy, Jean, Yves ; filou Janus ; baroudeur Alain, Daniel, Jordi, Novalis ; martial Jean-Luc, Laurent, et violent Michel ; missionnaire Ange, et inquisiteur Dominique, Joseph, Walther. Démons : corrupteur Malphas, Kobal, Asmodée, Nisroch, Scox ; charmeur Andrealphus, Mammon, Morax, Nybbas ; filou Valefor ; sauvage Caym, Gaziel, Uphir, Vephar ; martial Baal, Belial, et violent Bifrons, Crocell, Ouikka ; érudit Kronos, Vapula ; inquisiteur Andromalius.

## Méthode détaillée (R20-21)

Un ange a **100 PA**, un démon **80 PA** :

| Poste | Prix | Ange | Démon |
|---|---|---|---|
| Caractéristiques (base 2) | 2 par rang | 20 à 50 PA, 5+ au plus | 16 à 40 PA, 5 au plus |
| Talents (base : moitié de la caractéristique) | 1 par rang | 25 à 50 PA, 7+ au plus | 20 à 40 PA, 7 au plus |
| Pouvoirs | 1 rang = prix de `pouvoirs.md`, niveau 1 = deux rangs | 20 à 35 PA, 2+ au plus | 20 à 28 PA, 2 au plus |
| PP | 1 chacun | 2 à 10 | 2 à 8 |

Un talent à spécialité monte à la fois le général et la spécialité, tant que l'écart choisi au départ demeure.

## Autres créatures (R88-89, 124-127)

Humain, soldat de Dieu, mort-vivant, familier, enfant de Dieu, psionique : le livre permet d'en jouer. À réserver à un joueur qui le demande.

Modèles de fiche : `pretires/`.
