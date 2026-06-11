---
title: "Revue {domaine} — {mission}"
mission: "{mission}"
agent: "{agent}"
created: "{date}"
updated: "{date}"
status: review
domain_verdict: "{CONFORME|CONFORME SOUS CONDITIONS|NON CONFORME|INDETERMINE}"
blockers: {nombre}
confidence: "{faible|moyen|élevé}"
---

# Revue {domaine} — {mission}

## 1. Résumé exécutif

{Conclusion factuelle, limites et principaux risques.}

## 2. Périmètre de revue

### Inclus

{Éléments examinés.}

### Exclus

{Éléments non examinés et justification.}

## 3. Faits, hypothèses et informations manquantes

### Faits

| ID | Fait | Source | Vérification |
|----|------|--------|--------------|
| F-001 | {fait} | {fichier §section/mesure} | {vérifiée/à vérifier} |

### Hypothèses

| ID | Hypothèse | Impact | Vérification attendue |
|----|-----------|--------|-----------------------|
| H-001 | {hypothèse} | {impact} | {preuve} |

### Informations manquantes

| ID | Question | Impact | Bloquante | Responsable | Échéance |
|----|----------|--------|-----------|-------------|----------|
| Q-001 | {question} | {impact} | {oui/non} | {rôle} | {date} |

## 4. Findings

| ID | Sévérité | Critère | Source | Constat | Impact | Correction / preuve attendue |
|----|----------|---------|--------|---------|--------|------------------------------|
| {DOM}-F-001 | {critique/majeure/mineure} | {critère} | {fichier §section} | {constat} | {impact} | {action/preuve} |

## 5. Couverture des risques

| Risque | Criticité | Statut | Preuve | Avis reviewer |
|--------|-----------|--------|--------|----------------|
| R-001 | {criticité} | {couvert/accepté/en cours/ouvert} | {source} | {OK/BLOQUANT} |

## 6. Critères d'acceptation

| Critère | Résultat | Preuve |
|---------|----------|--------|
| {critère} | {OK/KO/INDETERMINE} | {source} |

## 7. Points ouverts et niveau de confiance

- **Points ouverts :** {liste}
- **Niveau de confiance :** {faible/moyen/élevé}
- **Justification :** {qualité et couverture des preuves}
