---
title: "Architecture Données — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-data-architect"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Architecture Données — Apache Superset sur RHEL 9

## 1. Modèle de données Superset

### 1.1 Base de métadonnées (PostgreSQL)

Superset stocke l'intégralité de sa configuration et de ses objets dans une base PostgreSQL dite « metadata database ». Cette base est **critique** : sa perte entraîne la perte de tous les dashboards, datasets et configurations.

#### Schéma principal — tables clés

| Table | Rôle | Volume estimé |
|---|---|---|
| `dashboards` | Définition JSON des dashboards (layout, filtres, metadata) | Faible (centaines) |
| `slices` | Définition de chaque chart (viz_type, params JSON, datasource) | Moyen (milliers) |
| `tables` / `sql_tables` | Référencement des datasets physiques (schéma, table, DB) | Moyen |
| `table_columns` | Colonnes des datasets, types, expressions calculées | Moyen-élevé |
| `sql_metrics` | Métriques définies sur les datasets (agrégations SQL) | Moyen |
| `dbs` | Connexions aux bases sources (SQLAlchemy URI chiffrée, options) | Faible (dizaines) |
| `ab_user` | Utilisateurs (FAB/Flask-AppBuilder) | Selon LDAP sync |
| `ab_role` / `ab_permission_view_role` | Rôles et permissions RBAC | Faible |
| `row_level_security_filters` | Clauses RLS par rôle | Faible-moyen |
| `logs` | Audit trail (actions utilisateur, requêtes, accès) | **Élevé** — croissance continue |
| `query` | Historique des requêtes SQL Lab | Élevé |
| `saved_query` | Requêtes sauvegardées par les utilisateurs | Moyen |
| `report_schedule` | Planification des alertes et rapports | Faible |
| `key_value` | Store clé-valeur pour états de filtre, permaliens | Moyen |
| `cache_keys` | Tracking des clés de cache pour invalidation | Variable |

#### Recommandations PostgreSQL metadata

- **Version** : PostgreSQL 15+ (compatible RHEL 9, disponible via AppStream ou module `postgresql:15`).
- **Encoding** : `UTF-8`, `LC_COLLATE=en_US.UTF-8`.
- **Schéma dédié** : créer un schéma `superset` distinct du `public` pour isoler les objets.
- **Connexion pool** : utiliser PgBouncer en mode `transaction` devant PostgreSQL (pool_size=20, max_overflow=10).
- **Extensions requises** : `pg_trgm` (recherche texte dans dashboards), `pgcrypto` (si chiffrement applicatif additionnel).
- **Taille estimée** : 500 Mo à 5 Go selon usage (les logs constituent 60-80% du volume).
- **Rétention logs** : implémenter une purge automatique des tables `logs` et `query` au-delà de 90 jours (job cron + `DELETE WHERE dttm < NOW() - INTERVAL '90 days'` avec batch de 10 000 lignes).

```sql
-- Création de la base metadata
CREATE DATABASE superset_meta
  OWNER superset_app
  ENCODING 'UTF8'
  LC_COLLATE 'en_US.UTF-8'
  LC_CTYPE 'en_US.UTF-8';

-- Paramètres recommandés (postgresql.conf)
-- shared_buffers = 1GB
-- effective_cache_size = 3GB
-- work_mem = 64MB
-- maintenance_work_mem = 256MB
-- max_connections = 200
-- wal_level = replica          # pour streaming replication HA
-- max_wal_senders = 5
-- synchronous_commit = on      # exigence bancaire
```

### 1.2 Cache Redis

Redis sert de backend de cache pour les résultats de requêtes, les états de filtres et la file Celery.

#### Structure des clés

| Préfixe de clé | Contenu | TTL par défaut |
|---|---|---|
| `superset_results.<hash>` | Résultats de requêtes (DataFrame sérialisé msgpack) | 86 400 s (24h) |
| `superset_filter_state.<key>` | État des filtres de dashboard (JSON) | 86 400 s |
| `superset_explore_form_data.<key>` | Paramètres de formulaire Explore | 86 400 s |
| `superset_permalink.<key>` | Permaliens de dashboards/charts | 0 (permanent) |
| `celery-task-meta-<uuid>` | Résultats de tâches Celery async | 86 400 s |
| `_kombu.binding.*` | Queues Celery (broker) | Permanent |

#### Configuration recommandée

