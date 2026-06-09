---
title: "Options d'architecture données"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-data-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'architecture données — Cassandra IoT/SCADA

## Conventions

**Notation** : chaque critère est pondéré (1 à 5). Chaque option notée de 1 (faible) à 5 (excellent). Score pondéré = poids × note.

**Contexte hérité** : cluster 6 nœuds RF=3, 3 racks (2+2+2), TWCS, NetworkTopologyStrategy, OpenJDK 17 RHEL 9, environnement air-gapped industriel.

---

## 1. Modèle de données time-series — Stratégie de partitionnement

### 1.1 Options

#### Option A — Partition par capteur + jour

- **Description** : clé de partition = `(sensor_id, day)` où `day` est la date tronquée au jour (`2026-05-29`). Clustering column = `ts` (timestamp de la mesure).
- **Avantages** :
  - Taille de partition prévisible (~86 400 lignes/jour à 1 mesure/seconde)
  - Requêtes sur une journée = lecture d'une seule partition → performance optimale
  - Simplicité de raisonnement et de monitoring
  - Alignement naturel avec TWCS si `compaction_window_unit = DAYS`
- **Inconvénients** :
  - Si fréquence d'acquisition élevée (100 Hz+), la partition journalière peut dépasser les limites recommandées (~100 Mo par partition)
  - Pour 1 000 capteurs à 1 Hz, cela génère 1 000 partitions/jour — acceptable
- **Calcul de taille** : 1 capteur × 1 Hz × 86 400 s × ~50 octets/mesure ≈ 4,3 Mo/partition/jour

```cql
CREATE TABLE IF NOT EXISTS iot.sensor_readings_daily (
    sensor_id    TEXT,
    day          DATE,
    ts           TIMESTAMP,
    value        DOUBLE,
    quality      SMALLINT,
    PRIMARY KEY ((sensor_id, day), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'DAYS',
    'compaction_window_size': 1
  }
  AND default_time_to_live = 7776000;  -- 90 jours
```

#### Option B — Partition par capteur + heure

- **Description** : clé de partition = `(sensor_id, hour_bucket)` où `hour_bucket` est le timestamp tronqué à l'heure.
- **Avantages** :
  - Partitions plus petites (~3 600 lignes à 1 Hz) — idéal pour les capteurs haute fréquence
  - Alignement avec TWCS `compaction_window_unit = HOURS`
  - Meilleure distribution de la charge d'écriture sur le cluster
- **Inconvénients** :
  - Requêtes sur une journée = 24 partitions à lire → latence accrue en lecture multi-partition
  - Nombre de partitions beaucoup plus élevé (1 000 capteurs × 24 h = 24 000 partitions/jour)
  - Overhead de métadonnées Cassandra (bloom filters, index) proportionnel au nombre de partitions

```cql
CREATE TABLE IF NOT EXISTS iot.sensor_readings_hourly (
    sensor_id    TEXT,
    hour_bucket  TIMESTAMP,
    ts           TIMESTAMP,
    value        DOUBLE,
    quality      SMALLINT,
    PRIMARY KEY ((sensor_id, hour_bucket), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'HOURS',
    'compaction_window_size': 1
  }
  AND default_time_to_live = 7776000;
```

#### Option C — Bucketing custom adaptatif

- **Description** : clé de partition = `(sensor_id, bucket)` où `bucket` est calculé côté applicatif selon la fréquence du capteur. Capteurs lents (1/min) → bucket journalier. Capteurs rapides (100 Hz) → bucket de 10 minutes.
- **Avantages** :
  - Taille de partition homogène quel que soit le type de capteur
  - Optimisation fine par profil de capteur
  - Adapté aux environnements hétérogènes (capteurs de température à 1/min côtoyant des vibromètres à 1 kHz)
- **Inconvénients** :
  - Logique de bucketing à implémenter et maintenir côté applicatif
  - Complexité accrue pour les requêtes (le client doit connaître le schéma de bucketing)
  - Fenêtre TWCS plus difficile à aligner (le bucket applicatif ne correspond pas forcément à la fenêtre TWCS)
  - Debugging plus complexe

