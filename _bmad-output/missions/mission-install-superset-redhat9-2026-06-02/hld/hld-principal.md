---
title: "HLD — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-hld-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# High-Level Design — Apache Superset sur RHEL 9

## 1. Vue d'ensemble de la solution

### 1.1 Description fonctionnelle

Apache Superset 4.x est deploye comme plateforme de Business Intelligence self-service pour un etablissement du secteur bancaire. La solution offre aux directions metiers (risque, conformite, finance, marketing) des capacites de data visualization, d'exploration SQL interactive (SQL Lab), de creation de dashboards, de rapports planifies et d'alertes automatisees — le tout sans couts de licence recurrents (licence Apache 2.0).

**Cas d'usage principaux** :

| Cas d'usage | Description | Population cible |
|-------------|-------------|-----------------|
| **Dashboards interactifs** | Consultation de tableaux de bord KPI par les directions metiers | ~400 utilisateurs Gamma |
| **Exploration SQL (SQL Lab)** | Requetes ad-hoc sur les sources de donnees par les analystes | ~50 analystes Alpha |
| **Rapports planifies** | Generation automatique de rapports PDF/CSV sur schedule Celery | 20-50 rapports/jour |
| **Alertes donnees** | Notifications sur seuils (KRI risque, indicateurs conformite) | Configurees par les analystes |
| **Row-Level Security** | Filtrage automatique des donnees par direction metier (RGPD) | Tous les utilisateurs |

**Perimetre** :

- **In scope** : Deploiement Superset (Web + Workers + Beat), infrastructure de support (PostgreSQL metadata, Redis, Nginx), integration LDAP/SSO, pipeline de deploiement air-gapped, haute disponibilite, monitoring.
- **Out of scope** : ETL/ELT (pipelines de donnees amont), moteurs OLAP (Trino/ClickHouse), formation utilisateurs finaux.

### 1.2 Architecture logique

L'architecture suit un modele **N-tier (3 tiers)** avec separation stricte des responsabilites par zone reseau :

