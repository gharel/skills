import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { NOTES } from '../../site/assets/js/notes-version.js';

const SKILLS = [
  'skazy-plan-formation',
  'skazy-support-formation',
  'skazy-quiz',
  'notation-etudiants',
];

test.describe('Catalogue', () => {
  test('présente les skills Pro dans l’ordre de la chaîne, puis les skills UNC', async ({
    page,
  }) => {
    await page.goto('./');
    await expect(page).toHaveTitle('Skills IA · Skazy Formation');
    const cartes = page.locator('.carte[data-skill]');
    await expect(cartes).toHaveCount(4);
    expect(await cartes.evaluateAll((l) => l.map((c) => c.dataset.skill))).toEqual(SKILLS);
    await expect(page.locator('#categorie-unc')).toBeVisible();
    // Aucun skill Perso : la catégorie n'apparaît pas, ni dans le catalogue, ni dans le texte.
    await expect(page.locator('.categorie')).toHaveCount(2);
    await expect(page.locator('#categorie-perso')).toHaveCount(0);
    await expect(page.locator('.heros .surtitre')).toHaveText('Skazy Formation · UNC');
    await expect(page.locator('#catalogue')).toContainText('rangés en deux familles');
  });

  test('les téléchargements existent', async ({ page, request }) => {
    await page.goto('./');
    for (const nom of SKILLS) {
      for (const extension of ['zip', 'md']) {
        const reponse = await request.get(`telechargements/${nom}.${extension}`);
        expect(reponse.ok(), `${nom}.${extension}`).toBe(true);
      }
    }
    const index = await (await request.get('skills.json')).json();
    expect(index.skills.map((s) => s.nom)).toEqual(SKILLS);
    expect(index.skills.map((s) => s.statut)).toEqual(SKILLS.map(() => 'recommande'));
    // Index des installeurs : nom, catégorie, version, statut, remplaçant.
    const tsv = (await (await request.get('skills.tsv')).text()).trim().split('\n');
    expect(tsv[0]).toMatch(/^# nom\tcategorie\tversion\tstatut/);
    expect(tsv.slice(1).map((l) => l.split('\t')[0])).toEqual(SKILLS);
    for (const l of tsv.slice(1)) expect(l.split('\t')).toHaveLength(5);
    for (const fichier of [
      'installer.ps1',
      'installer.sh',
      ...SKILLS.map((n) => `icones/${n}.svg`),
    ]) {
      expect((await request.get(fichier)).ok(), fichier).toBe(true);
    }
  });

  test('les onglets d’installation affichent un seul panneau à la fois', async ({ page }) => {
    await page.goto('./');
    const onglets = page.getByRole('tab');
    await expect(onglets).toHaveCount(5);
    await expect(page.locator('#panneau-claude')).toBeVisible();
    await expect(page.locator('#panneau-chatgpt')).toBeHidden();
    await page.getByRole('tab', { name: 'ChatGPT' }).click();
    await expect(page.locator('#panneau-chatgpt')).toBeVisible();
    await expect(page.locator('#panneau-claude')).toBeHidden();
    await page.getByRole('tab', { name: 'ChatGPT' }).press('ArrowRight');
    await expect(page.locator('#panneau-claude-code')).toBeVisible();
    await expect(
      page
        .locator('#panneau-claude-code code')
        .filter({ hasText: '/plugin marketplace add gharel/skills' }),
    ).toBeVisible();
  });

  test('signale une nouvelle version depuis la dernière visite', async ({ page }) => {
    await page.goto('./');
    await page.evaluate(() =>
      localStorage.setItem('skazy-skills:versions', JSON.stringify({ 'skazy-quiz': '0.9.0' })),
    );
    await page.reload();
    await expect(page.locator('#skill-skazy-quiz .badge--nouveau')).toBeVisible();
    await expect(page.locator('#skill-skazy-plan-formation .badge--nouveau')).toBeHidden();
    await page.reload();
    await expect(page.locator('#skill-skazy-quiz .badge--nouveau')).toBeHidden();
  });

  for (const theme of ['light', 'dark']) {
    test(`accessibilité (axe), thème ${theme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme });
      await page.goto('./');
      const resultat = await new AxeBuilder({ page }).analyze();
      expect(
        resultat.violations.map((v) => `${v.id} : ${v.nodes.map((n) => n.target).join(', ')}`),
      ).toEqual([]);
    });
  }

  test('conseille la commande pour les skills Skazy dans Claude Code', async ({ page }) => {
    await page.goto('./');
    await page.getByRole('tab', { name: 'Claude Code' }).click();
    const panneau = page.locator('#panneau-claude-code');
    await expect(panneau).toContainText('Skills Skazy Formation : installez-les par la commande');
    await expect(panneau.locator('.commande code').first()).toContainText('installer.ps1');
  });

  test('donne le chemin d’import actuel de Claude et les offres ChatGPT', async ({ page }) => {
    await page.goto('./');
    await expect(page.locator('#panneau-claude')).toContainText('Ajouter > Télécharger un plugin');
    await expect(page.locator('#panneau-claude')).not.toContainText('Importer un skill');
    await page.getByRole('tab', { name: 'ChatGPT' }).click();
    await expect(page.locator('#panneau-chatgpt')).toContainText('Business, Enterprise');
  });

  test('remonte de la première étape aux skills à télécharger', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('./#installer');
    await page.getByRole('link', { name: 'Voir les skills à télécharger' }).click();
    await expect(page).toHaveURL(/#catalogue$/);
    await expect(page.locator('#titre-catalogue')).toBeInViewport();
  });

  test('le nom technique est juste sous le titre de la carte', async ({ page }) => {
    await page.goto('./');
    const titre = await page.locator('.carte__titre').first().boundingBox();
    const nom = await page.locator('.carte__nom').first().boundingBox();
    expect(nom.y - (titre.y + titre.height)).toBeLessThan(6);
  });

  test('ouvre les notes de version depuis le pied de page', async ({ page }) => {
    await page.goto('./');
    const version = NOTES[0].version;
    await expect(page.locator('.pied')).toContainText(`Version ${version}`);
    const bouton = page.getByRole('button', { name: 'Notes de version' });
    await bouton.click();
    const fenetre = page.getByRole('dialog', { name: 'Notes de version' });
    await expect(fenetre).toContainText(`Version ${version}`);
    await page.keyboard.press('Escape');
    await expect(fenetre).toHaveCount(0);
    await expect(bouton).toBeFocused();
  });

  for (const largeur of [390, 360, 320, 820, 1280]) {
    test(`pas de défilement horizontal à ${largeur} px`, async ({ page }) => {
      await page.setViewportSize({ width: largeur, height: 800 });
      await page.goto('./');
      const deborde = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      expect(deborde).toBe(false);
    });
  }
});

for (const adresse of ['./', 'documentation.html']) {
  test(`sécurité (CSP) sans violation : ${adresse}`, async ({ page }) => {
    const erreurs = [];
    page.on('console', (m) => m.type() === 'error' && erreurs.push(m.text()));
    page.on('pageerror', (e) => erreurs.push(e.message));
    await page.goto(adresse);
    const regle = await page
      .locator('meta[http-equiv="Content-Security-Policy"]')
      .getAttribute('content');
    expect(regle).toContain("object-src 'none'");
    expect(regle).not.toContain('unsafe');
    // Le script du thème (en ligne) et les modules tournent.
    await page.evaluate(() => localStorage.setItem('skazy-outils:theme', '"dark"'));
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await expect(page.locator('#bouton-theme')).toBeVisible();
    // Un script étranger est refusé.
    await page.evaluate(() => {
      const s = document.createElement('script');
      s.textContent = 'window.intrus = true';
      document.body.append(s);
    });
    expect(await page.evaluate(() => window.intrus)).toBeUndefined();
    expect(erreurs.filter((e) => !e.includes('inline script'))).toEqual([]);
  });
}

test.describe('Documentation', () => {
  test('est reliée au catalogue et son sommaire mène à chaque section', async ({ page }) => {
    await page.goto('./');
    await page.locator('.heros').getByRole('link', { name: 'Documentation' }).click();
    await expect(page).toHaveTitle('Documentation · Skills IA');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(
      'Installer et utiliser les skills',
    );
    const cibles = await page
      .locator('.sommaire a')
      .evaluateAll((liens) => liens.map((a) => a.getAttribute('href')));
    expect(cibles.length).toBeGreaterThan(8);
    for (const cible of cibles) await expect(page.locator(cible), cible).toHaveCount(1);
    // Les icônes du sprite sont remplacées à la construction.
    await expect(page.locator('#i-arrow-left')).toHaveCount(1);
  });

  test('donne les commandes des installeurs, à copier', async ({ page }) => {
    await page.goto('documentation.html');
    const commandes = (await page.locator('.commande code').allTextContents()).map((c) =>
      c.replace(/\s+/g, ' ').trim(),
    );
    expect(commandes).toContain('irm https://gharel.github.io/skills/installer.ps1 | iex');
    expect(commandes).toContain('curl -fsSL https://gharel.github.io/skills/installer.sh | sh');
    expect(commandes).toContain(
      'curl -fsSL https://gharel.github.io/skills/installer.sh | SKILLS_CATEGORIE=pro sh',
    );
    await expect(page.locator('.commande .copier')).toHaveCount(commandes.length);
  });

  test('copie une commande coupée par le formatage sur une seule ligne', async ({
    page,
    context,
  }) => {
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    await page.goto('documentation.html');
    const bloc = page.locator('.commande', { hasText: 'SKILLS_CATEGORIE=pro sh' });
    await bloc.getByRole('button', { name: 'Copier' }).click();
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
      'curl -fsSL https://gharel.github.io/skills/installer.sh | SKILLS_CATEGORIE=pro sh',
    );
  });

  for (const theme of ['light', 'dark']) {
    test(`accessibilité (axe), thème ${theme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme });
      await page.goto('documentation.html');
      const resultat = await new AxeBuilder({ page }).analyze();
      expect(
        resultat.violations.map((v) => `${v.id} : ${v.nodes.map((n) => n.target).join(', ')}`),
      ).toEqual([]);
    });
  }

  test('les notes de version s’ouvrent aussi depuis la documentation', async ({ page }) => {
    await page.goto('documentation.html');
    await page.getByRole('button', { name: 'Notes de version' }).click();
    await expect(page.getByRole('dialog', { name: 'Notes de version' })).toBeVisible();
  });

  for (const largeur of [320, 375, 640]) {
    test(`aucun tableau ne défile à ${largeur} px`, async ({ page }) => {
      await page.setViewportSize({ width: largeur, height: 800 });
      await page.goto('documentation.html');
      const coupes = await page
        .locator('.tableau')
        .evaluateAll((l) =>
          l.filter((t) => t.scrollWidth > t.clientWidth).map((t) => t.getAttribute('aria-label')),
        );
      expect(coupes).toEqual([]);
      await expect(page.locator('.tableau td').first()).toHaveAttribute(
        'data-colonne',
        'Assistant',
      );
    });
  }

  for (const largeur of [320, 390]) {
    test(`à ${largeur} px, « Copier » passe sous la commande, sans mot coupé`, async ({ page }) => {
      await page.setViewportSize({ width: largeur, height: 800 });
      await page.goto('documentation.html');
      const defauts = await page.locator('.commande').evaluateAll((blocs) =>
        blocs.flatMap((bloc) => {
          const code = bloc.querySelector('code').getBoundingClientRect();
          const bouton = bloc.querySelector('.copier').getBoundingClientRect();
          const morceaux = [...bloc.querySelectorAll('.insecable')];
          const coupe = morceaux.some((m) => m.getBoundingClientRect().right > code.right + 0.5);
          return bouton.top >= code.bottom && morceaux.length && !coupe ? [] : [bloc.textContent];
        }),
      );
      expect(defauts).toEqual([]);
    });
  }

  test('nomme les assistants par leur nom actuel', async ({ page }) => {
    await page.goto('documentation.html');
    const texte = await page.locator('main').textContent();
    expect(texte).toContain('Antigravity (ex-Gemini CLI)');
    expect(texte).toContain('Devin Desktop (ex-Windsurf)');
    expect(texte.replaceAll('ex-Gemini CLI', '')).not.toContain('Gemini CLI');
    expect(texte.replaceAll('ex-Windsurf', '')).not.toContain('Windsurf');
  });

  for (const largeur of [320, 360, 820, 1280]) {
    test(`pas de défilement horizontal à ${largeur} px`, async ({ page }) => {
      await page.setViewportSize({ width: largeur, height: 800 });
      await page.goto('documentation.html');
      const deborde = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      expect(deborde).toBe(false);
    });
  }
});