```cql
-- Exemple pour capteurs haute fréquence (bucket = 10 min)
CREATE TABLE IF NOT EXISTS iot.sensor_readings_hf (
    sensor_id    TEXT,
    bucket       TIMESTAMP,  -- tronqué à 10 min côté applicatif
    ts           TIMESTAMP,
    value        DOUBLE,
    quality      SMALLINT,
    PRIMARY KEY ((sensor_id, bucket), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'MINUTES',
    'compaction_window_size': 10
  }
  AND default_time_to_live = 2592000;  -- 30 jours (rétention plus courte pour les données HF)
```

### 1.2 Matrice de décision

| Critère | Poids | A — Jour | B — Heure | C — Custom |
|---|:---:|:---:|:---:|:---:|
| Simplicité du modèle | 4 | 5 (20) | 4 (16) | 2 (8) |
| Performance lectures journalières | 4 | 5 (20) | 3 (12) | 3 (12) |
| Adaptabilité capteurs haute fréquence | 3 | 3 (9) | 5 (15) | 5 (15) |
| Alignement TWCS | 5 | 5 (25) | 5 (25) | 3 (15) |
| Taille de partition contrôlée | 4 | 4 (16) | 5 (20) | 5 (20) |
| Maintenabilité applicative | 4 | 5 (20) | 4 (16) | 2 (8) |
| **Score total** | | **110** | **104** | **78** |

### 1.3 Recommandation

**Option A — Partition par capteur + jour** est recommandée pour la majorité des cas d'usage IoT/SCADA industriels où la fréquence d'acquisition est ≤ 1 Hz par capteur.

**Si des capteurs haute fréquence (> 10 Hz) existent**, utiliser l'**Option B — Partition par heure** pour ces tables spécifiques. Les deux schémas peuvent coexister dans le même keyspace (query-first design : une table par pattern d'accès).

L'Option C est déconseillée sauf contrainte très spécifique, en raison de la complexité applicative qu'elle impose.

---

## 2. Stratégie de keyspace

### 2.1 Options

#### Option A — Keyspace unique

- **Description** : un seul keyspace `iot` contenant toutes les tables (lectures capteurs, alarmes, événements, metadata).
- **Avantages** :
  - Simplicité de gestion (une seule stratégie de réplication à configurer)
  - Réparations et backups sur un seul keyspace
  - Simplification des droits d'accès
- **Inconvénients** :
  - Impossible de différencier la réplication par type de donnée
  - Un TTL unique par table, mais pas de rétention différenciée au niveau keyspace
  - Mélange de données à profils très différents (time-series haute volumétrie vs. metadata basse volumétrie)
  - Les réparations portent sur l'ensemble des données

```cql
CREATE KEYSPACE IF NOT EXISTS iot
  WITH replication = {
    'class': 'NetworkTopologyStrategy',
    'dc1': 3
  };
```

#### Option B — Multi-keyspace par type de donnée

- **Description** : séparation en keyspaces dédiés par nature de donnée : `iot_timeseries` (lectures capteurs), `iot_alarms` (alarmes/événements), `iot_metadata` (référentiel capteurs, configuration).
- **Avantages** :
  - Stratégies de compaction et TTL différenciées par keyspace/table
  - Réparations ciblées (`nodetool repair -ks iot_metadata` sans toucher aux données time-series)
  - Politique de sauvegarde différenciée (metadata = snapshot fréquent, time-series = pas de backup si TTL court)
  - Droits d'accès granulaires par keyspace (équipe OT sur `iot_timeseries`, superviseurs sur `iot_alarms`)
  - Monitoring différencié (métriques Cassandra par keyspace)
- **Inconvénients** :
  - Complexité de gestion accrue (N keyspaces à configurer, réparer, monitorer)
  - Pas de jointures cross-keyspace (idem en keyspace unique — Cassandra ne fait pas de jointures)

```cql
CREATE KEYSPACE IF NOT EXISTS iot_timeseries
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_alarms
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_metadata
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};
```

#### Option C — Multi-keyspace par zone usine