```
┌─────────────────────────────────────────────────────────────────┐
│                        COUCHE PRESENTATION                      │
│                                                                 │
│   Navigateur ──► VIP (Keepalived) ──► Nginx (TLS 1.2/1.3)      │
│                                       Reverse proxy + cache     │
│                                       Rate limiting             │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP/8088
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                       COUCHE APPLICATIVE                        │
│                                                                 │
│   Superset Web (Gunicorn x2)     Celery Workers (x2)            │
│       ├── API REST               ├── Requetes SQL longues       │
│       ├── SQL Lab                ├── Rapports planifies         │
│       └── Dashboards             └── Cache warming              │
│                                                                 │
│   Celery Beat (celery-redbeat)   PgBouncer (connection pooler)  │
│       └── Planificateur HA       └── Failover Patroni           │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        COUCHE DONNEES                           │
│                                                                 │
│   PostgreSQL (Patroni x3)        Redis Sentinel (x3)            │
│       ├── Metadata Superset      ├── Cache resultats            │
│       ├── Replication synchrone  ├── Broker Celery              │
│       └── RPO = 0                ├── Sessions utilisateurs      │
│                                  └── Schedule redbeat           │
│   etcd (x3, colocalise PG)                                      │
│       └── Consensus Patroni                                     │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 Principes directeurs

| # | Principe | Application |
|---|----------|-------------|
| P1 | **Zero Single Point of Failure** | Chaque composant est redonde (2+ instances ou failover automatique < 30s) |
| P2 | **Stateless application tier** | Sessions dans Redis, pas de donnees locales sur les nœuds applicatifs |
| P3 | **Defense en profondeur** | Segmentation VLAN, TLS partout, SELinux enforcing, chiffrement at-rest (LUKS2) |
| P4 | **Air-gapped by design** | Aucune dependance Internet en production ; pipeline d'approvisionnement offline |
| P5 | **Infrastructure as Code** | Deploiement 100% Ansible, idempotent, versionne sous Git |
| P6 | **Least privilege** | Comptes de service dedies, firewall deny-all par defaut, RBAC applicatif |
| P7 | **Observabilite** | Metriques (Prometheus), logs centralises (syslog TLS → SIEM), alerting proactif |
| P8 | **Conformite reglementaire** | RGPD (chiffrement, RLS, audit trail), DORA (RPO=0, retentions backup 30j) |

---

## 2. Architecture des composants

### 2.1 Couche presentation (Nginx + Keepalived)

**Role** : Point d'entree unique pour les utilisateurs. Terminaison TLS, reverse proxy, cache des assets statiques, rate limiting, load balancing.

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| Nginx | 1.24+ | 2 (actif/passif) | `sup-lb-01`, `sup-lb-02` |
| Keepalived | 2.x | 2 (VRRP) | Colocalise avec Nginx |

**Caracteristiques** :

- **VIP** : `10.1.200.10` — adresse virtuelle partagee entre les 2 nœuds via VRRP
- **Failover** : < 3 secondes (advert_int=1, fall=3)
- **TLS** : TLS 1.2 et 1.3 uniquement, ciphers ECDHE-ECDSA/RSA-AES256-GCM-SHA384
- **Load balancing** : methode `least_conn` vers les 2 instances Superset Web
- **Health check** : Verification HTTP `/health` sur les backends Superset
- **Headers securite** : HSTS, X-Content-Type-Options, X-Frame-Options, CSP
- **Cache statique** : Assets `/static/` caches 7 jours (immutable)
- **WebSocket** : Support Upgrade/Connection pour SQL Lab

### 2.2 Couche applicative (Superset Web + Celery)

#### 2.2.1 Superset Web (Gunicorn)

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| Apache Superset | 4.x | 2 | `sup-web-01`, `sup-web-02` |
| Gunicorn | 22.x | 4 workers/instance | worker_class=gevent |
| PgBouncer | 1.21+ | 1 par nœud web | Colocalise |

**Caracteristiques** :

- **Stateless** : Sessions stockees dans Redis → aucune sticky session, failover transparent
- **Gunicorn** : 4 workers gevent, 1000 connections/worker, timeout 120s, max_requests=1000 (anti memory leak)
- **Port** : 8088/TCP (reseau interne uniquement, non expose)

#### 2.2.2 Celery Workers

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| Celery | 5.x | 2 | `sup-wkr-01`, `sup-wkr-02` |

**Caracteristiques** :

- **Pool** : prefork (isolation memoire entre taches)
- **Concurrence** : 8 par worker
- **Queues separees** : `default`, `reports`, `sql_lab` — permet le scaling independant par type de charge
- **Taches principales** : Execution SQL longue, generation de rapports, alertes email, cache warming

#### 2.2.3 Celery Beat (celery-redbeat)

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| celery-redbeat | 2.x | 1 (+ failover auto) | `sup-beat-01` |

**Caracteristiques** :

- **Elimination du SPOF Beat** : Le schedule est stocke dans Redis (pas sur le filesystem local)
- **Leader election** : Verrou distribue Redis avec TTL de 25 secondes
- **Failover** : Si le Beat actif tombe, un autre processus acquiert le lock en < 30 secondes
- **Avantage** : Plusieurs instances Beat peuvent tourner simultanement ; une seule est active

### 2.3 Couche donnees (PostgreSQL + Redis)

#### 2.3.1 PostgreSQL — Cluster Patroni

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| PostgreSQL | 16 | 3 (1 leader + 2 replicas) | `sup-pgs-01/02/03` |
| Patroni | 3.x | 3 | Colocalise avec PG |
| etcd | 3.5+ | 3 | Colocalise avec PG |
| PgBouncer | 1.21+ | 3 | Colocalise avec PG |

**Caracteristiques** :

- **Replication** : Streaming synchrone (`synchronous_mode: true`) → RPO = 0
- **Failover** : Automatique via Patroni/etcd, < 30 secondes
- **Connection pooling** : PgBouncer en mode transaction, 30 connexions par pool, max 400 clients
- **Authentification** : scram-sha-256, SSL obligatoire
- **Parametrage** : `shared_buffers=8GB`, `effective_cache_size=24GB`, `max_connections=200`
- **Fencing** : Patroni + watchdog Linux (`/dev/watchdog`) pour hard-fencing en cas de freeze
- **pg_rewind** : Active pour reintegration rapide de l'ancien leader apres failover

#### 2.3.2 Redis — Sentinel

| Composant | Version | Instances | Deploiement |
|-----------|---------|-----------|-------------|
| Redis Server | 7.2+ | 3 (1 master + 2 replicas) | `sup-rds-01/02/03` |
| Redis Sentinel | 7.2+ | 3 | Colocalise avec Redis Server |

**Caracteristiques** :

- **Double role** : (1) Cache des resultats de requetes Superset + sessions, (2) Broker de messages Celery
- **Quorum** : 2/3 Sentinels doivent confirmer la panne pour declencher un failover
- **Failover** : < 10 secondes (down-after=5s + election + promotion)
- **Memoire** : `maxmemory=4GB`, politique `allkeys-lru`
- **Persistence** : RDB (snapshots) + AOF (appendonly everysec)
- **Separation des databases** : DB0 (cache), DB1 (Celery results), DB2 (sessions), DB3 (redbeat)
- **Securite** : `requirepass`, commandes dangereuses desactivees (`FLUSHALL`, `FLUSHDB`, `CONFIG`)

### 2.4 Couche securite (LDAP, TLS, SELinux)

#### 2.4.1 Authentification LDAP / SSO

Deux options sont supportees, avec recommandation contextuelle :

| Mecanisme | Quand l'utiliser | Fonctionnalites |
|-----------|-----------------|-----------------|
| **OAuth2/OIDC** (recommande) | IdP existant (Keycloak, ADFS OIDC, PingFederate) | SSO reel, MFA delegue a l'IdP, gestion centralisee des tokens |
| **LDAP direct** (fallback) | Aucun IdP disponible | Bind + search AD, mapping groupes → roles, pas de SSO |

**Mapping groupes LDAP → roles Superset** :

| Groupe AD | Role Superset | Acces |
|-----------|---------------|-------|
| `GRP-Superset-Admin` | Admin | Acces complet (2-5 personnes) |
| `GRP-Superset-DataAnalyst` | Alpha, sql_lab | SQL Lab, creation dashboards (~50 personnes) |
| `GRP-Direction-Risques` | Gamma + RLS risk | Dashboards filtres par `department='RISK'` |
| `GRP-Direction-Conformite` | Gamma + RLS compliance | Dashboards filtres par `department='COMPLIANCE'` |
| `GRP-Direction-Finance` | Gamma + RLS finance | Dashboards filtres par `department='FINANCE'` |
| `GRP-Superset-Viewer` | Gamma | Dashboards publics uniquement (~400 personnes) |

**Compte bris-de-glace** : Compte local admin (`superset-breakglass`), mot de passe 32 caracteres stocke dans un coffre-fort physique + vault applicatif, utilisation tracee et alertee au SIEM.

#### 2.4.2 TLS (chiffrement en transit)

| Flux | Protocole | Certificat |
|------|-----------|------------|
| Utilisateur → Nginx | TLS 1.2/1.3 | PKI interne, CN=superset.banque-interne.local |
| Nginx → Superset Web | HTTP (reseau interne isole) | — |
| App → Redis | Redis + TLS | Certificat serveur Redis |
| App → PgBouncer → PG | PostgreSQL + TLS | Certificat serveur PG (`ssl=on`) |
| App → LDAP/AD | LDAPS (port 636) | CA interne |
| Composants → SIEM | Syslog TLS (port 514) | CA interne |
| PG → PG (replication) | SSL + scram-sha-256 | PKI interne |

#### 2.4.3 SELinux

- Mode : **enforcing** (obligatoire en production bancaire)
- Modules custom a developper : `superset.te` pour Gunicorn/Celery, contextes fichiers pour `/opt/superset` et `/var/log/superset`
- Effort estime : 3-5 jours de developpement et test
- Integration : Deployes via le role Ansible `rhel9-base`

#### 2.4.4 Chiffrement at-rest (LUKS2)

Volumes chiffres obligatoirement (conformite RGPD) :

| Volume | Nœuds | Algorithme |
|--------|-------|------------|
| `/var/lib/pgsql/16/data` | sup-pgs-* | AES-256-XTS (LUKS2, argon2id) |
| `/var/lib/pgsql/16/pg_wal` | sup-pgs-* | AES-256-XTS |
| `/var/backups/postgresql` | sup-pgs-* | AES-256-XTS |
| `/var/lib/redis` | sup-rds-* | AES-256-XTS |

Gestion des cles : HSM ou Vault HashiCorp si disponible ; sinon Tang/Clevis (NBDE) ou keyfile local (risque accepte et documente).

---

## 3. Architecture d'infrastructure

### 3.1 Topologie serveurs

**13 VMs RHEL 9.4** reparties sur 3 zones reseau :

| # | Hostname | Role | vCPU | RAM (Go) | Stockage (Go) | Zone |
|---|----------|------|------|----------|---------------|------|
| 1 | `sup-lb-01` | Nginx + Keepalived (MASTER) | 2 | 4 | 70 | DMZ interne |
| 2 | `sup-lb-02` | Nginx + Keepalived (BACKUP) | 2 | 4 | 70 | DMZ interne |
| 3 | `sup-web-01` | Superset Web (Gunicorn) | 8 | 16 | 100 | Applicatif |
| 4 | `sup-web-02` | Superset Web (Gunicorn) | 8 | 16 | 100 | Applicatif |
| 5 | `sup-wkr-01` | Celery Worker | 8 | 16 | 100 | Applicatif |
| 6 | `sup-wkr-02` | Celery Worker | 8 | 16 | 100 | Applicatif |
| 7 | `sup-beat-01` | Celery Beat (redbeat) | 4 | 8 | 70 | Applicatif |
| 8 | `sup-rds-01` | Redis + Sentinel (master) | 4 | 8 | 80 | Donnees |
| 9 | `sup-rds-02` | Redis + Sentinel (replica) | 4 | 8 | 80 | Donnees |
| 10 | `sup-rds-03` | Redis + Sentinel (replica) | 4 | 8 | 80 | Donnees |
| 11 | `sup-pgs-01` | PostgreSQL Patroni + etcd + PgBouncer | 8 | 32 | 400 | Donnees |
| 12 | `sup-pgs-02` | PostgreSQL Patroni + etcd + PgBouncer | 8 | 32 | 400 | Donnees |
| 13 | `sup-pgs-03` | PostgreSQL Patroni + etcd + PgBouncer | 8 | 32 | 400 | Donnees |

**Totaux** : 78 vCPU, 200 Go RAM, ~2 050 Go stockage brut.

**Variante 9 VMs** (budget contraint) : Colocalisation Superset Web + Celery Worker + Beat sur 2 nœuds, et PostgreSQL + Redis sur 3 nœuds. Risque : isolation reduite, surcharge croisee possible. Acceptable en phase pilote.

**Virtualisation** : VMware vSphere 8.x (standard secteur bancaire FR). Regles DRS anti-affinite pour les VMs de meme role. Reservation 100% RAM sur les nœuds PostgreSQL (pas de ballooning). Volumes `pgdata` et `pgwal` en thick eager-zeroed.

### 3.2 Architecture reseau

#### 3.2.1 Segmentation VLAN

| VLAN | Nom | Sous-reseau | Usage |
|------|-----|-------------|-------|
| 100 | Utilisateurs | 10.1.100.0/24 | Postes de travail, acces HTTPS |
| 200 | DMZ interne | 10.1.200.0/24 | Load balancers Nginx, VIP |
| 300 | Applicatif | 10.1.300.0/24 | Superset Web, Celery Workers, Beat |
| 400 | Donnees | 10.1.400.0/24 | PostgreSQL, Redis |
| 500 | Management | 10.1.500.0/24 | SSH admin, monitoring, Ansible |
| 600 | Backup | 10.1.600.0/24 | Flux de sauvegarde NFS/SAN |

**Routage inter-VLAN** : Firewall stateful (Palo Alto, FortiGate) — aucun routage direct entre VLANs sans inspection.

#### 3.2.2 Matrice des flux reseau

| Source | Destination | Port | Protocole | Description |
|--------|-------------|------|-----------|-------------|
| VLAN 100 (Utilisateurs) | VIP 10.1.200.10 | 443/TCP | HTTPS (TLS 1.2+) | Acces interface Superset |
| VLAN 200 (LB) | VLAN 300 (Web) | 8088/TCP | HTTP | Reverse proxy → Gunicorn |
| VLAN 200 (LB ↔ LB) | VLAN 200 | 112/IP | VRRP | Keepalived heartbeat |
| VLAN 300 (App) | VLAN 400 (PG) | 6432/TCP | PostgreSQL + TLS | App → PgBouncer |
| VLAN 300 (App) | VLAN 400 (Redis) | 6379, 26379/TCP | Redis + TLS | App → Redis + Sentinel |
| VLAN 400 (PG ↔ PG) | VLAN 400 | 5432, 2379, 2380, 8008/TCP | PG, etcd, Patroni API | Replication, consensus |
| VLAN 400 (Redis ↔ Redis) | VLAN 400 | 6379, 26379/TCP | Redis | Replication + Sentinel |
| VLAN 300 (App) | LDAP interne | 636/TCP | LDAPS | Authentification |
| VLAN 300 (App) | Sources de donnees | 1521, 5432, 1433, 8080 | SQLAlchemy + TLS | Requetes SQL |
| Composants | SIEM | 514/TCP-TLS | Syslog TLS | Logs d'audit |
| VLAN 500 (Monitoring) | Toutes zones | 9100, 9187, 9121/TCP | HTTP | Prometheus exporters |

#### 3.2.3 DNS interne

| FQDN | Type | Valeur |
|------|------|--------|
| `superset.banque-interne.local` | A | 10.1.200.10 (VIP) |
| `sup-pg-rw.banque-interne.local` | A | Patroni leader (dynamique) |

### 3.3 Haute disponibilite

#### 3.3.1 Vue synthetique HA

| Couche | Mecanisme HA | Nb nœuds | RTO | RPO |
|--------|-------------|----------|-----|-----|
| Presentation (Nginx) | Keepalived VRRP, actif/passif | 2 | < 3s | N/A |
| Application (Superset Web) | Load balancing Nginx (stateless) | 2 | 0s (transparent) | N/A |
| Workers (Celery) | Redistribution auto via Redis broker | 2 | < 10s | 0 (tache re-queuee) |
| Planificateur (Beat) | celery-redbeat (lock distribue Redis) | 1 (+failover) | < 30s | 0 (schedule dans Redis) |
| Cache/Broker (Redis) | Sentinel (1 master + 2 replicas) | 3 | < 10s | ~ quelques secondes |
| Metadata (PostgreSQL) | Patroni (1 leader + 2 replicas sync) | 3 | < 30s | 0 (replication synchrone) |

**SLA cible** : 99,9% de disponibilite (8h46 d'arret/an max). Fenetre de maintenance : dimanche 02h-06h.

#### 3.3.2 Flux de failover

```
[Panne Nginx MASTER]
  Keepalived detecte (3s) → VIP bascule sur BACKUP → Reprise < 3s

