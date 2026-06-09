---
title: "Architecture Infrastructure — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-cloud-infra"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Architecture Infrastructure — Apache Superset sur RHEL 9

## 1. Infrastructure physique / virtuelle

### 1.1 Inventaire des serveurs (13 VMs)

| # | Rôle | Hostname | vCPU | RAM (Go) | Stockage (Go) | OS | Zone réseau |
|---|------|----------|------|----------|---------------|-----|-------------|
| 1 | Nginx + Keepalived (MASTER) | `sup-lb-01` | 2 | 4 | 50 (OS) + 20 (logs) | RHEL 9.4 | DMZ interne |
| 2 | Nginx + Keepalived (BACKUP) | `sup-lb-02` | 2 | 4 | 50 (OS) + 20 (logs) | RHEL 9.4 | DMZ interne |
| 3 | Superset Web (Gunicorn) #1 | `sup-web-01` | 8 | 16 | 50 (OS) + 30 (app) + 20 (logs) | RHEL 9.4 | Applicatif |
| 4 | Superset Web (Gunicorn) #2 | `sup-web-02` | 8 | 16 | 50 (OS) + 30 (app) + 20 (logs) | RHEL 9.4 | Applicatif |
| 5 | Celery Worker #1 | `sup-wkr-01` | 8 | 16 | 50 (OS) + 30 (app) + 20 (logs) | RHEL 9.4 | Applicatif |
| 6 | Celery Worker #2 | `sup-wkr-02` | 8 | 16 | 50 (OS) + 30 (app) + 20 (logs) | RHEL 9.4 | Applicatif |
| 7 | Celery Beat (redbeat) | `sup-beat-01` | 4 | 8 | 50 (OS) + 20 (app) | RHEL 9.4 | Applicatif |
| 8 | Redis Sentinel #1 | `sup-rds-01` | 4 | 8 | 50 (OS) + 30 (data) | RHEL 9.4 | Données |
| 9 | Redis Sentinel #2 | `sup-rds-02` | 4 | 8 | 50 (OS) + 30 (data) | RHEL 9.4 | Données |
| 10 | Redis Sentinel #3 | `sup-rds-03` | 4 | 8 | 50 (OS) + 30 (data) | RHEL 9.4 | Données |
| 11 | PostgreSQL Patroni #1 + PgBouncer | `sup-pgs-01` | 8 | 32 | 50 (OS) + 200 (data) + 100 (WAL) + 50 (backup) | RHEL 9.4 | Données |
| 12 | PostgreSQL Patroni #2 + PgBouncer | `sup-pgs-02` | 8 | 32 | 50 (OS) + 200 (data) + 100 (WAL) + 50 (backup) | RHEL 9.4 | Données |
| 13 | PostgreSQL Patroni #3 + PgBouncer | `sup-pgs-03` | 8 | 32 | 50 (OS) + 200 (data) + 100 (WAL) + 50 (backup) | RHEL 9.4 | Données |

**Totaux** : 78 vCPU, 200 Go RAM, ~2 370 Go stockage brut.

> **Note** : Le noeud Celery Beat (`sup-beat-01`) utilise `celery-redbeat` avec verrou Redis pour garantir un seul scheduler actif. En cas de panne, un worker prend le relais automatiquement via redbeat. Ce noeud peut être co-localisé sur `sup-wkr-01` pour réduire à 12 VMs si le budget l'exige.

### 1.2 Architecture de virtualisation

**Plateforme retenue** : VMware vSphere 8.x (standard secteur bancaire FR) ou oVirt/RHV si stratégie full Red Hat.

| Exigence | Configuration |
|----------|---------------|
| Anti-affinité | VMs de même rôle sur hyperviseurs physiques différents (règles DRS anti-affinity) |
| Réservation CPU/RAM | 100 % réservation RAM sur nœuds PostgreSQL pour éviter le ballooning |
| Snapshots | Interdits en production (impact I/O sur PostgreSQL) — utiliser pg_basebackup |
| Stockage VM | Thin provisioning autorisé sauf volumes `pgdata` et `pgwal` (thick eager-zeroed) |
| Templates | Golden image RHEL 9.4 durci (CIS Level 2) avec agent monitoring pré-installé |

### 1.3 Topologie réseau (zones)

```
┌─────────────────────────────────────────────────────────────┐
│                      RÉSEAU UTILISATEURS                    │
│                    (VLAN 100 - 10.1.100.0/24)               │
└───────────────────────┬─────────────────────────────────────┘
                        │ TCP/443 (HTTPS)
                        ▼
┌───────────────────────────────────────────────────────────────┐
│                   DMZ INTERNE (VLAN 200)                      │
│              10.1.200.0/24                                    │
│   ┌──────────┐  VIP: 10.1.200.10  ┌──────────┐               │
│   │ sup-lb-01│◄──── Keepalived ───►│ sup-lb-02│               │
│   │  (Nginx) │      VRRP          │  (Nginx) │               │
│   └────┬─────┘                    └────┬─────┘               │
└────────┼───────────────────────────────┼─────────────────────┘
         │ TCP/8088                      │
         ▼                               ▼
┌───────────────────────────────────────────────────────────────┐
│                  ZONE APPLICATIVE (VLAN 300)                  │
│              10.1.300.0/24                                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │sup-web-01│ │sup-web-02│ │sup-wkr-01│ │sup-wkr-02│        │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘        │
│       │            │            │             │    sup-beat-01│
└───────┼────────────┼────────────┼─────────────┼──────────────┘
        │ TCP/5432 (PgBouncer 6432)│ TCP/6379    │
        ▼            ▼            ▼              ▼
┌───────────────────────────────────────────────────────────────┐
│                   ZONE DONNÉES (VLAN 400)                     │
│              10.1.400.0/24                                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                      │
│  │sup-pgs-01│ │sup-pgs-02│ │sup-pgs-03│  (Patroni cluster)   │
│  └──────────┘ └──────────┘ └──────────┘                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                      │
│  │sup-rds-01│ │sup-rds-02│ │sup-rds-03│  (Redis Sentinel)    │
│  └──────────┘ └──────────┘ └──────────┘                      │
└───────────────────────────────────────────────────────────────┘
```

**Règles firewall inter-zones** :

