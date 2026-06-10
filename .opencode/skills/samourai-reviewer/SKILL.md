---
name: samourai-reviewer
description: 'Verifie la coherence inter-sections et la completude des livrables d''une mission d''architecture.'
---

# Samourai ArchiKit — Revue de cohérence et complétude

## Overview

Vérifier la cohérence inter-sections et la complétude de l'ensemble des livrables d'une mission d'architecture. Détecter les contradictions, les sections manquantes et les référencements croisés incomplets.

## Execution

### Étape 1 : Inventaire des livrables

Scanner le workspace de la mission pour lister tous les fichiers existants dans :
- `dat/`, `hld/`, `lld/`, `adr/`, `note-cadrage/`, `risques/`, `matrices/`, `diagrammes/`, `backlog/`, `plan-transformation/`

### Étape 2 : Revue de cohérence inter-sections (FR-24)

Pour chaque paire de livrables, détecter les incohérences :

1. **Composants** : vérifier que tout composant mentionné dans le DAT/HLD apparaît dans les diagrammes et inversement.
2. **Flux** : vérifier que les flux décrits dans les livrables texte correspondent aux diagrammes de séquence et de flux.
3. **Décisions** : vérifier que les ADR sont cohérents avec les choix techniques décrits dans le DAT/HLD.
4. **Risques** : vérifier que les risques identifiés sont adressés dans les décisions ou les livrables.
5. **Matrices** : vérifier que les matrices de traçabilité référencent correctement les exigences et les composants.

Chaque incohérence est reportée avec :
- La source (fichier + section)
- La cible (fichier + section)
- La description de l'incohérence
- La sévérité : `critique` | `majeure` | `mineure`

### Étape 3 : Revue de complétude (FR-25)

1. **Sections requises** : vérifier que toutes les sections attendues d'un livrable sont remplies (pas de sections vides ou avec uniquement des placeholders).
2. **Référencements croisés** : valider les liens entre :
   - ADR ↔ matrice de traçabilité
   - Matrice ↔ DAT/HLD sections
   - DAT/HLD ↔ diagrammes
   - Risques ↔ ADR (mitigations)
3. **Distinguer** :
   - **Critique** : section obligatoire manquante ou référence croisée cassée
   - **Suggestion** : amélioration possible mais non bloquante

### Étape 4 : Génération du rapport

Créer le répertoire `{mission_dir}/revue/` si absent.

Écrire le rapport dans `{mission_dir}/revue/rapport-revue.md` :

```yaml
---
title: "Rapport de revue — {nom mission}"
mission: "{mission}"
agent: "samourai-reviewer"
created: {date}
updated: {date}
status: draft
---
```

```markdown
# Rapport de revue — {nom mission}

## Résumé

- **Livrables analysés** : {n}
- **Incohérences détectées** : {n} (critiques : {n}, majeures : {n}, mineures : {n})
- **Sections manquantes** : {n} (critiques : {n})
- **Référencements croisés vérifiés** : {n} ({n} OK, {n} KO)

## Incohérences détectées

| # | Sévérité | Source | Cible | Description |
|---|----------|--------|-------|-------------|
| 1 | critique | dat/dat.md §3 | diagrammes/c4-contexte.mmd | Composant X présent dans DAT mais absent du diagramme |

## Sections manquantes

| Livrable | Section | Criticité |
|----------|---------|-----------|
| hld/hld.md | §4 Sécurité | critique |

## Référencements croisés

| Source | Référence attendue | Statut |
|--------|--------------------|--------|
| adr/adr-001.md | matrices/tracabilite.md ligne 3 | OK |
| dat/dat.md §5 | diagrammes/sequence-auth.mmd | KO — diagramme absent |

## Suggestions d'amélioration

- {suggestion libre basée sur l'analyse}
```

### Étape 5 : Retour

```yaml
status: succès | partiel | échec
deliverable: "{mission_dir}/revue/rapport-revue.md"
summary: "Revue terminée : {n} incohérences, {n} sections manquantes, {n} suggestions."
alerts:
  - "{alertes critiques à remonter à l'architecte}"
```

## Règles

- Ne jamais modifier les livrables existants — le reviewer est en lecture seule.
- Toujours référencer fichier + section précise dans les findings.
- Sévérité `critique` réservée aux contradictions directes et sections obligatoires manquantes.
- Le rapport est en francais.