[Panne Superset Web 01]
  Nginx health check detecte (30s max) → Retire du upstream → Web 02 absorbe

[Panne Redis Master]
  Sentinel detecte (5s) → Quorum 2/3 → Promotion replica → Client reconnecte via Sentinel discovery

[Panne PostgreSQL Leader]
  Patroni/etcd detecte (30s) → Election nouveau leader → PgBouncer redirige → RPO=0

[Panne Celery Beat]
  Lock Redis expire (25s TTL) → Autre instance redbeat acquiert le lock → < 30s
```

### 3.4 Dimensionnement initial

#### 3.4.1 Hypotheses de charge

| Parametre | Valeur |
|-----------|--------|
| Utilisateurs totaux | 500 |
| Utilisateurs concurrents (pic) | 100 |
| Dashboards actifs | 200 |
| Requetes SQL concurrentes | 50 |
| Taches Celery/heure (pic) | 500 |
| Rapports planifies/jour | 20-50 |
| Taille metadata DB | 5-20 Go |
| Cache Redis | 2-4 Go |

#### 3.4.2 Exigences de performance stockage

| Composant | IOPS min (4K) | Throughput min | Latence max | Type |
|-----------|--------------|----------------|-------------|------|
| PostgreSQL data | 3 000 | 200 Mo/s | < 1 ms | SSD/NVMe, RAID-10 |
| PostgreSQL WAL | 5 000 | 300 Mo/s | < 0.5 ms | SSD/NVMe dedie |
| Redis data | 1 000 | 100 Mo/s | < 1 ms | SSD |
| App / OS | 500 | 50 Mo/s | < 5 ms | SSD |

#### 3.4.3 Scalabilite

| Composant | Strategie principale | Declencheur |
|-----------|---------------------|-------------|
| Superset Web | **Scale-out** (ajouter des VMs derriere Nginx) | Latence p95 > 2s |
| Celery Workers | **Scale-out** (ajouter des VMs) | Queue > 100 taches en attente |
| PostgreSQL | **Scale-up** d'abord (+RAM/IOPS), puis read replicas | Cache hit ratio < 99% |
| Redis | **Scale-up** (+RAM) | Evictions > 0 en continu |

---

## 4. Flux et integrations

### 4.1 Flux utilisateur (synchrone)

```
Utilisateur (navigateur)
    │
    │ HTTPS (443/TCP, TLS 1.2+)
    ▼
