/**
 * npm run construire : contrôle les skills puis construit le site dans _site/ :
 *   - index.html (catalogue généré), documentation.html, skills.json et skills.tsv (lus par les
 *     installeurs) ;
 *   - telechargements/<skill>.zip (Claude.ai, ChatGPT) et <skill>.md (version un fichier) ;
 *   - icones/<skill>.svg (sticker affiché par le catalogue) ;
 *   - .claude-plugin/marketplace.json à la racine du dépôt (plugins Claude Code) ;
 *   - le code commun recopié dans les skills (charte.py, icônes, alignement : voir la section 2).
 * La charte n'a pas de copie dans ce dépôt : elle est lue dans design-skazy ($DESIGN_SKAZY, sinon
 * ../design-skazy), et chaque .zip embarque son export dans assets/charte.
 * Avec --verifier : contrôles seulement (spécification, versions, code commun, alignement des modèles de
 * design-skazy, marketplace à jour), sans écrire.
 * Variable BASE : commit de comparaison pour les versions (par défaut HEAD).
 */
import { readFile, writeFile, mkdir, rm, cp, readdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { zipSync } from 'fflate';
import {
  RACINE,
  CATEGORIES,
  URL_SITE,
  URL_DEPOT,
  listerSkills,
  controler,
  lireFrontmatter,
  CHARTE_DESIGN,
  MODELES,
  ALIGNEMENT,
  empreintesModeles,
  trouverDesign,
  DESIGN_INTROUVABLE,
} from './skills.mjs';

const verifier = process.argv.includes('--verifier');
const SITE = join(RACINE, '_site');
const ICONES_PAGE = {
  'circle-half-stroke': 'contrast',
  sun: 'sun',
  moon: 'moon',
  github: 'github',
  download: 'download',
  'file-text': 'file-text',
  'book-open': 'book-open',
  'arrow-left': 'arrow-left',
};

const echapper = (t) =>
  String(t ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');

function git(...args) {
  try {
    return execFileSync('git', args, {
      cwd: RACINE,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch {
    return null;
  }
}

// ── 1. Contrôles ──────────────────────────────────────────
const skills = await listerSkills();
const erreurs = skills.flatMap(controler);
const noms = skills.map((s) => s.nom);
for (const nom of new Set(noms))
  if (noms.filter((n) => n === nom).length > 1)
    erreurs.push(`skill « ${nom} » présent dans plusieurs catégories.`);
// Un skill retiré n'est plus publié (ni carte, ni téléchargement, ni plugin) : les installeurs le
// suppriment des machines grâce à skills.json et skills.tsv.
const publies = skills.filter((s) => s.statut !== 'retire');
for (const s of skills)
  if (s.remplacePar && !publies.some((p) => p.nom === s.remplacePar))
    erreurs.push(
      `${s.chemin} : metadata.remplace_par (${s.remplacePar}) n'est pas un skill publié.`,
    );

// Un skill modifié depuis BASE doit changer de version (sinon les installations ne le voient pas).
const base = process.env.BASE || 'HEAD';
if (!/^0+$/.test(base) && git('rev-parse', '--verify', '--quiet', `${base}^{commit}`)) {
  for (const s of skills) {
    const ancien = git('show', `${base}:${s.chemin}/SKILL.md`);
    if (ancien === null) continue; // nouveau skill
    const modifie = git('diff', '--name-only', base, '--', s.chemin);
    const ancienneVersion = lireFrontmatter(ancien).donnees?.metadata?.version;
    if (modifie && ancienneVersion === s.version)
      erreurs.push(
        `${s.chemin} : contenu modifié depuis ${base.slice(0, 7)} mais version inchangée (${s.version}) : montez metadata.version et complétez CHANGELOG.md.`,
      );
  }
}

// ── 2. Charte et code commun ─────────────────────────────
// La charte vient de design-skazy, sans copie ici. Le code commun, lui, est recopié dans chaque skill qui
// déclare metadata.charte, pour qu'il reste autonome une fois installé :
//   scripts/charte.py              commun/charte/charte.py ;
//   assets/charte/icones/          icônes Lucide (npm run icones), charte complète seulement ;
//   assets/charte/alignement.json  empreinte des modèles (npm run modeles), skills d'un modèle seulement.
const design = trouverDesign();
if (!design) erreurs.push(DESIGN_INTROUVABLE);
const COMMUN = join(RACINE, 'commun/charte');
const communAEcrire = [];
for (const s of skills) {
  const charte = s.donnees.metadata?.charte;
  const attendus = new Map(); // chemin dans le skill → source
  if (charte) attendus.set('scripts/charte.py', join(COMMUN, 'charte.py'));
  if (charte === 'skazy-formation') {
    for (const f of await readdir(join(COMMUN, 'icones')))
      attendus.set(`assets/charte/icones/${f}`, join(COMMUN, 'icones', f));
    if (Object.values(MODELES).some((m) => m.skill === s.nom))
      attendus.set('assets/charte/alignement.json', ALIGNEMENT);
  }
  for (const [chemin, source] of attendus) {
    const contenu = await readFile(source);
    const cible = join(s.dossier, chemin);
    if (existsSync(cible) && (await readFile(cible)).equals(contenu)) continue;
    if (verifier)
      erreurs.push(
        `${s.chemin}/${chemin} diffère de ${relative(RACINE, source).replaceAll('\\', '/')} : lancez npm run construire.`,
      );
    else communAEcrire.push([cible, contenu]);
  }
  for (const f of s.fichiers.filter((f) => f.startsWith('assets/charte/') && !attendus.has(f)))
    erreurs.push(
      `${s.chemin}/${f} : fichier en trop (la charte se lit dans design-skazy, sans copie ici).`,
    );
}
for (const nom of Object.values(CHARTE_DESIGN))
  if (existsSync(join(COMMUN, nom)))
    erreurs.push(
      `commun/charte/${nom} : copie de design-skazy à supprimer (la charte se lit dans design-skazy).`,
    );

// Les rendus des skills plan et support ont été comparés à la version actuelle des modèles de design-skazy.
if (design) {
  const verrou = existsSync(ALIGNEMENT)
    ? JSON.parse(await readFile(ALIGNEMENT, 'utf8')).modeles
    : {};
  for (const [nom, empreinte] of Object.entries(await empreintesModeles(design)))
    if (verrou?.[nom]?.empreinte !== empreinte) {
      const message = `le modèle ${nom} a changé dans design-skazy depuis la dernière comparaison avec le skill ${MODELES[nom].skill} : réalignez le skill, puis lancez npm run modeles.`;
      if (verifier) erreurs.push(message);
      else console.warn('ATTENTION : ' + message);
    }
}

/** Export de design-skazy embarqué dans le .zip d'un skill : [chemin dans design-skazy, nom]. */
function chartePour(s) {
  const charte = s.donnees.metadata?.charte;
  if (!charte) return [];
  return Object.entries(CHARTE_DESIGN).filter(([, nom]) => {
    if (charte !== 'skazy-formation') return nom === 'charte.json';
    const modele = Object.keys(MODELES).find((m) => nom.startsWith(`${m}.`));
    return !modele || MODELES[modele].skill === s.nom;
  });
}

// ── 3. Place de marché Claude Code ───────────────────────
const marketplace = {
  name: 'gharel-skills',
  owner: { name: 'Guillaume Harel', url: 'https://github.com/gharel' },
  description:
    'Skills IA de Guillaume Harel : Skazy Formation (plan, support, quiz), UNC et usage personnel.',
  plugins: CATEGORIES.filter((c) => publies.some((s) => s.categorie === c.id)).map((c) => ({
    name: c.plugin,
    displayName: `${c.titre} · ${c.sousTitre}`,
    description: c.description,
    source: './',
    strict: false,
    homepage: URL_SITE,
    skills: publies.filter((s) => s.categorie === c.id).map((s) => `./${s.chemin}`),
  })),
};
const cheminMarketplace = join(RACINE, '.claude-plugin/marketplace.json');
const texteMarketplace = JSON.stringify(marketplace, null, 2) + '\n';
if (verifier) {
  const actuel = existsSync(cheminMarketplace) ? await readFile(cheminMarketplace, 'utf8') : '';
  if (actuel.replaceAll('\r\n', '\n') !== texteMarketplace)
    erreurs.push('.claude-plugin/marketplace.json n’est pas à jour : lancez npm run construire.');
}

if (erreurs.length) {
  console.error(
    'Contrôle des skills : ' + erreurs.length + ' erreur(s)\n- ' + erreurs.join('\n- '),
  );
  process.exit(1);
}
if (verifier) {
  console.log(`${skills.length} skill(s) conformes : ${noms.join(', ')}.`);
  process.exit(0);
}

await mkdir(join(RACINE, '.claude-plugin'), { recursive: true });
await writeFile(cheminMarketplace, texteMarketplace);
for (const [cible, contenu] of communAEcrire) {
  await mkdir(dirname(cible), { recursive: true });
  await writeFile(cible, contenu);
}
if (communAEcrire.length)
  console.log(`${communAEcrire.length} fichier(s) de code commun recopié(s) dans les skills.`);

// ── 4. Site ──────────────────────────────────────────────
await rm(SITE, { recursive: true, force: true });
await cp(join(RACINE, 'site'), SITE, { recursive: true });
await mkdir(join(SITE, 'telechargements'), { recursive: true });
await mkdir(join(SITE, 'icones'), { recursive: true });

// Date de Nouméa, comme celle des commits et des notes de version : la CI, elle, est à l’heure UTC.
const aujourdhui = new Date().toLocaleDateString('sv-SE', { timeZone: 'Pacific/Noumea' });
const dateFr = (iso) =>
  new Date(iso + 'T12:00:00').toLocaleDateString('fr-FR', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

function instructionsCourtes(s) {
  return [
    `Tu es l'assistant « ${s.titre} » (skill ${s.nom}, version ${s.version}).`,
    `Suis à la lettre les consignes du fichier « ${s.nom}.md » joint : déroulé, règles et format de sortie.`,
    'Produis les fichiers en exécutant les scripts Python du skill (dossier scripts/ du fichier .zip).',
    'Sans exécution de code, donne le JSON complet dans un bloc de code et la commande du script qui le rend.',
    'Réponds en français, avec le vouvoiement.',
  ].join('\n');
}

function versionUnFichier(s, annexes) {
  const morceaux = [
    `# ${s.titre} (skill ${s.nom}, version ${s.version})`,
    '',
    `> Version en un seul fichier du skill \`${s.nom}\`, pour les assistants qui n'importent pas de dossier de skill (projets, agents, espaces).`,
    `> Les scripts de rendu ne sont pas inclus : joignez aussi le contenu du .zip (scripts et charte) et activez l'exécution de code.`,
    `> Source et mises à jour : ${URL_SITE}`,
    '',
    s.corps.trim(),
  ];
  for (const [chemin, contenu] of annexes) {
    morceaux.push('', '---', '', `## Annexe : ${chemin}`, '');
    if (chemin.endsWith('.md')) {
      // Les titres de l'annexe descendent d'un niveau (hors blocs de code).
      let code = false;
      morceaux.push(
        contenu
          .trim()
          .split('\n')
          .map((l) => {
            if (l.startsWith('```')) code = !code;
            return !code && /^#{1,5} /.test(l) ? '#' + l : l;
          })
          .join('\n'),
      );
    } else {
      morceaux.push('```' + (chemin.endsWith('.json') ? 'json' : ''), contenu.trim(), '```');
    }
  }
  return morceaux.join('\n') + '\n';
}

const resume = [];
for (const s of skills) {
  const date = git('log', '-1', '--format=%cs', '--', s.chemin) || aujourdhui;
  s.date = date;
  const entree = {
    nom: s.nom,
    titre: s.titre,
    resume: s.resume,
    description: s.description,
    version: s.version,
    categorie: s.categorie,
    statut: s.statut,
    remplace_par: s.remplacePar,
    date,
    source: `${URL_DEPOT}/tree/main/${s.chemin}`,
  };
  resume.push(entree);
  if (s.statut === 'retire') continue;
  entree.zip = `telechargements/${s.nom}.zip`;
  entree.md = `telechargements/${s.nom}.md`;
  // Zip : le dossier du skill à la racine de l'archive (format attendu par Claude.ai et ChatGPT), avec
  // l'export de design-skazy dans assets/charte, où charte.py le lit quand design-skazy n'est pas là.
  const entrees = {};
  for (const f of s.fichiers)
    entrees[`${s.nom}/${f}`] = new Uint8Array(await readFile(join(s.dossier, f)));
  for (const [depuis, nom] of chartePour(s))
    entrees[`${s.nom}/assets/charte/${nom}`] = new Uint8Array(await readFile(join(design, depuis)));
  await writeFile(
    join(SITE, 'telechargements', `${s.nom}.zip`),
    zipSync(entrees, { level: 9, mtime: new Date(date) }),
  );
  // Version un fichier : SKILL.md + références + exemples.
  const annexes = [];
  for (const f of s.fichiers
    .filter((f) => /^(references\/.*\.md|exemples\/.*\.json)$/.test(f))
    .sort())
    annexes.push([f, await readFile(join(s.dossier, f), 'utf8')]);
  await writeFile(join(SITE, 'telechargements', `${s.nom}.md`), versionUnFichier(s, annexes));
  await cp(join(s.dossier, 'assets/icon.svg'), join(SITE, 'icones', `${s.nom}.svg`));
}
await writeFile(
  join(SITE, 'skills.json'),
  JSON.stringify({ genere: aujourdhui, skills: resume }, null, 2),
);
// Même index en texte tabulé pour installer.sh, qui n'a pas de lecteur JSON.
await writeFile(
  join(SITE, 'skills.tsv'),
  [
    '# nom\tcategorie\tversion\tstatut\tremplace_par',
    ...resume.map((e) =>
      [e.nom, e.categorie, e.version, e.statut, e.remplace_par || '-'].join('\t'),
    ),
  ].join('\n') + '\n',
);

// ── 5. Catalogue dans index.html ─────────────────────────
/** Sur téléphone, chaque ligne d’un tableau devient une fiche : ses cases portent le nom de colonne. */
function etiqueterTableaux(html) {
  return html.replace(/<table>[\s\S]*?<\/table>/g, (table) => {
    const colonnes = [...table.matchAll(/<th scope="col">([^<]*)<\/th>/g)].map(([, t]) => t.trim());
    return table.replace(/<tr>[\s\S]*?<\/tr>/g, (ligne) => {
      let i = 0;
      return ligne.replace(/<td>/g, () => `<td data-colonne="${colonnes[i++]}">`);
    });
  });
}

/**
 * Une commande ne passe à la ligne qu’après un « / » ou un espace : chaque morceau est insécable.
 * Le texte copié ne change pas.
 */
function couperCommandes(html) {
  return html.replace(
    /(<div class="commande">\s*<code\s*>)([\s\S]*?)(<\/code)/g,
    (_, debut, texte, fin) =>
      debut +
      texte
        .split(/(\s+)/)
        .map((mot) =>
          mot.trim()
            ? mot
                .split(/(?<=[^\s/]\/+)(?!\/)/)
                .map((morceau) => `<span class="insecable">${morceau}</span>`)
                .join('<wbr />')
            : mot,
        )
        .join('') +
      fin,
  );
}

/**
 * Règle de sécurité (CSP) de la page : fichiers du site seulement, et le petit script du thème, reconnu
 * par son empreinte. L'empreinte se calcule sur le texte en LF, comme le navigateur.
 */
function avecCsp(html) {
  const empreintes = [
    ...html.replaceAll('\r\n', '\n').matchAll(/<script>([\s\S]*?)<\/script>/g),
  ].map(([, script]) => `'sha256-${createHash('sha256').update(script).digest('base64')}'`);
  const regle = [
    "default-src 'self'",
    `script-src 'self' ${empreintes.join(' ')}`,
    "connect-src 'none'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'none'",
  ].join('; ');
  const balise = '<meta charset="utf-8" />';
  return html.replace(
    balise,
    `${balise}\n    <meta http-equiv="Content-Security-Policy" content="${regle}" />`,
  );
}

function badgeStatut(s) {
  if (s.statut === 'disponible') return '<li class="badge badge--statut">Sur demande</li>';
  if (s.statut === 'deprecie')
    return `<li class="badge badge--statut">Déprécié${s.remplacePar ? `, remplacé par ${s.remplacePar}` : ''}</li>`;
  return '';
}

function carte(s) {
  return `<article class="carte" id="skill-${s.nom}" data-skill="${s.nom}" data-version="${s.version}">
  <div class="carte__tete">
    <img src="icones/${s.nom}.svg" alt="" width="52" height="52" />
    <div><h4 class="carte__titre">${echapper(s.titre)}</h4><code class="carte__nom">${s.nom}</code></div>
  </div>
  <p class="carte__resume">${echapper(s.resume || s.description)}</p>
  <ul class="carte__meta">
    <li class="badge badge--version">v${s.version}</li>
    <li class="badge">${dateFr(s.date)}</li>
    <li class="badge badge--nouveau" hidden>Nouvelle version</li>${badgeStatut(s)}
  </ul>
  <details><summary>Quand l’utiliser</summary><p>${echapper(s.description)}</p></details>
  <div class="carte__actions">
    <a class="bouton bouton--primaire" href="telechargements/${s.nom}.zip" download>
      <svg class="icone" aria-hidden="true"><use href="#i-download" /></svg>Télécharger le skill
    </a>
    <a class="bouton bouton--secondaire" href="telechargements/${s.nom}.md" download>
      <svg class="icone" aria-hidden="true"><use href="#i-file-text" /></svg>Version un fichier
    </a>
  </div>
  <div class="carte__liens">
    <button type="button" data-copier="instructions-${s.nom}">Copier les instructions</button>
    <a href="${URL_DEPOT}/tree/main/${s.chemin}">Code source</a>
  </div>
  <template id="instructions-${s.nom}">${echapper(instructionsCourtes(s))}</template>
</article>`;
}

// Une catégorie sans skill publié n’apparaît nulle part sur la page.
const visibles = CATEGORIES.filter((c) => publies.some((s) => s.categorie === c.id));
const catalogue = visibles
  .map((c) => {
    const liste = publies.filter((s) => s.categorie === c.id);
    const cartes = liste.map(carte).join('\n');
    return `<section class="categorie" aria-labelledby="categorie-${c.id}">
  <div class="categorie__tete"><h3 class="categorie__titre" id="categorie-${c.id}">${echapper(c.titre)}</h3><span class="categorie__sous-titre">${echapper(c.sousTitre)}</span></div>
  <p class="categorie__description">${echapper(c.description)}</p>
  <div class="grille">${cartes}</div>
</section>`;
  })
  .join('\n');

let sprite = '<svg class="sprite" aria-hidden="true" width="0" height="0">';
for (const [id, nom] of Object.entries(ICONES_PAGE)) {
  const svg = await readFile(
    join(RACINE, 'node_modules/lucide-static/icons', `${nom}.svg`),
    'utf8',
  );
  const interieur = svg
    .slice(svg.indexOf('>', svg.indexOf('<svg')) + 1, svg.lastIndexOf('</svg>'))
    .trim();
  sprite += `<symbol id="i-${id}" viewBox="0 0 24 24">${interieur}</symbol>`;
}
sprite += '</svg>';

const nombre = publies.length;
const FAMILLES = ['', 'une famille', 'deux familles', 'trois familles'];
// « Skazy Formation · UNC » : le nom usuel de chaque catégorie affichée.
const surtitre = visibles.map((c) => (c.id === 'pro' ? c.sousTitre : c.titre)).join(' · ');
const chapo = `${nombre} skill${nombre > 1 ? 's' : ''} pour l’instant, rangés en ${FAMILLES[visibles.length]}. Chaque carte donne le skill complet (.zip, pour Claude et ChatGPT) et sa version en un seul fichier (.md, pour les autres assistants).`;
const { version } = JSON.parse(await readFile(join(RACINE, 'package.json'), 'utf8'));
const lirePage = async (nom) =>
  couperCommandes(etiqueterTableaux(avecCsp(await readFile(join(SITE, nom), 'utf8')))).replace(
    '<!-- @version -->',
    version,
  );
const page = (await lirePage('index.html'))
  .replace('<!-- @surtitre -->', echapper(surtitre))
  .replace('<!-- @icones -->', sprite)
  .replace('<!-- @catalogue -->', catalogue)
  .replace('<!-- @resume -->', echapper(chapo))
  .replace('<!-- @date -->', dateFr(aujourdhui));
await writeFile(join(SITE, 'index.html'), page);
// Documentation : même sprite d'icônes et même date que le catalogue.
const documentation = (await lirePage('documentation.html'))
  .replace('<!-- @icones -->', sprite)
  .replace('<!-- @date -->', dateFr(aujourdhui));
await writeFile(join(SITE, 'documentation.html'), documentation);

const taille = (await readdir(join(SITE, 'telechargements'))).length;
console.log(`Site construit dans _site/ : ${nombre} skill(s), ${taille} fichier(s) à télécharger.`);
