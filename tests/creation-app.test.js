import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const lire = (f) =>
  readFileSync(new URL(`../skills/perso/creation-app/${f}`, import.meta.url), 'utf8');
const skill = lire('SKILL.md');

describe('creation-app', () => {
  it('pose les quatre questions avant les propositions', () => {
    const cadrer = skill.slice(skill.indexOf('## 1. Cadrer'), skill.indexOf('## Le design system'));
    const questions = [...cadrer.matchAll(/^\d\. \*\*(.+?)\*\*/gm)].map((m) => m[1]);
    expect(questions).toEqual([
      "Est-ce du pro, du perso ou de l'UNC ?",
      "Quel est le sujet de l'app ?",
      "Combien de noms et d'icônes proposer ?",
      'Combien de variations de couleur principale proposer ?',
    ]);
    expect(skill.indexOf('## 1. Cadrer')).toBeLessThan(skill.indexOf('## 2. Proposer'));
  });

  it.each([
    ['Pro', 'design-skazy', 'design-pro.md'],
    ['Perso', 'https://ui.shadcn.com', 'design-perso.md'],
    ['UNC', 'https://primer.style', 'design-unc.md'],
  ])('%s suit %s', (contexte, source, fichier) => {
    const ligne = skill.split('\n').find((l) => l.startsWith(`| **${contexte}**`));
    expect(ligne).toContain(source);
    expect(ligne).toContain(fichier);
    expect(lire(`references/${fichier}`)).toContain(source);
  });

  it('enchaîne maquette, specs, code, commit, push, déploiement et référencement', () => {
    const titres = [...lire('references/etapes.md').matchAll(/^## \d\. (.+)$/gm)].map((m) => m[1]);
    expect(titres).toEqual([
      'Dossier : maquette, specs, premiers ADR',
      'Coder, committer, pousser',
      'Mettre en ligne',
      'Référencer',
      'Clore',
    ]);
  });
});
