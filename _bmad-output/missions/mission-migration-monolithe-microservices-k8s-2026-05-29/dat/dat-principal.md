---
title: "Dossier d'Architecture Technique (DAT) — Migration Monolithe Bancaire vers Microservices Kubernetes"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-dat-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
version: "1.0"
classification: "Confidentiel — Diffusion restreinte"
---

# Dossier d'Architecture Technique (DAT)

## Migration du Monolithe Bancaire Java vers une Architecture Microservices sur Kubernetes

---

# 1. Introduction

## 1.1 Objet du document

Ce Dossier d'Architecture Technique (DAT) décrit l'architecture cible pour la migration du monolithe bancaire Java Spring Boot vers une architecture microservices déployée sur Amazon EKS (Kubernetes). Il constitue le référentiel technique de décision pour l'ensemble des parties prenantes du projet.

Ce document consolide les analyses suivantes :
- Analyse du contexte métier
- Analyse du système existant
- Options de solution (architecture applicative)
- Options d'intégration
- Options de sécurité
- Options d'infrastructure
- Options d'architecture de données
- Analyse des risques

## 1.2 Périmètre

Le DAT couvre la migration de l'intégralité du monolithe bancaire (9 domaines fonctionnels identifiés) vers 9 microservices autonomes, incluant :

- L'architecture applicative (décomposition en services, communication, patterns)
- L'architecture d'intégration (Kafka, CDC, API Gateway, legacy)
- L'architecture technique (Kubernetes EKS, Istio, CI/CD, observabilité)
- L'architecture de sécurité (Zero Trust, PCI-DSS, IAM, secrets)
- L'architecture de données (Database per Service, CQRS, CDC, governance)
- L'exploitation et la conformité réglementaire

**Hors périmètre** : refonte du front-end, migration du Core Banking mainframe, refonte du Data Warehouse.

## 1.3 Documents de référence

| Réf. | Document | Version |
|------|----------|---------|
| REF-01 | PCI DSS v4.0.1 | Mars 2025 |
| REF-02 | DORA — Regulation (EU) 2022/2554 | Janvier 2025 |
| REF-03 | RGPD — Regulation (EU) 2016/679 | Mai 2018 |
| REF-04 | Martin Fowler — Strangler Fig Application | 2024 |
| REF-05 | Cartwright, Horn, Lewis — Patterns of Legacy Displacement | 2024 |
| REF-06 | 12-Factor App | — |
| REF-07 | NIST Zero Trust Architecture SP 800-207 | — |
| REF-08 | NIST Risk Management Framework SP 800-37 | — |

## 1.4 Glossaire

| Terme | Définition |
|-------|-----------|
| ACL | Anti-Corruption Layer — couche d'isolation entre le legacy et les nouveaux services |
| CDE | Cardholder Data Environment — périmètre PCI-DSS contenant les données de carte |
| CDC | Change Data Capture — capture des changements en base de données |
| CQRS | Command Query Responsibility Segregation — séparation des modèles d'écriture et de lecture |
| CTPP | Critical Third-Party Provider — fournisseur tiers ICT critique au sens de DORA |
| DDD | Domain-Driven Design — conception pilotée par le domaine métier |
| EOD | End of Day — traitements de fin de journée |
| mTLS | Mutual TLS — authentification mutuelle par certificats |
| PAN | Primary Account Number — numéro de carte bancaire |
| PCA/PRA | Plan de Continuité/Reprise d'Activité |
| QSA | Qualified Security Assessor — auditeur PCI-DSS |
| SEPA SCT | Single Euro Payments Area — SEPA Credit Transfer |
| SDD | SEPA Direct Debit |
| DSP2/PSD2 | Directive sur les Services de Paiement (2e révision) |
| AISP | Account Information Service Provider |
| PISP | Payment Initiation Service Provider |
| COREP/FINREP | Common Reporting / Financial Reporting — reporting prudentiel et financier |
| ACPR | Autorité de Contrôle Prudentiel et de Résolution |
| WAL | Write-Ahead Log — journal de transactions PostgreSQL |
| SBOM | Software Bill of Materials — nomenclature logicielle |

---

# 2. Contexte et objectifs

## 2.1 Objectifs business

### Agilité et time-to-market
- Passage d'un cycle de release trimestriel/mensuel à du déploiement continu (plusieurs fois par jour)
- Alignement équipe/domaine métier (squads produit autonomes : paiements, crédit, KYC, reporting)
- Expérimentation accélérée via feature flags et canary releases

### Scalabilité
- Scaling horizontal granulaire par service (ex. : moteur de pricing en période de volatilité)
- Exploitation du HPA (Horizontal Pod Autoscaler) et cluster autoscaler Kubernetes
- Optimisation des coûts par dimensionnement fin des ressources par service

### Résilience et haute disponibilité
- Zero downtime : déploiements blue-green / rolling update avec readiness/liveness probes
- Isolation des pannes : circuit breaker (Resilience4j), bulkhead, retry avec backoff exponentiel
- Déploiement multi-AZ (minimum 2 zones de disponibilité)

### Modernisation du legacy
- Réduction de la dette technique concentrée dans le monolithe
- Attractivité RH sur une stack moderne (Kubernetes, event-driven, cloud-native)

## 2.2 Parties prenantes

| Partie prenante | Rôle | Préoccupations clés |
|---|---|---|
| DSI / CTO | Sponsor exécutif | ROI, planning, risques, conformité |
| Équipes développement | Découpage, implémentation | Montée en compétences K8s/microservices |
| Équipes Ops / SRE | Plateforme K8s, CI/CD, monitoring | Stabilité production, observabilité |
| RSSI / Sécurité | Validation sécurité, audits | PCI-DSS, zero trust, gestion des secrets |
| Métier bancaire (MOA) | Expression de besoin, validation | Continuité de service, non-régression |
| Conformité / Risk | Validation réglementaire | DORA, PCI-DSS, RGPD |
| Régulateurs (ACPR, BCE, CNIL) | Supervision | Preuves de conformité, auditabilité |
| Prestataires / éditeurs | Composants tiers | SLA, contractualisation DORA Art. 28-30 |

## 2.3 Contraintes

| Contrainte | Description |
|---|---|
| Legacy fort | Monolithe Spring Boot ~500K-1.5M LOC, base Oracle/PostgreSQL ~500 tables, ~200 procédures stockées, couplage circulaire |
| Zéro downtime | SLA 99,99% (~52 min/an), fenêtres de maintenance quasi inexistantes sur les services critiques |
| Compétences | Gap significatif K8s, architecture distribuée — plan de formation 3-6 mois |
| Budget | Surcoût infra estimé 1,5x-3x pendant la cohabitation (18-24 mois) |
| Réglementaire | PCI-DSS v4.0.1, DORA, RGPD, potentiellement LPM/OIV |