- **Description** : un keyspace par zone physique de l'usine (`iot_zone_a`, `iot_zone_b`), permettant une isolation logique par périmètre géographique.
- **Avantages** :
  - Isolation des données par zone opérationnelle
  - Possibilité de RF différent par zone (zone critique RF=3, zone secondaire RF=2)
  - Alignement avec le modèle organisationnel de l'usine
  - Facilite une future extension multi-datacenter (un DC par site industriel)
- **Inconvénients** :
  - Requêtes transversales (vue globale usine) nécessitent des lectures multi-keyspace côté applicatif
  - Prolifération de keyspaces si nombreuses zones
  - Maintenance opérationnelle lourde (réparations par keyspace × par zone)
  - Modèle de données couplé à la topologie physique de l'usine (fragile face aux réorganisations)

### 2.2 Matrice de décision

| Critère | Poids | A — Unique | B — Par type | C — Par zone |
|---|:---:|:---:|:---:|:---:|
| Simplicité opérationnelle | 4 | 5 (20) | 3 (12) | 2 (8) |
| Granularité de gestion (TTL, repair, backup) | 5 | 2 (10) | 5 (25) | 4 (20) |
| Isolation des droits d'accès | 3 | 2 (6) | 5 (15) | 4 (12) |
| Flexibilité d'évolution | 4 | 3 (12) | 5 (20) | 3 (12) |
| Requêtes transversales | 3 | 5 (15) | 4 (12) | 2 (6) |
| Alignement best practices Cassandra | 3 | 3 (9) | 5 (15) | 3 (9) |
| **Score total** | | **72** | **99** | **67** |

### 2.3 Recommandation

**Option B — Multi-keyspace par type de donnée** est recommandée. La séparation `iot_timeseries` / `iot_alarms` / `iot_metadata` permet une gestion opérationnelle fine (réparations ciblées, TTL différenciés, droits granulaires) sans la complexité de la segmentation par zone.

**Keyspaces recommandés :**

| Keyspace | Contenu | Compaction | TTL typique |
|---|---|---|---|
| `iot_timeseries` | Mesures capteurs (values, quality) | TWCS | 90 jours |
| `iot_alarms` | Alarmes, événements process | TWCS | 365 jours |
| `iot_metadata` | Référentiel capteurs, config, seuils | LCS (ou STCS) | Aucun (données persistantes) |

---

## 3. Politique de rétention (TTL)

### 3.1 Options

#### Option A — TTL au niveau table (`default_time_to_live`)

- **Description** : définition d'un TTL par défaut sur la table. Toute insertion sans TTL explicite hérite du TTL de la table.
- **Avantages** :
  - **Alignement TWCS parfait** : toutes les données d'une même fenêtre expirent ensemble → suppression de SSTables entières
  - Configuration centralisée, pas de logique côté applicatif
  - Modification dynamique possible via `ALTER TABLE`
  - Prévisibilité totale de la rétention
- **Inconvénients** :
  - Un seul TTL pour toute la table (pas de rétention différenciée par capteur ou par type de mesure)
  - Si certaines données doivent être conservées plus longtemps, nécessité d'une table séparée

```cql
-- TTL de 90 jours (7 776 000 secondes)
ALTER TABLE iot_timeseries.sensor_readings
  WITH default_time_to_live = 7776000;
```

#### Option B — TTL par insertion (côté applicatif)

- **Description** : chaque `INSERT` porte un TTL explicite via `USING TTL <seconds>`.
- **Avantages** :
  - Granularité maximale : TTL différent par capteur, par type de mesure, par criticité
  - Flexibilité pour les cas complexes (données critiques conservées plus longtemps)
- **Inconvénients** :
  - **Casse l'optimisation TWCS** : des données avec des TTL différents dans la même fenêtre TWCS ne seront pas purgées ensemble (la SSTable ne peut être supprimée que lorsque 100% de son contenu a expiré)
  - Logique de TTL à implémenter et maintenir côté applicatif
  - Risque d'oubli de TTL sur certaines insertions (données qui ne seront jamais purgées)
  - Complexité de debugging et de monitoring de la rétention

