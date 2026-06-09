# Index des ADR — Migration Monolithe Bancaire → Microservices K8s

- **Mission** : mission-migration-monolithe-microservices-k8s-2026-05-29
- **Date de création** : 2026-05-29
- **Statut** : Toutes acceptées (draft, en attente de validation parties prenantes)

---

## Architecture applicative

| ADR | Titre | Décision |
|-----|-------|----------|
| [ADR-001](ADR-001-strategie-migration.md) | Stratégie de migration | **Strangler Fig** — extraction progressive derrière API Gateway |
| [ADR-002](ADR-002-granularite-microservices.md) | Granularité microservices | **Fine-grained (9 services)** — 1 service / bounded context |
| [ADR-003](ADR-003-communication-inter-services.md) | Communication inter-services | **Hybride gRPC + Kafka** — synchrone pour queries, asynchrone pour événements |
| [ADR-005](ADR-005-transactions-distribuees.md) | Transactions distribuées | **Saga orchestrée (Temporal)** — chorégraphie pour flux non critiques |

## Architecture de données

| ADR | Titre | Décision |
|-----|-------|----------|
| [ADR-004](ADR-004-gestion-donnees.md) | Gestion des données | **Database per Service** + extraction progressive en 3 phases |
| [ADR-009](ADR-009-cdc.md) | Change Data Capture | **Debezium** (transitoire) → **Outbox pattern** (cible) |
| [ADR-018](ADR-018-base-de-donnees.md) | Base de données | **PostgreSQL 16** partout + **TimescaleDB** (Reporting/Audit) |
| [ADR-019](ADR-019-cqrs.md) | CQRS | **Sélectif** — 4 domaines (Reporting, Paiements, Comptes, Audit) |
| [ADR-020](ADR-020-data-governance.md) | Data governance | **OpenMetadata** + crypto-shredding Kafka + Saga RGPD |

## Architecture d'intégration

| ADR | Titre | Décision |
|-----|-------|----------|
| [ADR-006](ADR-006-api-gateway.md) | API Gateway | **Kong** (edge) + **Istio** (mesh) |
| [ADR-007](ADR-007-anti-corruption-layer.md) | Anti-Corruption Layer | **ACL par service** (décentralisé) + lib partagée |
| [ADR-008](ADR-008-event-backbone.md) | Event backbone | **Kafka multi-topic** + Event Store sélectif + **Strimzi** |

## Sécurité

| ADR | Titre | Décision |
|-----|-------|----------|
| [ADR-010](ADR-010-authentification.md) | Authentification | **Keycloak OAuth2/OIDC** |
| [ADR-011](ADR-011-service-mesh.md) | Service Mesh | **Istio ambient** (mTLS strict, authorization policies L7) |
| [ADR-012](ADR-012-secrets.md) | Secrets | **HashiCorp Vault** (dynamic secrets, PKI, transit engine) |
| [ADR-013](ADR-013-securite-conteneurs.md) | Sécurité conteneurs | **Trivy + OPA/Gatekeeper + Cosign** + Falco runtime |
| [ADR-014](ADR-014-reseau-k8s.md) | Réseau K8s | **Cilium eBPF** (network policies L3/L4/L7, WireGuard) |

## Infrastructure

| ADR | Titre | Décision |
|-----|-------|----------|
| [ADR-015](ADR-015-plateforme-k8s.md) | Plateforme K8s | **Amazon EKS** (fallback OpenShift si OIV/SecNumCloud) |
| [ADR-016](ADR-016-cicd.md) | CI/CD | **GitLab CI** (self-hosted) + **ArgoCD** (GitOps) |
| [ADR-017](ADR-017-observabilite.md) | Observabilité | **Prometheus + Grafana + Loki + Tempo** (stack LGTM) |

---

## Couverture réglementaire

| Exigence | ADR répondants |
|----------|---------------|
| **PCI-DSS Req. 1-2** (réseau) | ADR-014 (Cilium), ADR-011 (Istio), ADR-006 (Kong) |
| **PCI-DSS Req. 3** (données stockées) | ADR-012 (Vault transit), ADR-018 (PostgreSQL TDE) |
| **PCI-DSS Req. 4** (chiffrement transit) | ADR-011 (Istio mTLS), ADR-014 (Cilium WireGuard) |
| **PCI-DSS Req. 6** (dev sécurisé) | ADR-013 (Trivy/OPA/Cosign), ADR-016 (GitLab SAST) |
| **PCI-DSS Req. 7-8** (accès) | ADR-010 (Keycloak), ADR-012 (Vault ACL) |
| **PCI-DSS Req. 10** (logging) | ADR-017 (LGTM), ADR-013 (Falco) |
| **DORA Art. 5-16** (risques ICT) | Architecture Zero Trust complète (ADR-010 à 014) |
| **DORA Art. 17-23** (incidents) | ADR-017 (observabilité), ADR-005 (Temporal audit) |
| **DORA Art. 28-44** (tiers ICT) | ADR-015 (EKS + plan de sortie), stack auto-hébergée |
| **RGPD Art. 17** (droit à l'oubli) | ADR-020 (OpenMetadata, crypto-shredding, Saga RGPD) |

---

## Prochaines étapes

1. Validation des ADR par les parties prenantes (DSI, RSSI, DPO, QSA PCI-DSS, Conformité)
2. POC infrastructure : EKS + Istio + Kong + Strimzi + Vault + ArgoCD + premier microservice (Notification)
3. Validation QSA de l'architecture CDE (ADR-011, ADR-014)
4. Audit contractuel AWS (DORA Art. 28-30)