---

# 3. Architecture existante

## 3.1 Vue d'ensemble du monolithe

Le système actuel est un monolithe Java Spring Boot déployé en WAR/JAR unique sur Tomcat embarqué. L'ensemble du code métier, des intégrations tierces et du traitement batch réside dans une seule base de code.

```
┌─────────────────────────────────────────────────────────┐
│                    LOAD BALANCER (F5/HAProxy)            │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│              MONOLITHE SPRING BOOT (WAR/JAR)            │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ Présentation│  │  REST API    │  │  SOAP/XML WS  │  │
│  │ (Thymeleaf/ │  │ (partenaires)│  │  (legacy)     │  │
│  │  JSP/JSF)   │  │              │  │               │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬───────┘  │
│         │                │                   │          │
│  ┌──────▼────────────────▼───────────────────▼───────┐  │
│  │              COUCHE SERVICE (@Service)             │  │
│  │  CompteService, PaiementService, CreditService,   │  │
│  │  KYCService, VirementService, ReportingService    │  │
│  └──────────────────────┬────────────────────────────┘  │
│                         │                               │
│  ┌──────────────────────▼────────────────────────────┐  │
│  │              COUCHE DAO / REPOSITORY              │  │
│  │  Spring Data JPA / Hibernate / JDBC natif         │  │
│  └──────────────────────┬────────────────────────────┘  │
│                         │                               │
│  ┌──────────────────────▼────────────────────────────┐  │
│  │              BATCH (Spring Batch / Quartz)        │  │
│  └──────────────────────┬────────────────────────────┘  │
└─────────────────────────┼───────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────┐
│          BASE DE DONNÉES ORACLE / POSTGRESQL            │
│  ~300-800 tables, ~200 procédures stockées              │
│  Schéma unique partagé par tous les modules             │
└──────────────┬──────────────────┬───────────────────────┘
               │                  │
      ┌────────▼────────┐  ┌─────▼──────────┐
      │  SWIFT Alliance  │  │  Core Banking   │
      │  (MQ/fichiers)   │  │  (mainframe)    │
      └─────────────────┘  └────────────────┘
```

## 3.2 Dette technique identifiée

| Domaine | Constat |
|---|---|
| Couplage | Dépendances circulaires entre services (`CompteService` <-> `PaiementService` <-> `VirementService`), transactions JPA couvrant plusieurs agrégats |
| Base de données | God Database ~500 tables, schéma unique, FK inter-domaines, ~200 procédures stockées non documentées |
| Tests | Couverture unitaire ~15-25%, intégration ~5-10%, E2E manuels, pas de tests de charge automatisés |
| Déploiement | Semi-manuel (WAR + scripts Ansible), 4-6 releases/an, pas de conteneurisation |
| Observabilité | Logs Log4j/Logback + Nagios/Zabbix, pas de tracing distribué, pas de métriques métier |
| Versions | Java 8/11 et Spring Boot 2.x potentiellement en fin de support |
| Sécurité | Secrets en fichiers `.properties`, rotation manuelle des certificats, sessions HTTP (JSESSIONID) |

## 3.3 Domaines fonctionnels identifiés (Bounded Contexts DDD)

9 domaines ont été identifiés :

1. **Comptes** — Ouverture, clôture, soldes, relevés, multi-devises
2. **Paiements** — CB/débit, prélèvements, chèques, autorisations
3. **Virements** — SEPA SCT/SDD, SWIFT/international, instantané (SCT Inst)
4. **Crédits** — Scoring, simulation, octroi, suivi, recouvrement
5. **KYC/AML** — Identité, sanctions, PEP, détection fraude
6. **Reporting** — Réglementaire (COREP, FINREP), décisionnel, comptable
7. **Notification** — Email, SMS, push, courrier
8. **Audit** — Piste d'audit, traçabilité, conformité
9. **Référentiel Client** — Données client, produits/tarifs, agences/réseau

## 3.4 Intégrations existantes

| Système externe | Protocole | Usage |
|---|---|---|
| SWIFT Alliance Lite2 | MQ Series / ISO 20022 | Virements internationaux |
| Core Banking (mainframe) | CICS/MQ / fichier plat | Comptabilité générale, grand livre |
| Système de paiement SEPA/TARGET2 | ISO 20022 / EBICS | Virements SEPA, prélèvements |
| Fournisseur KYC/AML | REST API | Vérification d'identité, sanctions |
| Scoring crédit | SOAP/REST | Score de solvabilité |
| Plateforme SMS/Email | SMTP / API REST | Notifications transactionnelles |
| Agrégateurs DSP2 | REST API (Berlin Group) | Accès aux comptes (AISP/PISP) |
| Data Warehouse | ETL (Talend/Informatica) | Reporting décisionnel |

---

# 4. Architecture cible

## 4.1 Stratégie de migration : Strangler Fig

**Décision** : migration progressive par Strangler Fig (score 4,35/5).

Le Big Bang (score 1,55) et le Branch by Abstraction (score 3,35) ont été écartés. Seul le Strangler Fig est compatible avec le zero downtime et le contexte réglementaire bancaire.

**Principe** :
1. Positionner un API Gateway (Kong) devant le monolithe dès J0
2. Extraire un premier microservice (domaine à faible risque et fort ROI)
3. Router progressivement le trafic vers le nouveau service via le gateway
4. Itérer domaine par domaine sur 18-24 mois

**Ordre d'extraction recommandé** :

| Phase | Domaine | Risque | Justification |
|---|---|---|---|
| 1 | Notification | Faible | Aucune FK entrante, fire-and-forget |
| 2 | Audit | Faible | Consommateur pur, append-only |
| 3 | KYC/AML | Moyen | Domaine autonome, peu de FK croisées |
| 4 | Reporting | Moyen | Lecture seule, CQRS naturel |
| 5 | Paiements | Élevé | Fort volume, FK vers Comptes |
| 6 | Virements | Élevé | FK vers Comptes + Paiements |
| 7 | Crédits | Élevé | FK vers Comptes + KYC |
| 8 | Référentiel Client | Élevé | Données RGPD, référencé partout |
| 9 | Comptes | Critique | Noyau dur, dépendance universelle |

## 4.2 Granularité : 9 microservices (fine-grained)

**Décision** : 1 microservice par bounded context (9 services), score 3,95/5.

Le découpage cible est 1 service par domaine DDD. Pendant la phase de migration, des regroupements temporaires coarse-grained sont acceptés (ex. Paiements+Virements) avec des critères objectifs de split ultérieur (volume, vélocité, conflits de déploiement).

