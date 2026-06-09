---
title: "Options d'architecture de données — Migration monolithe bancaire"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-data-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'Architecture de Données — Migration Monolithe Bancaire → Microservices

## Synthèse exécutive

Ce document approfondit les choix d'architecture de données pour la migration de la God Database (~500 tables, ~200 procédures stockées, schéma Oracle/PostgreSQL unique) vers un modèle Database per Service. Il s'inscrit en complément de l'analyse existant et des options de solution, et traite 6 sujets structurants :

1. Décomposition de la base monolithique
2. Base de données par service (choix technologiques)
3. Pattern CQRS / Event Sourcing
4. Change Data Capture (CDC)
5. Gestion des transactions distribuées
6. Data governance (catalogue, lineage, RGPD)

**Contraintes rappelées** : PCI-DSS v4, DORA Art. 17-23, RGPD (droit à l'oubli distribué), SLA 99,99%, 9 bounded contexts identifiés, stack cible Spring Boot 3.x / Java 21 / Kafka / K8s.

---

## 1. Décomposition de la base monolithique

### 1.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Big Bang split** | Découpage simultané de toutes les tables par bounded context, migration des données en une fenêtre planifiée |
| B | **Extraction progressive (Strangler Fig Data)** | Migration table par table, domaine par domaine, avec CDC bidirectionnel pendant la cohabitation |
| C | **Shared Database transitoire** | Conservation de la base unique avec séparation logique par schémas PostgreSQL, puis extraction physique ultérieure |

### 1.2 Matrice de décision

| Critère (poids) | A — Big Bang split | B — Extraction progressive | C — Shared DB transitoire |
|---|---|---|---|
| Zero downtime (30%) | 1 — Fenêtre de migration = interruption de service | 5 — Migration transparente par domaine | 4 — Pas de migration initiale, mais contention |
| Cohérence des données (25%) | 3 — Cohérence garantie après bascule, mais risque pendant | 3 — Eventual consistency pendant la transition, CDC à réconcilier | 5 — Cohérence native (même base) |
| Risque projet (20%) | 1 — Effet tunnel, pas de retour arrière possible | 4 — Retour arrière par domaine, progression incrémentale | 5 — Risque minimal, mais repousse le problème |
| Durée / effort (15%) | 2 — Durée compressée mais effort massif concentré | 3 — Effort étalé sur 18-24 mois | 4 — Effort initial faible |
| Alignement cible Database-per-Service (10%) | 5 — Cible atteinte immédiatement | 4 — Cible atteinte progressivement | 1 — Cible non atteinte, couplage maintenu |
| **Score pondéré** | **1,95** | **3,90** | **3,85** |

### 1.3 Recommandation

**→ Option B — Extraction progressive**, avec utilisation transitoire de l'option C comme étape intermédiaire.

**Approche en 3 phases :**

```
Phase 1 (M0-M6) : Shared DB avec schémas logiques séparés
┌─────────────────────────────────────────────────┐
│         BASE MONOLITHIQUE (Oracle/PostgreSQL)    │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │schema_   │ │schema_   │ │schema_legacy     │ │
│  │notif     │ │audit     │ │(reste monolithe) │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
│              Debezium CDC → Kafka                │
└─────────────────────────────────────────────────┘

Phase 2 (M6-M18) : Extraction physique domaine par domaine
┌────────────┐  ┌────────────┐  ┌─────────────────┐
│ PgSQL      │  │ PgSQL      │  │ BASE LEGACY     │
│ Notif DB   │  │ Audit DB   │  │ (shrinking)     │
└──────┬─────┘  └──────┬─────┘  └────────┬────────┘
       └───────────────┴─────── Kafka ───┘
          Debezium CDC bidirectionnel

Phase 3 (M18+) : Database per Service complète
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│ Comptes  │ │Paiements │ │Virements │ │ Crédits  │
│  PgSQL   │ │  PgSQL   │ │  PgSQL   │ │  PgSQL   │
└────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
     └────────────┴────────────┴─────────────┘
               Kafka (source de vérité événementielle)
```

**Ordre de décomposition des tables :**

| Priorité | Domaine | Tables estimées | Risque | Justification |
|----------|---------|-----------------|--------|---------------|
| 1 | Notification | ~10-15 | Faible | Aucune FK entrante, fire-and-forget |
| 2 | Audit | ~15-20 | Faible | Consommateur pur, append-only |
| 3 | KYC/AML | ~30-40 | Moyen | Domaine autonome, peu de FK croisées |
| 4 | Reporting | ~20-30 | Moyen | Lecture seule, CQRS naturel |
| 5 | Paiements | ~60-80 | Élevé | Fort volume, FK vers Comptes |
| 6 | Virements | ~40-50 | Élevé | FK vers Comptes + Paiements |
| 7 | Crédits | ~50-60 | Élevé | FK vers Comptes + KYC |
| 8 | Référentiel Client | ~40-50 | Élevé | Données personnelles RGPD, référencé partout |
| 9 | Comptes | ~80-100 | Critique | Noyau dur, dépendance universelle |

**Gestion des clés étrangères inter-domaines :**

```sql
-- AVANT : FK physique inter-domaines
ALTER TABLE payment ADD CONSTRAINT fk_payment_account
  FOREIGN KEY (account_id) REFERENCES account(id);

-- APRÈS : FK supprimée, remplacement par :
-- 1. Référence logique (account_id stocké sans FK)
-- 2. Validation par appel synchrone (gRPC) au service Comptes
-- 3. Événement Kafka CompteCreé / CompteSupprimé pour maintenir un cache local
```

**Risques résiduels :** intégrité référentielle relâchée pendant la transition → mettre en place des jobs de réconciliation quotidiens comparant les identifiants inter-domaines.

---

## 2. Base de données par service — Choix technologiques

### 2.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **PostgreSQL partout** | PostgreSQL comme base unique pour tous les microservices, extensions spécialisées selon le besoin |
| B | **Polyglot persistence** | PostgreSQL (transactionnel) + MongoDB (documents/KYC) + Redis (cache/sessions) + Elasticsearch (recherche) |
| C | **PostgreSQL + TimescaleDB** | PostgreSQL pour le transactionnel + TimescaleDB pour les séries temporelles (métriques, historique transactions, reporting) |

### 2.2 Matrice de décision

| Critère (poids) | A — PostgreSQL partout | B — Polyglot | C — PgSQL + TimescaleDB |
|---|---|---|---|
| Complexité opérationnelle (25%) | 5 — Une seule techno à opérer, DBA unique | 1 — N technologies, N expertises, N procédures de backup/restore | 4 — TimescaleDB = extension PgSQL, même tooling |
| Adéquation fonctionnelle (25%) | 3 — PgSQL couvre 90% des cas, sous-optimal pour documents/cache | 5 — Chaque techno optimale pour son cas d'usage | 4 — Excellente gestion des séries temporelles pour reporting/audit |
| Conformité PCI-DSS (20%) | 5 — Chiffrement TDE, audit logging, pgAudit matures | 2 — Chaque techno nécessite sa propre certification PCI-DSS dans le CDE | 4 — Même stack PCI-DSS que PostgreSQL |
| Performance (15%) | 3 — Bonne, mais JSONB < MongoDB natif pour les documents | 5 — Chaque techno optimale dans son domaine | 4 — Requêtes temporelles 10-100x plus rapides que PgSQL natif |
| Coût (compétences + licences) (15%) | 5 — Compétence PgSQL mutualisée, pas de licence | 2 — Multiplication des compétences et des coûts de licence | 4 — TimescaleDB Community = gratuit, compétences PgSQL réutilisées |
| **Score pondéré** | **4,20** | **2,65** | **4,00** |

### 2.3 Recommandation

**→ Option A — PostgreSQL partout**, avec adoption ciblée de TimescaleDB (option C) pour le domaine Reporting.

**Justification :**

- La **complexité opérationnelle** est le critère dominant pour une équipe en montée de compétences microservices. Ajouter MongoDB, Redis et Elasticsearch en plus de Kafka, Temporal, Istio et K8s est un risque opérationnel majeur.
- PostgreSQL couvre les besoins transactionnels (ACID), documentaires (JSONB + GIN indexes), recherche full-text (tsvector), et cache applicatif (via Spring Cache + Caffeine côté applicatif).
- **TimescaleDB** est adopté uniquement pour le microservice Reporting, où les requêtes temporelles sur l'historique de transactions sont critiques (agrégations COREP/FINREP, dashboards temps réel).
- **Redis** est autorisé uniquement comme **cache distribué et session store** (pas comme base de données primaire), hors périmètre CDE PCI-DSS.

**Schéma de mapping domaine → technologie :**

| Microservice | Base primaire | Justification |
|---|---|---|
| Comptes | PostgreSQL 16 | Transactionnel ACID, données structurées |
| Paiements | PostgreSQL 16 | Fort volume transactionnel, partitionnement par date |
| Virements | PostgreSQL 16 | Transactions ACID, états de workflow |
| Crédits | PostgreSQL 16 | Scoring, simulation, JSONB pour les dossiers |
| KYC/AML | PostgreSQL 16 | Documents KYC en JSONB, recherche full-text |
| Reporting | PostgreSQL 16 + TimescaleDB | Séries temporelles, agrégations réglementaires |
| Notification | PostgreSQL 16 | Faible volume, historique des envois |
| Audit | PostgreSQL 16 + TimescaleDB | Append-only, hypertables partitionnées |
| Référentiel Client | PostgreSQL 16 | Données maîtres, réplication logique |

**Exemple de schéma — Service Paiements :**

```sql
-- Schéma isolé : paiement_db
CREATE TABLE payment (
    id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    account_id      UUID NOT NULL,        -- Référence logique (pas de FK inter-DB)
    amount          NUMERIC(18,2) NOT NULL,
    currency        CHAR(3) NOT NULL DEFAULT 'EUR',
    type            VARCHAR(20) NOT NULL,  -- CB, PRELEVEMENT, CHEQUE
    status          VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    metadata        JSONB,                 -- Données additionnelles par type
    idempotency_key UUID UNIQUE NOT NULL   -- Idempotence des créations
) PARTITION BY RANGE (created_at);

-- Partitionnement mensuel pour les performances
CREATE TABLE payment_2026_01 PARTITION OF payment
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
-- ... (partitions auto-gérées par pg_partman)

-- Index pour les requêtes fréquentes
CREATE INDEX idx_payment_account ON payment (account_id, created_at DESC);
CREATE INDEX idx_payment_status ON payment (status) WHERE status IN ('PENDING', 'PROCESSING');

-- Outbox pattern pour Debezium CDC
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

**Risques résiduels :** PostgreSQL JSONB est moins performant que MongoDB natif pour des requêtes complexes sur documents imbriqués → acceptable car les cas d'usage KYC/AML n'impliquent pas de requêtes d'agrégation sur documents imbriqués profonds.

---

## 3. Pattern CQRS / Event Sourcing

### 3.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Full Event Sourcing** | Kafka comme source de vérité, tous les états reconstitués par projection des événements. Pas de tables relationnelles en écriture. |
| B | **CQRS sélectif (sans Event Sourcing)** | Séparation commandes/queries sur les domaines qui le justifient. Modèle d'écriture classique (CRUD), modèle de lecture dénormalisé alimenté par Kafka. |
| C | **Pas de CQRS** | Modèle unique CRUD pour tous les services, lecture et écriture sur la même base. |

### 3.2 Matrice de décision

| Critère (poids) | A — Full Event Sourcing | B — CQRS sélectif | C — Pas de CQRS |
|---|---|---|---|
| Complexité d'implémentation (25%) | 1 — Refonte totale du modèle de persistance, snapshots, event versioning, event upcasting | 4 — Complexité localisée aux domaines concernés | 5 — Modèle classique, compétences existantes |
| Traçabilité / audit (20%) | 5 — Historique complet natif, reconstitution d'état à tout instant | 4 — Traçabilité par événements Kafka + audit table classique | 2 — Audit par triggers/tables d'audit, perte de l'historique intermédiaire |
| Performance en lecture (20%) | 4 — Projections optimisées par cas d'usage | 5 — Modèles de lecture dénormalisés, requêtes rapides | 3 — Requêtes sur modèle normalisé, jointures coûteuses pour le reporting |
| Faisabilité migration (20%) | 1 — Migration impossible depuis un monolithe CRUD sans réécriture totale | 4 — Migration incrémentale, CQRS ajouté domaine par domaine | 5 — Pas de changement de paradigme |
| Scalabilité lecture vs écriture (15%) | 5 — Scaling indépendant lecture/écriture | 4 — Scaling indépendant sur les domaines CQRS | 2 — Même modèle = même scaling |
| **Score pondéré** | **2,80** | **4,20** | **3,50** |

### 3.3 Recommandation

**→ Option B — CQRS sélectif (sans Event Sourcing global)**

Le CQRS est appliqué **uniquement** aux domaines où la séparation lecture/écriture apporte un bénéfice mesurable :

| Domaine | CQRS ? | Justification |
|---|---|---|
| Reporting | **Oui** | Requêtes d'agrégation sur tous les domaines, base de lecture dénormalisée alimentée par événements Kafka |
| Paiements | **Oui** | Fort volume de lectures (historique, recherche), écriture transactionnelle séparée |
| Comptes | **Oui** | Consultation de solde (lecture haute fréquence) vs opérations comptables (écriture transactionnelle) |
| Audit | **Oui** | Append-only en écriture, requêtes complexes en lecture (investigations, conformité) |
| KYC/AML | Non | Volume modéré, modèle CRUD suffisant |
| Crédits | Non | Processus linéaire (dossier → scoring → octroi), pas de divergence lecture/écriture |
| Virements | Non | Workflow orchestré (Temporal), état lisible depuis le workflow |
| Notification | Non | Fire-and-forget, pas de requête de lecture complexe |
| Référentiel Client | Non | Données maîtres, lectures et écritures sur le même modèle |

**Architecture CQRS pour le domaine Reporting :**

```
┌──────────────────────────────────────────────────────┐
│                    KAFKA TOPICS                       │
│  comptes.events, paiements.events, virements.events  │
│  credits.events, kyc.events, audit.events            │
└──────────┬──────────────────────────┬────────────────┘
           │                          │
  ┌────────▼────────┐       ┌────────▼────────┐
  │  Kafka Connect  │       │  Kafka Streams  │
  │  (Sink → PgSQL) │       │  (agrégation    │
  │                 │       │   temps réel)   │
  └────────┬────────┘       └────────┬────────┘
           │                         │
  ┌────────▼─────────────────────────▼────────┐
  │     REPORTING READ DB (PostgreSQL +        │
  │     TimescaleDB)                           │
  │                                            │
  │  ┌─────────────────────────────────────┐   │
  │  │ vue_soldes_consolides               │   │
  │  │ vue_transactions_par_client         │   │
  │  │ vue_reporting_corep                 │   │
  │  │ hypertable_metriques_paiements      │   │
  │  └─────────────────────────────────────┘   │
  └────────────────────────────────────────────┘
           │
  ┌────────▼────────┐
  │  API Reporting  │  ← Queries optimisées, pas de jointures cross-domain
  │  (lecture seule)│
  └─────────────────┘
```

**Risques résiduels :** décalage temporel entre l'écriture et la visibilité en lecture (eventual consistency). Pour le solde de compte, latence maximale acceptable = 2 secondes. Monitorer le consumer lag Kafka.

---

## 4. Change Data Capture (CDC)

### 4.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Debezium (log-based CDC)** | Lecture des WAL PostgreSQL / Redo Logs Oracle via Kafka Connect, capture non-intrusive de chaque changement |
| B | **Oracle GoldenGate** | CDC propriétaire Oracle, réplication temps réel, haute performance |
| C | **Application-level events (Outbox pattern)** | L'application écrit les événements dans une table outbox, un poller ou Debezium lit la table outbox et publie sur Kafka |

### 4.2 Matrice de décision

| Critère (poids) | A — Debezium | B — Oracle GoldenGate | C — Application-level (Outbox) |
|---|---|---|---|
| Non-intrusivité (20%) | 5 — Lecture du WAL, aucun changement applicatif | 5 — Lecture des redo logs | 3 — Nécessite modification du code applicatif pour écrire dans l'outbox |
| Couverture legacy (20%) | 5 — Capture les changements y compris des procédures stockées et batch | 5 — Idem | 1 — Ne capture que les changements faits via l'application (pas les procédures stockées) |
| Coût / licences (15%) | 5 — Open source (Apache 2.0) | 1 — Licence Oracle très coûteuse (~100K+/an) | 5 — Pas de coût additionnel |
| Fiabilité / ordering (15%) | 4 — At-least-once, ordering par partition, nécessite gestion de l'idempotence | 5 — Exactly-once dans l'écosystème Oracle | 4 — At-least-once, ordering garanti par la table outbox |
| Contrôle du format d'événement (10%) | 2 — Format imposé par le schéma de la table (change event), transformation via SMT | 2 — Format Oracle-centric | 5 — Format événement entièrement contrôlé par le développeur |
| Écosystème / communauté (10%) | 5 — Communauté active, intégration Kafka Connect native | 3 — Écosystème Oracle fermé | 4 — Pattern standard, bien documenté |
| Performance (10%) | 4 — Latence ~100ms-1s, suffisant pour la majorité des cas | 5 — Latence sub-seconde optimisée | 3 — Dépend de la fréquence de polling (ou Debezium sur l'outbox) |
| **Score pondéré** | **4,25** | **3,55** | **3,25** |

### 4.3 Recommandation

**→ Option A (Debezium) pour la phase transitoire + Option C (Outbox) pour les nouveaux microservices**

**Stratégie en deux temps :**

1. **Phase transitoire (M0-M18)** : Debezium lit les WAL de la base monolithique et publie sur Kafka. Ceci capture **tous** les changements, y compris ceux des procédures stockées et des jobs batch que l'on ne contrôle pas.

2. **État cible (M18+)** : Chaque microservice utilise le **Transactional Outbox Pattern**. L'événement est écrit dans la même transaction que la mutation métier. Debezium (ou un poller) lit la table outbox et publie sur Kafka.

```
PHASE TRANSITOIRE                          ÉTAT CIBLE
┌─────────────────┐                       ┌─────────────────┐
│ MONOLITHE       │                       │ MICROSERVICE    │
│                 │                       │                 │
│ UPDATE account  │                       │ BEGIN TX        │
│ SET balance=... │                       │  UPDATE account │
│                 │                       │  INSERT INTO    │
│ (pas de code    │                       │   outbox(event) │
│  événementiel)  │                       │ COMMIT          │
└────────┬────────┘                       └────────┬────────┘
         │ WAL                                     │ WAL
┌────────▼────────┐                       ┌────────▼────────┐
│ DEBEZIUM        │                       │ DEBEZIUM        │
│ (WAL reader)    │                       │ (outbox reader) │
│                 │                       │                 │
│ Change event:   │                       │ Business event: │
│ {table, before, │                       │ {type: "PAYMENT │
│  after, op}     │                       │  _COMPLETED",   │
│                 │                       │  payload: {...}} │
└────────┬────────┘                       └────────┬────────┘
         │                                         │
    ┌────▼─────────────────────────────────────────▼────┐
    │                    KAFKA                           │
    └───────────────────────────────────────────────────┘
```

**Configuration Debezium critique pour le contexte bancaire :**

```json
{
  "name": "monolith-cdc-connector",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "monolith-db.internal",
    "database.port": "5432",
    "database.dbname": "bankdb",
    "plugin.name": "pgoutput",
    "slot.name": "debezium_migration",
    "publication.name": "dbz_publication",
    "table.include.list": "public.account,public.payment,public.transfer",
    "column.exclude.list": "public.account.ssn,public.account.tax_id",
    "transforms": "route,filter",
    "transforms.route.type": "io.debezium.transforms.ByLogicalTableRouter",
    "transforms.route.topic.regex": "(.*)\\.(.*)",
    "transforms.route.topic.replacement": "$2.cdc.events",
    "tombstones.on.delete": "true",
    "snapshot.mode": "initial",
    "heartbeat.interval.ms": "10000",
    "signal.data.collection": "public.debezium_signal"
  }
}
```

**Points critiques :**
- `column.exclude.list` : **obligatoire** pour exclure les données sensibles PCI-DSS (PAN, CVV) et RGPD (SSN) du flux CDC
- `snapshot.mode: initial` : snapshot complet au démarrage, puis incrémental
- `heartbeat.interval.ms` : évite l'accumulation de WAL sur les tables à faible activité

**Risques résiduels :** le slot de réplication Debezium, s'il est bloqué, provoque une accumulation de WAL pouvant saturer le disque → monitoring obligatoire du `pg_replication_slots` + alerting sur le lag.

---

## 5. Gestion des transactions distribuées

### 5.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Saga orchestrée (Temporal)** | L'orchestrateur coordonne les étapes et les compensations de manière explicite et déterministe |
| B | **Two-Phase Commit (2PC / XA)** | Protocole de commit distribué avec un coordinateur de transaction (JTA) |
| C | **Eventual consistency pure** | Chaque service traite indépendamment, réconciliation asynchrone, pas de coordination |

### 5.2 Matrice de décision

| Critère (poids) | A — Saga (Temporal) | B — 2PC / XA | C — Eventual consistency |
|---|---|---|---|
| Résilience / tolérance aux pannes (25%) | 5 — Compensations explicites, retry durable, replay | 1 — Blocage sur le coordinateur, lock distribué, fragile | 3 — Pas de coordination = pas de blocage, mais incohérences |
| Traçabilité réglementaire (25%) | 5 — Workflow complet visible, audit trail natif Temporal | 3 — Logs de transaction, mais opaques | 2 — Difficulté à prouver la cohérence globale aux régulateurs |
| Performance / latence (15%) | 3 — Overhead de l'orchestrateur (~10-50ms par step) | 2 — Locks distribués = latence et contention | 5 — Pas d'overhead de coordination |
| Scalabilité (15%) | 4 — Temporal scale horizontalement (sharding par namespace) | 1 — 2PC ne scale pas, goulot d'étranglement sur le coordinateur | 5 — Scale naturellement |
| Complexité opérationnelle (10%) | 3 — Cluster Temporal à opérer (3 replicas, PgSQL, Elasticsearch) | 2 — Coordinateur XA + drivers XA = configuration fragile | 4 — Pas d'infra supplémentaire |
| Compatibilité microservices (10%) | 5 — Pattern natif microservices | 1 — Anti-pattern en microservices (couplage fort) | 4 — Naturel en microservices |
| **Score pondéré** | **4,25** | **1,65** | **3,35** |

### 5.3 Recommandation

**→ Option A — Saga orchestrée (Temporal)** pour les flux critiques, **Option C** pour les flux non critiques.

**Classification des flux :**

| Flux | Pattern | Justification |
|---|---|---|
| Virement SEPA/SWIFT | Saga (Temporal) | Multi-étapes : validation compte → vérification AML → débit → émission SWIFT → confirmation |
| Ouverture de compte | Saga (Temporal) | KYC → création compte → attribution produits → notification |
| Octroi de crédit | Saga (Temporal) | Scoring → vérification KYC → approbation → création prêt → versement |
| Paiement CB (autorisation) | Synchrone (gRPC) | Latence < 100ms exigée, 2 services max (Paiements → Comptes) |
| Notification | Eventual consistency | Fire-and-forget, retry par Kafka |
| Alimentation reporting | Eventual consistency | Lecture asynchrone, décalage acceptable |
| Mise à jour audit trail | Eventual consistency | Append-only, pas de compensation nécessaire |

**Exemple de Saga — Virement international :**

```java
@WorkflowInterface
public interface VirementInternationalWorkflow {
    @WorkflowMethod
    VirementResult executerVirement(VirementRequest request);
}

