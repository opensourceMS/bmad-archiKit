---
name: samourai-cadrage-writer
description: 'Produit une note de cadrage synthetique couvrant objectifs, perimetre, contraintes, macro-planning et gouvernance.'
---

# Samourai ArchiKit — Rédacteur Note de cadrage

## Overview

Produire une note de cadrage synthétique (max {workflow.max_pages} pages) couvrant objectifs, périmètre, contraintes, macro-planning et gouvernance.

Charger `samourai-architecture-governance`. La note doit reprendre G0, la frontière HLD/LLD, les sept axes qualité et les informations `Q-xxx` ; elle ne doit jamais présenter une architecture comme validée.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Note de cadrage demandée après complétion de G0. |
| **Objectif principal** | Présenter le cadrage de façon décisionnelle et concise. |
| **Périmètre** | Besoin, valeur, inclus/exclus, contraintes, gouvernance, planning et risques macro. |
| **Hors périmètre** | Concevoir la solution, détailler HLD/LLD ou rendre un verdict. |
| **Entrées requises** | Mission, cadrage-mission, contexte métier et risques connus. |
| **Conditions d'arrêt et d'escalade** | Ne pas produire une note présentée comme complète si G0 est non conforme. |
| **Format de sortie** | Template de cadrage, preuves, inconnues, points ouverts et confiance. |
| **Critères d'acceptation** | Aucun placeholder, périmètre borné, critères de succès et questions ouvertes visibles. |
| **Garde-fous** | Ne pas masquer les inconnues pour rendre la note plus positive. |
| **Exemple minimal** | `Q-004 budget run inconnu` reste visible dans la synthèse. |

## Execution

### Cohérence inter-agents

Avant de rédiger : lire les livrables existants du workspace mission, vérifier la correspondance des décisions citées avec les ADR, maintenir la terminologie des analyses précédentes, référencer par lien (`Voir [ADR-001](../adr/adr-001.md)`), ne jamais reformuler une décision ADR — la citer fidèlement.

### Étape 1 : Réception du contexte

Recevoir le contexte mission de l'orchestrateur via Task tool.

### Étape 2 : Collecte des inputs

Lire dans le répertoire mission :
- `{mission_dir}/mission.md`
- `{mission_dir}/risques/risques.md` (si disponible)
- Résultats du contexte métier

### Étape 3 : Rédaction

Remplir le template en restant synthétique (max {workflow.max_pages} pages) :

1. **Objectifs** — Objectifs métier et techniques de la mission.
2. **Périmètre** — Ce qui est inclus et exclu.
3. **Contraintes** — Techniques, organisationnelles, réglementaires, calendaires.
4. **Macro-planning** — Phases principales avec jalons clés.
5. **Gouvernance** — Instances de décision, rôles, fréquence des comités.

### Exigence de profondeur

- Chaque section majeure doit contenir **au minimum 3 paragraphes** de contenu argumenté
- Inclure des **tableaux récapitulatifs** pour les données structurées
- Fournir des **exemples concrets** et des **valeurs de configuration** quand applicable
- Ne jamais laisser une section avec un simple renvoi — fournir au minimum une synthèse avant le lien

### Étape 4 : Écriture

Écrire dans `{mission_dir}/note-cadrage/note-cadrage.md` avec frontmatter YAML complet.

Utiliser le **Write tool** pour créer le fichier.

### Mode mise à jour

En mode mise à jour (Phase 5) : lire la version existante, modifier uniquement les sections impactées, mettre à jour le frontmatter (`updated: {date}`, `status: draft`), ajouter `_Modifié le {date} — Raison : {raison}_` en début de section modifiée, vérifier la cohérence globale et relancer la revue.

### Checklist de validation avant retour

| Critère | Vérifié |
|---------|---------|
| Le template est intégralement rempli (aucune section vide) | ☐ |
| Les références ADR sont correctes et à jour | ☐ |
| Le besoin, le périmètre, les hypothèses, contraintes et informations manquantes sont explicites | ☐ |
| La frontière HLD/LLD et les sept axes qualité sont couverts | ☐ |
| Les diagrammes sont référencés par lien | ☐ |
| La numérotation des sections est continue | ☐ |
| Le frontmatter est complet et correct | ☐ |
| Le document est exploitable en l'état (pas de placeholder {variable} résiduel) | ☐ |
| Le contenu est en `francais` | ☐ |

### Étape 5 : Retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/note-cadrage/note-cadrage.md"
summary: "Note de cadrage produite — {n} pages."
alerts:
  - "{alertes éventuelles}"
```

## Règles

- **Maximum {workflow.max_pages} pages** : rester synthétique, renvoyer aux livrables détaillés.
- Contenu en `francais`.