## 4.3 Architecture cible synthétique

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
    │ KYC/AML  │  │Reporting │  │Notific.  │  │  Audit   │
    │ (PgSQL)  │  │(PgSQL+   │  │(PgSQL)   │  │(PgSQL+   │
    │          │  │Timescale)│  │          │  │Timescale)│
    └──────────┘  └──────────┘  └──────────┘  └──────────┘

    ┌──────────────────────────────────────────────────────┐
    │                  TEMPORAL (Saga Orchestrator)         │
    │  Workflows: VirementSaga, OctroiCreditSaga, ...      │
    └──────────────────────────────────────────────────────┘

    ┌──────────────────────────────────────────────────────┐
    │          MONOLITHE LEGACY (en cours de démantèlement) │
    │          ← ACL / Debezium CDC → Kafka                 │
    └──────────────────────────────────────────────────────┘
```

---

# 5. Architecture applicative

## 5.1 Composants applicatifs

### Stack technique par microservice

| Composant | Technologie |
|---|---|
| Langage / Framework | Java 21+ / Spring Boot 3.x |
| Communication synchrone interne | gRPC (Protocol Buffers) |
| Communication synchrone externe | REST OpenAPI 3.x |
| Communication asynchrone | Apache Kafka (événements métier) |
| Résilience | Resilience4j (circuit breaker, bulkhead, retry) |
| ORM / Persistance | Spring Data JPA / Hibernate |
| Cache | Spring Cache + Caffeine (local), Redis (distribué, hors CDE) |
| Identifiants distribués | UUID v7 (remplace les séquences Oracle partagées) |
| Authentification | Spring Security OAuth2 + JWT (Keycloak) |
| Tests | JUnit 5, Testcontainers, Spring Cloud Contract |

### Principes 12-Factor App

Chaque microservice respecte les 12 facteurs :
- **Codebase** : un repo par service
- **Config** : externalisée (ConfigMaps, Secrets K8s, Vault)
- **Backing services** : bases, Kafka, Redis traités comme ressources attachées
- **Processes** : stateless, état externalisé
- **Port binding** : chaque service expose un port (container port → K8s service)
- **Disposability** : démarrage rapide, arrêt graceful (preStop hooks, SIGTERM)
- **Logs** : flux stdout → collecteur → backend centralisé

## 5.2 Contrats d'API

- **API externes** (DSP2, partenaires, mobile) : REST OpenAPI 3.x — standard imposé par la réglementation
- **API internes** (inter-services) : gRPC avec contrats `.proto` fortement typés — performance 5-10x supérieure à REST JSON
- **Convention** : tout service expose un contrat OpenAPI pour la documentation et le testing, même si la communication interne utilise gRPC
- **GraphQL** (optionnel, phase 2) : couche BFF pour le portail client si les besoins front-end le justifient

## 5.3 Communication inter-services

**Décision** : communication hybride (score 3,60/5).

| Type de flux | Pattern | Protocole | Exemples |
|---|---|---|---|
| Queries temps réel | Synchrone | gRPC | Consultation de solde, autorisation CB |
| Commandes métier | Asynchrone | Kafka events | PaiementEffectué, CompteCréé, VirementOrdonné |
| Notifications | Asynchrone (fire-and-forget) | Kafka events | Email, SMS, push |
| Reporting | Asynchrone (CQRS) | Kafka events → base de lecture | Agrégations COREP/FINREP |
| Audit | Asynchrone | Kafka events | Piste d'audit |

**Règle d'architecture** : tout flux synchrone est protégé par circuit breaker (Resilience4j) + timeout + retry avec backoff exponentiel.

## 5.4 CQRS sélectif

**Décision** : CQRS sélectif sans Event Sourcing global (score 4,20/5).

Le CQRS est appliqué uniquement aux domaines où la séparation lecture/écriture apporte un bénéfice mesurable :

| Domaine | CQRS | Justification |
|---|---|---|
| Reporting | **Oui** | Agrégation cross-domaines, base de lecture dénormalisée via Kafka |
| Paiements | **Oui** | Fort volume de lectures (historique), écriture transactionnelle séparée |
| Comptes | **Oui** | Consultation solde (haute fréquence) vs opérations comptables |
| Audit | **Oui** | Append-only écriture, requêtes complexes en lecture |
| Autres | Non | Modèle CRUD suffisant |

**Latence acceptable** : consumer lag Kafka < 2 secondes pour le solde de compte. Pattern read-your-write pour les opérations critiques.

## 5.5 Sagas (transactions distribuées)

**Décision** : Saga orchestrée avec Temporal (score 4,25/5) pour les flux critiques.

| Flux | Pattern | Justification |
|---|---|---|
| Virement SEPA/SWIFT | Saga (Temporal) | Multi-étapes avec compensations : validation → AML → débit → émission SWIFT → confirmation |
| Ouverture de compte | Saga (Temporal) | KYC → création compte → attribution produits → notification |
| Octroi de crédit | Saga (Temporal) | Scoring → KYC → approbation → création prêt → versement |
| Paiement CB (autorisation) | Synchrone (gRPC) | Latence < 100ms, 2 services max |
| Notification, reporting, audit | Eventual consistency | Fire-and-forget, pas de compensation |

Temporal est déployé en HA (3+ replicas, persistence PostgreSQL, Elasticsearch pour la visibilité). Les compensations sont explicites, testables unitairement et offrent une piste d'audit complète (conformité DORA Art. 17-23).

---

# 6. Architecture d'intégration

## 6.1 Event Backbone — Apache Kafka

**Décision** : Kafka multi-topic par domaine + Event Store sélectif (score 7,80/10).

### Organisation des topics

Convention de nommage : `<domaine>.<entité>.<événement>`

Exemples : `paiements.transaction.créée`, `comptes.solde.mis-à-jour`, `kyc.verification.terminée`

### Event Store sélectif

L'event sourcing est appliqué uniquement sur les domaines à forte exigence d'audit : Paiements, Virements, KYC/AML, Comptes. Les domaines périphériques (Notification, Reporting) utilisent Kafka classique.

### Infrastructure Kafka

**Décision** : Strimzi K8s Operator (score 4,15/5) + Schema Registry Confluent OSS.

```
Strimzi Operator (ns: kafka-system)
  │
  ├── Kafka Cluster (ns: kafka-prod)
  │   ├── 3 brokers (min), 3 AZ, replication.factor=3, min.insync.replicas=2
  │   ├── KRaft mode (Kafka 3.7+)
  │   ├── Persistent Volumes (gp3 encrypted, 500GB/broker)
  │   └── JMX → Prometheus
  │
  ├── Schema Registry (Confluent OSS / Apicurio)
  │   └── Schemas Avro/Protobuf, compatibilité BACKWARD
  │
  ├── Kafka Connect (Strimzi KafkaConnect CRD)
  │   ├── Debezium PostgreSQL Connector (CDC monolithe → Kafka)
  │   └── S3 Sink Connector (archivage long terme)
  │
  └── Kafka UI (Redpanda Console, lecture seule en prod)