@WorkflowImpl(taskQueues = "virement-queue")
public class VirementInternationalWorkflowImpl
        implements VirementInternationalWorkflow {

    // Activities (appels aux microservices)
    private final CompteActivities comptes = Workflow.newActivityStub(
        CompteActivities.class, ActivityOptions.newBuilder()
            .setStartToCloseTimeout(Duration.ofSeconds(30))
            .setRetryOptions(RetryOptions.newBuilder()
                .setMaximumAttempts(3).build())
            .build());

    private final AmlActivities aml = /* ... */;
    private final SwiftActivities swift = /* ... */;

    @Override
    public VirementResult executerVirement(VirementRequest req) {
        // Étape 1 : Vérification AML
        AmlCheckResult amlResult = aml.verifierAml(req.getDebiteur());
        if (!amlResult.isApprouve()) {
            return VirementResult.rejete("AML_REFUSE");
        }

        // Étape 2 : Débit du compte émetteur
        comptes.debiter(req.getCompteDebiteur(), req.getMontant());

        try {
            // Étape 3 : Émission SWIFT
            SwiftConfirmation swiftConf = swift.emettre(req.toSwiftMessage());

            // Étape 4 : Confirmation
            comptes.confirmerVirement(req.getCompteDebiteur(),
                                      swiftConf.getReference());
            return VirementResult.confirme(swiftConf.getReference());

        } catch (Exception e) {
            // COMPENSATION : re-crédit du compte en cas d'échec SWIFT
            comptes.crediter(req.getCompteDebiteur(), req.getMontant(),
                            "COMPENSATION_VIREMENT_" + req.getReference());
            return VirementResult.echoue(e.getMessage());
        }
    }
}
```

**Risques résiduels :** Temporal est un SPOF potentiel → déploiement HA (3+ replicas, persistence PostgreSQL, Elasticsearch pour la visibilité). Tester les scénarios de compensation en CI (chaos testing).

---

## 6. Data governance — Catalogue, lineage, RGPD

### 6.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Catalogue centralisé (DataHub/OpenMetadata) + lineage automatisé** | Catalogue de données fédéré, lineage capturé automatiquement depuis les schémas, Kafka topics et jobs, RGPD orchestré centralement |
| B | **Governance décentralisée (Data Mesh)** | Chaque domaine est responsable de ses données comme un produit, avec des standards partagés mais pas de catalogue centralisé |
| C | **Governance manuelle** | Documentation Confluence, cartographie Excel, processus RGPD manuels |

### 6.2 Matrice de décision

| Critère (poids) | A — Catalogue centralisé | B — Data Mesh | C — Governance manuelle |
|---|---|---|---|
| Conformité RGPD (30%) | 5 — Cartographie automatisée des données personnelles, lineage traçable, droit à l'oubli orchestrable | 3 — Chaque domaine gère sa conformité, risque de lacunes | 1 — Non auditable, erreurs humaines, non scalable |
| Conformité PCI-DSS (20%) | 5 — Identification automatique des données CDE, classification | 3 — Responsabilité distribuée, vérification complexe | 2 — Classification manuelle, oublis probables |
| Coût de mise en place (15%) | 2 — Infrastructure DataHub/OpenMetadata + intégration | 3 — Effort de standardisation et formation | 5 — Pas d'investissement technique |
| Scalabilité (15%) | 4 — Scale avec le nombre de services | 5 — Scale naturellement avec les équipes | 1 — Ne scale pas |
| Maturité organisationnelle requise (10%) | 3 — Nécessite un Data Office ou équipe data governance | 1 — Exige une maturité data avancée et une culture produit | 5 — Pas de prérequis |
| Auditabilité (10%) | 5 — Dashboard, lineage visuel, preuves exportables | 3 — Preuves distribuées à collecter | 1 — Pas de preuve structurée |
| **Score pondéré** | **4,10** | **2,95** | **1,90** |

### 6.3 Recommandation

**→ Option A — Catalogue centralisé (OpenMetadata)** avec responsabilités de domaine (emprunt à l'option B).

**Composants de la data governance :**

```
┌─────────────────────────────────────────────────────────┐
│                  OPENMETADATA                            │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────────┐ │
│  │Catalogue │  │ Lineage  │  │ Classification         │ │
│  │des       │  │ auto     │  │ PII / CDE / RGPD       │ │
│  │données   │  │ (Kafka + │  │                        │ │
│  │          │  │  PgSQL)  │  │ tag: pii.nom           │ │
│  │          │  │          │  │ tag: pci.pan            │ │
│  │          │  │          │  │ tag: rgpd.art17         │ │
│  └──────────┘  └──────────┘  └────────────────────────┘ │
│                                                          │
│  ┌──────────────────────────────────────────────────┐    │
│  │ Data Quality Rules                               │    │
│  │ - Complétude : account.email NOT NULL > 99,9%    │    │
│  │ - Unicité : payment.idempotency_key UNIQUE 100%  │    │
│  │ - Fraîcheur : reporting_read_db lag < 5s         │    │
│  └──────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

