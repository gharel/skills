# ADR : noter toutes les décisions

Un ADR (compte rendu de décision) dit ce qui a été décidé, pourquoi, et ce qui a été écarté. Un fichier par décision : `docs/adr/NNNN-<sujet>.md`, numéroté à partir de `0001`, jamais renuméroté.

## Quand en écrire un

Dès qu'un choix **engage la suite ou serait coûteux à changer**, ou dès que l'utilisateur tranche entre plusieurs options. Pas pour un détail de code ni une correction.

| Étape         | Décisions attendues                                                                   |
| ------------- | ------------------------------------------------------------------------------------- |
| Identité      | Nom, icône et couleur retenus, avec les propositions écartées                         |
| Design system | Contexte, design system, façon de le reprendre, écarts                                |
| Dossier       | Pile technique ; données, stockage et vie privée ; qui peut ouvrir l'app ; hors-ligne |
| Code          | Chaque dépendance d'exécution, service externe, format de données ou protocole ajouté |
| Mise en ligne | Hébergement, dépôt privé ou public, protection de l'accès                             |
| Référencement | Rubrique choisie, ou absence des pages Pro et Perso                                   |

Une décision déjà couverte par un ADR ne se répète pas : le compléter ou y renvoyer.

## Gabarit

```md
# ADR NNNN : <décision en quelques mots>

- Statut : proposé | accepté | remplacé par l'ADR NNNN
- Date : AAAA-MM-JJ
- Décidé par : l'utilisateur | l'assistant, à confirmer

## Contexte

Le besoin et les contraintes, en quelques phrases.

## Décision

Ce qui est retenu.

## Options écartées

- **Option** : pourquoi non.

## Conséquences

Ce que cela permet, ce que cela coûte, ce qu'il faudra surveiller.
```

## Règles

- **Accepté** seulement si l'utilisateur l'a dit. Un choix fait sans lui reste « proposé », « l'assistant, à confirmer », et figure dans le compte rendu.
- Un ADR accepté ne se réécrit pas : une nouvelle décision crée un nouvel ADR, et l'ancien passe à « remplacé par ».
- Un fait vérifié en ligne porte sa source et sa date.
- L'ADR part dans le même commit que le changement qu'il explique.

## Contrôle avant de clore

Relire la conversation et l'historique du dépôt, lister les décisions prises, et vérifier que chacune a son ADR. Écrire ceux qui manquent, puis donner la liste à l'utilisateur, avec ceux qui restent à confirmer.