```

**Rétention** : 7 jours par défaut, 90 jours pour les topics d'audit (PCI-DSS), archivage S3 pour rétention longue.

## 6.2 Change Data Capture (CDC)

**Décision** : Debezium (transitoire) + Outbox Pattern (cible), score 4,25/5.

### Phase transitoire (M0-M18)
Debezium lit les WAL de la base monolithique et capture **tous** les changements, y compris procédures stockées et jobs batch.

### État cible (M18+)
Chaque microservice utilise le Transactional Outbox Pattern : l'événement est écrit dans la même transaction que la mutation métier. Debezium lit la table outbox et publie sur Kafka.

**Configuration critique** :
- `column.exclude.list` **obligatoire** : exclure PAN, CVV, SSN du flux CDC (PCI-DSS/RGPD)
- `heartbeat.interval.ms: 10000` : éviter l'accumulation de WAL
- Monitoring obligatoire : `pg_replication_slots` lag, taille WAL, consumer lag Kafka

## 6.3 Anti-Corruption Layer (ACL)

**Décision** : ACL par service (décentralisé), score 8,00/10.

Chaque microservice extrait possède son propre ACL, implémenté comme couche d'adaptation interne traduisant les modèles du monolithe vers le modèle de domaine du service. Une **bibliothèque partagée légère** (`legacy-adapters-commons`) factorise les mappings génériques (codes devises, formats de date, identifiants).

Avantages : autonomie des équipes, résilience (pas de SPOF), alignement DDD.

## 6.4 Intégration legacy

**Décision** : API Wrappers (bidirectionnel) + CDC (transition), scores 7,65 et 6,40.

| Système legacy | Pattern | Implémentation |
|---|---|---|
| SWIFT Alliance (MQ Series) | API Wrapper | Microservice `swift-wrapper` HA (3+ replicas), adaptateur hexagonal encapsulant MQ/ISO 20022 |
| Core Banking mainframe (CICS/MQ) | API Wrapper | Microservice `core-banking-wrapper`, contrat OpenAPI versionné |
| Système SEPA (EBICS) | API Wrapper | Microservice `sepa-wrapper` |
| Base monolithique | CDC (Debezium) | Synchronisation near-real-time pendant la transition |

Chaque wrapper est déployé en HA avec circuit breaker et fallback queue pour éliminer le risque SPOF.

## 6.5 API Management

**Décision** : architecture hybride Kong (edge) + Istio (mesh), score 7,05/10.

- **Kong** (edge gateway, trafic Nord-Sud) : routage Strangler Fig, authentification OAuth2/OIDC, rate limiting DSP2, analytics API
- **Istio** (service mesh, trafic Est-Ouest) : mTLS automatique inter-services, observabilité L7, traffic management (canary), authorization policies

---

# 7. Architecture technique

## 7.1 Plateforme Kubernetes — Amazon EKS

**Décision** : Amazon EKS (score 4,30/5), avec fallback OpenShift si contrainte OIV/SecNumCloud.

### Justification
- HA managée : control plane distribué sur 3 AZ
- Intégration IAM ↔ RBAC K8s (IRSA) pour le zero trust
- KMS pour le chiffrement at-rest (PCI-DSS Req. 3)
- AWS dominant en France pour le secteur bancaire

### Action DORA obligatoire
Audit contractuel AWS immédiat (Art. 28-30), clauses d'auditabilité, plan de sortie vers OpenShift on-prem, inscription au Register of Information.

## 7.2 Stratégie d'environnements — Hybride 2 clusters

**Décision** : 2 clusters (score 4,00/5).

```
CLUSTER PROD (EKS, 3 AZ, hardened)
├── ns: paiements-prod         ← CDE PCI-DSS
├── ns: virements-prod         ← CDE PCI-DSS
├── ns: comptes-prod
├── ns: credits-prod
├── ns: kyc-prod
├── ns: reporting-prod
├── ns: notification-prod
├── ns: audit-prod
├── ns: auth-prod
├── ns: istio-system
├── ns: kong
├── ns: vault
├── ns: monitoring
├── ns: kafka-prod
└── ns: argocd

CLUSTER NON-PROD (EKS, 2 AZ, cost-optimized)
├── ns: *-preprod
├── ns: *-staging
├── ns: *-dev
├── ns: istio-system
├── ns: kafka-nonprod
└── ns: argocd
```

Isolation : network policies deny-all par défaut, RBAC par namespace, ResourceQuotas, OPA/Gatekeeper policies d'admission.

## 7.3 CI/CD — GitLab CI + ArgoCD

**Décision** : GitLab CI self-hosted + ArgoCD (score 4,55/5).

GitLab self-hosted élimine le risque DORA tiers ICT sur le pipeline CI/CD.

```
Developer → GitLab MR → GitLab CI Pipeline:
  ├── Build (Maven/Gradle, Java 21)
  ├── Unit Tests + Coverage
  ├── SAST (Semgrep/GitLab SAST)
  ├── Build Image Docker (distroless)
  ├── Scan Image (Trivy)
  ├── Sign Image (Cosign)
  ├── Push → Harbor
  └── Update Helm values → Git commit

ArgoCD (pull-based GitOps):
  ├── Detect Git change
  ├── Diff → Apply to K8s cluster
  ├── Health check + Rollback auto
  └── Sync status → Grafana dashboard
```

ArgoCD en mode App of Apps pour gérer les 9 microservices + composants infra de manière déclarative.

## 7.4 Registre de conteneurs — Harbor

**Décision** : Harbor self-hosted (score 4,55/5).

Supply chain sécurisée : scan Trivy intégré, signature Cosign, rejet des images non signées par l'admission controller. Souveraineté : images Docker contenant le code bancaire stockées en interne.

## 7.5 Observabilité — Stack LGTM

**Décision** : Prometheus + Grafana + Loki + Tempo (score 4,30/5).

```
Spring Boot (Micrometer + OTel SDK)
       │
       ▼
OTel Collector (DaemonSet)
  ├── Métriques → Prometheus (+ Thanos pour HA et rétention 12 mois PCI)
  ├── Logs      → Loki (stockage S3/MinIO)
  └── Traces    → Tempo (stockage S3/MinIO)
       │
       ▼
Grafana (dashboards unifiés, alerting)
  ├── Dashboards Istio, Kong, K8s, Spring Boot, Kafka
  ├── Alertmanager → PagerDuty / OpsGenie
  └── Explore : corrélation logs ↔ traces ↔ métriques
