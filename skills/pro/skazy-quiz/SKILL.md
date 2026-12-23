---
name: skazy-quiz
description: "Crée le quiz d'évaluation d'une formation à partir de son support de formation (JSON du skill skazy-support-formation, PPTX, PDF, HTML ou texte) ou d'un cours, sans rien inventer d'absent du support. Questions progressives (QCM, choix multiples, vrai ou faux, réponse libre, curseur, remise en ordre) avec bonnes réponses et explications. Sorties au choix : fichier d'import Kahoot (.xlsx), script Google Forms (formulaire en mode quiz) ou JSON pour le Quiz de Skazy Formation, avec un lien réservé au formateur qui ouvre le quiz. Demande aussi s'il faut ajouter le quiz à la bibliothèque du projet Quiz (dépôt gharel/quiz), au format du projet. À utiliser dès que l'on demande un quiz, un QCM, un vrai ou faux, un questionnaire d'évaluation, un test de positionnement ou un Kahoot à partir d'un support ou d'un cours."
license: Propriétaire. Réservé à Skazy Formation.
metadata:
  version: '1.5.0'
  categorie: pro
  auteur: Guillaume Harel, Skazy Formation
  source: https://github.com/gharel/skills
  ordre: '3'
  charte: skazy-formation-donnees
---

# Quiz de formation Skazy Formation

Produire un quiz fiable, pédagogiquement progressif et **strictement fondé sur le support fourni**. Il est livré au format de son choix :

| Sortie           | Fichier                                                                                                      | Usage                                                                                                                                                  |
| ---------------- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Quiz Skazy**   | `quiz-….skazy-quiz.json` et `quiz-….lien-formateur.txt` (lien `https://gharel.github.io/quiz/#/partage?q=…`) | Le Quiz de Skazy Formation, en direct ou en solo. Le lien ouvre le quiz sans rien importer. Il contient les bonnes réponses : **formateur seulement**. |
| **Kahoot**       | `quiz-….kahoot.xlsx`                                                                                         | Kahoot ! : créer un kahoot, Ajouter une question > Importer > Importer une feuille de calcul                                                           |
| **Google Forms** | `quiz-….google-forms.gs`                                                                                     | Script à coller dans script.google.com. Il crée un formulaire en mode quiz (points, bonnes réponses, commentaires).                                    |

Un corrigé lisible (`quiz-….corrige.md`) est toujours fourni pour le formateur.

En plus de ces sorties, le quiz peut être **ajouté au projet Quiz** : fichier `src/data/quizzes/<id>.ts` du dépôt `gharel/quiz`, inscrit dans `src/data/quizzes/index.ts`. Il rejoint alors la bibliothèque intégrée de l'application, visible par tous après déploiement. Ce format a ses propres règles, décrites dans [references/projet-quiz.md](references/projet-quiz.md).

## Déroulé

1. **Paramètres.** Repère dans la demande, ou demande en une seule question groupée :
   - le support (fichier, JSON du skill `skazy-support-formation`, texte collé) ;
   - le **nombre de questions** : 10 par défaut, 15 à 20 pour un quiz final ;
   - la **part de vrai ou faux** : 25 % par défaut ;
   - la **sortie** : Quiz Skazy, Kahoot, Google Forms, ou les trois ;
   - l'**ajout au projet Quiz** : faut-il ajouter le quiz à la bibliothèque du projet Quiz (dépôt `gharel/quiz`), au format du projet ? Pose toujours cette question, sauf si la demande y répond déjà. Sans réponse claire, n'ajoute rien au projet ;
   - si le quiz va dans le projet, son **niveau** : Initiation, Intermédiaire ou Avancé. Reprends celui du support (`formation.niveau` du JSON de `skazy-support-formation`) ; sinon, demande-le.

   Si la sortie n'est pas précisée, produis les trois et explique à quoi sert chacune.

2. **Vérifier le support.** S'il est trop court ou trop vague pour le volume demandé, dis-le avant de générer. Propose alors de réduire le nombre de questions, de fournir un support plus complet ou de te limiter aux notions présentes.
3. **Récapituler** en quelques lignes avant de produire : support utilisé, nombre de questions, part de vrai ou faux, sortie choisie, ajout ou non au projet Quiz (avec le niveau). Ensuite, enchaîne sans attendre de validation, sauf si un paramètre est vraiment ambigu.
4. **Plan de couverture.** Liste les notions du support : objectifs, chapitres, points à retenir, exercices. Répartis les questions sur ces notions sans en surreprésenter une.
5. **Rédiger** en suivant [references/regles-qcm.md](references/regles-qcm.md) :
   - progression du simple au complexe ;
   - 4 propositions par QCM, une seule bonne réponse ;
   - distracteurs plausibles ;
   - bonne réponse placée à des endroits variés ;
   - une explication courte par question ;
   - 45 s pour une réponse libre (`text`), le temps de taper la réponse au clavier.

   **Quiz ajouté au projet Quiz** : applique en plus [references/projet-quiz.md](references/projet-quiz.md), qui l'emporte en cas de différence. Notamment : 10 questions (12 pour Microsoft 365) qui mélangent les six types, durées du projet, QCM dont la bonne réponse ne se repère ni à sa longueur ni à son évidence, aucun distracteur humoristique, aucune question déjà posée dans un autre quiz de la bibliothèque, titre « Sujet » ou « Sujet : angle » sans durée ni niveau.

