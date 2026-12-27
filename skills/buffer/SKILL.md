---
name: buffer
description: Publie, programme et suit des vidéos ou des posts sur TikTok, Instagram, YouTube et autres réseaux avec le connecteur officiel Buffer. Prépare un brouillon, le fait valider, le programme, vérifie qu'il est parti et lit les statistiques. À utiliser quand l'utilisateur dit « publie », « poste », « programme cette vidéo », « c'est parti ? », « décale » ou « annule la publication », « qu'est-ce qui est programmé ? », « mes stats », « quelle vidéo marche le mieux ? », ou tape /buffer.
---
# /buffer [fichier, « planning » ou « stats »]

**Règle absolue : rien ne se publie sans un « oui » de l'utilisateur** sur la vidéo, le compte, la légende et l'heure exacts. Une publication partie ne se rappelle pas. Un oui vaut pour une seule publication ; si un élément change, redemander.

## Connexion
Les outils s'appellent `mcp__buffer__…` (les charger avec ToolSearch). S'ils manquent :
1. `claude mcp add --scope user --transport http buffer https://mcp.buffer.com/mcp`
2. L'utilisateur crée un compte gratuit sur buffer.com, y relie ses réseaux, relance Claude Code (`claude --continue`), puis `/mcp` > buffer. Ne jamais lui demander de mot de passe ni de clé.

## Publier
1. **Repérer** : `get_account` (organisation, fuseau, heure actuelle, limites), puis `list_channels`. Ne jamais deviner un identifiant. Compte déconnecté (`isDisconnected`) : le dire et s'arrêter.
2. **Contrôler le fichier** : 100 Mo maximum ; pour TikTok, vidéo verticale 1080x1920 en H.264. Regarder la vidéo ou ses images si ce n'est pas déjà fait : ni donnée personnelle, ni faute, ni promesse fausse.
3. **Écrire la légende** : 1 ou 2 lignes, une seule action, 3 à 5 hashtags précis. Si elle renvoie à la bio, rappeler d'y mettre le lien : Buffer ne peut pas le faire.
4. **Envoyer le fichier** : `upload_asset` avec `file: {name, size}` (taille exacte : `stat -c %s`), puis dans les 30 minutes :
   `curl -sS --fail-with-body -X PUT --data-binary "@<fichier>" "<upload.url>"`
   Attendre `status: ready` (`list_assets` si `processing`). L'adresse d'envoi est un secret temporaire : ne pas la recopier dans la réponse.
5. **Brouillon** : `create_post` avec `saveToDraft: true`, `mode: customScheduled`, `schedulingType: automatic` et `dueAt` dans le fuseau du compte (`2026-01-31T18:00:00+01:00`).
   - Instagram : `metadata.instagram.type: reel` et `shouldShareToFeed: true`. Compte personnel : `schedulingType: notification` obligatoire (simple rappel, l'utilisateur publie lui-même).
   - YouTube : `metadata.youtube` avec `type: short`, `title` et `categoryId`.
   - Mention « généré par IA » (`isAiGenerated`) : suivre la préférence connue de l'utilisateur, sinon lui demander une fois. Les réseaux l'exigent pour les contenus réalistes faits par IA.
6. **Demander le oui** : montrer vidéo, compte, légende, jour et heure, puis poser la question seule, à la fin.
7. **Programmer** : `edit_post` avec `saveToDraft: false`, `mode: customScheduled` et `dueAt`. Vérifier dans la réponse `status: scheduled`, l'heure (Buffer répond en UTC) et le compte. Le PC peut ensuite être éteint.

Jamais `shareNow` sans demande explicite de publier tout de suite.

## Planning
- `list_posts` avec `status: ["scheduled", "draft"]`, trié par `dueAt` ; afficher en heure locale.
- Décaler : `edit_post` (`mode` et `dueAt`). Annuler : repasser en brouillon (`saveToDraft: true`) plutôt que supprimer ; `delete_post` seulement si l'utilisateur le demande.
- « C'est parti ? » : `get_post`. `sent` = publié ; `error` = donner le message tel quel ; `sending` = attendre. Après un échec, vérifier sur le réseau avant de recommencer, pour ne pas publier deux fois.
- Offre gratuite : 3 comptes, 10 publications programmées par compte.

## Statistiques
- Une vidéo : `get_post` avec `includeMetrics: true`. Plusieurs : `list_posts` avec `includeMetrics: true` et `status: ["sent"]`. Un total : `get_aggregated_post_metrics`.
- Mises à jour une fois par jour (regarder `metricsUpdatedAt`) ; 31 derniers jours en gratuit.
- Comparer à la médiane du compte, à âge égal, et en taux par vue. Avec moins de 5 vidéos, parler d'indice, pas de conclusion.
- La courbe de rétention n'est pas dans Buffer : demander une capture de l'appli du réseau.
- Finir par une seule chose à changer dans la prochaine vidéo.

## Limites
Buffer ne modifie pas la bio, ne supprime pas une vidéo déjà en ligne et ne répond pas aux commentaires TikTok : c'est à faire dans l'appli.

## Après
Noter le calendrier et les résultats là où l'utilisateur garde ses notes, pour ne pas reposter la même vidéo.
