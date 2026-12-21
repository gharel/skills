---
name: skazy-support-formation
description: "Crée le support de formation (diaporama) d'une formation Skazy Formation à partir de son plan de formation (JSON du skill skazy-plan-formation, DOCX, PDF ou simple texte). Découpe chaque partie du programme en slides variées, une idée par slide, avec exercices pratiques, quiz, points à retenir et notes formateur, en suivant les 30 mises en page du modèle « Support de formation » du design system Skazy Formation (couleurs, photos et stickers de la catégorie). Produit un HTML à projeter ou à imprimer en PDF et un PPTX pour PowerPoint ou Google Slides. À utiliser dès que l'on demande un support, un diaporama, des slides, un deck ou une présentation de formation, ou de transformer un plan en support."
license: Propriétaire. Réservé à Skazy Formation.
metadata:
  version: '1.7.1'
  categorie: pro
  auteur: Guillaume Harel, Skazy Formation
  source: https://github.com/gharel/skills
  ordre: '2'
  charte: skazy-formation
---

# Support de formation Skazy Formation

Transformer un plan de formation en diaporama prêt à animer. Le diaporama suit le modèle « 4. Support de formation par catégorie » du Skazy Formation Design System :

- format 1920 × 1080, fond blanc, police Raleway ;
- couleur, photos et stickers donnés par la catégorie ;
- 30 mises en page, de la couverture à « Nos autres formations ».

Tu rédiges le contenu dans un fichier JSON. Un script produit le HTML et le PPTX, fidèles à la charte.

## Déroulé

1. **Lire le plan.** Récupère l'intitulé, la catégorie, le niveau, la durée, les objectifs et les parties du programme avec leurs points et leurs durées.
   - Le plan peut venir d'un `plan.json` du skill `skazy-plan-formation`, d'un DOCX ou PDF de plan, ou d'un texte collé.
   - S'il n'y a pas de plan, propose d'abord d'en créer un avec `skazy-plan-formation`. Une demande simple (« un support sur X ») peut aussi être traitée directement : fais alors des hypothèses raisonnables sur le plan.
2. **Cadrer en une seule question groupée, si besoin.** Selon ce qui manque :
   - le nom du formateur et son e-mail (par défaut : Guillaume Harel, formation@skazy.nc) ;
   - le public ;
   - le volume souhaité (support complet ou un seul chapitre) ;
   - les captures ou fichiers d'exercice disponibles.

   Ne repose pas une question dont la réponse figure déjà dans le plan ou dans la conversation.

3. **Concevoir l'architecture, partie par partie, avant de rédiger.** Suis [references/pedagogie.md](references/pedagogie.md) :
   - **ouverture** : couverture, faisons connaissance, objectifs, programme ;
   - **chaque partie du plan** : un intercalaire `chapitre`, puis 3 à 8 slides de contenu aux mises en page variées, au moins un `exercice`, éventuellement un ou deux `quiz`, et un `a-retenir` ;
   - **clôture** : évaluation, ressources, questions, puis au choix battle, accompagnement 360° et autres formations.
4. **Rédiger le JSON** au format de [references/format-support.md](references/format-support.md) : les 30 types de slides, leurs champs et quand les utiliser.
   - Une idée par slide.
   - Textes courts.
   - Gras `**…**` sur les mots-clés.
   - Des **notes formateur** (`notes`) sur chaque slide : ce qu'il faut dire, une question à poser, la durée, la transition. La note de la couverture liste les points à vérifier avant la session.
   - **Relire pour dédoublonner** avant le rendu : une idée, une slide de référence, un seul rappel (« À retenir » ou quiz) qui reformule. Les quiz posent une situation nouvelle, sur des notions différentes. Voir « Une idée, un lieu, un rappel » dans `references/pedagogie.md`.
   - **Captures d'écran** : pour chaque emplacement sans vraie capture (`contenu`, `capture`, étapes du `pas-a-pas`, `avant-apres`), décris l'écran en **capture simulée** (`"image": {"maquette": {…}}`, voir « Captures simulées » dans `references/format-support.md`). Le script la dessine aux proportions de l'emplacement, avec la mention « Capture simulée ». Reproduis l'interface réelle (menus, libellés, enchaînement), sans fonction inventée. Pas d'emplacement vide quand l'écran est connu.
   - Exemple complet : `exemples/support-exemple.json`, qui utilise les 30 mises en page et une capture simulée.
5. **Produire les fichiers** :
   - **Si tu peux exécuter du Python** : lance la commande ci-dessous. Elle crée `support-<intitulé>.html` et `support-<intitulé>.pptx`.

     ```bash
     python scripts/rendre_support.py support.json --sortie <dossier>
     ```

     Ajoute `--verifier` pour contrôler le JSON sans rien produire, et `--formats html` ou `--formats pptx` pour un seul format. Corrige chaque `ERREUR`. Prends en compte les `ATTENTION` : texte trop long, chapitre sans exercice, notes manquantes (une note par slide de contenu), maquette trop chargée ou bloc inconnu, redites (passage repris mot pour mot, quiz qui reprend une slide qui le précède, phrase de notes recopiée). Le script indique aussi le nombre de captures simulées. Les dépendances sont `python-pptx` et `pillow`. Si elles manquent, le script affiche la commande `pip install`. Les photos Unsplash de la banque de la charte sont téléchargées au moment du rendu. Sans accès réseau, le PPTX garde des emplacements à remplir.

   - **Sinon** : donne le JSON complet dans un bloc de code, avec la commande ci-dessus. L'utilisateur la lance sur son poste, dans le dossier du skill.
