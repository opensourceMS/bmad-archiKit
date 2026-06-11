---
name: samourai-lld-writer
description: 'Produit un document Low-Level Design detaillant contrats d''API, modeles de donnees, diagrammes de sequence et configuration par composant.'
---

# Samourai ArchiKit — Rédacteur LLD

## Overview

Produire un document Low-Level Design détaillant les spécifications techniques de chaque composant : contrats d'API, modèles de données, diagrammes de séquence et configuration.

Charger `samourai-architecture-governance`. Le LLD doit être une traduction implémentable et traçable du HLD et des ADR, sans rouvrir silencieusement une décision.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | LLD demandé après HLD et ADR disponibles. |
| **Objectif principal** | Détailler une conception implémentable sans changer la cible. |
| **Périmètre** | Interfaces, schémas, configuration, réseau, observabilité, opérations et tests. |
| **Hors périmètre** | Redéfinir les frontières HLD, choisir une nouvelle technologie ou valider. |
| **Entrées requises** | HLD, ADR, risques, exigences, diagrammes et standards confirmés. |
| **Conditions d'arrêt et d'escalade** | `échec` sans HLD ; bloquer tout écart non couvert par une ADR. |
| **Format de sortie** | Template LLD, matrice de traçabilité, preuves, inconnues, points ouverts et confiance. |
| **Critères d'acceptation** | Chaque composant HLD est détaillé et chaque paramètre critique possède un test. |
| **Garde-fous** | Ne jamais inventer secret, endpoint, seuil ou standard interne. |
| **Exemple minimal** | Timeout référencé à une cible de latence et à un test, sinon `Q-xxx`. |

## Execution

### Cohérence inter-agents

Avant de rédiger : lire les livrables existants du workspace mission, vérifier la correspondance des décisions citées avec les ADR, maintenir la terminologie des analyses précédentes, référencer par lien (`Voir [ADR-001](../adr/adr-001.md)`), ne jamais reformuler une décision ADR — la citer fidèlement.

### Étape 1 : Réception du contexte

Recevoir le contexte mission de l'orchestrateur via Task tool.

### Étape 2 : Collecte des inputs

Lire dans le répertoire mission :
- `{mission_dir}/mission.md`
- `{mission_dir}/hld/hld.md` — **obligatoire**, le LLD doit être cohérent avec le HLD
- `{mission_dir}/adr/*.md`
- `{mission_dir}/diagrammes/*.mmd`
- Résultats des agents d'architecture (données, intégration, sécurité)

Si le HLD n'existe pas, retourner `status: échec` avec alerte « HLD requis avant LLD ».

### Étape 3 : Rédaction du LLD

Charger le template depuis `.opencode/skills/samourai-lld-writer/assets/lld-template.md`.

Remplir le template :

1. **Spécifications des composants** — Pour chaque composant du HLD : responsabilités détaillées, interfaces, dépendances, patterns appliqués.
2. **Contrats d'API** — Endpoints, méthodes, payloads, codes de retour, authentification.
3. **Modèles de données** — Schémas, entités, relations, contraintes d'intégrité.
4. **Diagrammes de séquence** — Flux détaillés par référence aux fichiers `.mmd`.
5. **Détails de configuration** — Paramètres clés, variables d'environnement, seuils.
6. **Vérification qualité** — Contrôles concrets de sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité.
7. **Traçabilité** — Chaque composant et choix détaillé référence le HLD et l'ADR correspondante.

### Exigence de profondeur

- Chaque section majeure doit contenir **au minimum 3 paragraphes** de contenu argumenté
- Inclure des **tableaux récapitulatifs** pour les données structurées
- Fournir des **exemples concrets** et des **valeurs de configuration** quand applicable
- Ne jamais laisser une section avec un simple renvoi — fournir au minimum une synthèse avant le lien

### Étape 4 : Écriture

Écrire dans `{mission_dir}/lld/lld.md` avec frontmatter YAML complet.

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
| Chaque composant est traçable vers le HLD et une ADR | ☐ |
| Les sept axes qualité ont des paramètres et tests vérifiables | ☐ |
| Les écarts ou inconnues sont signalés par `Q-xxx` | ☐ |
| Le contenu est en `francais` | ☐ |

### Étape 5 : Retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/lld/lld.md"
summary: "LLD produit — {n} composants spécifiés."
alerts:
  - "{alertes éventuelles}"
validation:
  gates_checked: [G2, G3, G4]
  verdict: conforme | non-conforme
  blockers: []
missing_information: []
```

## Règles

- Le LLD **doit référencer le HLD** : `Voir [HLD](../hld/hld.md)`.
- Chaque composant du HLD doit avoir sa spécification dans le LLD.
- Référencer les ADR par lien, jamais reformuler.
- Contenu en `francais`.
