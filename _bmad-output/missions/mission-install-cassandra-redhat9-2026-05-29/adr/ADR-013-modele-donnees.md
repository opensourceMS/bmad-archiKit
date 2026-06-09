---
title: "ADR-013 : Modèle de données"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-013 : Modèle de données

## Contexte

Le workload IoT/SCADA impose un modèle de données time-series optimisé pour Cassandra : ingestion continue, lectures par capteur sur fenêtre temporelle, alarmes, référentiel capteurs. Le modèle doit s'aligner avec TWCS (ADR-003), la topologie du cluster (ADR-001) et les exigences de fiabilité industrielle.

## Décision

Adopter un modèle de données structuré selon les axes suivants :
1. **Partitionnement capteur + jour** (`(sensor_id, day)`) pour les tables time-series.
2. **Multi-keyspace** par type de donnée : `iot_timeseries`, `iot_alarms`, `iot_metadata`.
3. **TTL au niveau table** (`default_time_to_live`) exclusivement.
4. **LOCAL_QUORUM** systématique pour les lectures et écritures.

## Options considérées

### Partitionnement

| Option | Description | Score |
|---|---|:---:|
| **A — Capteur + jour** | `(sensor_id, day)` — **retenue** | 110 |
| **B — Capteur + heure** | `(sensor_id, hour_bucket)` | 104 |
| **C — Bucketing custom** | Bucket adaptatif côté applicatif | 78 |

### Keyspace

| Option | Description | Score |
|---|---|:---:|
| **A — Unique** | Un seul keyspace `iot` | 72 |
| **B — Par type** | Séparation timeseries/alarms/metadata — **retenue** | 99 |
| **C — Par zone usine** | Un keyspace par zone physique | 67 |

### TTL

| Option | Description | Score |
|---|---|:---:|
| **A — TTL table** | `default_time_to_live` — **retenue** | 116 |
| **B — TTL insertion** | TTL par `INSERT ... USING TTL` | 81 |
| **C — Purge batch** | DELETE par job externe (anti-pattern) | 49 |

### Consistance

| Option | Description | Score |
|---|---|:---:|
| **A — LOCAL_QUORUM** | Systématique lectures + écritures — **retenue** | 113 |
| **B — LQ write / L1 read** | QUORUM écriture, ONE lecture | 97 |
| **C — Tunable** | CL variable par requête | 100 |

## Justification

- **Partitionnement capteur + jour** : taille de partition prévisible (~4,3 Mo/jour à 1 Hz), alignement TWCS journalier, lectures d'une journée = single partition read.
- **Multi-keyspace** : gestion opérationnelle fine (réparations ciblées, TTL/compaction différenciés par nature de donnée, droits granulaires).
- **TTL table-level** : seule option compatible avec la purge TWCS par SSTable entière (pas de tombstones, pas de réécriture). Si des rétentions différenciées sont nécessaires, créer des tables séparées par profil de rétention.
- **LOCAL_QUORUM** : consistance forte adaptée à un environnement industriel où la fiabilité des données prime. Le cluster 6 nœuds RF=3 absorbe largement la charge.

**Design query-first — 5 tables :**
- `iot_timeseries.sensor_readings` : mesures capteurs (TWCS, TTL 90j)
- `iot_timeseries.sensor_aggregates` : agrégats pré-calculés (TWCS, TTL 365j)
- `iot_alarms.active_alarms` : alarmes non acquittées (STCS, pas de TTL)
- `iot_alarms.alarm_history` : historique alarmes (TWCS, TTL 365j)
- `iot_metadata.sensors` : référentiel capteurs (LCS, pas de TTL)

## Conséquences

- Les agrégats (min/max/avg) doivent être pré-calculés côté applicatif — ne jamais exécuter de fonctions d'agrégation sur de larges plages de données brutes dans Cassandra.
- Si des capteurs haute fréquence (> 10 Hz) existent, utiliser un partitionnement par heure pour ces tables spécifiques.
- Keyspaces et tables doivent être créés avant le déploiement des applications d'ingestion.
- Le schéma doit être testé avec un workload synthétique représentatif en pré-production.

## Risques associés

- **[DATA-ALERTE-01]** Ne jamais mélanger TTL table et TTL par insertion sur une table TWCS.
- **[DATA-ALERTE-02]** Ne jamais exécuter d'agrégats à la volée sur les données brutes.
- **[DATA-ALERTE-03]** Usage limité des colonnes STATIC avec TWCS (duplication dans chaque SSTable).
- **[DATA-ALERTE-04]** `gc_grace_seconds` doit être inférieur à la fenêtre TWCS.
- **[DATA-ALERTE-06]** Éviter les DELETE explicites sur les tables TWCS (génération de tombstones).
