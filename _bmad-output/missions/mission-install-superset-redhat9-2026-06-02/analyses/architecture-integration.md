---
title: "Architecture d'integration — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-integration-architect"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Architecture d'integration — Apache Superset sur RHEL 9

> **Contexte** : Deploiement Apache Superset 4.x en environnement bancaire sur RHEL 9, reseau air-gapped, avec exigences RGPD, haute disponibilite et authentification centralisee LDAP/SSO.

---

## 1. Cartographie des flux

### 1.1 Flux entrants (Sources de donnees → Superset)

| # | Source | Protocole | Port | Driver SQLAlchemy | Usage |
|---|--------|-----------|------|-------------------|-------|
| F-IN-01 | Oracle Database (datawarehouse) | TCP/SQL*Net | 1521 | `cx_Oracle` / `oracledb` | Requetes analytiques, dashboards metier |
| F-IN-02 | Microsoft SQL Server | TCP/TDS | 1433 | `pymssql` ou `pyodbc` | Donnees transactionnelles, reporting reglementaire |
| F-IN-03 | PostgreSQL (bases metier) | TCP/PostgreSQL | 5432 | `psycopg2-binary` | Donnees operationnelles |
| F-IN-04 | PostgreSQL (metastore Superset) | TCP/PostgreSQL | 5432 | `psycopg2-binary` | Metadonnees internes Superset |
| F-IN-05 | Redis (broker/cache) | TCP/Redis | 6379 | — (direct Celery/Flask-Caching) | Cache des resultats, broker Celery |
| F-IN-06 | Data Lake (Hive/Trino/Presto) | TCP/Thrift ou HTTP | 10000/8080 | `pyhive` / `trino` | Requetes sur donnees massives |
| F-IN-07 | LDAP / Active Directory | TCP/LDAPS | 636 | — (Flask-AppBuilder LDAP) | Authentification, autorisation |
| F-IN-08 | Serveur de temps (NTP) | UDP/NTP | 123 | — | Synchronisation horaire |

**Principes** :
- Toutes les connexions aux sources de donnees utilisent **SQLAlchemy** comme couche d'abstraction.
- Les connexions traversent des **firewalls inter-zones** avec regles explicites (cf. section 5.2).
- Chiffrement TLS obligatoire pour tout flux transportant des donnees (cf. section 5.3).

### 1.2 Flux sortants (Superset → consommateurs)

| # | Destination | Protocole | Port | Usage |
|---|-------------|-----------|------|-------|
| F-OUT-01 | Navigateurs utilisateurs | HTTPS | 443 | Interface web Superset (via reverse-proxy Nginx) |
| F-OUT-02 | Serveur SMTP | TCP/SMTP | 587 (STARTTLS) | Alertes et rapports programmes |
| F-OUT-03 | Webhook interne | HTTPS | 443 | Notifications vers outils internes (optionnel) |
| F-OUT-04 | Stockage NFS/CIFS | TCP | 2049/445 | Export CSV/PDF sur partage reseau |
| F-OUT-05 | API REST consumers | HTTPS | 443 | Applications tierces consommant l'API Superset |

**Contraintes RGPD** :
- Aucun flux sortant vers Internet (air-gapped).
- Les exports CSV/PDF contenant des donnees personnelles doivent etre traces (audit log).
- Les alertes email ne doivent pas contenir de donnees personnelles en clair dans le corps du message.

### 1.3 Flux d'administration

| # | Source/Destination | Protocole | Port | Usage |
|---|---------------------|-----------|------|-------|
| F-ADM-01 | Bastion SSH | TCP/SSH | 22 | Administration systeme |
| F-ADM-02 | Serveur de sauvegarde | TCP | variable | Backup PostgreSQL (pg_dump), configs |
| F-ADM-03 | Supervision (Prometheus/Zabbix) | TCP/HTTP | 9090/8125 | Collecte metriques, StatsD |
| F-ADM-04 | Centralisation logs (rsyslog/ELK) | TCP/UDP | 514/5044 | Logs applicatifs et systeme |
| F-ADM-05 | Serveur de depot RPM interne | HTTPS | 443 | Mises a jour RHEL, paquets Python |
| F-ADM-06 | Ansible/Satellite | TCP/SSH | 22/443 | Gestion de configuration |

---

