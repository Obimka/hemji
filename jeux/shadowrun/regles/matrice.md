# Matrice

## Le réseau (216-226)

- Presque tout est connecté et sans fil : chaque appareil est un **nœud**. Le **commlink** porte le réseau personnel (PAN), l'identité et l'argent.
- **Réponse** : vitesse. **Signal** : portée. **Système** : solidité, et nombre de programmes avant de ralentir. **Pare-feu** : défense. Appareil ordinaire : les quatre égaux à son indice (1 objet simple, 3 commlink courant, 4 sécurité, 6 pointe).
- **Signal** : 1 40 m, 2 100 m, 3 400 m, 4 1 km, 5 4 km, 6 10 km. Deux appareils se parlent si le plus faible des deux atteint l'autre ; sinon, de proche en proche.
- **Modes** : actif (tous le voient), passif (seulement les autorisés), caché (exigé par personne d'honnête ; mal vu dans les beaux quartiers).
- **RA** : la Matrice en surimpression ; initiative physique. **RV à froid** : le corps est inerte, initiative Réponse + Intuition, 2 passes. **RV à chaud** (illégale) : +1 à l'initiative, 3 passes, +2 dés, mais les CI noires et le choc blessent pour de bon.
- En RV, toute action physique perd 6 dés.
- **Comptes** : public, utilisateur, sécurité, admin.

## Les jets (226-233)

Réserve : compétence + indice du **programme**, sans attribut. Trait `Piratage+Exploitation`.

| Action | Test | Détail |
|---|---|---|
| Pirater à la volée | Piratage + Exploitation, étendu (Pare-feu, 1 passe) | sécurité +3, admin +6 au seuil ; à chaque jet, le nœud jette Analyse + Pare-feu contre la Furtivité ; commande `pirater` |
| Sonder patiemment | Piratage + Exploitation, étendu (Système + Pare-feu, 1 heure en RV, 1 jour en RA) | un seul jet de détection à l'entrée |
| Regarder, chercher l'intrus | Informatique + Analyse contre Piratage + Furtivité | un renseignement par succès |
| Trouver un nœud caché | Guerre électronique + Scan | seuil 4 si on sait où il est ; sinon étendu (15, 1 tour) |
| Donner un faux ordre | Piratage + Usurpation contre Autopilote ou Système + Pare-feu | il faut l'identifiant d'un maître ; ordre réservé à la sécurité -3, à l'admin -6 |
| Modifier un fichier, une caméra | Informatique (ou Piratage sans droit) + Édition | seuil 1 à 4 |
| Chercher une donnée | Recherche de données + Navigation, étendu | seuil 4 à 16 |
| Déchiffrer | Guerre électronique + Décryptage, étendu (2 × indice, 1 tour) | avant toute action sur un nœud ou un fichier chiffré |
| Écouter une liaison | Guerre électronique + Renifleur | seuil 3 ; il faut être à portée du signal |
| Pister | Informatique + Pistage, étendu (10, 1 passe) | la Furtivité de la cible s'ajoute au seuil |
| Désamorcer une bombe matricielle | Piratage + Désamorçage contre 2 × son indice | |
| Planter un nœud ou un programme | Piratage + Attaque, étendu (Système + Pare-feu, 1 passe) | se remarque |
| Changer son identifiant | Piratage + Logiciels, seuil 2 | |
| Commander un appareil | compétence + Commandement | au lieu de compétence + attribut |

**Alerte** : Pare-feu +4 contre l'intrus. Le nœud lance une CI, coupe la liaison, ou prévient un pirate de sécurité (« araignée »).

## Combat matriciel (236-238)

- **Attaquer** : Cybercombat + Attaque contre Réponse + Pare-feu. Défense totale : + Piratage. Commande `cyber`.
- **Dommages** : indice du programme + succès excédentaires, encaissés avec Système + Armure. Moniteur matriciel : 8 + Système / 2.
- **CI** : initiative et réserve sur son indice ; 3 passes ; jette deux fois son indice.
- **CI noire** (Marteau noir, dommages physiques ; Voile noir, étourdissants) : l'utilisateur encaisse lui-même avec Volonté + Filtre de biofeedback, et reste accroché. Se débrancher : action complexe, Volonté + Filtre contre l'indice de la CI + Réponse.
- **Choc d'éjection** : icone détruite ou connexion coupée en RV, 5E à froid, 5P à chaud, encaissés avec Volonté + Filtre ; puis -2 dés pendant (10 - Volonté) minutes.

## Technomanciens (239-244)

- Leur esprit est le commlink : Pare-feu = Volonté, Réponse = Intuition (+1 en RV), Signal = Résonance / 2, Système = Logique ; rien au-dessus de la Résonance. Filtre de biofeedback = Charisme. 3 passes en RV, toujours à chaud. +2 dés pour percevoir la Matrice.
- Leurs programmes sont des **formes complexes** (dans `programmes`), limitées à la Résonance. Dommages matriciels : en étourdissants, sur eux.
- **Improviser** : Logiciels + Résonance ; +1 à une forme par succès, jusqu'à 2 × la Résonance ; -2 dés à tout le reste tant qu'on la maintient ; coûte un **Technodrain**.
- **Sprites** : Compilation + Résonance contre l'indice du sprite ; une tâche par succès excédentaire, 8 heures au plus. Inscription pour les garder.
- **Technodrain** : résisté avec Volonté + Résonance (`--bonus` Volonté+Résonance) ; 2 × les succès du sprite, ou les succès de l'improvisation ; physique si l'indice dépasse la Résonance.

## Un pirate seul

- Un nœud important : 3 jets au plus à la table, pas dix. Regrouper : entrer, trouver, sortir.
- Le pirate est **sur place** : beaucoup de réseaux sérieux ne sortent pas du bâtiment. Il infiltre avec ses jambes autant qu'avec son commlink.

| Nœud | Pare-feu | Système | Analyse | Défenses |
|---|---|---|---|---|
| Boutique, particulier | 2 | 2 | 1 | aucune |
| Bar, immeuble, ganger | 3 | 3 | 2 | déconnexion |
| Bureau corporatiste | 4 | 4 | 3 | CI 3, Attaque 3 |
| Site de sécurité | 5 | 5 | 4 | CI 4 ou 5, une araignée |
| Cœur d'une AAA | 6 | 6 | 6 | CI noire 6, plusieurs araignées |