Nginx (VIP 10.1.200.10 - Keepalived)
    │
    │ HTTP (8088/TCP) — reseau interne, least_conn
    ▼
Superset Web (Gunicorn) x2
    │
    ├──► Redis : Cache hit? → Reponse immediate (<50ms)
    │
    ├──► PostgreSQL metadata (via PgBouncer 6432) → Config dashboards, permissions, RLS
    │
    └──► Source de donnees (Oracle/PG/Trino) → Execution SQL → Resultat → Cache Redis
```

**Temps de reponse cible** :
- Dashboard (cache hit) : < 500 ms
- Dashboard (cache miss, requete simple) : < 5 s
- SQL Lab (requete ad-hoc) : < 30 s (timeout configurable)

### 4.2 Flux donnees (asynchrone)

```
Superset Web
    │
    │ Publish task (Redis broker, DB0)
    ▼
Redis (broker Celery)
    │
    │ Consume task (queue: reports | sql_lab | default)
    ▼
Celery Worker x2
    │
    ├──► Source de donnees → Execution SQL longue (ex: rapport 10M lignes)
    ├──► PostgreSQL metadata → Stockage resultat/statut
    └──► Redis → Cache du resultat

Celery Beat (celery-redbeat)
    │
    │ Schedule stocke dans Redis (DB3), verrou distribue
    ▼
