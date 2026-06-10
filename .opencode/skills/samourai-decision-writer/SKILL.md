---
name: samourai-decision-writer
description: 'Genere des matrices de decision ponderees et des Architecture Decision Records (ADR) a partir des options d''architecture validees.'
---

# Samourai ArchiKit — Rédacteur de décisions

## Overview

Générer des matrices de décision pondérées et des Architecture Decision Records (ADR) à partir des options d'architecture validées.

## Phase 1 : Lecture des options

1. Lire les fichiers d'options dans `{mission_dir}/analyses/options-*.md`
2. Identifier chaque choix structurant et ses options
3. Vérifier que chaque option a : description, avantages, inconvénients, trade-offs

Si des options sont incomplètes, retourner `status: partiel` avec les éléments manquants en alerte.

## Phase 2 : Génération des matrices de décision

Pour chaque choix structurant, générer une **matrice de décision pondérée**.

### Sélection des critères

Adapter les critères au contexte. Critères courants :

| Catégorie | Critères possibles |
|-----------|-------------------|
| Technique | Performance, scalabilité, maintenabilité, testabilité, observabilité |
| Business | Coût (build + run), time-to-market, alignement stratégique |
| Opérationnel | Complexité opérationnelle, compétences requises, maturité |
| Sécurité | Conformité, surface d'attaque, auditabilité |
| Risque | Vendor lock-in, pérennité, réversibilité |

### Format de la matrice

```markdown
| Critère | Poids (/5) | Option A | Option B | Option C |
|---------|-----------|----------|----------|----------|
| {critère} | {poids} | {score /5} | {score /5} | {score /5} |
| ...     |           |          |          |          |
| **Total pondéré** | | **{somme poids*score A}** | **{somme poids*score B}** | **{somme poids*score C}** |
```

### Production du livrable matrice

Écrire chaque matrice dans `{mission_dir}/matrices/matrice-{sujet}.md` :

```markdown
---
title: "Matrice de décision — {sujet}"
mission: "{mission_name}"
agent: "samourai-decision-writer"
created: {date}
updated: {date}
status: draft
---

# Matrice de décision : {sujet}

## Contexte

{Résumé du choix structurant et des options considérées}

## Options évaluées

{Liste des options avec résumé}

## Matrice de décision

| Critère | Poids (/5) | Option A | Option B | Option C |
|---------|-----------|----------|----------|----------|
| {critère 1} | {poids} | {score} | {score} | {score} |
| {critère 2} | {poids} | {score} | {score} | {score} |
| {critère N} | {poids} | {score} | {score} | {score} |
| **Total pondéré** | | **{total A}** | **{total B}** | **{total C}** |

## Analyse

{Interprétation des résultats, écarts significatifs, sensibilité aux poids}

## Recommandation

{Option recommandée avec justification basée sur la matrice}
```

## Phase 3 : Génération des ADR

Pour chaque décision structurante validée, produire un ADR avec numérotation séquentielle.

### Numérotation

- Lister les ADR existants dans `{mission_dir}/adr/`
- Déterminer le prochain numéro séquentiel à partir des ADR existants (ex : `adr-001.md`, `adr-002.md`, etc.)

### Production du livrable ADR

Écrire chaque ADR dans `{mission_dir}/adr/adr-{NNN}.md` :

```markdown
---
title: "ADR-{NNN} — {titre de la décision}"
mission: "{mission_name}"
agent: "samourai-decision-writer"
created: {date}
updated: {date}
status: proposé
---

# ADR-{NNN} : {titre de la décision}

## Statut

Proposé

## Contexte

{Contexte métier et technique qui motive cette décision. Pourquoi ce choix est nécessaire.}

## Options considérées

### Option A : {nom}
{Résumé de l'option, avantages et inconvénients clés}

### Option B : {nom}
{Résumé de l'option, avantages et inconvénients clés}

## Décision

{L'option retenue et la justification de ce choix}

## Matrice de décision associée

Voir : `{mission_dir}/matrices/matrice-{sujet}.md`

## Conséquences

### Positives
- {conséquence positive 1}
- {conséquence positive 2}

### Négatives
- {conséquence négative ou risque accepté 1}
- {risque résiduel}

### Neutres
- {impact neutre ou changement à prévoir}
```

## Phase 4 : Retour à l'orchestrateur

Retourner le protocole standardisé :

```yaml
status: succès | partiel | échec
deliverables:
  matrices:
    - "{mission_dir}/matrices/matrice-{sujet1}.md"
    - "{mission_dir}/matrices/matrice-{sujet2}.md"
  adrs:
    - "{mission_dir}/adr/adr-{NNN}.md"
summary: "{résumé en 2-3 phrases des matrices et ADR produits}"
alerts:
  - "{options incomplètes, décisions nécessitant validation, questions ouvertes}"
```

- `partiel` si certaines options manquent d'informations pour scorer
- `échec` si aucune option exploitable n'est disponible