### 6.4 RGPD — Droit à l'oubli distribué

Le passage au Database per Service multiplie les points de stockage de données personnelles. Le droit à l'oubli (Art. 17 RGPD) devient un processus distribué.

**Architecture du droit à l'oubli :**

```
┌──────────────┐
│ Demande      │
│ d'effacement │
│ (DPO / API)  │
└──────┬───────┘
       │
┌──────▼───────────────────────────────────────────────┐
│            SAGA D'EFFACEMENT (Temporal)               │
│                                                       │
│  1. Interroger OpenMetadata → liste des services      │
│     détenant des données du client X                  │
│  2. Pour chaque service :                             │
│     a. Appeler API d'effacement du service            │
│     b. Vérifier la confirmation                       │
│     c. Logger le résultat dans l'audit trail          │
│  3. Traiter les cas spéciaux :                        │
│     - Rétention légale (ex: transactions < 10 ans)    │
│     - Pseudonymisation au lieu de suppression          │
│  4. Générer le certificat d'effacement                │
│                                                       │
│  Timeout global : 72h (délai RGPD = 30 jours)        │
└──────────────────────────────────────────────────────┘
```

**Cartographie des données personnelles par service :**

| Service | Données PII | Action Art. 17 | Rétention légale |
|---|---|---|---|
| Référentiel Client | Nom, prénom, adresse, email, téléphone, pièce d'identité | **Suppression** | Non (sauf litige en cours) |
| Comptes | Titulaire (ref client_id), IBAN | **Pseudonymisation** | 10 ans (Code monétaire et financier) |
| Paiements | Référence client dans metadata | **Pseudonymisation** | 10 ans |
| Virements | Nom bénéficiaire, IBAN bénéficiaire | **Pseudonymisation** | 10 ans |
| KYC/AML | Pièce d'identité, justificatifs | **Suppression** après fin relation + 5 ans | 5 ans post-relation (L561-12 CMF) |
| Notification | Email, téléphone, contenu message | **Suppression** | 3 ans (prospection) |
| Audit | Traces contenant des données client | **Pseudonymisation** | 10 ans |
| Reporting | Agrégats anonymisés | Pas d'action (données anonymes) | N/A |

