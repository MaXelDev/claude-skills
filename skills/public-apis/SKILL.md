---
name: public-apis
description: Trouve et appelle une API publique gratuite (liste public-apis sur GitHub) pour obtenir une donnée en direct (météo, transports, devises, jours fériés, pays, géocodage…) ou pour choisir une API à intégrer dans un projet (script, n8n, Arduino). À utiliser dès qu'une demande se règle mieux avec un appel d'API qu'avec une recherche web, ou quand l'utilisateur parle d'API ou de public-apis.
---

# public-apis (version Claude Code)

Le dépôt https://github.com/public-apis/public-apis recense environ 1 400 API gratuites dans une cinquantaine de catégories. Ce skill transforme une question en appel d'API et en réponse claire, ou aide à choisir une API pour un projet.

## Quand l'utiliser

- Donnée **structurée et à jour** : météo, taux de change, transports, jours fériés, pays, coordonnées d'une adresse, données ouvertes…
- Choix d'une API pour un projet (script Python, workflow n8n, Arduino) : donner une recommandation argumentée et une requête d'exemple testée.
- L'utilisateur cite « public-apis » ou demande « trouve une API pour… ».

Pour une question factuelle stable (capitale, définition), une API n'apporte rien : réponds directement.

## Comment appeler les API

Dans Claude Code, le terminal a accès à Internet : utilise **`curl`** via Bash.

```bash
curl -sS -m 20 -w '\nHTTP %{http_code}\n' 'https://api.open-meteo.com/v1/forecast?latitude=48.85&longitude=2.35&current=temperature_2m,weather_code&timezone=Europe/Paris'
```

- Pipe dans `jq` (s'il est installé) ou `python3 -m json.tool` pour lire ou filtrer le JSON. Pour une réponse volumineuse, filtre avant d'afficher : ne déverse pas des milliers de lignes dans le contexte.
- En-têtes : `-H 'User-Agent: public-apis-skill (contact@example.com)'` pour les API marquées `User-Agent` (ex. api.met.no).
- **Clés d'API** : lis-les depuis des variables d'environnement (`$OPENWEATHER_API_KEY`, etc.). Ne les écris jamais en dur dans un fichier ni dans la réponse. Si la clé manque, dis à l'utilisateur quelle variable définir et où obtenir la clé, ou propose une API sans clé équivalente.
- Si `curl` échoue pour une raison réseau (proxy, DNS), et seulement alors, rabats-toi sur l'outil web disponible (WebFetch ou Firecrawl `firecrawl_scrape` avec `formats: ["rawHtml"]`, `maxAge: 0`).

## Démarche

1. **Regarde d'abord la liste rapide** ci-dessous.
2. **Sinon, cherche dans l'annuaire** sans tout charger dans le contexte :
   ```bash
   curl -sS https://raw.githubusercontent.com/public-apis/public-apis/master/README.md -o /tmp/public-apis.md
   grep -n '^### ' /tmp/public-apis.md                # catégories
   grep -i 'transport' /tmp/public-apis.md | head -50 # entrées par mot-clé
   ```
   Colonnes du tableau : `API | Description | Auth | HTTPS | CORS`. Valeurs d'Auth : `No`, `apiKey`, `OAuth`, `User-Agent`, `X-Mashape-Key`.
3. **Choisis l'API** : `Auth: No` > `apiKey` > `OAuth` ; `HTTPS: Yes` ; couverture géographique adaptée (France d'abord si l'utilisateur est en France) ; source officielle ou réputée.
4. **Lis la doc** de l'API (curl sur la page de doc, ou outil web) pour construire l'URL exacte. Ne devine pas les paramètres.
5. **Appelle et vérifie** le code HTTP et la forme du JSON. En cas de 4xx, relis la doc ; au bout de 2 échecs, change d'API.
6. **Réponds** avec la donnée en clair, l'unité, l'heure de la mesure si pertinent, et « Source : <nom de l'API> ». Traduis les codes (ex. WMO 3 = couvert). Pas de JSON brut sauf demande.
7. **Pour un projet** : fournis aussi la requête testée (curl ou Python `requests`) et les limites (quota, usage non commercial, clé requise).

## Liste rapide (API sans clé)

| Besoin | API | Exemple d'URL |
|---|---|---|
| Météo actuelle / prévisions | Open-Meteo | `https://api.open-meteo.com/v1/forecast?latitude=48.85&longitude=2.35&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=Europe/Paris` |
| Ville → coordonnées | Open-Meteo Geocoding | `https://geocoding-api.open-meteo.com/v1/search?name=Paris&count=1&language=fr` |
| Adresse française → coordonnées | API Adresse (BAN) | `https://api-adresse.data.gouv.fr/search/?q=10+rue+de+Rivoli+Paris&limit=1` |
| Taux de change (BCE) | Frankfurter | `https://api.frankfurter.app/latest?from=EUR&to=USD,GBP` |
| Jours fériés | Nager.Date | `https://date.nager.at/api/v3/PublicHolidays/2027/FR` |
| Infos pays | REST Countries | `https://restcountries.com/v3.1/name/japan` |
| Météo en JSON simple | wttr.in | `https://wttr.in/Paris?format=j1` |

Si une URL échoue, l'API a pu changer : reviens à l'étape 2.

## À éviter

- Afficher ou committer une clé d'API.
- Recommander une API sans l'avoir appelée au moins une fois : beaucoup d'entrées de l'annuaire sont mortes ou ont changé.
- Appeler une API en boucle sans raison (quotas).