```

**Rétention PCI-DSS Req. 10.7** : logs d'audit ≥ 12 mois, dont 3 mois immédiatement disponibles. Backend objet S3 pour Thanos (métriques) et Loki (logs).

## 7.6 Infrastructure as Code

| Composant | Outil |
|---|---|
| Infrastructure cloud (EKS, VPC, IAM) | Terraform |
| Composants K8s (Istio, Kong, Kafka, Vault) | Helm + ArgoCD (GitOps) |
| Abstraction cloud (optionnel) | Crossplane |

---

# 8. Architecture de sécurité

## 8.1 Principes directeurs

**Zero Trust** — Defense in Depth — Least Privilege — Security by Design.

## 8.2 Authentification et autorisation — Keycloak

**Décision** : Keycloak OAuth2/OIDC (score 4,60/5).

- Keycloak déployé en HA sur K8s (multi-AZ, PostgreSQL dédié)
- Flux OAuth2 Authorization Code + PKCE pour clients web/mobile
- JWT access tokens RS256, validés localement par chaque microservice
- RBAC + fine-grained authorization via Keycloak Authorization Services
- Fédération LDAP/AD existant
- PCA/PRA documenté (DORA Art. 11-12) car composant critique

## 8.3 Service Mesh sécurité — Istio

**Décision** : Istio en mode ambient si possible (score 4,20/5).

- mTLS STRICT entre tous les pods — conformité PCI-DSS Req. 1, 4
- Authorization Policies L7 : contrôle granulaire par path, méthode, JWT claims (least privilege)
- Adoption progressive : PERMISSIVE d'abord, puis STRICT namespace par namespace
- Formation SRE ciblée (3-4 semaines)

## 8.4 Gestion des secrets — HashiCorp Vault

**Décision** : HashiCorp Vault (score 4,45/5).

- Dynamic secrets : credentials DB éphémères (TTL), rotation automatique
- PKI engine pour les certificats mTLS
- Transit engine pour le chiffrement applicatif des données carte (PCI-DSS Req. 3)
- Audit log intégré : chaque accès est tracé
- Intégration K8s : Vault Agent Injector ou CSI driver
- Auto-hébergé : pas de dépendance tiers ICT (avantage DORA)

## 8.5 Sécurité des conteneurs — Trivy + OPA/Gatekeeper + Cosign

**Décision** : stack open source (score 4,30/5).

**Politiques OPA minimales** :
- Interdiction containers root / privileged
- Registry autorisé uniquement (Harbor interne)
- Images signées obligatoires (Cosign)
- Pas de tag `latest`
- Resource limits obligatoires
- Read-only root filesystem

**SBOM** : génération automatique (Syft/Trivy) à chaque build pour la traçabilité supply chain.

## 8.6 Segmentation réseau — Cilium eBPF

**Décision** : Cilium (score 4,55/5).

- Network Policies L3/L4/L7 (inspection HTTP, gRPC, Kafka)
- eBPF : performance native (pas de proxy, pas d'iptables)
- Transparent encryption (WireGuard) — defense in depth en complément du mTLS Istio
- Hubble : observabilité réseau (flow logs, service map) — conformité DORA
- Identity-based policies (labels, pas IPs)

**Architecture combinée** : Cilium (L3/L4/L7 + WireGuard) + Istio (mTLS + authorization L7) = defense in depth conforme PCI-DSS.

## 8.7 Isolation CDE PCI-DSS

**Décision** : Namespace dédié CDE + Defense in Depth (score 4,35/5).

Le namespace `cde` est isolé avec :
- Network policies Cilium deny-all
- Istio Authorization Policies restrictives
- Node pool dédié (taints/tolerations)
- Pod Security Standards "restricted"
- Service accounts dédiés, RBAC minimal
- Vault namespace séparé pour les secrets CDE
- Audit logging renforcé (Falco + K8s audit logs)
- Chiffrement at-rest : StorageClass avec KMS

**Validation QSA** : l'architecture de segmentation doit être présentée au QSA en amont. Éléments à documenter : schéma des flux réseau CDE, liste des network policies, configuration des node pools, politique d'audit, procédure de pen test.

## 8.8 Audit et détection — ELK + Falco

**Décision** : ELK + Falco (score 4,20/5).

- Fluent Bit : collecte des logs (stdout K8s + audit logs + access logs Istio)
- Elasticsearch : indexation et recherche
- Kibana : dashboards, alerting, investigation
- Falco : détection runtime (appels système, accès fichiers, réseau) — règles personnalisées CDE
- K8s Audit Logs : politique renforcée

**Exigences PCI-DSS Req. 10** :
- Accès aux données CDE (qui, quoi, quand)
- Actions administratives (RBAC, secrets, network policies)
- Authentification (succès et échecs)
- Rétention : 12 mois, 3 mois immédiatement disponibles

## 8.9 Architecture sécurité — Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────────┐
│                        COUCHE IDENTITÉ                              │
│              Keycloak (OAuth2/OIDC) + LDAP federation               │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ JWT
┌──────────────────────────▼──────────────────────────────────────────┐
│                     SERVICE MESH (Istio)                             │
│         mTLS strict · Authorization Policies L7 · Telemetry         │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐  ┌──────────────────────────────────────┐  │
│  │   NAMESPACE CDE     │  │    NAMESPACES NON-CDE               │  │
│  │  (node pool dédié)  │  │                                      │  │
│  │  Cilium: deny-all   │  │  Cilium: restricted policies        │  │
│  │  Vault: CDE secrets │  │  Vault: standard secrets             │  │
│  │  Falco: rules CDE   │  │                                      │  │
│  └─────────────────────┘  └──────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────────┤
│                    RÉSEAU (Cilium eBPF)                              │
│        Network Policies L3/L4/L7 · WireGuard encryption             │
├─────────────────────────────────────────────────────────────────────┤
│  ADMISSION CONTROL                    │  SECRETS                    │
│  OPA/Gatekeeper · Cosign              │  HashiCorp Vault (HA)       │
│  Pod Security Standards               │  Dynamic secrets · PKI      │
│  Trivy (image scan in Harbor)         │  Transit engine · Audit     │
├─────────────────────────────────────────────────────────────────────┤
│                   AUDIT / DÉTECTION / SIEM                          │
│  Fluent Bit → Elasticsearch → Kibana                                │
│  Falco · K8s Audit Logs · OpenTelemetry · Prometheus                │
└─────────────────────────────────────────────────────────────────────┘
```

---

# 9. Architecture de données

## 9.1 Database per Service — PostgreSQL

**Décision** : PostgreSQL partout (score 4,20/5) + TimescaleDB pour Reporting/Audit.

| Microservice | Base primaire | Justification |
|---|---|---|
| Comptes | PostgreSQL 16 | Transactionnel ACID |
| Paiements | PostgreSQL 16 | Fort volume, partitionnement par date |
| Virements | PostgreSQL 16 | Transactions ACID, états de workflow |
| Crédits | PostgreSQL 16 | Scoring, JSONB pour les dossiers |
| KYC/AML | PostgreSQL 16 | Documents JSONB, recherche full-text |
| Reporting | PostgreSQL 16 + TimescaleDB | Séries temporelles, agrégations réglementaires |
| Notification | PostgreSQL 16 | Faible volume |
| Audit | PostgreSQL 16 + TimescaleDB | Append-only, hypertables partitionnées |
| Référentiel Client | PostgreSQL 16 | Données maîtres |