**Pseudonymisation technique :**

```sql
-- Pseudonymisation irréversible pour les données sous rétention légale
UPDATE account
SET holder_name = 'PSEUDONYMISE_' || encode(sha256(holder_name::bytea), 'hex'),
    holder_email = NULL,
    holder_phone = NULL,
    pseudonymized = TRUE,
    pseudonymized_at = now()
WHERE client_id = :clientId;

-- Les transactions restent consultables pour les obligations légales
-- mais ne sont plus rattachables à une personne physique
```

**Risques résiduels :** les événements Kafka sont immuables — les messages contenant des données personnelles dans les topics à longue rétention doivent être traités par Kafka topic compaction avec tombstones, ou par chiffrement des données PII avec une clé par client (crypto-shredding : suppression de la clé = suppression effective des données).

---

## 7. Synthèse des recommandations

| # | Sujet | Recommandation | Score | Justification clé |
|---|---|---|---|---|
| 1 | Décomposition base | **Extraction progressive** (Strangler Fig Data) avec Shared DB transitoire | 3,90 | Zero downtime, retour arrière par domaine, compatible avec l'ordre d'extraction défini |
| 2 | Base par service | **PostgreSQL partout** + TimescaleDB pour Reporting/Audit | 4,20 | Complexité opérationnelle minimale, compétence mutualisée, PCI-DSS simplifié |
| 3 | CQRS / ES | **CQRS sélectif** (Reporting, Paiements, Comptes, Audit) sans Event Sourcing | 4,20 | Bénéfice ciblé sans la complexité ES, migration incrémentale |
| 4 | CDC | **Debezium** (transitoire) + **Outbox pattern** (cible) | 4,25 | Capture non-intrusive du legacy, contrôle du format événement en cible |
| 5 | Transactions distribuées | **Saga orchestrée (Temporal)** pour flux critiques | 4,25 | Traçabilité réglementaire, compensations explicites, conformité DORA |
| 6 | Data governance | **OpenMetadata** (catalogue centralisé) + RGPD via Saga + crypto-shredding Kafka | 4,10 | Conformité RGPD/PCI-DSS auditable, lineage automatisé |

