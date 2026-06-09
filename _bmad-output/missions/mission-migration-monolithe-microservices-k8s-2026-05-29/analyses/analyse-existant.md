---
title: "Analyse du système existant"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-existing-system"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Analyse du Système Existant - Monolithe Bancaire Java

## 1. Architecture Actuelle

### 1.1 Vue d'ensemble

Le système actuel est un monolithe Java Spring Boot déployé en tant que WAR/JAR unique sur un serveur d'application (Tomcat embarqué ou JBoss/WildFly). L'ensemble du code métier, des intégrations tierces et du traitement batch réside dans une seule base de code estimée entre 500K et 1.5M lignes de code Java.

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
│  │  Fin de journée, Réconciliation, Reporting        │  │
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

### 1.2 Couche Présentation

- **Front-end interne (back-office)** : JSP/JSF ou Thymeleaf, rendus côté serveur. Application monopages Angular/React parfois greffée en façade mais consommant les mêmes API internes.
- **Portail client** : Application web séparée ou module du monolithe exposant des services REST, souvent avec une sécurité par session HTTP (Spring Security, cookies JSESSIONID).
- **API partenaires** : Endpoints REST/SOAP exposés pour les agrégateurs (DSP2/PSD2), les partenaires bancaires et les canaux mobiles.

### 1.3 Couche Service

Organisation typique par packages fonctionnels mais avec des dépendances croisées massives :

```
com.banque.monolithe
├── compte/
│   ├── CompteService.java          (→ dépend de PaiementService, KYCService)
│   ├── CompteRepository.java
│   └── Compte.java
├── paiement/
│   ├── PaiementService.java        (→ dépend de CompteService, NotificationService)
│   ├── PaiementRepository.java
│   └── Paiement.java
├── virement/
│   ├── VirementService.java        (→ dépend de CompteService, PaiementService, SWIFTGateway)
│   └── ...
├── credit/
│   ├── CreditService.java          (→ dépend de CompteService, ScoringService, KYCService)
│   └── ...
├── kyc/
│   ├── KYCService.java             (→ dépend de CompteService, RegulatoryReportingService)
│   └── ...
├── reporting/
│   ├── ReportingService.java       (→ requêtes SQL directes cross-tables)
│   └── ...
├── notification/
│   ├── NotificationService.java    (→ email, SMS, push)
│   └── ...
└── common/
    ├── AuditService.java
    ├── SecurityUtils.java
    └── ... (utilitaires partagés)
```

**Constat** : Les `@Service` s'injectent mutuellement de manière circulaire. Les transactions JPA couvrent souvent plusieurs agrégats (transaction globale `@Transactional` sur des opérations composites).

### 1.4 Couche Persistance

- **ORM** : Hibernate/JPA avec des entités fortement liées par des relations `@OneToMany`, `@ManyToMany` (lazy loading, problèmes N+1).
- **Procédures stockées** : ~200 procédures PL/SQL ou PL/pgSQL pour le calcul d'intérêts, la réconciliation et le reporting réglementaire.
- **Vues matérialisées** : Utilisées pour le reporting et les tableaux de bord.
- **Séquences partagées** : Génération d'identifiants centralisée (numéros de compte, références de transaction).

### 1.5 Batch Processing

| Job batch | Fréquence | Description |
|-----------|-----------|-------------|
| Fin de journée (EOD) | Quotidien 23h | Calcul des soldes, intérêts, écritures comptables |
| Réconciliation | Quotidien 02h | Rapprochement des transactions avec les systèmes externes |
| Reporting réglementaire | Hebdo/Mensuel | Génération COREP, FINREP, FATCA, CRS |
| Purge / Archivage | Mensuel | Archivage des transactions > 10 ans |
| KYC / AML screening | Continu + batch | Vérification des listes de sanctions, détection de fraude |

### 1.6 Intégrations Existantes

