# Perso : shadcn/ui

Référence : https://ui.shadcn.com. Documentation utile : [thème](https://ui.shadcn.com/docs/theming), [installation](https://ui.shadcn.com/docs/installation), [composants](https://ui.shadcn.com/docs/components). La relire si tu peux ouvrir le web : les commandes changent.

## Deux façons de le reprendre

**Cas normal : le socle commun.** Les apps perso partagent une adaptation de shadcn/ui en CSS pur, dans le dépôt privé `gharel/perso` (`~/www/perso`) :

- `design.md` : les règles, à lire en entier ;
- `socle/socle-shadcn.css` : jetons et classes `ui-*`, à copier **sans le modifier**, importé avant les styles de l'app ;
- `socle/notes.*` : fenêtre « Notes de version » ; `socle/maj.ts` : mises à jour d'une app installable ;
- `socle/icones/` : icônes des apps.

Police Inter servie en local. L'app ne pose que sa couleur de marque et, s'il le faut, des couleurs de données (membres, niveaux…), en jetons clairs et sombres ; aucune couleur écrite en dur ailleurs.

**Si l'app est en React avec les composants de shadcn/ui**, ou si le socle est absent du poste : shadcn/ui officiel. Sur le poste, `acro` et `set` montrent comment brancher ses jetons sur `--marque`, `--marque-sombre` et le thème commun (`data-theme` au lieu de `.dark`).

```
npx shadcn@latest init
npx shadcn@latest add button card input
```

Le dire dans l'ADR du design system. Garder les neutres `neutral` et les noms de jetons officiels.

## Couleur principale : ce qui varie

Seule la couleur de marque varie, les neutres ne bougent pas.

| Où poser la couleur | Clair                                                      | Sombre                            |
| ------------------- | ---------------------------------------------------------- | --------------------------------- |
| Socle commun        | `--marque: oklch(0.5 C H)`                                 | `--marque-sombre: oklch(0.8 C H)` |
| shadcn officiel     | `--primary`, `--primary-foreground`, `--ring` sous `:root` | les mêmes jetons sous `.dark`     |

- H est la teinte proposée. C est la plus forte saturation affichable pour cette teinte, 0,14 au plus.
- Texte blanc sur la marque en clair, presque noir en sombre.
- `--accent` de shadcn est un gris de survol, pas la couleur de l'app : ne pas y toucher.
- Jamais de violet ni de lavande (teintes 280 à 330).
- Teintes prises : tableau « Couleur de marque » de `perso/design.md`. Viser 25° d'écart ; en dessous, écrire l'écart et l'app voisine, l'utilisateur tranche.

Donner pour chaque couleur un nom simple, la teinte H, les valeurs claire et sombre, et l'hexadécimal du clair.

## Icône

SVG de 64 × 64, carré arrondi de 14 de la couleur de marque, dessin plein **blanc**, une seule couleur, sans dégradé. Une découpe prend la couleur du carré. Lucide sert aux icônes de l'interface.

Jamais la charte « gh. » dans l'app ; seul le petit logo « gh. » de l'en-tête renvoie à la page Perso.
