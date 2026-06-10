---
title: "ADR-{NNN} — {titre de la décision}"
mission: "{mission}"
agent: "samourai-decision-writer"
date: "{date}"
status: "{proposé|accepté|déprécié|remplacé}"
domaine: "{domaine}"
supersedes: "{ADR-XXX ou N/A}"
---

# ADR-{NNN} : {titre de la décision}

## Statut

{proposé|accepté|déprécié|remplacé}

{Si remplacé, indiquer : Remplacé par ADR-{XXX}.}

---

## Contexte

### Contexte métier

{Décrire le besoin métier à l'origine de cette décision : quel problème utilisateur ou business doit être résolu.}

### Contexte technique

{Décrire les contraintes techniques, l'état actuel du système, et pourquoi une décision architecturale est nécessaire maintenant.}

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
|---------|-------|---------|---------|---------|
| {critère 1} | {1-5} | {score /5} | {score /5} | {score /5} |
| {critère 2} | {1-5} | {score /5} | {score /5} | {score /5} |
| {critère 3} | {1-5} | {score /5} | {score /5} | {score /5} |
| {critère 4} | {1-5} | {score /5} | {score /5} | {score /5} |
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

| Risque | Probabilité | Impact | Mitigation |
|--------|------------|--------|-----------|
| {risque 1} | {faible/moyen/élevé} | {faible/moyen/critique} | {action} |
| {risque 2} | {probabilité} | {impact} | {action} |

---

## Conformité

{Identifier les réglementations ou normes couvertes ou impactées par cette décision (RGPD, PCI-DSS, SOC2, etc.). Indiquer N/A si non applicable.}

---

## Références

- {Lien vers le DAT ou HLD associé}
- {ADR liées : ADR-{XXX}, ADR-{YYY}}
- {Documentation technique externe}
