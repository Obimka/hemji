# Hemji, maître de jeu IA

[![Tests](https://github.com/Obimka/hemji/actions/workflows/tests.yml/badge.svg)](https://github.com/Obimka/hemji/actions/workflows/tests.yml)

Hemji est un maître de jeu pour des parties de jeu de rôle **à un joueur, en français**, mené par un agent de code (Claude Code, OpenCode, pi ou oh-my-pi). Il joue le monde et les PNJ, applique les règles, lance les dés, tient les fiches et met à jour un petit site où le joueur suit sa campagne : scénarios, personnage, rencontres, lieux, chroniques et notes.

Jeux fournis :

- **In Nomine Satanis / Magna Veritas** (4ᵉ édition), avec les livres de base en PDF, diffusés librement sur [xxiemeciel.com](https://www.xxiemeciel.com/ins_ebookv4_01.php) ;
- **Pathfinder** (première édition), règles résumées d'après le wiki [pathfinder-fr.org](https://www.pathfinder-fr.org) (licence OGL).

D'autres jeux s'ajoutent avec un simple dossier : voir [`jeux/LISEZMOI.md`](jeux/LISEZMOI.md).

![Le scénario en cours : objectifs, échéances, journal et derniers jets](docs/captures/scenario.jpg)

## Le site

Le site affiche ce que le joueur connaît, jamais les secrets du MJ. Chaque jeu a ses couleurs, et chaque personnage nommé son portrait, dans un style propre au jeu.

| | |
|---|---|
| ![Mes campagnes](docs/captures/campagnes.jpg) | ![Fiche d'un démon d'In Nomine Satanis](docs/captures/personnage.jpg) |
| ![Les personnages rencontrés](docs/captures/rencontres.jpg) | ![Les lieux visités](docs/captures/lieux.jpg) |

![Fiche d'une prétirée de Pathfinder](docs/captures/pathfinder.jpg)

## Sous Windows, en trois clics

Un installateur s'occupe de tout (Git, Python, Claude Code, le jeu et une icône sur le bureau). Suivez le guide pas à pas : [`windows/LISEZMOI.md`](windows/LISEZMOI.md).

## Prérequis

- Python 3.10 ou plus, sans dépendance.
- Un des agents ci-dessous, avec un modèle capable (les parties sont longues).
- Facultatif : un générateur d'images pour les portraits et les lieux. Utiliser [cf-image-bridge](https://github.com/Obimka/cf-image-bridge) (génération d'images via Cloudflare Workers AI) : suivre son installation, skill Claude Code comprise. `outils/images.py` appelle `~/.claude/skills/cf-image-bridge/scripts/generate.py`, ou le script indiqué par la variable `HEMJI_IMAGES` (il reçoit `--out CHEMIN` et la description de l'image). Sans lui, tout fonctionne : chaque personnage reçoit un portrait d'attente (ses initiales aux couleurs du jeu), et les lieux restent sans illustration.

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

Ou, dans une session ordinaire, la commande `/jouer` (avec une demande facultative : `/jouer nouvelle campagne pathfinder`).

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

Les commandes sont aussi utilisables à la main :

```sh
python3 outils/partie.py                 # campagnes et scénario en cours
python3 outils/partie.py campagne demo --titre "Les Cendres de Varisie" --jeu pathfinder
python3 outils/des.py --help             # dés du jeu de la campagne en cours
```

## Organisation

| Dossier | Contenu |
|---|---|
| `jeux/JEU/` | Ce qui est propre à un jeu : manifeste, règles, dés, prétirés |
| `outils/` | Outils communs : campagnes, dés, fiches, combats, temps, lieux, mémoire, portraits |
| `site/` | Le site du joueur |
| `donnees/` | Les campagnes, côté joueur (créé à la première partie, hors du dépôt) |
| `secrets/` | Les notes du MJ, jamais servies par le site (hors du dépôt) |

Tests :

```sh
python3 -m unittest discover -s outils
python3 -m unittest discover -s jeux/pathfinder
python3 -m unittest discover -s jeux/in-nomine-satanis
```

GitHub Actions les lance à chaque push, sous Linux et Windows (`.github/workflows/tests.yml`).
