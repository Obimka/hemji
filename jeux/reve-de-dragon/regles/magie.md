# Le haut-rêve (97-125)

Un haut-rêvant éveillé envoie son **demi-rêve** dans les Terres Médianes du Rêve (TMR), une carte de 189 cases, de A1 à M15. Il marche jusqu'à une case du bon genre, y lance son sort, et l'effet arrive dans le monde au round suivant. `python3 jeux/reve-de-dragon/tmr.py J4 --vers D13` donne le chemin, `--sec` évite les cases humides, `--vers cité` trouve la plus proche.

## Une montée, round par round

1. **Monter** : 1 point de rêve, une case par round. En accéléré : 2 points, deux cases par round. Le corps reste immobile, les yeux ouverts ; un choc ou une blessure rompt la concentration.
2. **Chaque case atteinte** : `des.py rencontre --case CASE`. Une rencontre survient sur un 7.
3. **Case humide** (fleuve, lac, marais) : la maîtriser, `des.py test --trait "Points de rêve+VOIE" --difficulte -7`. Échec : hors des TMR. Échec total : souffle de Dragon en plus. Les ponts passent le fleuve à sec.
4. **Lancer** : `des.py sort --trait "Rêve+VOIE" --difficulte R --cout r`. Le demi-rêve reste sur la case d'où il a lancé.
5. **Redescendre** : au début du round suivant, on pointe la cible du doigt, visible et à portée. Fatigue : 1 point par case ou round, notée en bloc à la descente.

- La caractéristique est **Rêve** pour lancer, **Points de rêve** (la valeur du moment) pour maîtriser et résister. L'état général compte, sauf pour résister.
- **Position du demi-rêve** : garder la case dans `case_tmr`. Il attend là où on l'a laissé.
- **Portée** E1, E2… : autant de fois l'Empathie, en mètres. Sans cible valable, le sort revient sur le lanceur.
- **Résister** : Points de rêve à -8, sans compétence ni état général (`--sans-etat`), sauf indication contraire. Réussir rapporte 1 point d'expérience en Rêve.
- **Coût** : réussite, le prix ; particulière, la moitié (1 au moins) ; échec, rien ; échec total, une fois et demie et un effet erroné.
- **Mise en réserve** : 1 point de plus à la réussite, et le sort attend sur la case ; y repasser le déclenche. Autant de sorts par voie que son niveau ; jamais un rituel. Une seule réserve pour tout le fleuve.
- **Bonus de case** : chaque réussite d'un sort dans une case y ajoute 1 % pour ce sort (`bonus_cases`, option `--bonus-case`).
- **Magie impossible** (mauvais objet, contradiction) : une déchirure s'ouvre sur le lanceur.
- Zéro point de rêve : endormi, et rien ne réveille. Au-delà du triple du seuil : retour à zéro et souffle de Dragon.

## Rencontres

Trois choix, annoncés tout de suite : **maîtriser** (Points de rêve + meilleure voie, à moins la force), **se dérober** (on quitte les TMR, elle attend là jusqu'à la même heure du lendemain) ou **refouler** (elle disparaît ; 1 point de refoulement, puis `des.py refoulement`).

| Rencontre | Maîtrisée | Sinon |
|---|---|---|
| Messager des rêves | Va lancer le sort à ta place, jusqu'à sa force en cases | Rien |
| Passeur des rêves | Téléporte jusqu'à sa force en cases | Rien |
| Fleur des rêves | Autant de points de rêve que sa force | Disparaît |
| Mangeur de rêve | Disparaît | Mange autant de points de rêve que sa force |
| Changeur de rêve | Téléporte dans une case du même genre, au choix | Une case du même genre, inconnue : on ne sait plus où l'on est |
| Briseur de rêve | Disparaît | Hors des TMR |
| Reflet d'ancien rêve | Disparaît | Prisonnier ; réessayer à chaque round, 1 fatigue |
| Tourbillon blanc | Disparaît | Dérive d'une case et 1 point de rêve par round, jusqu'à la maîtrise |
| Tourbillon noir | Disparaît | De même, deux cases et 2 points de rêve |
| Rêve de Dragon | Points de rêve égaux à sa force, 1 point de seuil ; particulière : tête de Dragon | Queue de Dragon ; deux sur un échec total. Refouler coûte 2 points |

On peut laisser passer un Messager ou un Passeur sans rien faire.

## Queues, souffles et têtes de Dragon (111-117)

`des.py libre 1d100`, puis la table, ou une idée du meneur en rapport avec l'histoire.

- **Queue de Dragon** : un trouble d'un jour. 01-28 ennuis dans les TMR ; 29-33 coup de barre (3d6 de fatigue) ; 34-38 insomnie ; 39-43 donner tout son argent au premier inconnu ; 44-48 oublier une compétence ; 49-60 souvenir obsédant ; 61-65 coup de foudre ; 66-70 enlaidir ; 71-85 désir lancinant ; 86-00 idée fixe.
- **Désir lancinant** : danser nu sous la pluie, traire une vache, se rouler dans la boue, casser des œufs… Tant qu'il n'est pas satisfait, plus d'expérience par l'exercice. Se refoule pour 1 point.
- **Idée fixe** : marcher à quatre pattes, ne dire que non, refuser les portes, garder une main sur la tête… jusqu'au lendemain. Se refoule pour 1 point.
- **Souffle de Dragon** : plus grave et plus long, ne se refoule pas (114-115).
- **Tête de Dragon** : un don définitif (115-117), le plus beau des cadeaux.
- Les désirs et les ombres de Thanatos sont écrits pour des adultes : écarter ou changer ce qui gênerait le joueur.

## Retrouver ses points de rêve (118-119)

- Sous le **seuil** (`reve.seuil`), chaque heure draconique complète de sommeil rend `des.py ddr` points. Un 7 est un **rêve de Dragon** : force du total, à maîtriser ; réussi, on gagne toute sa force ; raté, rien et une queue.
- Pas de récupération au-dessus du seuil. À l'aube, qui dépasse son seuil perd 1 point.
- Une nuit de quatre heures rend donc une douzaine de points, au prix d'un risque réel.

## Apprendre (119-125)

- Expérience : une particulière à ajustement négatif, moitié dans la voie, moitié en Rêve.
- **Points de sorts** : en lisant des signes draconiques, par méditation (une heure de calme, puis un jet d'Intellect), ou dans un grimoire. Un sort coûte dix fois sa difficulté, et un jet de synthèse, Intellect + voie, dans la bonne case.