```cql
-- Exemple avec TTL variable
INSERT INTO iot_timeseries.sensor_readings (sensor_id, day, ts, value, quality)
  VALUES ('TEMP-001', '2026-05-29', '2026-05-29T10:30:00Z', 72.5, 192)
  USING TTL 7776000;  -- 90 jours

INSERT INTO iot_timeseries.sensor_readings (sensor_id, day, ts, value, quality)
  VALUES ('VIB-042', '2026-05-29', '2026-05-29T10:30:00Z', 3.2, 192)
  USING TTL 2592000;  -- 30 jours — TTL différent = TWCS inefficace !
```

#### Option C — Purge batch externe (sans TTL)

- **Description** : pas de TTL Cassandra. Les données sont purgées par un job batch externe (script, cron, Spark) qui exécute des `DELETE` par range de partition.
- **Avantages** :
  - Contrôle total sur le moment et le périmètre de la purge
  - Possibilité d'archiver avant suppression
  - Pas de dépendance au mécanisme de TTL/tombstones de Cassandra
- **Inconvénients** :
  - **Génère massivement des tombstones** : chaque `DELETE` crée un marker tombstone qui persiste jusqu'à `gc_grace_seconds` (10 jours par défaut)
  - Impact catastrophique sur les performances de lecture (scan de tombstones)
  - TWCS ne peut pas purger les SSTables par fenêtre (les données ne sont pas marquées comme TTL-expired)
  - Complexité opérationnelle du job de purge (scheduling, monitoring, gestion des erreurs)
  - Anti-pattern reconnu pour Cassandra time-series

### 3.2 Matrice de décision

| Critère | Poids | A — TTL table | B — TTL insertion | C — Purge batch |
|---|:---:|:---:|:---:|:---:|
| Alignement TWCS (purge SSTables) | 5 | 5 (25) | 2 (10) | 1 (5) |
| Simplicité opérationnelle | 4 | 5 (20) | 3 (12) | 2 (8) |
| Granularité de rétention | 3 | 2 (6) | 5 (15) | 5 (15) |
| Performance (pas de tombstones) | 5 | 5 (25) | 4 (20) | 1 (5) |
| Maintenabilité applicative | 4 | 5 (20) | 3 (12) | 2 (8) |
| Prévisibilité espace disque | 4 | 5 (20) | 3 (12) | 2 (8) |
| **Score total** | | **116** | **81** | **49** |

### 3.3 Recommandation

**Option A — TTL au niveau table** est fortement recommandée. C'est la seule option qui préserve l'optimisation TWCS (suppression de SSTables entières sans réécriture).

**Si des rétentions différenciées sont nécessaires**, la bonne pratique est de créer des tables séparées par profil de rétention :

```cql
-- Table rétention courte (30 jours) — données haute fréquence
CREATE TABLE iot_timeseries.readings_short_retention (...)
  WITH default_time_to_live = 2592000;

-- Table rétention longue (365 jours) — données critiques
CREATE TABLE iot_timeseries.readings_long_retention (...)
  WITH default_time_to_live = 31536000;
```

> **[DATA-ALERTE-01] Ne jamais mélanger TTL table et TTL par insertion sur une table TWCS.** Cela crée des données avec des dates d'expiration hétérogènes dans la même SSTable, empêchant la purge automatique.

---

## 4. Niveaux de consistance

### 4.1 Options

#### Option A — LOCAL_QUORUM systématique (lectures et écritures)

- **Description** : `LOCAL_QUORUM` pour toutes les opérations. Avec RF=3, exige 2 nœuds en accord pour chaque opération.
- **Avantages** :
  - **Consistance forte** : aucune lecture obsolète possible
  - Simplicité — une seule politique, pas de décision par requête
  - Tolérance à 1 panne nœud garantie
  - Alignement avec les exigences industrielles (données de process fiables)
- **Inconvénients** :
  - Latence d'écriture plus élevée (attente de 2 acquittements)
  - Débit d'écriture réduit par rapport à ONE (~50% de la capacité théorique)
  - En cas de maintenance d'un nœud, la marge de tolérance tombe à zéro

#### Option B — QUORUM écritures + LOCAL_ONE lectures

- **Description** : `LOCAL_QUORUM` pour les écritures (durabilité), `LOCAL_ONE` pour les lectures (performance).
- **Avantages** :
  - Débit de lecture maximal (un seul nœud à lire)
  - Latence de lecture minimale
  - Écritures durables (QUORUM)
  - Bon compromis pour les dashboards temps-réel (lecture fréquente, tolérance à une légère latence de propagation)