Redis autorisé uniquement comme cache distribué, hors périmètre CDE PCI-DSS.

## 9.2 Décomposition progressive de la God Database

Approche en 3 phases :

**Phase 1 (M0-M6)** : Shared Database avec schémas logiques séparés par domaine dans la base existante. Debezium CDC publie les changements sur Kafka.

**Phase 2 (M6-M18)** : Extraction physique domaine par domaine. Chaque service migre vers sa propre base PostgreSQL. CDC bidirectionnel maintient la synchronisation.

**Phase 3 (M18+)** : Database per Service complète. Les procédures stockées Oracle critiques sont réécrites en Java/Spring. Kafka est la source de vérité événementielle.

### Gestion des clés étrangères inter-domaines
Les FK physiques sont remplacées par :
1. Références logiques (account_id stocké sans FK)
2. Validation par appel synchrone (gRPC) au service propriétaire
3. Événements Kafka pour maintenir un cache local

Jobs de réconciliation quotidiens pour vérifier l'intégrité référentielle.

## 9.3 Outbox Pattern

Chaque microservice utilise une table `outbox` écrite dans la même transaction que la donnée métier, garantissant la publication d'événements atomique :

```sql
CREATE TABLE payment_outbox (
    id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    aggregate_type  VARCHAR(50) NOT NULL,
    aggregate_id    UUID NOT NULL,
    event_type      VARCHAR(100) NOT NULL,
    payload         JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    published       BOOLEAN DEFAULT FALSE
);
```

Debezium lit la table outbox via WAL et publie sur Kafka.

## 9.4 Event Sourcing sélectif

Event sourcing appliqué uniquement aux domaines critiques (Paiements, Virements, KYC/AML, Comptes) pour l'audit trail natif, la conformité DORA et la capacité de replay. Kafka avec rétention longue durée par topic critique.

## 9.5 Data governance — OpenMetadata

**Décision** : catalogue centralisé OpenMetadata (score 4,10/5).

- Catalogue des données fédéré avec lineage automatisé (Kafka + PostgreSQL)
- Classification automatique PII / CDE / RGPD
- Règles de qualité des données (complétude, unicité, fraîcheur)

### RGPD — Droit à l'oubli distribué

Architecture basée sur une Saga d'effacement orchestrée par Temporal :
1. Interroger OpenMetadata pour identifier tous les services détenant des données du client
2. Appeler l'API d'effacement de chaque service
3. Gérer les cas spéciaux (rétention légale → pseudonymisation)
4. Générer le certificat d'effacement

**Crypto-shredding** pour Kafka : chiffrement PII par clé client, suppression de la clé = suppression effective.

| Service | Action Art. 17 | Rétention légale |
|---|---|---|
| Référentiel Client | Suppression | Non (sauf litige) |
| Comptes, Paiements, Virements | Pseudonymisation | 10 ans (Code monétaire et financier) |
| KYC/AML | Suppression après fin relation + 5 ans | 5 ans post-relation (L561-12 CMF) |
| Notification | Suppression | 3 ans (prospection) |
| Audit | Pseudonymisation | 10 ans |
| Reporting | Pas d'action (données anonymes) | N/A |

---

# 10. Exploitation

## 10.1 Observabilité

### SLI / SLO par service

| Service | SLI | SLO |
|---|---|---|
| Paiements | Latence p99 autorisation CB | < 100ms |
| Comptes | Disponibilité API solde | 99,99% |
| Virements | Taux de succès SWIFT | > 99,9% |
| DSP2 (AISP/PISP) | Disponibilité API | 99,99% |
| Kafka | Consumer lag (domaines critiques) | < 2 secondes |
| Temporal | Taux de workflows en échec | < 0,1% |

### Dashboards Grafana
- 1 dashboard par microservice (latence, erreurs, throughput)
- 1 dashboard infrastructure (K8s, nodes, pods)
- 1 dashboard Kafka (topics, consumer groups, lag)
- 1 dashboard Istio (trafic mesh, mTLS, erreurs)
- 1 dashboard sécurité (Falco alerts, Vault accès, OPA violations)

### Alerting
Alertmanager → PagerDuty / OpsGenie avec runbooks par service et par composant d'infrastructure.

## 10.2 SLA et disponibilité

| Cible | Valeur |
|---|---|
| SLA global | 99,99% (~52 min/an) |
| RPO (Recovery Point Objective) | < 1 minute (PITR PostgreSQL + Kafka acks=all) |
| RTO (Recovery Time Objective) | < 15 minutes (ArgoCD auto-rollback + health checks) |
| Déploiement | Zero downtime (rolling update, canary) |

## 10.3 Procédures opérationnelles

| Procédure | Description |
|---|---|
| Déploiement | GitOps ArgoCD : canary 1% → 10% → 50% → 100%, rollback automatique sur health check failure < 5 min |
| Incident management | Matrice d'escalade par service et composant infra, on-call par domaine avec escalade SRE plateforme |
| Post-mortem | Systématique, blameless, publication interne |
| Mises à jour K8s | Test sur cluster non-prod (délai 2-4 semaines), PodDisruptionBudgets, blue-green node groups |
| Backup | PostgreSQL PITR cross-AZ, Kafka replication.factor=3, Harbor replication |
| Rotation des secrets | Automatique via Vault dynamic secrets |

## 10.4 PCA/PRA

| Composant | Stratégie |
|---|---|
| EKS | Multi-AZ (3 AZ), control plane managé HA |
| PostgreSQL | Réplication synchrone cross-AZ, PITR < 1 min |
| Kafka | 3 brokers sur 3 AZ, replication.factor=3, min.insync.replicas=2 |
| Keycloak | HA multi-AZ, PostgreSQL dédié répliqué |
| Vault | HA (Raft storage), unseal automatisé, backup chiffré |
| ArgoCD | Multi-cluster sync, config en Git (récupérable) |

Tests de disaster recovery trimestriels : restauration de backup + replay Kafka.

Programme de **chaos engineering** (Litmus / Chaos Mesh) pour la conformité DORA Art. 24-27 :
- Perte d'un broker Kafka
- Crash Temporal
- Partition réseau inter-AZ
- Indisponibilité Keycloak
- Game days trimestriels

---

# 11. Conformité réglementaire

## 11.1 PCI-DSS v4.0.1