```python
# superset_config.py — Cache
from cachelib.redis import RedisCache

CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': 'redis://redis-sentinel:26379/0',
    'CACHE_DEFAULT_TIMEOUT': 86400,
    'CACHE_KEY_PREFIX': 'superset_cache_',
}

DATA_CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': 'redis://redis-sentinel:26379/1',
    'CACHE_DEFAULT_TIMEOUT': 3600,       # 1h pour données fréquemment mises à jour
    'CACHE_KEY_PREFIX': 'superset_data_',
}

FILTER_STATE_CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': 'redis://redis-sentinel:26379/2',
    'CACHE_DEFAULT_TIMEOUT': 86400,
    'CACHE_KEY_PREFIX': 'superset_filter_',
}

EXPLORE_FORM_DATA_CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': 'redis://redis-sentinel:26379/3',
    'CACHE_DEFAULT_TIMEOUT': 86400,
    'CACHE_KEY_PREFIX': 'superset_explore_',
}
```

#### Politiques d'éviction

- **Politique** : `allkeys-lru` (Least Recently Used) — adapté au pattern de cache Superset.
- **maxmemory** : 2 Go minimum, 4 Go recommandé en production bancaire.
- **Persistence** : `RDB` uniquement (snapshot toutes les 15 min). Pas d'AOF nécessaire (le cache est reconstituable).
- **Séparation databases Redis** : utiliser des DB logiques distinctes (0-3) pour isoler cache données, cache filtres, Celery broker et Celery results.
- **Sentinel** : obligatoire pour HA, 3 instances Sentinel, quorum=2.

---

## 2. Sources de données

### 2.1 Typologie des sources en banque/finance

| Type de source | Exemples typiques | Pattern d'accès Superset | Volume |
|---|---|---|---|
| **Data Warehouse** | Teradata, Oracle Exadata, Vertica, Greenplum | Requêtes agrégées, jointures lourdes | TB-PB |
| **OLAP / Cube** | Apache Druid, ClickHouse, Apache Kylin | Requêtes dimensionnelles temps réel | GB-TB |
| **Base opérationnelle** (lecture seule) | Oracle, PostgreSQL, SQL Server | Requêtes ciblées, filtres stricts | GB-TB |
| **Data Lake / Lakehouse** | Apache Hive (via Trino/Presto), Delta Lake, Iceberg | Requêtes exploratoires, SQL-on-files | PB |
| **Base réglementaire** | PostgreSQL/Oracle dédié conformité | Rapports réglementaires (COREP, FINREP, Bâle) | GB |
| **Fichiers structurés** | CSV/Parquet via upload Superset | Analyses ad-hoc (à restreindre en prod) | MB |

#### Principe d'accès

> **Règle fondamentale** : Superset ne doit **jamais** se connecter directement aux bases opérationnelles de production. Toujours passer par des réplicas en lecture seule ou des extractions dans le data warehouse.

### 2.2 Connecteurs et drivers

Tous les drivers doivent être installés localement sur RHEL 9 (air-gapped → paquets RPM ou wheels Python pré-téléchargés).

| Source | Driver Python | SQLAlchemy URI | Paquet RPM requis |
|---|---|---|---|
| PostgreSQL | `psycopg2-binary` | `postgresql+psycopg2://user:pass@host:5432/db` | `libpq-devel` |
| Oracle | `cx_Oracle` | `oracle+cx_oracle://user:pass@host:1521/?service_name=SVC` | Oracle Instant Client 21c RPM |
| SQL Server | `pymssql` ou `pyodbc` | `mssql+pymssql://user:pass@host:1433/db` | `unixODBC`, `freetds` |
| Teradata | `teradatasqlalchemy` | `teradatasql://user:pass@host/db` | Teradata ODBC driver |
| Trino/Presto | `trino` | `trino://user@host:8443/catalog/schema` | — |
| ClickHouse | `clickhouse-connect` | `clickhousedb+connect://user:pass@host:8123/db` | — |
| Apache Druid | `pydruid` | `druid://host:8888/druid/v2/sql` | — |
| Hive | `pyhive` | `hive://user@host:10000/db` | `cyrus-sasl-devel` (si Kerberos) |
| MySQL/MariaDB | `mysqlclient` | `mysql+mysqldb://user:pass@host:3306/db` | `mariadb-connector-c-devel` |

#### Gestion des credentials

