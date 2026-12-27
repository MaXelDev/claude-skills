---
name: memoire
description: Donne à Claude une mémoire durable en fichiers Markdown (lisible dans Obsidian, synchronisable avec un dépôt git privé). À utiliser pour enregistrer une décision, une préférence, un piège ou l'état d'un projet, archiver une fiche, ranger, alléger ou synchroniser la mémoire. Déclencheurs : « retiens », « note ça », « mets à jour ta mémoire », « range ta mémoire », « synchronise ta mémoire ».
---
# Gestion de la mémoire
Racine `R` : `~/claude-memory`, sauf si l'utilisateur a choisi un autre dossier.

## Première fois (si `R` n'existe pas)
1. Demander où ranger la mémoire et si elle doit être synchronisée avec un dépôt git **privé**.
2. Créer :
   - `INDEX.md` : à lire en premier, une ligne par fiche (nom, sujet, état) ;
   - `Généralités/Règles.md` : les préférences de travail ; `Généralités/Profil.md` ; `Généralités/Machine.md` : les pièges du PC ;
   - `Projets/<Nom>.md` : une fiche par projet ; `Archives/` ; `TODO.md`.
3. Pour que l'index soit lu à chaque démarrage, proposer ce hook dans `~/.claude/settings.json` (à fusionner avec l'existant, **avec l'accord de l'utilisateur**) :
   ```json
   {"hooks": {"SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [
     {"type": "command", "command": "cat ~/claude-memory/INDEX.md ~/claude-memory/Généralités/Règles.md", "timeout": 10}
   ]}]}}
   ```

## Enregistrer
1. Dépôt git : `git pull` d'abord, un autre PC a pu écrire.
2. État ou décision → fiche du projet ; préférence → `Règles.md` ou `Profil.md` ; piège → `Machine.md` ; chose à faire → `TODO.md`.
3. **Modifier la ligne existante** plutôt qu'en ajouter une : la fiche dit l'état actuel, git garde l'historique.
4. Relire le diff : **aucun mot de passe, clé ni jeton**. Puis commit, et `git push` seulement si le dépôt est privé et que l'utilisateur a accepté la synchronisation. Jamais de `push --force` ni de `reset --hard`.

## Ranger
- `INDEX.md` + `Règles.md` < 9 500 caractères au total : au-delà de 10 000, Claude Code coupe le texte injecté au démarrage.
- Fiche > 8 Ko : sortir ou supprimer l'historique. Projet abandonné → `Archives/`, et mettre l'index à jour.
- Chaque fiche est dans l'index, aucun chemin cité n'est cassé.
