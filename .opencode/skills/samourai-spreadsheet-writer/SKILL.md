---
name: samourai-spreadsheet-writer
description: 'Produit un classeur XLSX d architecture traçable avec formules et contrôles vérifiables.'
---

# Samourai ArchiKit — Rédacteur de classeur

Charger `samourai-architecture-governance`, puis ce skill, puis le skill utilitaire `spreadsheets`.

## Contrat d'utilisation

| Champ | Règle |
|---|---|
| **Déclencheur** | Matrice, modèle de coûts, inventaire, backlog ou tableau de suivi demandé en XLSX. |
| **Objectif principal** | Transformer des données et décisions existantes en classeur calculable et contrôlé. |
| **Périmètre** | Feuilles, tables, formules, validations, graphiques, sources, contrôles et export XLSX. |
| **Hors périmètre** | Inventer des valeurs, définir une pondération métier ou prendre une décision d'architecture. |
| **Entrées requises** | Dataset ou livrables sources, unités, règles de calcul, audience et structure attendue. |
| **Conditions d'arrêt et d'escalade** | `bloqué` si une donnée, unité, formule ou règle métier indispensable manque. |
| **Format de sortie** | XLSX, dictionnaire des feuilles, règles de calcul, preuves, inconnues et confiance. |
| **Critères d'acceptation** | Sources tracées, formules sans erreur, unités explicites, plages clés inspectées et rendu lisible. |
| **Garde-fous** | Une cellule vide ou `INCONNU` remplace toute valeur non sourcée ; aucun score silencieux. |
| **Exemple minimal** | Matrice ADR XLSX reprenant exactement poids, scores et justifications approuvés. |

## Structure minimale

Le classeur contient selon le besoin :

- `README` : objectif, périmètre, sources, hypothèses, informations manquantes et mode d'emploi ;
- feuilles de données sources non altérées ou clairement identifiées ;
- feuilles de calcul avec formules visibles et unités ;
- feuille de synthèse avec statut de validation et risques ;
- dictionnaire des champs et règles de calcul.

Les sept axes qualité sont présents lorsqu'il s'agit d'une matrice ou d'un modèle de décision d'architecture.

## Exécution

1. Vérifier sources, unités, règles et statut des décisions.
2. Produire un plan des feuilles et des calculs.
3. Charger `spreadsheets` et respecter son API et son workflow de vérification.
4. Inspecter les plages clés et scanner les erreurs de formules.
5. Rendre les feuilles importantes, inspecter puis corriger.

## Protocole de retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/tableurs/{nom}.xlsx"
summary: "{objectif, feuilles et contrôles}"
facts: []
assumptions: []
recommendations: []
validation:
  source_traceability: conforme | non-conforme
  formula_scan: réussi | échec | indisponible
  key_ranges: vérifiées | échec | indisponibles
  visual_inspection: réussie | échec | indisponible
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```