- **Ne jamais stocker les mots de passe en clair** dans `SQLALCHEMY_DATABASE_URI`.
- Utiliser le paramètre `SQLALCHEMY_CUSTOM_PASSWORD_STORE` pour récupérer les secrets depuis HashiCorp Vault ou CyberArk.
- Alternative : variables d'environnement injectées via systemd `EnvironmentFile` avec permissions `0600`.

```python
# superset_config.py — Credentials via Vault
import hvac

def lookup_password(url):
    """Résout le mot de passe depuis Vault."""
    client = hvac.Client(url='https://vault.bank.internal:8200')
    # Auth via AppRole (air-gapped, pas de token humain)
    client.auth.approle.login(role_id=ROLE_ID, secret_id=SECRET_ID)
    secret = client.secrets.kv.v2.read_secret_version(
        path=f'superset/databases/{url.host}'
    )
    return secret['data']['data']['password']

SQLALCHEMY_CUSTOM_PASSWORD_STORE = lookup_password
```

### 2.3 Semantic Layer

Le Semantic Layer de Superset permet de définir une couche d'abstraction métier au-dessus des sources physiques.

#### Composants

| Composant | Description | Exemple banque |
|---|---|---|
| **Dataset (Virtual)** | Requête SQL matérialisée comme table virtuelle | `SELECT client_id, SUM(amount) ... GROUP BY ...` |
| **Dataset (Physical)** | Table/vue physique référencée directement | `dwh.fact_transactions` |
| **Metric** | Agrégation SQL nommée réutilisable | `SUM(transaction_amount)` → "Volume Transactions" |
| **Calculated Column** | Colonne dérivée via expression SQL | `CASE WHEN risk_score > 80 THEN 'High' ...` → "Risk Category" |
| **Certification** | Badge de qualité sur un dataset | ✓ Certifié par l'équipe Data |

#### Bonnes pratiques secteur bancaire

1. **Nommage normalisé** : `<domaine>_<entité>_<granularité>` (ex: `risk_exposure_daily`).
2. **Certification obligatoire** : aucun dataset non certifié ne doit être utilisé dans un dashboard de production.
3. **Documentation inline** : chaque dataset, métrique et colonne doit avoir une description renseignée.
4. **Virtual datasets pour abstraction** : ne jamais exposer directement les tables physiques du DWH ; créer des virtual datasets qui encapsulent la logique métier.
5. **Versionning** : exporter les datasets via CLI (`superset export-datasources`) et versionner dans Git.

---

## 3. Gouvernance des données

### 3.1 Catalogue de données

Superset intègre un catalogue de données natif accessible via le menu **Data → Datasets**.

#### Structure de gouvernance recommandée

| Élément | Responsable | Fréquence de revue |
|---|---|---|
| Dataset ownership | Data Owner (métier) | Trimestrielle |
| Certification | Data Steward | À chaque modification |
| Description / documentation | Analyste données | Continue |
| Permissions d'accès | CISO / Data Protection Officer | Semestrielle |

#### Implémentation

```python
# superset_config.py — Activer les fonctionnalités de gouvernance
FEATURE_FLAGS = {
    'ENABLE_TEMPLATE_PROCESSING': True,       # Jinja dans SQL
    'DASHBOARD_CROSS_FILTERS': True,
    'DASHBOARD_RBAC': True,                   # RBAC au niveau dashboard
    'ENABLE_EXPLORE_DRAG_AND_DROP': True,
    'ALERT_REPORTS': True,                    # Alertes SQL
    'VERSIONED_EXPORT': True,                 # Export versionné
}

# Owners obligatoires
DATASET_OWNER_REQUIRED = True
```

### 3.2 Qualité des données

#### Mécanismes natifs

1. **SQL Alerts** : requêtes SQL exécutées périodiquement qui déclenchent une alerte si le résultat dépasse un seuil.

```sql
-- Alerte : détection de doublons dans les transactions
SELECT COUNT(*) as duplicate_count
FROM (
    SELECT transaction_id, COUNT(*) as cnt
    FROM dwh.fact_transactions
    WHERE transaction_date >= CURRENT_DATE - INTERVAL '1 day'
    GROUP BY transaction_id
    HAVING COUNT(*) > 1
) duplicates
-- Condition : alerte si duplicate_count > 0
```

2. **Annotations** : superposition d'événements sur les charts pour signaler les périodes de données suspectes.

3. **Dataset health check** : vérification périodique que les datasets physiques sont toujours accessibles (via job Celery custom).

