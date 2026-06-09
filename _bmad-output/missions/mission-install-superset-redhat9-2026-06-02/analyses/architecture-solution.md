---
title: "Architecture Solution — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-solution-architect"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Architecture Solution — Apache Superset sur RHEL 9

## 1. Vue d'ensemble

### 1.1 Description de la solution cible

Apache Superset 4.x est déployé comme plateforme de Business Intelligence self-service pour les directions métiers d'un établissement bancaire (risque, conformité, finance, marketing). La solution remplace ou complète les outils BI propriétaires existants (Tableau, Business Objects) en offrant une capacité de data visualization sans coûts de licence récurrents.

### 1.2 Justification du choix Apache Superset

| Critère | Justification |
|---------|--------------|
| **Coût** | Licence Apache 2.0 — aucun coût de licence. TCO réduit vs. Tableau/Power BI sur 3 ans. |
| **Souveraineté** | Déploiement 100% on-premise, aucune dépendance cloud. Code source auditable. |
| **Fonctionnalités** | SQL Lab, 50+ types de visualisations, dashboards interactifs, alertes, rapports planifiés, Row-Level Security natif. |
| **Intégration** | Connectivité SQLAlchemy vers Oracle, PostgreSQL, SQL Server, Trino, Hive. Support LDAP/OAuth/SAML natif via Flask-AppBuilder. |
| **Communauté** | Projet Apache Foundation top-level, communauté active (60k+ stars GitHub), releases régulières. |
| **Extensibilité** | Architecture plugin pour les visualisations, API REST complète, support Jinja2 pour les requêtes dynamiques. |

### 1.3 Périmètre de la solution

- **In scope** : Déploiement Superset (Web + Workers + Beat), infrastructure de support (PostgreSQL metadata, Redis, Nginx), intégration LDAP/SSO, pipeline de déploiement air-gapped, haute disponibilité, monitoring.
- **Out of scope** : ETL/ELT (pipelines de données amont), moteurs OLAP (Trino/ClickHouse — traités séparément), formation utilisateurs finaux (plan de formation distinct).

---

## 2. Architecture applicative

### 2.1 Composants principaux

| Composant | Technologie | Version | Rôle | Port |
|-----------|-------------|---------|------|------|
| **Superset Web** | Python 3.9+ / Gunicorn / Flask | 4.x | Serveur d'application principal. Sert l'interface web, l'API REST, SQL Lab. Stateless — sessions stockées dans Redis. | 8088/TCP |
| **Celery Workers** | Celery 5.x / Python | 5.x | Exécution asynchrone des requêtes SQL longues, génération de rapports planifiés, alertes email, warm-up du cache. | — |
| **Celery Beat** | Celery Beat / celery-redbeat | 5.x | Planificateur de tâches périodiques (rapports, alertes, purge). Processus singleton avec failover via celery-redbeat. | — |
| **Redis** | Redis 7.x + Sentinel | 7.2+ | Double rôle : (1) cache des résultats de requêtes Superset, (2) broker de messages Celery. Sentinel pour HA. | 6379/TCP, 26379/TCP |
| **PostgreSQL** | PostgreSQL 15+ / Patroni | 15+ | Base de métadonnées Superset (dashboards, datasets, users, logs, permissions). Cluster Patroni pour HA. | 5432/TCP |
| **PgBouncer** | PgBouncer 1.21+ | 1.21+ | Connection pooler PostgreSQL. Réduit le nombre de connexions directes au cluster, gère le basculement Patroni de manière transparente. | 6432/TCP |
| **Nginx** | Nginx 1.24+ | 1.24+ | Reverse proxy, terminaison TLS (TLS 1.2/1.3), cache des fichiers statiques, rate limiting, load balancing vers les instances Superset. | 443/TCP |
| **Keepalived** | Keepalived 2.x | 2.x | VIP (Virtual IP) entre les 2 instances Nginx pour basculement automatique. | VRRP |

### 2.2 Flux applicatifs

#### 2.2.1 Flux utilisateur (synchrone)

```
Utilisateur (navigateur)
    │
    │ HTTPS (443/TCP, TLS 1.2+)
    ▼
Nginx (VIP keepalived)
    │
    │ HTTP (8088/TCP) — réseau interne
    │ Round-robin / least_conn
    ▼
Superset Web (Gunicorn) ×2
    │
    ├──► Redis (cache hit?) ──► Réponse immédiate
    │
    ├──► PostgreSQL metadata (via PgBouncer) ──► Config dashboards, permissions
    │
    └──► Source de données (Oracle/PG/Trino) ──► Exécution SQL ──► Résultat ──► Cache Redis
```

#### 2.2.2 Flux asynchrone (Celery)

```
Superset Web
    │
    │ Publish task (Redis broker)
    ▼
Redis (broker Celery)
    │
    │ Consume task
    ▼
Celery Worker ×N
    │
    ├──► Source de données ──► Exécution SQL longue
    ├──► PostgreSQL metadata ──► Stockage résultat/statut
    └──► Redis ──► Cache du résultat

Celery Beat (planificateur)
    │
    │ Schedule stocké dans Redis (celery-redbeat)
    ▼
Redis (broker) ──► Celery Worker ──► Exécution tâche planifiée
```