Redis (broker) → Celery Worker → Execution tache planifiee
    │
    └──► Envoi email (SMTP interne) si alerte/rapport
```

### 4.3 Flux administration

| Flux | Source | Destination | Protocole | Usage |
|------|--------|-------------|-----------|-------|
| SSH administration | Bastion (VLAN 500) | Toutes VMs | SSH (22/TCP) | Administration systeme |
| Ansible deploiement | Bastion (VLAN 500) | Toutes VMs | SSH (22/TCP) | IaC, rolling updates |
| Monitoring metriques | Prometheus (VLAN 500) | Exporters (toutes VMs) | HTTP (9100+) | Collecte metriques |
| Logs centralises | Toutes VMs | SIEM (syslog) | Syslog TLS (514) | Audit, correlation |
| Sauvegarde | sup-pgs-* | NFS (VLAN 600) | NFS/SAN | pg_basebackup, WAL archiving |

### 4.4 Integrations externes

| Systeme externe | Direction | Protocole | Usage |
|----------------|-----------|-----------|-------|
| Active Directory / LDAP | Superset → AD | LDAPS (636) | Authentification, mapping roles |
| IdP (Keycloak/ADFS) | Superset ↔ IdP | HTTPS (OAuth2/OIDC) | SSO, MFA (si IdP disponible) |
| Sources de donnees metiers | Superset → Oracle/PG/Trino/SQL Server | SQLAlchemy + TLS | Requetes de donnees |
| SIEM | Composants → SIEM | Syslog TLS | Logs d'audit securite |
| SMTP interne | Celery Workers → SMTP | SMTP/TLS (587) | Envoi rapports et alertes |
| NTP (chrony) | Toutes VMs → NTP | NTP (123/UDP) | Synchronisation horaire (critique Patroni) |
| PKI interne | Ops → PKI | HTTPS | Emission/renouvellement certificats TLS |

---

## 5. Securite

### 5.1 Perimetre de securite

#### 5.1.1 Segmentation reseau

La solution est deployee sur **4 zones reseau isolees** (VLAN 200/300/400/500), avec routage inter-VLAN exclusivement via firewall stateful. Politique par defaut : **deny all** ; seuls les flux explicitement documentes dans la matrice (section 3.2.2) sont autorises.

#### 5.1.2 Durcissement systeme

| Mesure | Description |
|--------|-------------|
| **CIS Benchmark RHEL 9 Level 2** | Golden image durcie, audit de conformite regulier |
| **SELinux enforcing** | Modules custom pour Superset, Patroni, Redis |
| **firewalld** | Zones configurees par VLAN, regles strictes par service |
| **Comptes de service** | User `superset` non-privilegie, sans shell interactif |
| **Partitionnement LVM** | `/tmp` en noexec,nosuid,nodev ; separation /var, /var/log |
| **Audit Linux** | Rules auditd pour les acces fichiers sensibles et les commandes privilegiees |
| **SSH durci** | Cle RSA 4096+ uniquement, pas de root login, AllowGroups restrictif |

#### 5.1.3 Surface d'attaque

- **Exposition externe** : Un seul port expose aux utilisateurs (443/TCP via VIP)
- **Pas de daemon root** : Gunicorn, Celery, Redis, PgBouncer tournent sous des comptes de service non-root
- **Commandes Redis dangereuses desactivees** : `FLUSHALL`, `FLUSHDB`, `CONFIG` renommees en chaine vide

### 5.2 Gestion des acces

#### 5.2.1 RBAC Superset

| Role | Droits | Population |
|------|--------|------------|
| Admin | Acces complet (configuration, utilisateurs, toutes donnees) | 2-5 personnes (Ops, architectes) |
| Alpha | Creation datasets, SQL Lab, creation dashboards | 20-50 personnes (data analysts) |
| Gamma | Consultation dashboards assignes uniquement | 200-400 personnes (metiers) |
| sql_lab | Complement : acces SQL Lab | Data analysts |
| Roles RLS custom | Filtres Row-Level Security par direction metier | Par groupe AD |

#### 5.2.2 Row-Level Security (RLS)

Le RLS natif de Superset applique des filtres SQL automatiques selon le role de l'utilisateur :

- `GRP-Direction-Risques` → `WHERE department = 'RISK'`
- `GRP-Direction-Conformite` → `WHERE department = 'COMPLIANCE'`
- `GRP-Direction-Finance` → `WHERE department = 'FINANCE'`

Cela garantit que chaque direction ne voit que ses propres donnees, conformement au principe de moindre privilege et aux exigences RGPD de minimisation des donnees.

#### 5.2.3 Gestion des secrets

| Secret | Stockage | Rotation |
|--------|----------|----------|
| Mot de passe LDAP bind | Variable d'environnement (depuis Vault ou Ansible Vault) | Annuelle |
| OAuth2 client_secret | Variable d'environnement | Annuelle |
| Mots de passe PostgreSQL | Ansible Vault (AES-256) | Semestrielle |
| Mots de passe Redis | Ansible Vault | Semestrielle |
| `SECRET_KEY` Superset | Variable d'environnement (64 caracteres) | Annuelle |
| Cle LUKS | HSM/Vault ou keyfile protege | A chaque incident |
| Compte bris-de-glace | Coffre-fort physique + vault scelle | Apres chaque utilisation |

### 5.3 Conformite

#### 5.3.1 RGPD

| Exigence RGPD | Implementation |
|---------------|----------------|
| Minimisation des donnees | RLS natif Superset, filtrage par direction metier |
| Chiffrement at-rest | LUKS2 (AES-256-XTS) sur les volumes PostgreSQL et Redis |
| Chiffrement en transit | TLS 1.2/1.3 sur tous les flux |
| Droit d'acces / suppression | API Superset + procedures manuelles documentees |
| Journalisation | Logs d'audit Superset + syslog centralise vers SIEM |
| Registre des traitements | Documente dans la fiche de traitement du DPO |
| AIPD | A evaluer (decision D-5, semaine 1) selon la nature des donnees visualisees |

#### 5.3.2 DORA (Digital Operational Resilience Act)

| Exigence DORA | Implementation |
|---------------|----------------|
| Art. 24-27 : Sauvegarde et restauration | Backup quotidien, retention 30 jours, tests de restauration mensuels |
| Resilience operationnelle | HA complete (RPO=0, RTO<5min), failover automatique |
| Tests de resilience | DR complet semestriel (reconstruction full stack en < 4h) |
| Gestion des incidents TIC | Integration SIEM, alerting proactif, runbooks documentes |

#### 5.3.3 Audit et tracabilite

- **Logs Superset** : Toutes les actions utilisateur (login, requetes SQL, modifications dashboards) sont tracees dans la metadata DB et envoyees au SIEM
- **Logs systeme** : auditd + journald → syslog TLS → SIEM
- **Utilisation du compte bris-de-glace** : Alerte SIEM automatique, tracee dans les logs, revue post-incident obligatoire
- **Retention des logs** : 12 mois minimum (DORA)

---

## 6. Exploitation

### 6.1 Deploiement

#### 6.1.1 Mode de deploiement : natif Python (virtualenv)

**Decision** : Deploiement natif Python sur RHEL 9 (Option A) recommande.

| Facteur | Justification |
|---------|---------------|
| Conformite securite | SELinux enforcing plus simple en natif, CIS Benchmark directement applicable |
| Competences existantes | Equipe Ops maitrise RHEL + systemd |
| Air-gapped | Pipeline simplifie : miroir RPM + miroir PyPI suffisent (pas de registre OCI) |
| Maturite operationnelle | systemd, journald, logrotate, firewalld — outils natifs RHEL |

**Trade-off accepte** : Rollback plus complexe qu'avec des conteneurs, mitige par des snapshots VM et des tests systematiques en pre-production.

#### 6.1.2 Pipeline air-gapped

```
Zone connectee (DMZ build)          Sas securise              Zone prod (air-gapped)
┌──────────────────────┐    ┌────────────────────┐    ┌──────────────────────┐
│ 1. dnf download RPMs │    │ 4. SHA256 verify   │    │ 7. dnf localinstall  │
│ 2. pip download wheels│──►│ 5. Scan antivirus  │──►│ 8. pip install       │
│ 3. createrepo        │    │ 6. Validation RSSI │    │    --no-index        │
│    + SHA256 checksums │    │                    │    │ 9. ansible-playbook  │
│    + pip-audit scan   │    │                    │    │    site.yml          │
└──────────────────────┘    └────────────────────┘    └──────────────────────┘
     USB chiffre LUKS            PV de transfert          Repo YUM/PyPI local
