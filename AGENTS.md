# AGENTS.md : Skills IA de Guillaume Harel

Consignes pour les agents de code (Claude Code, Codex, Copilot, Cursor…) et pour les humains qui travaillent sur ce dépôt.

## Le projet

Ce dépôt réunit des **skills IA génériques** au format ouvert [Agent Skills](https://agentskills.io) : un dossier avec un `SKILL.md`, des références, des modèles et des scripts. Ils fonctionnent dans ChatGPT, Claude, Codex, Antigravity, Cursor, Copilot et les autres assistants qui exécutent du Python.

Le site https://gharel.github.io/skills/ présente le catalogue. On y trouve aussi les téléchargements et les instructions d'installation.

Trois catégories, une par dossier :

| Dossier         | Catégorie                                 | Plugin Claude Code |
| --------------- | ----------------------------------------- | ------------------ |
| `skills/pro/`   | Pro · Skazy Formation                     | `skazy-formation`  |
| `skills/unc/`   | UNC · Université de la Nouvelle-Calédonie | `unc`              |
| `skills/perso/` | Perso                                     | `perso`            |

Les trois skills Pro forment une chaîne. Chaque skill accepte le JSON produit par le précédent.

| Étape | Skill                     | Produit                                                                                                                            |
| ----- | ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| 1     | `skazy-plan-formation`    | `plan.json`, puis HTML A4 et DOCX                                                                                                  |
| 2     | `skazy-support-formation` | `support.json`, puis HTML 1920 × 1080 et PPTX                                                                                      |
| 3     | `skazy-quiz`              | JSON Skazy Quiz, puis lien, Kahoot `.xlsx`, Google Forms `.gs`, corrigé et, sur demande, fichier de la bibliothèque du projet Quiz |

## Arborescence

```
skills/<catégorie>/<nom>/        Un skill : SKILL.md, agents/openai.yaml, references/, scripts/, assets/, exemples/
commun/charte/                   Code commun des skills : charte.py, icônes Lucide, alignement.json (aucune copie de la charte)
modele/                          Modèle à copier pour créer un skill
site/                            Sources du site : index.html (gabarit), documentation.html, assets/, installer.ps1, installer.sh
outils/                          Scripts Node : construire, comparer aux modèles, icônes, captures, serveur local
tests/                           Vitest (outils), pytest (tests/py : rendus), Playwright (tests/e2e : site)
.claude-plugin/marketplace.json  Généré par npm run construire : un plugin Claude Code par catégorie
_site/                           Site construit (non versionné), publié par GitHub Actions
```

## Commandes

| Commande                   | Rôle                                                                                                                                                                                                            |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `npm run construire`       | Contrôle les skills et construit `_site/` (catalogue, zip avec la charte de design-skazy, versions un fichier, stickers). Recopie le code commun dans les skills et régénère `.claude-plugin/marketplace.json`. |
| `npm run dev`              | Sert `_site/` sur http://localhost:4182 (après `construire`)                                                                                                                                                    |
| `npm run check`            | Prettier, ESLint, skills conformes, code commun à jour, aucune copie de la charte, modèles alignés, versions montées, marketplace à jour (**avant chaque commit**)                                              |
| `npm test`                 | Vitest : lecture et contrôle des skills                                                                                                                                                                         |
| `npm run test:py`          | pytest : rendus du plan, du support et du quiz (`pip install python-docx python-pptx openpyxl pillow pytest`)                                                                                                   |
| `npm run test:e2e`         | Playwright : catalogue, téléchargements, accessibilité, mobile (**avant chaque push**, après `construire`)                                                                                                      |
| `npm run test:installeurs` | Lance `installer.sh` et `installer.ps1` sur le site construit, dans un dossier personnel temporaire (après `construire`)                                                                                        |
| `npm run modeles`          | Compare au pixel les rendus HTML des skills plan et support à leurs modèles de design-skazy, puis verrouille leur empreinte (`commun/charte/alignement.json`)                                                   |
| `npm run icones`           | Régénère les icônes Lucide de la charte en PNG et SVG (rare)                                                                                                                                                    |

Contrôle visuel des rendus :

- `node outils/capturer.mjs fichier.html sortie.png` : capture d'un plan ou d'une page ;
- `node outils/planche.mjs support.html planche.png 1 12` : planche de slides ;
- `pwsh outils/office-pdf.ps1 fichier.docx sortie.pdf` : DOCX ou PPTX vu par Word ou PowerPoint, sous Windows.

## Ajouter un skill

1. Copier `modele/` dans `skills/<catégorie>/<nom-du-skill>/`, puis renommer `SKILL.md.modele` en `SKILL.md`. Le nom est en minuscules, avec des tirets, 64 caractères au plus, et c'est **exactement** le nom du dossier.
2. Remplir l'en-tête de `SKILL.md`. Seules les clés standard sont autorisées : `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`.
   - `description` : sur une ligne, 1 024 caractères au plus, sans `<` ni `>`. Elle dit ce que fait le skill **et quand l'utiliser**, avec les mots que l'utilisateur emploierait.
   - `metadata.version` : `"1.0.0"` entre guillemets.
   - `metadata.categorie` : le dossier parent (`pro`, `unc`, `perso`).
   - `metadata.ordre` : facultatif, ordre d'affichage.
   - `metadata.charte` : `skazy-formation` (charte complète) ou `skazy-formation-donnees` (données seules), si le skill a besoin de la charte.
   - `metadata.statut` : facultatif, ce que font les installeurs. `recommande` (par défaut) : installé partout ; `disponible` : seulement si on le demande (`SKILLS=<nom>`) ; `deprecie` : gardé là où il est, plus installé ailleurs, avec `metadata.remplace_par` ; `retire` : retiré du catalogue, de la place de marché et des machines à leur mise à jour suivante.
3. Remplir `agents/openai.yaml` (titre et résumé affichés par ChatGPT, Codex et le catalogue) et `assets/icon.svg` (sticker 64 × 64).
4. **Rédiger pour tous les assistants** :
   - aucun nom d'outil propre à une IA (pas de « utilise l'outil X ») ;
   - toujours deux cas : « si tu peux exécuter du Python… sinon… » ;
   - les fichiers s'obtiennent par un script ; sans exécution de code, l'assistant donne le JSON et la commande à lancer ;
   - SKILL.md fait moins de 500 lignes, le détail va dans `references/` ;
   - tout fichier cité dans SKILL.md doit exister (contrôlé).