#### 2.2.3 Flux d'authentification

```
Utilisateur
    │
    │ HTTPS
    ▼
Nginx ──► Superset Web
    │
    │ LDAPS (636/TCP)
    ▼
Active Directory / LDAP
    │
    │ Bind + Search
    ▼
Réponse auth ──► Superset ──► Création/MAJ session Redis ──► Cookie session
```

#### 2.2.4 Matrice des flux réseau

| Source | Destination | Port | Protocole | Description |
|--------|------------|------|-----------|-------------|
| Utilisateurs | Nginx VIP | 443/TCP | HTTPS (TLS 1.2+) | Accès interface Superset |
| Nginx | Superset Web | 8088/TCP | HTTP | Proxy vers application |
| Superset Web | Redis | 6379/TCP | Redis + TLS | Cache + session |
| Superset Web | Redis Sentinel | 26379/TCP | Redis Sentinel | Découverte du master Redis |
| Superset Web | PgBouncer | 6432/TCP | PostgreSQL + TLS | Accès metadata DB |
| PgBouncer | PostgreSQL | 5432/TCP | PostgreSQL + TLS | Connexion poolée |
| Superset Web | LDAP/AD | 636/TCP | LDAPS | Authentification |
| Celery Workers | Redis | 6379/TCP | Redis + TLS | Broker Celery |
| Celery Workers | PgBouncer | 6432/TCP | PostgreSQL + TLS | Metadata DB |
| Celery Workers | Sources données | Divers | SQLAlchemy + TLS | Exécution requêtes |
| Celery Beat | Redis | 6379/TCP | Redis + TLS | Schedule redbeat |
| Superset Web | Sources données | 1521, 5432, 1433, 8080 | SQLAlchemy + TLS | Requêtes synchrones |
| Composants | SIEM | 514/TCP-TLS | Syslog TLS | Logs d'audit |
| Prometheus | Composants | 9090, 9100, 9121 | HTTP | Métriques monitoring |
| Nginx ↔ Nginx | Multicast/unicast | 112/IP | VRRP | Keepalived heartbeat |

### 2.3 Patterns architecturaux

| Pattern | Application | Justification |
|---------|-------------|---------------|
| **N-tier (3 tiers)** | Présentation (Nginx) → Application (Superset/Celery) → Données (PostgreSQL/Redis/Sources) | Séparation des responsabilités, sécurisation par zone réseau, scalabilité indépendante par tier. |
| **Worker pattern (async)** | Celery Workers consomment les tâches depuis Redis broker | Découplage entre la requête utilisateur et l'exécution longue. Scalabilité horizontale des workers. |
| **Stateless application** | Superset Web instances sont stateless (sessions dans Redis) | Permet le load balancing sans sticky sessions, facilite le scaling horizontal et le failover. |
| **Sidecar pattern** | PgBouncer colocalisé avec ou devant PostgreSQL | Gestion transparente du connection pooling et du failover Patroni. |
| **Sentinel / Leader election** | Redis Sentinel, Patroni, celery-redbeat | Détection de panne et basculement automatique sans intervention humaine. |
| **Cache-aside** | Superset vérifie Redis avant d'exécuter une requête SQL | Réduit la charge sur les sources de données, améliore le temps de réponse. |

---

## 3. Options d'architecture

### 3.1 Option A : Déploiement bare-metal classique (natif Python)

#### Description

Installation de Superset dans un virtualenv Python sur chaque serveur RHEL 9. Les services (superset-web, superset-worker, superset-beat) sont gérés par des unités systemd. PostgreSQL, Redis et Nginx sont installés via les packages RPM depuis un miroir YUM/DNF local.

#### Architecture

```
[Serveur superset-web-01]              [Serveur superset-web-02]
  ├── Python 3.9 virtualenv              ├── Python 3.9 virtualenv
  │   ├── superset-web (gunicorn)        │   ├── superset-web (gunicorn)
  │   └── superset-worker (celery)       │   └── superset-worker (celery)
  └── systemd units                      └── systemd units

[Serveur superset-beat-01]
  ├── Python 3.9 virtualenv
  │   └── superset-beat (celery-redbeat)
  └── systemd unit (+ failover)

[Serveurs redis-01/02/03]              → Redis Sentinel
[Serveurs pg-01/02/03]                 → PostgreSQL Patroni
[Serveurs nginx-01/02]                 → Nginx + Keepalived VIP
```

#### Avantages

- Contrôle total sur chaque composant, versions, configuration
- Compatible CIS Benchmark RHEL 9 et STIG
- SELinux enforcing plus simple à gérer (contextes fichiers standards)
- Pas de dépendance à un runtime conteneur
- Modèle opérationnel familier pour les équipes Ops RHEL
- Logs et métriques directement accessibles sur le filesystem

#### Inconvénients

