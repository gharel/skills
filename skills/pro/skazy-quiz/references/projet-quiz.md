# Ajouter le quiz au projet Quiz

Le projet Quiz de Skazy Formation (dépôt `gharel/quiz`, en ligne sur https://gharel.github.io/quiz/) a une **bibliothèque intégrée** : des quiz livrés avec l'application, visibles par tous les formateurs. Un quiz y est ajouté sous la forme d'un fichier TypeScript, `src/data/quizzes/<id>.ts`, inscrit dans `src/data/quizzes/index.ts`. Un push sur `main` déploie le site.

Ce n'est pas la même chose que la sortie « Quiz Skazy » (fichier `.skazy-quiz.json` et lien), qui n'ajoute le quiz que dans le navigateur de celui qui l'importe.

Les règles ci-dessous viennent de l'`AGENTS.md` du dépôt et de ses tests (`src/data/quizzes/importes.test.ts`). Elles s'ajoutent à [regles-qcm.md](regles-qcm.md) ; quand les deux diffèrent, celles du projet l'emportent. Si le dépôt est accessible, relis son `AGENTS.md` : il fait foi s'il a changé depuis.

## Le quiz

| Champ JSON    | Règle du projet                                                                                                                    |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `title`       | « Sujet » ou « Sujet : angle ». Ni durée (« 7 h »), ni client, ni niveau (« Initiation »…), ni « - ». Unique dans la bibliothèque. |
| `description` | Une phrase, 40 caractères au moins, unique dans la bibliothèque.                                                                   |
| `category`    | Une catégorie du Quiz (voir [format-quiz.md](format-quiz.md)).                                                                     |
| `level`       | **Obligatoire** : `1` Initiation, `2` Intermédiaire, `3` Avancé. Le niveau est porté par les pastilles, jamais par le titre.       |

L'identifiant du quiz et le nom du fichier viennent du titre : « Power BI : premiers rapports » donne `power-bi-premiers-rapports` et `src/data/quizzes/power-bi-premiers-rapports.ts`.

## Les questions

- **10 questions** par quiz (12 pour Microsoft 365).
- **Mélange des six types** : QCM, vrai ou faux, choix multiples, réponse libre, curseur, remise en ordre. Repère : 4 ou 5 QCM, 2 vrai ou faux, 1 choix multiples, 1 ou 2 réponses libres, 1 curseur, 1 remise en ordre. La part de vrai ou faux par défaut du skill (25 %) ne s'applique pas.
- **Durées** :

  | Type            | Durée                                |
  | --------------- | ------------------------------------ |
  | Vrai ou faux    | 20 s                                 |
  | QCM             | 40 s, 50 s si la question est longue |
  | Choix multiples | 50 s                                 |
  | Réponse libre   | 45 s (saisie au clavier)             |
  | Curseur         | 30 s                                 |
  | Remise en ordre | 40 s, 45 s si elle est longue        |

  Le script ramène toute autre durée à celle du projet (50 s ou 45 s quand l'intitulé et les propositions dépassent 180 caractères).

- **Aucune question répétée** d'un quiz à l'autre de la bibliothèque (comparaison sans casse, accents ni ponctuation).
- **Un vrai ou faux** est une affirmation : pas de point d'interrogation final.
- **Curseur** : la bonne réponse tombe sur un pas (`min + k × step`).

### QCM qui ne se devinent pas

La bonne réponse ne doit se repérer ni à sa longueur ni à son évidence.

- Réponses de longueur et de forme proches (à 30 % près) : la bonne n'est pas la plus longue, la plus détaillée ou la plus nuancée. Si elle a besoin d'une précision, mets-la dans l'explication.
- Mauvaises réponses plausibles : vraies confusions de débutant, notions voisines du même outil, même registre. **Jamais de réponse absurde, humoristique ou hors sujet** : le distracteur humoristique de regles-qcm.md est exclu.
- Pas d'indice involontaire : la bonne réponse ne reprend pas les mots de la question, elle n'est pas la seule à s'accorder avec elle, et les mots absolus (toujours, jamais, uniquement) ne sont pas réservés aux mauvaises réponses.
- Chaque mauvaise réponse reste sans ambiguïté fausse : pas de seconde bonne réponse défendable.
- Contrôlé par le script et les tests du projet : une bonne réponse plus longue de 25 % (et de 10 caractères) que la plus longue des autres est refusée ; la bonne réponse est la plus longue dans 30 % des QCM au plus ; dans un choix multiples, les bonnes réponses ne sont pas toutes plus longues que les mauvaises.
- Une proposition ne commence jamais par `*` : c'est la marque de la bonne réponse dans le fichier du projet.

### Réponse libre

Liste les variantes acceptées : sigle, nom complet, avec ou sans article. L'application ignore la casse, les accents et la ponctuation, et tolère une faute de frappe par mot (deux pour un mot de 8 lettres et plus, deux au total). Les nombres, les sigles (SaaS, RGAA) et les mots de 3 lettres au plus restent exacts. Ne pose pas une réponse libre dont une faute de frappe donnerait une autre réponse plausible (« git stash » et « git status »).

## Typographie

- Français soigné : apostrophe `’`, guillemets « » (jamais de guillemets droits hors code), points de suspension `…`.
- Pas de tiret cadratin (—) ni demi-cadratin (–) : le trait d'union `-`, y compris pour une incise.
- Une espace ordinaire avant `: ; ! ?` et `»`, après `«` : l'application la rend insécable à l'affichage.

Le script remplace les apostrophes droites et les tirets cadratins, et signale les guillemets droits.

## Le fichier produit

Le script écrit le quiz avec les constructeurs de `src/data/build.ts` (`qcm`, `vf`, `saisie`, `curseur`, `ordre`, `quiz`) : dans un QCM, la ou les bonnes réponses sont préfixées par `*` ; une durée égale à celle du constructeur n'est pas répétée ; le niveau 1 est implicite. Fins de ligne CRLF, comme le dépôt.

<!-- prettier-ignore -->
```ts
import { curseur, ordre, qcm, quiz, saisie, vf } from '../build';

export default quiz('power-bi-premiers-rapports', 'data', 'Power BI : premiers rapports',
  'Sources de données, Power Query, visuels, mesures DAX et publication : vérifiez les bases pour construire un premier rapport.', [
  qcm('Dans la vue Modèle, que représente le trait qui relie deux tables ?', [
    '*Une relation',
    'Une fusion',
    'Un filtre visuel',
    'Une colonne',
  ], { explanation: 'La relation relie une colonne de chaque table, souvent un identifiant.' }),
  vf('Une mesure DAX est recalculée selon les filtres appliqués au visuel qui l’affiche.', true),
  saisie('Comment s’appelle le service en ligne où l’on publie un rapport ?', ['Power BI Service', 'service Power BI']),
  curseur('Combien de vues principales propose Power BI Desktop ?', {
    min: 1, max: 8, step: 1, answer: 4, tolerance: 0,
  }),
  ordre('Remettez dans l’ordre les étapes de création d’un premier rapport.', [
    'Se connecter à la source',
    'Transformer dans Power Query',
    'Créer les visuels',
    'Publier le rapport',
  ]),
]);
```

Dans `src/data/quizzes/index.ts`, le quiz est importé (ordre alphabétique des fichiers) et placé dans `BUILTIN_QUIZZES`, avant `...imported` :

<!-- prettier-ignore -->
```ts
import powerBiPremiersRapports from './power-bi-premiers-rapports';

export const BUILTIN_QUIZZES: Quiz[] = [cyber, ia, claude, /* … */ nocode, powerBiPremiersRapports, ...imported];
```

## Commandes

Si tu peux exécuter du Python et que le dépôt est sur le poste (souvent un dossier `quiz` à côté du dépôt de skills, par exemple `~/www/quiz` ; il contient `src/data/build.ts`) :

```bash
python scripts/rendre_quiz.py quiz.json --sortie <dossier> --projet <chemin du dépôt quiz>
```

`--projet` contrôle aussi les doublons avec la bibliothèque (identifiant, titre, description, questions), écrit `src/data/quizzes/<id>.ts` et l'inscrit dans `index.ts`. Il n'écrase jamais un fichier existant : pour modifier un quiz déjà présent, corrige son fichier à la main. Sans dépôt, `--formats projet` écrit seulement `<id>.ts` dans le dossier de sortie.

Puis, dans le dépôt quiz :

```bash
npm test
npm run build
```

Corrige le JSON et relance tant qu'un test échoue. Ne fais ni commit ni push sans l'accord explicite de l'utilisateur : un push sur `main` publie le quiz pour tous. Message de commit : `feat(quiz): <titre du quiz>` (Conventional Commits, en français).

Sans exécution de code, donne le contenu du fichier `src/data/quizzes/<id>.ts` dans un bloc de code, écrit au format ci-dessus, et les deux lignes à ajouter dans `index.ts`.
