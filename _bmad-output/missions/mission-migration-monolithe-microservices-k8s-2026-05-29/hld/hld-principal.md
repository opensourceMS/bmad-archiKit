---
title: "HLD — Migration Monolithe Bancaire vers Microservices Kubernetes"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-hld-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# High Level Design — Migration Monolithe Bancaire → Microservices Kubernetes

## 1. Vue d'ensemble

### 1.1 Vision

Transformer le monolithe Java Spring Boot bancaire (~500K-1.5M LOC, ~500 tables, ~200 procédures stockées) en **9 microservices** déployés sur **Amazon EKS**, pilotés par événements via **Apache Kafka**, orchestrés par **Temporal** pour les transactions distribuées, et conformes aux exigences **PCI-DSS v4.0.1**, **DORA** et **RGPD**.

L'objectif est de passer d'un cycle de release monolithique (trimestriel/mensuel) à du **déploiement continu** tout en maintenant un **SLA 99,99%** (≤52 min d'indisponibilité/an) et le **zero downtime** pendant la migration.

### 1.2 Principes directeurs

| # | Principe | Implication |
|---|----------|-------------|
| P1 | **Database per Service** | Chaque microservice possède sa propre base PostgreSQL. Aucune jointure inter-services. |
| P2 | **Communication hybride** | Synchrone (gRPC) pour les queries temps réel, asynchrone (Kafka) pour les événements métier. |
| P3 | **12-Factor App** | Services stateless, config externalisée (Vault/ConfigMaps), logs stdout, port binding. |
| P4 | **Zero Trust** | mTLS inter-services (Istio), RBAC K8s, service accounts dédiés, pas de privilèges root. |
| P5 | **Conformité by Design** | PCI-DSS, DORA, RGPD intégrés dès la conception, pas en afterthought. |
| P6 | **Observabilité first** | OpenTelemetry + Prometheus + Loki + Tempo déployés AVANT les microservices. |
| P7 | **Migration incrémentale** | Strangler Fig — extraction service par service, cohabitation monolithe/microservices pendant 18-24 mois. |
| P8 | **Autonomie des squads** | 1 squad = 1 bounded context = 1 microservice. Ownership de bout en bout. |

---

## 2. Architecture logique

### 2.1 Bounded Contexts et microservices

9 microservices alignés 1:1 sur les bounded contexts identifiés par l'analyse DDD :

| # | Microservice | Bounded Context | Responsabilité | CQRS |
|---|---|---|---|---|
| 1 | **ms-comptes** | Gestion de Comptes | Ouverture, clôture, solde, opérations comptables | Oui |
| 2 | **ms-paiements** | Paiements | CB, prélèvements, chèques — autorisations et exécution | Oui |
| 3 | **ms-virements** | Virements | SEPA, SWIFT, instantanés — ordonnancement et exécution | Non |
| 4 | **ms-credits** | Crédits | Scoring, simulation, octroi, gestion du prêt | Non |
| 5 | **ms-kyc** | KYC/AML | Vérification d'identité, screening anti-blanchiment | Non |
| 6 | **ms-reporting** | Reporting réglementaire | COREP, FINREP, dashboards, agrégations | Oui |
| 7 | **ms-notification** | Notifications | Email, SMS, push — multi-canal | Non |
| 8 | **ms-audit** | Audit & Conformité | Piste d'audit, traçabilité réglementaire | Oui |
| 9 | **ms-referentiel-client** | Référentiel Client | Données maîtres client, adresses, contacts | Non |

### 2.2 Interactions inter-services

```
                    ┌─────────────────────────┐
                    │    CLIENTS / DSP2        │
                    └────────────┬─────────────┘
                                 │ HTTPS
                    ┌────────────▼─────────────┐
                    │    KONG API GATEWAY       │
                    │  OAuth2/OIDC, Rate Limit  │
                    │  Routage Strangler Fig    │
                    └────────────┬─────────────┘
                                 │
                    ┌────────────▼─────────────┐
                    │   ISTIO SERVICE MESH      │
                    │   mTLS, Traffic Mgmt      │
                    └────────────┬─────────────┘
                                 │
        ┌────────┬───────┬───────┼───────┬────────┬────────┐
        │        │       │       │       │        │        │
   ┌────▼──┐ ┌──▼───┐ ┌─▼────┐ ┌▼─────┐ ┌▼─────┐ ┌▼─────┐ │
   │Comptes│ │Paie- │ │Vire- │ │Créd- │ │KYC/  │ │Réf.  │ │
   │       │ │ments │ │ments │ │its   │ │AML   │ │Client│ │
   └───┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ │
       │        │        │        │        │        │      │
  ─────┴────────┴────────┴────────┴────────┴────────┴──────┘
                    APACHE KAFKA (Event Backbone)
  ─────┬────────┬────────┬─────────────────────────────────
       │        │        │
  ┌────▼──┐ ┌──▼─────┐ ┌▼──────┐
  │Report.│ │Notific.│ │Audit  │
  └───────┘ └────────┘ └───────┘

  ┌──────────────────────────────────────────────────────┐
  │         TEMPORAL (Orchestrateur de Sagas)             │
  │  VirementSaga, OctoiCreditSaga, OuvertureCompteSaga  │
  └──────────────────────────────────────────────────────┘
```

### 2.3 Types de communication

| Type | Protocole | Cas d'usage | Protection |
|---|---|---|---|
| **Synchrone** | gRPC (REST en fallback) | Consultation de solde, autorisation paiement CB (<100ms), validations KYC | Circuit breaker (Resilience4j), timeout, retry |
| **Asynchrone** | Kafka events | Événements métier (PaiementEffectué, CompteCréé, VirementOrdonné), alimentation reporting, notifications, audit | Idempotence, dead letter queue, ordering par partition |
| **Saga orchestrée** | Temporal workflows | Virement SEPA/SWIFT, ouverture de compte, octroi de crédit | Compensations explicites, retry durable, audit trail natif |

### 2.4 Événements métier principaux

| Domaine | Événements publiés (Kafka) |
|---|---|
| Comptes | `CompteOuvert`, `CompteCloture`, `SoldeModifie`, `OperationComptable` |
| Paiements | `PaiementAutorise`, `PaiementEffectue`, `PaiementRejete`, `PaiementCompense` |
| Virements | `VirementOrdonne`, `VirementExecute`, `VirementEchoue`, `VirementCompense` |
| Crédits | `CreditDemande`, `CreditScore`, `CreditOctroye`, `CreditRejete` |
| KYC/AML | `KycValide`, `KycRejete`, `AlerteAml` |
| Référentiel Client | `ClientCree`, `ClientModifie`, `ClientPseudonymise` |

---

## 3. Architecture physique

### 3.1 Topologie Kubernetes (Amazon EKS)

**Stratégie hybride 2 clusters :**

```
┌──────────────────────────────────────────────────────────┐
│                    CLUSTER PROD (EKS, 3 AZ)              │
│                                                          │
│  ┌─────────────────── CDE PCI-DSS ──────────────────┐    │
│  │  ns: paiements-prod    (mTLS strict, NP strict)  │    │
│  │  ns: virements-prod    (mTLS strict, NP strict)  │    │
│  └──────────────────────────────────────────────────┘    │
│                                                          │
│  ns: comptes-prod          ns: credits-prod              │
│  ns: kyc-prod              ns: reporting-prod            │
│  ns: notification-prod     ns: audit-prod                │
│  ns: auth-prod             ns: referentiel-client-prod   │
│                                                          │
│  ── Infrastructure ──                                    │
│  ns: istio-system          ns: kong                      │
│  ns: vault                 ns: kafka-prod                │
│  ns: monitoring            ns: temporal                  │
│  ns: argocd                                              │
│                                                          │
│  ~15 nodes m6i.xlarge, multi-AZ (3 AZ)                   │
└──────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│              CLUSTER NON-PROD (EKS, 2 AZ)                │
│                                                          │
│  ns: *-preprod       (validation métier, intégration)    │
│  ns: *-staging       (perf tests, chaos testing)         │
│  ns: *-dev           (développement, feature branches)   │
│                                                          │
│  ~8 nodes (spot instances pour dev, on-demand preprod)   │
└──────────────────────────────────────────────────────────┘
```

### 3.2 Dimensionnement réseau et isolation

| Mécanisme | Rôle |
|---|---|
| **Network Policies** | deny-all par défaut, whitelist explicite inter-namespaces |
| **Istio mTLS** | Chiffrement inter-services obligatoire, STRICT mode dans le CDE |
| **RBAC K8s** | ServiceAccounts par namespace, pas de cluster-admin pour les développeurs |
| **Resource Quotas** | CPU/mémoire/pods par namespace |
| **OPA/Kyverno** | Admission controllers : pas de privileged containers, pas de host network, images signées uniquement |

### 3.3 Composants d'infrastructure

| Composant | Technologie | Déploiement |
|---|---|---|
| API Gateway (Nord-Sud) | **Kong** | Namespace dédié, 3 replicas multi-AZ |
| Service Mesh (Est-Ouest) | **Istio** | istio-system, sidecar Envoy par pod |
| Event Backbone | **Apache Kafka (Strimzi)** | 3 brokers, 3 AZ, replication=3, min.insync=2 |
| Schema Registry | **Apicurio / Confluent OSS** | Schémas Avro/Protobuf pour les événements |
| Saga Orchestrator | **Temporal** | 3 replicas HA, persistence PostgreSQL |
| Secrets Management | **HashiCorp Vault** | External Secrets Operator ↔ K8s Secrets |
| IAM / SSO | **Keycloak** | OAuth2/OIDC, fédération AD/LDAP |
| Registre d'images | **Harbor** (self-hosted) | Scan Trivy, signing Cosign, RBAC |
| CI/CD | **GitLab CI** (self-hosted) + **ArgoCD** | GitOps, App of Apps |
| IaC | **Terraform / Crossplane** | Infrastructure déclarative, versionée |

---

## 4. Flux de données

### 4.1 Architecture de données cible

Chaque microservice possède sa propre base **PostgreSQL 16**, avec **TimescaleDB** pour Reporting et Audit.

| Microservice | Base | Particularités |
|---|---|---|
| ms-comptes | PostgreSQL 16 | CQRS (modèle lecture séparé), données maîtres |
| ms-paiements | PostgreSQL 16 | CQRS, partitionnement mensuel (pg_partman), fort volume |
| ms-virements | PostgreSQL 16 | États de workflow Temporal |
| ms-credits | PostgreSQL 16 | JSONB pour les dossiers de crédit |
| ms-kyc | PostgreSQL 16 | JSONB pour les documents KYC, full-text search |
| ms-reporting | PostgreSQL 16 + TimescaleDB | Base de lecture dénormalisée, hypertables, agrégations COREP/FINREP |
| ms-notification | PostgreSQL 16 | Faible volume |
| ms-audit | PostgreSQL 16 + TimescaleDB | Append-only, hypertables partitionnées |
| ms-referentiel-client | PostgreSQL 16 | Données PII — chiffrement colonnes sensibles |

### 4.2 Flux synchrones (gRPC)

```
ms-paiements ──gRPC──→ ms-comptes       (vérification solde, débit)
ms-virements ──gRPC──→ ms-comptes       (débit/crédit)
ms-credits   ──gRPC──→ ms-kyc           (vérification KYC)
ms-credits   ──gRPC──→ ms-comptes       (versement prêt)
ms-paiements ──gRPC──→ ms-referentiel   (données client)
```

Tous les appels synchrones sont protégés par : **circuit breaker** (Resilience4j), **timeout** (500ms par défaut), **retry** (3 tentatives, backoff exponentiel).

### 4.3 Flux asynchrones (Kafka)

```
Tous les services ──publish──→ Kafka topics (*.events)
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
              ms-reporting    ms-notification   ms-audit
              (consomme       (consomme          (consomme
               tous les        notifications)     tous les
               événements)                        événements)
```

**Topics Kafka principaux :**

| Topic | Producteur | Consommateurs | Rétention |
|---|---|---|---|
| `comptes.events` | ms-comptes | ms-reporting, ms-audit | 7j (archivage S3 90j) |
| `paiements.events` | ms-paiements | ms-reporting, ms-audit, ms-notification | 7j (archivage S3 90j) |
| `virements.events` | ms-virements | ms-reporting, ms-audit, ms-notification | 7j (archivage S3 90j) |
| `kyc.events` | ms-kyc | ms-audit | 7j |
| `audit.events` | ms-audit | — | 90j (PCI-DSS) |
| `monolith.cdc.*` | Debezium (CDC) | Tous les services en migration | Durée de la migration |

### 4.4 Change Data Capture (CDC) — Phase transitoire

Pendant la cohabitation monolithe/microservices (M0-M18) :

```
┌──────────────────┐      WAL       ┌──────────┐       ┌─────────┐
│ BASE MONOLITHIQUE │──────────────→│ DEBEZIUM │──────→│  KAFKA  │
│ (Oracle/PgSQL)    │               │ CDC      │       │ topics  │
└──────────────────┘               └──────────┘       └────┬────┘
                                                           │
                                              ┌────────────┼────────────┐
                                              ▼            ▼            ▼
                                        ms-comptes   ms-paiements  ms-virements
                                        (cache local) (cache local)
```

**État cible (M18+) :** Outbox Pattern — chaque microservice écrit l'événement dans une table outbox dans la même transaction que la mutation métier. Debezium lit la table outbox et publie sur Kafka.

---

## 5. Sécurité

### 5.1 Modèle Zero Trust

| Couche | Mesure | Conformité |
|---|---|---|
| **Réseau** | Network Policies deny-all, mTLS Istio STRICT, segmentation CDE par namespace | PCI-DSS Req. 1-2 |
| **Identité** | RBAC K8s, IRSA (IAM Roles for Service Accounts), Keycloak OIDC | PCI-DSS Req. 7-8 |
| **Données au repos** | Chiffrement EBS (KMS), chiffrement colonnes sensibles (pgcrypto), Vault pour les clés | PCI-DSS Req. 3 |
| **Données en transit** | mTLS inter-services (Istio), TLS 1.3 edge (Kong), gRPC sur TLS | PCI-DSS Req. 4 |
| **Images** | Scan Trivy (Harbor), signing Cosign, admission controller (OPA/Kyverno reject unsigned) | PCI-DSS Req. 6 |
| **Secrets** | HashiCorp Vault, External Secrets Operator, rotation automatique | PCI-DSS Req. 3, 8 |
| **Audit** | Audit logs K8s, pgAudit, OpenTelemetry traces, rétention 12 mois (3 mois online) | PCI-DSS Req. 10 |
| **Containers** | Images distroless, non-root, read-only filesystem, pas de privileged mode | PCI-DSS Req. 6 |

### 5.2 Périmètre CDE PCI-DSS

Le **Cardholder Data Environment** est limité aux namespaces traitant des données de carte :

- `paiements-prod` — autorisations CB, tokenisation
- `virements-prod` — données IBAN (considérées CDE selon l'évaluation QSA)

**Contrôles spécifiques CDE :**
- Network Policies : seuls `kong`, `comptes-prod` et `audit-prod` communiquent avec le CDE
- Istio PeerAuthentication : STRICT (pas de plaintext)
- Logs PCI séparés avec rétention 12 mois
- Scan de vulnérabilités hebdomadaire (PCI-DSS Req. 11)

### 5.3 Conformité DORA

| Article DORA | Mesure |
|---|---|
| Art. 5-16 (Risques ICT) | Cadre de gestion des risques couvrant la plateforme K8s, Kafka, Temporal |
| Art. 17-23 (Reporting incidents) | Observabilité centralisée (Prometheus/Loki/Tempo), alerting PagerDuty, runbooks |
| Art. 24-27 (Tests résilience) | Chaos engineering (Litmus/Chaos Mesh) sur le cluster staging, TLPT planifié |
| Art. 28-44 (Risque tiers ICT) | Audit contractuel AWS (clauses auditabilité, plan de sortie), Register of Information |

### 5.4 RGPD

- **Privacy by Design** : données PII chiffrées, pseudonymisation pour les données sous rétention légale
- **Droit à l'oubli** : Saga d'effacement orchestrée par Temporal, crypto-shredding pour les événements Kafka
- **Data residency** : cluster EKS en régions EU (eu-west-1/eu-west-3), données et backups en UE
- **Catalogue de données** : OpenMetadata avec classification automatique PII/CDE/RGPD

---

## 6. Stratégie de migration (Strangler Fig)

### 6.1 Vue d'ensemble

Migration progressive en **5 phases sur 18-24 mois**, derrière un API Gateway (Kong) qui route le trafic entre le monolithe et les nouveaux microservices.

### 6.2 Phases de migration

| Phase | Période | Services extraits | Risque | Objectif |
|---|---|---|---|---|
| **Phase 0 — Fondations** | M0-M3 | Aucun (plateforme) | Faible | Déployer la plateforme : EKS, Kong, Istio, Kafka (Strimzi), Temporal, observabilité (LGTM), Harbor, ArgoCD, Vault, Keycloak |
| **Phase 1 — Périphérie** | M3-M6 | ms-notification, ms-audit | Faible | Valider le pipeline end-to-end sur des services sans FK entrante. Debezium CDC déployé. |
| **Phase 2 — Domaines autonomes** | M6-M12 | ms-kyc, ms-reporting | Moyen | Extraire les domaines autonomes. CQRS activé pour Reporting. Base de lecture dénormalisée. |
| **Phase 3 — Cœur transactionnel** | M12-M18 | ms-paiements, ms-virements, ms-credits | Élevé | Migration du cœur métier. Sagas Temporal actives. CDC bidirectionnel. Procédures stockées réécrites en Java. |
| **Phase 4 — Noyau dur** | M18-M24 | ms-comptes, ms-referentiel-client | Critique | Extraction des derniers services. Database per Service complète. Décommissionnement du monolithe et de la base legacy. |

### 6.3 Architecture transitoire

```
Phase 1-3 : Cohabitation monolithe / microservices

                    ┌──────────────────┐
                    │   KONG GATEWAY    │
                    │                  │
                    │  /api/notif → ms-notification (nouveau)
                    │  /api/audit → ms-audit (nouveau)
                    │  /api/*     → MONOLITHE (legacy)
                    └──────┬───────────┘
                           │
              ┌────────────┼────────────┐
              ▼            │            ▼
    ┌─────────────┐        │    ┌──────────────────┐
    │ MICROSERVICES│        │    │   MONOLITHE       │
    │ (nouveaux)   │        │    │   (legacy)        │
    └──────┬──────┘        │    └────────┬─────────┘
           │               │             │
           │    Anti-Corruption Layer    │
           │◄──────────────────────────►│
           │         Debezium CDC        │
           │            Kafka            │
```

**Anti-Corruption Layer (ACL)** : couche d'adaptation entre les nouveaux microservices et le monolithe legacy, traduisant les modèles de données et les protocoles.

### 6.4 Critères de bascule par service

Avant de router le trafic vers un nouveau microservice :

1. Tests de non-régression fonctionnelle (100% des scénarios métier)
2. Tests de charge (performance ≥ monolithe)
3. Observabilité opérationnelle (dashboards, alertes, runbooks)
4. Validation sécurité (scan, pen test namespace)
5. Validation conformité (QSA pour les services CDE)
6. Rollback testé et automatisé

---

## 7. Exigences non fonctionnelles

### 7.1 Disponibilité et SLA

| Exigence | Cible |
|---|---|
| Disponibilité globale | **99,99%** (≤52 min/an) |
| RPO (Recovery Point Objective) | **< 1 minute** (réplication synchrone multi-AZ) |
| RTO (Recovery Time Objective) | **< 15 minutes** (failover AZ automatique) |
| Fenêtre de maintenance | **Zéro** (rolling updates, blue-green) |

### 7.2 Performance

| Métrique | Cible |
|---|---|
| Autorisation paiement CB | **< 100ms** (p99) |
| Consultation de solde | **< 200ms** (p99) |
| Initiation de virement | **< 500ms** (p99) |
| Traitement événement Kafka | **< 2 secondes** (consumer lag) |
| Débit paiements | **> 1 000 TPS** (scalable horizontalement) |

### 7.3 Scalabilité

| Mécanisme | Configuration |
|---|---|
| HPA (Horizontal Pod Autoscaler) | Par service, basé sur CPU/mémoire et métriques custom (queue depth, latence p99) |
| Cluster Autoscaler | Ajout/suppression de nodes EKS selon la demande |
| Kafka partitioning | Partitions par topic dimensionnées selon le débit (ex: 12 partitions pour paiements.events) |

### 7.4 Résilience

| Pattern | Implémentation |
|---|---|
| Circuit Breaker | Resilience4j — seuil 50% d'échecs, half-open après 30s |
| Bulkhead | Thread pools isolés par dépendance externe |
| Retry | 3 tentatives, backoff exponentiel (100ms, 200ms, 400ms) |
| Timeout | 500ms par défaut, 100ms pour les paiements CB |
| Rate Limiting | Kong — par client API, conformité DSP2 |
| Chaos Testing | Litmus/Chaos Mesh sur le cluster staging (DORA Art. 24-27) |

---

## 8. Dépendances et prérequis

### 8.1 Prérequis avant Phase 0

| # | Prérequis | Responsable | Délai |
|---|---|---|---|
| 1 | Confirmer statut OIV/SIIV → détermine si SecNumCloud obligatoire | Conformité | Immédiat |
| 2 | Audit contractuel AWS (DORA Art. 28-30) | Juridique + Conformité | M0 |
| 3 | Validation périmètre CDE PCI-DSS avec le QSA | RSSI + QSA | M0-M1 |
| 4 | Plan de formation K8s/microservices (3-6 mois ramp-up) | RH + Tech Lead | M0 |
| 5 | Atelier DDD : cartographie des ~500 tables par bounded context | Architecte + Experts métier | M0-M2 |
| 6 | Atelier RGPD : cartographie PII × services × rétention légale | DPO + Architecte | M0-M2 |

### 8.2 Dépendances techniques

| Dépendance | Impact | Mitigation |
|---|---|---|
| Migration procédures stockées (~200) | Bloquant pour Phase 3-4 | Commencer la réécriture en Java dès M0, prioriser par domaine extrait |
| Intégrations systèmes tiers (SWIFT, core banking) | Couplage temporel | ACL + circuit breaker, validation SLA partenaires |
| Compétences Kafka / Temporal / Istio | Risque d'exécution | Formation structurée, consulting ciblé, pair programming |
| Licence GitLab Premium (self-hosted) | Budget | Validation procurement M0 |

### 8.3 Estimation budgétaire (ordre de grandeur)

| Poste | Estimation |
|---|---|
| Infrastructure cloud (EKS, 2 clusters) | **$170k - $290k/an** |
| Surcoût cohabitation monolithe/microservices (18 mois) | **~1,5x coût infra** |
| Formation équipes (K8s, microservices, Kafka) | À budgéter |
| Consulting / accompagnement externe | À budgéter |
| Licences (GitLab Premium) | ~$29-99/user/mois |

---

## Annexe A : Décisions d'architecture (ADR référencées)

| ADR | Décision | Score |
|---|---|---|
| ADR-001 | Strangler Fig comme stratégie de migration | 4,35 |
| ADR-002 | 9 microservices fine-grained (démarrage coarse-grained transitoire) | 3,95 |
| ADR-003 | Communication hybride gRPC + Kafka | 3,60 |
| ADR-004 | Database per Service (PostgreSQL), transition via Shared DB + CDC | 3,45 |
| ADR-005 | Saga orchestrée Temporal pour les flux critiques | 4,25 |
| ADR-006 | Kong (edge) + Istio (mesh) | 4,25 / 3,85 |
| ADR-007 | Amazon EKS (fallback OpenShift si OIV) | 4,30 |
| ADR-008 | GitLab CI self-hosted + ArgoCD | 4,55 |
| ADR-009 | Stack LGTM (Prometheus + Grafana + Loki + Tempo) | 4,30 |
| ADR-010 | Harbor self-hosted | 4,55 |
| ADR-011 | Strimzi (Kafka K8s Operator) | 4,15 |
| ADR-012 | Hybride 2 clusters (prod + non-prod) | 4,00 |
| ADR-013 | PostgreSQL partout + TimescaleDB pour Reporting/Audit | 4,20 |
| ADR-014 | CQRS sélectif sans Event Sourcing | 4,20 |
| ADR-015 | Debezium (transitoire) + Outbox (cible) | 4,25 |
| ADR-016 | OpenMetadata (catalogue centralisé) + crypto-shredding RGPD | 4,10 |

## Annexe B : Glossaire

| Terme | Définition |
|---|---|
| ACL | Anti-Corruption Layer — couche d'adaptation entre systèmes legacy et cibles |
| CDE | Cardholder Data Environment — périmètre PCI-DSS |
| CDC | Change Data Capture — capture des changements en base de données |
| CQRS | Command Query Responsibility Segregation |
| DORA | Digital Operational Resilience Act (EU 2022/2554) |
| HPA | Horizontal Pod Autoscaler |
| mTLS | Mutual TLS — authentification bidirectionnelle |
| LGTM | Loki, Grafana, Tempo, Mimir — stack d'observabilité |
| Strangler Fig | Pattern de migration progressive d'un monolithe |