| Source | Destination | Port | Protocole | Description |
|--------|-------------|------|-----------|-------------|
| VLAN 100 | VIP 10.1.200.10 | 443 | TCP/TLS | Accès utilisateurs HTTPS |
| VLAN 200 (LB) | VLAN 300 (Web) | 8088 | TCP | Reverse proxy → Gunicorn |
| VLAN 200 (LB↔LB) | VLAN 200 | 112 | VRRP | Keepalived heartbeat |
| VLAN 300 (App) | VLAN 400 (PG) | 6432 | TCP | App → PgBouncer |
| VLAN 300 (App) | VLAN 400 (Redis) | 6379, 26379 | TCP | App → Redis + Sentinel |
| VLAN 400 (PG↔PG) | VLAN 400 | 5432, 8008 | TCP | Réplication PG + API Patroni |
| VLAN 400 (Redis↔Redis) | VLAN 400 | 6379, 26379 | TCP | Réplication Redis + Sentinel |
| VLAN 300 (App) | LDAP interne | 636 | TCP/TLS | Authentification LDAPS |
| Monitoring | Toutes zones | 9100, 9187, 9121 | TCP | Node exporter, pg_exporter, redis_exporter |

---

## 2. Dimensionnement

### 2.1 Calcul de charge

| Paramètre | Valeur de référence | Justification |
|-----------|---------------------|---------------|
| Utilisateurs totaux | 500 | Équipes analytics, risk, conformité |
| Utilisateurs concurrents (pic) | 100 | 20 % de la base, pic 9h-11h |
| Dashboards actifs | 200 | Moyenne secteur bancaire |
| Requêtes SQL concurrentes | 50 | 0.5 requête/utilisateur actif |
| Taille metadata DB | 5-20 Go | Croissance ~2 Go/an |
| Cache Redis | 2-4 Go | Résultats de requêtes, sessions |
| Tâches Celery/heure (pic) | 500 | Alertes, rapports, cache warming |

### 2.2 Sizing par composant

**Superset Web (Gunicorn)**
- **vCPU : 8** — Gunicorn avec 4 workers × 2 threads = 8 threads actifs. Chaque worker consomme ~1 vCPU sous charge.
- **RAM : 16 Go** — ~2 Go par worker Gunicorn + overhead Python + marge OS. Superset est gourmand en mémoire lors du rendu de dashboards complexes.
- **Disque : 100 Go** — OS (50) + virtualenv Python + assets statiques (30) + logs rotatifs (20).

**Celery Workers**
- **vCPU : 8** — Concurrence Celery = 8 (`--concurrency=8`). Les tâches SQL-bound libèrent le CPU pendant l'I/O wait.
- **RAM : 16 Go** — Tâches de type rapport/export peuvent charger des DataFrames Pandas volumineux en mémoire.
- **Disque : 100 Go** — Idem Web + espace temporaire pour les exports CSV/Excel volumineux.

**PostgreSQL (Patroni)**
- **vCPU : 8** — `max_connections=200`, `shared_buffers=8GB`. 8 vCPU suffisent pour le profil OLTP léger de la metadata DB.
- **RAM : 32 Go** — `shared_buffers` = 8 Go, `effective_cache_size` = 24 Go. Le ratio 25 %/75 % est optimal pour PostgreSQL.
- **Disque : 400 Go** — Data (200 Go, SSD/NVMe), WAL (100 Go, SSD dédié), backups locaux (50 Go), OS (50 Go).

**Redis (Sentinel)**
- **vCPU : 4** — Redis est mono-thread pour les commandes ; 4 vCPU pour le Sentinel + OS.
- **RAM : 8 Go** — `maxmemory=4G` (cache results + sessions + broker Celery). Politique d'éviction `allkeys-lru`.
- **Disque : 80 Go** — OS (50) + dump RDB (30 Go max).

**Nginx + Keepalived**
- **vCPU : 2** — Reverse proxy TLS ; `worker_processes auto` → 2 workers.
- **RAM : 4 Go** — Nginx a une empreinte mémoire très faible.
- **Disque : 70 Go** — OS (50) + logs d'accès/erreur (20 Go, rotation 7j).

### 2.3 Évolutivité

| Composant | Scale-out | Scale-up | Recommandation |
|-----------|-----------|----------|----------------|
| Superset Web | Ajouter des VMs derrière Nginx upstream | +vCPU/RAM | **Scale-out** privilégié (stateless) |
| Celery Workers | Ajouter des VMs, enregistrement automatique via Redis broker | +vCPU/concurrency | **Scale-out** privilégié |
| PostgreSQL | Read replicas Patroni (lecture seule) | +RAM/IOPS | **Scale-up** d'abord, puis read replicas |
| Redis | Redis Cluster (si >64 Go cache) | +RAM | **Scale-up** d'abord (mono-thread) |
| Nginx/LB | Peu probable d'être le goulot | — | Stable |

---

## 3. Haute disponibilité

### 3.1 Architecture HA globale

**Principe** : Aucun Single Point of Failure (SPOF). Chaque couche dispose d'au minimum 2 nœuds actifs ou d'un mécanisme de failover automatique < 30 secondes.

```
Utilisateurs
     │
     ▼
[VIP 10.1.200.10] ← Keepalived VRRP (failover < 3s)
     │
  ┌──┴──┐
  │     │
Nginx1  Nginx2  ← Active/Passive (ou Active/Active avec round-robin DNS)
  │     │
  └──┬──┘
     │ upstream round-robin
  ┌──┴──┐
  │     │
Web01   Web02   ← Active/Active, stateless (sessions dans Redis)
  │     │
  └──┬──┘
     │
  ┌──┼──────┐
  │  │      │
Wkr01 Wkr02 Beat01  ← Workers Active/Active, Beat via redbeat lock
  │  │      │
  └──┼──────┘
     │
  ┌──┴──┐
  │     │
Redis   Redis   ← Sentinel : 1 master + 2 replicas + 3 sentinels
  │
  ▼
PostgreSQL ← Patroni : 1 leader + 2 replicas synchrones
```

### 3.2 Keepalived / VIP

**Configuration** :