| Système externe | Protocole | Usage |
|----------------|-----------|-------|
| SWIFT Alliance Lite2 | MQ Series / fichiers ISO 20022 | Virements internationaux |
| Core Banking (mainframe) | CICS/MQ / fichier plat | Comptabilité générale, grand livre |
| Système de paiement national (SEPA/TARGET2) | ISO 20022 / EBICS | Virements SEPA, prélèvements |
| Fournisseur KYC/AML | REST API | Vérification d'identité, listes de sanctions |
| Scoring crédit (Bureau de crédit) | SOAP/REST | Score de solvabilité |
| Plateforme SMS/Email | SMTP / API REST | Notifications transactionnelles |
| Agrégateurs DSP2 | REST API (Berlin Group) | Accès aux comptes (AISP/PISP) |
| Data Warehouse | ETL (Talend/Informatica) | Reporting décisionnel |

---

## 2. Dette Technique

### 2.1 Couplage Fort Inter-modules

- **Dépendances circulaires** : `CompteService` ↔ `PaiementService` ↔ `VirementService`. Impossible de modifier un module sans risque de régression sur les autres.
- **Transactions distribuées de fait** : Une seule transaction JPA couvre des opérations sur comptes, paiements et notifications. Découper implique de repenser la cohérence transactionnelle (Saga pattern).
- **Modèle de données partagé** : Les entités JPA sont réutilisées comme DTO à travers les couches, brisant l'encapsulation.

### 2.2 Base de Données Monolithique ("God Database")

- **Schéma unique** : ~500 tables dans un seul schéma, sans séparation logique par domaine.
- **Contraintes d'intégrité croisées** : Clés étrangères entre tables de domaines différents (ex. `PAYMENT.ACCOUNT_ID → ACCOUNT.ID`, `CREDIT.KYC_CHECK_ID → KYC_CHECK.ID`).
- **Procédures stockées critiques** : Logique métier embarquée dans la base, non testable unitairement, non versionnable.
- **Performance** : Requêtes SQL complexes avec 8-12 jointures, temps de réponse dégradés aux heures de pointe.

### 2.3 Absence de Tests Automatisés

| Type de test | Couverture estimée | Commentaire |
|-------------|-------------------|-------------|
| Tests unitaires | ~15-25% | Principalement sur les utilitaires, rarement sur les services métier |
| Tests d'intégration | ~5-10% | Quelques tests Spring avec base H2, non représentatifs |
| Tests E2E | Manuels | Campagnes de test manuelles avant chaque release (2-3 semaines) |
| Tests de performance | Ponctuels | Pas de baseline, pas de tests de charge automatisés |

### 2.4 Déploiement et Opérations

- **Déploiement** : Semi-manuel. Build Maven/Gradle, puis copie du WAR sur les serveurs via scripts bash ou Ansible basique. Fenêtre de déploiement le week-end uniquement.
- **Fréquence de release** : 4-6 releases par an (cycle trimestriel).
- **Environnements** : DEV → QA → UAT → PROD, avec des dérives de configuration entre environnements.
- **Monitoring** : Logs applicatifs (Log4j/Logback) + surveillance infrastructure (Nagios/Zabbix). Pas de tracing distribué, pas de métriques métier temps réel.
- **Pas de conteneurisation** : Déploiement sur des VM bare-metal ou VMware.

### 2.5 Autres Points de Dette

- **Java 8/11** : Version potentiellement ancienne, dépendances non maintenues.
- **Spring Boot 2.x** : Possiblement en fin de support.
- **Sécurité** : Gestion des secrets en fichiers de propriétés, rotation manuelle des certificats.
- **Documentation** : Fragmentaire, Confluence non à jour, Javadoc absente sur le code métier critique.

---

## 3. Domaines Fonctionnels Identifiés (Bounded Contexts DDD)