- **Inconvénients** :
  - Possibilité de lire des données pas encore propagées à toutes les réplicas (stale reads)
  - Fenêtre d'inconsistance entre l'écriture et la propagation (typiquement < 100 ms, mais variable sous charge)
  - Moins de garantie de fiabilité pour les lectures critiques (alarmes)

#### Option C — Consistance tunable par requête

- **Description** : niveau de consistance défini par le driver applicatif, par requête ou par type d'opération.
- **Avantages** :
  - Flexibilité maximale : `LOCAL_QUORUM` pour les alarmes, `LOCAL_ONE` pour les dashboards, `ANY` pour l'ingestion bulk
  - Optimisation fine performance/consistance par cas d'usage
- **Inconvénients** :
  - Complexité applicative (chaque requête doit spécifier son CL)
  - Risque d'erreur de configuration (un développeur qui oublie de spécifier le CL)
  - Difficulté de raisonnement global sur la cohérence des données
  - Debugging complexe (comportement variable selon le CL)

### 4.2 Matrice de décision

| Critère | Poids | A — LQ systématique | B — LQ write / L1 read | C — Tunable |
|---|:---:|:---:|:---:|:---:|
| Consistance des données | 5 | 5 (25) | 3 (15) | 4 (20) |
| Performance écriture (ingestion IoT) | 5 | 3 (15) | 3 (15) | 4 (20) |
| Performance lecture (dashboards) | 4 | 3 (12) | 5 (20) | 5 (20) |
| Simplicité opérationnelle | 4 | 5 (20) | 4 (16) | 2 (8) |
| Tolérance aux pannes | 4 | 4 (16) | 4 (16) | 3 (12) |
| Fiabilité alarmes/sécurité | 5 | 5 (25) | 3 (15) | 4 (20) |
| **Score total** | | **113** | **97** | **100** |

### 4.3 Recommandation

**Option A — LOCAL_QUORUM systématique** est recommandée pour un environnement industriel SCADA où la fiabilité des données prime sur la performance brute.

**Nuance opérationnelle** : avec un cluster 6 nœuds RF=3, la charge de LOCAL_QUORUM est largement absorbable. Le surcoût en latence est marginal face au gain en fiabilité.

**Si le débit d'ingestion devient un goulot d'étranglement avéré** (benchmarké, pas supposé), passer les écritures time-series non-critiques à `LOCAL_ONE` est une optimisation acceptable en second recours. Les lectures d'alarmes et de données de sécurité doivent rester à `LOCAL_QUORUM` dans tous les cas.

```java
// Exemple configuration driver Java
CqlSession session = CqlSession.builder()
    .withConfigLoader(DriverConfigLoader.programmaticBuilder()
        .withString(DefaultDriverOption.REQUEST_CONSISTENCY, "LOCAL_QUORUM")
        .build())
    .build();
```

---

## 5. Modèle d'accès — Design query-first

### 5.1 Patterns de requêtes IoT/SCADA typiques

| # | Pattern de requête | Fréquence | Criticité |
|---|---|---|---|
| Q1 | Dernière valeur d'un capteur | Très haute | Haute (affichage synoptique) |
| Q2 | Historique d'un capteur sur une plage horaire/journalière | Haute | Moyenne (trending) |
| Q3 | Alarmes actives (non acquittées) | Haute | Critique |
| Q4 | Historique d'alarmes par équipement sur une période | Moyenne | Haute (analyse incidents) |
| Q5 | Agrégats (min/max/avg) d'un capteur sur une période | Moyenne | Moyenne (rapports) |
| Q6 | Liste des capteurs d'une zone/équipement | Basse | Basse (configuration) |

### 5.2 Tables dérivées — Design query-first

#### Table T1 — Lectures capteurs (Q1, Q2)

Supporte Q1 (dernière valeur = `LIMIT 1` sur partition triée DESC) et Q2 (range scan sur `ts`).