#### Intégration avec outils tiers

En contexte air-gapped, envisager un job batch interne qui :
- Vérifie la fraîcheur des données (dernière date dans les tables source).
- Contrôle les comptages de lignes attendus.
- Alimente un dashboard Superset "Data Quality" dédié.

### 3.3 Lignage des données

#### Traçabilité native

Superset enregistre dans la table `logs` :
- Chaque exécution de requête (utilisateur, dataset, SQL généré, durée).
- Chaque accès à un dashboard ou chart.
- Le SQL exact envoyé à la source de données.

#### Lignage étendu

| Niveau | Source | Destination | Traçabilité |
|---|---|---|---|
| Source → Dataset | Table physique DWH | Dataset Superset (virtual SQL) | Requête SQL du dataset |
| Dataset → Chart | Dataset Superset | Slice/Chart | `slices.params` (JSON) |
| Chart → Dashboard | Chart | Dashboard | `dashboards.json_metadata` |
| Utilisateur → Requête | Utilisateur | SQL Lab query | `query.sql`, `query.user_id` |

#### Recommandation

Extraire périodiquement les métadonnées de lignage via l'API Superset (`/api/v1/dataset/`, `/api/v1/chart/`) et les injecter dans un outil de data lineage centralisé (ex: Apache Atlas, DataHub) si disponible dans l'infrastructure banque.

---

## 4. Sécurité des données

### 4.1 Row-Level Security (RLS)

Le RLS permet de restreindre les lignes visibles par un rôle donné en injectant automatiquement une clause `WHERE` dans chaque requête.

#### Configuration

```python
# Activation dans superset_config.py
FEATURE_FLAGS = {
    'ROW_LEVEL_SECURITY': True,
}
```

#### Exemples secteur bancaire

| Rôle Superset | Dataset | Clause RLS | Cas d'usage |
|---|---|---|---|
| `role_agence_paris` | `fact_transactions` | `WHERE branch_code IN ('PAR01','PAR02','PAR03')` | Restriction par agence |
| `role_retail_banking` | `fact_clients` | `WHERE business_line = 'RETAIL'` | Restriction par ligne métier |
| `role_france_only` | `dim_geography` | `WHERE country_code = 'FR'` | Restriction géographique (RGPD) |
| `role_non_pii` | `fact_clients` | `WHERE 1=1` + Column-Level masking | Accès sans données personnelles |
| `role_audit` | `audit_trail` | `WHERE audit_date >= CURRENT_DATE - 365` | Auditeurs : 1 an glissant |

#### Architecture RLS multi-niveaux

```
Utilisateur LDAP
    └── Groupe LDAP (cn=retail_paris)
        └── Rôle Superset (role_retail_paris)
            └── Filtre RLS (branch IN (...) AND business_line = 'RETAIL')
                └── Clause WHERE injectée dans TOUTES les requêtes du rôle
```

> **Attention** : les filtres RLS sont cumulatifs (OR) quand un utilisateur a plusieurs rôles avec RLS sur le même dataset. Vérifier que cette logique convient au modèle de sécurité bancaire. Si un AND est nécessaire, regrouper les clauses dans un seul filtre.

### 4.2 Column-Level Security

Superset ne dispose pas d'un CLS natif complet. Stratégies de contournement :

#### Option 1 : Virtual datasets avec colonnes masquées

```sql
-- Dataset virtuel pour rôle sans accès PII
SELECT
    transaction_id,
    transaction_date,
    amount,
    currency,
    '***MASKED***' AS client_name,         -- masquage statique
    CONCAT('XXXX-', RIGHT(iban, 4)) AS iban_masked,  -- masquage partiel
    branch_code,
    product_type
FROM dwh.fact_transactions
```

#### Option 2 : Vues base de données avec grants

```sql
-- Vue PostgreSQL avec masquage dynamique
CREATE VIEW superset_views.v_transactions_masked AS
SELECT
    transaction_id,
    transaction_date,
    amount,
    md5(client_name) AS client_name_hash,
    regexp_replace(iban, '.(?=.{4})', 'X', 'g') AS iban_masked
FROM dwh.fact_transactions;

GRANT SELECT ON superset_views.v_transactions_masked TO superset_readonly;
```

#### Option 3 : Feature flag (versions récentes)

```python
# Superset 4.x+ — Column-level access experimental
FEATURE_FLAGS = {
    'COLUMN_LEVEL_SECURITY': True,   # si disponible dans la version installée
}
```

