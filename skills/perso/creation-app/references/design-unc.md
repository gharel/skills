# UNC : GitHub Primer

Référence : https://primer.style. Documentation utile : [jetons](https://primer.style/product/primitives/), [couleurs](https://primer.style/product/getting-started/foundations/color-usage/), [React](https://primer.style/product/getting-started/react/), [Octicons](https://primer.style/octicons/).

Modèle sur le poste : le dépôt `cours-2027` (`~/www/cours-2027`), qui reprend Primer sans framework. `outils/primer.mjs` n'extrait que les variables utilisées, `modele/cours.css` les emploie.

## Le reprendre dans l'app

| Besoin                   | Paquet                                                   |
| ------------------------ | -------------------------------------------------------- |
| Jetons (toujours)        | `@primer/primitives`                                     |
| Composants, app en React | `@primer/react`                                          |
| Icônes                   | `@primer/octicons`, ou `@primer/octicons-react` en React |

`@primer/css` n'est plus qu'entretenu : ne pas bâtir une nouvelle app dessus.

1. Importer les thèmes et les tailles depuis `@primer/primitives/dist/css/` : `functional/themes/light.css`, `functional/themes/dark.css`, `functional/typography/typography.css`, `base/size/size.css`, `base/typography/typography.css`.
2. Poser les thèmes sur la page : `<html data-color-mode="auto" data-light-theme="light" data-dark-theme="dark">`.
3. N'employer que des jetons fonctionnels (`--fgColor-default`, `--bgColor-muted`, `--borderColor-default`…), jamais une couleur en dur ni une échelle de base.
4. Octicons à leur taille d'origine (16 ou 24 px). Jamais le logo de GitHub : on reprend son design system, pas sa marque.

## Couleur principale : ce qui varie

Dans Primer, le bouton principal est vert et les liens sont bleus. La couleur principale de l'app se prend dans les 19 teintes d'affichage de `@primer/primitives` :

`auburn`, `blue`, `brown`, `coral`, `cyan`, `gray`, `green`, `indigo`, `lemon`, `lime`, `olive`, `orange`, `pine`, `pink`, `plum`, `purple`, `red`, `teal`, `yellow`.

| Usage                          | Jeton (`<teinte>` à remplacer)                     |
| ------------------------------ | -------------------------------------------------- |
| Fond de bouton, icône, bandeau | `--display-<teinte>-bgColor-emphasis`, texte blanc |
| Texte et liens                 | `--display-<teinte>-fgColor`                       |
| Fond doux                      | `--display-<teinte>-bgColor-muted`                 |
| Bordure                        | `--display-<teinte>-borderColor-emphasis`          |

Ces jetons ont leurs valeurs claires et sombres : les lire dans `dist/css/functional/themes/light.css` et `dark.css` du paquet, et donner les deux. Avant que l'app existe, le paquet se trouve dans `cours-2027/node_modules/@primer/primitives`. Les contrastes tiennent 4,5:1 dans les deux thèmes (mesurés sur la version 11.10.1).

- Pour colorer le bouton principal, redéfinir `--button-primary-bgColor-rest`, `-hover` et `-active` dans une seule feuille de styles : `--display-<teinte>-bgColor-emphasis` au repos, puis les pas `--display-<teinte>-scale-6` et `-7` en clair, `-3` et `-2` en sombre.
- Une seule teinte par app, le reste en neutres.
- Éviter `red` et `green` si l'app affiche des réponses justes ou fausses, ou des erreurs.
- Teintes déjà prises par les cours : champ `couleur` de `cours-2027/contenu/catalogue.json` (`red` y désigne la teinte `coral`).

## Icône

SVG de 64 × 64, carré arrondi de 14 de la teinte choisie (`bgColor-emphasis` du thème clair), dessin blanc. Le même dans les deux thèmes. Partir d'un Octicon ou d'un dessin original.

## Sujet lié à un cours

Si l'app sert un cours, regarder d'abord ce cours dans `cours-2027/contenu/` : son vocabulaire et ses notations guident le nom et l'icône.