```
# /etc/keepalived/keepalived.conf (sup-lb-01 — MASTER)
vrrp_script chk_nginx {
    script "/usr/local/bin/check_nginx.sh"
    interval 2
    weight -20
    fall 3
    rise 2
}

vrrp_instance VI_SUPERSET {
    state MASTER
    interface eth0
    virtual_router_id 51
    priority 100                # 90 sur sup-lb-02
    advert_int 1
    authentication {
        auth_type PASS
        auth_pass <secret-vault>
    }
    virtual_ipaddress {
        10.1.200.10/24
    }
    track_script {
        chk_nginx
    }
    notify_master "/usr/local/bin/keepalived-notify.sh MASTER"
    notify_backup "/usr/local/bin/keepalived-notify.sh BACKUP"
    notify_fault  "/usr/local/bin/keepalived-notify.sh FAULT"
}
```

**Temps de failover** : < 3 secondes (advert_int=1, fall=3).

**Script de health check** (`check_nginx.sh`) :
```bash
#!/bin/bash
# Vérifie que Nginx répond ET que au moins 1 upstream Superset est healthy
curl -sf -o /dev/null --max-time 2 http://127.0.0.1:8080/health || exit 1
```

### 3.3 PostgreSQL Patroni

**Topologie** : 3 nœuds — 1 Leader, 2 Replicas synchrones.

**DCS (Distributed Configuration Store)** : etcd co-localisé sur les 3 nœuds PostgreSQL (ports 2379/2380).

> **Justification etcd co-localisé** : En environnement air-gapped bancaire, minimiser le nombre de VMs. etcd est léger (<200 Mo RAM) et parfaitement adapté à la co-localisation avec PostgreSQL.

**Configuration Patroni** (`/etc/patroni/patroni.yml`) :

```yaml
scope: superset-pg-cluster
name: sup-pgs-01  # Unique par nœud

restapi:
  listen: 0.0.0.0:8008
  connect_address: 10.1.400.11:8008

etcd3:
  hosts:
    - 10.1.400.11:2379
    - 10.1.400.12:2379
    - 10.1.400.13:2379

bootstrap:
  dcs:
    ttl: 30
    loop_wait: 10
    retry_timeout: 10
    maximum_lag_on_failover: 1048576  # 1 Mo max de lag
    synchronous_mode: true
    synchronous_mode_strict: false
    postgresql:
      use_pg_rewind: true
      use_slots: true
      parameters:
        max_connections: 200
        shared_buffers: 8GB
        effective_cache_size: 24GB
        work_mem: 64MB
        maintenance_work_mem: 512MB
        wal_level: replica
        max_wal_senders: 10
        max_replication_slots: 10
        hot_standby: "on"
        wal_log_hints: "on"
        synchronous_commit: "on"
        checkpoint_completion_target: 0.9
        wal_buffers: 64MB
        min_wal_size: 1GB
        max_wal_size: 4GB
        logging_collector: "on"
        log_directory: /var/log/postgresql
        log_filename: "postgresql-%Y-%m-%d.log"
        log_min_duration_statement: 1000
        ssl: "on"
        ssl_cert_file: /etc/pki/tls/certs/pg-server.crt
        ssl_key_file: /etc/pki/tls/private/pg-server.key
        password_encryption: scram-sha-256

  initdb:
    - encoding: UTF8
    - data-checksums
    - locale: fr_FR.UTF-8

  pg_hba:
    - local   all all                  peer
    - host    all all 127.0.0.1/32     scram-sha-256
    - host    all all 10.1.300.0/24    scram-sha-256   # Zone applicative
    - host    all all 10.1.400.0/24    scram-sha-256   # Réplication intra-zone
    - hostssl replication replicator 10.1.400.0/24 scram-sha-256

postgresql:
  listen: 0.0.0.0:5432
  connect_address: 10.1.400.11:5432
  data_dir: /var/lib/pgsql/16/data
  bin_dir: /usr/pgsql-16/bin
  pgpass: /tmp/pgpass0
  authentication:
    superuser:
      username: postgres
      password: <vault>
    replication:
      username: replicator
      password: <vault>
```

**PgBouncer** (co-localisé sur chaque nœud PG) :

```ini
# /etc/pgbouncer/pgbouncer.ini
[databases]
superset = host=127.0.0.1 port=5432 dbname=superset pool_size=30

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 400
default_pool_size = 30
reserve_pool_size = 10
reserve_pool_timeout = 3
server_tls_sslmode = require
server_tls_ca_file = /etc/pki/tls/certs/ca-bundle.crt
```

> **Important** : Les applications se connectent au PgBouncer du nœud Patroni **leader** uniquement. Utiliser un mécanisme de service discovery : soit HAProxy devant PgBouncer avec health check Patroni API (`GET /primary`), soit configuration client avec libpq `target_session_attrs=read-write` et liste de tous les nœuds.

**Failover Patroni** :
- Failover automatique en < 30 secondes
- `synchronous_mode: true` → 0 perte de données (RPO=0) en fonctionnement nominal
- `pg_rewind` activé pour réintégration rapide de l'ancien leader
- **Fencing** : Patroni gère le fencing logiciel via le DCS (etcd). L'ancien leader se démote automatiquement. Watchdog Linux (`/dev/watchdog`) activé pour hard-fencing en cas de freeze :

```yaml
# Dans patroni.yml
watchdog:
  mode: required  # ou 'automatic'
  device: /dev/watchdog
  safety_margin: 5
```

### 3.4 Redis Sentinel

**Topologie** : 3 nœuds, chacun exécutant Redis Server + Redis Sentinel.

| Nœud | Redis Server | Sentinel | Rôle initial |
|------|-------------|----------|--------------|
| sup-rds-01 | :6379 (master) | :26379 | Master |
| sup-rds-02 | :6379 (replica) | :26379 | Replica |
| sup-rds-03 | :6379 (replica) | :26379 | Replica |

**Configuration Sentinel** (`/etc/redis/sentinel.conf`) :

```
port 26379
sentinel monitor superset-redis 10.1.400.21 6379 2
sentinel down-after-milliseconds superset-redis 5000
sentinel failover-timeout superset-redis 30000
sentinel parallel-syncs superset-redis 1
sentinel auth-pass superset-redis <vault>
requirepass <sentinel-vault>
```

- **Quorum** : 2/3 sentinels doivent s'accorder pour déclencher un failover
- **Failover** : < 10 secondes (down-after=5s + élection + promotion)
- **Configuration Redis Server** :

```
maxmemory 4gb
maxmemory-policy allkeys-lru
requirepass <vault>
masterauth <vault>
appendonly yes
appendfsync everysec
save 900 1
save 300 10
save 60 10000
rename-command FLUSHALL ""
rename-command FLUSHDB ""
rename-command CONFIG ""
```

