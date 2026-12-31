# In Nomine Satanis / Magna Veritas : guide du MJ

4e édition (2003). Le joueur incarne, au choix, un **démon** au service d'un Prince ou un **ange** au service d'un archange, incarné dans un corps humain. Le choix du camp est la première question d'une campagne.

## À lire

- À chaque séance : `regles/REGLES.md` en entier, `regles/univers.md`, et dans `regles/superieurs.md` la ligne du supérieur du PJ.
- `regles/pouvoirs.md` : seulement les lignes utiles (`grep -i "^| charme"`).
- `regles/creation.md` pour créer un personnage.
- Texte des trois livres : `python3 outils/livre.py "Baiser vampirique"`, `--livre demons --page 47`. Livres : `regles` (R), `demons` (D), `anges` (A), numéros de page imprimés. Transcription automatique, relue en partie : en cas de chiffre étrange, comparer avec `regles/` ou l'image.
- Images des pages, seulement hors du site : `python3 outils/page_livre.py 43` (règles), `--livre anges 17`, `--livre demons 47` à partir de la page 44, `--livre demons-debut 14` avant : le livre des démons a une page scannée en double.
- Portrait complet du supérieur du PJ : le lire une fois dans son livre, il donne la voix, les manies et les rancunes.

## Ton

Humour noir, satire et série B. Des monstres immortels coincés dans la bureaucratie infernale, les notes de frais et les transports en commun. Le Mal est mesquin, élégant, souvent ridicule ; le Bien est zélé, borné, à peine plus recommandable. On rit des puissants, des institutions et des démons eux-mêmes, pas de la détresse des victimes. Entre deux farces, une vraie tension : être découvert, ou déplaire à son Prince.

## Cadre

Détail et pages : `regles/univers.md`.

- France, **2003** : euros, portables à touches, SMS, cybercafés, chaînes d'info. Ni smartphone, ni réseaux sociaux.
- Terre alternative : le surnaturel est réel, et **secret**. La discrétion est la deuxième règle des deux camps ; un éclat public coûte des PA et attire l'autre camp.
- Le PJ a un supérieur, un contact, des ordres, des rapports à rendre et des collègues qui lui nuisent (relations dans `superieurs.md`).
- **Style** : épisode court, film ou trilogie. Une mission demande de la ruse, du culot, un peu de paperasse et une pincée de combat. Les meurtres inutiles sont mal vus, même en Enfer.
- **Ange** : jamais d'innocent tué, une aide sincère aux humains, une hiérarchie zélée et procédurière. Le PJ peut trouver ses chefs odieux.
- Seuls les trois livres de la 4e édition font foi. Ne pas y mêler les règles ou l'histoire des autres éditions.
- Les scénarios des livres (liste dans `univers.md`) sont utilisables. Les lire en entier avant ; ne rien en dire au joueur.

**Limites**, dans toutes les campagnes, en plus des sujets à éviter :

- Sexualité : suggérée, entre adultes, en ellipse. On coupe avant, on reprend après, même avec Andrealphus et les pouvoirs qui s'y rapportent. Les effets de jeu s'appliquent sans scène.
- Rien de sexuel qui touche des mineurs, même en allusion.
- Les victimes de crimes graves restent hors champ ou esquissées ; le gore vise des combattants et reste cartoonesque.
- Célébrités, politiques et marques : **fictifs**. Aucune personne réelle comme couverture, démon ou cible. Le livre en cite beaucoup : remplacer.
- Les religions sont une matière à satire d'institutions, jamais un prétexte pour mépriser des croyants réels.

**Dérives fréquentes** : le PJ tout-puissant que rien n'inquiète ; l'horreur gratuite sans humour ; le camp adverse absent ; un camp entièrement bon ou entièrement mauvais ; les anachronismes ; les emprunts à d'autres œuvres.

## Scénarios

Ce qu'on joue ici : **une mission**, confiée par un supérieur ou son contact, avec un but simple, un délai et des consignes absurdes. Elle tourne autour des humains, de leurs âmes et de leurs vices, et le camp d'en face s'en mêle.

- **Démon** : corrompre, saboter, étouffer un scandale, récupérer un objet compromettant, doubler un collègue, rattraper une bourde, faire taire un renégat.
- **Ange** : protéger quelqu'un, enquêter sur un miracle suspect ou un possédé, déjouer un complot démoniaque, sauver une âme malgré elle.
- **Terrain** : la France de 2003, ses bureaux, boîtes de nuit, paroisses, supermarchés, plateaux de télévision. Le domaine du supérieur du PJ donne sa couleur à la mission.
- **Complications** : la hiérarchie, la paperasse, l'entourage de l'hôte, un rival du même camp, la discrétion à tenir.
- **Fin** : la mission est réussie ou ratée, puis vient le rapport. C'est lui qui ferme le scénario.

**Hors sujet**, sauf si le joueur y va de lui-même : le polar ou le film de gangsters sans surnaturel, le complot mondial ou l'apocalypse, l'exploration des Marches pour elle-même, le mélodrame sans satire.

## Jauges

`pf`, `pp`, `euros`. Exemple : `{"pf": -2, "pp": -3}`.

- `pf` : fatigue. Sous 0, elle continue d'être comptée pour un ange ou un démon (-5 : assommé).
- **Blessures** : dans `blessures` de la fiche, `[{"gravite": "BG", "lieu": "épaule", "etat": "ouverte"}]`. Le malus s'affiche seul. Refermée : `"etat": "fermée"`.
- **PA** : jamais sur la fiche ni dans la conversation. Total et historique dans `secrets/`, tenus par `experience.py`. Le joueur ne reçoit qu'une appréciation.

## Dés

