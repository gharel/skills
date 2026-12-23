import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CATEGORIES, controler, lireFrontmatter, listerSkills } from '../outils/skills.mjs';
import { NOTES } from '../site/assets/js/notes-version.js';

describe('lireFrontmatter', () => {
  it('lit les clés simples, les guillemets et le bloc metadata', () => {
    const { donnees, corps } = lireFrontmatter(
      '---\nname: mon-skill\ndescription: Fait ceci. À utiliser quand…\nmetadata:\n  version: "1.2.0"\n  categorie: pro\n---\n# Titre\n',
    );
    expect(donnees).toEqual({
      name: 'mon-skill',
      description: 'Fait ceci. À utiliser quand…',
      metadata: { version: '1.2.0', categorie: 'pro' },
    });
    expect(corps).toBe('# Titre\n');
  });

  it('renvoie null sans en-tête', () => {
    expect(lireFrontmatter('# Pas d’en-tête').donnees).toBeNull();
  });
});

describe('skills du dépôt', async () => {
  const skills = await listerSkills();

  it('contient les trois skills Pro, dans l’ordre de la chaîne', () => {
    expect(skills.filter((s) => s.categorie === 'pro').map((s) => s.nom)).toEqual([
      'skazy-plan-formation',
      'skazy-support-formation',
      'skazy-quiz',
    ]);
  });

  it('la version du site et la dernière entrée des notes de version concordent', () => {
    const { version } = JSON.parse(
      readFileSync(new URL('../package.json', import.meta.url), 'utf8'),
    );
    expect(NOTES[0].version).toBe(version);
  });

  it.each(skills.map((s) => [s.nom, s]))(
    '%s respecte la spécification Agent Skills',
    (_, skill) => {
      expect(controler(skill)).toEqual([]);
    },
  );

  it('chaque skill a un titre et un résumé pour ChatGPT (agents/openai.yaml)', () => {
    for (const s of skills) {
      expect(s.titre, s.nom).not.toBe(s.nom);
      expect(s.resume.length, s.nom).toBeGreaterThan(20);
    }
  });
});

describe('controler', () => {
  const base = {
    chemin: 'skills/pro/essai',
    categorie: 'pro',
    dossierNom: 'essai',
    texte: '---\n---\n',
    corps: 'Voir [la référence](references/absente.md).',
    fichiers: ['SKILL.md'],
  };

  it('signale un nom différent du dossier, une version et une catégorie manquantes, un fichier cité absent', () => {
    const erreurs = controler({
      ...base,
      nom: 'Autre_Nom',
      description: 'Décrit <le> skill',
      version: '',
      donnees: { name: 'Autre_Nom', description: 'x', metadata: {} },
    });
    expect(erreurs.join('\n')).toMatch(/nom du dossier/);
    expect(erreurs.join('\n')).toMatch(/minuscules/);
    expect(erreurs.join('\n')).toMatch(/< ou >/);
    expect(erreurs.join('\n')).toMatch(/metadata.version/);
    expect(erreurs.join('\n')).toMatch(/metadata.categorie/);
    expect(erreurs.join('\n')).toMatch(/references\/absente.md/);
  });

  it('refuse une ligne « Version x.y.z » différente de metadata.version', () => {
    const skill = {
      ...base,
      nom: 'essai',
      description: 'Essai',
      version: '1.3.1',
      corps: 'Version 1.3.0. Sources et mises à jour : https://exemple.test/\n',
      donnees: { name: 'essai', metadata: { categorie: 'pro' } },
    };
    expect(controler(skill).join('\n')).toMatch(/Version 1\.3\.0/);
    expect(controler({ ...skill, version: '1.3.0' }).join('\n')).not.toMatch(/Version/);
  });

  it('refuse un en-tête YAML invalide (deux-points sans guillemets)', () => {
    const description = 'Trois sorties au choix : Kahoot ou Forms';
    const erreurs = controler({
      ...base,
      texte: `---\nname: essai\ndescription: ${description}\n---\n`,
      corps: '',
      nom: 'essai',
      description,
      version: '1.0.0',
      donnees: { name: 'essai', description, metadata: { version: '1.0.0', categorie: 'pro' } },
    });
    expect(erreurs.join('\n')).toMatch(/YAML invalide/);
  });

  it('refuse une clé d’en-tête hors spécification', () => {
    const erreurs = controler({
      ...base,
      corps: '',
      nom: 'essai',
      description: 'Un skill.',
      version: '1.0.0',
      donnees: {
        name: 'essai',
        description: 'Un skill.',
        version: '1.0.0',
        metadata: { version: '1.0.0', categorie: 'pro' },
      },
    });
    expect(erreurs).toEqual([
      "skills/pro/essai : clé d'en-tête non standard « version » (à ranger dans metadata).",
    ]);
  });

  const avecMetadata = (metadata) =>
    controler({
      ...base,
      corps: '',
      nom: 'essai',
      description: 'Un skill.',
      version: '1.0.0',
      donnees: {
        name: 'essai',
        description: 'Un skill.',
        metadata: { version: '1.0.0', categorie: 'pro', ...metadata },
      },
    });

  it('accepte les statuts connus, avec un remplaçant pour un skill déprécié', () => {
    for (const statut of ['recommande', 'disponible', 'retire'])
      expect(avecMetadata({ statut })).toEqual([]);
    expect(avecMetadata({ statut: 'deprecie', remplace_par: 'autre' })).toEqual([]);
  });

  it('refuse un statut inconnu et un remplaçant sans dépréciation', () => {
    expect(avecMetadata({ statut: 'obsolete' }).join('\n')).toMatch(/metadata.statut/);
    expect(avecMetadata({ remplace_par: 'autre' }).join('\n')).toMatch(/remplace_par/);
  });
});