```
┌─────────────────────────────────────────────────────────────────┐
│                    DOMAINES IDENTIFIÉS (DDD)                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   COMPTES    │  │  PAIEMENTS   │  │     VIREMENTS        │  │
│  │              │  │              │  │                      │  │
│  │ - Ouverture  │  │ - CB/Débit   │  │ - SEPA SCT/SDD      │  │
│  │ - Clôture    │  │ - Prélèvem.  │  │ - SWIFT/International│  │
│  │ - Soldes     │  │ - Chèques    │  │ - Instantané (SCT    │  │
│  │ - Relevés    │  │ - Autoris.   │  │   Inst)              │  │
│  │ - Multi-dev. │  │              │  │                      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   CRÉDITS    │  │   KYC/AML    │  │     REPORTING        │  │
│  │              │  │              │  │                      │  │
│  │ - Scoring    │  │ - Identité   │  │ - Réglementaire      │  │
│  │ - Simulation │  │ - Sanctions  │  │   (COREP, FINREP)    │  │
│  │ - Octroi     │  │ - PEP        │  │ - Décisionnel (BI)   │  │
│  │ - Suivi      │  │ - Détection  │  │ - Comptable          │  │
│  │ - Recouvrem. │  │   fraude     │  │                      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ NOTIFICATION │  │    AUDIT     │  │   RÉFÉRENTIEL        │  │
│  │              │  │              │  │   CLIENT              │  │
│  │ - Email      │  │ - Piste      │  │                      │  │
│  │ - SMS        │  │   d'audit    │  │ - Données client     │  │
│  │ - Push       │  │ - Traçabil.  │  │ - Produits/Tarifs    │  │
│  │ - Courrier   │  │ - Conformité │  │ - Agences/Réseau     │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.1 Matrice de Dépendances Inter-domaines

| Domaine | Dépend de | Nature de la dépendance |
|---------|-----------|------------------------|
| Comptes | Référentiel Client, KYC/AML | Synchrone (validation à l'ouverture) |
| Paiements | Comptes | Synchrone (vérification solde, débit) |
| Virements | Comptes, Paiements | Synchrone (orchestration) |
| Crédits | Comptes, KYC/AML, Référentiel Client | Synchrone (scoring, octroi) |
| KYC/AML | Référentiel Client | Synchrone + asynchrone (screening continu) |
| Reporting | Tous les domaines | Asynchrone (lecture seule, agrégation) |
| Notification | Tous les domaines | Asynchrone (événementiel) |
| Audit | Tous les domaines | Asynchrone (événementiel) |

### 3.2 Candidats Prioritaires à l'Extraction

1. **Notification** - Faible couplage, nature événementielle, extraction à faible risque.
2. **Audit / Traçabilité** - Consommateur pur d'événements, aucune dépendance entrante.
3. **KYC/AML** - Domaine réglementaire autonome, fréquence de changement élevée.
4. **Reporting** - Lecture seule, peut fonctionner sur une base répliquée (CQRS).
5. **Paiements** - Domaine à fort volume, bénéfice de scalabilité horizontal.
6. **Comptes** - Noyau dur, extraction en dernier (risque maximal).

---

## 4. Dépendances et Intégrations - Analyse Détaillée

### 4.1 Dépendances Techniques

| Composant | Version estimée | Risque |
|-----------|----------------|--------|
| Java | 8 ou 11 | Moyen - Migration vers 17/21 nécessaire |
| Spring Boot | 2.x | Moyen - Fin de support, migration vers 3.x |
| Hibernate/JPA | 5.x | Faible - Compatible avec extraction |
| Oracle DB | 12c/19c | Élevé - Procédures stockées, licences |
| Apache ActiveMQ | 5.x | Moyen - Migration vers Kafka |
| Quartz Scheduler | 2.x | Moyen - Remplacement par Spring Cloud Task / Kubernetes CronJobs |
| Log4j | 1.x/2.x | Élevé - Vulnérabilités connues (Log4Shell) |

### 4.2 Intégrations Critiques (Points d'Attention Migration)

**SWIFT** : L'intégration SWIFT utilise des connecteurs MQ Series avec des formats ISO 20022 XML. La migration implique de maintenir la compatibilité des messages et la certification SWIFT.

**Core Banking Mainframe** : Communication par fichiers plats et MQ. Contrat d'interface rigide. Tout changement nécessite une coordination avec l'équipe mainframe (délais typiques : 3-6 mois).

**DSP2/PSD2** : Les API d'accès aux comptes sont réglementairement obligatoires. Toute interruption de service expose à des sanctions de l'ACPR/BCE.

---

## 5. Points de Friction et Risques de Migration

### 5.1 Risques Critiques

| # | Risque | Impact | Probabilité | Mitigation |
|---|--------|--------|-------------|------------|
| R1 | Incohérence de données lors du découpage de la base | Perte financière, non-conformité réglementaire | Élevée | Approche Strangler Fig, double-écriture avec réconciliation |
| R2 | Transactions distribuées (2PC impossible en microservices) | Opérations bancaires partiellement exécutées | Élevée | Pattern Saga (orchestration ou chorégraphie) |
| R3 | Interruption des API DSP2 pendant la migration | Sanctions réglementaires | Moyenne | Facade API stable devant les microservices |
| R4 | Perte de logique métier dans les procédures stockées | Comportements inattendus | Élevée | Extraction et réécriture en Java, tests de non-régression |
| R5 | Résistance organisationnelle (équipes habituées au monolithe) | Retard, échec du projet | Élevée | Formation, accompagnement au changement, équipes pizza |
| R6 | Complexité opérationnelle Kubernetes (observabilité, réseau, sécurité) | Incidents en production | Moyenne | Montée en compétence, SRE dédié, adoption progressive |

### 5.2 Points de Friction Techniques

- **Identifiants et séquences** : Les séquences Oracle partagées doivent être remplacées par des identifiants distribués (UUID v7, Snowflake ID).
- **Sessions HTTP** : Le monolithe utilise des sessions serveur (sticky sessions). Les microservices nécessitent une authentification stateless (JWT/OAuth2).
- **Fichiers de configuration** : Propriétés Spring en fichiers `.properties` locaux. Migration vers ConfigMap/Secrets Kubernetes + Spring Cloud Config.
- **Batch EOD** : Les jobs de fin de journée accèdent à toutes les tables. Ils devront être décomposés en jobs par domaine avec orchestration (Kafka, Temporal).
- **Reporting SQL** : Les requêtes de reporting font des jointures sur 10+ tables de domaines différents. Nécessite un Event Store ou une base de lecture dédiée (CQRS).

### 5.3 Contraintes Réglementaires

- **Traçabilité** : Toute opération bancaire doit être tracée de bout en bout (piste d'audit). Le tracing distribué (OpenTelemetry) est obligatoire.
- **Résilience** : Les services de paiement ont des SLA contractuels (99.95% uptime). Le pattern Circuit Breaker est indispensable.
- **Données personnelles (RGPD)** : Le découpage en microservices multiplie les points de stockage de données personnelles. Cartographie et DPO impliqués.
- **PCA/PRA** : Le plan de continuité/reprise d'activité doit être redéfini pour une architecture distribuée.

---

## 6. Recommandations Préliminaires

### 6.1 Stratégie de Migration Recommandée

1. **Strangler Fig Pattern** : Migration progressive module par module, le monolithe coexiste avec les microservices pendant 18-24 mois.
2. **Ordre d'extraction** : Notification → Audit → KYC/AML → Reporting → Paiements → Virements → Crédits → Comptes.
3. **Event-Driven dès le départ** : Mise en place de Kafka comme backbone événementiel avant la première extraction.
4. **Database per Service** : Chaque microservice possède sa propre base de données. Migration progressive avec Change Data Capture (Debezium) pendant la transition.

### 6.2 Prérequis Avant Migration

- [ ] Mise en place d'une suite de tests de non-régression sur le monolithe
- [ ] Cartographie exhaustive des procédures stockées et de leur logique
- [ ] Mise en place de l'infrastructure Kubernetes (clusters, CI/CD, observabilité)
- [ ] Formation des équipes (Kubernetes, Kafka, DDD, patterns microservices)
- [ ] Définition des contrats d'API entre domaines (API-first, OpenAPI 3.x)
- [ ] Mise en place du tracing distribué (OpenTelemetry) sur le monolithe existant

---

## Annexe : Glossaire

| Terme | Définition |
|-------|-----------|
| EOD | End of Day - Traitements de fin de journée |
| SEPA SCT | Single Euro Payments Area - SEPA Credit Transfer |
| SDD | SEPA Direct Debit |
| DSP2/PSD2 | Directive sur les Services de Paiement (2e révision) |
| AISP | Account Information Service Provider |
| PISP | Payment Initiation Service Provider |
| COREP | Common Reporting - reporting prudentiel |
| FINREP | Financial Reporting - reporting financier |
| PCA/PRA | Plan de Continuité/Reprise d'Activité |
| ACPR | Autorité de Contrôle Prudentiel et de Résolution |
