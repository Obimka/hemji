# Hemji, maître de jeu IA

[![Tests](https://github.com/Obimka/hemji/actions/workflows/tests.yml/badge.svg)](https://github.com/Obimka/hemji/actions/workflows/tests.yml)

Hemji est un maître de jeu pour des parties de jeu de rôle **à un joueur, en français**, mené par un agent de code (Claude Code, OpenCode, pi ou oh-my-pi). Il joue le monde et les PNJ, applique les règles, lance les dés, tient les fiches et met à jour un petit site où le joueur suit sa campagne : scénarios, personnage, rencontres, lieux, chroniques et notes.

Jeux fournis :

- **Babylon**, règles, univers, bestiaire et illustrations du site [babylon.terium.org](https://babylon.terium.org), diffusés avec autorisation ;
- **In Nomine Satanis / Magna Veritas** (4ᵉ édition), avec les livres de base en PDF, diffusés librement sur [xxiemeciel.com](https://www.xxiemeciel.com/ins_ebookv4_01.php) ;
- **Pathfinder** (première édition), règles résumées d'après le wiki [pathfinder-fr.org](https://www.pathfinder-fr.org) (licence OGL) ;
- **Rectum**, règles et univers résumés d'après le site [rectum.terium.org](https://rectum.terium.org), images en noir et blanc ;
- **Rêve de Dragon** (2ᵉ édition), règles résumées ; les livres, sous droits, ne sont pas fournis ;
- **Shadowrun** (4ᵉ édition anniversaire), règles résumées ; les livres, sous droits, ne sont pas fournis.

D'autres jeux s'ajoutent avec un simple dossier : voir [`jeux/LISEZMOI.md`](jeux/LISEZMOI.md).

![Un combat de Rêve de Dragon : le plan, l'ordre des tours, les derniers jets, la fiche et la conversation avec Hemji](docs/captures/jeu.jpg)

## Le site

Le site affiche ce que le joueur connaît, jamais les secrets du MJ. Chaque jeu a ses couleurs, et chaque personnage nommé son portrait, dans un style propre au jeu.

| | |
|---|---|
| ![Mes campagnes](docs/captures/campagnes.jpg) | ![Le scénario en cours : objectifs, échéances et fil de l'histoire](docs/captures/scenario.jpg) |
| ![Les personnages rencontrés](docs/captures/rencontres.jpg) | ![Les lieux visités](docs/captures/lieux.jpg) |
| ![Fiche d'une haut-rêvante de Rêve de Dragon](docs/captures/personnage.jpg) | ![Fiche d'un démon d'In Nomine Satanis](docs/captures/in-nomine-satanis.jpg) |

![Fiche d'une prétirée de Pathfinder](docs/captures/pathfinder.jpg)

La page « En jeu » réunit ce qui sert pendant la partie : la scène, la fiche et les derniers jets. Presque chaque scène a son plan, qui montre les pièces découvertes et les pions ; on peut le zoomer et le faire glisser. En combat, à son tour, le joueur y déplace son pion en touchant une case.

### Plans, donjons et villes

Hemji décrit un lieu en quelques mots, les outils et le site font le reste : murs, sols, meubles, lumière.

| | |
|---|---|
| ![Une crypte en cours d'exploration](docs/captures/plan-crypte.jpg) | ![Une ville médiévale, avec ses quartiers encore inconnus](docs/captures/plan-ville.jpg) |

- **Grands lieux** : crypte, donjon, grotte, mine, égouts, château, bunker, manoir, hôtel, bureaux, hôpital, prison, vaisseau ou navire, inventés et meublés par l'outil, jusqu'à six étages reliés par des escaliers.
- **Villes et villages** : une carte par quartiers, de style village, médiéval, victorien, moderne ou futuriste. Elle montre où est le personnage et les adresses qu'il connaît.
- **Ce qui est inconnu le reste** : pièces, étages et quartiers n'apparaissent qu'une fois découverts. Quand Hemji mène la partie dans le site, toucher un « ? » du plan ou « Y aller » prépare l'action dans le champ de saisie.
- **Le récit suit le plan** : à chaque pièce, l'outil rappelle à Hemji ce qu'elle contient et où mènent ses portes.

Sur téléphone, la conversation avec Hemji occupe l'écran ; le plan, la fiche et le carnet restent à portée de pouce.

<img src="docs/captures/telephone.jpg" alt="La conversation avec Hemji sur téléphone, pendant un combat" width="300">

Survolez le nom d'un personnage, d'un lieu ou d'une compétence dans la conversation : une bulle rappelle ce que le joueur en sait. Une campagne se supprime en bas de sa page, après avoir recopié son titre ; elle part à la corbeille (`donnees/.corbeille/`, `secrets/.corbeille/`), d'où on peut la remettre à la main, dans le dossier de son jeu. Gardée sur Nextcloud, elle part dans la corbeille de Nextcloud, qui sait la restaurer.

## Jouer avec Claude Code, pas à pas

1. **Installez Claude Code** et connectez-vous (abonnement Claude Pro ou Max, ou clé d'API) : voir [la documentation de Claude Code](https://code.claude.com/docs). Sous Windows, l'installateur s'en charge (voir plus bas).
2. **Récupérez Hemji** :
   ```sh
   git clone https://github.com/Obimka/hemji.git
   cd hemji
   ```
3. **Lancez Hemji depuis ce dossier**, c'est important : c'est là qu'il trouve ses consignes, ses outils et vos parties.
   ```sh
   claude --agent hemji
   ```
   Dites-lui simplement bonjour, ou ce que vous voulez jouer. Dans une session Claude Code déjà ouverte dans ce dossier, la commande `/jouer` fait la même chose, avec une demande facultative : `/jouer nouvelle campagne pathfinder`, `/jouer reprendre Les Pierres qui chantent`.
4. **Créez la campagne avec lui** : il demande le jeu, l'ambiance, les sujets à éviter, puis votre personnage, à créer ensemble ou prêt à jouer.
5. **Ouvrez le site** : Hemji le lance s'il ne tourne pas et vous donne son adresse, http://127.0.0.1:8765. Gardez-le à côté de la conversation : scène, personnage, rencontres et lieux s'y mettent à jour pendant la partie, et les dés y roulent à chaque jet.
6. **Jouez** en décrivant ce que fait votre personnage, à la première personne : « Je fouille le bureau du notaire. » Hemji lance les dés quand l'issue est incertaine. Pour lui parler hors jeu (une règle, une pause, un doute), mettez votre phrase entre parenthèses. Notez ce qui vous intrigue dans la page « Mes notes » du site : il les lit, sans jamais les modifier.
7. **Arrêtez quand vous voulez** : « J'arrête pour ce soir. » Hemji note où en est l'histoire, puis vous pouvez fermer Claude Code. Pour reprendre, relancez `claude --agent hemji` (ou `/jouer`) dans une nouvelle conversation : il repart des fichiers de la partie, avec un « Précédemment… ».
8. **À la fin d'un chapitre**, Hemji fait écrire son récit (page « Chroniques » du site), attribue l'expérience, et propose de continuer dans une nouvelle conversation : c'est moins cher, et il garde mieux le fil.

Claude Code demande votre accord avant les commandes qu'il ne connaît pas ; celles de Hemji (dés, fiches, site) sont autorisées d'avance par `.claude/settings.json`. `/usage` (abonnement) ou `/cost` (clé d'API) montre ce que la partie a consommé.

## Hemji dans le site

Le site peut aussi mener la partie lui-même, sans agent installé : un panneau « Hemji » à droite de la page, où l'on joue dans le navigateur. Le meneur a les mêmes consignes que dans Claude Code (`.claude/agents/hemji.md`, plus `site/meneur.md`) et les mêmes outils : un shell et Python tournent dans la page, en WebAssembly ([hardness](https://github.com/Bornholm/hardness)). Le serveur garde la clé de l'IA et relaie les appels au modèle.

```sh
python3 site/preparer.py      # une fois : hardness et Python pour le navigateur (28 Mo, dans site/vendor/)
HEMJI_IA_URL=https://…/v1 HEMJI_IA_CLE=… HEMJI_IA_MODELE=… python3 site/serveur.py
```

Toute API compatible OpenAI convient (`HEMJI_IA_MODELES` limite la liste des modèles proposés). Dans le panneau :

- **Où garder les parties** (menu ⚙) : sur le serveur (`donnees/` et `secrets/`), dans ce navigateur, ou dans un dossier Nextcloud (`HEMJI_NEXTCLOUD_URL`, `HEMJI_NEXTCLOUD_UTILISATEUR`, `HEMJI_NEXTCLOUD_MOT_DE_PASSE` avec un mot de passe d'application, `HEMJI_NEXTCLOUD_DOSSIER`).
- Les dialogues se distinguent du récit, avec le portrait de qui parle quand le personnage est connu.
- Une ligne dit ce que fait Hemji (« lance les dés… »). Ses notes sont dans les boîtes « En coulisses », fermées au départ ; **Coulisses** (menu ⚙) y ajoute ses commandes, qui peuvent dévoiler l'intrigue, et affiche sous chaque réponse ce qu'elle a consommé : appels à l'IA, jetons lus (dont en cache, moins chers) et écrits.
- Une conversation appartient à sa campagne : ouvrir une autre campagne met la première de côté, et propose d'en commencer une nouvelle ou d'en reprendre une. **Nouvelle conversation** (menu ⚙ sur téléphone) allège ce que l'IA relit à chaque réponse : Hemji repart des fichiers de la partie et des derniers échanges.
- Si l'IA tombe en panne (erreur 502, connexion perdue…), le site réessaie trois fois, puis s'arrête et propose **Réessayer**. Le message est gardé, et Hemji reprend où il en était, même après avoir fermé la page.
- Les anciennes sorties d'outils sont raccourcies avant d'être renvoyées à l'IA. Quand la conversation devient tout de même longue (environ 60 000 jetons par appel), Hemji fait le point : il repart des fichiers, d'une note qu'il écrit et des derniers échanges, et le joueur garde toute la conversation à l'écran. Si cela échoue, le site propose d'ouvrir une nouvelle conversation.
- L'écran du téléphone reste allumé pendant que Hemji répond, si le navigateur le permet (site en https).
- **Journal des erreurs** (menu ⚙) : commandes ratées et pannes de l'IA dans la campagne, sans noms ni citations (`secrets/JEU/CAMPAGNE/.conversations/erreurs.jsonl`).
- « Reprendre » rouvre une conversation précédente, ou la supprime (la partie, elle, ne change pas). Elles sont gardées avec la campagne (`secrets/JEU/CAMPAGNE/.conversations/`), et se retrouvent donc sur un autre appareil.
- L'interrupteur « Hors jeu » permet de parler à Hemji sans faire agir le personnage, tant qu'il est allumé.
- Un jet public que Hemji oublie dans son récit est ajouté par le site sous sa réponse. Un jet caché est annoncé, sans son résultat.
- Hemji propose une action dans le champ de saisie ; les dés roulent sur la page ; le texte hors jeu et les rappels de règles sont mis à part.
- Une liste des jeux et de leurs personnages prêts à jouer (quatre par jeu) ouvre chaque nouvelle conversation. Un clic sur un personnage le présente, un second bouton lance la partie avec lui.

Images : `HEMJI_IMAGES_URL`, `HEMJI_IMAGES_CLE` et `HEMJI_IMAGES_MODELE` pour une API d'images compatible OpenAI ; sinon, le générateur local décrit dans les prérequis.

## Comptes

Sans compte, le site n'accepte que cette machine, sans connexion. Le premier compte l'ouvre à plusieurs joueurs :

```sh
python3 site/comptes.py ajouter VOTRE-NOM --admin --parties-du-serveur
```

Il faut alors se connecter. Chaque compte a ses parties (`comptes/ID/`), sauf celui créé avec `--parties-du-serveur`, qui reprend `donnees/` et `secrets/`, ceux que voit Claude Code. Le bouton à son nom, en haut à droite, ouvre la page « Mon compte » : mot de passe, IA et Nextcloud personnels, et pour les administrateurs, les comptes et les jeux visibles par chacun. Les mots de passe sont hachés (scrypt), les sessions durent trente jours, `comptes/` n'est jamais publié.

Dans la liste des comptes, « Voir ses parties » ouvre à un administrateur les campagnes d'un autre joueur, avec les pages habituelles et un bandeau qui rappelle de qui elles sont :

- en lecture seule : le serveur refuse toute écriture, toute suppression et tout appel à l'IA dans la partie d'un autre ;
- comme le joueur les voit : ni les secrets du MJ, ni ses notes personnelles ;
- avec ses conversations avec Hemji : ses messages et les réponses, sans les coulisses (commandes, rappels, notes de travail du MJ) ;
- seulement les parties gardées sur le serveur : celles du navigateur ou du Nextcloud d'un joueur n'y sont pas.

Chaque joueur en est prévenu dans « Mon compte ». Un compte ordinaire ne peut pas voir les parties des autres.

Claude Code continue de marcher à côté : Hemji y met le site à jour par `python3 site/serveur.py --api`, qui écrit directement les fichiers, sans connexion.

## Héberger le site

Le site s'héberge en image Docker, derrière Caddy pour le https : voir [`deploiement/LISEZMOI.md`](deploiement/LISEZMOI.md). L'image se construit depuis le dépôt et s'envoie au serveur par SSH, sans registre. Depuis Claude Code, `/deployer` fait tout : construire et envoyer l'image, préparer le serveur, démarrer, vérifier. Vous ne tapez vous-même que le mot de passe du premier compte et, si vous le souhaitez, les clés dans `hemji.env`.

## Sous Windows, en trois clics

Un installateur s'occupe de tout (Git, Python, Claude Code, le jeu et une icône sur le bureau). Suivez le guide pas à pas : [`windows/LISEZMOI.md`](windows/LISEZMOI.md).

## Prérequis

- Python 3.10 ou plus, sans dépendance.
- Un des agents ci-dessous, avec un modèle capable (les parties sont longues).
- Facultatif : un générateur d'images pour les portraits et les lieux. Utiliser [cf-image-bridge](https://github.com/Obimka/cf-image-bridge) (génération d'images via Cloudflare Workers AI) : suivre son installation, skill Claude Code comprise. `outils/images.py` appelle `~/.claude/skills/cf-image-bridge/scripts/generate.py`, ou le script indiqué par la variable `HEMJI_IMAGES` (il reçoit `--out CHEMIN` et la description de l'image). Sur un serveur, `HEMJI_IMAGES_URL` (et `HEMJI_IMAGES_CLE`) appellent directement une API d'images compatible OpenAI, cf-image-bridge compris. Sans lui, tout fonctionne : chaque personnage reçoit un portrait d'attente (ses initiales aux couleurs du jeu), et les lieux restent sans illustration.

```sh
git clone https://github.com/Obimka/hemji.git
cd hemji
python3 site/serveur.py        # puis http://127.0.0.1:8765
```

## Ce que ça coûte

Hemji ne coûte rien en lui-même, mais une partie consomme beaucoup de tokens chez le fournisseur du modèle. À chaque réponse, l'agent relit toute la conversation, les règles et les fichiers qu'il a ouverts. Une séance coûte donc d'autant plus cher qu'elle dure, et le modèle doit être capable : un petit modèle perd le fil, oublie les règles et trahit les secrets.

- **Avec un abonnement** (Claude Pro ou Max), les parties entament les limites d'usage de l'abonnement, sans facture en plus. Une longue séance peut atteindre la limite de la période : `/usage` montre où vous en êtes.
- **Avec une clé d'API**, chaque token est facturé. `/cost` donne le coût de la session en cours : regardez-le après une première séance pour estimer le budget d'une campagne.
- **Pour dépenser moins** : une conversation par chapitre (Hemji le propose à la fin de chacun, et `memoire.py reprise` résume la situation en une page pour la suivante). Le récit de fin de chapitre est confié à un subagent, qui ne relit pas toute la partie et tourne sur Sonnet ; Hemji, lui, tourne sur Opus quand il est lancé par `claude --agent hemji` (champ `model` de `.claude/agents/`).
- **Images** : avec cf-image-bridge, l'offre gratuite de Cloudflare Workers AI donne 10 000 « neurons » par jour, soit à peu près 96 images avec `flux-2-klein-4b`, ou 173 avec `flux-schnell` (chiffres de son README). Un scénario en demande en général moins d'une dizaine : quelques portraits et deux à quatre lieux.

## Installer l'agent

Tout est dans le dépôt : il suffit de lancer l'agent **depuis la racine du projet**. Hemji est décrit dans `.claude/agents/hemji.md`, le chroniqueur (qui écrit le récit de chaque chapitre) dans `.claude/agents/chroniqueur.md`, et la commande `jouer` dans `.claude/skills/jouer/`. `.claude/settings.json` autorise d'avance les commandes de Hemji (outils du projet, site local, fichiers de `donnees/` et `secrets/`), pour que Claude Code ne demande pas l'accord du joueur à chaque jet ; le reste demande toujours.

### Claude Code

```sh
claude --agent hemji
```

Ou, dans une session ordinaire, la commande `/jouer`. Le déroulé d'une partie est décrit dans « [Jouer avec Claude Code, pas à pas](#jouer-avec-claude-code-pas-à-pas) ».

### OpenCode

Le dépôt fournit `.opencode/agent/hemji.md` (agent principal) et `.opencode/agent/chroniqueur.md` (subagent), qui renvoient aux fichiers de `.claude/agents/`.

```sh
opencode --agent hemji
```

Ou lancez `opencode` et choisissez **hemji** avec la touche Tab. OpenCode trouve aussi la skill `jouer` dans `.claude/skills/`.

### pi

pi lit `CLAUDE.md` tout seul ; on lui donne la skill `jouer` :

```sh
pi --skill .claude/skills/jouer
```

puis, dans la session : `/skill:jouer`. pi n'a pas de subagent : Hemji écrit alors lui-même le récit de fin de chapitre, en suivant `.claude/agents/chroniqueur.md`.

Pour ne pas répéter l'option, copiez ou liez la skill dans un dossier que pi parcourt : `mkdir -p .agents/skills && ln -s ../../.claude/skills/jouer .agents/skills/jouer`.

### oh-my-pi (omp)

omp charge `CLAUDE.md` et les skills de `.claude/skills/` :

```sh
omp
```

puis `/skill:jouer`. Pour démarrer directement dans le rôle : `omp --append-system-prompt .claude/agents/hemji.md`.

## Jouer

Au premier lancement, Hemji propose de créer une campagne : choix du jeu, du ton, des sujets à éviter, puis du personnage (à créer ou prêt à jouer). Ouvrez le site à côté : il se met à jour pendant la partie, et les dés y roulent à chaque jet.

### Des règles appliquées par les outils

Hemji raconte et décide pour les PNJ ; les outils appliquent les règles du jeu. Ils ajoutent les bonus de la fiche, tiennent compte des états et de la portée, décomptent les munitions, jouent les adversaires à leur tour d'initiative et annoncent une riposte avant qu'elle ne tombe. Ce qui est automatique dépend du jeu : voir [`jeux/LISEZMOI.md`](jeux/LISEZMOI.md).

### Clémence

Elle règle ce que coûte une défaite, jamais les dés ni les règles :

| Niveau | Quand ça tourne mal |
|---|---|
| `clément` | Du temps, un objet, une dette ; la mort est très rare |
| `équilibré` (par défaut) | La suite logique ; la mort est possible si le danger était annoncé |
| `rude` | Des conséquences entières, sans secours de hasard |

À tous les niveaux, un danger se voit venir et laisse au moins une issue. Hemji choisit d'après l'ambiance demandée ; dites-lui en cours de partie si c'est trop dur ou trop facile, et il change le niveau.

### À la main

Les commandes sont aussi utilisables à la main :

```sh
python3 outils/partie.py                 # campagnes et scénario en cours
python3 outils/partie.py campagne demo --titre "Les Cendres de Varisie" --jeu pathfinder --clemence rude
python3 outils/des.py --help             # dés du jeu de la campagne en cours
python3 outils/lieu.py batir crypte --theme crypte --nom "La crypte" --description "Des marches usées." --salles 10 --etages 2
python3 outils/lieu.py --help            # plans, grands lieux et villes
```

## Organisation

| Dossier | Contenu |
|---|---|
| `jeux/JEU/` | Ce qui est propre à un jeu : manifeste, règles, dés, prétirés |
| `outils/` | Outils communs : campagnes, dés, fiches, combats, temps, lieux, plans, villes, mémoire, portraits |
| `site/` | Le site du joueur, Hemji intégré (`agent.js`, `meneur.py`), les comptes (`comptes.py`), Nextcloud (`nuage.py`) |
| `deploiement/` | L'image Docker, Caddy et le guide pour héberger le site |
| `donnees/` | Les campagnes, côté joueur, rangées par jeu : `donnees/JEU/CAMPAGNE/` (créé à la première partie, hors du dépôt) |
| `secrets/` | Les notes du MJ, rangées de même, jamais servies par le site (hors du dépôt) |
| `comptes/` | Les comptes du site et leurs parties, s'il y en a (hors du dépôt) |

Tests :

```sh
python3 -m unittest discover -s outils
python3 -m unittest discover -s jeux/babylon
python3 -m unittest discover -s jeux/pathfinder
python3 -m unittest discover -s jeux/in-nomine-satanis
python3 -m unittest discover -s jeux/reve-de-dragon
python3 -m unittest discover -s jeux/rectum
python3 -m unittest discover -s jeux/shadowrun
```

GitHub Actions les lance à chaque push, sous Linux et Windows (`.github/workflows/tests.yml`).

## Licence

Copyright (C) 2026, les auteurs de Hemji.

Le code de Hemji et ses consignes sont publiés sous la **licence publique générale GNU Affero, version 3** ([`LICENSE`](LICENSE), `AGPL-3.0-only`). Vous pouvez l'utiliser, le modifier et le partager. Si vous hébergez une version modifiée pour d'autres, vous devez leur en proposer le code source.

Cette licence ne couvre pas ce qui appartient à d'autres :

- les règles de Pathfinder, résumées d'après pathfinder-fr.org, sous licence OGL ;
- les univers, les noms et les livres des jeux (Babylon, In Nomine Satanis / Magna Veritas, Pathfinder, Rectum, Rêve de Dragon, Shadowrun), avec leurs textes, leurs images et leurs scans, qui restent à leurs ayants droit ;
- les composants installés par `site/preparer.py` (hardness, Python pour le navigateur), chacun sous sa propre licence.