```cql
CREATE TABLE iot_timeseries.sensor_readings (
    sensor_id    TEXT,
    day          DATE,
    ts           TIMESTAMP,
    value        DOUBLE,
    quality      SMALLINT,
    unit         TEXT STATIC,     -- unité de mesure, ne change pas dans la partition
    PRIMARY KEY ((sensor_id, day), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'DAYS',
    'compaction_window_size': 1
  }
  AND default_time_to_live = 7776000
  AND compression = {'class': 'LZ4Compressor'}
  AND comment = 'Mesures capteurs IoT — partition par capteur+jour';
```

```cql
-- Q1 : dernière valeur d'un capteur
SELECT ts, value, quality FROM iot_timeseries.sensor_readings
  WHERE sensor_id = 'TEMP-001' AND day = '2026-05-29'
  LIMIT 1;

-- Q2 : historique sur une plage horaire
SELECT ts, value, quality FROM iot_timeseries.sensor_readings
  WHERE sensor_id = 'TEMP-001' AND day = '2026-05-29'
  AND ts >= '2026-05-29T08:00:00Z' AND ts <= '2026-05-29T16:00:00Z';
```

#### Table T2 — Alarmes actives (Q3)

Dénormalisation : une table dédiée aux alarmes non acquittées, mise à jour par l'application (DELETE à l'acquittement).

```cql
CREATE TABLE iot_alarms.active_alarms (
    zone         TEXT,
    priority     SMALLINT,
    alarm_ts     TIMESTAMP,
    sensor_id    TEXT,
    alarm_type   TEXT,
    message      TEXT,
    PRIMARY KEY ((zone), priority, alarm_ts, sensor_id)
) WITH CLUSTERING ORDER BY (priority ASC, alarm_ts DESC, sensor_id ASC)
  AND compaction = {'class': 'SizeTieredCompactionStrategy'}
  AND comment = 'Alarmes actives non acquittées — partition par zone';
```

```cql
-- Q3 : alarmes actives de la zone A, triées par priorité
SELECT * FROM iot_alarms.active_alarms
  WHERE zone = 'ZONE_A';
```

#### Table T3 — Historique alarmes (Q4)

```cql
CREATE TABLE iot_alarms.alarm_history (
    equipment_id TEXT,
    month        TEXT,          -- '2026-05' pour bucketing mensuel
    alarm_ts     TIMESTAMP,
    sensor_id    TEXT,
    alarm_type   TEXT,
    priority     SMALLINT,
    message      TEXT,
    ack_ts       TIMESTAMP,
    ack_user     TEXT,
    PRIMARY KEY ((equipment_id, month), alarm_ts)
) WITH CLUSTERING ORDER BY (alarm_ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'DAYS',
    'compaction_window_size': 30
  }
  AND default_time_to_live = 31536000  -- 365 jours
  AND comment = 'Historique alarmes — partition par équipement+mois';
```

```cql
-- Q4 : historique alarmes d'un équipement sur un mois
SELECT * FROM iot_alarms.alarm_history
  WHERE equipment_id = 'PUMP-001' AND month = '2026-05';
```

#### Table T4 — Agrégats pré-calculés (Q5)

Les agrégats ne doivent pas être calculés à la volée sur les données brutes (full partition scan). Pré-calcul côté applicatif ou via un job (Spark, application).

```cql
CREATE TABLE iot_timeseries.sensor_aggregates (
    sensor_id    TEXT,
    period       TEXT,          -- '2026-05-29' (jour) ou '2026-05-29T10' (heure)
    granularity  TEXT,          -- 'HOUR' ou 'DAY'
    min_value    DOUBLE,
    max_value    DOUBLE,
    avg_value    DOUBLE,
    count        BIGINT,
    PRIMARY KEY ((sensor_id, granularity), period)
) WITH CLUSTERING ORDER BY (period DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'DAYS',
    'compaction_window_size': 7
  }
  AND default_time_to_live = 31536000  -- 365 jours (rétention plus longue que les données brutes)
  AND comment = 'Agrégats pré-calculés — partition par capteur+granularité';
```

```cql
-- Q5 : agrégats horaires d'un capteur sur une journée
SELECT period, min_value, max_value, avg_value FROM iot_timeseries.sensor_aggregates
  WHERE sensor_id = 'TEMP-001' AND granularity = 'HOUR'
  AND period >= '2026-05-29T00' AND period <= '2026-05-29T23';
```

