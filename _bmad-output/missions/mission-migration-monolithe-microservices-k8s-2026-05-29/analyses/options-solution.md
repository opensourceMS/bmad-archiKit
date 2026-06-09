---
title: "Options de solution - Architecture cible microservices"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-solution-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options de Solution — Migration Monolithe Bancaire → Microservices K8s

## Synthèse exécutive

Ce document présente les choix structurants d'architecture pour la migration du monolithe Java Spring Boot bancaire vers une architecture microservices sur Kubernetes. Pour chaque choix, un minimum de 2 options est évalué avec une matrice de décision pondérée, une recommandation argumentée et les risques résiduels.

**Contraintes cardinales** rappelées :
- Zero downtime (SLA 99,99%)
- Legacy fort (500K-1.5M LOC, ~500 tables, ~200 procédures stockées, couplage circulaire)
- Conformité PCI-DSS v4, DORA, RGPD
- 9 bounded contexts identifiés
- Stack cible : Spring Boot 3.x / Java 21 / Kafka / Kubernetes

---

## 1. Stratégie de migration

### 1.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Big Bang** | Réécriture complète en microservices, bascule unique monolithe → cible |
| B | **Strangler Fig** | Extraction progressive service par service derrière un API Gateway, cohabitation monolithe/microservices pendant 18-24 mois |
| C | **Branch by Abstraction** | Introduction de couches d'abstraction dans le monolithe pour chaque domaine, puis extraction progressive des implémentations |

### 1.2 Matrice de décision

| Critère (poids) | A — Big Bang | B — Strangler Fig | C — Branch by Abstraction |
|---|---|---|---|
| Zero downtime (30%) | 1 — Bascule unique = risque d'interruption majeur | 5 — Migration transparente, routage progressif | 4 — Possible mais complexité interne au monolithe |
| Risque projet (25%) | 1 — Effet tunnel, pas de valeur intermédiaire | 4 — Livraison incrémentale, retour arrière par service | 3 — Retour arrière possible mais refactoring interne lourd |
| Conformité réglementaire (20%) | 1 — Impossible de prouver la non-régression globale | 5 — Tests de non-régression par domaine migré | 4 — Faisable mais la cohabitation d'abstractions est plus opaque pour les auditeurs |
| Coût / durée (15%) | 2 — Moins de coûts de cohabitation, mais durée incompressible élevée | 3 — Surcoût transitoire (double infra), durée maîtrisée | 3 — Refactoring interne coûteux avant extraction |
| Compétences requises (10%) | 3 — Tout en une fois | 4 — Montée en compétence progressive | 2 — Nécessite expertise DDD + refactoring avancé |
| **Score pondéré** | **1,55** | **4,35** | **3,35** |

### 1.3 Recommandation

**→ Option B — Strangler Fig**

Seule stratégie compatible avec le zero downtime et le contexte réglementaire bancaire. L'API Gateway (Kong/Envoy) est positionné devant le monolithe dès J0 et route progressivement le trafic vers les nouveaux microservices. Ordre d'extraction recommandé : Notification → Audit → KYC/AML → Reporting → Paiements → Virements → Crédits → Comptes → Référentiel Client.

**Risques résiduels** : surcoût infra pendant la cohabitation (estimé 1,5x), complexité du dual-write/CDC pendant la transition, nécessité d'un Anti-Corruption Layer (ACL) entre le monolithe et chaque nouveau service.

---

## 2. Granularité des microservices

### 2.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Fine-grained** (1 service / bounded context) | 9 microservices alignés 1:1 sur les 9 bounded contexts identifiés |
| B | **Coarse-grained** (regroupement par affinité) | 5-6 services regroupant les domaines à forte affinité (ex. Comptes+Référentiel, Paiements+Virements) |
| C | **Ultra fine-grained** | 15-20+ services avec découpage sub-domaine (ex. Paiements CB, Paiements Chèques, Paiements Prélèvements séparés) |

### 2.2 Matrice de décision