6. **Écrire le JSON** au format Skazy Quiz v1, décrit dans [references/format-quiz.md](references/format-quiz.md). C'est le format de base des trois sorties. L'exemple complet est dans `exemples/quiz-exemple.json`. Selon la sortie visée :
   - **Kahoot ou Google Forms** : privilégie les types `single`, `multiple` et `truefalse`, qui passent tels quels.
   - **Kahoot** : respecte aussi ses limites, soit 120 caractères par question et 75 par réponse (idéalement 95 et 60). Voir [references/kahoot.md](references/kahoot.md).
   - **Google Forms** : voir [references/google-forms.md](references/google-forms.md).
   - **Quiz Skazy** : tous les types sont possibles, y compris `text`, `slider` et `order`.
   - **Projet Quiz** : `level` est obligatoire (1, 2 ou 3) et les six types sont attendus. Si le quiz sert aussi pour Kahoot ou Google Forms, garde-les : ils y sont convertis ou écartés.
7. **Produire les fichiers** :
   - **Si tu peux exécuter du Python** : lance la commande ci-dessous. Elle écrit les fichiers et affiche le lien du formateur. Les dépendances sont `openpyxl` (pour Kahoot), le reste n'utilise que la bibliothèque standard.

     ```bash
     python scripts/rendre_quiz.py quiz.json --sortie <dossier> --formats skazy,kahoot,forms,corrige
     ```

     Corrige chaque `ERREUR` : ce sont les règles de l'éditeur du Quiz. Lis les `ATTENTION` : conversions pour Kahoot ou Forms, bonne réponse toujours à la même place, explications manquantes.

     **Projet Quiz** : ajoute `--projet <chemin du dépôt quiz>` si le dépôt `gharel/quiz` est sur le poste (souvent `~/www/quiz`). Le script contrôle les règles du projet et les doublons avec la bibliothèque, écrit `src/data/quizzes/<id>.ts` et l'inscrit dans `index.ts`, sans jamais écraser un fichier. Lance ensuite `npm test` et `npm run build` dans le dépôt, et corrige jusqu'à ce qu'ils passent. Sans le dépôt, ajoute `projet` à `--formats` : le fichier `<id>.ts` est écrit dans le dossier de sortie.

   - **Sinon** :
     - donne le JSON complet dans un bloc de code ;
     - invite l'utilisateur à l'importer dans le Quiz (https://gharel.github.io/quiz/, Bibliothèque > Importer), ou à lancer la commande ci-dessus sur son poste pour obtenir aussi le fichier Kahoot, le script Google Forms et le lien du formateur ;
     - si l'utilisateur ne veut que Kahoot, tu peux donner directement le tableau à coller dans le modèle Kahoot (voir references/kahoot.md) ;
     - pour le projet Quiz, donne le contenu de `src/data/quizzes/<id>.ts` écrit au format de [references/projet-quiz.md](references/projet-quiz.md), et les deux lignes à ajouter dans `index.ts`.
8. **Livrer.**
   - Donne les paramètres retenus, le lien du formateur et les fichiers.
   - Dis toujours que ce lien et le fichier `.skazy-quiz.json` **contiennent les bonnes réponses** et ne se donnent pas aux participants. Le formateur ouvre le lien, quitte la partie (le quiz est alors dans sa bibliothèque, protégée par le mot de passe formateur), puis clique sur « Lancer en direct ». Les participants vont sur https://gharel.github.io/quiz/ et tapent le code affiché. N'écris jamais le lien du formateur dans un support, une slide ou un message destiné aux participants.
   - Explique en une ligne comment importer chaque sortie.
   - Signale les questions converties ou écartées pour Kahoot ou Forms.
   - Projet Quiz : indique les fichiers ajoutés ou modifiés dans le dépôt et le résultat de `npm test` et `npm run build`. Ne fais ni commit ni push sans accord explicite : un push sur `main` publie le quiz pour tous. Message proposé : `feat(quiz): <titre du quiz>`.

## Règles impératives

- **Fidélité au support** : chaque question et chaque bonne réponse doivent se vérifier dans le support. N'invente aucune notion, aucun chiffre, aucun exemple et aucune règle. En cas de doute, reformule prudemment ou renonce à la question.
- **Une bonne réponse indiscutable.** Pas de piège, pas de double négation, pas d'indice involontaire : la bonne réponse ne doit pas être plus longue, plus précise ou plus technique que les autres.
- **Explication** pour chaque question : une ou deux phrases qui disent pourquoi la réponse est juste, en s'appuyant sur le support.
- Vouvoiement, ton professionnel et encourageant. Pas d'emoji.

## Fichiers du skill

- `scripts/rendre_quiz.py` : contrôle du JSON (règles de l'éditeur du Quiz et contrôles pédagogiques), puis production du JSON Skazy Quiz, du lien du formateur, du fichier Kahoot, du script Google Forms, du corrigé et du fichier du projet Quiz (avec ses règles et l'inscription dans le dépôt).
- `references/regles-qcm.md` : règles de rédaction, progression, distracteurs.
- `references/format-quiz.md` : format Skazy Quiz v1, type par type, avec les limites de l'éditeur.
- `references/kahoot.md` : modèle d'import Kahoot et conversions.
- `references/google-forms.md` : script Apps Script et conversions.
- `references/projet-quiz.md` : ajout à la bibliothèque du projet Quiz (dépôt `gharel/quiz`) : règles, format du fichier, commandes.
- `exemples/quiz-exemple.json` : quiz de 12 questions (Excel, les bases) qui utilise les 6 types.

Version 1.5.0. Sources, mises à jour et autres skills : https://gharel.github.io/skills/