## 2. Connecteurs de donnees

### 2.1 Drivers SQLAlchemy supportes

| Source | Package Python | Dependance systeme RHEL 9 | URI SQLAlchemy | Notes |
|--------|---------------|---------------------------|----------------|-------|
| Oracle 19c/21c | `oracledb` (thin mode) ou `cx_Oracle` | Oracle Instant Client 21.x RPM | `oracle+oracledb://user:pass@host:1521/service` | `oracledb` en mode thin ne necessite pas Instant Client ; mode thick pour fonctionnalites avancees |
| SQL Server 2019+ | `pymssql` | `freetds-devel`, `gcc` | `mssql+pymssql://user:pass@host:1433/db` | Alternative : `pyodbc` + `unixODBC` + ODBC Driver 18 |
| PostgreSQL 15+ | `psycopg2-binary` | `libpq-devel` (si compilation) | `postgresql+psycopg2://user:pass@host:5432/db` | Preferer `psycopg2-binary` en air-gapped pour eviter la compilation |
| MySQL/MariaDB | `mysqlclient` | `mysql-devel`, `gcc` | `mysql+mysqldb://user:pass@host:3306/db` | Rarement utilise en contexte bancaire |
| Trino / Presto | `trino[sqlalchemy]` | — | `trino://user@host:8080/catalog/schema` | Authentification Kerberos possible |
| Apache Hive | `pyhive[hive]` + `thrift` | `cyrus-sasl-devel` (si Kerberos) | `hive://host:10000/db` | Necessite thrift_transport si SASL |
| ClickHouse | `clickhouse-connect` | — | `clickhousedb://user:pass@host:8123/db` | Moteur analytique performant |

### 2.2 Installation air-gapped des drivers

**Strategie generale** :

```
[Poste connecte Internet]          [Depot interne]          [Serveur Superset RHEL 9]
       |                                 |                            |
  pip download --platform              copie                    pip install
  manylinux2014_x86_64               securisee                 --no-index
  --python-version 3.11                (USB/SCP)               --find-links
       |                                 |                      /opt/superset/wheels/
       +--- wheels/*.whl ------>  /repo/python/wheels/ -------->
```

**Etapes detaillees** :

1. **Preparation sur poste connecte** (meme architecture x86_64, meme version Python 3.11) :
   ```bash
   # Telecharger tous les wheels necessaires
   pip download \
     --dest ./wheels \
     --platform manylinux2014_x86_64 \
     --python-version 3.11 \
     --only-binary=:all: \
     apache-superset==4.1.0 \
     cx_Oracle pymssql psycopg2-binary \
     pyhive[hive] trino[sqlalchemy] oracledb

   # Pour les packages sans wheel pre-compile (ex: pymssql),
   # compiler sur une machine RHEL 9 identique puis copier le .whl
   ```

2. **Dependances systeme RHEL 9** (paquets RPM a provisionner) :
   ```bash
   # Paquets RPM necessaires (a telecharger via reposync ou yumdownloader)
   dnf install -y \
     gcc gcc-c++ make \
     python3.11-devel \
     libffi-devel openssl-devel \
     libpq-devel \
     freetds-devel \
     cyrus-sasl-devel cyrus-sasl-plain \
     unixODBC-devel \
     redhat-rpm-config
   ```

3. **Installation sur le serveur cible** :
   ```bash
   # Depuis le repertoire des wheels transferes
   pip install --no-index --find-links /opt/superset/wheels/ \
     apache-superset==4.1.0
   pip install --no-index --find-links /opt/superset/wheels/ \
     cx_Oracle pymssql psycopg2-binary
   ```

**ALERTE** : Certains packages (notamment `pymssql`, `cx_Oracle` en mode thick) contiennent des extensions C qui doivent etre compilees sur la meme version de RHEL 9 et de Python. Prevoir une machine de build identique a la cible.

### 2.3 Configuration des connexions

**Gestion des secrets** :

