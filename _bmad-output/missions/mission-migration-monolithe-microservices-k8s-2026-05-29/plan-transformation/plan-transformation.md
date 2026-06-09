---
title: "Plan de transformation — Migration monolithe bancaire → microservices K8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-transformation-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Plan de Transformation — Migration Monolithe Bancaire → Microservices Kubernetes

## 1. Vision et objectifs de la transformation

### 1.1 Vision

Transformer le monolithe Java Spring Boot bancaire (~500K-1.5M LOC, ~500 tables, ~200 procédures stockées) en une architecture microservices cloud-native sur Kubernetes, permettant à l'établissement de passer d'un cycle de release trimestriel à du déploiement continu, tout en renforçant la conformité réglementaire (PCI-DSS v4, DORA, RGPD) et la résilience opérationnelle.

### 1.2 Objectifs stratégiques

| # | Objectif | Mesure de succès | Horizon |
|---|----------|-----------------|---------|
| O1 | **Agilité** — Déploiements indépendants par domaine | Fréquence de déploiement : 4/an → multiple/jour par service | M24 |
| O2 | **Scalabilité** — Scaling granulaire par service | Coût infra -30% à charge équivalente (élimination du sur-provisionnement monolithique) | M24 |
| O3 | **Résilience** — Isolation des pannes | SLA maintenu à 99,99% ; MTTR < 15 min (vs ~2h actuel) | M18 |
| O4 | **Conformité** — Architecture auditable et segmentée | Périmètre CDE PCI-DSS réduit de 40% ; conformité DORA Art. 24-27 démontrée | M12 |
| O5 | **Autonomie** — Squads produit end-to-end | 9 squads autonomes alignées sur les bounded contexts DDD | M24 |
| O6 | **Modernisation** — Réduction de la dette technique | Java 21, Spring Boot 3.x, couverture de tests >60%, zéro procédure stockée critique | M24 |

### 1.3 Principes directeurs

1. **Migration iso-fonctionnelle d'abord** — Pas d'ajout de fonctionnalité pendant l'extraction d'un domaine
2. **Valeur incrémentale** — Chaque phase livre de la valeur métier mesurable
3. **Zero downtime** — Aucune interruption de service pour les clients
4. **Conformité by design** — Les exigences PCI-DSS, DORA et RGPD sont intégrées dès la conception
5. **Réversibilité** — Chaque phase dispose d'un plan de rollback testé

---

## 2. Stratégie Strangler Fig détaillée

### 2.1 Principe

Le pattern Strangler Fig (Martin Fowler, 2004/2024) est la seule stratégie compatible avec les contraintes de zero downtime et de conformité réglementaire bancaire. Le monolithe est progressivement "étranglé" par les nouveaux microservices qui absorbent ses responsabilités domaine par domaine.

### 2.2 Architecture de transition

```
                    ┌─────────────────────┐
                    │   CLIENTS / DSP2    │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │   KONG API GATEWAY   │  ← Routage Strangler (% trafic configurable)
                    │   - OAuth2/OIDC      │
                    │   - Rate Limiting     │
                    │   - Analytics API     │
                    └──────────┬──────────┘
                               │
              ┌────────────────▼────────────────┐
              │        ROUTAGE STRANGLER         │
              │  ┌──────────┐    ┌────────────┐  │
              │  │ Route →  │    │ Route →    │  │
              │  │ Micro-   │    │ Monolithe  │  │
              │  │ service  │    │ (legacy)   │  │
              │  └──────────┘    └────────────┘  │
              └─────────────────────────────────┘
                    │                    │
         ┌─────────▼─────────┐  ┌───────▼───────┐
         │  MICROSERVICES    │  │  MONOLITHE    │
         │  (Istio mesh)     │  │  Spring Boot  │
         │  ┌─────┐ ┌─────┐ │  │               │
         │  │Svc A│ │Svc B│ │  │  ┌─────────┐  │
         │  └──┬──┘ └──┬──┘ │  │  │ ACL     │  │
         │     │       │    │  │  │ (Anti-  │  │
         │  ┌──▼───────▼──┐ │  │  │ Corrupt)│  │
         │  │  KAFKA      │◄├──┤  └────┬────┘  │
         │  │  (CDC/Events)│ │  │       │       │
         │  └─────────────┘ │  │  ┌────▼────┐  │
         │                  │  │  │God DB   │  │
         │  ┌─────┐ ┌─────┐│  │  │(Oracle) │  │
         │  │PgSQL│ │PgSQL││  │  └─────────┘  │
         │  │Svc A│ │Svc B││  │               │
         │  └─────┘ └─────┘│  └───────────────┘
         └─────────────────┘
```

### 2.3 Mécanismes clés

| Mécanisme | Rôle | Technologie |
|-----------|------|-------------|
| **API Gateway Strangler** | Route le trafic vers le microservice ou le monolithe selon le domaine et le % de canary | Kong + routes configurables |
| **Anti-Corruption Layer (ACL)** | Traduit les appels entre le monolithe et les microservices, isole les modèles de données | Adaptateurs Java dans le monolithe |
| **Change Data Capture (CDC)** | Synchronise les données entre la God Database et les bases microservices | Debezium (WAL PostgreSQL / Redo Logs Oracle) |
| **Dual-read validation** | Lit depuis les deux sources et compare les résultats avant bascule définitive | Composant de réconciliation custom |
| **Feature flags** | Active/désactive le routage vers un microservice sans redéploiement | LaunchDarkly / Unleash / Spring Feature Flags |