| Exigence | Composants répondants |
|----------|----------------------|
| **Req. 1-2** (réseau) | Cilium network policies L3/L4/L7, Istio authorization, namespace CDE dédié, node pool isolé |
| **Req. 3** (données stockées) | Vault transit engine, StorageClass encrypted (KMS), tokenisation |
| **Req. 4** (chiffrement transit) | Istio mTLS strict, Cilium WireGuard |
| **Req. 6** (dev sécurisé) | Trivy scan, OPA/Gatekeeper admission, Cosign signatures, SBOM, SAST pipeline |
| **Req. 7-8** (accès) | Keycloak OIDC, K8s RBAC, Vault ACL, service accounts dédiés |
| **Req. 10** (logging) | ELK + Falco + K8s audit logs, rétention 12 mois (3 mois immédiats) |
| **Req. 11** (tests) | Trivy scan continu, pen tests K8s annuels, chaos engineering |
| **Req. 12** (politiques) | Documentation des politiques adaptées à l'environnement containerisé |

**Action** : validation de la segmentation CDE par le QSA avant implémentation.

## 11.2 DORA (Regulation (EU) 2022/2554)

| Article | Couverture |
|---------|-----------|
| **Art. 5-16** (risques ICT) | Architecture zero trust complète, defense in depth multi-couches |
| **Art. 17-23** (incidents) | Falco détection runtime, ELK corrélation, Temporal audit trail, alerting structuré, procédure de notification ACPR |
| **Art. 24-27** (tests résilience) | Chaos engineering (Litmus/Chaos Mesh), game days trimestriels, TLPT tous les 3 ans |
| **Art. 28-44** (tiers ICT) | Audit contractuel AWS (Art. 30), Register of Information, plan de sortie vers OpenShift on-prem, stack auto-hébergée (Vault, Keycloak, ELK, Kafka, GitLab) |
| **Art. 45** (partage infos) | Participation aux dispositifs de threat intelligence |

**Alerte** : si le cluster EKS est managé, AWS est un tiers ICT au sens de DORA. Les contrats doivent inclure les clauses Art. 30.

## 11.3 RGPD

| Exigence | Couverture |
|----------|-----------|
| Privacy by design | Chaque microservice intègre minimisation, pseudonymisation, droit à l'effacement |
| Registre des traitements | Cartographie dans OpenMetadata, classification automatique PII |
| Droit à l'oubli (Art. 17) | Saga d'effacement Temporal, pseudonymisation irréversible, crypto-shredding Kafka |
| Data residency | Cluster EKS en région UE, données et backups dans l'UE |
| DPO | Impliqué dans la cartographie PII × services × rétention légale |

## 11.4 LPM / OIV (si applicable)

Si l'établissement est OIV :
- Évaluer l'obligation SecNumCloud pour les SIIV
- Fallback vers OpenShift sur 3DS Outscale ou OVHcloud
- Notification d'incidents ANSSI, audits de sécurité, produits qualifiés

---

# 12. Risques et mitigations

## 12.1 Synthèse du registre de risques

30 risques identifiés, répartis en 5 catégories. Criticité = Probabilité × Impact (1-25).

### Risques critiques (ACTION IMMÉDIATE, criticité ≥ 16)

| ID | Risque | P | I | Crit. | Mitigation principale |
|---|---|---|---|---|---|
| RT-01 | Incohérence données découpage God Database | 4 | 5 | **20** | Jobs de réconciliation, Debezium WAL, dual-read avant cutover |
| RO-01 | Gap compétences K8s/microservices | 5 | 4 | **20** | Plan de formation 3-6 mois, recrutement SRE, coaching externe 12 mois |
| RS-01 | Élargissement périmètre CDE PCI-DSS | 4 | 5 | **20** | Définir CDE avant extraction, validation QSA, tokenisation, namespace isolé |
| RT-03 | Perte logique métier procédures stockées | 4 | 4 | **16** | Cartographie exhaustive, tests golden master, réécriture progressive |
| RS-02 | Non-conformité DORA risque tiers ICT (AWS) | 4 | 4 | **16** | Audit contractuel immédiat, clauses Art. 30, plan de sortie, Register of Information |

### Risques majeurs (ACTION REQUISE, criticité 10-15)

| ID | Risque | P | I | Crit. |
|---|---|---|---|---|
| RT-02 | Transactions distribuées partiellement exécutées | 3 | 5 | **15** |
| RS-03 | Surface d'attaque élargie pendant migration | 3 | 5 | **15** |
| RS-04 | Brèche gestion des secrets pendant transition | 3 | 5 | **15** |
| RS-05 | Fuite données PII/PCI via flux CDC Kafka | 3 | 5 | **15** |
| RT-05 | Complexité CDC Debezium en production | 3 | 4 | **12** |
| RS-06 | Non-conformité RGPD droit à l'oubli distribué | 3 | 4 | **12** |
| RS-07 | Tests de résilience DORA insuffisants | 3 | 4 | **12** |
| RO-02 | Observabilité insuffisante | 3 | 4 | **12** |
| RO-03 | Incident management inadapté | 3 | 4 | **12** |
| RO-04 | Complexité stack infrastructure | 4 | 3 | **12** |
| RP-01 | Dépassement budgétaire | 4 | 3 | **12** |
| RP-02 | Dérive du planning | 4 | 3 | **12** |
| RP-04 | Dépendances externes (mainframe, SWIFT) | 3 | 4 | **12** |
| RP-05 | Résistance organisationnelle | 4 | 3 | **12** |
| RT-06 | Temporal SPOF | 2 | 5 | **10** |
| RB-01 | Interruption service bancaire | 2 | 5 | **10** |
| RB-03 | Interruption API DSP2 | 2 | 5 | **10** |

### Risques à surveiller (criticité 5-9)

| ID | Risque | P | I | Crit. |
|---|---|---|---|---|
| RT-04 | Latence/performance architecture distribuée | 3 | 3 | 9 |
| RT-07 | Complexité CQRS sélectif | 3 | 3 | 9 |
| RP-03 | Scope creep | 3 | 3 | 9 |
| RO-05 | Mises à jour et patches K8s | 3 | 3 | 9 |
| RB-04 | Atteinte réputationnelle | 2 | 4 | 8 |
| RT-08 | Prolifération topics Kafka | 3 | 2 | 6 |
| RO-06 | Charge GitLab CI self-hosted | 2 | 3 | 6 |
| RB-02 | Perte données financières | 1 | 5 | 5 |

## 12.2 Actions prioritaires — Phase 0 (prérequis)