5. Si le skill produit des fichiers, l'IA écrit seulement un **JSON documenté** (`references/format-….md` et un exemple dans `exemples/`). Un script Python (`scripts/rendre_….py`) le contrôle et le rend. Le script :
   - n'utilise que la bibliothèque standard, `python-docx`, `python-pptx`, `openpyxl` et `pillow`, disponibles dans les bacs à sable ChatGPT et Claude ;
   - expose des fonctions pures (`normaliser_…`, `rendre_…`), que les tests appellent directement ;
   - ne doit pas dépendre du réseau : les images passent par `charte.telecharger`, qui renvoie `None` sans accès réseau (le rendu laisse alors un emplacement vide).
6. Ajouter les tests (`tests/py/test_<skill>.py`) et le nom du skill dans `SKILLS` de `tests/e2e/site.spec.js`.
7. `npm run construire`, `npm run check`, puis tous les tests.

## Charte Skazy Formation

- **La charte qui fait foi est celle du design system [design-skazy](https://github.com/gharel/design-skazy)**. Les skills n'ont pas de charte à eux. Les modèles `templates/plan-formation` et `templates/support-formation` sont la seule source de vérité de leur design : un écart entre un rendu et le modèle se corrige dans le skill. Si le modèle doit changer, on le modifie dans design-skazy, sans changer son design.
- design-skazy exporte la charte dans son dossier `charte/` (`npm run charte` dans design-skazy) :
  - `charte.json` : couleurs (jetons), catégories, photos, contact, logos et textes standard de la page 2 du plan ;
  - `plan-formation.css` et `plan-formation.js` : feuille de style et ajustements du modèle de plan, que le HTML du plan reprend tels quels ;
  - `support-formation.css` : feuille de style du modèle de support, où chaque style du modèle devient une classe `sf-xxxxxx` nommée d'après son contenu. Le HTML du support n'emploie que ces classes : il ne recopie aucune valeur de design, et un style modifié dans le modèle change de nom de classe.
- **Aucune copie de la charte dans ce dépôt.** Les skills et les outils lisent cet export et les logos (`assets/logo-color.png`, `assets/logo-white.png`) dans le dépôt design-skazy du poste : `$DESIGN_SKAZY`, sinon un dossier `design-skazy` à côté de ce dépôt (`../design-skazy`). Ces chemins sont le contrat entre les deux dépôts (`CHARTE_DESIGN` dans `outils/skills.mjs`, `EXPORT` dans `charte.py`). Après `npm run charte` dans design-skazy, les skills lisent la nouvelle version sans autre étape. Une couleur, une catégorie, une photo ou un texte standard manquant s'ajoute dans design-skazy, jamais ici.
- `npm run construire` embarque l'export dans `assets/charte/` de chaque `.zip` (Claude.ai, ChatGPT, installeurs) : charte complète (`charte.json`, logos, feuille du modèle du skill) pour `metadata.charte: skazy-formation`, `charte.json` seul pour `skazy-formation-donnees`. Sans design-skazy, `construire` et `check` s'arrêtent. En CI, chaque job clone design-skazy, dépôt privé, dans `design-skazy/` (ignoré par git, Prettier et ESLint), avec le secret `DESIGN_SKAZY_CLE` : clé privée d'une clé de déploiement en lecture seule de design-skazy (« CI gharel/skills »). Pour la changer : `ssh-keygen -t ed25519 -N ""`, clé publique dans les clés de déploiement de design-skazy, sans accès en écriture, clé privée dans le secret.
- Les rendus HTML reprennent les mesures en pixels des modèles. Les rendus DOCX et PPTX les transposent : 1 px = 0,5 pt sur une slide de 1 920 px, et le A4 correspond à 794 × 1 123 px.
- Les modèles ne sont pas copiés dans ce dépôt : il n'en existe qu'une version, celle de design-skazy. `npm run modeles` les y lit, rend les skills plan et support avec le contenu d'exemple des modèles (`tests/modeles/*.json`, données de test seulement) et compare chaque texte au pixel (place, police, taille, interligne, graisse, couleur). Sans écart, il verrouille l'empreinte des modèles dans `commun/charte/alignement.json` (`npm run construire` la recopie dans les skills). Si un modèle change dans design-skazy, `npm run check` échoue jusqu'à ce que le skill soit réaligné et la comparaison refaite. Les skills restent libres de leur contenu : seul le design vient des modèles.
- Les scripts lisent les couleurs dans `charte.json` (`couleurs`, `categories`, `jetons`), jamais en dur.
- Utilitaires Python (stickers, typographie, gras `**…**`, images, logos) : seulement dans `commun/charte/charte.py`.
- **Lecture au lancement** : à chaque exécution, `charte.py` cherche le dépôt design-skazy du poste (`$DESIGN_SKAZY`, sinon un dossier `design-skazy` à côté du skill, du dossier courant ou d'un de leurs parents, ou `~/www/design-skazy`) et y lit la charte, sans rien copier : un skill installé suit la charte sans être réinstallé. Sans design-skazy, il lit l'export embarqué par le `.zip` ; sans l'un ni l'autre (skill installé depuis ce dépôt, par la place de marché Claude Code ou `npx skills`, sur un poste sans design-skazy), il s'arrête et indique `DESIGN_SKAZY` ou le `.zip`. `DESIGN_SKAZY=0` n'utilise que l'export du `.zip`. Les tests Python lisent design-skazy, comme les skills.
- Les modèles ne sont jamais copiés : leur empreinte SHA-256 est comparée à celle de l'alignement du skill (`assets/charte/alignement.json`). Si le modèle a changé, le skill avertit qu'il faut le réaligner, et garde la feuille de style alignée si son `.zip` l'embarque.
- Le code commun (`commun/charte/charte.py`, icônes, `alignement.json`) se modifie dans `commun/charte`, jamais dans un skill : `npm run construire` le recopie, `npm run check` refuse une copie différente, et tout fichier de la charte de design-skazy remis dans `commun/charte` ou dans un skill.
- Raleway pour les documents et les slides, Georama pour le site. Icônes : **Lucide** 0.460.0 uniquement. Pas d'emoji.
- Le site reprend le bandeau commun et le thème partagé des outils Skazy Formation : clé `skazy-outils:theme`, `site/assets/js/theme.js` et `site/assets/css/charte.css` copiés depuis `www/pro`.

## Versions et mises à jour

- Tout changement dans le dossier d'un skill, y compris une nouvelle copie du code commun (`charte.py`, icônes, alignement), exige de **monter `metadata.version`** (semver) et d'ajouter une ligne dans `CHANGELOG.md`. `npm run check` le vérifie en comparant avec `HEAD`, ou avec `BASE` en CI.
- Comment chaque installation se met à jour :
  - **Claude Code** : mise à jour automatique de la place de marché, ou `/plugin marketplace update gharel-skills` ;
  - **CLI** (Codex, Antigravity, Copilot, Cursor, OpenCode, Devin Desktop) : relancer `installer.ps1` / `installer.sh`, ou les lancer une fois avec `SKILLS_AUTO=1` (tâche quotidienne) ; `npx skills update -g` avec Node.js ;
  - **Claude.ai et ChatGPT** : réimporter le `.zip`.
- **Version du site** (`package.json`, affichée en pied de page) : à chaque nouveauté visible publiée, la monter (semver) et ajouter son entrée en tête de `site/assets/js/notes-version.js` (écrite pour l'utilisateur) ; un test vérifie que les deux concordent. `notes.js` et `notes.css` sont des copies de `perso/socle`, à ne pas modifier.
- Dans Claude Code, conseiller l'installeur pour les skills Skazy : un plugin prend les fichiers du dépôt, sans la charte.
- Le catalogue signale à chaque visiteur les skills dont la version a changé depuis sa dernière visite.
- Les installeurs (inspirés de [SkillCrew](https://skillcrew.yoandev.co)) lisent le site publié, jamais la branche : `skills.tsv` (versions, statuts), puis le `.zip` des skills changés. Une copie par skill dans `~/.agents/skills`, un lien (jonction sous Windows) pour Claude Code et Devin Desktop (pas pour les skills d'un plugin Claude Code installé), un manifeste dans `~/.agents/.gharel-skills/`. Les deux scripts gardent le même algorithme et la même table d'assistants (contrôlé par `npm test`).

## Règles

- **En français** : identifiants, commentaires, textes affichés, messages de commit en Conventional Commits (`feat(quiz): …`, `fix(plan): …`, `docs: …`).
- Typographie française : espace insécable avant `: ; ? !` et entre un nombre et son unité. `charte.typographie()` s'en charge dans les rendus.
- Le site est publié par `.github/workflows/publier.yml` à chaque push sur `main`, seulement si les vérifications passent. Les installeurs sous macOS se testent à part (`installeurs-mac.yml`) : une machine Mac qui manque ne bloque pas la publication, un échec met ce flux au rouge.
- Chaque page du site a une règle de sécurité (CSP), ajoutée par `npm run construire` avec l'empreinte du script en ligne. Pas de `style=""`, ni d'`onclick`, ni de fichier d'un autre site.
- Une catégorie sans skill n'apparaît pas dans le catalogue.
- Ne jamais committer `_site/`, `sorties/`, `.venv/`, `node_modules/`.