| Critère (poids) | A — Fine-grained (9) | B — Coarse-grained (5-6) | C — Ultra fine-grained (15-20+) |
|---|---|---|---|
| Autonomie des équipes (25%) | 5 — 1 squad = 1 service = 1 domaine | 3 — Squads multi-domaines, coordination interne | 4 — Haute autonomie mais fragmentation |
| Complexité opérationnelle (25%) | 3 — 9 services = maîtrisable | 5 — Moins de services à opérer | 1 — Explosion de la complexité (réseau, déploiement, debugging) |
| Scalabilité (20%) | 4 — Scaling par domaine | 3 — Scaling par groupe, moins précis | 5 — Scaling très fin |
| Alignement DDD (15%) | 5 — 1:1 avec les bounded contexts | 2 — Compromis sur les frontières DDD | 3 — Risque de découpage trop technique vs métier |
| Maturité équipe (15%) | 3 — Nécessite compétences distribuées | 5 — Plus simple à gérer pour des équipes en montée | 1 — Exige une maturité microservices avancée |
| **Score pondéré** | **3,95** | **3,65** | **2,65** |

### 2.3 Recommandation

**→ Option A — Fine-grained (9 services), avec démarrage transitoire coarse-grained**

Le découpage cible est 1 service par bounded context (9 services). Cependant, pendant la phase de migration Strangler Fig, il est pragmatique de commencer avec des regroupements temporaires (ex. Paiements+Virements dans un premier temps) et de scinder une fois la maturité acquise.