**Configuration côté Superset** (`superset_config.py`) :

```python
from celery.schedules import crontab

CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_KEY_PREFIX': 'superset_cache_',
    'CACHE_DEFAULT_TIMEOUT': 86400,
    'CACHE_REDIS_SENTINEL_MASTER': 'superset-redis',
    'CACHE_REDIS_SENTINELS': [
        ('10.1.400.21', 26379),
        ('10.1.400.22', 26379),
        ('10.1.400.23', 26379),
    ],
    'CACHE_REDIS_SENTINEL_PASSWORD': '<vault>',
    'CACHE_REDIS_PASSWORD': '<vault>',
}

class CeleryConfig:
    broker_url = 'sentinel://:<vault>@10.1.400.21:26379/0;sentinel://:<vault>@10.1.400.22:26379/0;sentinel://:<vault>@10.1.400.23:26379/0'
    broker_transport_options = {
        'master_name': 'superset-redis',
        'sentinel_kwargs': {'password': '<vault>'},
    }
    result_backend = broker_url
    result_backend_transport_options = broker_transport_options

CELERY_CONFIG = CeleryConfig
```

### 3.5 Celery Workers

**Configuration** :
- 2 workers dédiés (`sup-wkr-01`, `sup-wkr-02`) avec `--concurrency=8` chacun
- Pool : `prefork` (isolation mémoire entre tâches)
- Queues : `default`, `reports`, `sql_lab` (séparation par type de charge)

**celery-redbeat** (scheduler distribué) :
- Remplace `celery beat` classique (SPOF) par un scheduler stocké dans Redis
- Verrou distribué Redis : un seul scheduler actif à tout moment
- Si le noeud scheduler tombe, un autre worker prend le relais en < 30 secondes

```python
# superset_config.py
from celery.schedules import crontab

class CeleryConfig:
    # ... broker config ci-dessus ...
    beat_scheduler = 'redbeat.RedBeatScheduler'
    redbeat_redis_url = 'sentinel://:<vault>@10.1.400.21:26379/1;sentinel://:<vault>@10.1.400.22:26379/1;sentinel://:<vault>@10.1.400.23:26379/1'
    redbeat_redis_options = {
        'master_name': 'superset-redis',
        'sentinel_kwargs': {'password': '<vault>'},
    }
    redbeat_lock_timeout = 25  # secondes
```

**Systemd unit** (exemple worker) :

```ini
# /etc/systemd/system/superset-celery-worker.service
[Unit]
Description=Superset Celery Worker
After=network.target redis-sentinel.target
Requires=network.target

[Service]
Type=forking
User=superset
Group=superset
EnvironmentFile=/etc/sysconfig/superset
WorkingDirectory=/opt/superset
ExecStart=/opt/superset/venv/bin/celery \
    --app=superset.tasks.celery_app:app \
    worker \
    --pool=prefork \
    --concurrency=8 \
    --queues=default,reports,sql_lab \
    --loglevel=INFO \
    --logfile=/var/log/superset/celery-worker.log \
    --pidfile=/run/superset/celery-worker.pid \
    --detach
ExecStop=/bin/kill -TERM $MAINPID
Restart=on-failure
RestartSec=10
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

### 3.6 SLA et objectifs

| Métrique | Objectif | Justification |
|----------|----------|---------------|
| Disponibilité | 99,9 % (8h46 d'arrêt/an max) | Standard bancaire pour outil analytique non-critique |
| RPO (Recovery Point Objective) | 0 (synchronous replication) | Patroni `synchronous_mode=true` |
| RTO (Recovery Time Objective) | < 5 minutes | Failover auto Patroni (30s) + reconnexion app (30s) + marge |
| MTTR (Mean Time To Repair) | < 30 minutes | Réintégration nœud via Ansible + pg_rewind |
| Fenêtre de maintenance | Dimanche 02h-06h | Pas d'impact utilisateur, rolling updates |

---

## 4. Stockage

### 4.1 Layout disques (LVM)

**Nœuds PostgreSQL** (`sup-pgs-*`) :

| VG | LV | Taille | Point de montage | FS | Options mount |
|----|-----|--------|------------------|----|---------------|
| vg_os | lv_root | 20 Go | / | xfs | defaults |
| vg_os | lv_var | 15 Go | /var | xfs | nosuid,nodev |
| vg_os | lv_tmp | 5 Go | /tmp | xfs | nosuid,nodev,noexec |
| vg_os | lv_varlog | 10 Go | /var/log | xfs | nosuid,nodev |
| vg_data | lv_pgdata | 200 Go | /var/lib/pgsql/16/data | xfs | nosuid,nodev,noatime |
| vg_data | lv_pgwal | 100 Go | /var/lib/pgsql/16/pg_wal | xfs | nosuid,nodev,noatime |
| vg_backup | lv_pgbackup | 50 Go | /var/backups/postgresql | xfs | nosuid,nodev |

**Nœuds applicatifs** (`sup-web-*`, `sup-wkr-*`) :

| VG | LV | Taille | Point de montage | FS | Options mount |
|----|-----|--------|------------------|----|---------------|
| vg_os | lv_root | 20 Go | / | xfs | defaults |
| vg_os | lv_var | 15 Go | /var | xfs | nosuid,nodev |
| vg_os | lv_tmp | 5 Go | /tmp | xfs | nosuid,nodev,noexec |
| vg_os | lv_varlog | 10 Go | /var/log | xfs | nosuid,nodev |
| vg_app | lv_superset | 30 Go | /opt/superset | xfs | nosuid,nodev |
| vg_app | lv_applogs | 20 Go | /var/log/superset | xfs | nosuid,nodev |

### 4.2 Performance I/O

| Composant | IOPS min (4K random) | Throughput min | Latence max | Type stockage |
|-----------|---------------------|----------------|-------------|---------------|
| PostgreSQL data (`lv_pgdata`) | 3 000 IOPS | 200 Mo/s | < 1 ms | SSD/NVMe, RAID-10 ou vSAN |
| PostgreSQL WAL (`lv_pgwal`) | 5 000 IOPS | 300 Mo/s | < 0.5 ms | SSD/NVMe dédié (séparé de data) |
| Redis data | 1 000 IOPS | 100 Mo/s | < 1 ms | SSD |
| App / OS | 500 IOPS | 50 Mo/s | < 5 ms | SSD ou HDD 10K RPM |

> **Critique** : Séparer physiquement (LUN distinctes) les volumes `pgdata` et `pgwal` pour éviter la contention I/O entre les écritures séquentielles WAL et les I/O aléatoires data.

### 4.3 Chiffrement LUKS2

**Obligation RGPD** : Chiffrement at-rest de toutes les données personnelles.

```bash
# Création du volume chiffré (exemple pgdata)
cryptsetup luksFormat --type luks2 \
    --cipher aes-xts-plain64 \
    --key-size 512 \
    --hash sha256 \
    --pbkdf argon2id \
    /dev/vg_data/lv_pgdata

