# Parties de jeu de rôle avec Hemji

Un joueur, un maître de jeu IA nommé Hemji, en français. Jeux publiés : Babylon (textes et images de babylon.terium.org, avec autorisation), In Nomine Satanis, Pathfinder (première édition), Rectum (résumé de rectum.terium.org, images en noir et blanc), Rêve de Dragon (deuxième édition, sans ses livres), Shadowrun (quatrième édition, sans ses livres) ; d'autres peuvent s'ajouter (`jeux/LISEZMOI.md`). Fading Suns, sous droits, reste en local, hors du dépôt.

- **Jouer** : `/jouer`, ou `claude --agent hemji`. Rôles : `.claude/agents/hemji.md` et `.claude/agents/chroniqueur.md`.
- **Campagnes et scénarios** : `python3 outils/partie.py`
- **Site** : `python3 site/serveur.py`, puis http://127.0.0.1:8765 (API décrite en tête du fichier)
- **Hemji dans le site** : `python3 site/preparer.py` une fois (hardness et Python pour le navigateur, dans `site/vendor/`), puis lancer le site avec `HEMJI_IA_URL` et `HEMJI_IA_CLE` (API compatible OpenAI). Agent : `site/agent.js` ; serveur : `site/meneur.py` ; consignes propres au navigateur : `site/meneur.md`. Stockage Nextcloud (au choix dans le panneau) : `HEMJI_NEXTCLOUD_URL`, `HEMJI_NEXTCLOUD_UTILISATEUR`, `HEMJI_NEXTCLOUD_MOT_DE_PASSE` (mot de passe d'application), `site/nuage.py`.
- **Comptes du site** (pour l'héberger) : `python3 site/comptes.py ajouter NOM --admin --parties-du-serveur`, puis `serveur.py --hote 0.0.0.0` derrière un proxy https. Chaque compte a ses parties (`comptes/ID/`), ses réglages d'IA et de Nextcloud. Claude Code écrit par `serveur.py --api`, sans connexion, dans `donnees/` et `secrets/`. Une campagne supprimée depuis le site part dans `donnees/.corbeille/` et `secrets/.corbeille/` (sur Nextcloud, dans sa corbeille à lui).
- **Tests** : `python3 -m unittest discover -s outils`, puis la même commande avec `-s jeux/JEU` pour chaque jeu

| Dossier | Contenu |
|---|---|
| `jeux/JEU/` | Tout ce qui est propre à un jeu : règles, manifeste, dés, modèles de PNJ, personnages prêts à jouer |
| `outils/` | Communs à tous les jeux : `partie.py`, `des.py`, `fiche.py`, `combat.py`, `tactique.py`, `tour.py`, `temps.py`, `recuperation.py`, `experience.py`, `lieu.py`, `plan.py`, `batisseur.py` (grands lieux), `ville.py`, `memoire.py`, `portrait.py`, `livre.py`, `page_livre.py` |
| `site/` | Commun à tous les jeux |
| `donnees/JEU/CAMPAGNE/` | Ce que le joueur connaît, rangé par jeu, affiché par le site ; `notes.md` appartient au joueur, ne pas le modifier |
| `secrets/JEU/CAMPAGNE/` | Réservé au MJ, jamais servi par le site, sauf les faits marqués comme connus du personnage (`memoire.faits_du_joueur`) : **ne pas en révéler le contenu au joueur**, même hors partie, sauf s'il le demande explicitement |
| `Fading suns/`, `jeux/in-nomine-satanis/*.pdf` | Livres scannés, sans texte ; ne pas modifier |

Ne jamais publier `donnees/`, `secrets/`, `comptes/`, `Fading suns/`, `jeux/fading-suns/` ni les livres de Rêve de Dragon et de Shadowrun (`livres/` et PDF de `jeux/reve-de-dragon/` et `jeux/shadowrun/`) (`.gitignore`).

- Rien de propre à un jeu dans `outils/`, `site/` ou `.claude/`.
- Tout personnage nommé (PJ et PNJ) a un portrait, créé par `outils/portrait.py` pour garder un style unique par jeu.
- Tout jet passe par `outils/des.py`.
- Python standard, sans dépendance.
