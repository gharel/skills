---
name: creation-app
description: "Cadre une nouvelle application puis la mène jusqu'à sa mise en ligne. Pose d'abord quatre questions (pro, perso ou UNC ; sujet ; nombre de noms et d'icônes ; nombre de couleurs), reprend le design system du contexte (design-skazy, ui.shadcn.com ou GitHub Primer), propose des noms, des icônes et des couleurs principales, puis enchaîne après validation : maquette, specs, code, commit, push, déploiement, ajout à la page Pro ou Perso et au tableau de bord, avec un ADR pour chaque décision. À utiliser dès que l'utilisateur veut créer, lancer ou démarrer une nouvelle app, un outil web ou un site applicatif, ou cherche un nom, une icône ou une couleur pour une app, même sans citer le skill."
license: Propriétaire.
compatibility: Les propositions marchent dans tout assistant. La maquette, le code et la mise en ligne demandent un accès aux fichiers, à git et à GitHub.
metadata:
  version: '1.0.1'
  categorie: perso
  auteur: Guillaume Harel
  source: https://github.com/gharel/skills
---

# Création d'une app

Partir d'un sujet et arriver à une app en ligne, référencée et documentée, sans que l'utilisateur répète ses consignes. Trois arrêts lui laissent la main : le choix de l'identité, la validation du dossier, l'accord de mise en ligne.

## Déroulé

| Étape              | Produit                            | Se termine par                 |
| ------------------ | ---------------------------------- | ------------------------------ |
| 1. Cadrer          | Réponses aux quatre questions      | Réponses de l'utilisateur      |
| 2. Proposer        | Noms, icônes, couleurs principales | **Arrêt 1 : il choisit**       |
| 3. Dossier         | Maquette, specs, premiers ADR      | **Arrêt 2 : il valide**        |
| 4. Coder           | App testée, commits, push          | Tests réussis                  |
| 5. Mettre en ligne | Déploiement vérifié                | **Arrêt 3 : avant de publier** |
| 6. Référencer      | Page Pro ou Perso, tableau de bord | Liens vérifiés                 |
| 7. Clore           | Bilan, ADR complets                | Compte rendu                   |

Un arrêt attend une réponse : ne rien commencer de l'étape suivante avant. Un accord donné d'avance pour plusieurs étapes vaut pour celles qu'il nomme. Si l'utilisateur ne veut que les propositions, s'arrêter à l'étape 2.

## 1. Cadrer : les quatre questions

Les poser **ensemble, avant toute proposition**. Ne pas reposer celle dont la réponse est déjà dans la demande, et ne pas deviner les autres. Un sujet donné en quelques mots suffit : le reformuler en une phrase, à corriger s'il le faut. Un contexte seulement suggéré (« mes plantes ») se demande.

1. **Est-ce du pro, du perso ou de l'UNC ?**
2. **Quel est le sujet de l'app ?** (à qui elle sert et ce qu'elle permet de faire, en une phrase)
3. **Combien de noms et d'icônes proposer ?** (deux nombres ; un seul nombre vaut pour les deux)
4. **Combien de variations de couleur principale proposer ?**

Si tu peux afficher un formulaire à choix, l'utiliser ; sinon, une liste numérotée. S'il répond « comme tu veux » à une quantité : 3 noms, 4 icônes, 3 couleurs, et le dire.

## Le design system suit la réponse 1

| Contexte  | Design system                                  | À lire avant de proposer                                 |
| --------- | ---------------------------------------------- | -------------------------------------------------------- |
| **Pro**   | **design-skazy** (dépôt `gharel/design-skazy`) | [references/design-pro.md](references/design-pro.md)     |
| **Perso** | **shadcn/ui** (https://ui.shadcn.com)          | [references/design-perso.md](references/design-perso.md) |
| **UNC**   | **GitHub Primer** (https://primer.style)       | [references/design-unc.md](references/design-unc.md)     |

Ne lire que le fichier du contexte choisi, et ne jamais mélanger deux design systems. Si sa source est introuvable, le dire et demander où elle est ; ne pas la remplacer par une imitation.

## 2. Proposer

Respecter **exactement** les quantités demandées. Tout part du sujet : une proposition qui irait à n'importe quelle app est à refaire.

- **Noms.** Courts (un mot si possible), faciles à dire et à écrire en français, liés au sujet par le sens, l'usage ou une image. Varier les pistes. Écarter un nom déjà pris par un projet de l'utilisateur (dossiers de `~/www`, dépôts GitHub) ou par une app connue du même domaine : le vérifier si tu peux chercher, sinon écrire « disponibilité non vérifiée ». Pour chacun : le nom, le lien avec le sujet en une phrase, l'adresse qu'il donnerait (`gharel.github.io/<nom>/`).
- **Icônes.** Des idées différentes, pas des variantes d'un même dessin. Une seule forme, lisible à 16 px, selon les règles d'icône du design system. Jamais d'emoji ni d'imitation d'un logo existant.
- **Couleurs principales.** Prises dans les limites du design system, avec les valeurs en thème clair et en thème sombre, le contraste du texte posé dessus (4,5:1 au moins) et la raison du choix. Signaler toute couleur proche de celle d'une autre app du même contexte.

**Présenter** : si tu peux produire une image, une planche qui montre chaque icône à 64, 32 et 16 px, et chaque couleur sur l'icône, un bouton et un lien, en clair et en sombre ; regarder la planche avant de l'envoyer. Si tu peux seulement écrire du code, donner les SVG. Sinon, décrire chaque icône en une phrase, avec le nom de l'icône de bibliothèque dont elle part.

Donner sa préférence (un nom, une icône, une couleur) en une ligne, puis demander à l'utilisateur ses choix, par leurs repères : N1, N2… pour les noms, I1… pour les icônes, C1… pour les couleurs. **Arrêt 1.**

## 3 à 7. De la maquette à la mise en ligne

Suivre [references/etapes.md](references/etapes.md), qui détaille chaque étape : dossier, code, mise en ligne, page Pro ou Perso, tableau de bord, contrôles. L'ordre est fixe : maquette, specs, validation, code, commit, push, déploiement, référencement.

Sans accès aux fichiers ou à git, livrer la maquette, les specs et les ADR sous forme de fichiers dans la réponse, et dire ce qui reste à faire sur le poste.

## ADR : toutes les décisions, à toutes les étapes

Chaque décision qui engage la suite a son ADR dans `docs/adr/`, écrit **quand elle est prise**, pas à la fin. Gabarit, liste des décisions attendues et contrôle final : [references/adr.md](references/adr.md).

## Règles essentielles

- Aucune proposition avant les réponses, aucun dépôt GitHub avant l'arrêt 2, aucune publication avant l'arrêt 3.
- Les consignes du poste (`AGENTS.md`, `CLAUDE.md`, règles globales) et celles des dépôts touchés passent avant ce skill.
- Ne rien inventer : ni validation, ni résultat de test, ni disponibilité d'un nom. Ce qui n'est pas vérifié est dit.
- Ne jamais demander, lire ni écrire un mot de passe ou une clé. Aucune donnée personnelle dans la maquette ni dans les exemples.

Version 1.0.1. Sources et mises à jour : https://gharel.github.io/skills/
