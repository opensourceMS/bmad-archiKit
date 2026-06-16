---
title: "ADR-{NNN} — {titre de la décision}"
mission: "{mission}"
agent: "samourai-decision-writer"
created: "{date}"
updated: "{date}"
status: draft
decision_status: proposé
domaine: "{domaine}"
supersedes: "{ADR-XXX ou N/A}"
---

# ADR-{NNN} : {titre de la décision}

## Statut

Proposé

{Si remplacé, indiquer : Remplacé par ADR-{XXX}.}

---

## Contexte

### Contexte métier

{Décrire le besoin métier à l'origine de cette décision : quel problème utilisateur ou business doit être résolu.}

### Contexte technique

{Décrire les contraintes techniques, l'état actuel du système, et pourquoi une décision architecturale est nécessaire maintenant.}

## Drivers de décision

| Driver | Priorité | Critère de succès | Source |
|--------|----------|-------------------|--------|
| {driver} | {haute/moyenne/faible} | {mesure} | {mission/H-xxx/C-xxx} |

## Hypothèses et contraintes

| ID | Type | Description | Impact sur la décision | Statut |
|----|------|-------------|------------------------|--------|
| H-001 | Hypothèse | {description} | {impact} | {confirmée/à confirmer} |
| C-001 | Contrainte | {description} | {impact} | {active/levée} |
| Q-001 | Information manquante | {question} | {impact} | {bloquante/non bloquante} |

---

## Options considérées

### Option A : {nom}

{Description de l'option.}

- **Avantages** : {avantage 1}, {avantage 2}
- **Inconvénients** : {inconvénient 1}, {inconvénient 2}
- **Trade-offs** : {compromis clé}

### Option B : {nom}

{Description de l'option.}

- **Avantages** : {avantage 1}, {avantage 2}
- **Inconvénients** : {inconvénient 1}, {inconvénient 2}
- **Trade-offs** : {compromis clé}

### Option C : {nom}

{Description de l'option.}

- **Avantages** : {avantage 1}, {avantage 2}
- **Inconvénients** : {inconvénient 1}, {inconvénient 2}
- **Trade-offs** : {compromis clé}

---

## Matrice de décision

| Critère | Poids | Option A | Option B | Option C |
|---------|-------|----------|----------|----------|
| Sécurité | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Exploitation | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Performance | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Coût | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Scalabilité | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Résilience | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| Maintenabilité | {1-5} | {score /5 + justification} | {score /5 + justification} | {score /5 + justification} |
| **Total pondéré** | | **{total}** | **{total}** | **{total}** |

---

## Décision

**Option retenue : {Option X — nom}**

{Justification argumentée du choix : pourquoi cette option est la meilleure au regard des critères évalués, du contexte métier et des contraintes techniques.}

---

## Conséquences

### Positives

- {conséquence positive 1}
- {conséquence positive 2}

### Négatives

- {conséquence négative ou risque accepté 1}
- {risque résiduel}

### Neutres

- {impact neutre ou changement à prévoir}

---

## Risques associés

| ID | Risque | Criticité | Mitigation | Statut de couverture | Responsable | Échéance | Preuve |
|----|--------|-----------|------------|----------------------|-------------|----------|--------|
| R-001 | {risque} | {criticité} | {action} | {couvert/accepté/en cours/ouvert} | {rôle} | {date} | {preuve} |

## Évaluation des attributs qualité

| Axe | Impact de la décision | Mesure / preuve | Risque résiduel |
|-----|-----------------------|-----------------|-----------------|
| Sécurité | {impact} | {preuve} | {risque} |
| Exploitation | {impact} | {preuve} | {risque} |
| Performance | {impact} | {preuve} | {risque} |
| Coût | {impact} | {preuve} | {risque} |
| Scalabilité | {impact} | {preuve} | {risque} |
| Résilience | {impact} | {preuve} | {risque} |
| Maintenabilité | {impact} | {preuve} | {risque} |

## Conditions de validation

| Condition | Type | Responsable | Échéance | Preuve attendue | Bloquante |
|-----------|------|-------------|----------|-----------------|-----------|
| {condition} | {test/mitigation/information/approbation} | {rôle} | {date} | {preuve} | {oui/non} |

## Réversibilité

{Décrire les déclencheurs de remise en cause, la stratégie de rollback ou migration, les dépendances de sortie et le coût estimé.}

---

## Conformité

{Identifier les réglementations ou normes couvertes ou impactées par cette décision (RGPD, PCI-DSS, SOC2, etc.). Indiquer N/A si non applicable.}

---

## Références

- {Lien vers le DAT ou HLD associé}
- {ADR liées : ADR-{XXX}, ADR-{YYY}}
- {Documentation technique externe}