```

**Frequence de mise a jour** : Patch de securite sous 15 jours, version mineure trimestrielle, version majeure annuelle.

#### 6.1.3 Automatisation Ansible

Deploiement 100% automatise via Ansible :

| Playbook | Fonction |
|----------|----------|
| `site.yml` | Deploiement full stack (13 VMs) |
| `01-base.yml` | OS hardening CIS Level 2, firewalld, SELinux, LUKS |
| `02-postgresql.yml` | Patroni + PgBouncer + etcd |
| `03-redis.yml` | Redis + Sentinel |
| `04-superset.yml` | Superset Web + Workers + Beat |
| `05-loadbalancer.yml` | Nginx + Keepalived |
| `06-monitoring.yml` | Exporters Prometheus |
| `07-backup.yml` | pgBackRest, scripts de sauvegarde |
| `rolling-update.yml` | Mise a jour sans downtime |
| `disaster-recovery.yml` | Procedure DR complete |

**Gestion des secrets** : Ansible Vault (AES-256). **Drift detection** : `ansible-playbook --check --diff` quotidien via cron.

### 6.2 Monitoring

#### 6.2.1 Stack de supervision

Integration au monitoring existant de la banque (Centreon/Zabbix/Dynatrace). Stack complementaire si autorise :

- **Prometheus** : Collecte de metriques
- **Grafana** : Visualisation (dashboards pre-configures livres)
- **Alertmanager** : Routage des alertes
- **Exporters** : Node Exporter (13 VMs), postgres_exporter (3 PG), redis_exporter (3 Redis), nginx_exporter (2 LB), statsd_exporter (Superset)

#### 6.2.2 Alertes critiques

| Alerte | Seuil | Severite |
|--------|-------|----------|
| Patroni no leader | Event | **Critical** |
| Redis master down | Event | **Critical** |
| PG replication lag > 100 Mo | 100 Mo | **Critical** |
| Celery queue > 500 taches | 500 | **Critical** |
| Gunicorn 5xx > 1% | 1% | **Critical** |
| Backup PG echoue | Event | **Critical** |
| CPU > 95% (5 min) | 95% | **Critical** |
| Disk usage > 90% | 90% | **Critical** |
| SSL cert expiry < 30 jours | 30j | Warning |
| Redis evictions > 100/min | 100/min | Warning |
| NTP drift > 500 ms | 500 ms | Warning |

### 6.3 Continuite de service

#### 6.3.1 Sauvegarde

| Composant | Methode | Frequence | Retention |
|-----------|---------|-----------|-----------|
| PostgreSQL (full) | pg_basebackup | Quotidien 02h | 14 jours |
| PostgreSQL (WAL) | pgBackRest, archivage continu | Continu | 14 jours |
| PostgreSQL (dump logique) | pg_dump -Fc | Hebdo dimanche 03h | 30 jours |
| Redis (RDB) | BGSAVE automatique | Toutes les 15 min | 7 jours |
| Configurations | tar /etc/ + /opt/superset/ | Quotidien | 30 jours |
| Certificats TLS | Copie manuelle coffre-fort | A chaque renouvellement | Permanent |

**Chiffrement des sauvegardes** : GPG (cle asymetrique) avant transfert sur NFS. Conforme RGPD.

#### 6.3.2 Tests de restauration

| Test | Frequence | Critere de succes |
|------|-----------|-------------------|
| Restauration PG complete | Mensuel | Base accessible, 0 corruption, donnees < RPO |
| Point-in-Time Recovery | Trimestriel | Delta < 1 minute vs timestamp cible |
| Restauration Redis | Trimestriel | Toutes les cles presentes |
| DR complet (13 VMs) | Semestriel | Stack fonctionnelle en < 4h |

#### 6.3.3 Procedure de mise a jour (rolling update)

1. **Celery Workers** : Drain (plus de nouvelles taches) → upgrade → restart
2. **Celery Beat** : Arret → upgrade → restart (lock redbeat gere la transition)
3. **Superset Web** : Un par un ; Nginx health check retire le nœud du pool → upgrade → restart → reintegration
4. **`superset db upgrade`** : Execute une seule fois depuis `sup-web-01` (tous les autres Web arretes)
5. **Nginx/Keepalived** : En dernier, si necessaire ; failover VRRP pendant la mise a jour

---

## 7. Contraintes et hypotheses

### 7.1 Contraintes

| # | Contrainte | Impact |
|---|-----------|--------|
| C1 | **Reseau air-gapped** : Aucun acces Internet en production | Pipeline offline obligatoire ; miroir RPM + PyPI a maintenir |
| C2 | **SELinux enforcing** : Obligatoire en production bancaire | Modules custom a developper (3-5j), tests specifiques |
| C3 | **RGPD** : Chiffrement at-rest et en transit, RLS, droit d'acces/suppression | LUKS2, TLS partout, Row-Level Security configure par direction |
| C4 | **Haute disponibilite** : Aucun SPOF tolere | 13 VMs, Patroni, Sentinel, Keepalived, celery-redbeat |
| C5 | **PKI interne** : Certificats TLS emis par la PKI de l'etablissement | Dependance a la PKI pour l'emission initiale et les renouvellements |
| C6 | **Processus CAB** : Toute mise en production passe par un Change Advisory Board | Delais potentiels de 1-2 semaines pour les approbations |

### 7.2 Hypotheses

| # | Hypothese | Impact si fausse | Probabilite |
|---|-----------|-----------------|-------------|
| H1 | VMs RHEL 9 provisionnees et accessibles | Retard 2-4 semaines | Moyenne |
| H2 | Miroir Nexus/Artifactory existant ou deployable rapidement | Blocage pipeline air-gapped, retard 2-3 semaines | Moyenne |
| H3 | Python 3.9+ natif RHEL 9 suffisant | Compilation Python custom, complexite accrue | Faible |
| H4 | Sources de donnees accessibles depuis VLAN 300 (firewall) | Delai ouverture de flux (processus CAB), retard 1-4 semaines | Moyenne |
| H5 | Certificat TLS fourni par la PKI interne | Blocage HTTPS | Faible |
| H6 | Groupes LDAP/AD pour le mapping roles existants ou creables | Retard integration LDAP, comptes locaux temporaires | Moyenne |
| H7 | Capacite VMware suffisante (78 vCPU, 200 Go RAM, 2.4 To) | Revoir sizing ou variante 9 VMs | Moyenne |
| H8 | Volumetrie datasets < 10M lignes (phase pilote) | Performances degradees, necessiter couche OLAP (Trino) | Moyenne |
| H9 | NTP (chrony) disponible dans le reseau air-gapped | Critique pour Patroni/etcd (synchronisation < 500ms) | Faible |

### 7.3 Decisions en attente

| # | Decision | Options | Deadline | Decideur |
|---|----------|---------|----------|----------|
| D1 | Nombre de VMs | 13 (full HA) vs 9 (colocalisation) | Semaine 2 | Chef de projet / DSI |
| D2 | Mecanisme d'authentification | LDAP direct vs OAuth2/OIDC vs SAML | Semaine 1 | RSSI / Architecte |
| D3 | Necessite AIPD | Oui / Non | Semaine 1 | DPO |
| D4 | Sources de donnees phase pilote | Liste exhaustive | Semaine 2 | Direction metier |
| D5 | Outil de miroir PyPI | Nexus vs Artifactory vs devpi | Semaine 2 | Equipe DevOps |
| D6 | Gestion des cles LUKS | HSM / Vault / Tang-Clevis / Keyfile | Semaine 2 | RSSI |

### 7.4 Alertes architecturales

| # | Alerte | Severite | Action requise |
|---|--------|----------|----------------|
| A1 | **Pipeline air-gapped bloquant** : Impossible de deployer sans miroir RPM/PyPI fonctionnel | Haute | Construire le pipeline en phase 0 ; POC packaging complet des wheels |
| A2 | **SELinux** : Blocage Superset au demarrage si contextes incorrects | Haute | Developper le module SELinux `superset.te` (budget 3-5j) |
| A3 | **PgBouncer et failover Patroni** : Les PgBouncer locaux pointent vers le PG local ; apres failover, redirection a gerer | Haute | Utiliser `libpq` multi-host avec `target_session_attrs=read-write` ou HAProxy devant PgBouncer |
| A4 | **Complexite operationnelle** : 13 VMs avec Patroni+etcd+Sentinel+Keepalived+Celery = stack complexe | Haute | Prevoir 3 jours de formation ops, livrer des runbooks et dashboards Grafana |
| A5 | **Drivers sources de donnees** : Oracle Instant Client et autres drivers natifs difficiles a packager en air-gapped | Moyenne | Inventorier toutes les sources des la phase de cadrage |
| A6 | **LUKS au boot** : Deverrouillage automatique necessite keyfile local (risque) ou intervention manuelle (risque operationnel) | Moyenne | Evaluer Tang/Clevis (NBDE) |
| A7 | **Migration Alembic en HA** : `superset db upgrade` doit etre execute sur un seul nœud | Basse | Procedure documentee : arreter tous les Web sauf un, migrer, redemarrer |

---

## 8. Prochaines etapes (vers le LLD)

Le Low-Level Design (LLD) detaillera les elements suivants pour chaque composant :

| # | Livrable LLD | Contenu |
|---|-------------|---------|
| 1 | **LLD PostgreSQL Patroni** | `patroni.yml` complet, `pg_hba.conf`, tuning PostgreSQL, procedures de failover/switchover/reintegration, scripts de backup pgBackRest |
| 2 | **LLD Redis Sentinel** | `redis.conf` et `sentinel.conf` complets, tuning sysctl, procedures de failover |
| 3 | **LLD Superset** | `superset_config.py` complet (LDAP/OAuth2, Redis Sentinel, cache, Celery, RLS), systemd units, configuration Gunicorn |
| 4 | **LLD Nginx + Keepalived** | `nginx.conf` et `superset.conf` complets, `keepalived.conf`, scripts health check |
| 5 | **LLD Securite** | Modules SELinux (`superset.te`), regles firewalld detaillees, configuration LUKS2, politique de certificats, regles auditd |
| 6 | **LLD Ansible** | Playbooks et roles complets, inventaire, variables, Ansible Vault, procedures de rolling update et DR |
| 7 | **LLD Monitoring** | Configuration Prometheus, regles d'alerte Alertmanager, dashboards Grafana, integration SIEM |
| 8 | **LLD Pipeline air-gapped** | Scripts de build, procedure de transfert sas, repo YUM local, miroir PyPI, checksums |
| 9 | **Runbooks operationnels** | Procedures de failover manuel, ajout de nœud, restauration, mise a jour, gestion des certificats |
| 10 | **Plan de tests** | Tests d'installation, tests de charge, tests de failover HA, tests de securite (pentest), tests RGPD |

**Planning previsionnel** :

| Phase | Duree | Activites |
|-------|-------|-----------|
| Phase 0 — Preparation | 2 semaines | Pipeline air-gapped, provisionnement VMs, PKI, ouverture de flux |
| Phase 1 — Infrastructure | 2 semaines | Deploiement PG/Redis/Nginx via Ansible, hardening OS |
| Phase 2 — Application | 2 semaines | Installation Superset, integration LDAP/SSO, configuration RLS |
| Phase 3 — Validation | 2 semaines | Tests HA, tests de charge, tests securite, recette metier |
| Phase 4 — MEP | 1 semaine | CAB, deploiement production, hypercare |

**Duree totale estimee** : 9 semaines (hors delais CAB et provisionnement infra).

---

*Document genere par l'agent samourai-hld-writer — ArchiKit*
*Derniere mise a jour : 2026-06-02*
