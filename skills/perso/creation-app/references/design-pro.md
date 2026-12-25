# Pro : design-skazy

Design system de Skazy Formation, seule source de vérité : rien n'en est recopié ici, tout se lit dans le dépôt.

## Le trouver

Dans l'ordre : `$DESIGN_SKAZY`, un dossier `design-skazy` à côté du projet, `~/www/design-skazy`. Sinon, le dépôt privé `gharel/design-skazy` si tu y as accès. **Introuvable : demander à l'utilisateur où il est**, sans rien proposer entre-temps.

## Quoi lire

| Fichier                 | Pour                                                                           |
| ----------------------- | ------------------------------------------------------------------------------ |
| `SKILL.md`              | Résumé : polices, couleurs, règles                                             |
| `readme.md`             | Règles complètes, index des composants                                         |
| `tokens/colors.css`     | Marque, catégories (couleur, `-ink`, `-tint`, `-on`), neutres, texte, bordures |
| `tokens/typography.css` | Polices servies en local (`assets/fonts/`) et échelle                          |
| `tokens/spacing.css`    | Espacements, rayons, ombres                                                    |
| `components/`           | Boutons, badges, cartes, champs, en-tête                                       |
| `assets/`               | Logos, favicon, fond de charte                                                 |

## Le reprendre dans l'app

1. Copier dans l'app les jetons et les polices utiles, sans changer les valeurs, et noter le commit de design-skazy dont ils viennent.
2. Écrire les couleurs dans une seule feuille de styles ; les autres emploient ses variables.
3. Georama pour l'app ; Raleway pour les documents et les écrans projetés. Boutons en pilule, cartes de 16 px avec une barre de 6 px, badges en majuscules.
4. Icônes : Lucide, à la version indiquée par design-skazy. Pas d'emoji.
5. design-skazy ne définit pas de thème sombre complet : regarder comment une app pro récente le fait (`relais`, `forms`).
6. Bandeau, lien « Les outils » et thème communs : suivre `pro/AGENTS.md`.

## Couleur principale : ce qui varie

- **Ne varie pas** : le vert de marque et les actions. Boutons et liens gardent `--color-primary-dark`, survol `--color-primary-darker`. Le vert `--color-primary` ne sert jamais de texte courant.
- **Varie** : la couleur de l'outil, qui porte son icône, la barre de ses cartes, ses badges et ses accents.

Proposer d'abord les teintes de design-skazy : le vert de marque et les couleurs de catégorie. Plusieurs catégories partagent la même teinte : ne pas la proposer deux fois. S'il en faut davantage, ou si elles sont prises, proposer une teinte hors palette en l'écrivant : « hors palette design-skazy, à valider ».

Pour chaque couleur : l'aplat, l'encre pour le texte (`-ink`, ou une teinte plus foncée calculée), le texte posé dessus (`-on`). Une couleur de catégorie n'est jamais une couleur de texte.

Couleurs déjà prises : `pro/site/assets/css/charte.css` (variables `--<couleur>-a`, `-b`, `-texte`) et `pro/AGENTS.md`.

## Icône

SVG de 64 × 64, carré arrondi de 14, dessin blanc sur la couleur de l'outil (les outils actuels ont un léger dégradé de cette couleur). Partir d'une icône Lucide, ou d'un dessin original ; citer la licence en commentaire dans le SVG.