| # | Action | Risques adressés | Responsable | Échéance |
|---|---|---|---|---|
| 1 | Définir le périmètre CDE PCI-DSS et valider avec le QSA | RS-01 | RSSI / QSA | M0 |
| 2 | Audit contractuel AWS pour DORA Art. 28-30 | RS-02 | Conformité / Juridique | M0 |
| 3 | Plan de formation K8s/microservices/Kafka/DDD | RO-01 | DSI / RH | M0 |
| 4 | Cartographie exhaustive des procédures stockées | RT-03 | Tech Lead / Experts métier | M0-M2 |
| 5 | Déployer Vault + migrer les secrets | RS-04 | SRE / RSSI | M0-M3 |
| 6 | Déployer la stack observabilité | RO-02 | SRE | M0-M3 |
| 7 | Valider le budget de migration avec la direction | RP-01 | DSI / FinOps | M0 |
| 8 | PoC complet sur le domaine Notification | RT-01, RO-01, RO-04 | Équipe pilote | M1-M4 |

## 12.3 Protocole de suivi

| Activité | Fréquence |
|---|---|
| Revue du registre de risques | Bimensuelle |
| Mise à jour des scores | Mensuelle |
| Comité de pilotage risques | Mensuelle |
| Tests de résilience DORA | Trimestrielle (game days) + annuelle (formels) |
| Audit PCI-DSS segmentation K8s | Annuelle |
| Revue budgétaire FinOps | Mensuelle |

---

# 13. Annexes

## 13.1 Index des ADR (Architecture Decision Records)

| ADR | Décision | Score |
|---|---|---|
| ADR-001 | Stratégie de migration : Strangler Fig | 4,35/5 |
| ADR-002 | Granularité : 9 microservices fine-grained | 3,95/5 |
| ADR-003 | Communication : hybride gRPC sync + Kafka async | 3,60/5 |
| ADR-004 | Données : Database per Service (PostgreSQL), transition via Shared DB + CDC | 3,45/5 |
| ADR-005 | Sagas : orchestrée (Temporal) + chorégraphie flux simples | 4,10/5 |
| ADR-006 | API Gateway : Kong (edge) + Istio (mesh) | 4,25/5 |
| ADR-007 | ACL : par service (décentralisé) | 8,00/10 |
| ADR-008 | Event Backbone : Kafka multi-topic + Event Store sélectif | 7,80/10 |
| ADR-009 | Intégration legacy : API Wrappers + CDC (Debezium) | 7,65/10 |
| ADR-010 | Communication synchrone : REST (externe) + gRPC (interne) | 7,00/10 |
| ADR-011 | Authentification : Keycloak OAuth2/OIDC | 4,60/5 |
| ADR-012 | Service Mesh : Istio (mode ambient) | 4,20/5 |
| ADR-013 | Secrets : HashiCorp Vault | 4,45/5 |
| ADR-014 | Sécurité conteneurs : Trivy + OPA/Gatekeeper + Cosign | 4,30/5 |
| ADR-015 | Segmentation réseau : Cilium eBPF | 4,55/5 |
| ADR-016 | Isolation CDE : Namespace dédié + Defense in Depth | 4,35/5 |
| ADR-017 | Audit/SIEM : ELK + Falco | 4,20/5 |
| ADR-018 | Plateforme K8s : Amazon EKS | 4,30/5 |
| ADR-019 | CI/CD : GitLab CI self-hosted + ArgoCD | 4,55/5 |
| ADR-020 | Observabilité : Prometheus + Grafana + Loki + Tempo | 4,30/5 |
| ADR-021 | Registre conteneurs : Harbor self-hosted | 4,55/5 |
| ADR-022 | Environnements : Hybride 2 clusters | 4,00/5 |
| ADR-023 | Kafka : Strimzi K8s Operator | 4,15/5 |
| ADR-024 | Décomposition base : Extraction progressive (Strangler Fig Data) | 3,90/5 |
| ADR-025 | Base par service : PostgreSQL partout + TimescaleDB | 4,20/5 |
| ADR-026 | CQRS : sélectif sans Event Sourcing global | 4,20/5 |
| ADR-027 | CDC : Debezium (transitoire) + Outbox (cible) | 4,25/5 |
| ADR-028 | Transactions distribuées : Saga Temporal | 4,25/5 |
| ADR-029 | Data governance : OpenMetadata | 4,10/5 |

## 13.2 Estimation des coûts infrastructure

| Composant | Estimation mensuelle | Notes |
|---|---|---|
| EKS Cluster prod (3 AZ, ~15 nodes m6i.xlarge) | $8 000 - $12 000 | Workers + EBS + networking |
| EKS Cluster non-prod (2 AZ, ~8 nodes, spot) | $2 500 - $4 000 | Spot pour dev, on-demand preprod |
| Kafka prod (3 brokers Strimzi) | Inclus workers | ~12 CPU, 48 GB RAM |
| Harbor (2 replicas, S3) | $300 - $500 | ~500 GB stockage images |
| GitLab CI (self-hosted, 3 VMs + runners K8s) | $1 000 - $2 000 | EC2 dédiées |
| Observabilité (Thanos, Loki, Tempo, S3) | $1 000 - $2 000 | Rétention 12 mois PCI |
| Networking (ALB, NAT Gateway, data transfer) | $1 500 - $3 000 | NAT Gateway coûteux |
| **Total estimé** | **$14 000 - $24 000/mois** | **~$170k - $290k/an** |

*Hors licences, coûts humains SRE (2-3 ETP), et surcoût de cohabitation avec le monolithe.*

## 13.3 Stack technique complète

```
Application    : Spring Boot 3.x, Java 21+, Resilience4j
Messaging      : Apache Kafka (Strimzi Operator), Schema Registry (Confluent OSS)
Workflow       : Temporal (Saga orchestration)
Containers     : Docker (images distroless)
Orchestration  : Kubernetes (Amazon EKS, 3 AZ)
Service Mesh   : Istio (mTLS, authorization policies)
API Gateway    : Kong (edge, trafic Nord-Sud)
Réseau         : Cilium eBPF (network policies, WireGuard)
CI/CD          : GitLab CI (self-hosted) + ArgoCD (GitOps)
Observabilité  : OpenTelemetry + Prometheus + Grafana + Loki + Tempo
Secrets        : HashiCorp Vault (HA, dynamic secrets)
IAM            : Keycloak (OAuth2/OIDC)
Registry       : Harbor (scan Trivy, signing Cosign)
Admission      : OPA/Gatekeeper + Pod Security Standards
Détection      : Falco (runtime)
Logs/SIEM      : ELK (Elasticsearch + Fluent Bit + Kibana)
IaC            : Terraform (infra cloud) + Helm + ArgoCD (composants K8s)
CDC            : Debezium (Kafka Connect)
Data Gov.      : OpenMetadata
Base données   : PostgreSQL 16 + TimescaleDB (Reporting/Audit)
Cache          : Redis (distribué, hors CDE) + Caffeine (local)
```

---

*Document rédigé par l'agent samourai-dat-writer le 2026-05-29. Statut : draft. Toute décision d'architecture doit être validée par les parties prenantes identifiées en section 2.2 avant implémentation.*
