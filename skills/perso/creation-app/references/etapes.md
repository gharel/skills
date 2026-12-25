# De la maquette à la mise en ligne

Les projets sont rangés dans `~/www/<nom>`. Avant de commencer, regarder une app récente du même contexte et reprendre sa structure, ses flux GitHub et ses scripts plutôt que d'en inventer.

## 3. Dossier : maquette, specs, premiers ADR

Tout reste sur le poste : ni `git init`, ni dépôt GitHub.

1. **Comparer** brièvement trois à cinq apps existantes sur le sujet, si tu peux chercher : ce qu'elles font bien, ce qui manque. Citer les sources.
2. **Maquette** : `maquette/index.html`, autonome, avec le design system du contexte et l'identité choisie. Les écrans principaux, avec du contenu réaliste, en clair et en sombre, à 320, 360, 390, 820 et 1440 px. La regarder en captures avant de la montrer.
3. **Specs** : `docs/specs/001-<sujet>.md`, une par fonctionnalité, courtes. Contexte, critères d'acceptation vérifiables, hors périmètre, statut. Y répondre à deux questions : qui peut ouvrir l'app, et où vont les données ?
4. **Consignes** : `AGENTS.md` à la racine (projet, pile, règles, commandes). Pas de `CLAUDE.md` qui ne ferait que l'importer : Claude Code lit `AGENTS.md` directement.
5. **ADR** : identité, design system, pile, données, au statut « proposé ».

Montrer la maquette, résumer les specs et les décisions, poser les questions restantes en une fois. Dès la remise, noter au tableau de bord la relecture de la maquette et des specs (commandes au § 6, « Tableau de bord ») ; si le projet n'est pas encore au tableau, le dire et l'ajouter ensuite. **Arrêt 2.** Une fois le dossier validé, passer specs et ADR à « accepté », avec la date.

## 4. Coder, committer, pousser

1. Créer le dépôt, **privé** par défaut (`gharel/<nom>`), branche `main`. Demander si une raison impose un dépôt public.
2. Écrire les tests avec le code, spec par spec. Commits courts, en français, au format Conventional Commits.
3. À prévoir dès la première version :
   - consignes aux robots (`noindex, nofollow, noai`) sur chaque page, 404 comprise : reprendre le bloc d'une app récente ;
   - thème clair et sombre, `darkreader-lock` : mécanique commune aux outils (pro, perso) ou celle de `cours-2027` (UNC) ;
   - « Notes de version », la plus récente en premier, et numéro de version affiché ;
   - icône iPhone, manifeste et mises à jour si l'app s'installe ;
   - contrôle des secrets et mises à jour de bibliothèques, comme dans les dépôts voisins ;
   - aucune ressource distante à l'exécution, sauf nécessité notée dans un ADR.
4. Lancer les tests **sans aucun son**, plus un contrôle d'accessibilité et de débordement à 320 px.
5. Pousser sur `main`. Pas de demande de fusion, sauf si l'utilisateur en veut une.

Tant que l'arrêt 3 n'est pas passé, ne pas activer la publication.

## 5. Mettre en ligne

**Arrêt 3.** Avant de publier, donner l'adresse, la version et ce qui sera visible. Rappeler que **le site GitHub Pages est public même si le dépôt est privé** : si l'app contient des données privées, proposer une protection d'abord.

Après l'accord :

1. Ajouter le flux de publication, activer GitHub Pages (source : GitHub Actions) et autoriser `main` dans l'environnement `github-pages`.
2. Pousser, attendre la fin du flux, puis ouvrir l'adresse publiée : page, icône, version, thèmes, liens, console sans erreur.
3. En cas d'échec, corriger et recommencer. Ne pas annoncer une app en ligne sans l'avoir ouverte.

## 6. Référencer

Seulement quand l'app est en ligne, sauf les relectures, notées dès la remise (§ 3).

### Page Pro ou Perso

| Contexte  | Où                                             | Comment                                                                                                                                                                                    |
| --------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Pro**   | Dépôt `pro`, https://gharel.github.io/pro/     | « Un nouvel outil » dans `pro/AGENTS.md` : lanceur, carte, icône, couleurs, tests, README. Demander la rubrique (Outils généraux, Outils IA, Logiciels, équipe) si elle n'est pas évidente |
| **Perso** | Dépôt `perso`, https://gharel.github.io/perso/ | « Ajouter un projet » dans `perso/README.md` : carte, version, captures claire et sombre, icône dans `socle/icones/`. Ajouter la couleur au tableau de `design.md`                         |
| **UNC**   | Ni l'une ni l'autre par défaut                 | Demander à l'utilisateur s'il veut un lien quelque part                                                                                                                                    |

Lancer les tests de ce dépôt s'il en a (`pro`), sinon contrôler la page en local (`perso`), committer, pousser, puis vérifier la carte en ligne.

### Tableau de bord

Outils dans `~/www/gharel.github.io/tableau/_outils/`, mode d'emploi dans leur `LISEZMOI.md`. Le tableau trouve seul les dépôts de `~/www` ; il reste à classer l'app.

1. `node publier.mjs` : relève le nouveau projet.
2. `node suivi.mjs ouvrir`, ajouter l'identifiant du dossier à la liste `pro` ou `perso` des réglages (et `noms`, `icones` si besoin), puis **toujours** `node suivi.mjs fermer`. Pour une app UNC, demander s'il faut la ranger en Pro ou en Perso, les deux seuls groupes du tableau ; sans choix, elle reste « À classer ».
3. Ce qui attend l'utilisateur : `node suivi.mjs ajouter <projet> "<texte>" vous <essai|relecture|décision|action> - "<note>"`.
4. `node publier.mjs`, puis `node suivi.mjs liste <projet>` pour vérifier.

Ne jamais modifier `donnees.json` à la main, ni afficher ou copier la clé du poste. Sans cette clé, donner à l'utilisateur le texte à ajouter.

## 7. Clore

- Contrôle des ADR ([adr.md](adr.md)) et des statuts de specs.
- Serveurs et fichiers temporaires arrêtés et supprimés.
- Compte rendu court : adresse, version, ce qui est vérifié, ce qui ne l'est pas, ce qui attend l'utilisateur, suite proposée.
