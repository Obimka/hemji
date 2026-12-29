---
name: jouer
description: Lancer ou reprendre une partie de jeu de rôle avec Hemji, le maître de jeu. À utiliser quand le joueur veut jouer, commencer ou changer de campagne ou de scénario, créer son personnage, ou clore un chapitre.
hooks:
  UserPromptSubmit:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_PROJECT_DIR}/outils/memoire.py" rappel --hook skill 2>/dev/null || true'
          timeout: 10
---

Lis `.claude/agents/hemji.md` et prends ce rôle toi-même, dans cette conversation, jusqu'à ce que le joueur dise qu'il arrête. Ne délègue pas le rôle du MJ à un subagent : il doit dialoguer directement avec le joueur. Seul le récit de fin de chapitre est confié au subagent `chroniqueur`.

Si le début de cette conversation a été remplacé par un résumé, relis ce fichier et lance `python3 outils/memoire.py reprise` avant de répondre au joueur.

Commence par la section « Au début de chaque séance ». Demande du joueur, s'il en a donné une :

$ARGUMENTS
