# claude-skills

Mes skills pour [Claude Code](https://code.claude.com), en français. Un skill, c'est une fiche d'instructions que Claude charge quand il en a besoin.

Présentation plus visuelle : **https://maxeldev.github.io/skills.html**

Les skills en `code` sont les miens et sont dans ce dépôt. Les autres viennent de leurs auteurs : le lien mène chez eux, rien n'est recopié ici.

## Vidéos et réseaux

| Skill | Ce qu'il fait | Il faut |
|---|---|---|
| [`analyse-tiktok`](skills/analyse-tiktok) | Un lien TikTok → transcription, montage, accroche, idées à réutiliser | `uv`, `ffmpeg` |
| [`reel`](skills/reel) | Un sujet → une vidéo verticale : voix, sous-titres mot à mot, animation, contrôle | Linux, `uv`, Node.js, `ffmpeg`, `jq`, Chrome, 6 Go de mémoire libre |
| [`buffer`](skills/buffer) | Publie et programme tes vidéos sur TikTok, Instagram, YouTube… après ton « oui », puis lit tes statistiques | Un compte [Buffer](https://buffer.com) (l'offre gratuite suffit), `curl` |

## Mémoire et autonomie

| Skill | Ce qu'il fait | Il faut |
|---|---|---|
| [`memoire`](skills/memoire) | Une mémoire durable en Markdown : tes préférences et tes projets, d'une session à l'autre | git si tu veux synchroniser |
| [`night`](skills/night) | Claude travaille pendant que tu dors : PC éveillé, quota surveillé, arrêt propre, reprise automatique | Python 3 ; Linux (macOS non testé, sans le quota) |
| Claude Code Usage (par RZA, sur ClawHub) | Ton quota restant. `night` en contient déjà un petit équivalent, `quota.py` | |

## Sites web

| Skill | Ce qu'il fait | Installer |
|---|---|---|
| [frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) (Anthropic) | Donne un vrai style à ton site, pas un modèle tout fait | `npx skills add anthropics/skills --skill frontend-design` |
| [apple-design](https://github.com/emilkowalski/skills/tree/main/skills/apple-design) (Emil Kowalski) | Gestes et mouvements fluides, à la manière d'Apple | `npx skills add emilkowalski/skills --skill apple-design` |
| [GSAP](https://github.com/greensock/gsap-skills) (GreenSock) | Animations : bases, enchaînements, défilement | `npx skills add greensock/gsap-skills` |
| [web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) (Vercel) | Contrôle final : accessibilité, clavier, formulaires | `npx skills add vercel-labs/agent-skills --skill web-design-guidelines` |
| [Replica](https://github.com/Jakeschincariol/replica-skill) (Jake Schincariol) | Part d'une appli que tu aimes pour faire la tienne | voir son dépôt |

## Code et données

| Skill | Ce qu'il fait | Il faut |
|---|---|---|
| [`public-apis`](skills/public-apis) | Trouve et appelle une API gratuite : météo, trams, devises… | `curl` |
| [Ponytail](https://github.com/DietrichGebert/ponytail) (Dietrich Gebert) | Moins de code inutile | voir son dépôt |
| [Graphify](https://github.com/Graphify-Labs/graphify) (Graphify Labs) | Ton projet devient une carte | voir son dépôt |
| [Agent Reach](https://github.com/Panniantong/Agent-Reach) (Panniantong) | Lire YouTube, Reddit, GitHub… | voir son dépôt |

## Installer les miens

```bash
git clone https://github.com/MaXelDev/claude-skills.git
cd claude-skills
mkdir -p ~/.claude/skills
cp -rn skills/night ~/.claude/skills/     # un seul
cp -rn skills/* ~/.claude/skills/         # ou tous
```

`-n` n'écrase pas un skill du même nom que tu aurais déjà. Relance Claude Code, puis tape `/night`, `/reel`…

## Avant d'installer un skill, ici ou ailleurs

Lis-le : qui l'a écrit, ce qu'il lance, ce qu'il envoie. Pour ceux-ci :
- `night` lit le jeton de Claude Code sur ton PC pour demander ton quota à `api.anthropic.com`, et à personne d'autre. L'adresse utilisée n'est pas documentée : elle peut changer.
- `analyse-tiktok` télécharge la vidéo depuis TikTok, puis fait tout en local.
- `reel` télécharge le modèle de voix (5 Go) au premier lancement, puis fait tout en local. La voix fournie est inventée par [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) : ce n'est celle de personne. Remotion est gratuit pour les particuliers et les petites entreprises ([licence](https://www.remotion.dev/license)).
- `buffer` envoie tes vidéos et tes légendes à Buffer, qui a le droit de publier sur les comptes que tu lui relies.
- `public-apis` envoie ta question (une ville, une adresse…) à l'API choisie.

## Mes applis
- [Ipad2Screen](https://github.com/MaXelDev/Ipad2Screen) : un vieil iPad devient un tableau de bord
- [NeXus](https://github.com/MaXelDev/nexus) : ta journée en un raccourci
- [Cheat Claude](https://github.com/MaXelDev/cheat-claude) : montre ton écran à Claude en une touche

Licence [MIT](LICENSE).