---

## 8. Prochaines étapes

1. **Valider** ces options avec le DPO, le RSSI, et le QSA PCI-DSS
2. **Cartographier** les ~500 tables par bounded context (atelier DDD avec les experts métier)
3. **Prototyper** le pipeline Debezium sur un sous-ensemble de tables (domaine Notification)
4. **Définir les schémas Avro/Protobuf** des événements Kafka (registre de schémas Confluent)
5. **Rédiger les ADR** pour chaque décision d'architecture de données
6. **Planifier** l'atelier RGPD : cartographie PII × services × rétention légale

---

## Annexe : Glossaire données

| Terme | Définition |
|-------|-----------|
| CDC | Change Data Capture — capture des changements en base de données |
| CQRS | Command Query Responsibility Segregation — séparation des modèles d'écriture et de lecture |
| CDE | Cardholder Data Environment — périmètre PCI-DSS contenant les données de carte |
| Crypto-shredding | Suppression de la clé de chiffrement rendant les données illisibles |
| Outbox pattern | Table d'événements écrite dans la même transaction que la donnée métier |
| WAL | Write-Ahead Log — journal de transactions PostgreSQL |
| PII | Personally Identifiable Information — données à caractère personnel |
| Tombstone | Message Kafka avec clé non-nulle et valeur nulle, signalant une suppression lors de la compaction |
