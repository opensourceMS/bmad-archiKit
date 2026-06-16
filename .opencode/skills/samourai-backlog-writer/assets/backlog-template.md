---
title: "Backlog technique — {sujet}"
mission: "{mission}"
agent: "samourai-backlog-writer"
created: {date}
updated: {date}
status: draft
---

# Backlog technique

## 1. Vue d'ensemble

### 1.1 Sources et périmètre

- **Périmètre inclus :** {éléments}
- **Hors périmètre :** {éléments}
- **HLD/LLD sources :** {liens}
- **ADR sources :** {liens}
- **Risques sources :** {liens}

### 1.2 Hypothèses et informations manquantes

| ID | Type | Description / question | Impact backlog | Bloquante | Responsable | Échéance |
|---|---|---|---|---|---|---|
| H-001 | Hypothèse | {description} | {impact} | non | {rôle} | {date} |
| Q-001 | Information manquante | {question} | {impact} | oui/non | {rôle} | {date} |

## 2. Tâches

| ID | Tâche | Composant HLD/LLD | ADR / risque | Dépendances | Responsable | Priorité | Complexité | Critères d'acceptation | Preuve attendue | Statut |
|---|---|---|---|---|---|---|---|---|---|---|
| T-001 | {action} | {référence} | {ADR/R-xxx} | {T-xxx} | {rôle} | P1/P2/P3 | S/M/L | {résultat vérifiable} | {test/audit/livrable} | À faire |

## 3. Ordre d'exécution recommandé

## 4. Dépendances entre tâches

```mermaid
graph LR
    T1 --> T2
    T2 --> T3
```

## 5. Estimation macro

| Lot | Hypothèse d'estimation | Charge / complexité | Incertitude | Source |
|---|---|---|---|---|
| {lot} | {H-xxx ou fait} | {valeur} | faible/moyenne/forte | {source} |

## 6. Couverture des axes qualité

| Axe | Tâches associées | Critère de validation | Preuve | Couverture |
|---|---|---|---|---|
| Sécurité | {T-xxx} | {critère} | {preuve} | couvert/partiel/non couvert |
| Exploitation | {T-xxx} | {critère} | {preuve} | {statut} |
| Performance | {T-xxx} | {critère} | {preuve} | {statut} |
| Coût | {T-xxx} | {critère} | {preuve} | {statut} |
| Scalabilité | {T-xxx} | {critère} | {preuve} | {statut} |
| Résilience | {T-xxx} | {critère} | {preuve} | {statut} |
| Maintenabilité | {T-xxx} | {critère} | {preuve} | {statut} |

## 7. Risques, bloqueurs et points ouverts

| ID | Type | Description | Tâche liée | Action attendue | Bloquant |
|---|---|---|---|---|---|
| R-xxx/Q-xxx | risque/information | {description} | {T-xxx} | {action} | oui/non |

## 8. Niveau de confiance

- **Confiance :** faible / moyenne / élevée
- **Justification :** {qualité des sources, inconnues et dépendances}