- Installation initiale plus complexe (compilation de dépendances C, gestion du virtualenv)
- Gestion manuelle des dépendances Python et de leurs mises à jour
- Moins de portabilité entre environnements (dev/staging/prod)
- Rollback plus complexe (pas de simple retour à une image précédente)

### 3.2 Option B : Déploiement conteneurisé (Podman sur RHEL 9)

#### Description

Superset et ses dépendances sont packagés dans des images OCI, construites dans un environnement connecté, scannées (Trivy), puis transférées dans un registre d'images interne (Harbor ou Nexus). Podman en mode rootless exécute les conteneurs, gérés via Quadlet (intégration systemd native de Podman sur RHEL 9).

#### Architecture

```
[Serveur superset-01]                   [Serveur superset-02]
  ├── Podman rootless                     ├── Podman rootless
  │   ├── superset-web (conteneur)        │   ├── superset-web (conteneur)
  │   └── superset-worker (conteneur)     │   └── superset-worker (conteneur)
  └── Quadlet (systemd)                   └── Quadlet (systemd)

[Serveur superset-beat-01]
  ├── Podman rootless
  │   └── superset-beat (conteneur)
  └── Quadlet (systemd)

[Registre interne Harbor/Nexus]        → Images OCI scannées
[Redis, PostgreSQL, Nginx]             → Peuvent être natifs ou conteneurisés
```

#### Avantages