6. **Livrer** :
   - **Résumé** : nombre de slides, chapitres, exercices et quiz.
   - **Captures simulées** : liste-les (slides et écrans représentés) ; le formateur peut les remplacer par de vraies captures (chemin du fichier dans `image`).
   - **Emplacements à compléter** : les captures restées vides, s'il y en a. Le QR code de la slide « Votre avis compte » n'est pas à compléter : il est fixe et mène à l'enquête de satisfaction (https://forms.gle/eKdcnxqCfGGBEx8A6), lien cliquable sur le texte et sur l'image, dans le HTML comme dans le PPTX.
   - **HTML** : flèches pour naviguer, **N** pour les notes formateur, **F** pour le plein écran, bouton PDF pour l'impression en 16:9.
   - **PPTX** : s'ouvre dans PowerPoint ; dans Google Slides, passer par Fichier > Importer des diapositives. Les notes formateur sont dans les notes du présentateur. Chaque slide de contenu se dévoile clic par clic, en fondu de 0,4 s (`"animations": false` dans `formation` pour les retirer).
   - **Suite** : propose de créer le quiz de la formation à partir de ce support avec le skill `skazy-quiz`.

## Règles essentielles

- **Une idée par slide.** Une slide qui porte plus de 4 éléments se découpe en deux. Le support compte en général plus de slides que le plan n'a de lignes : 25 à 45 slides pour une journée, c'est normal.
- **Ne pas se répéter.** Chaque idée a sa slide de référence ; un rappel la reformule au lieu de la recopier, et un exercice renvoie à la méthode au lieu de la redire.
- **L'ordre des éléments est l'ordre des clics.** Dans le PPTX, chaque point, carte, étape ou ligne de tableau apparaît à son tour : range-les dans l'ordre où tu veux les présenter.
- **Varier les mises en page.** Ne répète jamais deux fois de suite la même, sauf pour les quiz. Choisis-la selon le contenu, en t'aidant du tableau de `references/format-support.md` :
  - une notion : `contenu` ou `notion-cle` ;
  - une donnée : `chiffre-cle` ou `graphique` ;
  - une procédure : `pas-a-pas` ou `capture` ;
  - un choix : `comparatif` ;
  - une syntaxe : `code` ;
  - une mise en garde : `bon-a-savoir` ;
  - une histoire : `frise`.
- **Pratiquer.** Au moins un exercice par chapitre, au plus un par sous-partie. Mélange manipulations d'outil et mises en situation. Un exercice indique toujours :
  - la durée ;
  - les consignes numérotées, qui commencent par un verbe ;
  - le livrable ;
  - un bonus si possible.
- **Rester fidèle au plan.** Reprends ses objectifs, ses parties, ses durées et son vocabulaire. Pas de notion hors sujet.
- **Ne rien inventer** de vérifiable sans le signaler : chiffre, source, date, nom d'outil. Pour une donnée d'illustration, écris-le dans `source` (« chiffres d'illustration, à vérifier »). Une capture simulée montre l'interface telle qu'elle est ; elle garde sa mention « Capture simulée ».
- **Liens cliquables** vers les outils et ressources utiles, regroupés sur la slide `ressources`.
- Le ton suit la charte : professionnel, accessible, encourageant, vouvoiement. Pas d'emoji. Les titres prennent une majuscule initiale seulement.

## Fichiers du skill

- `scripts/rendre_support.py` : contrôle du JSON, puis rendu HTML et PPTX. Il s'appuie sur `support_modele.py`, `support_html.py`, `support_pptx.py` et `charte.py`.
- `scripts/maquette.py` : dessine les captures simulées (Pillow) aux proportions de chaque emplacement d'image.
- `scripts/pptx_google_slides.py` : allège le PPTX (dispositions inutilisées, vignette, images à leur taille d'affichage), appliqué à chaque rendu et utilisable sur un PPTX retouché.
- `assets/charte/` : charte du design system design-skazy, seule source de vérité (couleurs, catégories, logos, banque de photos). Le rendu reproduit le modèle « Support de formation » de design-skazy. Le `.zip` du skill l'embarque. `scripts/charte.py` la lit et dessine icônes et stickers. Si le dépôt design-skazy est sur le poste (variable `DESIGN_SKAZY`, ou dossier `design-skazy` voisin), `charte.py` lit la charte dans son export : elle est à jour sans réinstaller le skill. Les modèles ne sont jamais copiés, seulement comparés à l'alignement du skill (`assets/charte/alignement.json`).
- `references/format-support.md` : les 30 types de slides, leurs champs et quand les utiliser.
- `references/pedagogie.md` : construction du déroulé à partir du plan, rythme, exercices, quiz, notes formateur.
- `exemples/support-exemple.json` : support complet (Excel, les bases).

Version 1.3.0. Sources, mises à jour et autres skills : https://gharel.github.io/skills/
