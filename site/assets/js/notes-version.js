/**
 * Notes de version du site, affichées par notes.js : la plus récente en tête. À chaque version
 * publiée (package.json), ajouter son entrée en haut.
 */
export const NOTES = [
  {
    version: '1.2.0',
    date: '25 décembre 2026',
    points: [
      'Nouveau skill « Création d’une app » : quatre questions, des noms, des icônes et des couleurs au choix, puis la maquette, les specs, le code et la mise en ligne.',
      'La catégorie Perso rejoint le catalogue.',
    ],
  },
  {
    version: '1.1.0',
    date: '24 décembre 2026',
    points: [
      'Dans Claude Code, les skills Skazy Formation s’installent désormais par la commande : le plugin ne leur apporte pas la charte.',
      'La commande relie à Claude Code les skills que vos plugins installés ne fournissent pas déjà.',
      'Les étapes d’import dans Claude et ChatGPT suivent les menus actuels, et précisent les offres ChatGPT concernées.',
      'Sur téléphone, les tableaux s’affichent en fiches et les commandes ne sont plus coupées en plein mot.',
      'Gemini CLI et Windsurf portent leur nouveau nom : Antigravity et Devin Desktop.',
      'Le skill de notation affiche partout le même numéro de version, 1.3.2.',
      'Sur les cartes, le nom technique est placé sous le titre, et le mode d’emploi a un lien pour remonter aux skills.',
      'Les notes de version s’ouvrent depuis le pied de page.',
    ],
  },
  {
    version: '1.0.0',
    date: '14 octobre 2026',
    points: [
      'Première version du catalogue : les skills Skazy Formation pour le plan, le support et le quiz, à télécharger.',
      'Installation par une commande ou par la place de marché de Claude Code.',
    ],
  },
];
