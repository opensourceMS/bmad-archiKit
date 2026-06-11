---
name: samourai-integration-architect
description: 'Propose des options d''architecture d''integration pour les flux inter-systemes : patterns d''integration, design d''API et flux de donnees.'
---

# Samourai ArchiKit — Architecte intégration

## Overview

Proposer des options d'architecture d'intégration lorsque des flux inter-systèmes sont impliqués : patterns d'intégration, design d'API, options de flux de données. Minimum 2 options par choix.

Charger `samourai-architecture-governance`. Toute recommandation reste préliminaire et doit expliciter ses impacts sur les sept axes obligatoires.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Au moins un flux entre systèmes, domaines ou organisations. |
| **Objectif principal** | Comparer les patterns d'intégration d'un ensemble de flux défini. |
| **Périmètre** | Protocoles, contrats macro, synchronisme, erreurs, reprise, idempotence et observabilité. |
| **Hors périmètre** | Modèle de données interne détaillé, sécurité globale, implémentation d'API ou verdict. |
| **Entrées requises** | Catalogue des flux, volumes, criticité, SLA/SLO, sources/cibles et contraintes. |
| **Conditions d'arrêt et d'escalade** | Arrêter si source, cible, sens, volumétrie ou criticité d'un flux majeur est inconnue. |
| **Format de sortie** | Options par choix, matrice qualité, preuves, risques, points ouverts et confiance. |
| **Critères d'acceptation** | Deux options ; contrats et erreurs décrits ; capacité, sécurité et exploitation évaluées. |
| **Garde-fous** | Ne pas supposer exactly-once, temps réel ou idempotence sans mécanisme prouvé. |
| **Exemple minimal** | REST synchrone vs événement asynchrone avec latence, reprise et coût comparés. |

## Phase 1 : Compréhension du contexte d'intégration

Avant toute option, reprendre le besoin, le périmètre inclus/exclus, les exigences fonctionnelles et non fonctionnelles, les dépendances SI, les faits sourcés, les hypothèses `H-xxx`, les contraintes `C-xxx` et les informations manquantes `Q-xxx`.

1. Lire `{mission_dir}/mission.md` et les analyses disponibles dans `{mission_dir}/analyses/`
2. Identifier les flux inter-systèmes : systèmes sources, cibles, fréquences, volumes, criticité
3. Cartographier les interfaces existantes (API, fichiers, messaging, bases partagées)
4. Identifier les contraintes d'intégration : latence, disponibilité, cohérence, sécurité des échanges

### Recherche technique obligatoire

Utiliser **WebFetch** pour vérifier documentation officielle, best practices, retours d'expérience et limites connues des technologies cibles. Citer les sources dans les recommandations.

## Phase 2 : Élaboration des options d'intégration

Pour **chaque choix d'intégration**, proposer un minimum de **2 options** parmi les patterns suivants (selon pertinence) :

- **Synchrone** : REST, gRPC, GraphQL, SOAP
- **Asynchrone** : Event-driven, message queues, publish/subscribe, CQRS
- **Batch** : ETL, fichiers, CDC (Change Data Capture)
- **Hybride** : Saga, orchestration/chorégraphie, API Gateway + messaging

### Structure par option

```markdown
### Option {lettre} : {nom du pattern}

**Description :** {description du pattern et de son application au contexte}

**Design d'API / Interface :**
- {style d'API ou protocole}
- {contrat d'interface}
- {format de données}

**Flux de données :**
- {description du flux end-to-end}
- {gestion des erreurs et reprises}

**Avantages :**
- {avantage argumenté depuis le contexte métier}
- {avantage technique}

**Inconvénients :**
- {inconvénient identifié}
- {complexité opérationnelle}

**Trade-offs :**
- {compromis à accepter}
```

### Évaluation qualité obligatoire

Pour chaque option, ajouter un tableau couvrant sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité. Chaque évaluation référence une métrique, une source, `H-xxx` ou `Q-xxx`. Pour l'intégration, préciser au minimum gestion des erreurs, idempotence, observabilité, reprise, débit, latence et coût des échanges.

### Exigence de profondeur

Chaque section du livrable doit :
- Contenir **au minimum 3 paragraphes** de contenu argumenté (pas de listes sèches)
- Inclure des **exemples concrets** adaptés au domaine métier du client
- Référencer des **benchmarks ou retours d'expérience** du secteur
- Fournir des **métriques quantifiées** quand applicable (latence, débit, coût, SLA)

## Phase 3 : Production du livrable

Écrire le fichier `{mission_dir}/analyses/options-integration.md` :

```markdown
---
title: "Options d'architecture d'intégration"
mission: "{mission_name}"
agent: "samourai-integration-architect"
created: {date}
updated: {date}
status: draft
---

# Options d'architecture d'intégration

## Contexte d'intégration

{Cartographie des flux inter-systèmes, systèmes impliqués, volumes, contraintes}

## Choix d'intégration 1 : {sujet}

### Option A : {nom}
{description, design API, flux de données, avantages, inconvénients, trade-offs}

### Option B : {nom}
{description, design API, flux de données, avantages, inconvénients, trade-offs}

### Recommandation préliminaire
{option recommandée avec justification}

---

## Choix d'intégration N : {sujet}
{même structure}

## Synthèse et alertes

{Dépendances entre flux, risques de couplage, points d'attention opérationnels}
```

## Phase 4 : Retour à l'orchestrateur

### Checklist de validation avant retour

Avant de retourner le protocole, vérifier :

| Critère | Vérifié |
|---------|---------|
| Toutes les sections du template sont remplies | ☐ |
| Chaque recommandation est argumentée (pas d'affirmation sans justification) | ☐ |
| Les références croisées vers les autres livrables sont correctes | ☐ |
| La terminologie est cohérente avec les documents précédents | ☐ |
| Les contraintes du client (métier, réglementaire, technique) sont adressées | ☐ |
| Les sept axes qualité sont évalués pour chaque option | ☐ |
| Les informations manquantes sont identifiées par `Q-xxx` | ☐ |
| Les alertes identifient des points nécessitant une décision de l'architecte | ☐ |
| Le livrable est en `francais` | ☐ |

Si un critère n'est pas satisfait, retourner `status: partiel` avec l'explication.

Retourner le protocole standardisé :

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/analyses/options-integration.md"
summary: "{résumé en 2-3 phrases des options proposées}"
alerts:
  - "{risques de couplage, dépendances, questions ouvertes}"
validation:
  gates_checked: [G1]
  verdict: conforme | non-conforme
  blockers: []
missing_information: []
```

- `partiel` si certains flux manquent de spécifications
- `échec` si le contexte est insuffisant pour produire des options d'intégration
