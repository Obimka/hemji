---
name: deployer
description: Déployer ou mettre à jour le site Hemji sur un serveur, en image Docker derrière Caddy (https), par SSH. À utiliser quand l'utilisateur veut héberger Hemji, le mettre en ligne, le déployer ou mettre à jour le serveur.
---

Déploie le site Hemji sur un serveur de l'utilisateur, avec le kit de `deploiement/` (lire `deploiement/LISEZMOI.md`) : l'image Docker de Hemji, Caddy devant pour le https, les parties et les comptes dans des volumes Docker. Demande de l'utilisateur, s'il en a donné une :

$ARGUMENTS

## Ce qu'il faut savoir avant de commencer

Demande ce qui manque, en une seule question :
- **Le serveur** : un nom d'hôte SSH (de préférence un alias de `~/.ssh/config`) où l'utilisateur peut lancer `docker`.
- **Le nom du site** (ex. `jdr.exemple.fr`) : son DNS doit déjà pointer vers ce serveur, ports 80 et 443 ouverts.
- **Le dossier sur le serveur** : `~/hemji` par défaut.

Si un autre proxy occupe déjà les ports 80 et 443 (`ssh HOTE 'docker ps'`), ne lance pas Caddy : suis « Derrière un proxy déjà en place » du guide, et les conventions du projet qui gère ce proxy.

## Étapes

Montre chaque commande qui touche au serveur avant de la lancer, et arrête-toi à la première erreur.

1. **Vérifier l'accès** : `ssh HOTE 'docker compose version'`. Sans Docker Compose, renvoie l'utilisateur à https://docs.docker.com/engine/install/ et arrête-toi.
2. **Préparer le dossier** : `ssh HOTE 'mkdir -p DOSSIER'`, puis copier `deploiement/compose.yaml` et `deploiement/Caddyfile` (`scp`). Si `DOSSIER/hemji.env` n'existe pas, y copier `deploiement/hemji.env.exemple`, avec `HEMJI_DOMAINE` réglé sur le nom du site, et le passer en droits 600. **Ne remplace jamais un `hemji.env` existant** : il contient les clés de l'utilisateur.
3. **L'image**, construite depuis cette copie du dépôt et envoyée par SSH (elle n'est publiée sur aucun registre, ne la pousse nulle part) : `docker build -f deploiement/Dockerfile -t hemji:local .`, puis `docker save hemji:local | gzip | ssh HOTE 'gunzip | docker load'`.
4. **Les réglages** : l'IA, les images et le Nextcloud du serveur se règlent dans `DOSSIER/hemji.env` (voir les commentaires du fichier). Les clés n'apparaissent **jamais** dans une commande, dans la conversation ni dans un fichier du dépôt. Propose à l'utilisateur de le remplir lui-même : `ssh -t HOTE "nano DOSSIER/hemji.env"`. S'il demande que tu y recopies une clé de son environnement local (par exemple `XOLO_API_KEY`), fais-le sans l'afficher, avec son accord explicite pour cette clé et ce serveur, par l'entrée standard de `ssh` (ex. `printf 'HEMJI_IA_CLE=%s\n' "$XOLO_API_KEY" | ssh HOTE "..."`), en remplaçant la ligne existante.
5. **Le premier compte** : si `ssh HOTE 'cd DOSSIER && docker compose run --rm -T hemji python3 site/comptes.py liste'` n'affiche rien, l'utilisateur doit le créer lui-même, car il tape son mot de passe. Donne-lui la commande et attends qu'il dise que c'est fait :
   ```bash
   ssh -t HOTE 'cd DOSSIER && docker compose run --rm hemji python3 site/comptes.py ajouter SON-NOM --admin --parties-du-serveur'
   ```
   Ne tape jamais un mot de passe à sa place, et ne le lui demande pas dans la conversation. Sans compte, Hemji refuse de démarrer : c'est voulu.
6. **Démarrer** : `ssh HOTE 'cd DOSSIER && docker compose up -d'`, puis vérifier : `ssh HOTE 'cd DOSSIER && docker compose ps'` et `curl -s -o /dev/null -w '%{http_code}' https://NOM.DU.SITE/logo.svg` (200 attendu ; le premier certificat peut prendre une minute). En cas d'échec, lire `docker compose logs --tail 50 caddy hemji`.
7. **Rendre compte** : l'adresse du site, la version du dépôt déployée (`git log -1 --oneline`, et s'il y avait des changements non validés), ce qui reste à faire (réglages vides, compte à créer).

## Mettre à jour

Mêmes étapes 1, 3 et 6 : l'image nouvelle remplace l'ancienne, les volumes (parties, comptes, certificats) restent.

## Ajouter un jeu gardé hors du dépôt

Seulement si l'utilisateur le demande, pour un jeu dont il a le livre (dossier de `jeux/` ignoré par git) : suis « Ajouter un jeu gardé hors du dépôt » du guide. Le dossier va par SSH sur son serveur, jamais dans l'image ni dans git, et sans les PDF. Avant l'envoi, vérifie que son `jeu.json` contient `"reserve": true` et mets d'abord l'image du serveur à jour : une ancienne image ignore `reserve` et montrerait le jeu à tous. Confirme le jeu, le serveur et les comptes qui y auront droit, puis ouvre-le à ceux-là seulement (`site/comptes.py ouvrir-jeu NOM JEU`). Si `compose.override.yaml` existe déjà, complète-le sans le remplacer. Vérifie ensuite : `docker compose exec -T hemji python3 outils/livre.py --jeu JEU`.

## Reprendre des parties de cet ordinateur

Seulement si l'utilisateur le demande : cela envoie `donnees/` et `secrets/` (les secrets du MJ) sur le serveur. Confirme d'abord quelles campagnes, et vers quel serveur. Elles iront aux parties du serveur, celles du compte créé avec `--parties-du-serveur` :
```bash
tar czf - donnees/JEU/CAMPAGNE secrets/JEU/CAMPAGNE | ssh HOTE 'cd DOSSIER && docker compose run --rm -T hemji tar xzf - -C /app'
```
Ne remplace pas une campagne qui existe déjà sur le serveur sans le demander.

## À ne jamais faire

- Copier sur le serveur `comptes/` ou les livres scannés (PDF, `Fading suns/`), ni mettre dans l'image un jeu gardé hors du dépôt : `.dockerignore` les exclut, n'y change rien. Un tel jeu ne va sur le serveur que par la section « Ajouter un jeu gardé hors du dépôt », à la demande de l'utilisateur.
- Ouvrir le port 8765 de Hemji au-delà du serveur : seul Caddy est exposé.
- Supprimer les volumes (`docker compose down -v`) : ils contiennent les parties.