cryptsetup luksOpen /dev/vg_data/lv_pgdata pgdata_crypt
mkfs.xfs /dev/mapper/pgdata_crypt
```

**Gestion des clés** :
- Clés stockées dans un **HSM** ou **Vault HashiCorp** (si disponible)
- Alternative air-gapped : clé dans un fichier protégé sur un volume USB chiffré, monté manuellement au boot
- **Fichier `/etc/crypttab`** pour montage automatique avec keyfile :

```
pgdata_crypt /dev/vg_data/lv_pgdata /root/.luks/pgdata.key luks,discard
pgwal_crypt  /dev/vg_data/lv_pgwal  /root/.luks/pgwal.key  luks,discard
```

> **Alerte** : Le montage automatique avec keyfile sur disque local réduit la sécurité. Privilégier le déverrouillage via Tang/Clevis (NBDE) si le réseau interne le permet, ou via Vault.

**Volumes à chiffrer obligatoirement** :
- `/var/lib/pgsql/16/data` (metadata Superset, potentiellement des noms/emails)
- `/var/lib/pgsql/16/pg_wal` (contient les mêmes données en WAL)
- `/var/backups/postgresql`
- `/var/lib/redis` (cache pouvant contenir des données utilisateur)

---

## 5. Réseau

### 5.1 Architecture réseau détaillée

| VLAN | Nom | Sous-réseau | Masque | Passerelle | Usage |
|------|-----|-------------|--------|------------|-------|
| 100 | Utilisateurs | 10.1.100.0 | /24 | 10.1.100.1 | Postes de travail / accès HTTPS |
| 200 | DMZ interne | 10.1.200.0 | /24 | 10.1.200.1 | Load balancers Nginx |
| 300 | Applicatif | 10.1.300.0 | /24 | 10.1.300.1 | Superset Web, Celery Workers |
| 400 | Données | 10.1.400.0 | /24 | 10.1.400.1 | PostgreSQL, Redis |
| 500 | Management | 10.1.500.0 | /24 | 10.1.500.1 | SSH admin, monitoring, Ansible |
| 600 | Backup | 10.1.600.0 | /24 | 10.1.600.1 | Flux de sauvegarde (NFS/SAN) |

**Routage inter-VLAN** : Firewall stateful (ex. Palo Alto, FortiGate) — aucun routage direct entre VLANs sans inspection.

**Adressage IP** :

| Hostname | VLAN 200 | VLAN 300 | VLAN 400 | VLAN 500 |
|----------|----------|----------|----------|----------|
| sup-lb-01 | .11 | — | — | .11 |
| sup-lb-02 | .12 | — | — | .12 |
| VIP Superset | .10 | — | — | — |
| sup-web-01 | — | .11 | — | .13 |
| sup-web-02 | — | .12 | — | .14 |
| sup-wkr-01 | — | .13 | — | .15 |
| sup-wkr-02 | — | .14 | — | .16 |
| sup-beat-01 | — | .15 | — | .17 |
| sup-pgs-01 | — | — | .11 | .18 |
| sup-pgs-02 | — | — | .12 | .19 |
| sup-pgs-03 | — | — | .13 | .20 |
| sup-rds-01 | — | — | .21 | .21 |
| sup-rds-02 | — | — | .22 | .22 |
| sup-rds-03 | — | — | .23 | .23 |

### 5.2 Load balancing

**Nginx upstream** (`/etc/nginx/conf.d/superset.conf`) :

```nginx
upstream superset_backend {
    least_conn;
    server 10.1.300.11:8088 max_fails=3 fail_timeout=30s;
    server 10.1.300.12:8088 max_fails=3 fail_timeout=30s;

    keepalive 32;
}

