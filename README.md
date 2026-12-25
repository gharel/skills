# Skills IA

Skills IA génériques de Guillaume Harel, au format ouvert [Agent Skills](https://agentskills.io). Ils fonctionnent avec ChatGPT, Claude, Codex, Gemini, Cursor, Copilot et les autres assistants.

**Catalogue, téléchargements et installation : https://gharel.github.io/skills/**

| Catégorie                 | Skills                                                                                                                                                                                                                     |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Pro · Skazy Formation** | `skazy-plan-formation` : plan de formation A4 (HTML, PDF, DOCX) · `skazy-support-formation` : support de formation (HTML, PDF, PPTX) · `skazy-quiz` : quiz (Kahoot, Google Forms, Quiz Skazy, bibliothèque du projet Quiz) |
| **UNC**                   | `notation-etudiants` : correction de TP rendus par mail (GitHub, déploiement), un onglet par étudiant (Google Sheets, XLSX) et estimation indicative de l'usage de l'IA                                                    |
| **Perso**                 | `creation-app` : cadrer une nouvelle app en quatre questions, proposer noms, icônes et couleurs, puis la mener de la maquette à la mise en ligne, avec specs et ADR                                                        |

## Installer

| Assistant                                                                                  | Installation                                                                                                                                                                                                                                                                        | Mise à jour                                                                                                                 |
| ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Claude.ai, Claude Desktop, Cowork                                                          | Télécharger le `.zip` sur le catalogue, activer l’exécution de code (Paramètres > Capacités), puis Plugins > Ajouter > Télécharger un plugin (ancienne présentation : Personnaliser > Compétences)                                                                                  | Supprimer l’ancienne version, réimporter le `.zip`                                                                          |
| ChatGPT                                                                                    | Comptes Business, Enterprise, Healthcare ou Edu : Plugins > Compétences > Ajouter > Importer depuis votre ordinateur. Autres comptes : un projet avec la version un fichier (`.md`) et l’interpréteur de code                                                                       | Réimporter                                                                                                                  |
| Claude Code                                                                                | Skills Skazy : la commande de la ligne suivante, qui embarque la charte. Plugin (`/plugin marketplace add gharel/skills`, puis `/plugin install unc@gharel-skills`) : pour UNC, ou `skazy-formation@gharel-skills` sur un poste qui a la charte ; pour Perso, `perso@gharel-skills` | Relancer la commande ; plugin : mise à jour automatique de la place de marché ou `/plugin marketplace update gharel-skills` |
| Codex, Antigravity (ex-Gemini CLI), Cursor, Copilot, OpenCode, Devin Desktop (ex-Windsurf) | `irm https://gharel.github.io/skills/installer.ps1 \| iex` (Windows) ou `curl -fsSL https://gharel.github.io/skills/installer.sh \| sh` (macOS, Linux, WSL)                                                                                                                         | Relancer la commande, ou `SKILLS_AUTO=1` pour une mise à jour quotidienne                                                   |
| Avec Node.js                                                                               | `npx skills add gharel/skills -g` (sans la charte : sur un poste qui ne l’a pas, les skills Skazy s’arrêtent)                                                                                                                                                                       | `npx skills update -g`                                                                                                      |
| Gemini, Mistral, Copilot…                                                                  | Instructions courtes, version un fichier (`.md`) et contenu du `.zip` en documents, exécution de code activée                                                                                                                                                                       | Remplacer les fichiers                                                                                                      |

Les installeurs posent une seule copie de chaque skill dans `~/.agents/skills`, un lien pour Claude Code et Devin Desktop, et tiennent un manifeste dans `~/.agents/.gharel-skills/` : ils ne touchent qu'aux skills qu'ils ont installés et suppriment ceux retirés du catalogue. Sous WSL, la commande `curl` équipe aussi Windows. Options (`SKILLS`, `SKILLS_CATEGORIE`, `SKILLS_AUTO`, `SKILLS_ACTION=desinstaller`) : voir l'en-tête de [site/installer.sh](site/installer.sh).

## Développer

Les consignes de travail sont dans [AGENTS.md](AGENTS.md).

La charte Skazy Formation n'est pas dans ce dépôt : les skills et la construction la lisent dans le dépôt [design-skazy](https://github.com/gharel/design-skazy) (privé), cloné à côté de celui-ci (`../design-skazy`) ou indiqué par la variable `DESIGN_SKAZY`.

```bash
npm install
python -m pip install python-docx python-pptx openpyxl pillow pytest
npm run construire && npm run dev
```
