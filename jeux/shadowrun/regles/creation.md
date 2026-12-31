# Créer un personnage

**400 points de création (PC).** `des.py budget` compte ceux d'une fiche.

1. **Concept** : samouraï des rues, mage, chaman, adepte, hacker, rigger, technomancien, face, fouineur. Et : pourquoi vit-il dans l'ombre, pour qui refuse-t-il de travailler ?
2. **Métatype** (81).
3. **Attributs** : 10 PC le point au-dessus du minimum, 200 PC au plus. Atteindre le maximum coûte 25 PC pour le dernier point, et un seul attribut le peut. Chance, Magie, Résonance se paient pareil, hors des 200.
4. **Traits** : au plus 35 PC d'avantages et 35 PC de défauts.
5. **Compétences** : 4 PC le niveau, 10 PC le niveau de groupe, 2 PC la spécialisation (+2 dés). Une seule à 6, ou deux à 5 ; les autres à 4 au plus. Groupes à 4 au plus.
6. **Connaissances et langues** : (Logique + Intuition) × 3 points gratuits, puis 2 PC le niveau. Langue maternelle gratuite.
7. **Ressources** : 1 PC pour 5 000 nuyens, 50 PC au plus. Disponibilité 12 et indice 6 au plus.
8. **Magie** : sorts 3 PC l'un, au plus 2 × la meilleure des compétences Lancement de sorts et Magie rituelle. Un esprit lié : 1 PC par service.
9. **Contacts** : Connexion + Loyauté en PC. En prendre au moins deux.
10. **Finitions** : moniteurs, initiative, armure, train de vie, faux SIN.

| Métatype | PC | Constitution | Agilité | Réaction | Force | Charisme | Intuition | Logique | Volonté | Chance | Particularités |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Humain | 0 | 1-6 | 1-6 | 1-6 | 1-6 | 1-6 | 1-6 | 1-6 | 1-6 | 2-7 | aucune |
| Ork | 20 | 4-9 | 1-6 | 1-6 | 3-8 | 1-5 | 1-6 | 1-5 | 1-6 | 1-6 | vision nocturne |
| Nain | 25 | 2-7 | 1-6 | 1-5 | 3-8 | 1-6 | 1-6 | 1-6 | 2-7 | 1-6 | vision thermographique, +2 contre toxines et maladies |
| Elfe | 30 | 1-6 | 2-7 | 1-6 | 1-6 | 3-8 | 1-6 | 1-6 | 1-6 | 1-6 | vision nocturne |
| Troll | 40 | 5-10 | 1-5 | 1-6 | 5-10 | 1-4 | 1-5 | 1-5 | 1-6 | 1-6 | vision thermographique, allonge +1, armure naturelle +1 |

Maximum augmenté (cyberware, magie) : une fois et demie le maximum naturel.

## Traits usuels (89-96)

| Avantage | PC | Effet |
|---|---|---|
| Magicien | 15 | sorts, esprits, projection astrale ; attribut Magie à 1 |
| Adepte | 5 | pouvoirs : Magie en points de pouvoir |
| Adepte mystique | 10 | partage sa Magie entre sorts et pouvoirs |
| Technomancien | 5 | Résonance à 1 |
| Ambidextre | 5 | pas de malus de mauvaise main |
| Esprit mentor | 5 | un totem : bonus et contrainte |
| Résistance à la douleur | 5 par niveau, 3 au plus | ignore autant de cases pour les blessures (champ `douleur_ignoree`) |
| Dur à cuire | 10 | +1 dé pour encaisser |
| Volonté de vivre | 5 par niveau, 3 au plus | une case de plus avant la mort |
| Terrain connu | 10 | +2 dés sur son territoire |
| Bonne impression | 5 | +2 dés à une première rencontre |
| Passe-partout | 10 | +1 au seuil pour qui veut le décrire |
| Mémoire photographique | 10 | +2 dés pour se rappeler |
| Cran | 5 | +2 dés contre la peur |
| Guérison rapide | 10 | +2 dés aux jets de guérison |
| Dextérité de codeur | 10 | +2 dés à une action matricielle |