describe('installeurs', () => {
  const ps1 = readFileSync(new URL('../site/installer.ps1', import.meta.url), 'utf8');
  const sh = readFileSync(new URL('../site/installer.sh', import.meta.url), 'utf8');

  it('installer.ps1 et installer.sh déclarent les mêmes assistants et les mêmes anciennes cibles', () => {
    const assistantsPs1 = [
      ...ps1.matchAll(/@\{ Nom = '([^']+)'; Signe = '([^']*)'; Lien = '([^']*)' \}/g),
    ].map((m) => m.slice(1).join('|'));
    const assistantsSh = sh.match(/^ASSISTANTS='([^']+)'/m)[1].split('\n');
    expect(assistantsPs1.length).toBeGreaterThan(5);
    expect(assistantsPs1).toEqual(assistantsSh);
    const anciennesPs1 = [
      ...ps1.match(/\$anciennesCibles = @\(([^)]+)\)/)[1].matchAll(/'([^']+)'/g),
    ].map((m) => m[1]);
    const anciennesSh = sh.match(/^ANCIENNES_CIBLES='([^']+)'/m)[1].split(' ');
    expect(anciennesPs1).toEqual(anciennesSh);
  });

  it('les deux scripts connaissent le plugin Claude Code de chaque catégorie', () => {
    const attendu = CATEGORIES.map((c) => `${c.id}:${c.plugin}`).join(' ');
    expect(sh.match(/^PLUGINS_CATEGORIES='([^']+)'/m)?.[1]).toBe(attendu);
    const tableau = ps1.match(/\$pluginsCategories = @\{([^}]+)\}/)?.[1] ?? '';
    const paires = [...tableau.matchAll(/(\w+) = '([^']+)'/g)].map((m) => `${m[1]}:${m[2]}`);
    expect(paires.join(' ')).toBe(attendu);
  });

  it('les deux scripts reconnaissent nos skills à la même marque, présente dans chaque SKILL.md', async () => {
    const marque = 'source: https://github.com/gharel/skills';
    expect(ps1).toContain(`$marque = '${marque}'`);
    expect(sh).toContain(`MARQUE='${marque}'`);
    for (const s of await listerSkills()) expect(s.texte, s.nom).toContain(marque);
  });
});