### 4.3 RGPD et données personnelles

#### Cartographie des données personnelles dans Superset

| Donnée | Localisation | Classification | Mesure |
|---|---|---|---|
| Nom/Prénom utilisateur | `ab_user.first_name`, `ab_user.last_name` | Donnée personnelle | Synchro LDAP, pas de saisie manuelle |
| Email utilisateur | `ab_user.email` | Donnée personnelle | Synchro LDAP |
| Adresse IP / User-Agent | `logs.user_id`, headers HTTP | Donnée personnelle | Rétention limitée 90j |
| Requêtes SQL contenant PII | `query.sql`, `logs.json` | Potentiellement PII | Masquage dans logs, rétention 90j |
| Données métier PII (clients) | Sources de données connectées | PII critique | RLS + CLS + virtual datasets |

#### Mesures RGPD implémentées

1. **Minimisation** :
   - Ne connecter que les datasets strictement nécessaires.
   - Virtual datasets avec colonnes PII exclues par défaut.
   - Désactiver l'upload CSV en production (`FEATURE_FLAGS['ENABLE_EXPLORE_JSON_CSRF_PROTECTION']`).

2. **Anonymisation / Pseudonymisation** :
   - Hash MD5/SHA256 des identifiants clients dans les vues Superset.
   - Masquage partiel (IBAN, numéro de compte).
   - Agrégation obligatoire (pas de drill-down jusqu'à l'individu).

3. **Droit d'accès (Art. 15 RGPD)** :
   - Les logs Superset permettent de tracer quel utilisateur a accédé à quelles données.
   - Export possible via requête SQL sur la table `logs` filtrée par `user_id`.

4. **Droit à l'effacement (Art. 17 RGPD)** :
   - Concerne les utilisateurs Superset : suppression du compte via API ou CLI.
   - Pour les données métier : responsabilité du DWH source, pas de Superset.

5. **Limitation de conservation** :
   - Purge automatique des logs (voir §1.1).
   - Purge des query results au-delà de 90 jours.

```python
# superset_config.py — RGPD
# Désactiver les fonctionnalités d'upload en production
CSV_UPLOAD_ALLOWED = False
EXCEL_UPLOAD_ALLOWED = False
COLUMNAR_UPLOAD_ALLOWED = False

# Limiter la rétention des résultats de requêtes
SQLLAB_TIMEOUT = 300
SUPERSET_WORKERS_QUERY_LIMIT = 10000

# Anonymiser les user-agent dans les logs (custom middleware)
LOG_ANONYMIZE_USER_AGENT = True
```

---

## 5. Performance et optimisation

### 5.1 Cache strategy

#### Architecture de cache multi-niveaux

```
Navigateur (cache HTTP, ETag)
    └── Superset Cache Layer (Redis)
        ├── Dashboard filter state cache    [DB 2, TTL 24h]
        ├── Chart data cache                [DB 1, TTL 1-24h selon dataset]
        ├── Explore form data cache         [DB 3, TTL 24h]
        └── Celery results backend          [DB 4, TTL 24h]
            └── Source de données (requête SQL)
```

#### Stratégie par type de données

| Type de donnée | TTL recommandé | Invalidation | Justification |
|---|---|---|---|
| Données J-1 (batch DWH) | 24h | Cron à T+1 du chargement batch | Données stables après chargement |
| Données intraday | 5-15 min | TTL court, pas de force refresh | Fraîcheur nécessaire |
| Données référentielles | 7 jours | Invalidation manuelle | Changent rarement |
| Rapports réglementaires | 0 (pas de cache) | — | Données certifiées, toujours fraîches |

#### Warm-up du cache

```python
# superset_config.py — Cache warming via Celery beat
CELERY_BEAT_SCHEDULE = {
    'cache-warmup-hourly': {
        'task': 'cache-warmup',
        'schedule': crontab(minute=0, hour='6-20'),  # heures ouvrées
        'kwargs': {
            'strategy_name': 'top_n_dashboards',
            'top_n': 20,
        },
    },
}
```

### 5.2 Async queries (Celery)

#### Architecture Celery

```
Superset Web (Gunicorn)
    │
    ├── Requête sync (<30s estimé) → exécution directe
    │
    └── Requête async (>30s estimé ou explicite) → Celery task
            │
            ├── Celery Worker(s) (2-4 workers, 4 threads chacun)
            │       └── Exécution SQL sur source
            │
            ├── Redis (broker + results backend)
            │
            └── Celery Beat (scheduler pour alertes/rapports)
```

