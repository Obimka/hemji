# Parties de jeu de rôle avec Hemji

Un joueur, un maître de jeu IA nommé Hemji, en français. Jeux publiés : In Nomine Satanis, Pathfinder (première édition) ; d'autres peuvent s'ajouter (`jeux/LISEZMOI.md`). Fading Suns, sous droits, reste en local, hors du dépôt.

- **Jouer** : `/jouer`, ou `claude --agent hemji`. Rôles : `.claude/agents/hemji.md` et `.claude/agents/chroniqueur.md`.
- **Campagnes et scénarios** : `python3 outils/partie.py`
- **Site** : `python3 site/serveur.py`, puis http://127.0.0.1:8765 (API décrite en tête du fichier)
- **Tests** : `python3 -m unittest discover -s outils`, puis la même commande avec `-s jeux/JEU` pour chaque jeu

| Dossier | Contenu |
|---|---|
| `jeux/JEU/` | Tout ce qui est propre à un jeu : règles, manifeste, dés, personnages prêts à jouer |
| `outils/` | Communs à tous les jeux : `partie.py`, `des.py`, `fiche.py`, `combat.py`, `temps.py`, `lieu.py`, `memoire.py`, `portrait.py`, `page_livre.py` |
| `site/` | Commun à tous les jeux |
| `donnees/CAMPAGNE/` | Ce que le joueur connaît, affiché par le site ; `notes.md` appartient au joueur, ne pas le modifier |
| `secrets/CAMPAGNE/` | Réservé au MJ, jamais servi par le site : **ne pas en révéler le contenu au joueur**, même hors partie, sauf s'il le demande explicitement |
| `Fading suns/`, `jeux/in-nomine-satanis/*.pdf` | Livres scannés, sans texte ; ne pas modifier |

Ne jamais publier `donnees/`, `secrets/`, `Fading suns/` ni `jeux/fading-suns/` (`.gitignore`).

- Rien de propre à un jeu dans `outils/`, `site/` ou `.claude/`.
- Tout personnage nommé (PJ et PNJ) a un portrait, créé par `outils/portrait.py` pour garder un style unique par jeu.
- Tout jet passe par `outils/des.py`.
- Python standard, sans dépendance.