#### Table T5 — Référentiel capteurs (Q6)

```cql
CREATE TABLE iot_metadata.sensors (
    zone         TEXT,
    equipment_id TEXT,
    sensor_id    TEXT,
    sensor_type  TEXT,
    unit         TEXT,
    frequency_hz DOUBLE,
    description  TEXT,
    installed_at TIMESTAMP,
    PRIMARY KEY ((zone), equipment_id, sensor_id)
) WITH compaction = {'class': 'LeveledCompactionStrategy'}
  AND comment = 'Référentiel capteurs — partition par zone usine';
```

```cql
-- Q6 : capteurs d'une zone
SELECT * FROM iot_metadata.sensors WHERE zone = 'ZONE_A';

-- Q6 bis : capteurs d'un équipement spécifique
SELECT * FROM iot_metadata.sensors
  WHERE zone = 'ZONE_A' AND equipment_id = 'PUMP-001';
```

### 5.3 Synthèse du modèle de données

```
iot_timeseries (TWCS)
├── sensor_readings       ← T1 : données brutes capteurs
└── sensor_aggregates     ← T4 : agrégats pré-calculés

iot_alarms (mixte)
├── active_alarms         ← T2 : alarmes actives (STCS)
└── alarm_history         ← T3 : historique alarmes (TWCS)

iot_metadata (LCS)
└── sensors               ← T5 : référentiel capteurs
```

---

## 6. Synthèse des recommandations

| Décision | Recommandation | Justification |
|---|---|---|
| **Partitionnement** | Capteur + jour (Option A) | Taille de partition maîtrisée, alignement TWCS, simplicité |
| **Keyspace** | Multi-keyspace par type (Option B) | Gestion opérationnelle fine, TTL/compaction différenciés |
| **TTL** | TTL au niveau table (Option A) | Seul mode compatible avec la purge TWCS par SSTable |
| **Consistance** | LOCAL_QUORUM systématique (Option A) | Fiabilité industrielle, cluster 6 nœuds absorbe la charge |
| **Modèle d'accès** | 5 tables query-first | Dénormalisation ciblée, pas de jointures, lectures single-partition |

---

## 7. Alertes données

> **[DATA-ALERTE-01] TTL homogène obligatoire par table TWCS**
> Ne jamais mélanger des données avec et sans TTL, ni des TTL différents, dans une même table utilisant TWCS. Cela empêche la purge automatique des SSTables et provoque une croissance incontrôlée de l'espace disque.

> **[DATA-ALERTE-02] Agrégats pré-calculés**
> Ne jamais exécuter de fonctions d'agrégation (`MIN`, `MAX`, `AVG`) côté Cassandra sur de larges plages de données brutes. Cassandra n'est pas un moteur analytique — les agrégats doivent être pré-calculés côté applicatif et stockés dans une table dédiée.

> **[DATA-ALERTE-03] Colonnes statiques et TWCS**
> L'utilisation de colonnes `STATIC` avec TWCS peut créer des anomalies : la colonne statique est dupliquée dans chaque SSTable de la partition. Limiter leur usage aux données réellement immuables sur la durée de vie de la partition.

> **[DATA-ALERTE-04] gc_grace_seconds et TWCS**
> Avec TWCS, s'assurer que `gc_grace_seconds` est inférieur à la taille de la fenêtre de compaction. Sinon, les tombstones empêchent la purge des SSTables expirées. Recommandation : `gc_grace_seconds = 86400` (1 jour) si les réparations sont exécutées au moins toutes les 24h.

> **[DATA-ALERTE-05] Ordre de migration**
> Créer les keyspaces et tables **avant** de déployer les applications d'ingestion. Tester le schéma avec un workload synthétique représentatif avant la mise en production.

> **[DATA-ALERTE-06] Anti-pattern DELETE sur données time-series**
> Éviter les `DELETE` explicites sur les tables TWCS. Chaque DELETE génère un tombstone qui persiste pendant `gc_grace_seconds`. Privilégier le TTL pour toute logique de rétention.