```python
# superset_config.py — NE JAMAIS stocker de mots de passe en clair

import os

# Metastore Superset
SQLALCHEMY_DATABASE_URI = os.environ.get(
    'SUPERSET_META_DB_URI',
    'postgresql+psycopg2://superset:${VAULT_SECRET}@pghost:5432/superset'
)

# Secret key (generer avec: openssl rand -base64 42)
SECRET_KEY = os.environ.get('SUPERSET_SECRET_KEY')

# Redis
CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_DEFAULT_TIMEOUT': 300,
    'CACHE_KEY_PREFIX': 'superset_',
    'CACHE_REDIS_URL': os.environ.get(
        'SUPERSET_REDIS_URL',
        'redis://:${REDIS_PASS}@redis-host:6379/0'
    ),
}

# Celery broker
class CeleryConfig:
    broker_url = os.environ.get(
        'SUPERSET_CELERY_BROKER',
        'redis://:${REDIS_PASS}@redis-host:6379/1'
    )
    result_backend = os.environ.get(
        'SUPERSET_CELERY_RESULT',
        'redis://:${REDIS_PASS}@redis-host:6379/2'
    )

CELERY_CONFIG = CeleryConfig
```

**Recommandations secrets management** :
- Utiliser **HashiCorp Vault** ou **CyberArk** pour l'injection des secrets.
- Alternative minimale : fichier `.env` avec permissions `0600`, propriete `superset:superset`.
- Rotation des mots de passe base de donnees : via Vault dynamic secrets ou procedure manuelle trimestrielle.
- **Jamais** de credentials dans le code source ou les images de deploiement.

---

## 3. Integration LDAP / Active Directory

### 3.1 Architecture d'authentification

```
 Utilisateur           Nginx             Superset             LDAP/AD
     |                   |                  |                    |
     |--- HTTPS GET ---->|                  |                    |
     |                   |--- proxy ------->|                    |
     |                   |                  |--- LDAP BIND ----->|
     |                   |                  |    (credentials)   |
     |                   |                  |<-- BIND result ----|
     |                   |                  |                    |
     |                   |                  |--- LDAP SEARCH --->|
     |                   |                  |    (groupes)       |
     |                   |                  |<-- groupes --------|
     |                   |                  |                    |
     |                   |<-- session ------|                    |
     |<-- page + cookie -|                  |                    |
```

**Composants** :
- **Flask-AppBuilder (FAB)** : framework sous-jacent de Superset, integre nativement le module `AUTH_LDAP`.
- **python-ldap** : bibliotheque Python utilisee par FAB pour les operations LDAP.
- **Dependance systeme** : `openldap-clients`, `openldap-devel` (RHEL 9).

### 3.2 Configuration technique

```python
# superset_config.py — Section LDAP

from flask_appbuilder.security.manager import AUTH_LDAP

# --- Type d'authentification ---
AUTH_TYPE = AUTH_LDAP

# --- Serveur LDAP ---
AUTH_LDAP_SERVER = "ldaps://ldap.banque-interne.local:636"
AUTH_LDAP_USE_TLS = False  # False car ldaps:// (implicite), True si ldap:// + STARTTLS

# --- Bind technique (service account) ---
AUTH_LDAP_BIND_USER = "CN=svc-superset,OU=Services,DC=banque-interne,DC=local"
AUTH_LDAP_BIND_PASSWORD = os.environ.get("SUPERSET_LDAP_BIND_PASSWORD")

# --- Recherche utilisateurs ---
AUTH_LDAP_SEARCH = "OU=Utilisateurs,DC=banque-interne,DC=local"
AUTH_LDAP_SEARCH_FILTER = "(sAMAccountName={username})"
AUTH_LDAP_UID_FIELD = "sAMAccountName"

# --- Mapping prenom/nom/email ---
AUTH_LDAP_FIRSTNAME_FIELD = "givenName"
AUTH_LDAP_LASTNAME_FIELD = "sn"
AUTH_LDAP_EMAIL_FIELD = "mail"

# --- Mapping groupes LDAP → roles Superset ---
AUTH_ROLES_MAPPING = {
    "CN=GRP-Superset-Admin,OU=Groupes,DC=banque-interne,DC=local": ["Admin"],
    "CN=GRP-Superset-Analyst,OU=Groupes,DC=banque-interne,DC=local": ["Alpha"],
    "CN=GRP-Superset-Viewer,OU=Groupes,DC=banque-interne,DC=local": ["Gamma"],
    "CN=GRP-Superset-SQL,OU=Groupes,DC=banque-interne,DC=local": ["sql_lab"],
}

# --- Synchronisation des roles ---
AUTH_ROLES_SYNC_AT_LOGIN = True

# --- Creation auto des utilisateurs ---
AUTH_USER_REGISTRATION = True
AUTH_USER_REGISTRATION_ROLE = "Gamma"  # Role par defaut minimal

# --- TLS / Certificats ---
AUTH_LDAP_TLS_CACERTFILE = "/etc/pki/tls/certs/ca-interne.pem"
AUTH_LDAP_ALLOW_SELF_SIGNED = False
```

