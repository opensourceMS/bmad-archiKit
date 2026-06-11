# Standard qualité des skills Samourai ArchiKit

## Objectif

Ce standard définit le contrat minimal vérifiable de chaque skill. Il s'applique aux skills Samourai et, avec le profil `utility`, aux skills documentaires génériques.

## Règles obligatoires

1. Un skill possède un objectif principal unique.
2. Le déclencheur est explicite et testable.
3. Le périmètre et le hors périmètre sont bornés.
4. Les entrées requises et optionnelles sont identifiées.
5. Les faits, hypothèses, contraintes, informations manquantes et recommandations sont séparés.
6. Les conditions d'arrêt et d'escalade sont explicites.
7. Le format de sortie est stable et vérifiable.
8. Les critères d'acceptation sont binaires ou mesurables.
9. Les preuves attendues sont indiquées.
10. Le niveau de confiance et les points ouverts sont visibles.
11. Un skill d'analyse ne valide pas son propre travail.
12. Une décision structurante déclenche une matrice et une ADR.
13. Un risque majeur non couvert entraîne un refus de validation.
14. Une information inconnue reste `INCONNU — à confirmer` et reçoit un identifiant `Q-xxx`.
15. Un skill ne crée pas de standard interne, métrique ou contrainte sans source.

## Contrat d'utilisation attendu

Chaque `SKILL.md` contient, directement ou via une référence normative explicite :

```markdown
## Contrat d'utilisation

### Déclencheur
### Objectif principal
### Périmètre
### Hors périmètre
### Entrées requises
### Conditions d'arrêt et d'escalade
### Format de sortie
### Critères d'acceptation
### Garde-fous
### Exemple minimal
```

## Profils

### Architecture

Exige en plus : besoin, inclus/exclus, faits, hypothèses, contraintes, informations manquantes, exigences fonctionnelles et non fonctionnelles, risques, alternatives, impacts qualité, dépendances SI, ADR si choix, preuves et points ouverts.

### Writer

Assemble ou transforme des éléments déjà décidés. Il ne prend pas de nouvelle décision silencieuse. Toute incohérence ou absence de source devient un bloqueur ou une information manquante.

### Reviewer

Lecture seule, indépendant de l'auteur, findings sourcés, critères binaires, refus explicite et absence de correction silencieuse.

### Orchestrator

Sélectionne les compétences, impose les dépendances, conserve l'état des portes, empêche l'auto-validation et exige une nouvelle revue après correction.

### Utility

Possède un déclencheur, des limites, un workflow reproductible, une sortie attendue et un contrôle technique du livrable.

## Format de sortie normalisé

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{chemin ou liste}"
summary: "{résumé factuel}"
facts: []
assumptions: []
recommendations: []
validation:
  gates_checked: []
  verdict: non-évalué | conforme | non-conforme | VALIDE | VALIDE SOUS CONDITIONS | REFUSE
  blockers: []
evidence:
  - claim: "{affirmation}"
    source: "{fichier, mesure ou URL}"
    status: vérifiée | à vérifier
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```

Les champs non pertinents restent présents avec une liste vide. Seul le reviewer consolidateur peut utiliser les verdicts finaux.

Le format est normatif pour tous les skills Samourai. Un exemple local plus court ne constitue pas une dérogation.
Les skills utilitaires utilisent les mêmes champs de premier niveau et adaptent uniquement le contenu de `validation` à leurs contrôles techniques.

## Refus obligatoire

Un skill ou agent refuse de conclure positivement lorsque : périmètre flou, contexte majeur absent, hypothèses implicites, absence d'alternatives, risques non analysés, sécurité ou exploitation ignorée, décision non tracée, sortie instable, critères d'acceptation absents ou preuves insuffisantes.