### 2.4 Ordre d'extraction

L'ordre est déterminé par le ratio risque/valeur et les dépendances inter-domaines :

| Ordre | Domaine | Justification | Risque | Valeur |
|-------|---------|---------------|--------|--------|
| 1 | **Notification** | Faible couplage, nature événementielle, exercice d'apprentissage | Faible | Moyenne |
| 2 | **Audit / Traçabilité** | Consommateur pur d'événements, aucune dépendance entrante | Faible | Haute (conformité DORA) |
| 3 | **KYC/AML** | Domaine réglementaire autonome, fréquence de changement élevée | Moyen | Haute |
| 4 | **Référentiel Client** | Données de référence, prérequis pour les domaines suivants | Moyen | Moyenne |
| 5 | **Reporting** | Lecture seule, CQRS naturel, fort bénéfice de découplage | Moyen | Haute |
| 6 | **Paiements** | Domaine à fort volume, bénéfice de scalabilité, PCI-DSS | Élevé | Très haute |
| 7 | **Virements** | Dépend de Paiements, intégrations SWIFT/SEPA | Élevé | Haute |
| 8 | **Crédits** | Complexité métier, scoring, dépend de KYC et Comptes | Élevé | Haute |
| 9 | **Comptes** | Noyau dur du système, extraction en dernier | Très élevé | Critique |
| 10 | **Authentification** | Migration Keycloak, dépend de la stabilisation des autres services | Moyen | Moyenne |

---

## 3. Phases de migration

### Phase 0 — Fondations (M0-M4, 4 mois)

#### Objectifs

- Mettre en place l'infrastructure Kubernetes, le CI/CD, la sécurité et l'observabilité
- Former les équipes aux technologies cibles
- Établir les fondations réglementaires (périmètre CDE, contrats DORA, cartographie procédures stockées)

#### Livrables