**Roles Superset recommandes pour le contexte bancaire** :

| Role Superset | Permissions cles | Mapping LDAP suggere |
|--------------|------------------|----------------------|
| Admin | Administration complete | Equipe plateforme uniquement |
| Alpha | Creation dashboards, SQL Lab | Analystes donnees, data engineers |
| Gamma | Consultation dashboards uniquement | Managers, metier, auditeurs |
| sql_lab | Acces SQL Lab (ajoute aux autres) | Data analysts habilites |
| Public | Aucun acces (desactive) | — |

### 3.3 SSO / SAML / OAuth2

**Option A — SAML 2.0** (recommande si IdP existant type ADFS/Keycloak) :

```python
from flask_appbuilder.security.manager import AUTH_OID
# Necessite le package python3-saml (+ xmlsec1 sur RHEL 9)
# Configuration via metadata XML de l'IdP
AUTH_TYPE = AUTH_OID
CUSTOM_SECURITY_MANAGER = SupersetSecurityManager  # classe custom avec SAML
```

Dependances systeme RHEL 9 :
```bash
dnf install -y xmlsec1 xmlsec1-openssl libtool-ltdl
pip install python3-saml
```

**Option B — OAuth2 / OpenID Connect** (Keycloak, Azure AD) :

```python
from flask_appbuilder.security.manager import AUTH_OAUTH

AUTH_TYPE = AUTH_OAUTH
OAUTH_PROVIDERS = [
    {
        'name': 'keycloak',
        'icon': 'fa-key',
        'token_key': 'access_token',
        'remote_app': {
            'client_id': os.environ.get('OAUTH_CLIENT_ID'),
            'client_secret': os.environ.get('OAUTH_CLIENT_SECRET'),
            'server_metadata_url': 'https://keycloak.banque-interne.local/realms/banque/.well-known/openid-configuration',
            'api_base_url': 'https://keycloak.banque-interne.local/realms/banque/protocol/openid-connect/',
            'access_token_url': 'https://keycloak.banque-interne.local/realms/banque/protocol/openid-connect/token',
            'authorize_url': 'https://keycloak.banque-interne.local/realms/banque/protocol/openid-connect/auth',
            'client_kwargs': {
                'scope': 'openid email profile',
            },
        },
    },
]
```

**Recommandation** : En contexte bancaire, privilegier **LDAP direct** si l'infrastructure SSO n'est pas encore en place, sinon **OAuth2/OIDC via Keycloak** pour une architecture plus moderne et compatible MFA.

---

## 4. Integration supervision

### 4.1 Metriques applicatives

**StatsD** (natif Superset) :

```python
# superset_config.py
STATS_LOGGER = None  # Utiliser le StatsD logger integre

# Configuration StatsD
STATSD_HOST = 'statsd-host.banque-interne.local'
STATSD_PORT = 8125
STATSD_PREFIX = 'superset'
```

Metriques cles emises :
- `superset.query.duration` — duree des requetes SQL
- `superset.cache.hit` / `superset.cache.miss` — efficacite du cache
- `superset.dashboard.load_time` — temps de chargement des dashboards
- `superset.celery.task.*` — statut des taches asynchrones
- `superset.error.*` — compteurs d'erreurs

**Prometheus** (via StatsD exporter ou custom) :

```yaml
# prometheus-statsd-exporter mapping (extrait)
mappings:
  - match: "superset.query.*"
    name: "superset_query_duration_seconds"
    timer_type: histogram
  - match: "superset.cache.*"
    name: "superset_cache_operations_total"
    match_type: glob
```

**Alerting Prometheus recommande** :