| Défaut | PC rendus | Effet |
|---|---|---|
| Dépendance | 5 à 30 | manque et malus selon la gravité |
| Allergie | 5 à 20 | malus au contact |
| SINner | 5 ou 10 | citoyen ou criminel fiché |
| Malchance | 20 | un point de Chance peut se retourner |
| Paralysie au combat | 20 | initiative divisée par deux au premier tour |
| Gremlins | 5 par niveau, 4 au plus | l'électronique tombe en panne |
| Incompétent | 5 | un groupe de compétences lui est fermé |
| Douillet | 10 | blessures : un dé par 2 cases |
| Pacifiste | 5 ou 10 | ne tue pas |
| Grillé | 5 | séquelles d'une CI noire |
| Système sensible | 15 | Essence perdue doublée |
| Rustre | 20 | compétences sociales à un dé près impossibles |
| Inculte | 20 | compétences techniques limitées |

## Pouvoirs d'adepte (195-197)

Coût en points de pouvoir. Leur effet va sur la fiche : attributs dans `caracs_augmentees`, dés dans `bonus`, armure dans `armure`, passes dans `passes`.

| Pouvoir | Coût | Effet |
|---|---|---|
| Accroissement d'attribut | 0,25 | Magie + niveau : l'attribut monte quelques instants |
| Sens du combat | 0,5 par niveau | +1 dé à la défense et à la surprise |
| Frappe critique | 0,25 par niveau | +1 aux dommages à mains nues |
| Perception améliorée | 0,25 par niveau | +1 dé de Perception |
| Compétence améliorée | 0,5 (combat) ou 0,25 par niveau | +1 dé ; au plus la moitié du niveau |
| Attribut physique amélioré | 0,75 par niveau | +1 |
| Réflexes améliorés | 1,5 ; 2,5 ; 4 | +1 Réaction et +1 passe par niveau |
| Sens amélioré | 0,25 | vision nocturne, thermographique, odorat… |
| Mains mortelles | 0,5 | dommages physiques à mains nues, atteint les esprits |
| Armure mystique | 0,5 par niveau | +1 en balistique et en impact |
| Résistance aux sorts | 0,5 par niveau | +1 dé contre les sorts |
| Résistance à la douleur | 0,5 par niveau | ignore une case |
| Guérison rapide | 0,25 par niveau | +1 dé de guérison |
| Kinésique | 0,5 par niveau | +1 dé aux tests sociaux |
| Perception astrale | 1 | voit l'astral |

## La fiche

`"type": "pj"`, `metatype`, `archetype`, `caracs` (naturelles), `caracs_augmentees` (seulement celles qui changent), `chance` {max, actuels}, `essence`, `magie`, `tradition` (Hermétique ou Chamanique), `initiative`, `passes`, `vitesse`, `vision`, `allonge`, `armure` {balistique, impact} portée et naturelle ensemble, `physique` et `etourdissant` {max, actuels}, `competences`, `groupes`, `specialisations`, `connaissances`, `langues`, `traits`, `augmentations`, `pouvoirs`, `sorts`, `programmes`, `matrice` (Réponse, Signal, Système, Pare-feu), `armes`, `contacts`, `equipement`, `nuyens`, `nuyens_depenses`, `karma`.

- Une compétence de groupe s'écrit dans `competences`, au niveau du groupe ; `groupes` sert au calcul des PC.
- **Arme** : `nom`, `competence`, `degats` (« 5P », « 6E(e) », « 9P(f) »), `pa`, `modes` (« SA/TR »), `recul`, `portees`, `chargeur`, `allonge`, `specialisation` (vrai : +2). La Force est déjà comptée dans les dommages.
- `bonus_encaissement` (Dur à cuire, os renforcés, densité osseuse) et `bonus_defense` (Sens du combat) : des dés que l'outil ajoute seul.
- `passes` : passes d'initiative en tout. `munitions` d'une arme : un autre compteur que « Chargeur (NOM) ».
- **Smartlink, compétence améliorée** : `fiche.py bonus`, pour que l'outil l'ajoute.
