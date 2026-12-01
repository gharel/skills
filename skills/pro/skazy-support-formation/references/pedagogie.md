# Construire le support à partir du plan

Ces conventions reprennent celles de l'ancien skill `support-creator`, adaptées au modèle « Support de formation » du design system Skazy Formation. Elles servent l'apprentissage : on retient mieux ce qui est lisible, rythmé et mis en pratique.

## Correspondance entre le plan et le support

| Élément du plan                      | Dans le support                                                                           |
| ------------------------------------ | ----------------------------------------------------------------------------------------- |
| Intitulé, catégorie, niveau, durée   | Bloc `formation` (couverture, pied de chaque slide)                                       |
| Objectifs                            | Slide `objectifs`, mêmes verbes en gras                                                   |
| Parties du programme et leurs durées | Slide `programme`, puis un `chapitre` par partie (même titre, même durée, mêmes points)   |
| Points d'une partie                  | Slides de contenu du chapitre, au moins une par point important                           |
| « Atelier pratique : … »             | Slide `exercice` ou `exercice-etapes` du chapitre                                         |
| « Projet final »                     | `exercice` détaillé, éventuellement suivi d'une slide `image` (« Votre projet est prêt ») |
| Modalités d'évaluation               | Slide `evaluation` (quiz final, satisfaction)                                             |

## Déroulé type d'une journée (7 h)

1. **Ouverture** : `couverture`, `faisons-connaissance`, `objectifs`, `programme`. Un tour de table sur mesure (`tourDeTable`) garde toujours en dernier une question personnelle et légère : film ou dessert préféré, dernier livre lu, loisir. Elle détend le groupe dès le début.
2. **Chaque chapitre**, pour chaque partie du plan :
   - `chapitre` ;
   - 3 à 8 slides de contenu aux mises en page variées ;
   - au moins un `exercice` ou `exercice-etapes`, placé après les notions qu'il mobilise ;
   - 0 à 3 `quiz` (questions rapides), facultatifs ;
   - `a-retenir`, 3 messages au plus.
3. **Clôture** : `evaluation`, `ressources`, `questions`, puis au choix `battle`, `accompagnement-360` et `autres-formations` (les deux dernières pour les sessions inter-entreprises).

Repère de volume : 25 à 45 slides par journée, soit 8 à 12 minutes par slide de contenu en comptant les exercices.

## Une idée par slide

- Une slide porte **une seule idée**. Au-delà d'environ 4 éléments, découpe en deux slides : mieux vaut deux slides claires qu'une slide tassée.
- Les points de liste tiennent sur une ligne : mot-clé en gras, deux-points, explication courte.
- Chaque slide a un élément visuel : capture, chiffre, icône, tableau, frise. Une slide « titre et puces » répétée s'oublie aussitôt.

## Une idée, un lieu, un rappel

Un support qui redit la même chose sur plusieurs slides lasse l'audience et prend la place d'idées nouvelles. Avant le rendu, relis le JSON entier pour dédoublonner :

- **Une slide de référence par idée.** Ailleurs, un seul rappel : l'« À retenir » ou le quiz, pas les deux. Un encadré `bon-a-savoir` n'est pas un rappel : il apporte une règle que les autres slides ne disent pas.
- **Un rappel reformule.** Il ne recopie ni le titre ni la phrase de la slide de référence : il dit la conséquence ou le geste à faire. Plutôt que « La description décide du déclenchement » (déjà dit), écris « Une compétence qui ne se déclenche pas ? Revoyez sa description ».
- **Une notion n'est pas redéfinie** d'une slide à l'autre : une `notion-cle` ne reprend pas les termes que le `comparatif` suivant oppose, une slide ne redit pas dans un point ce que dit déjà son texte.
- **Les exemples filent d'un chapitre à l'autre** au lieu de repartir de zéro : l'atelier d'un chapitre peut reprendre et prolonger celui d'un chapitre précédent, en le disant.
- Le script signale les passages repris mot pour mot (« redite mot pour mot »), le quiz qui reprend une slide qui le précède et la phrase de notes recopiée. Il ne voit pas les paraphrases : c'est à ta relecture de les trouver.

## Choisir la mise en page

| Le contenu est…                                      | Mise en page                                                  |
| ---------------------------------------------------- | ------------------------------------------------------------- |
| Une notion à expliquer, avec un exemple              | `contenu` (capture ou schéma à droite)                        |
| Un terme à définir, à faire répéter                  | `notion-cle`                                                  |
| Un chiffre marquant                                  | `chiffre-cle`                                                 |
| Une évolution, une comparaison chiffrée              | `graphique`                                                   |
| Une suite d'étapes dans un outil                     | `pas-a-pas` (3-4 captures) ou `capture` (une capture annotée) |
| Deux options à comparer                              | `comparatif` ou `avant-apres`                                 |
| Une formule, une commande, du code                   | `code`                                                        |
| Des raccourcis clavier                               | `raccourcis`                                                  |
| Une astuce, une erreur fréquente, une bonne pratique | `bon-a-savoir`                                                |
| Un historique, des versions                          | `frise`                                                       |
| Une définition longue, une étude de cas              | `texte`                                                       |
| Une pause, une phrase forte                          | `citation` ou `image`                                         |

