---
name: night
description: Mode nuit - l'utilisateur part dormir ou s'absente et laisse Claude travailler seul. Garde l'écran allumé et le PC éveillé, ménage les ressources, surveille le quota (session et semaine), s'arrête proprement et reprend seul après la remise à zéro. À utiliser quand l'utilisateur dit « je vais dormir », « bonne nuit », « je te laisse en autonomie », « bosse cette nuit », « je m'absente », ou tape /night.
---
# /night [liste de tâches]
`S` = dossier de ce skill.

## Au départ
1. Écrire la liste des tâches, dans l'ordre donné. Trancher seul les détails ; ne poser une question que si l'utilisateur est encore là et que tout en dépend.
2. **PC éveillé** : lancer en tâche de fond (`run_in_background`), puis vérifier que c'est actif et que le PC est sur secteur.
   - Linux avec GNOME : `exec gnome-session-inhibit --app-id claude-night --reason "Travail de nuit de Claude" --inhibit idle:suspend systemd-inhibit --what=idle:sleep --who=Claude --why="Travail de nuit" --mode=block sleep 11h`
   - Autre Linux : seulement la partie `systemd-inhibit …`
   - macOS : `caffeinate -dims -t 39600`
3. **Quota** : `python3 S/quota.py` donne la session, la semaine et les heures de remise à zéro. S'il échoue, le dire et continuer sans.
4. **Reprise** : `CronCreate`, une seule fois, 5 min après la remise à zéro de la session, avec la liste des tâches dans le message. La session Claude Code doit rester ouverte.

## Quota
Regarder avant chaque grosse étape.
| Session | Conduite |
|---|---|
| moins de 95 % | continuer |
| 95 % | finir la tâche en cours, ne rien commencer d'autre |
| 98 % | seulement les toutes petites choses (enregistrer, noter), puis arrêt |
| remise à zéro | reprendre où on en était, reprogrammer la reprise suivante |

Semaine : à 90 %, finir et s'arrêter ; à 97 %, arrêt immédiat, sans reprise avant sa remise à zéro.
À l'arrêt, noter dans un fichier : ce qui est fait, ce qui reste, la prochaine commande.

## Pendant la nuit
- Un seul calcul lourd à la fois, `nice -n 19`, la moitié des coeurs, mémoire surveillée (`free -h`). Si la mémoire sature, Claude Code peut couper les tâches de fond, PC éveillé compris : relancer celle-ci aussitôt.
- Long calcul : en tâche de fond, par morceaux repris après une coupure. Pas de boucle d'attente qui consomme du quota.
- Autorisation refusée : ne pas la contourner, passer à la suite et le noter pour le matin.
- Rien d'irréversible, rien de publié ni envoyé à quelqu'un, aucun achat, aucun `sudo`.
- Noter l'avancement après chaque tâche finie.

## Quand les tâches données sont toutes finies
S'il existe une to-do de l'utilisateur (sa mémoire, son `CLAUDE.md` ou un `TODO.md` du projet en cours), la finir de haut en bas.
1. Seulement ce qui se fait sans lui : laisser ce qui demande son accord, son choix ou un essai de sa part.
2. Une tâche à la fois, testée, enregistrée par un commit local sans push. Mêmes règles de quota.
3. Tâche finie → la cocher ou la retirer. Tâche bloquée → noter pourquoi, passer à la suivante.
4. To-do vide, absente ou tout bloqué → s'arrêter ; ne pas inventer de travail.

## Au matin
Message court : ce qui est fini (avec les fichiers ; à part, ce qui vient de la to-do), ce qui ne l'est pas et pourquoi, ce que l'utilisateur doit décider ou vérifier. Arrêter la tâche qui garde le PC éveillé et supprimer les reprises programmées.
