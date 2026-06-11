---
name: samourai-transformation-writer
description: 'Produit un plan de transformation structure en phases avec jalons, dependances et criteres de passage pour les projets de migration ou d''evolution.'
---

# Samourai ArchiKit — Rédacteur Plan de transformation

Charger `samourai-architecture-governance`. Le séquencement doit placer les conditions ADR, preuves qualité et mitigations des risques majeurs avant les vagues qui en dépendent.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Migration, modernisation ou évolution nécessitant plusieurs vagues. |
| **Objectif principal** | Séquencer la transformation selon dépendances, risques et preuves. |
| **Périmètre** | Vagues, jalons, prérequis, coexistence, rollback, critères de passage et gouvernance. |
| **Hors périmètre** | Choisir l'architecture cible ou inventer charges et délais. |
| **Entrées requises** | Cible, existant, ADR, risques, backlog, dépendances et capacités. |
| **Conditions d'arrêt et d'escalade** | Refuser un jalon de passage sans preuve ou une vague dépendant d'un risque majeur ouvert. |
| **Format de sortie** | Plan stable, hypothèses, inconnues, preuves, points ouverts et confiance. |
| **Critères d'acceptation** | Chaque vague a entrée/sortie, rollback, propriétaire et critères mesurables. |
| **Garde-fous** | Ne pas présenter une date hypothétique comme engagement. |
| **Exemple minimal** | Vague pilote avant généralisation, avec seuils et retour arrière explicites. |

## Overview

Produire un plan de transformation pour les projets de migration ou d'évolution, structuré en phases avec jalons, dépendances et critères de passage.

## Execution

### Cohérence inter-agents

Avant de rédiger : lire les livrables existants du workspace mission, vérifier la correspondance des décisions citées avec les ADR, maintenir la terminologie des analyses précédentes, référencer par lien (`Voir [ADR-001](../adr/adr-001.md)`), ne jamais reformuler une décision ADR — la citer fidèlement.

### Étape 1 : Réception du contexte

Recevoir le contexte mission de l'orchestrateur via Task tool.

### Étape 1b : Vérification de pertinence

Analyser le contexte mission pour déterminer s'il s'agit d'un projet de migration ou d'évolution. Si le contexte ne correspond pas (ex : projet greenfield sans existant), retourner :

```yaml
status: partiel
deliverable: ""
summary: "Le contexte mission ne justifie pas un plan de transformation (pas de migration ni d'évolution d'existant)."
alerts:
  - "Livrable non pertinent pour ce type de projet."
```

### Étape 2 : Collecte des inputs

Lire dans le répertoire mission :
- `{mission_dir}/mission.md`
- `{mission_dir}/dat/dat.md` ou `{mission_dir}/hld/hld.md`
- `{mission_dir}/risques/risques.md`
- Analyse de l'existant (si disponible)

### Étape 3 : Rédaction du plan

1. **Contexte de la transformation** — Situation actuelle, cible, écart à combler.
2. **Phases** — Pour chaque phase :
   - Objectif
   - Durée estimée
   - Critères de passage vers la phase suivante
   - Livrables attendus
3. **Jalons** — Points de contrôle avec dates cibles et critères de validation.
4. **Dépendances** — Entre phases et avec des facteurs externes.
5. **Critères de passage entre phases** — Conditions nécessaires pour passer à la phase suivante.
6. **Risques spécifiques** — Référence au document risques pour les risques liés à la transformation.

### Exigence de profondeur

- Chaque section majeure doit contenir **au minimum 3 paragraphes** de contenu argumenté
- Inclure des **tableaux récapitulatifs** pour les données structurées
- Fournir des **exemples concrets** et des **valeurs de configuration** quand applicable
- Ne jamais laisser une section avec un simple renvoi — fournir au minimum une synthèse avant le lien

### Étape 4 : Écriture

Écrire dans `{mission_dir}/plan-transformation/plan.md` avec frontmatter YAML complet.

Utiliser le **Write tool** pour créer le fichier.

### Mode mise à jour

En mode mise à jour (Phase 5) : lire la version existante, modifier uniquement les sections impactées, mettre à jour le frontmatter (`updated: {date}`, `status: draft`), ajouter `_Modifié le {date} — Raison : {raison}_` en début de section modifiée, vérifier la cohérence globale et relancer la revue.

### Checklist de validation avant retour

| Critère | Vérifié |
|---------|---------|
| Le template est intégralement rempli (aucune section vide) | ☐ |
| Les références ADR sont correctes et à jour | ☐ |
| Les diagrammes sont référencés par lien | ☐ |
| La numérotation des sections est continue | ☐ |
| Le frontmatter est complet et correct | ☐ |
| Le document est exploitable en l'état (pas de placeholder {variable} résiduel) | ☐ |
| Le contenu est en `francais` | ☐ |

### Étape 5 : Retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/plan-transformation/plan.md"
summary: "Plan de transformation produit — {n} phases, {m} jalons."
alerts:
  - "{alertes éventuelles}"
```

## Règles

- Signaler si le livrable n'est pas pertinent pour le contexte.
- Chaque phase doit avoir des critères de passage clairs.
- Référencer le document risques, ne pas dupliquer.
- Contenu en `francais`.