**Risques résiduels** : tentation de ne jamais scinder les services coarse-grained → définir des critères objectifs de split (volume, vélocité d'équipe, conflits de déploiement).

---

## 3. Communication inter-services

### 3.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Synchrone** (REST/gRPC) | Appels directs entre services, couplage temporel |
| B | **Asynchrone** (Kafka events) | Communication exclusivement par événements via Kafka |
| C | **Hybride** | Synchrone pour les requêtes temps réel (queries, validations), asynchrone pour les commandes et événements métier |

### 3.2 Matrice de décision

| Critère (poids) | A — Synchrone | B — Asynchrone pur | C — Hybride |
|---|---|---|---|
| Résilience / découplage (25%) | 1 — Couplage temporel fort, cascading failures | 5 — Découplage maximal | 4 — Découplé pour les flux non-critiques, couplé pour les queries |
| Latence (20%) | 5 — Réponse immédiate | 2 — Eventual consistency, pas adapté aux queries temps réel | 4 — Temps réel quand nécessaire |
| Cohérence des données (20%) | 4 — Cohérence forte possible | 2 — Eventual consistency uniquement | 3 — Mixte selon le flux |
| Complexité (20%) | 4 — Simple à implémenter et débuguer | 2 — Complexe (idempotence, ordering, dead letters) | 3 — Complexité maîtrisée si conventions claires |
| Conformité / auditabilité (15%) | 3 — Traçable mais pas d'historique natif | 5 — Event log = piste d'audit native (Kafka retention) | 4 — Piste d'audit sur les flux asynchrones |
| **Score pondéré** | **3,20** | **3,25** | **3,60** |

### 3.3 Recommandation

**→ Option C — Hybride**

Le contexte bancaire impose des réponses temps réel (consultation de solde, autorisation de paiement) **et** un découplage fort pour les flux non transactionnels (notifications, reporting, audit).

**Règle d'architecture** :
- **Synchrone (gRPC privilégié, REST en fallback)** : queries de lecture, validations temps réel, opérations nécessitant une réponse immédiate
- **Asynchrone (Kafka)** : événements métier (PaiementEffectué, CompteCréé, VirementOrdonné), notifications, alimentation du reporting, piste d'audit

**Risques résiduels** : absence de conventions claires → définir un ADR (Architecture Decision Record) listant les flux synchrones autorisés. Tout flux synchrone doit être protégé par circuit breaker (Resilience4j) + timeout + retry.

---

## 4. Gestion des données

### 4.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Database per Service** | Chaque microservice possède sa propre base de données (PostgreSQL), isolation totale |
| B | **Shared Database transitoire** | Base Oracle/PostgreSQL unique conservée pendant la transition, séparation progressive par schémas |
| C | **CQRS / Event Sourcing** | Séparation commandes/queries, event store Kafka comme source de vérité, projections en lecture |

### 4.2 Matrice de décision

| Critère (poids) | A — Database per Service | B — Shared DB transitoire | C — CQRS / Event Sourcing |
|---|---|---|---|
| Découplage (25%) | 5 — Isolation totale, évolutions indépendantes | 1 — Couplage par la base maintenu | 5 — Découplage maximal |
| Faisabilité de migration (25%) | 2 — Nécessite découpage immédiat des tables, CDC complexe | 5 — Pas de migration de données initiale | 1 — Refonte majeure du modèle de persistance |
| Conformité / auditabilité (20%) | 3 — Audit par service | 3 — Audit centralisé existant conservé | 5 — Event log = piste d'audit native, reconstitution d'état |
| Performance (15%) | 4 — Optimisable par service | 3 — Contention sur la base unique | 4 — Lectures optimisées par projections |
| Complexité opérationnelle (15%) | 3 — N bases à gérer | 4 — 1 base à gérer | 1 — Event store, projections, snapshots, complexité élevée |
| **Score pondéré** | **3,45** | **2,85** | **3,10** |

### 4.3 Recommandation

**→ Option A — Database per Service, avec transition par la méthode B (Shared DB)**

Approche en 3 phases :

1. **Phase 1 (mois 0-6)** : Shared Database — le microservice extrait accède à la base existante via des schémas logiquement séparés. Change Data Capture (Debezium) publie les changements sur Kafka.
2. **Phase 2 (mois 6-18)** : Migration progressive — chaque service migre vers sa propre base PostgreSQL. Le CDC maintient la synchronisation bidirectionnelle pendant la transition.
3. **Phase 3 (mois 18+)** : Database per Service complète. Les procédures stockées Oracle critiques sont réécrites en Java/Spring.

**CQRS** appliqué de manière ciblée sur le domaine Reporting (base de lecture dénormalisée alimentée par événements Kafka) — pas d'Event Sourcing global (complexité disproportionnée pour ce projet).

**Risques résiduels** : dual-write / incohérences pendant les phases 1-2 → réconciliation automatisée obligatoire. Migration des ~200 procédures stockées = chantier majeur à anticiper.

---

## 5. Orchestration vs Chorégraphie (Sagas)

### 5.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Saga orchestrée** | Un orchestrateur central (Temporal/Axon) coordonne les étapes de la transaction distribuée et gère les compensations |
| B | **Saga chorégraphiée** | Chaque service émet des événements Kafka, les services suivants réagissent. Pas de coordinateur central |
| C | **Hybride** | Orchestration pour les flux complexes (multi-étapes, compensations critiques), chorégraphie pour les flux simples |

### 5.2 Matrice de décision

| Critère (poids) | A — Orchestrée | B — Chorégraphiée | C — Hybride |
|---|---|---|---|
| Visibilité / traçabilité (25%) | 5 — Workflow visible, état centralisé, monitoring natif | 2 — Flux implicite, difficile à tracer et débuguer | 4 — Visibilité sur les flux critiques |
| Découplage (20%) | 2 — Couplage sur l'orchestrateur | 5 — Découplage maximal | 4 — Découplé pour les flux simples |
| Gestion des compensations (25%) | 5 — Compensations explicites, rollback orchestré | 2 — Compensations distribuées, risque d'incohérence | 4 — Compensations explicites sur les flux critiques |
| Complexité (15%) | 3 — Orchestrateur à opérer (Temporal cluster) | 3 — Pas d'infra supplémentaire mais complexité événementielle | 2 — Deux modèles à maîtriser |
| Conformité bancaire (15%) | 5 — Preuves d'exécution, audit trail natif | 2 — Difficulté à prouver la cohérence aux régulateurs | 4 — Preuves sur les flux critiques |
| **Score pondéré** | **4,10** | **2,80** | **3,60** |

### 5.3 Recommandation

**→ Option A — Saga orchestrée (Temporal), avec chorégraphie limitée aux flux non transactionnels**

Les flux bancaires critiques (virement, octroi de crédit, ouverture de compte) impliquent 3-5 services avec des compensations obligatoires en cas d'échec partiel. L'orchestration avec **Temporal** offre :
- Visibilité sur l'état de chaque transaction (dashboard natif)
- Compensations explicites et testables
- Replay et retry automatiques
- Piste d'audit complète (exigence DORA Art. 17-23)

La **chorégraphie** reste utilisée pour les flux fire-and-forget : notifications, alimentation du reporting, mise à jour du cache.

**Risques résiduels** : Temporal est un composant d'infrastructure critique (SPOF potentiel) → déploiement HA (3 replicas minimum, persistence PostgreSQL). Montée en compétence nécessaire sur le modèle workflow-as-code de Temporal.

---

## 6. API Gateway

### 6.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Spring Cloud Gateway** | Gateway Java, même écosystème Spring, intégration native Spring Security |
| B | **Kong** | Gateway open-source (Nginx/OpenResty), riche en plugins, indépendant du langage |
| C | **Envoy / Istio Gateway** | Gateway intégrée au service mesh Istio, unification gateway + mesh |

### 6.2 Matrice de décision

| Critère (poids) | A — Spring Cloud Gateway | B — Kong | C — Envoy / Istio Gateway |
|---|---|---|---|
| Performance (20%) | 3 — JVM, acceptable mais pas le plus performant | 5 — Nginx natif, très performant | 5 — Envoy C++, très performant |
| Écosystème / plugins (20%) | 3 — Limité, développement custom en Java | 5 — Catalogue de plugins très riche (auth, rate limiting, analytics) | 3 — Extensible via WASM/Lua mais écosystème plus jeune |
| Intégration K8s / Service Mesh (20%) | 2 — Pas d'intégration native avec le service mesh | 4 — Kong Ingress Controller, bonne intégration K8s | 5 — Intégration native Istio, mTLS automatique, traffic management unifié |
| Compétences équipe (15%) | 5 — Même stack Java/Spring, pas de montée en compétence | 3 — Apprentissage Lua/déclaratif, mais bonne documentation | 2 — Courbe d'apprentissage Istio significative |
| Conformité PCI-DSS (15%) | 3 — mTLS à configurer manuellement | 4 — Plugins de sécurité matures | 5 — mTLS automatique, network policies intégrées |
| Vendor lock-in (10%) | 4 — Open source Spring | 4 — Open source (édition OSS) | 3 — Couplage fort avec Istio |
| **Score pondéré** | **3,20** | **4,25** | **3,85** |

### 6.3 Recommandation

**→ Option B — Kong**, avec service mesh Istio/Linkerd en complément pour le trafic intra-cluster

Kong est positionné comme **edge gateway** (trafic Nord-Sud : clients → services) pour le routage Strangler Fig, l'authentification OAuth2/OIDC, le rate limiting DSP2, et l'analytics API.

**Istio** est déployé en parallèle pour le trafic **Est-Ouest** (inter-services) : mTLS automatique, observabilité (distributed tracing), traffic management (canary deployments), et conformité PCI-DSS (chiffrement inter-services dans le CDE).

Cette séparation des responsabilités (Kong = edge, Istio = mesh) est un pattern éprouvé qui évite de surcharger le gateway avec les préoccupations internes.

**Risques résiduels** : deux composants d'infrastructure à opérer → charge SRE. Kong Enterprise vs OSS : évaluer si les fonctionnalités Enterprise (portal développeur, analytics avancé) justifient le coût de licence.

---

## 7. Synthèse des recommandations

| # | Choix structurant | Recommandation | Justification clé |
|---|---|---|---|
| 1 | Stratégie de migration | **Strangler Fig** | Zero downtime, conformité, livraison incrémentale |
| 2 | Granularité | **Fine-grained (9 services)**, démarrage coarse-grained transitoire | Alignement DDD, autonomie des squads |
| 3 | Communication | **Hybride** (gRPC sync + Kafka async) | Temps réel + découplage, adapté au contexte bancaire |
| 4 | Données | **Database per Service**, transition via Shared DB + CDC (Debezium) | Découplage cible, migration progressive réaliste |
| 5 | Sagas | **Orchestrée (Temporal)**, chorégraphie pour les flux simples | Traçabilité, compensations explicites, conformité DORA |
| 6 | API Gateway | **Kong (edge)** + **Istio (mesh)** | Performance, plugins riches, mTLS PCI-DSS |

---

## 8. Architecture cible synthétique

```
                        ┌─────────────────────┐
                        │   CLIENTS / DSP2    │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │   KONG API GATEWAY   │  ← OAuth2, Rate Limiting, Routage Strangler
                        └──────────┬──────────┘
                                   │
                   ┌───────────────▼───────────────┐
                   │     ISTIO SERVICE MESH         │  ← mTLS, Observabilité, Traffic Mgmt
                   │                                │
    ┌──────────┐  ┌┴─────────┐  ┌──────────┐  ┌───┴──────┐
    │ Comptes  │  │Paiements │  │Virements │  │ Crédits  │
    │ (PgSQL)  │  │ (PgSQL)  │  │ (PgSQL)  │  │ (PgSQL)  │
    └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘
         │             │             │              │
    ┌────▼─────────────▼─────────────▼──────────────▼────┐
    │              APACHE KAFKA (Event Backbone)          │
    │  Topics: comptes.*, paiements.*, virements.*, ...   │
    └────┬─────────────┬─────────────┬──────────────┬────┘
         │             │             │              │
    ┌────▼─────┐  ┌────▼─────┐  ┌───▼──────┐  ┌───▼──────┐
    │ KYC/AML  │  │Reporting │  │Notific.  │  │  Auth    │
    │ (PgSQL)  │  │(PgSQL RO)│  │(PgSQL)   │  │(PgSQL)   │
    └──────────┘  └──────────┘  └──────────┘  └──────────┘

    ┌──────────────────────────────────────────────────────┐
    │                  TEMPORAL (Saga Orchestrator)         │
    │  Workflows: VirementSaga, OctoiCreditSaga, ...       │
    └──────────────────────────────────────────────────────┘

    ┌──────────────────────────────────────────────────────┐
    │          MONOLITHE LEGACY (en cours de démantèlement) │
    │          ← ACL / Debezium CDC → Kafka                 │
    └──────────────────────────────────────────────────────┘
```

---

## 9. Prochaines étapes

1. **Valider ces choix** avec les parties prenantes (DSI, RSSI, Conformité, QSA PCI-DSS)
2. **Rédiger les ADR** (Architecture Decision Records) pour chaque choix structurant
3. **Concevoir l'architecture détaillée** : diagrammes C4, contrats API (OpenAPI 3.x), schéma Kafka (topics, schemas Avro/Protobuf)
4. **Planifier le MVP** : extraction du premier microservice (Notification) avec l'infrastructure complète (K8s, Kong, Istio, Kafka, Temporal, observabilité)
5. **Définir le périmètre CDE PCI-DSS** dans l'architecture microservices et valider avec le QSA

---

## Annexe : Critères de pondération

Les poids attribués dans les matrices reflètent les priorités du contexte bancaire :

| Priorité | Justification |
|---|---|
| Zero downtime / Résilience | SLA 99,99%, services de paiement critiques, exigence DORA |
| Conformité réglementaire | PCI-DSS v4, DORA, RGPD — non négociable |
| Risque projet | Migration d'un legacy fort, compétences à monter |
| Découplage / autonomie | Objectif stratégique d'agilité et de time-to-market |
| Coût / complexité | Contrainte budgétaire réelle mais secondaire face à la conformité |
