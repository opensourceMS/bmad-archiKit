---
name: samourai-hld-writer
description: 'Produit un document High-Level Design presentant la vue macro de l''architecture : composants majeurs, flux principaux et stack technologique.'
---

# Samourai ArchiKit — Rédacteur HLD

## Overview

Produire un document High-Level Design présentant la vue macro de l'architecture : composants majeurs, flux principaux et stack technologique, sans détail d'implémentation.

Charger `samourai-architecture-governance`. Le HLD doit rendre visibles G0-G3, les sept axes qualité et les informations manquantes. Il ne peut pas déclarer l'architecture validée.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | HLD demandé après stabilisation des options et ADR proposées. |
| **Objectif principal** | Décrire la vue macro et les stratégies qualité. |
| **Périmètre** | Frontières, composants majeurs, flux, topologie, NFR, risques et ADR. |
| **Hors périmètre** | Payloads détaillés, paramètres, scripts, procédures et schémas physiques LLD. |
| **Entrées requises** | Cadrage, analyses, ADR, risques et diagrammes macro. |
| **Conditions d'arrêt et d'escalade** | Refuser si choix structurant sans ADR ou frontière HLD/LLD floue. |
| **Format de sortie** | Template HLD, protocole normalisé, preuves, points ouverts et confiance. |
| **Critères d'acceptation** | Vue macro complète, traçabilité ADR, sept axes et limites explicites. |
| **Garde-fous** | Ne jamais introduire de détail d'implémentation non décidé. |
| **Exemple minimal** | Composant et responsabilité, sans configuration Kubernetes ni payload JSON. |

## Execution

### Cohérence inter-agents

Avant de rédiger : lire les livrables existants du workspace mission, vérifier la correspondance des décisions citées avec les ADR, maintenir la terminologie des analyses précédentes, référencer par lien (`Voir [ADR-001](../adr/adr-001.md)`), ne jamais reformuler une décision ADR — la citer fidèlement.

### Étape 1 : Réception du contexte

Recevoir le contexte mission de l'orchestrateur via Task tool.

### Étape 2 : Collecte des inputs

Lire dans le répertoire mission :
- `{mission_dir}/mission.md`
- Résultats des agents d'architecture
- `{mission_dir}/adr/*.md` — pour les choix technologiques
- `{mission_dir}/risques/risques.md` — pour la couverture des risques
- `{mission_dir}/diagrammes/*.mmd`

### Étape 3 : Rédaction du HLD

Charger le template depuis `.opencode/skills/samourai-hld-writer/assets/hld-template.md`.

Remplir le template avec une vue macro uniquement :

1. **Contexte** — Pourquoi cette architecture, quel problème résout-elle.
2. **Vue d'ensemble de l'architecture** — Description textuelle + référence au diagramme C4 contexte.
3. **Composants majeurs** — Nom, responsabilité, interactions. Pas de détails techniques internes.
4. **Flux principaux** — Scénarios clés avec diagrammes de séquence par référence.
5. **Stack technologique** — Technologies retenues avec référence aux ADR correspondants.
6. **Vue de déploiement** — Topologie macro, zones, disponibilité.
7. **Attributs qualité** — Stratégies et cibles pour sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité.
8. **Limites** — Détails explicitement réservés au LLD et informations `Q-xxx` restant à confirmer.

### Exigence de profondeur

- Chaque section majeure doit contenir **au minimum 3 paragraphes** de contenu argumenté
- Inclure des **tableaux récapitulatifs** pour les données structurées
- Fournir des **exemples concrets** et des **objectifs mesurables macro** quand applicables, sans paramètre de configuration LLD
- Ne jamais laisser une section avec un simple renvoi — fournir au minimum une synthèse avant le lien

### Étape 4 : Écriture

Écrire dans `{mission_dir}/hld/hld.md` avec frontmatter YAML complet.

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
| Les sept axes qualité ont une cible, une stratégie et une preuve attendue | ☐ |
| La frontière HLD/LLD et les informations manquantes sont explicites | ☐ |
| Aucun risque majeur non couvert n'est masqué | ☐ |
| Le contenu est en `francais` | ☐ |

### Étape 5 : Retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/hld/hld.md"
summary: "HLD produit — vue macro en {n} sections."
alerts:
  - "{alertes éventuelles}"
validation:
  gates_checked: [G0, G2, G3]
  verdict: conforme | non-conforme
  blockers: []
missing_information: []
```

## Règles

- **Aucun détail d'implémentation** : pas de code, pas de configuration, pas de schéma de données détaillé.
- Référencer les ADR par lien, jamais reformuler.
- Diagrammes par référence uniquement.
- Contenu en `francais`.