#### Configuration recommandée

```python
# superset_config.py — Celery
from celery.schedules import crontab

class CeleryConfig:
    broker_url = 'redis://redis-sentinel:26379/4'
    result_backend = 'redis://redis-sentinel:26379/5'
    worker_prefetch_multiplier = 1          # 1 tâche à la fois par thread
    task_acks_late = True                   # Acknowledge après exécution
    task_reject_on_worker_lost = True       # Ré-exécution si worker crash
    worker_max_tasks_per_child = 128        # Recycle worker pour éviter memory leak
    task_soft_time_limit = 300              # 5 min soft limit
    task_time_limit = 600                   # 10 min hard kill
    worker_concurrency = 4                  # 4 tasks parallèles par worker

CELERY_CONFIG = CeleryConfig

# Seuils sync/async
SQLLAB_ASYNC_TIME_LIMIT_SEC = 300
SQLLAB_TIMEOUT = 300
SQL_MAX_ROW = 100000                        # Limite résultats SQL Lab
SQLLAB_CTAS_NO_LIMIT = True
```

#### Dimensionnement workers

| Profil | Workers | Concurrency | RAM/worker | Cas d'usage |
|---|---|---|---|---|
| Petit (<50 users) | 2 | 4 | 2 Go | Équipe data restreinte |
| Moyen (50-200 users) | 4 | 4 | 4 Go | Département analytics |
| Grand (200+ users) | 8 | 4 | 4 Go | Banque multi-entités |

### 5.3 SQL Lab best practices

#### Configuration restrictive pour environnement bancaire

```python
# superset_config.py — SQL Lab
SQLLAB_TIMEOUT = 300                 # Timeout requête : 5 min max
SQL_MAX_ROW = 50000                  # Limite résultats : 50k lignes
SQLLAB_DEFAULT_DBID = None           # Pas de base par défaut (sélection explicite)
PREVENT_UNSAFE_DB_CONNECTIONS = True # Bloquer les URI suspectes
SQLLAB_SAVE_WARNING_MESSAGE = (
    "ATTENTION : Ne sauvegardez pas de requêtes contenant "
    "des données personnelles ou confidentielles."
)

# Forcer read-only sur toutes les connexions SQL Lab
# → Configurer dans chaque Database : Extra > SQL Lab > "Allow DML" = False
```

#### Bonnes pratiques opérationnelles

1. **Read-only** : toutes les connexions Superset doivent utiliser un compte SQL en lecture seule (`GRANT SELECT`). Aucun `INSERT`, `UPDATE`, `DELETE`, `CREATE` autorisé.
2. **Schémas autorisés** : limiter les schémas visibles par base via la configuration `schemas_allowed_for_file_upload` et `schemas_allowed_for_csv_upload` (vides en prod).
3. **Timeout progressif** : 30s pour les charts de dashboard, 300s pour SQL Lab.
4. **LIMIT automatique** : le `SQL_MAX_ROW` agit comme filet de sécurité.
5. **Coût estimé** : activer `ESTIMATE_QUERY_COST` pour les bases qui le supportent (PostgreSQL `EXPLAIN`, Oracle).

```python
# Estimation du coût des requêtes
ESTIMATE_QUERY_COST = True
QUERY_COST_FORMATTERS_BY_ENGINE = {
    'postgresql': lambda result: [
        {'Total cost': row.get('Total cost', 'N/A')} for row in result
    ],
}
```

---

## 6. Sauvegarde et migration des données

### 6.1 Export/Import natif Superset

#### CLI Superset

```bash
# Export de tous les dashboards (format YAML versionné)
superset export-dashboards -f /backup/dashboards_$(date +%Y%m%d).zip

# Export des datasources (datasets + métriques + colonnes)
superset export-datasources -f /backup/datasources_$(date +%Y%m%d).yaml

# Import
superset import-dashboards -p /backup/dashboards_20260602.zip
superset import-datasources -p /backup/datasources_20260602.yaml
```

#### API REST (Superset 4.x)

```bash
# Export dashboard via API
curl -X GET \
  -H "Authorization: Bearer ${TOKEN}" \
  "https://superset.bank.internal/api/v1/dashboard/export/?q=[1,2,3]" \
  -o dashboards_export.zip

# Import
curl -X POST \
  -H "Authorization: Bearer ${TOKEN}" \
  -F "formData=@dashboards_export.zip" \
  "https://superset.bank.internal/api/v1/dashboard/import/"
```