| Alerte | Condition | Severite |
|--------|-----------|----------|
| SupersetDown | `up{job="superset"} == 0` pendant 2min | Critical |
| SupersetHighQueryTime | `superset_query_duration_seconds > 30` | Warning |
| SupersetCacheHitLow | `rate(cache_hit) / rate(cache_total) < 0.5` | Warning |
| CeleryWorkerDown | `celery_workers_active == 0` pendant 5min | Critical |
| PostgresMetastoreDown | connexion metastore impossible | Critical |
| RedisDown | connexion Redis impossible | Critical |

### 4.2 Logs

**Configuration logging Superset** :

```python
# superset_config.py
import logging

LOG_FORMAT = '%(asctime)s %(levelname)s %(name)s %(funcName)s %(message)s'
LOG_LEVEL = 'INFO'

# Logs structures JSON (recommande pour ELK/Splunk)
ADDITIONAL_MODULE_DS_MAP = {}
ENABLE_CHUNK_ENCODING = False

# Redirection vers fichier + rotation
LOG_FILE = '/var/log/superset/superset.log'
```

**Rotation des logs (logrotate)** :

```
# /etc/logrotate.d/superset
/var/log/superset/*.log {
    daily
    rotate 90
    compress
    delaycompress
    missingok
    notifempty
    create 0640 superset superset
    postrotate
        systemctl reload superset-web 2>/dev/null || true
    endscript
}
```

**Integration rsyslog/journald** :

```bash
# Si Superset tourne via systemd, les logs sont dans journald
journalctl -u superset-web -u superset-worker --since "1 hour ago"

# Forwarding vers SIEM
# /etc/rsyslog.d/50-superset.conf
if $programname == 'superset' then @@siem.banque-interne.local:514
```

