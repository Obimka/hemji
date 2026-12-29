# Créer un personnage de niveau 1

Pages : « Créer un personnage », « Caractéristiques », la race, la classe, « Tableau récapitulatif des dons ». Modèles de fiche : `pretires/`.

1. **Idée** : en une phrase, avec le joueur. Toujours un adulte.
2. **Caractéristiques** : 20 points à répartir (conseillé en solo), en partant de 10, ou `des.py caracteristiques` et répartition libre.

| Valeur | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Coût | -4 | -2 | -1 | 0 | 1 | 2 | 3 | 5 | 7 | 10 | 13 | 17 |

3. **Race**, après l'achat des points :

| Race | Caractéristiques | À retenir |
|---|---|---|
| Humain | +2 au choix | un don et un rang par niveau de plus |
| Demi-elfe | +2 au choix | vision nocturne, Perception +2, immunité au sommeil |
| Demi-orque | +2 au choix | vision dans le noir |
| Elfe | +2 Dex, +2 Int, -2 Con | vision nocturne, Perception +2, immunité au sommeil |
| Nain | +2 Con, +2 Sag, -2 Cha | vision dans le noir, +2 contre poison et magie, 6 m |
| Gnome | +2 Con, +2 Cha, -2 For | petit (+1 CA et attaque, Discrétion +4), 6 m |
| Halfelin | +2 Dex, +2 Cha, -2 For | petit, +1 aux sauvegardes, Perception +2, 6 m |

4. **Classe** (de base ; les autres sont sur le site). Bonnes sauvegardes : +2 au niveau 1, les autres 0.

| Classe | Dé de vie | Bonus de base | Bonnes sauvegardes | Rangs | Or moyen |
|---|---|---|---|---|---|
| Barbare | d12 | +1 | Vigueur | 4 | 105 |
| Barde | d8 | 0 | Réflexes, Volonté | 6 | 105 |
| Druide | d8 | 0 | Vigueur, Volonté | 4 | 70 |
| Ensorceleur | d6 | 0 | Volonté | 2 | 70 |
| Guerrier | d10 | +1 | Vigueur | 2 | 175 |
| Magicien | d6 | 0 | Volonté | 2 | 70 |
| Moine | d8 | 0 | les trois | 4 | 35 |
| Paladin | d10 | +1 | Vigueur, Volonté | 2 | 175 |
| Prêtre | d8 | 0 | Vigueur, Volonté | 2 | 140 |
| Rôdeur | d10 | +1 | Vigueur, Réflexes | 6 | 175 |
| Roublard | d8 | 0 | Réflexes | 8 | 140 |

   Rangs : ajouter l'Intelligence. Seul, un personnage qui se soigne ou qui évite le combat vit plus longtemps qu'un magicien fragile : le dire au joueur, sans l'empêcher.

5. **Dons** : un au niveau 1, plus celui de l'humain et celui du guerrier. **Compétences** : un rang au plus dans chacune.
6. **Équipement** avec l'or moyen. `wiki.py "Tableau récapitulatif des armes"` et `"…des armures"`.
7. **Calculs** : pv = dé de vie complet + Constitution (+1 si choix de prédilection) ; CA, contact, dépourvu ; sauvegardes ; BMO, DMD ; initiative ; bonus d'attaque.
8. **Pouvoirs quotidiens et emplacements de sorts** : `fiche.py compteur pj "Sorts de niveau 1" 2/2`.
9. Alignement, dieu, langues, apparence, un but, une attache, un ennui. Portrait. `fiche.py valider`.

Les **traits** (page « Traits ») sont facultatifs : deux au plus.