#### Contenu exporté

| Élément | Inclus dans export | Format |
|---|---|---|
| Dashboard layout | Oui | YAML/JSON |
| Charts (slices) | Oui | YAML/JSON |
| Datasets (virtual + physical) | Oui | YAML/JSON |
| Database connections | Oui (sans mot de passe) | YAML |
| RLS filters | Non (export séparé) | — |
| Users / Roles | Non | — |
| Saved queries | Partiellement (CLI dédié) | — |

### 6.2 Stratégie de sauvegarde PostgreSQL

#### Plan de sauvegarde

| Type | Fréquence | Rétention | Outil | Destination |
|---|---|---|---|---|
| **pg_dump full** | Quotidien 02:00 | 30 jours | `pg_dump -Fc` | NFS sécurisé |
| **WAL archiving** | Continu | 7 jours | `pg_receivewal` ou `archive_command` | Stockage dédié |
| **pg_basebackup** | Hebdomadaire dimanche 03:00 | 4 semaines | `pg_basebackup -X stream` | Coffre-fort backup |
| **Export Superset** | Quotidien 03:00 | 90 jours | CLI `superset export-*` | Git interne + NFS |

#### Script de sauvegarde

```bash
#!/bin/bash
# /opt/superset/scripts/backup-metadata.sh
set -euo pipefail

BACKUP_DIR="/backup/superset/$(date +%Y%m%d)"
mkdir -p "${BACKUP_DIR}"

# 1. pg_dump compressé
pg_dump -h localhost -U superset_backup -Fc superset_meta \
  > "${BACKUP_DIR}/superset_meta.dump"

# 2. Export Superset natif
source /opt/superset/venv/bin/activate
superset export-dashboards -f "${BACKUP_DIR}/dashboards.zip"
superset export-datasources -f "${BACKUP_DIR}/datasources.yaml"

# 3. Vérification intégrité
pg_restore -l "${BACKUP_DIR}/superset_meta.dump" > /dev/null 2>&1 \
  || { echo "ERREUR: dump corrompu"; exit 1; }

# 4. Rotation (supprimer > 30 jours)
find /backup/superset/ -maxdepth 1 -type d -mtime +30 -exec rm -rf {} +

# 5. Log
echo "$(date): Backup OK — ${BACKUP_DIR}" >> /var/log/superset-backup.log
```

#### Restauration

```bash
# Restauration complète
pg_restore -h localhost -U superset_app -d superset_meta --clean \
  /backup/superset/20260602/superset_meta.dump

# Puis re-import des objets Superset (si nécessaire)
superset import-dashboards -p /backup/superset/20260602/dashboards.zip
superset db upgrade  # S'assurer que le schéma est à jour
```

### 6.3 Promotion entre environnements

#### Pipeline de promotion

```
DEV → RECETTE (UAT) → PRÉ-PROD → PROD
```

| Étape | Action | Outil | Validation |
|---|---|---|---|
| DEV → Recette | Export ZIP + push Git | CLI + Git interne | Revue par Data Steward |
| Recette → Pré-prod | Import via API/CLI | Script automatisé | Tests de non-régression |
| Pré-prod → Prod | Import via API/CLI | Script avec approbation | Double validation (Data + CISO) |

#### Gestion des connexions base de données

Les URIs de connexion diffèrent entre environnements. Stratégie :

1. **Exporter sans passwords** (comportement par défaut).
2. **Utiliser des noms de base identiques** entre environnements (ex: `dwh_analytics` partout).
3. **Résoudre les URIs par environnement** via un script de transformation post-export :

```python
# promote.py — Adaptation des connexions par environnement
import yaml
import sys

ENV_DB_MAP = {
    'uat': {
        'dwh_analytics': 'postgresql+psycopg2://superset_ro@dwh-uat:5432/analytics',
    },
    'prod': {
        'dwh_analytics': 'postgresql+psycopg2://superset_ro@dwh-prod:5432/analytics',
    },
}

def adapt_datasources(filepath, target_env):
    with open(filepath) as f:
        data = yaml.safe_load(f)
    for db in data.get('databases', []):
        db_name = db['database_name']
        if db_name in ENV_DB_MAP[target_env]:
            db['sqlalchemy_uri'] = ENV_DB_MAP[target_env][db_name]
            db.pop('password', None)
    with open(filepath, 'w') as f:
        yaml.dump(data, f)

if __name__ == '__main__':
    adapt_datasources(sys.argv[1], sys.argv[2])
```