**Retention RGPD** : Les logs contenant des identifiants utilisateurs doivent etre purges apres la duree legale de retention (typiquement 1 an pour les logs d'acces en contexte bancaire reglemente).

### 4.3 Health checks

**Endpoints natifs Superset** :

| Endpoint | Methode | Reponse OK | Usage |
|----------|---------|------------|-------|
| `/health` | GET | `"OK"` (200) | Check basique processus web |
| `/healthcheck` | GET | JSON detaille (200) | Verification metastore + cache |
| `/api/v1/health` | GET | `{"status": "OK"}` | Verification API |

**Configuration Nginx upstream health** :

```nginx
upstream superset_backend {
    server 127.0.0.1:8088;
    # Si multi-instance :
    # server superset-node1:8088;
    # server superset-node2:8088;
}

location /health {
    proxy_pass http://superset_backend/health;
    access_log off;  # Eviter de polluer les logs
}
```

**Health check systemd** :

```ini
# Dans le fichier superset-web.service
[Service]
ExecStartPost=/bin/bash -c 'for i in $(seq 1 30); do curl -sf http://localhost:8088/health && exit 0; sleep 2; done; exit 1'
```

---

## 5. Integration reseau

### 5.1 Zones reseau

```
+==================+     +===================+     +==================+     +================+
|   ZONE DMZ       |     | ZONE APPLICATIVE  |     | ZONE DONNEES     |     | ZONE ADMIN     |
|                  |     |                   |     |                  |     |                |
| - Nginx          |---->| - Superset Web    |---->| - PostgreSQL     |     | - Bastion SSH  |
|   (reverse proxy)|     | - Superset Worker |     |   (metastore)    |     | - Ansible      |
| - WAF (optionnel)|     | - Redis           |     | - Oracle DB      |     | - Prometheus   |
|                  |     | - Celery Beat     |     | - SQL Server     |     | - Vault        |
|                  |     |                   |     | - Data Lake      |     | - Backup       |
+==================+     +===================+     +==================+     +================+
       |                         |                        |                        |
   [FW-DMZ]                 [FW-APP]                 [FW-DATA]                [FW-ADMIN]
       |                         |                        |                        |
=========================== BACKBONE RESEAU INTERNE ====================================
```

**Principes de segmentation** :
- Le Nginx en DMZ est le seul point d'entree utilisateur.
- Les serveurs Superset en zone applicative n'ont **aucun acces Internet**.
- Les bases de donnees en zone donnees n'acceptent que les connexions depuis la zone applicative.
- La zone admin est accessible uniquement depuis le bastion.

### 5.2 Matrice de flux reseau

| # | Source | Destination | Port | Protocole | Direction | Usage | Chiffrement |
|---|--------|-------------|------|-----------|-----------|-------|-------------|
| NF-01 | Utilisateurs (LAN) | Nginx DMZ | 443 | HTTPS | Entrant | Acces web | TLS 1.2+ |
| NF-02 | Nginx DMZ | Superset Web | 8088 | HTTP | DMZ→APP | Reverse proxy | Optionnel (reseau interne) |
| NF-03 | Superset Web | PostgreSQL (meta) | 5432 | TCP | APP→DATA | Metastore | TLS |
| NF-04 | Superset Web/Worker | Redis | 6379 | TCP | APP→APP | Cache + broker | TLS (Redis 7 natif) |
| NF-05 | Superset Worker | Oracle DB | 1521 | TCP/SQL*Net | APP→DATA | Requetes analytiques | TLS (Oracle Native) |
| NF-06 | Superset Worker | SQL Server | 1433 | TCP/TDS | APP→DATA | Requetes reporting | TLS |
| NF-07 | Superset Worker | PostgreSQL (sources) | 5432 | TCP | APP→DATA | Requetes donnees | TLS |
| NF-08 | Superset Worker | Trino/Hive | 8080/10000 | TCP/HTTP | APP→DATA | Requetes data lake | TLS |
| NF-09 | Superset Web | LDAP/AD | 636 | LDAPS | APP→ADMIN | Authentification | TLS (implicite) |
| NF-10 | Superset Web/Worker | StatsD | 8125 | UDP | APP→ADMIN | Metriques | Non (UDP local) |
| NF-11 | Superset Web/Worker | Syslog/SIEM | 514/5044 | TCP | APP→ADMIN | Logs centralises | TLS (si Beats) |
| NF-12 | Superset Web | SMTP | 587 | TCP/SMTP | APP→ADMIN | Alertes email | STARTTLS |
| NF-13 | Bastion SSH | Superset Web/Worker | 22 | SSH | ADMIN→APP | Administration | SSH |
| NF-14 | Prometheus | Superset/StatsD exp. | 9102 | HTTP | ADMIN→APP | Scrape metriques | — |
| NF-15 | Backup server | PostgreSQL (meta) | 5432 | TCP | ADMIN→DATA | pg_dump | TLS |

### 5.3 TLS / mTLS

**Certificats requis** :

| Composant | Type certificat | Emetteur | Renouvellement |
|-----------|----------------|----------|----------------|
| Nginx (frontend) | Serveur TLS | CA interne PKI | Annuel (automatise) |
| PostgreSQL metastore | Serveur TLS | CA interne | Annuel |
| Redis 7 | Serveur TLS | CA interne | Annuel |
| Oracle / SQL Server | Serveur TLS | CA interne ou editeur | Selon politique |
| LDAP/AD | Serveur TLS | CA AD | Automatique (AD CS) |
| Superset → PostgreSQL | Client TLS (mTLS optionnel) | CA interne | Annuel |

**Configuration TLS Nginx** :

```nginx
server {
    listen 443 ssl http2;
    server_name superset.banque-interne.local;

    ssl_certificate     /etc/pki/tls/certs/superset.crt;
    ssl_certificate_key /etc/pki/tls/private/superset.key;
    ssl_ca_certificate  /etc/pki/tls/certs/ca-interne.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers on;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:10m;

    # HSTS
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;

    # Headers securite
    add_header X-Content-Type-Options nosniff always;
    add_header X-Frame-Options SAMEORIGIN always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-eval' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;" always;

    location / {
        proxy_pass http://superset_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket pour les evenements async
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

**Configuration TLS PostgreSQL** (connexion metastore) :

```python
# superset_config.py
SQLALCHEMY_DATABASE_URI = (
    'postgresql+psycopg2://superset@pghost:5432/superset'
    '?sslmode=verify-full'
    '&sslrootcert=/etc/pki/tls/certs/ca-interne.pem'
    '&sslcert=/etc/pki/tls/certs/superset-client.crt'
    '&sslkey=/etc/pki/tls/private/superset-client.key'
)
```

---

## 6. API et interoperabilite

### 6.1 API REST Superset

Superset 4.x expose une API REST complete sous `/api/v1/`.

**Endpoints principaux** :

| Endpoint | Methode | Usage |
|----------|---------|-------|
| `/api/v1/chart/` | GET, POST | Lister, creer des graphiques |
| `/api/v1/dashboard/` | GET, POST | Lister, creer des dashboards |
| `/api/v1/dataset/` | GET, POST | Gestion des datasets |
| `/api/v1/database/` | GET, POST | Gestion des connexions DB |
| `/api/v1/query/` | GET | Historique des requetes |
| `/api/v1/security/login` | POST | Obtenir un JWT token |
| `/api/v1/security/csrf_token/` | GET | Token CSRF pour mutations |
| `/api/v1/saved_query/` | GET, POST | Requetes sauvegardees |

**Authentification API** :

```bash
# Obtenir un token JWT
TOKEN=$(curl -s -X POST \
  https://superset.banque-interne.local/api/v1/security/login \
  -H "Content-Type: application/json" \
  -d '{"username":"svc-api","password":"***","provider":"ldap"}' \
  | jq -r '.access_token')

# Utiliser le token
curl -s \
  -H "Authorization: Bearer ${TOKEN}" \
  https://superset.banque-interne.local/api/v1/dashboard/ | jq .
```

**Securisation API en contexte bancaire** :
- Creer un **compte de service LDAP** dedie (`svc-superset-api`) avec role `Alpha` ou custom.
- Limiter le rate-limiting via Nginx (`limit_req_zone`).
- Desactiver les endpoints non necessaires via `FAB_API_SWAGGER_UI = False` en production.
- Logger tous les appels API (audit trail RGPD).

### 6.2 Embedding de dashboards

```python
# superset_config.py
# Activer l'embedding
FEATURE_FLAGS = {
    "EMBEDDED_SUPERSET": True,
    "EMBEDDABLE_CHARTS": True,
}

# Domaines autorises pour l'embedding (CSP)
TALISMAN_ENABLED = True
TALISMAN_CONFIG = {
    "content_security_policy": {
        "frame-ancestors": ["'self'", "https://portail.banque-interne.local"],
    },
}

# Guest token pour l'acces anonyme controle
GUEST_ROLE_NAME = "Gamma"
GUEST_TOKEN_JWT_SECRET = os.environ.get("SUPERSET_GUEST_TOKEN_SECRET")
GUEST_TOKEN_JWT_EXP = 300  # 5 minutes
```

**Workflow d'embedding** :
1. Application hote demande un `guest_token` via API (serveur-to-serveur).
2. Le token est passe au SDK JavaScript Superset cote client.
3. Le dashboard s'affiche en iframe avec les permissions du guest token.

**ALERTE RGPD** : Les guest tokens doivent avoir une duree de vie courte (5min max) et les Row Level Security (RLS) doivent etre configures pour limiter les donnees visibles selon le contexte utilisateur.

### 6.3 Export / Import programmatique

**Export CLI** :

```bash
# Export d'un dashboard complet (YAML/ZIP)
superset export-dashboards --dashboard-id 42 --output /backup/dashboards/

# Export de toutes les datasources
superset export-datasources --output /backup/datasources/
```

**Import CLI** :

```bash
# Import d'un dashboard
superset import-dashboards --path /backup/dashboards/dashboard_42.zip

# Import avec ecrasement
superset import-dashboards --path /backup/dashboards/dashboard_42.zip --overwrite
```

**Export/Import via API REST** :

```bash
# Export
curl -s -H "Authorization: Bearer ${TOKEN}" \
  "https://superset/api/v1/dashboard/export/?q=[42]" \
  -o dashboard_42.zip

# Import
curl -s -H "Authorization: Bearer ${TOKEN}" \
  -F "formData=@dashboard_42.zip" \
  -F "overwrite=true" \
  "https://superset/api/v1/dashboard/import/"
```

**Strategie de promotion (dev → recette → prod)** :
1. Exporter les dashboards/datasets depuis l'environnement source (API ou CLI).
2. Versionner les exports dans Git (depot interne).
3. Importer dans l'environnement cible via pipeline CI/CD (Ansible/Jenkins).
4. Les connexions DB sont re-mappees par nom logique (pas par URI).

---

## 7. Alertes et hypotheses

### 7.1 Alertes critiques

| # | Alerte | Severite | Detail |
|---|--------|----------|--------|
| A-01 | **Air-gapped : compilation drivers C** | HAUTE | Les packages `pymssql`, `cx_Oracle` (thick), `python-ldap` necessitent des extensions C. Une machine de build RHEL 9 identique a la cible est indispensable. Prevoir 2-3 jours de preparation des wheels. |
| A-02 | **Oracle Instant Client en air-gapped** | HAUTE | Si `cx_Oracle` mode thick est requis, le RPM Oracle Instant Client doit etre telecharge depuis oracle.com et transfere manuellement. Licence a verifier (gratuite mais redistribution restreinte). |
| A-03 | **LDAP bind password** | HAUTE | Le mot de passe du compte de service LDAP est stocke dans la configuration Superset. Un systeme de secrets management (Vault) est fortement recommande. A defaut, fichier `.env` avec permissions restrictives. |
| A-04 | **RGPD — Row Level Security** | HAUTE | Sans RLS, tout utilisateur avec acces a un dataset voit toutes les donnees. Configurer les filtres RLS par role/groupe LDAP pour limiter l'acces aux donnees personnelles (comptes clients, PII). |
| A-05 | **Redis sans authentification** | MOYENNE | Redis 7 par defaut n'a pas de mot de passe. En environnement bancaire, activer `requirepass` et TLS. Redis contient les resultats de requetes en cache (potentiellement des donnees sensibles). |
| A-06 | **TLS partout** | MOYENNE | Verifier que tous les flux de la matrice (section 5.2) sont chiffres. Le flux Nginx → Superset (NF-02) est souvent en clair sur le reseau interne : acceptable si meme machine, a chiffrer si machines separees. |
| A-07 | **Metriques StatsD en UDP** | BASSE | Le protocole UDP pour StatsD ne garantit pas la livraison des metriques. Acceptable pour le monitoring, mais ne pas l'utiliser pour l'audit. |

### 7.2 Hypotheses de travail

| # | Hypothese | Impact si invalide |
|---|-----------|-------------------|
| H-01 | Le client dispose d'une PKI interne capable de generer des certificats TLS serveur et client. | Retard : mise en place de certificats auto-signes ou achat CA externe. |
| H-02 | Un serveur LDAP/AD est disponible et accessible depuis la zone applicative (port 636). | Fallback : authentification locale Superset (non recommande en prod bancaire). |
| H-03 | Les bases de donnees sources (Oracle, SQL Server, PostgreSQL) autorisent les connexions depuis la zone applicative Superset. | Demande d'ouverture de flux firewall — delai typique 1-4 semaines en banque. |
| H-04 | Une machine de build RHEL 9 avec acces Internet est disponible pour preparer les artefacts air-gapped. | Alternative : utiliser une VM ephemere dans un environnement sandbox. |
| H-05 | Le client a une politique de retention des logs definie (typiquement 1 an). | A definir avec le RSSI avant mise en production. |
| H-06 | PostgreSQL 15+ et Redis 7+ sont deja disponibles ou peuvent etre installes dans la zone donnees/applicative. | Ajout d'une phase d'installation de ces composants au plan de deploiement. |
| H-07 | La bande passante reseau entre zone applicative et zone donnees est suffisante pour les requetes analytiques volumineuses. | Risque de lenteur des dashboards — prevoir du cache agressif et des materialized views. |
| H-08 | Le client autorise l'utilisation de Superset en version 4.x (version recente, potentiellement non validee par la DSI). | Fallback vers Superset 3.x LTS si politique de versions stricte. |

### 7.3 Risques identifies

| Risque | Probabilite | Impact | Mitigation |
|--------|-------------|--------|------------|
| Incompatibilite driver / version DB source | Moyenne | Haut | Tester chaque connexion en recette avec les versions exactes de production |
| Performance degradee sur requetes Oracle volumineuses | Haute | Moyen | Activer le cache async (Celery), creer des vues materialisees cote Oracle |
| Expiration certificats TLS non surveillee | Moyenne | Haut | Alerting Prometheus sur expiration < 30 jours |
| Changement de schema LDAP non repercute | Basse | Haut | Documenter les DN et filtres, tester apres chaque migration AD |

---

> **Document produit par** : samourai-integration-architect
> **Version** : 1.0-draft
> **Prochaine etape** : Validation par l'architecte securite et l'equipe reseau du client, puis passage en statut `validated`.