| # | Livrable | Responsable | Échéance |
|---|----------|-------------|----------|
| F0.1 | Cluster EKS production (multi-AZ) + cluster non-prod | SRE | M0-M2 |
| F0.2 | Stack observabilité : Prometheus, Grafana, Loki, Tempo, OpenTelemetry | SRE | M0-M3 |
| F0.3 | Kong API Gateway déployé devant le monolithe (mode passthrough initial) | SRE / Architecte | M0-M2 |
| F0.4 | Istio service mesh installé et configuré (mTLS, authorization policies) | SRE | M1-M3 |
| F0.5 | HashiCorp Vault déployé + migration de tous les secrets existants | SRE / RSSI | M0-M3 |
| F0.6 | Pipeline CI/CD GitOps : GitLab CI + ArgoCD + Harbor (scan Trivy, signature Cosign) | DevOps | M0-M3 |
| F0.7 | Kafka (Strimzi) déployé : 3 brokers, Schema Registry, monitoring | SRE | M1-M3 |
| F0.8 | Temporal déployé en HA (3 replicas, persistence PostgreSQL) | SRE | M2-M4 |
| F0.9 | Keycloak déployé et configuré (OIDC, fédération avec l'existant) | SRE / Sécurité | M1-M3 |
| F0.10 | Périmètre CDE PCI-DSS défini et validé par le QSA | RSSI / QSA | M0-M2 |
| F0.11 | Audit contractuel AWS pour conformité DORA Art. 28-30 | Conformité / Juridique | M0-M1 |
| F0.12 | Register of Information (registre tiers ICT DORA) | Conformité | M0-M2 |
| F0.13 | Cartographie exhaustive des ~200 procédures stockées | Tech Lead / Experts métier | M0-M3 |
| F0.14 | Plan de formation 3-6 mois : K8s, Kafka, DDD, microservices, Temporal | RH / DSI | M0 (lancement) |
| F0.15 | OPA/Gatekeeper + Falco déployés (admission control, runtime security) | SRE / RSSI | M2-M4 |
| F0.16 | Instrumentation OpenTelemetry du monolithe existant (tracing distribué) | Dev / SRE | M2-M4 |
| F0.17 | Suite de tests de non-régression E2E sur le monolithe (baseline) | QA | M0-M4 |
| F0.18 | Budget de migration validé et sanctuarisé par la direction | DSI / FinOps | M0 |

#### Critères GO/NO-GO Phase 0 → Phase 1

| # | Critère | Validation |
|---|---------|------------|
| G0.1 | Cluster EKS production opérationnel, multi-AZ, monitoring actif | SRE |
| G0.2 | Kong API Gateway en production devant le monolithe (0% rerouting) | SRE |
| G0.3 | Stack observabilité fonctionnelle (Prometheus, Grafana, Loki, Tempo) | SRE |
| G0.4 | Vault opérationnel, tous les secrets migrés, rotation automatique active | RSSI |
| G0.5 | Pipeline CI/CD GitOps fonctionnel de bout en bout (build → scan → push → deploy) | DevOps |
| G0.6 | Kafka opérationnel avec monitoring (consumer lag, partition health) | SRE |
| G0.7 | Périmètre CDE validé par le QSA | RSSI |
| G0.8 | Formation K8s démarrée, ≥50% des développeurs certifiés CKAD ou équivalent | RH |
| G0.9 | Budget validé par la direction | DSI |
| G0.10 | Cartographie procédures stockées complétée à ≥80% | Tech Lead |
| G0.11 | Tests de non-régression E2E couvrant ≥70% des parcours critiques | QA |

#### Durée : 4 mois
#### Équipe : 3 SRE, 2 DevOps, 1 Architecte, 1 RSSI, 1 QA Lead, 1 DBA, experts métier (temps partiel)
#### Risques principaux : RO-01 (compétences), RS-04 (secrets), RS-01 (CDE), RS-02 (DORA tiers)

---

### Phase 1 — Pilote : Service Notification (M4-M7, 3 mois)

#### Objectifs

- Extraire le premier microservice (Notification) comme exercice d'apprentissage collectif
- Valider l'ensemble de la chaîne : développement, CI/CD, déploiement K8s, observabilité, opérations
- Capitaliser les leçons apprises pour les phases suivantes

#### Périmètre fonctionnel

- Notifications email, SMS, push, courrier
- Consommation d'événements Kafka (PaiementEffectué, CompteOuvert, VirementOrdonné, etc.)
- Gestion des préférences de notification client
- Templates et routage multi-canal

#### Livrables

| # | Livrable | Responsable | Échéance |
|---|----------|-------------|----------|
| F1.1 | Microservice notification-service (Spring Boot 3.x, Java 21) | Squad Notification | M4-M6 |
| F1.2 | Base PostgreSQL dédiée (préférences, historique, templates) | DBA / Dev | M4-M5 |
| F1.3 | Topics Kafka : `notification.demande`, `notification.statut` | Dev / Architecte | M4-M5 |
| F1.4 | ACL dans le monolithe : `NotificationService` émet des événements Kafka au lieu d'exécuter directement | Dev monolithe | M4-M6 |
| F1.5 | Routage Kong : 100% du trafic notification vers le microservice | SRE | M6-M7 |
| F1.6 | Dashboards Grafana : SLI/SLO notification-service (latence p99, taux d'erreur, throughput) | SRE | M5-M6 |
| F1.7 | Runbook opérationnel notification-service | SRE / Dev | M6 |
| F1.8 | Tests de charge (baseline performance) | QA / SRE | M6 |
| F1.9 | Documentation API (OpenAPI 3.x) | Dev | M5 |
| F1.10 | Rétrospective Phase 1 et mise à jour du plan de transformation | PMO / Architecte | M7 |

#### Critères GO/NO-GO Phase 1 → Phase 2

| # | Critère | Validation |
|---|---------|------------|
| G1.1 | notification-service en production, 100% du trafic routé, monolithe notification désactivé | SRE |
| G1.2 | SLA respecté : disponibilité ≥99,9%, latence p99 <500ms | SRE |
| G1.3 | Zéro régression fonctionnelle constatée (tests E2E passent) | QA |
| G1.4 | Observabilité fonctionnelle : traces distribuées monolithe ↔ notification-service | SRE |
| G1.5 | Processus d'incident management adapté et testé sur un incident simulé | SRE |
| G1.6 | Rétrospective conduite, leçons documentées, plan mis à jour | PMO |

#### Durée : 3 mois
#### Équipe : 1 squad (4-5 dev), 1 SRE, 1 QA, architecte (support)
#### Risques principaux : RO-01 (compétences, premier service), RT-04 (latence)

---

### Phase 2 — Services non-critiques (M7-M14, 7 mois)

#### Objectifs

- Extraire 4 domaines non-critiques en parallèle (2 à la fois) : Audit, KYC/AML, Référentiel Client, Reporting
- Mettre en place le CDC Debezium pour la synchronisation des données
- Démarrer la décomposition de la God Database

#### Sous-phase 2A — Audit + KYC/AML (M7-M11, 4 mois)

**Audit/Traçabilité :**
- Consommateur pur d'événements Kafka (piste d'audit distribuée)
- Base PostgreSQL dédiée (événements d'audit, retention 10 ans)
- Conformité DORA Art. 17-23 (reporting d'incidents)
- Intégration OpenTelemetry pour la corrélation traces ↔ événements d'audit

**KYC/AML :**
- Extraction du domaine KYC : vérification d'identité, screening sanctions, PEP, détection de fraude
- Intégration REST avec le fournisseur KYC/AML externe (API wrapper)
- CDC Debezium sur les tables KYC de la God Database → base PostgreSQL KYC dédiée
- Screening continu (batch + temps réel) via Kafka

#### Sous-phase 2B — Référentiel Client + Reporting (M10-M14, 4 mois, chevauchement 1 mois)

**Référentiel Client :**
- Données client, produits, tarifs, agences/réseau
- API gRPC interne (données de référence consommées par tous les autres services)
- CDC Debezium sur les tables référentielles → base PostgreSQL dédiée
- Cache Caffeine/Redis pour les données fréquemment consultées

**Reporting :**
- Architecture CQRS : base de lecture dénormalisée alimentée par événements Kafka
- Migration des jobs de reporting réglementaire (COREP, FINREP, FATCA, CRS) vers K8s CronJobs
- Remplacement des requêtes SQL 10+ jointures par des projections événementielles
- ETL Data Warehouse maintenu via Kafka Connect (remplacement progressif de Talend)

#### Livrables Phase 2

| # | Livrable | Sous-phase |
|---|----------|------------|
| F2.1 | audit-service + base PostgreSQL + topics Kafka audit.* | 2A |
| F2.2 | kyc-service + base PostgreSQL + CDC Debezium tables KYC | 2A |
| F2.3 | API wrapper fournisseur KYC/AML externe | 2A |
| F2.4 | referentiel-service + base PostgreSQL + CDC Debezium tables ref. | 2B |
| F2.5 | reporting-service + base CQRS lecture + CronJobs K8s | 2B |
| F2.6 | 4 dashboards Grafana SLI/SLO (1 par service) | 2A-2B |
| F2.7 | Debezium déployé et opérationnel (monitoring WAL, consumer lag) | 2A |
| F2.8 | Jobs de réconciliation automatisés (God DB ↔ bases microservices) | 2A-2B |
| F2.9 | Dual-read validation sur les domaines migrés | 2A-2B |
| F2.10 | 4 runbooks opérationnels | 2A-2B |

#### Critères GO/NO-GO Phase 2 → Phase 3

| # | Critère | Validation |
|---|---------|------------|
| G2.1 | 4 microservices en production, trafic routé à 100%, modules monolithe désactivés | SRE |
| G2.2 | CDC Debezium stable en production (consumer lag <30s, zéro perte de données sur 30 jours) | SRE / DBA |
| G2.3 | Jobs de réconciliation : 0 écart constaté sur 14 jours consécutifs | DBA |
| G2.4 | Reporting réglementaire validé par la Conformité (résultats identiques à l'ancien système) | Conformité |
| G2.5 | Screening KYC/AML fonctionnel (listes sanctions, PEP) validé par la Conformité | Conformité |
| G2.6 | Tests de charge validés pour chaque service (performance ≥ baseline monolithe) | QA / SRE |
| G2.7 | Chaos engineering : injection de pannes réseau/pod sur les 4 services, récupération automatique | SRE |
| G2.8 | Processus d'incident management validé sur un incident réel ou simulé multi-service | SRE |

#### Durée : 7 mois
#### Équipe : 2 squads (4-5 dev chacune), 2 SRE, 2 QA, 1 DBA, 1 architecte
#### Risques principaux : RT-01 (données), RT-05 (CDC Debezium), RS-05 (fuite PII/PCI via CDC), RS-06 (RGPD droit à l'oubli)

---

### Phase 3 — Services critiques PCI-DSS (M14-M21, 7 mois)

#### Objectifs

- Extraire les 3 domaines critiques du coeur transactionnel : Paiements, Virements, Crédits
- Implémenter les Sagas orchestrées Temporal pour les transactions distribuées
- Segmenter le namespace CDE PCI-DSS et valider avec le QSA

#### Sous-phase 3A — Paiements (M14-M17, 3 mois)

- Extraction du domaine Paiements : CB/débit, prélèvements, chèques, autorisations
- Namespace K8s `cde` dédié avec isolation réseau (Cilium deny-all, Istio authorization policies)
- Tokenisation des données carte (PAN, CVV) via Vault Transit Engine
- Sagas Temporal : SagaPaiementCB, SagaPrélèvement
- Intégration avec le système de paiement national (SEPA/TARGET2) via API wrapper
- Tests de charge : latence autorisation CB <100ms p99

#### Sous-phase 3B — Virements (M16-M19, 3 mois, chevauchement 1 mois)

- Extraction du domaine Virements : SEPA SCT, SDD, SWIFT/international, SCT Inst
- Saga Temporal : SagaVirementSEPA, SagaVirementSWIFT (avec compensation)
- API wrapper SWIFT Alliance (MQ Series / ISO 20022) — coordination mainframe anticipée en Phase 0
- Tests de non-régression sur les messages ISO 20022

#### Sous-phase 3C — Crédits (M18-M21, 3 mois, chevauchement 1 mois)

- Extraction du domaine Crédits : scoring, simulation, octroi, suivi, recouvrement
- Saga Temporal : SagaOctoiCredit (5+ étapes : scoring, vérification KYC, validation, déblocage fonds)
- Intégration scoring externe (Bureau de crédit) via API wrapper
- Réécriture des procédures stockées de calcul d'intérêts en Java (tests golden master)
- Migration du job batch EOD crédits vers K8s CronJob/Spring Cloud Task

#### Livrables Phase 3

| # | Livrable | Sous-phase |
|---|----------|------------|
| F3.1 | paiement-service dans namespace `cde` + tokenisation PAN/CVV | 3A |
| F3.2 | Sagas Temporal : SagaPaiementCB, SagaPrélèvement | 3A |
| F3.3 | virement-service + API wrappers SWIFT/SEPA | 3B |
| F3.4 | Sagas Temporal : SagaVirementSEPA, SagaVirementSWIFT | 3B |
| F3.5 | credit-service + migration procédures stockées calcul intérêts | 3C |
| F3.6 | Saga Temporal : SagaOctoiCredit | 3C |
| F3.7 | Segmentation CDE validée par QSA (network policies, mTLS, audit logging) | 3A |
| F3.8 | Tests de charge iso-production pour les 3 services critiques | 3A-3C |
| F3.9 | Pen test spécifique sur le namespace CDE | 3A |
| F3.10 | Jobs batch EOD migrés vers K8s (crédits, réconciliation paiements) | 3B-3C |
| F3.11 | Procédure de war room pour les cutover critiques | 3A |
| F3.12 | Tests DORA de résilience : perte broker Kafka, crash Temporal, partition réseau | 3B |

#### Critères GO/NO-GO Phase 3 → Phase 4

| # | Critère | Validation |
|---|---------|------------|
| G3.1 | 3 services critiques en production, 100% du trafic routé | SRE |
| G3.2 | Sagas Temporal : taux de succès ≥99,99%, compensations testées et fonctionnelles | Dev / SRE |
| G3.3 | Audit PCI-DSS du namespace CDE validé par le QSA | RSSI / QSA |
| G3.4 | Zéro perte de transaction financière sur 30 jours (réconciliation automatisée) | DBA / Conformité |
| G3.5 | API DSP2 : disponibilité ≥99,99%, tests de non-régression API passent (contract testing) | Conformité / QA |
| G3.6 | Latence autorisation CB p99 <100ms | SRE |
| G3.7 | Pen test CDE : aucune vulnérabilité critique ou haute non corrigée | RSSI |
| G3.8 | Tests de résilience DORA exécutés et documentés | SRE / RSSI |
| G3.9 | Jobs batch EOD fonctionnels, résultats identiques à l'ancien système sur 14 jours | DBA / Métier |
| G3.10 | Procédures stockées critiques réécrites en Java, validées par les experts métier | Tech Lead |

#### Durée : 7 mois
#### Équipe : 3 squads (5 dev chacune), 3 SRE, 3 QA, 2 DBA, 1 architecte, experts métier, QSA (ponctuel)
#### Risques principaux : RT-01 (données), RT-02 (transactions distribuées), RT-03 (procédures stockées), RS-01 (CDE), RB-01 (interruption service), RB-03 (API DSP2), RT-06 (Temporal SPOF)

---

### Phase 4 — Consolidation et décommissionnement (M21-M24, 3 mois)

#### Objectifs

- Extraire les derniers domaines : Comptes (noyau dur), Authentification
- Décommissionner le monolithe et la God Database Oracle
- Stabiliser l'architecture cible et optimiser les coûts

#### Livrables

| # | Livrable | Responsable | Échéance |
|---|----------|-------------|----------|
| F4.1 | compte-service (domaine le plus risqué : ouverture, clôture, soldes, relevés, multi-devises) | Squad Comptes | M21-M23 |
| F4.2 | Saga Temporal : SagaOuvertureCompte | Dev | M21-M23 |
| F4.3 | Migration authentification vers Keycloak (OIDC, JWT stateless, fin sessions HTTP) | SRE / Sécurité | M22-M24 |
| F4.4 | Décommissionnement ACL monolithe | Architecte | M23-M24 |
| F4.5 | Décommissionnement God Database Oracle (après dual-read validation 30 jours) | DBA | M23-M24 |
| F4.6 | Arrêt du monolithe (suppression serveurs/VM) | SRE / Ops | M24 |
| F4.7 | Optimisation FinOps : right-sizing K8s, suppression infra legacy | SRE / FinOps | M24 |
| F4.8 | Documentation d'architecture finale (C4, ADR, runbooks complets) | Architecte / Tech Writer | M24 |
| F4.9 | Transfert de compétences complet aux squads (fin de l'accompagnement externe) | Architecte / RH | M24 |
| F4.10 | Audit PCI-DSS final sur l'architecture microservices complète | QSA | M24 |

#### Critères GO de décommissionnement du monolithe

| # | Critère | Validation |
|---|---------|------------|
| G4.1 | 100% des domaines fonctionnels migrés et routés vers les microservices | Architecte / SRE |
| G4.2 | God Database : 0 requête en provenance du monolithe sur 30 jours | DBA |
| G4.3 | Dual-read validation : 0 écart sur 30 jours pour le domaine Comptes | DBA |
| G4.4 | Tous les jobs batch EOD migrés et validés sur 30 jours | DBA / Métier |
| G4.5 | Audit PCI-DSS final réussi | RSSI / QSA |
| G4.6 | Procédure de restauration de la God Database testée (plan de dernier recours) | DBA |
| G4.7 | Validation formelle métier (MOA) pour chaque domaine | Métier |

#### Durée : 3 mois
#### Équipe : 2 squads, 2 SRE, 2 QA, 1 DBA, 1 architecte
#### Risques principaux : RT-01 (données Comptes = noyau dur), RB-01 (interruption), RP-02 (dérive planning)

---

## 4. Plan de données — Décomposition progressive de la God Database

### 4.1 Stratégie en 3 étapes

```
  Étape 1 (Phase 0-1)          Étape 2 (Phase 2-3)         Étape 3 (Phase 4)
  ─────────────────────       ─────────────────────       ─────────────────────
  ┌───────────────────┐       ┌───────────────────┐       
  │   GOD DATABASE    │       │   GOD DATABASE    │       ┌─ PgSQL Comptes
  │   Oracle (~500    │       │   (réduite)       │       ├─ PgSQL Paiements
  │   tables)         │       │   Comptes + Auth  │       ├─ PgSQL Virements
  │                   │       │                   │       ├─ PgSQL Crédits
  │   Debezium CDC ──►│       │   Debezium CDC ──►│       ├─ PgSQL KYC
  │   → Kafka         │       │   → Kafka         │       ├─ PgSQL Référentiel
  │                   │       │                   │       ├─ PgSQL Reporting (RO)
  └───────────────────┘       └───────┬───────────┘       ├─ PgSQL Notification
                                      │                   ├─ PgSQL Audit
  + PgSQL Notification        + PgSQL KYC                 └─ PgSQL Auth (Keycloak)
                              + PgSQL Référentiel
                              + PgSQL Reporting           GOD DATABASE Oracle
                              + PgSQL Paiements             → DÉCOMMISSIONNÉE
                              + PgSQL Virements
                              + PgSQL Crédits
```

### 4.2 Règles de décomposition

| Règle | Description |
|-------|-------------|
| **Outbox Pattern** | Chaque microservice écrit l'événement dans une table outbox dans la même transaction que les données métier. Debezium lit la table outbox. |
| **Identifiants distribués** | Remplacement des séquences Oracle partagées par UUID v7 (triables, compatibles index B-tree) |
| **Clés étrangères** | Suppression des FK inter-domaines. Intégrité maintenue par événements et réconciliation. |
| **Procédures stockées** | Réécriture en Java. Priorisées par criticité : calcul intérêts > réconciliation > reporting |
| **Données de référence** | Service Référentiel expose une API gRPC. Cache local Caffeine (TTL 5min) dans les services consommateurs. |

### 4.3 Matrice tables × domaines (extrait)

| Tables (groupes) | Domaine cible | Phase migration | Complexité |
|-------------------|---------------|-----------------|------------|
| ACCOUNT, BALANCE, STATEMENT | Comptes | Phase 4 | Très haute |
| PAYMENT, AUTHORIZATION, CARD_TRANSACTION | Paiements | Phase 3A | Haute |
| TRANSFER, SEPA_BATCH, SWIFT_MSG | Virements | Phase 3B | Haute |
| CREDIT, LOAN, SCORING, AMORTIZATION | Crédits | Phase 3C | Haute |
| CLIENT, ADDRESS, CONTACT, PRODUCT, TARIFF | Référentiel | Phase 2B | Moyenne |
| KYC_CHECK, SANCTION_SCREENING, PEP_CHECK | KYC/AML | Phase 2A | Moyenne |
| REPORT_*, REGULATORY_SUBMISSION | Reporting | Phase 2B | Moyenne |
| NOTIFICATION_LOG, TEMPLATE, PREFERENCE | Notification | Phase 1 | Faible |
| AUDIT_TRAIL, EVENT_LOG | Audit | Phase 2A | Faible |

---

## 5. Gestion du changement

### 5.1 Plan de formation

| Formation | Public | Durée | Échéance | Format |
|-----------|--------|-------|----------|--------|
| Kubernetes fondamentaux (CKAD) | Développeurs (20) | 5 jours | M0-M3 | Formation certifiante + labs |
| Kafka : patterns event-driven | Développeurs + Architectes | 3 jours | M1-M3 | Workshop + katas |
| DDD : bounded contexts et event storming | Développeurs + Métier | 2 jours | M0-M2 | Atelier collaboratif |
| Istio service mesh | SRE + Dev seniors | 2 jours | M1-M3 | Lab hands-on |
| Temporal : workflow-as-code | Développeurs | 2 jours | M2-M4 | Workshop + PoC |
| Observabilité distribuée (OTel, Grafana) | SRE + Développeurs | 2 jours | M0-M3 | Lab |
| PCI-DSS v4 pour Kubernetes | SRE + RSSI + Architecte | 1 jour | M0-M1 | Formation QSA |
| GitOps (ArgoCD, Helm, Kustomize) | DevOps + Dev | 2 jours | M1-M3 | Workshop |
| Sécurité container (Vault, Trivy, OPA) | SRE + Dev | 2 jours | M1-M3 | Lab |

### 5.2 Accompagnement

| Dispositif | Description | Durée |
|------------|-------------|-------|
| **Coaching architecture distribuée** | Consultant senior externe, 2j/sem | M0-M12 |
| **Pair programming** | Rotation entre squads pendant les premières extractions | M4-M14 |
| **Guildes techniques** | Communautés de pratique : Kafka Guild, K8s Guild, DDD Guild — réunion bi-mensuelle | Continu |
| **Champions techniques** | 1 early adopter par squad, relais de la transformation | M0-M24 |
| **Office hours architecture** | Créneau hebdo de Q&A avec l'architecte solution | M0-M24 |

### 5.3 Communication

| Cible | Canal | Fréquence | Contenu |
|-------|-------|-----------|---------|
| Direction (DSI, DG) | Comité de pilotage | Mensuel | Avancement, budget, risques, GO/NO-GO |
| Managers | Newsletter migration | Bi-mensuel | Progrès, prochaines étapes, besoins |
| Équipes techniques | Demo & Tell | Bi-mensuel | Démonstration des services migrés, retours d'expérience |
| Métier (MOA) | Comité fonctionnel | Mensuel | Validation fonctionnelle, planning impacts |
| Conformité / RSSI | Comité sécurité | Mensuel | Conformité PCI-DSS/DORA, audits, incidents |

### 5.4 Transformation organisationnelle

| Étape | Description | Échéance |
|-------|-------------|----------|
| **Organisation initiale** | Équipe projet migration + squads fonctionnelles existantes | M0 |
| **Squads pilote** | Création de la squad Notification (1ère squad microservices) | M4 |
| **Extension squads** | 4 squads supplémentaires alignées sur les domaines Phase 2-3 | M7-M14 |
| **Organisation cible** | 9 squads produit autonomes (you build it, you run it) + équipe plateforme SRE | M24 |

---

## 6. Critères de succès et KPI par phase

### 6.1 KPI transverses (toutes phases)

| KPI | Cible | Mesure |
|-----|-------|--------|
| Disponibilité globale | ≥99,99% (SLA) | Prometheus / Grafana |
| Incidents P1 liés à la migration | 0 | PagerDuty / ServiceNow |
| Écarts de réconciliation données | 0 sur 14 jours glissants | Jobs de réconciliation |
| Couverture de tests automatisés | ≥60% (cible M24) | SonarQube / JaCoCo |
| Vulnérabilités critiques/hautes non corrigées | 0 | Trivy / SonarQube |
| Consumer lag Kafka | <30s (services non-critiques), <5s (services critiques) | Prometheus / Grafana |

### 6.2 KPI par phase

| Phase | KPI spécifiques |
|-------|----------------|
| **Phase 0** | 100% secrets migrés vers Vault ; Stack observabilité opérationnelle ; ≥50% dev formés K8s |
| **Phase 1** | notification-service : latence p99 <500ms, disponibilité ≥99,9%, 0 régression |
| **Phase 2** | 4 services en production ; CDC Debezium stable ; Reporting réglementaire validé |
| **Phase 3** | 3 services critiques en production ; Sagas Temporal taux succès ≥99,99% ; PCI-DSS CDE validé QSA ; API DSP2 disponibilité ≥99,99% |
| **Phase 4** | Monolithe décommissionné ; God Database arrêtée ; Coût infra cible atteint |

---

## 7. Plan de rollback par phase

### 7.1 Principe général

Chaque extraction de domaine suit un processus de bascule réversible :

```
1. Canary 1%  →  2. Canary 10%  →  3. Canary 50%  →  4. Full 100%  →  5. Décommission
   (1 jour)        (3 jours)         (1 semaine)       (2 semaines)     module monolithe
                                                                         (après 30j stable)
```

À chaque palier, le rollback consiste à reconfigurer la route Kong pour renvoyer 100% du trafic vers le monolithe.

### 7.2 Rollback par phase

| Phase | Stratégie de rollback | Temps de rollback | Données |
|-------|----------------------|-------------------|---------|
| **Phase 0** | N/A (fondations, pas de migration de trafic) | N/A | N/A |
| **Phase 1** | Route Kong → monolithe NotificationService | <5 min (config Kong) | Messages en queue Kafka rejoués après rollback |
| **Phase 2** | Route Kong → monolithe par domaine + CDC inverse | <10 min (config Kong) + CDC catch-up <1h | Dual-read actif = données synchronisées en permanence |
| **Phase 3** | Route Kong → monolithe + annulation Sagas Temporal en cours | <10 min (routage) + <30 min (sagas en cours compensées) | Sagas Temporal : compensations automatiques. CDC bidirectionnel maintenu. |
| **Phase 4** | **Rollback de dernier recours** : restauration God Database depuis backup PITR + redéploiement monolithe | <4h (restauration DB + déploiement) | RPO <1 min (PITR), backup God Database maintenu 90 jours post-décommissionnement |

### 7.3 Conditions de déclenchement du rollback

| Seuil | Action |
|-------|--------|
| Taux d'erreur >1% pendant >5 min | Alerte automatique, investigation |
| Taux d'erreur >5% pendant >2 min | Rollback automatique (ArgoCD auto-rollback) |
| Incident P1 non résolu en 15 min | Rollback manuel décision SRE Lead |
| Écart de réconciliation données >0 | Rollback immédiat + investigation |

---

## 8. Gouvernance de la transformation

### 8.1 Structure de gouvernance

```
┌─────────────────────────────────────────────────────────┐
│              COMITÉ DE PILOTAGE (COPIL)                  │
│  Sponsor: DSI/CTO                                       │
│  Membres: RSSI, Conformité, PMO, Architecte, SRE Lead  │
│  Fréquence: Mensuel                                     │
│  Décisions: GO/NO-GO de phase, arbitrage budget/scope   │
└────────────────────────┬────────────────────────────────┘
                         │
          ┌──────────────┼──────────────┐
          │              │              │
┌─────────▼──────┐ ┌─────▼──────┐ ┌─────▼──────────┐
│ COMITÉ TECH    │ │ COMITÉ     │ │ COMITÉ         │
│ ARCHITECTURE   │ │ SÉCURITÉ   │ │ FONCTIONNEL    │
│                │ │            │ │                │
│ Architecte,   │ │ RSSI, QSA, │ │ MOA, Product   │
│ Tech Leads,   │ │ DPO,       │ │ Owners,        │
│ SRE Lead      │ │ Conformité │ │ Métier         │
│               │ │            │ │                │
│ Bi-mensuel    │ │ Mensuel    │ │ Mensuel        │
└───────────────┘ └────────────┘ └────────────────┘
```

### 8.2 Rôles clés

| Rôle | Responsabilité | Personne |
|------|----------------|----------|
| **Sponsor exécutif** | Arbitrage stratégique, budget, escalade direction | DSI/CTO |
| **PMO Migration** | Planning, suivi, reporting, facilitation COPIL | À nommer |
| **Architecte solution** | Cohérence technique, ADR, revues d'architecture | À nommer |
| **SRE Lead** | Plateforme K8s, observabilité, incidents, on-call | À nommer |
| **Product Owner Migration** | Priorisation backlog migration, périmètre par phase | À nommer |
| **RSSI** | Conformité PCI-DSS, DORA, sécurité globale | En place |
| **DPO** | Conformité RGPD, cartographie PII, droit à l'oubli | En place |

### 8.3 Processus d'escalade

| Niveau | Problème | Escalade vers | Délai |
|--------|----------|---------------|-------|
| 1 | Blocage technique (sprint) | Tech Lead → Architecte | 24h |
| 2 | Risque planning/budget | PMO → COPIL | 48h |
| 3 | Risque conformité/sécurité | RSSI → COPIL (session extraordinaire) | 24h |
| 4 | Risque business (SLA, incident) | SRE Lead → DSI (war room) | Immédiat |

### 8.4 Cadence des revues

| Revue | Fréquence | Participants |
|-------|-----------|--------------|
| Stand-up migration | Quotidien | Squads actives + SRE |
| Revue architecture | Bi-mensuel | Architecte + Tech Leads |
| Revue risques | Bi-mensuel | PMO + Risk owners |
| COPIL | Mensuel | Voir structure ci-dessus |
| Rétrospective de phase | Fin de chaque phase | Toutes les parties prenantes |
| Revue budgétaire FinOps | Mensuel | DSI + FinOps + SRE |
| Audit PCI-DSS CDE | Annuel (ou à chaque changement majeur) | QSA + RSSI |

---

## 9. Timeline Gantt (texte)

```
Mois:  M0  M1  M2  M3  M4  M5  M6  M7  M8  M9  M10 M11 M12 M13 M14 M15 M16 M17 M18 M19 M20 M21 M22 M23 M24
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │
PHASE 0 — FONDATIONS
[======EKS+Obs=====]
[====Kong+Istio====]
[=====Vault========]
[======CI/CD=======]
[=======Kafka======]
[========Temporal======]
[==CDE PCI-DSS==]
[=====Formation continue============================================================>
[===Cartographie ProcStock===]
[====Tests E2E baseline=====]
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │
PHASE 1 — PILOTE NOTIFICATION        GO/NO-GO
                    [===Notification-service===]
                    [===ACL monolithe===]
                        [=Canary=][Full]
                                  [Rétro]
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │
PHASE 2 — SERVICES NON-CRITIQUES                GO/NO-GO
                                [====Audit-service====]
                                [====KYC-service======]
                                [=====Debezium CDC====]
                                            [===Référentiel-service===]
                                            [===Reporting-service=====]
                                            [===Réconciliation========]
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │
PHASE 3 — SERVICES CRITIQUES PCI-DSS                                   GO/NO-GO
                                                                [===Paiement-service===]
                                                                [==CDE namespace+QSA==]
                                                                    [===Virement-service===]
                                                                    [===SWIFT wrapper======]
                                                                        [===Crédit-service=====]
                                                                        [=Proc stockées Java==]
                                                                            [==Sagas Temporal==]
                                                                            [=Chaos eng DORA=]
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │
PHASE 4 — CONSOLIDATION                                                                    GO DÉCOMMISSION
                                                                                    [==Compte-service==]
                                                                                        [=Auth Keycloak=]
                                                                                            [=Décommission=]
                                                                                            [=monolithe+DB=]
                                                                                                [FinOps]
                                                                                                [Audit final]
       │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │   │

JALONS CLÉS :
  M0  : Lancement Phase 0 — Kick-off transformation
  M4  : GO/NO-GO Phase 0→1 — Fondations validées
  M7  : GO/NO-GO Phase 1→2 — Pilote Notification réussi
  M14 : GO/NO-GO Phase 2→3 — 4 services non-critiques en production
  M21 : GO/NO-GO Phase 3→4 — 3 services critiques en production, PCI-DSS validé
  M24 : Monolithe décommissionné — Transformation terminée
```

---

## 10. Synthèse des risques par phase

| Phase | Risques critiques (≥16) | Risques hauts (10-15) | Mitigations clés |
|-------|------------------------|----------------------|------------------|
| **Phase 0** | RO-01 (compétences), RS-01 (CDE), RS-02 (DORA tiers) | RS-04 (secrets), RP-01 (budget) | Formation, périmètre CDE, audit contrats AWS, Vault |
| **Phase 1** | — | RT-04 (latence), RO-02 (observabilité) | Tests de charge, stack observabilité prête |
| **Phase 2** | RT-01 (données), RT-03 (proc stockées) | RT-05 (CDC), RS-05 (fuite PII), RS-06 (RGPD) | Réconciliation, Debezium WAL, filtrage colonnes sensibles |
| **Phase 3** | RT-01 (données) | RT-02 (transactions), RS-03 (surface attaque), RT-06 (Temporal), RB-01 (interruption), RB-03 (DSP2) | Sagas Temporal, canary, pen test CDE, chaos eng, war room |
| **Phase 4** | — | RB-01 (interruption Comptes), RP-02 (planning) | Dual-read 30j, backup God DB 90j, rollback testé |

---

## Annexe A : Budget estimatif

| Poste | Estimation annuelle | Notes |
|-------|-------------------|-------|
| Infrastructure K8s (EKS + composants) | $170K-$290K/an | Multi-AZ, composants managés et OSS |
| Formation et accompagnement | $150K-$250K | Certifications, consulting, coaching |
| Recrutement (3 SRE seniors) | $250K-$350K/an | Coût chargé |
| Surcoût cohabitation (double infra) | $100K-$200K/an | Pendant 18-24 mois |
| Licences (Kong Enterprise, si retenu) | $50K-$100K/an | Optionnel — OSS possible |
| **Total sur 24 mois** | **$1.2M-$2.4M** | Hors masse salariale dev existante |

Le surcoût total de la migration est estimé à **1,5x-2,5x** le coût annuel de maintenance du monolithe pendant la période de transition.

## Annexe B : Sources

- Analyses internes : contexte-metier.md, analyse-existant.md, options-solution.md, analyse-risques.md
- Martin Fowler, *Strangler Fig Application*, 2024
- Ian Cartwright, Rob Horn, James Lewis, *Patterns of Legacy Displacement*
- PCI DSS v4.0.1, PCI Security Standards Council
- DORA (EU) 2022/2554
- RGPD (EU) 2016/679