---

## 7. Alertes et hypothèses

### Alertes (risques identifiés)

| # | Sévérité | Alerte | Impact | Mitigation |
|---|---|---|---|---|
| A1 | **CRITIQUE** | La base metadata PostgreSQL est un SPOF — sa perte = perte totale des dashboards et configurations | Indisponibilité complète | Streaming replication HA + sauvegardes quotidiennes + exports Git |
| A2 | **CRITIQUE** | Les filtres RLS sont en logique OR entre rôles — un utilisateur multi-rôles peut voir plus de données que prévu | Fuite de données sensibles | Auditer les combinaisons de rôles, privilégier un rôle unique par utilisateur, tester les scénarios d'accès |
| A3 | **ÉLEVÉ** | Superset n'a pas de Column-Level Security natif robuste — le masquage repose sur des virtual datasets manuels | Risque d'exposition PII si un dataset physique est exposé directement | Interdire l'accès direct aux tables physiques, automatiser la création de virtual datasets masqués |
| A4 | **ÉLEVÉ** | En environnement air-gapped, toutes les dépendances Python (drivers, libs) doivent être pré-empaquetées — un driver manquant bloque la connexion à une source | Blocage d'un connecteur en production | Constituer un miroir PyPI interne complet, tester tous les drivers en pré-prod |
| A5 | **ÉLEVÉ** | Les tables `logs` et `query` croissent indéfiniment et peuvent saturer le disque PostgreSQL | Dégradation performance puis crash | Implémenter la purge automatique dès le déploiement initial |
| A6 | **MOYEN** | Le cache Redis en mode `allkeys-lru` peut évincer des filter states actifs si la mémoire est insuffisante | Perte d'état de filtre pour les utilisateurs (session corrompue) | Dimensionner Redis à 4 Go minimum, séparer les DB logiques, monitorer l'éviction |
| A7 | **MOYEN** | L'export natif Superset n'inclut pas les filtres RLS, les rôles ni les utilisateurs | Promotion incomplète entre environnements | Développer un script complémentaire d'export/import RLS via l'API REST |
| A8 | **MOYEN** | Les requêtes SQL Lab sans LIMIT peuvent saturer les sources de données et le réseau | Dégradation des performances du DWH | Activer `SQL_MAX_ROW`, `SQLLAB_TIMEOUT`, comptes SQL read-only avec quotas |
| A9 | **INFO** | Le Semantic Layer Superset est plus limité qu'un outil dédié (dbt, LookML) — pas de versionning natif des métriques | Dette technique à long terme | Évaluer l'intégration avec dbt pour la couche de transformation |

### Hypothèses

| # | Hypothèse | Conséquence si invalidée |
|---|---|---|
| H1 | PostgreSQL 15+ est disponible ou installable sur RHEL 9 (AppStream) | Repli sur PostgreSQL 13 (module par défaut RHEL 9) — fonctionnel mais moins performant |
| H2 | Redis 7.x est disponible sur RHEL 9 | Compiler depuis source ou utiliser un conteneur Podman |
| H3 | Les sources de données cibles exposent un accès SQL standard (JDBC/ODBC compatible SQLAlchemy) | Développement de connecteurs custom nécessaire |
| H4 | Un service de gestion de secrets (Vault, CyberArk) est disponible dans l'infrastructure | Repli sur variables d'environnement avec chiffrement fichier systemd |
| H5 | Le réseau interne permet les connexions entre le serveur Superset et les sources de données (firewalling ouvert) | Demandes d'ouverture de flux réseau (délais potentiels en banque) |
| H6 | L'équipe dispose de compétences PostgreSQL pour opérer la base metadata en HA | Formation nécessaire ou appui DBA |
| H7 | Le volume d'utilisateurs simultanés ne dépasse pas 200 | Au-delà, revoir le dimensionnement Celery workers et le pool PgBouncer |
| H8 | Les données PII ne transitent pas dans les résultats de cache Redis | Si PII en cache, chiffrer Redis (TLS + `requirepass`) et restreindre l'accès réseau |

---

*Document généré par l'agent samourai-data-architect — ArchiKit v1.0*
*Dernière mise à jour : 2026-06-02*