server {
    listen 443 ssl http2;
    server_name superset.banque-interne.local;

    ssl_certificate     /etc/pki/tls/certs/superset.crt;
    ssl_certificate_key /etc/pki/tls/private/superset.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         'ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers on;
    ssl_session_cache   shared:SSL:10m;
    ssl_session_timeout 1d;

    # HSTS
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-Frame-Options DENY always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';" always;

    # Proxy
    location / {
        proxy_pass http://superset_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Connection "";

        proxy_connect_timeout 10s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;

        # WebSocket pour SQL Lab
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Static assets (cache agressif)
    location /static/ {
        proxy_pass http://superset_backend;
        proxy_cache_valid 200 7d;
        add_header Cache-Control "public, max-age=604800, immutable";
    }

    # Health check endpoint (Keepalived)
    location /health {
        access_log off;
        return 200 "OK";
    }
}
```

**Sticky sessions** : Non requises. Superset est stateless (sessions stockées dans Redis). Le mode `least_conn` est optimal.

### 5.3 DNS interne

| FQDN | Type | Valeur | TTL |
|------|------|--------|-----|
| `superset.banque-interne.local` | A | 10.1.200.10 (VIP) | 300 |
| `sup-lb-01.banque-interne.local` | A | 10.1.200.11 | 3600 |
| `sup-lb-02.banque-interne.local` | A | 10.1.200.12 | 3600 |
| `sup-pg-rw.banque-interne.local` | A | (Patroni leader VIP ou HAProxy) | 30 |
| `*.banque-interne.local` (toutes VMs) | A | IP VLAN Management | 3600 |

> **Recommandation** : Enregistrement DNS dynamique pour `sup-pg-rw` via callback Patroni ou Consul si disponible. Sinon, les applications utilisent la liste des 3 nœuds PgBouncer avec `target_session_attrs=read-write`.

---

## 6. Sauvegarde et restauration

### 6.1 Stratégie de sauvegarde

| Composant | Méthode | Fréquence | Destination | Rétention |
|-----------|---------|-----------|-------------|-----------|
| PostgreSQL (full) | `pg_basebackup --checkpoint=fast --wal-method=stream` | Quotidien 02h00 | NFS `/backup/pg/full/` (VLAN 600) | 14 jours |
| PostgreSQL (WAL continu) | `pgBackRest` ou archivage WAL continu | Continu | NFS `/backup/pg/wal/` | 14 jours |
| PostgreSQL (dump logique) | `pg_dump -Fc superset` | Hebdo dimanche 03h00 | NFS `/backup/pg/dump/` | 30 jours |
| Redis (RDB snapshot) | `BGSAVE` automatique (voir save config) | Toutes les 15 min | Local + copie NFS | 7 jours |
| Redis (AOF) | Appendonly everysec | Continu | Local | Rotation 3 fichiers |
| Fichiers de configuration | `tar` des `/etc/` et `/opt/superset/` | Quotidien | NFS `/backup/config/` | 30 jours |
| Certificats TLS | Copie manuelle dans coffre-fort | À chaque renouvellement | Coffre-fort numérique | Permanent |

### 6.2 Rétention

| Type | Rétention locale | Rétention distante (NFS/tape) |
|------|-----------------|------------------------------|
| Full backup PG | 3 jours | 14 jours |
| WAL archives | 3 jours | 14 jours |
| Dump logique | — | 30 jours |
| Redis RDB | 24h | 7 jours |
| Configurations | 7 jours | 30 jours |

**Conformité RGPD** : Les sauvegardes contenant des données personnelles sont chiffrées avec GPG (clé asymétrique) avant transfert sur le NFS.

### 6.3 Tests de restauration

| Test | Fréquence | Procédure | Critère de succès |
|------|-----------|-----------|-------------------|
| Restauration PG complète | Mensuel | Restaurer le dernier full + WAL sur VM de test → vérifier intégrité `pg_checksums` | Base accessible, 0 corruption, données < RPO |
| Point-in-Time Recovery (PITR) | Trimestriel | Restauration à un timestamp précis | Delta < 1 minute vs timestamp cible |
| Restauration Redis | Trimestriel | Charger RDB sur instance isolée | Toutes les clés présentes |
| DR complet (13 VMs) | Semestriel | Recréation full stack via Ansible + restauration données | Stack fonctionnelle en < 4h |

---

## 7. Supervision et monitoring

### 7.1 Stack de monitoring

**Option recommandée** : S'intégrer au monitoring existant de la banque (souvent Centreon, Zabbix, ou Dynatrace).

**Stack complémentaire si autorisé** :

| Composant | Rôle | Déploiement |
|-----------|------|-------------|
| Prometheus | Collecte métriques | VM dédiée ou existant |
| Grafana | Visualisation (peut utiliser l'instance Superset elle-même) | VM dédiée ou existant |
| Alertmanager | Routage alertes → email/PagerDuty/Teams | Co-localisé avec Prometheus |
| Node Exporter | Métriques OS (CPU, RAM, disque, réseau) | Toutes les 13 VMs |
| postgres_exporter | Métriques PostgreSQL | 3 nœuds PG |
| redis_exporter | Métriques Redis | 3 nœuds Redis |
| nginx_exporter | Métriques Nginx | 2 nœuds LB |
| Superset StatsD | Métriques applicatives Superset | Vers statsd_exporter |

### 7.2 Métriques collectées

**Infrastructure (Node Exporter)** :
- CPU usage (%), load average, steal time (VM)
- RAM usage (%), swap usage
- Disk I/O (IOPS, latence, queue depth) — critique pour PG
- Disk space (% utilisé, inodes)
- Network (bandwidth, erreurs, drops)
- Uptime, NTP drift

**PostgreSQL** :
- Connections (active, idle, waiting, max)
- Transaction rate (TPS), commit/rollback ratio
- Replication lag (bytes, seconds) — critique pour HA
- Cache hit ratio (`blks_hit / (blks_hit + blks_read)`) — cible > 99 %
- Lock waits, deadlocks
- WAL generation rate (Go/h)
- Table/index bloat
- Long-running queries (> 60s)
- Patroni cluster state (leader, replicas, timeline)

**Redis** :
- Memory usage vs maxmemory
- Connected clients
- Evicted keys (alerte si > 0 en continu)
- Keyspace hits/misses ratio
- Replication offset lag
- Sentinel : master status, failover count

**Superset / Celery** :
- Gunicorn workers (active, idle)
- Request latency (p50, p95, p99)
- HTTP error rate (5xx)
- Celery queue length par queue
- Celery task duration (avg, p95)
- Celery task failure rate
- Celery worker heartbeat

### 7.3 Alerting

| Alerte | Seuil | Sévérité | Action |
|--------|-------|----------|--------|
| CPU > 85 % (5 min) | 85 % | Warning | Investigation |
| CPU > 95 % (5 min) | 95 % | Critical | Scale-up / investigation immédiate |
| RAM > 90 % | 90 % | Warning | Vérifier fuites mémoire |
| Disk usage > 80 % | 80 % | Warning | Extension LVM |
| Disk usage > 90 % | 90 % | Critical | Extension urgente |
| PG replication lag > 10 Mo | 10 Mo | Warning | Vérifier réseau / charge |
| PG replication lag > 100 Mo | 100 Mo | Critical | Risque de perte de données au failover |
| Patroni leader change | Event | Info | Vérifier cause du failover |
| Patroni no leader | Event | Critical | Intervention immédiate |
| Redis master down | Event | Critical | Vérifier failover Sentinel |
| Redis evictions > 100/min | 100/min | Warning | Augmenter maxmemory |
| Celery queue > 100 tasks | 100 | Warning | Ajouter workers |
| Celery queue > 500 tasks | 500 | Critical | Problème systémique |
| Gunicorn 5xx > 1 % | 1 % | Critical | Investigation applicative |
| SSL cert expiry < 30 jours | 30j | Warning | Renouveler certificat |
| Keepalived VIP failover | Event | Warning | Vérifier nœud tombé |
| Backup PG échoué | Event | Critical | Vérifier espace / connectivité |
| NTP drift > 500 ms | 500 ms | Warning | Critique pour Patroni / logs |

---

## 8. Automatisation

### 8.1 Ansible playbooks

**Structure du projet Ansible** :

```
ansible/
├── inventory/
│   ├── production/
│   │   ├── hosts.yml
│   │   └── group_vars/
│   │       ├── all.yml
│   │       ├── loadbalancers.yml
│   │       ├── superset_web.yml
│   │       ├── celery_workers.yml
│   │       ├── postgresql.yml
│   │       └── redis.yml
│   └── staging/
├── playbooks/
│   ├── site.yml                  # Full stack deployment
│   ├── 01-base.yml               # OS hardening, packages
│   ├── 02-postgresql.yml         # Patroni + PgBouncer + etcd
│   ├── 03-redis.yml              # Redis + Sentinel
│   ├── 04-superset.yml           # Superset Web + Workers
│   ├── 05-loadbalancer.yml       # Nginx + Keepalived
│   ├── 06-monitoring.yml         # Exporters + alerting
│   ├── 07-backup.yml             # Configuration des backups
│   ├── rolling-update.yml        # Mise à jour sans downtime
│   └── disaster-recovery.yml     # Procédure DR
├── roles/
│   ├── rhel9-base/               # CIS hardening, NTP, firewalld, SELinux, LUKS
│   ├── superset/                 # virtualenv, superset_config.py, systemd units
│   ├── postgresql-patroni/       # PG 16, Patroni, etcd, PgBouncer
│   ├── redis-sentinel/           # Redis 7.x, Sentinel
│   ├── nginx/                    # Reverse proxy, TLS, upstream
│   ├── keepalived/               # VRRP, health checks
│   ├── node-exporter/            # Prometheus node exporter
│   ├── pg-exporter/              # postgres_exporter
│   ├── redis-exporter/           # redis_exporter
│   └── backup/                   # pgBackRest, scripts cron
├── files/
│   └── offline-packages/         # RPMs + wheels Python (air-gapped)
└── ansible.cfg
```

**Rôles clés** :

| Rôle | Responsabilités |
|------|----------------|
| `rhel9-base` | Subscription RHEL offline, CIS Level 2 hardening, SELinux enforcing, firewalld zones, chrony NTP, LUKS setup, audit rules, création user `superset` |
| `superset` | Python 3.11 virtualenv, installation wheels offline, `superset_config.py` (LDAP/SSO, Redis Sentinel, Patroni), `superset db upgrade`, assets compilation, systemd units (gunicorn, celery worker, celery beat) |
| `postgresql-patroni` | PostgreSQL 16 RPM offline, Patroni pip install, etcd binaire, `patroni.yml`, `pg_hba.conf`, `pgbouncer.ini`, bootstrap cluster, SSL certs |
| `redis-sentinel` | Redis 7 RPM offline, `redis.conf`, `sentinel.conf`, systemd, sysctl tuning (`vm.overcommit_memory=1`, `net.core.somaxconn=65535`) |
| `nginx` | Nginx RPM, TLS certs, `superset.conf` upstream, `nginx.conf` hardening, logrotate |
| `keepalived` | Keepalived RPM, `keepalived.conf`, health check scripts, VRRP auth |

**Inventaire** (`hosts.yml`) :

```yaml
all:
  children:
    loadbalancers:
      hosts:
        sup-lb-01:
          keepalived_state: MASTER
          keepalived_priority: 100
        sup-lb-02:
          keepalived_state: BACKUP
          keepalived_priority: 90
    superset_web:
      hosts:
        sup-web-01:
        sup-web-02:
    celery_workers:
      hosts:
        sup-wkr-01:
        sup-wkr-02:
    celery_beat:
      hosts:
        sup-beat-01:
    postgresql:
      hosts:
        sup-pgs-01:
          patroni_name: sup-pgs-01
          patroni_connect_address: 10.1.400.11
        sup-pgs-02:
          patroni_name: sup-pgs-02
          patroni_connect_address: 10.1.400.12
        sup-pgs-03:
          patroni_name: sup-pgs-03
          patroni_connect_address: 10.1.400.13
    redis:
      hosts:
        sup-rds-01:
          redis_role: master
        sup-rds-02:
          redis_role: replica
        sup-rds-03:
          redis_role: replica
```

### 8.2 Pipeline de déploiement air-gapped

```
┌─────────────────────────────────────────────────────────────────┐
│                    ZONE CONNECTÉE (DMZ Build)                   │
│                                                                 │
│  1. Machine de build RHEL 9 (même version que prod)             │
│                                                                 │
│  # Téléchargement RPMs + dépendances                            │
│  $ dnf download --resolve --destdir=/build/rpms \               │
│      python3.11 python3.11-devel gcc libffi-devel \             │
│      openssl-devel postgresql16-server redis nginx \            │
│      keepalived etcd haproxy node_exporter                      │
│                                                                 │
│  # Création du repo local                                       │
│  $ createrepo /build/rpms/                                      │
│                                                                 │
│  # Téléchargement wheels Python                                 │
│  $ pip3.11 download --dest=/build/wheels \                      │
│      apache-superset==4.1.0 gunicorn celery \                   │
│      celery-redbeat psycopg2-binary redis \                     │
│      python-ldap flask-oidc patroni[etcd3] \                    │
│      pgbouncer prometheus_client statsd                         │
│                                                                 │
│  # Vérification intégrité                                       │
│  $ sha256sum /build/rpms/* > /build/SHA256SUMS.rpms             │
│  $ sha256sum /build/wheels/* > /build/SHA256SUMS.wheels         │
│                                                                 │
│  # Empaquetage                                                  │
│  $ tar czf superset-offline-bundle-$(date +%F).tar.gz \         │
│      /build/rpms/ /build/wheels/ /build/SHA256SUMS.*            │
│                                                                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                   Transfert physique
                   (USB chiffré LUKS,
                    double signature,
                    procès-verbal de
                    transfert)
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SAS SÉCURISÉ (Zone tampon)                   │
│                                                                 │
│  2. Vérification intégrité                                      │
│  $ sha256sum -c SHA256SUMS.rpms                                 │
│  $ sha256sum -c SHA256SUMS.wheels                               │
│                                                                 │
│  3. Scan antivirus (ClamAV ou solution entreprise)              │
│  $ clamscan -r /sas/superset-offline-bundle/                    │
│                                                                 │
│  4. Validation par équipe sécurité (signature PV)               │
│                                                                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                   Transfert réseau interne
                   (SCP/rsync via bastion)
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│              ZONE DE PRODUCTION (Air-gapped)                    │
│                                                                 │
│  5. Dépôt sur serveur de repos interne                          │
│  $ rsync -av /sas/rpms/ repo-interne:/var/repos/superset/      │
│                                                                 │
│  6. Configuration repo YUM local sur toutes les VMs             │
│  [superset-offline]                                             │
│  baseurl=http://repo-interne.local/superset/                    │
│  gpgcheck=0  # ou signer les RPMs avec clé GPG interne         │
│  enabled=1                                                      │
│                                                                 │
│  7. Déploiement Ansible (depuis bastion)                        │
│  $ ansible-playbook -i inventory/production playbooks/site.yml  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Processus de mise à jour** :
1. Build du bundle de mise à jour en DMZ (delta RPMs + wheels)
2. Transfert via sas sécurisé (même procédure)
3. Rolling update Ansible : `ansible-playbook playbooks/rolling-update.yml`
   - Workers Celery d'abord (drain + upgrade + restart)
   - Gunicorn (`superset-web`) un par un (Nginx health check retire le nœud)
   - `superset db upgrade` exécuté une seule fois depuis `sup-web-01`
   - Nginx/Keepalived en dernier si nécessaire

### 8.3 Configuration management

| Aspect | Outil / Méthode |
|--------|-----------------|
| Gestion des secrets | Ansible Vault (fichier `vault.yml` chiffré AES-256) |
| Idempotence | Tous les rôles Ansible sont idempotents (mode `--check` supporté) |
| Versioning | Git interne (GitLab on-premise si disponible) |
| Drift detection | Ansible `--check --diff` exécuté quotidiennement via cron, rapport par email |
| Rollback | Tag Git par release + snapshot VM pré-déploiement (supprimé après validation J+3) |

---

## 9. Alertes et hypothèses

### Hypothèses de travail

| # | Hypothèse | Impact si invalide |
|---|-----------|-------------------|
| H1 | L'infrastructure VMware (ou KVM/oVirt) existe et dispose de la capacité (78 vCPU, 200 Go RAM, 2.4 To stockage) | Revoir le sizing ou envisager du bare-metal |
| H2 | Un réseau VLAN segmenté est disponible avec 4+ VLANs configurables | Architecture à adapter pour un réseau plat (risque sécurité) |
| H3 | Un serveur NFS/SAN est disponible pour les sauvegardes en VLAN 600 | Prévoir du stockage local + réplication manuelle |
| H4 | Le service LDAP/AD est accessible depuis le VLAN 300 sur le port 636 (LDAPS) | Configurer un auth local Superset en mode dégradé |
| H5 | Une PKI interne existe pour émettre les certificats TLS (serveurs, PostgreSQL SSL) | Utiliser des certificats auto-signés (non recommandé) |
| H6 | Le NTP (chrony) est disponible dans le réseau air-gapped | Critique : Patroni et etcd nécessitent une synchronisation temporelle < 500 ms |
| H7 | Les équipes d'exploitation ont des compétences Linux/PostgreSQL/Redis | Prévoir une formation ou un accompagnement |
| H8 | La version cible de Superset est 4.1.x (dernière stable LTS à date) | Adapter les dépendances Python/wheels |

### Alertes et risques identifiés

| # | Alerte | Sévérité | Recommandation |
|---|--------|----------|----------------|
| A1 | **Celery Beat SPOF potentiel** : Même avec redbeat, le basculement dépend du bon fonctionnement de Redis Sentinel. Si Redis Sentinel est en split-brain, deux Beat pourraient coexister. | Haute | Monitorer le lock redbeat, alerter si 2 schedulers détectés. Tester le scénario de split-brain. |
| A2 | **LUKS au boot** : En air-gapped, le déverrouillage LUKS automatique nécessite un keyfile local (risque sécurité) ou une intervention manuelle (risque opérationnel au reboot). | Haute | Évaluer Tang/Clevis (NBDE) si un serveur Tang est déployable en zone sécurisée. Sinon, documenter la procédure de déverrouillage manuel. |
| A3 | **PgBouncer et failover Patroni** : Quand Patroni failover le leader PG, les PgBouncer des anciens nœuds pointent encore vers l'ancien leader local. Les applications doivent connaître le bon PgBouncer. | Haute | Ajouter un HAProxy léger devant les PgBouncer avec health check `GET /primary` sur l'API Patroni (port 8008), ou utiliser `libpq` multi-host avec `target_session_attrs=read-write`. |
| A4 | **Dimensionnement Redis mono-thread** : Sous forte charge Celery (>1000 tâches/min) + cache agressif, Redis 7 peut saturer son thread principal. | Moyenne | Activer `io-threads 4` (Redis 7+) pour le I/O. Séparer le broker Celery et le cache sur des instances Redis distinctes si nécessaire. |
| A5 | **Complexité opérationnelle** : 13 VMs avec Patroni + etcd + Sentinel + Keepalived + Celery = stack complexe pour une équipe ops non spécialisée. | Haute | Prévoir 3 jours de formation ops. Documenter les runbooks (failover manuel, ajout de nœud, restauration). Livrer des dashboards Grafana pré-configurés. |
| A6 | **Mise à jour Superset en air-gapped** : Les mises à jour mineures de Superset peuvent introduire de nouvelles dépendances Python non prévues dans le bundle offline. | Moyenne | Toujours rebuilder le bundle complet (pas de delta). Tester en staging avant prod. Versionner les `requirements.txt` figés avec `pip freeze`. |
| A7 | **SELinux** : Patroni, PgBouncer et Redis nécessitent des politiques SELinux custom sous RHEL 9 en mode `enforcing`. | Moyenne | Créer des modules SELinux dédiés (`audit2allow`) et les intégrer au rôle Ansible. Ne jamais passer en `permissive` en production bancaire. |
| A8 | **Certificats TLS** : Expiration des certificats = arrêt de service si non renouvelés. En air-gapped, pas de renouvellement Let's Encrypt automatique. | Moyenne | Monitorer l'expiration (alerte 30j, 7j, 1j). Documenter la procédure de renouvellement via la PKI interne. |

---

*Document généré par l'agent samourai-cloud-infra — ArchiKit*
*Dernière mise à jour : 2026-06-02*
