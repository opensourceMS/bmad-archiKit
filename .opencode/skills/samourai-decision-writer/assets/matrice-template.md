---
title: "Matrice de décision — {sujet}"
mission: "{mission_name}"
agent: "samourai-decision-writer"
created: "{date}"
updated: "{date}"
status: draft
---

# Matrice de décision : {sujet}

## Contexte

{Résumé du choix structurant et des options considérées}

### Faits, hypothèses et informations manquantes

| ID | Type | Élément | Impact sur la décision | Statut / preuve |
|---|---|---|---|---|
| F-001 | Fait | {fait} | {impact} | {source} |
| H-001 | Hypothèse | {hypothèse} | {impact si fausse} | {à confirmer/confirmée} |
| Q-001 | Information manquante | {question} | {impact} | {bloquante/non bloquante} |

## Options évaluées

- **Option A** : {nom} — {résumé}
- **Option B** : {nom} — {résumé}

## Matrice de décision

| Critère | Poids (/5) | Option A (/5) | Justification A | Option B (/5) | Justification B |
|---------|------------|---------------|-----------------|---------------|-----------------|
| Sécurité | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Exploitation | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Performance | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Coût (build + migration + run) | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Scalabilité | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Résilience | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Maintenabilité | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Time-to-market | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| Compétences équipe | {1-5} | {1-5} | {preuve/H-xxx} | {1-5} | {preuve/H-xxx} |
| **Total pondéré** | | **{total A}** | | **{total B}** | |

## Analyse

{Interprétation des résultats, écarts significatifs, sensibilité aux poids}

## Recommandation

{Option recommandée avec justification basée sur la matrice}

## Sensibilité et limites

{Variation des poids testée, hypothèses de scoring, informations Q-xxx et conséquences possibles sur le classement.}

## Risques et conditions

| ID | Risque / condition | Criticité | Statut de couverture | Impact sur la décision |
|----|---------------------|-----------|----------------------|------------------------|
| R-001 | {risque} | {criticité} | {couvert/accepté/en cours/ouvert} | {bloquant/non bloquant} |

## Points ouverts et niveau de confiance

- **Points ouverts :** {Q-xxx, conditions et preuves manquantes}
- **Confiance :** faible / moyenne / élevée
- **Justification :** {sensibilité des scores et qualité des preuves}