- Reproductibilité garantie (image immuable = même résultat partout)
- Isolation des processus (namespaces, cgroups)
- Rollback simple (retour à l'image précédente)
- Mise à jour atomique (remplacement de conteneur)
- Podman rootless = sécurité renforcée (pas de daemon root)
- Quadlet = intégration native systemd sur RHEL 9

#### Inconvénients

- Nécessite la validation de Podman par la DSI et le RSSI
- SELinux + conteneurs = complexité accrue (`:Z` volumes, contextes spécifiques)
- Gestion d'un registre d'images interne (Harbor/Nexus) en air-gapped
- Overhead opérationnel de build/scan/push des images
- Volumes persistants à gérer pour PostgreSQL et Redis (moins naturel qu'un filesystem natif)
- Compétences Podman/OCI à acquérir si non existantes

### 3.3 Matrice de comparaison

| Critère | Option A (Natif Python) | Option B (Podman) | Poids |
|---------|------------------------|-------------------|-------|
| **Complexité d'installation** | Élevée (compilation, virtualenv, systemd) | Moyenne (build image, registre, Quadlet) | 15% |
| **Complexité opérationnelle (MCO)** | Moyenne (mise à jour manuelle pip, systemd) | Faible (remplacement d'image) | 20% |
| **Haute disponibilité** | Identique (architecture HA indépendante du mode) | Identique | 15% |
| **Conformité sécurité** | ★★★★★ — SELinux natif, CIS Benchmark direct | ★★★★ — Podman rootless, mais validation nécessaire | 20% |
| **Portabilité / reproductibilité** | ★★★ — Dépendant de l'env RHEL exact | ★★★★★ — Image immuable | 10% |
| **Compétences requises** | RHEL + Python — compétences existantes | RHEL + Podman/OCI — compétences à acquérir | 10% |
| **Rollback** | Complexe (snapshot VM ou re-pip install) | Simple (retour image N-1) | 5% |
| **Air-gapped readiness** | ★★★★ — Miroir PyPI + RPM | ★★★ — Miroir PyPI + RPM + registre images | 5% |
| **Score pondéré** | **3.9 / 5** | **3.7 / 5** | — |

---

## 4. Architecture de haute disponibilité

### 4.1 Composants critiques et SPOF

| Composant | Criticité | SPOF si instance unique ? | Stratégie d'élimination du SPOF |
|-----------|-----------|--------------------------|--------------------------------|
| **Nginx** | Haute (point d'entrée) | Oui | 2 instances Nginx + Keepalived VIP. Basculement VRRP < 3 secondes. |
| **Superset Web** | Haute (interface utilisateur) | Oui | 2+ instances derrière Nginx (round-robin). Stateless → failover transparent. |
| **Celery Workers** | Haute (exécution async) | Oui si 1 seul | 2+ workers minimum. Tâches redistribuées automatiquement par Redis en cas de perte d'un worker. |
| **Celery Beat** | Moyenne-Haute (planification) | **Oui — SPOF critique** | **celery-redbeat** : schedule stocké dans Redis, pas sur le filesystem. Plusieurs instances Beat peuvent tourner, seule une est active (leader election via Redis lock). Failover automatique. |
| **Redis** | Haute (cache + broker) | Oui | Redis Sentinel (3 nœuds : 1 master + 2 replicas + 3 sentinels colocalisés). Failover automatique < 30 secondes. |
| **PostgreSQL** | Critique (metadata) | Oui | Cluster Patroni (1 primary + 2 standbys synchrones). Failover automatique via etcd/consul. RPO=0 (synchronous commit), RTO < 30 secondes. |
| **PgBouncer** | Haute (pooling) | Oui | 1 PgBouncer par serveur applicatif (colocalisé) ou 2 PgBouncer dédiés. Suit automatiquement le primary Patroni. |

### 4.2 Stratégie HA retenue

#### 4.2.1 Couche présentation (Nginx)

- **2 serveurs Nginx** en actif/passif avec **Keepalived**
- VIP (Virtual IP) partagée entre les 2 nœuds
- Basculement VRRP automatique en < 3 secondes
- Health check HTTP vers les backends Superset (`/health`)
- Alternative : si un F5/HAProxy d'entreprise existe, l'utiliser comme front-end et placer les 2 Nginx en pool

#### 4.2.2 Couche applicative (Superset)

- **2 instances Superset Web (Gunicorn)** avec 4 workers chacune
- Load balancing par Nginx (méthode `least_conn`)
- Sessions stockées dans Redis → pas de sticky session nécessaire
- **2 Celery Workers** minimum (1 par serveur applicatif)
- **celery-redbeat** pour Celery Beat → élimine le SPOF Beat
  - Le schedule est stocké dans Redis (pas dans un fichier local)
  - Plusieurs processus Beat peuvent tourner simultanément
  - Un seul acquiert le lock Redis et exécute les tâches
  - Si le Beat actif tombe, un autre prend le relais en < 60 secondes

#### 4.2.3 Couche données (Redis)

- **Redis Sentinel** avec 3 nœuds :
  - 1 master (lecture/écriture)
  - 2 replicas (lecture seule, failover)
  - 3 processus Sentinel (colocalisés sur les mêmes serveurs)
- Quorum de failover : 2/3 Sentinels doivent confirmer la panne
- Failover automatique avec promotion d'un replica en master
- Configuration Superset avec `redis+sentinel://` pour découverte automatique du master
- Séparation des databases Redis : DB0 (cache), DB1 (Celery results), DB2 (sessions), DB3 (redbeat)

#### 4.2.4 Couche données (PostgreSQL)

- **Cluster Patroni** avec 3 nœuds :
  - 1 primary (lecture/écriture)
  - 2 standbys synchrones (réplication streaming)
- **etcd** (3 nœuds, colocalisés avec PostgreSQL) pour le consensus de leader election
- **PgBouncer** devant le cluster pour :
  - Connection pooling (mode transaction)
  - Redirection automatique vers le nouveau primary après failover
- Sauvegardes : pgBackRest vers un stockage NFS/SAN avec chiffrement AES-256
  - Full backup hebdomadaire
  - Incremental backup quotidien
  - WAL archiving continu
  - Rétention : 30 jours (conforme DORA Art. 24-27)

### 4.3 Dimensionnement

#### 4.3.1 Hypothèses de sizing

| Paramètre | Valeur |
|-----------|--------|
| Nombre d'utilisateurs concurrents | 50-100 |
| Nombre total d'utilisateurs | 500 |
| Nombre de dashboards | 100-200 |
| Taille moyenne d'un dataset | 1-10 millions de lignes |
| Fréquence de refresh des dashboards | Toutes les 5-15 minutes |
| Rapports planifiés | 20-50 par jour |

#### 4.3.2 Dimensionnement des serveurs

| Serveur | Rôle | vCPU | RAM | Stockage | Réseau | Quantité |
|---------|------|------|-----|----------|--------|----------|
| `superset-app-01/02` | Superset Web (Gunicorn 4w) + Celery Worker (4 concurrency) + PgBouncer local | 8 | 32 Go | 100 Go SSD (OS + app + logs) | 1 Gbps | 2 |
| `superset-beat-01/02` | Celery Beat (celery-redbeat) — actif/standby | 2 | 4 Go | 30 Go SSD | 1 Gbps | 2 |
| `redis-01/02/03` | Redis 7.x + Sentinel | 4 | 16 Go | 50 Go SSD (persistence RDB+AOF) | 1 Gbps | 3 |
| `pg-01/02/03` | PostgreSQL 15 + Patroni + etcd | 8 | 32 Go | 200 Go SSD (data) + 100 Go SSD (WAL) | 1 Gbps | 3 |
| `nginx-01/02` | Nginx + Keepalived | 2 | 4 Go | 30 Go SSD | 1 Gbps | 2 |
| `backup-01` | pgBackRest repo, miroir PyPI/RPM | 4 | 8 Go | 1 To HDD/SAN | 1 Gbps | 1 |

**Total : 13 VMs** (peut être réduit à 9 en colocalisant Redis Sentinel sur les nœuds PostgreSQL et Beat sur les nœuds applicatifs, au prix d'une isolation moindre).

#### 4.3.3 Configuration Gunicorn recommandée

```python
# gunicorn_config.py
bind = '0.0.0.0:8088'
workers = 4                    # 2 × vCPU pour un serveur 8 vCPU (I/O bound)
worker_class = 'gevent'        # Async workers pour les requêtes concurrentes
worker_connections = 1000
timeout = 120                  # Timeout requête (ajuster selon volumétrie)
keepalive = 2
max_requests = 1000            # Restart worker après N requêtes (anti memory leak)
max_requests_jitter = 50
accesslog = '/var/log/superset/gunicorn-access.log'
errorlog = '/var/log/superset/gunicorn-error.log'
loglevel = 'info'
```

#### 4.3.4 Architecture réduite (variante 9 VMs)

Si le budget ne permet pas 13 VMs, une variante à 9 VMs est possible avec colocalisation :

| Serveur | Rôles colocalisés | vCPU | RAM | Quantité |
|---------|-------------------|------|-----|----------|
| `app-01/02` | Superset Web + Celery Worker + Celery Beat (redbeat) + PgBouncer | 8 | 32 Go | 2 |
| `data-01/02/03` | PostgreSQL Patroni + etcd + Redis + Sentinel | 8 | 32 Go | 3 |
| `front-01/02` | Nginx + Keepalived | 2 | 4 Go | 2 |

**Risque** : la colocalisation réduit l'isolation. Une surcharge CPU sur un nœud `data-*` impacte à la fois PostgreSQL et Redis. Acceptable en phase pilote, à revoir pour la production généralisée.

---

## 5. Gestion du mode air-gapped

### 5.1 Stratégie d'approvisionnement des paquets

L'absence d'accès Internet en production impose un pipeline d'approvisionnement en 3 étapes :

```
[Environnement connecté (DMZ build)]     [Sas de transfert]     [Environnement air-gapped (prod)]
                                              (média sécurisé,
  ┌─────────────────────────────┐          diode, ou partage      ┌─────────────────────────────┐
  │ 1. Téléchargement           │          réseau unidirectionnel) │ 4. Installation              │
  │    - RPM (dnf download)     │ ──────────────────────────────► │    - dnf localinstall        │
  │    - Python wheels (pip     │                                  │    - pip install --no-index  │
  │      download)              │                                  │      --find-links /mnt/wheels│
  │    - Images OCI (si opt. B) │                                  │    - podman load (si opt. B) │
  │                             │                                  │                              │
  │ 2. Build / Compilation      │                                  │ 5. Validation                │
  │    - Wheels compilés sur    │                                  │    - Tests de smoke          │
  │      RHEL 9 identique       │                                  │    - Checksums SHA256        │
  │    - Image OCI (si opt. B)  │                                  │                              │
  │                             │                                  │                              │
  │ 3. Scan sécurité            │                                  │                              │
  │    - Trivy (images OCI)     │                                  │                              │
  │    - pip-audit (vulns CVE)  │                                  │                              │
  │    - rpm --checksig         │                                  │                              │
  └─────────────────────────────┘                                  └─────────────────────────────┘
```

### 5.2 Miroir interne

#### 5.2.1 Miroir YUM/DNF local

- **Outil** : `createrepo` + serveur HTTP (Nginx ou Apache sur le serveur backup/miroir)
- **Contenu** : BaseOS, AppStream, EPEL (filtré), packages spécifiques (redis, postgresql15, nginx, python3-devel, gcc, openssl-devel)
- **Mise à jour** : mensuelle (synchronisation depuis l'environnement connecté via sas)
- **Validation** : signature RPM GPG vérifiée avant admission

#### 5.2.2 Miroir PyPI local

- **Outil** : **Nexus Repository Manager** (recommandé — déjà souvent présent en environnement bancaire) ou **devpi** (léger, open-source)
- **Contenu** : apache-superset + toutes les dépendances transitives (200+ packages), drivers SQLAlchemy (psycopg2-binary, cx_Oracle, pymssql, pyhive, trino), celery-redbeat
- **Processus** :
  1. `pip download apache-superset[all] --dest ./wheels --platform manylinux2014_x86_64 --python-version 39` sur machine connectée RHEL 9
  2. Compilation des wheels nécessitant C/C++ sur une VM RHEL 9 miroir
  3. Transfert via sas → upload dans Nexus
  4. `pip install --no-index --find-links /path/to/wheels apache-superset` en production

#### 5.2.3 Registre d'images OCI (Option B uniquement)

- **Outil** : Harbor (recommandé) ou Nexus Docker Registry
- **Contenu** : images Superset custom, Redis, PostgreSQL, Nginx
- **Processus** : `podman save` → transfert → `podman load` ou push vers Harbor interne

### 5.3 Processus de mise à jour

| Étape | Action | Responsable | Environnement |
|-------|--------|-------------|---------------|
| 1 | Veille sécurité (CVE Superset, dépendances Python, RPM) | Équipe sécurité | — |
| 2 | Décision de mise à jour (CAB) | Change Manager | — |
| 3 | Téléchargement + build des artefacts (wheels, RPM, images) | Équipe build / DevOps | DMZ connectée |
| 4 | Scan sécurité (pip-audit, Trivy, rpm --checksig) | Équipe sécurité | DMZ connectée |
| 5 | Transfert via sas sécurisé | Équipe Ops | Sas |
| 6 | Déploiement en pré-production | Équipe Ops | Pré-prod air-gapped |
| 7 | Tests de non-régression (smoke tests, tests dashboards) | QA / Métiers | Pré-prod |
| 8 | `superset db upgrade` (migration Alembic) | DBA / Ops | Pré-prod puis Prod |
| 9 | Déploiement production (rolling update) | Équipe Ops | Prod air-gapped |
| 10 | Validation post-déploiement | Équipe Ops + Métiers | Prod |

**Fréquence cible** : patch de sécurité sous 15 jours, montée de version mineure trimestrielle, montée de version majeure annuelle.

---

## 6. Intégration LDAP/SSO

### 6.1 Mécanisme d'authentification

#### 6.1.1 Options disponibles

| Mécanisme | Technologie Flask-AppBuilder | Complexité | Fonctionnalités |
|-----------|------------------------------|-----------|-----------------|
| **LDAP direct** | `AUTH_TYPE = AUTH_LDAP` | Faible | Bind + search AD, mapping groupes → rôles. Pas de SSO (re-saisie credentials). |
| **OAuth2 / OIDC** | `AUTH_TYPE = AUTH_OAUTH` | Moyenne | SSO via un IdP (Keycloak, ADFS, Ping). Token-based. MFA possible via l'IdP. |
| **SAML 2.0** | `AUTH_TYPE = AUTH_OAUTH` + python3-saml | Élevée | SSO SAML via ADFS ou autre IdP SAML. Standard dans les grandes banques. |

#### 6.1.2 Recommandation

**Recommandation primaire : OAuth2/OIDC** si un Identity Provider (Keycloak, ADFS avec OIDC, PingFederate) est déjà en place dans l'établissement. Cela offre :
- SSO réel (pas de re-saisie des credentials)
- MFA délégué à l'IdP
- Gestion centralisée des sessions et des tokens
- Compatibilité avec la fédération d'identité

**Fallback : LDAP direct** si aucun IdP n'est disponible. Solution plus simple mais sans SSO.

#### 6.1.3 Configuration LDAP (fallback)

```python
# superset_config.py — Authentification LDAP
from flask_appbuilder.security.manager import AUTH_LDAP

AUTH_TYPE = AUTH_LDAP
AUTH_LDAP_SERVER = 'ldaps://ad.banque.internal:636'
AUTH_LDAP_USE_TLS = False  # False car LDAPS (port 636) gère déjà TLS
AUTH_LDAP_SEARCH = 'OU=Utilisateurs,DC=banque,DC=internal'
AUTH_LDAP_SEARCH_FILTER = '(sAMAccountName={username})'
AUTH_LDAP_UID_FIELD = 'sAMAccountName'
AUTH_LDAP_FIRSTNAME_FIELD = 'givenName'
AUTH_LDAP_LASTNAME_FIELD = 'sn'
AUTH_LDAP_EMAIL_FIELD = 'mail'
AUTH_LDAP_BIND_USER = 'CN=svc-superset,OU=Services,DC=banque,DC=internal'
AUTH_LDAP_BIND_PASSWORD = os.environ.get('SUPERSET_LDAP_BIND_PASSWORD')  # Depuis vault
AUTH_LDAP_ALLOW_SELF_SIGNED = False

# Mapping automatique des groupes LDAP → rôles Superset
AUTH_ROLES_MAPPING = {
    'CN=GRP-Superset-Admin,OU=Groupes,DC=banque,DC=internal': ['Admin'],
    'CN=GRP-Superset-Analyste,OU=Groupes,DC=banque,DC=internal': ['Alpha'],
    'CN=GRP-Superset-Viewer,OU=Groupes,DC=banque,DC=internal': ['Gamma'],
    'CN=GRP-Direction-Risques,OU=Groupes,DC=banque,DC=internal': ['Gamma', 'risk_rls'],
    'CN=GRP-Direction-Conformite,OU=Groupes,DC=banque,DC=internal': ['Gamma', 'compliance_rls'],
}
AUTH_ROLES_SYNC_AT_LOGIN = True  # Synchronise les rôles à chaque connexion
AUTH_USER_REGISTRATION = True     # Création automatique du user au premier login
AUTH_USER_REGISTRATION_ROLE = 'Gamma'  # Rôle par défaut
```

#### 6.1.4 Configuration OAuth2/OIDC (recommandée)

```python
# superset_config.py — Authentification OAuth2/OIDC
from flask_appbuilder.security.manager import AUTH_OAUTH

AUTH_TYPE = AUTH_OAUTH
OAUTH_PROVIDERS = [
    {
        'name': 'keycloak',
        'icon': 'fa-key',
        'token_key': 'access_token',
        'remote_app': {
            'client_id': 'superset',
            'client_secret': os.environ.get('SUPERSET_OAUTH_CLIENT_SECRET'),
            'api_base_url': 'https://idp.banque.internal/realms/banque/protocol/openid-connect/',
            'access_token_url': 'https://idp.banque.internal/realms/banque/protocol/openid-connect/token',
            'authorize_url': 'https://idp.banque.internal/realms/banque/protocol/openid-connect/auth',
            'server_metadata_url': 'https://idp.banque.internal/realms/banque/.well-known/openid-configuration',
            'client_kwargs': {
                'scope': 'openid email profile groups',
            },
        },
    },
]
```

### 6.2 Mapping rôles Superset ↔ groupes LDAP

#### 6.2.1 Rôles Superset standard

| Rôle Superset | Droits | Population cible |
|---------------|--------|-----------------|
| **Admin** | Accès complet : configuration, gestion utilisateurs, toutes les données | Équipe Ops, architectes (2-5 personnes) |
| **Alpha** | Création de datasets, SQL Lab, création de dashboards | Data analysts, data engineers (20-50 personnes) |
| **Gamma** | Consultation de dashboards assignés uniquement | Utilisateurs métier (200-400 personnes) |
| **sql_lab** | Accès SQL Lab (complément au rôle de base) | Data analysts |
| **Rôles custom RLS** | Rôles associés à des filtres Row-Level Security | Par direction métier |

#### 6.2.2 Mapping LDAP → Superset

| Groupe AD/LDAP | Rôle(s) Superset | RLS associé |
|----------------|------------------|-------------|
| `GRP-Superset-Admin` | Admin | Aucun (accès total) |
| `GRP-Superset-DataAnalyst` | Alpha, sql_lab | Selon datasets assignés |
| `GRP-Direction-Risques` | Gamma, rls_risk | Filtre : `department = 'RISK'` |
| `GRP-Direction-Conformite` | Gamma, rls_compliance | Filtre : `department = 'COMPLIANCE'` |
| `GRP-Direction-Finance` | Gamma, rls_finance | Filtre : `department = 'FINANCE'` |
| `GRP-Superset-Viewer` | Gamma | Dashboards publics uniquement |

#### 6.2.3 Compte bris-de-glace

Un **compte local admin** (hors LDAP) doit être créé et sécurisé pour les scénarios où l'annuaire LDAP est indisponible :

- Identifiant : `superset-breakglass`
- Mot de passe : 32 caractères, stocké dans un coffre-fort physique et dans le vault applicatif (scellé, double contrôle)
- Utilisation : uniquement en cas de panne LDAP, tracée dans les logs, alerte SIEM automatique
- Revue : mot de passe changé après chaque utilisation

---

## 7. Recommandations et trade-offs

### 7.1 Recommandation d'architecture : Option A (natif Python)

**L'Option A (déploiement natif Python sur RHEL 9) est recommandée** pour les raisons suivantes :

| Facteur | Argumentation |
|---------|---------------|
| **Conformité sécurité** | SELinux enforcing est plus simple à gérer en natif. Les politiques CIS Benchmark RHEL 9 s'appliquent directement. Pas de surface d'attaque additionnelle liée au runtime conteneur. |
| **Compétences existantes** | L'équipe Ops maîtrise RHEL et systemd. L'ajout de Podman/OCI introduit une courbe d'apprentissage non justifiée par le gain. |
| **Air-gapped** | Le pipeline est plus simple : miroir RPM + miroir PyPI suffisent. Pas besoin de gérer un registre d'images OCI supplémentaire. |
| **Maturité opérationnelle** | systemd, journald, logrotate, firewalld — tous les outils natifs RHEL sont directement utilisables. |
| **Dimensionnement** | Pas d'overhead mémoire lié aux conteneurs. Le ratio vCPU/workers Gunicorn est optimisé. |

**Trade-off accepté** : la mise à jour et le rollback sont plus complexes qu'avec des conteneurs. Ce risque est mitigé par :
- Des tests systématiques en pré-production
- Des snapshots VM avant chaque mise à jour majeure
- Une procédure documentée de rollback (restore virtualenv + DB)

### 7.2 Recommandation d'authentification : OAuth2/OIDC si IdP existant

Si l'établissement dispose d'un IdP (Keycloak, ADFS OIDC, PingFederate), **OAuth2/OIDC est recommandé** pour le SSO, le MFA délégué, et la gestion centralisée. Sinon, LDAP direct avec `AUTH_ROLES_SYNC_AT_LOGIN = True`.

### 7.3 Recommandation Celery Beat : celery-redbeat

**celery-redbeat est obligatoire** pour éliminer le SPOF Beat. Le schedule est stocké dans Redis (déjà en HA via Sentinel), et le mécanisme de lock distribué garantit qu'un seul Beat est actif à tout moment.

### 7.4 Trade-offs architecturaux

| Décision | Option retenue | Option rejetée | Justification |
|----------|---------------|----------------|---------------|
| Mode de déploiement | Natif Python (virtualenv) | Podman conteneurisé | Simplicité opérationnelle, compétences existantes, SELinux plus simple |
| HA PostgreSQL | Patroni + etcd | repmgr | Patroni offre un failover plus fiable et une intégration PgBouncer native |
| HA Redis | Redis Sentinel (3 nœuds) | Redis Cluster | Sentinel est plus simple pour un usage cache + broker. Cluster serait surdimensionné. |
| Celery Beat HA | celery-redbeat | systemd failover | redbeat est une solution applicative propre, pas de dépendance au monitoring systemd |
| Load balancer | Nginx + Keepalived | HAProxy, F5 | Nginx est déjà requis comme reverse proxy. Keepalived évite une brique supplémentaire. |
| Connection pooler | PgBouncer | Pgpool-II | PgBouncer est plus léger et plus fiable pour le pooling pur. Pgpool ajoute des fonctionnalités inutiles ici. |
| Miroir PyPI | Nexus Repository | devpi, bandersnatch | Nexus est souvent déjà présent en environnement bancaire et gère RPM + PyPI + OCI. |

---

## 8. Alertes et hypothèses

### 8.1 Alertes

| # | Alerte | Sévérité | Impact | Action requise | Propriétaire |
|---|--------|----------|--------|---------------|-------------|
| A-SOL-1 | **Celery Beat SPOF** | HAUTE | Arrêt des rapports planifiés et alertes | Implémenter celery-redbeat. Tester le failover en pré-prod. | Architecte solution |
| A-SOL-2 | **SELinux enforcing** | HAUTE | Blocage de Superset au démarrage si contextes incorrects | Développer un module SELinux `superset.te`. Budget 3-5j de développement + test. | Architecte sécurité |
| A-SOL-3 | **Pipeline air-gapped bloquant** | HAUTE | Impossible de déployer sans miroir RPM/PyPI fonctionnel | Construire le pipeline de build en phase 0. Valider avec un POC le packaging complet des wheels. | Équipe DevOps |
| A-SOL-4 | **Dimensionnement 13 VMs** | MOYENNE | Budget infrastructure potentiellement sous-estimé | Valider avec le client le nombre de VMs. Proposer la variante 9 VMs si budget contraint. | Chef de projet |
| A-SOL-5 | **Absence d'IdP pour OAuth2/OIDC** | MOYENNE | Dégradation vers LDAP direct (pas de SSO, pas de MFA intégré) | Confirmer la disponibilité d'un IdP. Si absent, planifier le déploiement d'un Keycloak ou utiliser LDAP. | Architecte intégration |
| A-SOL-6 | **Drivers de sources de données** | MOYENNE | Certains drivers nécessitent des librairies natives (Oracle Instant Client) difficiles à packager en air-gapped | Inventorier toutes les sources dès la phase de cadrage. Tester chaque driver en air-gapped. | Architecte données |
| A-SOL-7 | **Gevent + monkey patching** | BASSE | Gunicorn avec worker_class=gevent nécessite le monkey patching. Risque d'incompatibilité avec certaines bibliothèques. | Tester en pré-production avec charge réaliste. Fallback vers `gthread` si problèmes. | Équipe développement |
| A-SOL-8 | **Migration Alembic en HA** | BASSE | `superset db upgrade` doit être exécuté sur un seul nœud. Risque si exécuté en parallèle. | Procédure documentée : arrêter tous les Superset Web sauf un, exécuter la migration, puis redémarrer. | DBA / Ops |

### 8.2 Hypothèses

| # | Hypothèse | Impact si fausse | Probabilité |
|---|-----------|-----------------|-------------|
| H-1 | L'équipe Ops dispose de VMs RHEL 9 provisionnées et accessibles | Retard de 2-4 semaines (provisionnement infra) | Moyenne |
| H-2 | Un miroir Nexus/Artifactory existe ou peut être déployé rapidement | Blocage du pipeline air-gapped, retard de 2-3 semaines | Moyenne |
| H-3 | Python 3.9 natif RHEL 9 est suffisant (pas besoin de Python 3.11+) | Nécessité de compiler Python, complexité accrue | Faible |
| H-4 | Les sources de données sont accessibles depuis la zone applicative (règles firewall existantes) | Délai d'ouverture de flux réseau (processus CAB), retard de 1-4 semaines | Moyenne |
| H-5 | Le certificat TLS pour Nginx sera fourni par la PKI interne | Blocage HTTPS si délai d'émission du certificat | Faible |
| H-6 | Les groupes LDAP/AD pour le mapping des rôles existent ou peuvent être créés | Retard intégration LDAP, démarrage avec comptes locaux temporaires | Moyenne |
| H-7 | Le CAB valide le déploiement en production dans les délais (3-4 mois) | Glissement du planning au-delà de la fenêtre prévue | Faible |
| H-8 | La volumétrie des datasets reste sous 10M de lignes (phase pilote) | Performances dégradées, nécessité d'une couche OLAP (Trino/ClickHouse) | Moyenne |

### 8.3 Décisions à prendre (inputs pour la phase suivante)

| # | Décision | Options | Deadline | Décideur |
|---|----------|---------|----------|----------|
| D-1 | Mode de déploiement | A (natif Python) vs. B (Podman) | Semaine 1 | DSI / RSSI |
| D-2 | Mécanisme d'authentification | LDAP direct vs. OAuth2/OIDC vs. SAML | Semaine 1 | RSSI / Architecte |
| D-3 | Nombre de VMs | 13 (full HA) vs. 9 (colocalisation) | Semaine 2 | Chef de projet / DSI |
| D-4 | Sources de données phase pilote | Liste exhaustive | Semaine 2 | Direction métier |
| D-5 | Nécessité AIPD | Oui / Non | Semaine 1 | DPO |
| D-6 | Outil de miroir PyPI | Nexus vs. Artifactory vs. devpi | Semaine 2 | Équipe DevOps |