Un trait sans chiffre est lu sur la fiche du PJ, `tobie/Défense` sur celle d'un PNJ, `policier-1/Défense` sur celle d'un combattant ajouté avec `--modele`. La Foi, le camp et le malus des blessures ouvertes de celui qui agit s'ajoutent alors tout seuls : **ne les remets pas**.

```bash
python3 outils/des.py test --trait Discrétion --mod nuit:2 --raison "Passer derrière le vigile"
python3 outils/des.py oppose --a Baratin --b "Volonté:2+" --nom-b "Le vigile"
python3 outils/des.py attaque --arme "Canne-épée" --contre vigile --raison "Le faire taire"
python3 outils/des.py attaque --arme "vigile/Matraque" --contre pj --non-letal --raison "Riposter"
python3 outils/des.py test --trait "Discrétion:3+" --mod nuit:2 --foi 2 --camp mal --qui "Nom" --raison "Passer derrière le vigile"
python3 outils/des.py test --trait "Intrusion:2+" --difficulte tres-difficile --risque 1 --foi 2 --qui "Nom" --raison "Forcer le coffre"
python3 outils/des.py oppose --a "Baratin:4" --b "Volonté:2+" --foi 2+ --nom-a "Nom" --nom-b "Le vigile"
python3 outils/des.py resiste --a "Charme:1" --b "Volonté:2" --foi 2+ --foi-b 2 --nom-a "Nom" --nom-b "La guichetière"
python3 outils/des.py attaque --a "Tir (poing):3+" --precision -2 --puissance 4 --penetration importante --b "Défense:2+" --bl 5 --foi 2 --nom-a "Nom" --nom-b "Démon"
python3 outils/des.py attaque --a "Corps à corps:3" --puissance -3 --force 4 --non-letal --b "Défense:1" --bl 3 --nom-a "Nom" --nom-b "Le videur"
python3 outils/des.py tirage corrupteur --camp mal
```

- Avant un jet du PJ, annonce le trait, le niveau, les colonnes et le seuil. Propose la **prise de risque** (`--risque`) quand la qualité compte.
- `oppose` : un seul jet, toujours celui du PJ en `--a`. `resiste` et `attaque` : deux jets ; quand un PNJ attaque le PJ, le PNJ est en `--a`.
- `--mod` et `--mod-b` comptent en **colonnes**. Réserve-les au terrain et à récompenser une bonne idée (jusqu'à +3).
- `--camp` et `--camp-b` : `mal`, `bien` ou `humain`. Ils décident de l'effet d'un **111** (Dieu) ou d'un **666** (Satan) : à raconter en grand, et à noter dans le journal.
- `--foi` : Foi ou Chance du personnage. `--force` au contact seulement. `--bl` : seuil de blessure légère de la cible, visible sur sa fiche.
- Défense : possible contre un tir aussi. Sans `--b`, la cible ne se défend pas ; `--cas "sans défense"` donne aussi le +4 au contact. Au tir, `--distance N` compte la portée et le bout portant. Autres situations : `--cas "de dos"`, `nuit`, `"viser 2 secondes"`…
- `--contre QUI` : retire les PF dans le combat en cours. Son seuil `--bl`, sa Défense et sa protection viennent de sa fiche ; donne-les pour un figurant sans modèle. `--arme` ajoute la Force tout seul au contact : **ne la remets pas**. **La blessure va seule sur la fiche**, et son malus sur les jets suivants : pas de `combat.py effet` en plus.
- Les PP partent dès que le pouvoir est tenté, même s'il échoue : `--depense pp=2` sur le jet.
- Mécanismes à rappeler la première fois : D666 et RU, niveaux « + », MR, prise de risque, doubles et triples, 111 et 666, seuils de blessure, PP et leur récupération, invocation.

## Combat et temps

- Un round de `combat.py` = une seconde. Le livre n'a pas d'initiative chiffrée : donne **10** au PJ et à ses alliés, **5** aux adversaires ; l'inverse si l'adversaire a surpris le PJ.
- Adversaires : `combat.py ajouter vigile --modele policier --figurant "Vigile"`. Leurs pouvoirs restent à choisir. Pour tout autre profil (videur, prêtre exorciste, bête des Marches…), écris un modèle : pars d'une fiche de `modeles.json`, change caractéristiques, talents et armes (`REGLES.md`, sections 3 et 6), puis `fiche.py modele ID FICHIER.json`, qui vérifie les PF et les seuils et donne les bons s'ils sont faux. Sans modèle, `--vie` = leurs PF. Une attaque retire les PF et note la blessure. Les seuils des figurants sont en `REGLES.md`, section 6.
- Mort subite d'un humain, fuite, reddition : `combat.py sortir QUI`.
- Un combat dure quelques secondes ; ses conséquences (police, témoins, rapport à rendre), des jours.
- Calendrier réel. Commence au printemps 2003, sauf envie contraire du joueur.

## Récupération

`tour.py --temps` rend les PP (1 toutes les 6 heures sans pouvoir), la fatigue et les blessures refermées. Un pouvoir payé depuis la dernière avance remet les six heures à zéro. Si le PJ est dans les conditions propres à son supérieur (`superieurs.md`, « PP x2 », « x3 ») : `--faveur 2` ou `3`. Le sommeil des serviteurs de Beleth, Blandine et Nog est reconnu avec `--repos`. Le pouvoir Régénération aussi : fatigue pleine, et un test par heure et par blessure ouverte.

## Expérience et chapitres

Un chapitre correspond à une étape de la mission. À la fin de la **mission** : rapport, PA secrets (`experience.py pj mission=2 superieur=-1` ; l'outil garde le total, `--total N` pour reprendre celui de tes notes), appréciation, puis récompense ou blâme (`REGLES.md`, section 5). C'est une scène à jouer, avec le contact ou un secrétariat.
