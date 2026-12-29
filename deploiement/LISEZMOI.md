# Héberger Hemji

Le site et son meneur intégré tournent dans une image Docker, derrière [Caddy](https://caddyserver.com), qui obtient le certificat https tout seul. Les parties, les comptes et les certificats vivent dans des volumes Docker : mettre à jour l'image ne les touche pas.

Depuis Claude Code, la commande `/deployer` fait tout cela par SSH, en vous demandant le serveur et le nom du site. Ce guide décrit les mêmes étapes, à la main.

## Ce qu'il faut

- Un serveur avec Docker et Docker Compose ([installation](https://docs.docker.com/engine/install/)).
- Un nom de site (ex. `jdr.exemple.fr`) dont le DNS pointe vers le serveur, ports 80 et 443 ouverts.
- Une IA compatible OpenAI (adresse et clé). Facultatif : une API d'images compatible OpenAI, un Nextcloud.

## L'image

Elle n'est publiée sur aucun registre : on la construit depuis le dépôt, puis on l'envoie au serveur par SSH.

```sh
docker build -f deploiement/Dockerfile -t hemji:local .
docker save hemji:local | gzip | ssh SERVEUR 'gunzip | docker load'
```

L'image ne contient ni parties, ni comptes, ni livres scannés, ni jeux sous droits (`.dockerignore`). Le service y tourne sans droits root, et le code y est en lecture seule.

## Installer

Sur le serveur, dans un dossier (par exemple `~/hemji`), copiez `compose.yaml` et `Caddyfile`, puis les réglages :

```sh
cp hemji.env.exemple hemji.env
chmod 600 hemji.env
nano hemji.env          # nom du site, IA, images, Nextcloud
```

Créez le premier compte (le mot de passe est demandé) : sans compte, Hemji refuse de démarrer.

```sh
docker compose run --rm hemji python3 site/comptes.py ajouter VOTRE-NOM --admin --parties-du-serveur
docker compose up -d
```

Le site répond sur `https://NOM.DU.SITE` (le premier certificat peut prendre une minute). Les autres comptes se créent ensuite depuis le site : bouton à votre nom, en haut à droite, puis « Comptes ».

## Derrière un proxy déjà en place

Si le serveur a déjà un proxy https (Traefik, nginx…) sur les ports 80 et 443, gardez-le et laissez Caddy de côté. À respecter :

- ne pas publier le port 8765 : le proxy joint Hemji par un réseau Docker qui leur est réservé, sinon on pourrait contourner le proxy et falsifier `X-Forwarded-For` ;
- `HEMJI_DOMAINE` réglé sur le nom du site, `HEMJI_PROXY=1` ;
- le proxy transmet `Host`, et règle lui-même `X-Forwarded-For` et `X-Forwarded-Proto`.

## Réglages (`hemji.env`)

| Variable | Rôle |
|---|---|
| `HEMJI_DOMAINE` | Nom du site, pour Caddy ; Hemji refuse tout autre nom, dont l'adresse IP |
| `HEMJI_IA_URL`, `HEMJI_IA_CLE` | IA par défaut, compatible OpenAI ; chaque compte peut régler la sienne |
| `HEMJI_IA_MODELE`, `HEMJI_IA_MODELES` | Modèle proposé, et liste des modèles permis (vide : tous) |
| `HEMJI_IA_PERSONNELLE=1` | Chaque compte donne sa clé d'IA ; la clé du serveur ne sert jamais, l'adresse et le modèle sont proposés |
| `HEMJI_IMAGES_URL`, `HEMJI_IMAGES_CLE`, `HEMJI_IMAGES_MODELE` | API d'images compatible OpenAI (ex. [cf-image-bridge](https://github.com/Obimka/cf-image-bridge)) ; vide : portraits d'attente |
| `HEMJI_NEXTCLOUD_URL`, `_UTILISATEUR`, `_MOT_DE_PASSE`, `_DOSSIER` | Nextcloud du serveur, réservé au compte qui a les parties du serveur |
| `HEMJI_PROXY=1` | Lire l'adresse des joueurs dans `X-Forwarded-For` (Caddy) |

Sans IA à lui, chaque compte utilise celle du serveur, donc votre clé, sauf avec `HEMJI_IA_PERSONNELLE=1`. L'API d'images, elle, sert à tous. Après un changement : `docker compose up -d`.

## Mettre à jour, sauvegarder

```sh
# sur votre ordinateur, à jour du dépôt :
docker build -f deploiement/Dockerfile -t hemji:local .
docker save hemji:local | gzip | ssh SERVEUR 'gunzip | docker load'
# sur le serveur :
docker compose up -d
```

Sauvegarder les parties et les comptes :

```sh
docker compose run --rm -T hemji tar czf - donnees secrets comptes > hemji-$(date +%F).tar.gz
```

Ne lancez jamais `docker compose down -v` : il efface les volumes, donc les parties.

## Comptes, en ligne de commande

```sh
docker compose run --rm hemji python3 site/comptes.py liste
docker compose run --rm hemji python3 site/comptes.py mot-de-passe NOM
docker compose run --rm hemji python3 site/comptes.py supprimer NOM    # ses parties restent
```

Une campagne supprimée depuis le site part dans `donnees/.corbeille/` et `secrets/.corbeille/` du volume : pour la récupérer, remettez les deux dossiers dans `donnees/JEU/` et `secrets/JEU/`, sous leur nom d'origine (sans la date). Une partie gardée sur Nextcloud part dans la corbeille de Nextcloud.
