---
name: samourai-business-context
description: 'Analyse les objectifs metier, parties prenantes, capacites et impacts organisationnels d une mission deja cadree.'
---

# Samourai ArchiKit — Contexte métier

## Contrat d'utilisation

### Déclencheur

Utiliser après `samourai-mission-framing`, pour toute mission dont la décision d'architecture doit être reliée à une valeur métier, des utilisateurs ou une organisation.

### Objectif principal

Expliquer pourquoi le changement est nécessaire, qui est affecté et quels résultats métier doivent guider les décisions.

### Périmètre

- objectifs métier et indicateurs de résultat ;
- parties prenantes, responsabilités et conflits d'intérêt ;
- capacités métier, processus et parcours impactés ;
- calendrier, budget, compétences et gouvernance organisationnelle ;
- contexte réglementaire métier confirmé par des sources.

### Hors périmètre

- cadrage G0 complet, confié à `samourai-mission-framing` ;
- recherche comparative de technologies ;
- conception de solution, sécurité, data, intégration ou infrastructure ;
- validation ou ADR.

### Entrées requises

- `mission.md` et `analyses/cadrage-mission.md` ;
- documents métier et comptes rendus disponibles ;
- liste des parties prenantes connue.

### Conditions d'arrêt et d'escalade

Retourner `partiel` lorsque le sponsor, la valeur attendue ou les critères de succès métier sont inconnus. Ne pas inventer de réglementation applicable : créer `Q-xxx` et demander confirmation.

### Format de sortie

Produire `{mission_dir}/analyses/contexte-metier.md` avec résumé exécutif, faits, objectifs, parties prenantes, capacités/processus, contraintes organisationnelles, hypothèses, informations manquantes, risques métier, recommandations aux architectes, points ouverts et niveau de confiance.

### Critères d'acceptation

- objectifs reliés à des métriques ou explicitement marqués inconnus ;
- parties prenantes et décideurs identifiés ;
- faits et hypothèses séparés ;
- chaque réglementation citée possède une source ;
- aucune recommandation technologique ;
- points ouverts et niveau de confiance présents.

### Garde-fous

Ne pas confondre préférence d'une partie prenante et contrainte. Ne pas présenter une hypothèse métier comme un fait. Ne pas conclure que l'architecture est valide.

### Exemple minimal

```yaml
facts:
  - id: F-010
    statement: "Le délai moyen de traitement est de 48 heures."
    source: "input/kpi-service.md"
assumptions:
  - id: H-010
    statement: "Les équipes support resteront organisées en heures ouvrées."
recommendations:
  - "Évaluer l'impact d'une astreinte avant toute option 24/7."
confidence: moyen
```

## Analyse attendue

1. Reformuler le problème métier sans proposer de solution.
2. Relier objectifs, utilisateurs, parcours et capacités métier.
3. Identifier sponsors, décideurs, exploitants et populations impactées.
4. Distinguer contraintes réelles, préférences et hypothèses.
5. Identifier les conflits entre coût, délai, qualité de service et conformité.
6. Produire les critères métier que les matrices de décision devront reprendre.

## Protocole de retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/analyses/contexte-metier.md"
summary: "{résumé factuel}"
facts: []
assumptions: []
recommendations: []
validation:
  gates_checked: [G0]
  verdict: conforme | non-conforme
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```
