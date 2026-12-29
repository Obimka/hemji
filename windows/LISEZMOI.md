# Installer Hemji sous Windows

Ce guide part de zéro : pas besoin de connaître l'informatique. Comptez un quart d'heure.

## Ce qu'il faut

- Windows 10 ou 11, connecté à Internet.
- **Un compte Claude avec un abonnement Pro** (ou plus), sur [claude.ai](https://claude.ai). C'est lui qui fait tourner Hemji. Le compte gratuit ne suffit pas.

## 1. Installer

1. Cliquez sur le bouton **Démarrer** avec le bouton **droit** de la souris, puis sur **Terminal** (ou **Windows PowerShell**). Une fenêtre noire ou bleue s'ouvre.
2. Copiez la ligne ci-dessous, collez-la dans cette fenêtre (clic droit pour coller), puis appuyez sur **Entrée** :

   ```
   powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/Obimka/hemji/main/windows/installer.ps1 | iex"
   ```

3. Attendez. L'installation télécharge Git, Python, Claude Code et le jeu. Windows peut demander plusieurs fois **« Voulez-vous autoriser cette application à apporter des modifications ? »** : répondez **Oui**.
4. Quand le message vert **« C'est prêt ! »** s'affiche, fermez la fenêtre.

Si un message rouge apparaît, fermez la fenêtre, ouvrez-en une nouvelle et recommencez l'étape 2 : souvent, ça passe la deuxième fois. Sinon, envoyez une capture de l'écran.

## 2. Jouer

Double-cliquez sur l'icône **Hemji** du bureau. Deux choses s'ouvrent :

- **le site de la partie** dans votre navigateur : vous y verrez votre personnage, les personnages rencontrés, le journal et les dés ;
- **la fenêtre de Hemji**, où vous discutez avec le maître de jeu.

**La toute première fois**, la fenêtre de Hemji pose quelques questions :

1. le thème des couleurs : choisissez celui que vous voulez, avec les flèches et **Entrée** ;
2. la connexion : choisissez votre **compte Claude** (abonnement), puis connectez-vous dans le navigateur qui s'ouvre ;
3. **« Do you trust the files in this folder? »** : répondez **Yes**.

Ensuite, dites simplement bonjour : Hemji vous propose de créer une campagne, de choisir le jeu (In Nomine Satanis ou Pathfinder) et votre personnage.

Pendant la partie, Hemji demande parfois la permission de lancer une commande (les dés, la fiche, le site). Choisissez l'option **« Yes, and don't ask again… »** : il ne redemandera plus pour celle-là.

## Bon à savoir

- **Écrire** : tapez votre réponse et appuyez sur **Entrée**.
- **Arrêter** : dites à Hemji que vous arrêtez. Il fait le point, puis vous pouvez fermer les fenêtres. La partie est enregistrée, et vous la reprendrez au prochain double-clic.
- **Mettre à jour** : rien à faire, le jeu se met à jour tout seul à chaque lancement.
- **Images** : les portraits et les illustrations demandent un générateur d'images qui n'est pas fourni. Hemji joue très bien sans.
- **Vos parties** sont dans le dossier `Hemji\donnees` de votre dossier personnel. Ne touchez pas au dossier `secrets` : ce sont les notes du maître de jeu, et elles gâcheraient la surprise !