Alterne les mises en page : deux slides consécutives n'utilisent jamais la même, sauf pour les quiz.

## Exercices

- **Au moins un exercice par chapitre**, au plus un par sous-partie.
- Mélange les manipulations concrètes (tester, configurer, produire) et les mises en situation (cas client, jeu de rôle, analyse en binôme).
- Un exercice comprend :
  - un contexte en une ou deux phrases (la situation, ce qu'on attend) ;
  - 2 à 5 consignes numérotées qui commencent par un verbe d'action, la dernière servant à vérifier le résultat ;
  - une durée réaliste ;
  - le fichier fourni s'il y en a un ;
  - le livrable attendu ;
  - un bonus pour les plus rapides.
- `exercice-etapes` convient aux ateliers longs, découpés en préparer, réaliser, vérifier.
- Un exercice qui applique une méthode vue juste avant y renvoie (« appliquez les 4 étapes du pas-à-pas ») au lieu de la recopier. Il ajoute ce qui lui est propre : le cas, le critère de réussite, le partage du résultat.

## Quiz dans le support

- Questions rapides de fin de chapitre : 2 à 4 propositions courtes, une seule bonne réponse, des distracteurs plausibles.
- **Une situation nouvelle, pas un rappel immédiat.** Le quiz pose un cas concret que la slide n'a pas décrit, et fait appliquer la notion. Plutôt que « Que demander avant de coder ? » juste après la slide « Le plan d'abord », demande « Votre simulateur affiche un total faux : que dire à Claude ? ». Ne reprends ni la phrase ni l'exemple des slides qui précèdent.
- **Une notion par quiz.** Deux quiz du support ne portent pas sur la même notion ; privilégie les notions qui n'ont pas encore de rappel.
- La bonne réponse ne doit pas toujours être à la même place.
- L'`explication` s'affiche dans les notes de la slide réponse.
- Le quiz final complet se fait avec le skill `skazy-quiz` (Kahoot, Google Forms ou Quiz Skazy) : la slide `evaluation` y renvoie.

## Notes formateur

Renseigne `notes` sur chaque slide de contenu, d'exercice et de quiz. Les notes rendent le support animable par un autre formateur. Elles contiennent, en 2 à 5 phrases :

- ce qu'il faut dire ou montrer (démonstration en direct, exemple à donner) ;
- une question à poser au groupe ;
- la durée indicative ;
- la transition vers la slide suivante.

Dans le PPTX, chaque point, carte, étape ou ligne de tableau apparaît à son tour, au clic. L'ordre des éléments du JSON est donc l'ordre de la présentation. Les notes peuvent suivre ce rythme : « Clic : … » pour ce qu'il faut dire à chaque apparition.

- **Préparer la session** : la note de la couverture liste, avec leurs numéros de slide, les points à vérifier avant la formation (offre, versions, fonctions qui évoluent, dates). Les autres notes ne répètent pas « à vérifier avant la session ».
- **Des transitions variées** : pas la même formule d'une slide à l'autre (« Faites le lien avec… », « Transition : », « Enchaînez sur… »). Une transition annonce ce qui vient, en une phrase propre à la slide.

## Liens et ressources

- Dès qu'un sujet appelle un outil (site d'entraînement, documentation, gabarit), mets le lien dans la slide ou dans les notes.
- Regroupe ces liens sur la slide `ressources`, avec 4 liens au plus.
- Préfère les ressources stables, officielles et en français.
- La dernière ressource renvoie vers la suite chez Skazy (formation.skazy.nc, niveau supérieur).

## Captures d'écran

Une capture montre l'écran au moment où l'on en parle : c'est ce que les participants doivent reconnaître sur leur poste.

- **Capture fournie** : chemin du fichier dans `image`.
- **Pas de capture** : décris l'écran en capture simulée (`"image": {"maquette": {…}}`, voir `format-support.md`). Le script la dessine avec la mention « Capture simulée ».
  - Reproduis l'interface réelle : mêmes menus, mêmes libellés, même enchaînement. Pas de fonction ni de bouton inventés.
  - Un écran par maquette, 2 à 5 blocs. Montre l'état utile : l'élément choisi (`choisi`, `*`), la zone sur laquelle cliquer (`cible`).
  - Dans un `pas-a-pas`, chaque étape est un gros plan : 1 ou 2 blocs, sans menu latéral.
  - Sur une slide `capture`, place les repères avec `repere` sur les blocs : le script calcule leur position.
  - Des données d'exemple réalistes et sans donnée personnelle réelle : noms fictifs, montants plausibles.
- Liste les captures simulées dans ta réponse : le formateur peut les remplacer par de vraies.
- Ne mets jamais une photo ou une image sans rapport à la place d'une capture.

## À éviter

- Garder des slides denses pour ne pas perdre de contenu : on perd l'audience.
- Redire une idée sur plusieurs slides, ou recopier une slide dans le quiz ou l'« À retenir » qui suit.
- Utiliser un ton anxiogène ou trop technique pour le niveau visé.
- Enchaîner la théorie sans mise en pratique : elle est oubliée en quelques jours.
- Oublier les notes formateur : le support n'est alors animable que par son auteur.
- Inventer des chiffres ou des sources.
