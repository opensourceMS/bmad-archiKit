---
title: "Architecture Securite — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-security-architect"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Architecture Securite — Apache Superset sur RHEL 9

> **Classification** : Confidentiel — Usage interne restreint
> **Environnement** : Air-gapped / Reseau ferme — Secteur bancaire
> **Norme de reference** : CIS Benchmark RHEL 9, ANSSI PA-022, OWASP ASVS 4.0, PCI-DSS v4.0, DORA

---

## 1. Analyse des menaces

### 1.1 Surface d'attaque

| Composant | Port/Protocole | Exposition | Niveau de risque |
|---|---|---|---|
| Nginx (reverse proxy) | 443/TCP (TLS) | Zone DMZ interne | **Eleve** — point d'entree unique |
| Superset (Gunicorn) | 8088/TCP | Localhost ou VLAN applicatif | Moyen |
| PostgreSQL 15 | 5432/TCP | VLAN donnees uniquement | Moyen |
| Redis 7 | 6379/TCP | Localhost uniquement | Faible (si bien configure) |
| Celery workers | N/A (consommateurs) | Aucune ecoute reseau | Faible |
| LDAP/AD (externe) | 636/TCP (LDAPS) | Flux sortant vers annuaire | Moyen |
| SSH administration | 22/TCP | Bastion uniquement | Moyen |

**Perimetre air-gapped** : Aucun flux Internet entrant ou sortant. Les mises a jour s'effectuent via un miroir RPM interne valide par signature GPG. Les paquets Python sont servis par un depot PyPI prive (devpi/Nexus) alimente par transfert physique ou diode reseau.

### 1.2 Vecteurs d'attaque identifies

| ID | Vecteur | Probabilite | Impact | Risque residuel |
|---|---|---|---|---|
| VA-01 | Injection SQL via requetes SQL Lab | Elevee | Critique | Critique |
| VA-02 | XSS stocke via titres de dashboards/charts | Moyenne | Eleve | Eleve |
| VA-03 | CSRF sur actions administratives | Moyenne | Eleve | Moyen (mitigation CSRF token) |
| VA-04 | Escalade de privileges via RBAC mal configure | Moyenne | Critique | Eleve |
| VA-05 | Exfiltration de donnees via export CSV/PDF | Moyenne | Critique | Eleve |
| VA-06 | Compromission SECRET_KEY Superset | Faible | Critique | Critique (sessions forgees) |
| VA-07 | Attaque par force brute sur comptes locaux | Moyenne | Eleve | Moyen (rate limiting) |
| VA-08 | Lateral movement via Redis non authentifie | Faible | Eleve | Faible (localhost + AUTH) |
| VA-09 | Supply chain attack via dependances Python | Faible (air-gapped) | Critique | Moyen |
| VA-10 | Acces non autorise aux metadonnees PostgreSQL | Faible | Eleve | Faible |
| VA-11 | Man-in-the-middle sur flux LDAP | Faible | Critique | Faible (LDAPS obligatoire) |
| VA-12 | Denial of Service via requetes SQL couteuses | Moyenne | Moyen | Moyen |

### 1.3 Classification des donnees manipulees

| Type de donnee | Classification | Sensibilite | Reglementation |
|---|---|---|---|
| Donnees clients bancaires (nom, compte, solde) | **Confidentiel** | Tres elevee | RGPD Art. 5/6, Secret bancaire |
| Donnees de transactions financieres | **Confidentiel** | Tres elevee | PCI-DSS (si cartes), RGPD |
| Donnees d'authentification (hash, tokens) | **Secret** | Critique | RGPD Art. 32 |
| Metadonnees Superset (dashboards, requetes) | **Interne** | Moyenne | Politique interne |
| Logs d'audit et d'acces | **Interne** | Elevee | RGPD Art. 30, DORA Art. 12 |
| Donnees agregees/anonymisees | **Public interne** | Faible | N/A |

---

## 2. Conformite reglementaire

### 2.1 RGPD

#### Principes applicables (Art. 5)

- **Minimisation des donnees** : Superset doit acceder aux donnees via des vues SQL pre-filtrees, jamais directement aux tables brutes contenant des donnees personnelles. Creer des vues materialisees anonymisees dans PostgreSQL.
- **Limitation de la finalite** : Chaque source de donnees (database connection) dans Superset doit etre documentee avec sa finalite dans le registre des traitements.
- **Limitation de conservation** : Implementer une politique de purge automatisee des logs Superset (`superset_log`) via un cron job :

```sql
-- Purge des logs de plus de 12 mois
DELETE FROM logs WHERE dttm < NOW() - INTERVAL '12 months';
-- Purge des requetes SQL Lab de plus de 6 mois
DELETE FROM query WHERE changed_on < NOW() - INTERVAL '6 months';
```

#### Droit a l'oubli (Art. 17)

- Superset ne stocke pas de donnees personnelles des clients bancaires en tant que telles, mais les **requetes enregistrees** (Saved Queries) et les **resultats caches** peuvent contenir des identifiants personnels.
- Procedure : purge des caches Redis (`FLUSHDB` cible ou suppression par pattern), suppression des requetes enregistrees, invalidation des resultats caches dans la table `cache_keys`.

#### Analyse d'Impact (AIPD)

Une AIPD est **obligatoire** car :
- Traitement a grande echelle de donnees financieres (Art. 35.3.b)
- Croisement de jeux de donnees potentiel via SQL Lab
- Profilage possible via dashboards analytiques

Elements cles de l'AIPD :
1. **Necessite et proportionnalite** : documenter pourquoi Superset et non un outil plus restreint
2. **Risques pour les personnes** : re-identification via croisement, fuite de donnees par export
3. **Mesures** : RLS, anonymisation, audit trail, chiffrement

#### Registre des traitements (Art. 30)

Chaque connexion de base de donnees dans Superset doit etre enregistree :

| Champ | Contenu |
|---|---|
| Nom du traitement | Analyse BI — [nom du dataset] |
| Responsable | DPO / Responsable BI |
| Finalite | Reporting reglementaire / Pilotage commercial |
| Categories de donnees | Transactions, soldes, identifiants clients (pseudonymises) |
| Destinataires | Equipe BI, Direction financiere |
| Transferts hors UE | **Aucun** (air-gapped) |
| Duree de conservation | Conforme a la politique de retention |
| Mesures de securite | Chiffrement, RLS, audit, acces RBAC |

### 2.2 PCI-DSS

Si Superset accede a des donnees de cartes de paiement (PAN, date d'expiration), les exigences PCI-DSS v4.0 suivantes s'appliquent :

| Exigence PCI-DSS | Mesure dans l'architecture |
|---|---|
| **Req. 2** — Supprimer les parametres par defaut | Changer `SECRET_KEY`, desactiver comptes par defaut, supprimer les exemples (`superset load-examples` interdit) |
| **Req. 3** — Proteger les donnees stockees | Les PAN ne doivent **jamais** etre visibles dans Superset. Utiliser des vues avec masquage (`LEFT(pan, 4) \|\| '****'`) |
| **Req. 4** — Chiffrer les transmissions | TLS 1.2+ sur tous les flux (Nginx, PostgreSQL, Redis, LDAPS) |
| **Req. 7** — Restreindre l'acces | RBAC + Row-Level Security + connexions DB en lecture seule |
| **Req. 8** — Identifier les utilisateurs | Authentification LDAP/SSO, pas de comptes partages, MFA si possible |
| **Req. 10** — Journaliser et surveiller | Logs Superset + audit PostgreSQL (`pgaudit`) + journald centralise |
| **Req. 11** — Tester la securite | Scan de vulnerabilites trimestriel, revue de configuration |

> **ALERTE** : Si des PAN complets transitent par Superset, l'outil entre dans le perimetre PCI-DSS. **Recommandation forte** : Ne jamais exposer les PAN — utiliser exclusivement des vues masquees.

### 2.3 DORA (Digital Operational Resilience Act)

Applicable aux entites financieres de l'UE depuis janvier 2025 :

| Article DORA | Application |
|---|---|
| **Art. 5-6** — Cadre de gestion des risques TIC | Superset integre dans le registre des actifs TIC, risques documentes |
| **Art. 9** — Protection et prevention | Hardening RHEL 9, segmentation reseau, chiffrement |
| **Art. 10** — Detection | Centralisation des logs, alerting sur anomalies (connexions echouees, requetes anormales) |
| **Art. 11** — Reponse et retablissement | PRA/PCA avec RTO < 4h, RPO < 1h pour Superset |
| **Art. 12** — Politiques de sauvegarde | Backup PostgreSQL quotidien, test de restauration mensuel |
| **Art. 13** — Communication | Procedure d'escalade en cas d'incident de securite sur Superset |
| **Art. 28** — Risque lie aux tiers TIC | Apache Superset = open source, pas de dependance a un prestataire cloud. Surveillance des CVE. |

---

## 3. Securite applicative

### 3.1 Authentification et autorisation

#### Architecture d'authentification

```
Utilisateur --> Nginx (TLS 1.3) --> Superset (Flask-AppBuilder)
                                         |
                                         +--> AUTH_LDAP (LDAPS:636) --> Active Directory
                                         |
                                         +--> Session cookie (HttpOnly, Secure, SameSite=Strict)
                                         |
                                         +--> Redis (stockage sessions)
```

#### Configuration LDAP (`superset_config.py`)

```python
from flask_appbuilder.security.manager import AUTH_LDAP

AUTH_TYPE = AUTH_LDAP

AUTH_LDAP_SERVER = "ldaps://ldap.banque-interne.local:636"
AUTH_LDAP_USE_TLS = False  # Car LDAPS (port 636), pas STARTTLS
AUTH_LDAP_BIND_USER = "CN=svc-superset,OU=ServiceAccounts,DC=banque,DC=local"
AUTH_LDAP_BIND_PASSWORD = ""  # Charge depuis variable d'environnement ou vault
AUTH_LDAP_SEARCH = "OU=Utilisateurs,DC=banque,DC=local"
AUTH_LDAP_SEARCH_FILTER = "(sAMAccountName={0})"
AUTH_LDAP_UID_FIELD = "sAMAccountName"
AUTH_LDAP_FIRSTNAME_FIELD = "givenName"
AUTH_LDAP_LASTNAME_FIELD = "sn"
AUTH_LDAP_EMAIL_FIELD = "mail"

# Mapping groupes LDAP -> roles Superset
AUTH_ROLES_MAPPING = {
    "CN=GRP-Superset-Admin,OU=Groupes,DC=banque,DC=local": ["Admin"],
    "CN=GRP-Superset-Analyst,OU=Groupes,DC=banque,DC=local": ["Alpha"],
    "CN=GRP-Superset-Viewer,OU=Groupes,DC=banque,DC=local": ["Gamma"],
}
AUTH_ROLES_SYNC_AT_LOGIN = True

# Desactiver l'enregistrement autonome
AUTH_USER_REGISTRATION = False
# Interdire la connexion locale (fallback)
AUTH_LDAP_ALLOW_SELF_SIGNED = False
```

#### Alternative SSO (SAML/OIDC)

Pour une integration SSO avec un IdP interne (Keycloak, ADFS) :

```python
from flask_appbuilder.security.manager import AUTH_OAUTH

AUTH_TYPE = AUTH_OAUTH
OAUTH_PROVIDERS = [
    {
        "name": "keycloak",
        "icon": "fa-key",
        "token_key": "access_token",
        "remote_app": {
            "client_id": "superset",
            "client_secret": "",  # Depuis vault
            "server_metadata_url": "https://keycloak.banque.local/realms/finance/.well-known/openid-configuration",
            "api_base_url": "https://keycloak.banque.local/realms/finance/protocol/openid-connect/",
            "client_kwargs": {"scope": "openid profile email groups"},
        },
    }
]
```

#### RBAC Superset

| Role Superset | Permissions | Population |
|---|---|---|
| **Admin** | Toutes permissions | Equipe IT securite (2-3 personnes) |
| **Alpha** | Creer/modifier dashboards, SQL Lab, acces donnees | Analystes BI seniors |
| **Gamma** | Consultation dashboards autorises uniquement | Managers, direction |
| **sql_lab** | Acces SQL Lab (a combiner avec un role de base) | Analystes habilites |
| **Public** | **Desactive** — aucun acces anonyme | N/A |
| Roles custom | Permissions granulaires par dataset/dashboard | Equipes metier specifiques |

> **Imperatif** : `PUBLIC_ROLE_LIKE = ""` et `PUBLIC_ROLE_LIKE_GAMMA = False` pour interdire tout acces anonyme.

#### Row-Level Security (RLS)

Configuration dans Superset pour restreindre les lignes visibles par utilisateur/role :

```
Dataset: transactions
Role: equipe_agence_paris
Clause: agence_id = 'PARIS_001'
```

Cela injecte automatiquement un `WHERE agence_id = 'PARIS_001'` dans chaque requete sur ce dataset pour les utilisateurs du role `equipe_agence_paris`.

### 3.2 Gestion des secrets

#### SECRET_KEY Superset

La `SECRET_KEY` est **l'element le plus critique** de la configuration. Elle signe les cookies de session et chiffre les mots de passe des connexions DB stockees dans les metadonnees.

```python
# superset_config.py
import os

SECRET_KEY = os.environ.get("SUPERSET_SECRET_KEY")
# Generer avec : openssl rand -base64 42
```

**Regles** :
- Longueur minimale : 32 octets (42 en base64)
- Stockage : variable d'environnement injectee par systemd (`EnvironmentFile=/etc/superset/env`) avec permissions `0600 root:superset`
- **Ne jamais** committer dans un depot de code
- Rotation : annuelle, necessite la re-creation des sessions et le re-chiffrement des credentials DB (`superset re-encrypt-secrets`)

#### Credentials des bases de donnees

```python
# Chiffrement des connexions DB dans les metadonnees
SQLALCHEMY_DATABASE_URI = os.environ.get("SUPERSET_META_DB_URI")
# Format: postgresql+psycopg2://superset_user:PASSWORD@localhost:5432/superset_meta

# Activer le chiffrement des mots de passe DB stockes
ADDITIONAL_SECRET_KEY = os.environ.get("SUPERSET_ADDITIONAL_SECRET_KEY")
```

Fichier d'environnement systemd :

```ini
# /etc/superset/env — chmod 0600, owner root:superset
SUPERSET_SECRET_KEY=<valeur_generee>
SUPERSET_META_DB_URI=postgresql+psycopg2://superset:MOTDEPASSE_FORT@127.0.0.1:5432/superset
SUPERSET_ADDITIONAL_SECRET_KEY=<autre_valeur>
REDIS_URL=redis://:REDIS_PASSWORD@127.0.0.1:6379/0
```

#### Tokens API

```python
# Desactiver l'API publique si non utilisee
FAB_API_SWAGGER_UI = False
WTF_CSRF_ENABLED = True

# Duree de vie des tokens JWT (si API activee)
JWT_ACCESS_TOKEN_EXPIRES = 300  # 5 minutes
JWT_REFRESH_TOKEN_EXPIRES = 3600  # 1 heure
```

### 3.3 Protection CSRF/XSS/injection SQL

#### CSRF

```python
# superset_config.py
WTF_CSRF_ENABLED = True
WTF_CSRF_EXEMPT_LIST = []  # Aucune exemption
WTF_CSRF_TIME_LIMIT = 3600  # 1 heure
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Strict"
```

#### XSS

```python
# Content Security Policy
TALISMAN_ENABLED = True
TALISMAN_CONFIG = {
    "content_security_policy": {
        "default-src": ["'self'"],
        "script-src": ["'self'", "'unsafe-eval'"],  # Requis par Superset
        "style-src": ["'self'", "'unsafe-inline'"],  # Requis par Superset
        "img-src": ["'self'", "data:"],
        "connect-src": ["'self'"],
        "font-src": ["'self'"],
        "object-src": ["'none'"],
        "frame-ancestors": ["'none'"],
    },
    "force_https": True,
    "session_cookie_secure": True,
    "strict_transport_security": True,
    "strict_transport_security_max_age": 31536000,
}
```

Headers Nginx complementaires :

```nginx
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
```

#### Injection SQL (SQL Lab)

SQL Lab est le vecteur d'injection le plus critique. Mesures :

```python
# Restreindre SQL Lab
PREVENT_UNSAFE_DB_CONNECTIONS = True
SQL_MAX_ROW = 10000
SQLLAB_TIMEOUT = 300  # secondes
SQLLAB_DEFAULT_DBID = None

# Liste blanche des fonctions SQL autorisees (si supportee)
# Bloquer : COPY, pg_read_file, pg_ls_dir, lo_import, dblink
SQLLAB_VALIDATION_RULES = {
    "deny_patterns": [
        r"(?i)\b(COPY|pg_read_file|pg_ls_dir|lo_import|lo_export|dblink)\b",
        r"(?i)\b(CREATE|DROP|ALTER|TRUNCATE|DELETE|UPDATE|INSERT|GRANT|REVOKE)\b",
        r"(?i)\b(INTO\s+OUTFILE|LOAD_FILE)\b",
    ]
}
```

**Mesure cle** : Les connexions DB Superset vers les bases de donnees metier doivent utiliser un **utilisateur PostgreSQL en lecture seule** :

```sql
CREATE ROLE superset_readonly WITH LOGIN PASSWORD 'motdepasse_fort';
GRANT CONNECT ON DATABASE banque_prod TO superset_readonly;
GRANT USAGE ON SCHEMA public TO superset_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO superset_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO superset_readonly;
-- Aucun droit d'ecriture, aucun droit DDL
```

### 3.4 Audit trail

#### Logs applicatifs Superset

```python
# superset_config.py
LOG_FORMAT = "%(asctime)s:%(levelname)s:%(name)s:%(message)s"
LOG_LEVEL = "INFO"
ENABLE_PROXY_FIX = True  # Pour logger les vraies IP via X-Forwarded-For

# Activer le log des actions utilisateurs
FAB_LOG_LEVEL = "INFO"
```

Superset logue automatiquement dans la table `logs` :
- Connexions/deconnexions
- Execution de requetes SQL Lab
- Acces aux dashboards et charts
- Modifications de configuration

#### Centralisation

```bash
# rsyslog ou journald vers SIEM interne
# /etc/rsyslog.d/superset.conf
if $programname == 'superset' then /var/log/superset/superset.log
& stop

# Rotation des logs
# /etc/logrotate.d/superset
/var/log/superset/*.log {
    daily
    rotate 365
    compress
    delaycompress
    missingok
    notifempty
    create 0640 superset superset
}
```

#### Audit PostgreSQL (pgaudit)

```sql
-- postgresql.conf
shared_preload_libraries = 'pgaudit'
pgaudit.log = 'ddl, role, write'
pgaudit.log_catalog = off
pgaudit.log_parameter = on
pgaudit.log_statement_once = on

-- Pour la base Superset metadata
ALTER DATABASE superset SET pgaudit.log = 'all';
```

---

## 4. Securite infrastructure

### 4.1 Hardening RHEL 9

#### Profil SCAP (Security Content Automation Protocol)

```bash
# Installer le guide de securite SCAP
dnf install -y scap-security-guide

# Profils disponibles pour RHEL 9
oscap info /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml

# Appliquer le profil CIS Level 1 Server
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --remediate \
  --results /var/log/oscap/cis-results.xml \
  --report /var/log/oscap/cis-report.html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml

# Pour le secteur financier, considerer le profil ANSSI-BP-028 (enhanced)
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_anssi_bp28_enhanced \
  --remediate \
  --results /var/log/oscap/anssi-results.xml \
  --report /var/log/oscap/anssi-report.html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
```

#### SELinux

```bash
# Verifier le mode enforcing
getenforce  # Doit retourner "Enforcing"
sestatus    # Verification detaillee

# Si Superset necessite des politiques custom :
# Generer une politique a partir des AVC denials
audit2allow -a -M superset_custom
semodule -i superset_custom.pp

# Contextes SELinux pour les fichiers Superset
semanage fcontext -a -t httpd_sys_content_t "/opt/superset(/.*)?"
semanage fcontext -a -t httpd_log_t "/var/log/superset(/.*)?"
restorecon -Rv /opt/superset /var/log/superset

# Autoriser Nginx a se connecter au reseau (proxy vers Gunicorn)
setsebool -P httpd_can_network_connect 1
```

#### Mesures complementaires CIS

```bash
# Desactiver les services inutiles
systemctl disable --now rpcbind avahi-daemon cups bluetooth

# Restreindre les permissions cron
chmod 600 /etc/crontab
chmod 700 /etc/cron.d /etc/cron.daily /etc/cron.hourly

# Configurer les bannieres
cat > /etc/issue.net << 'EOF'
Systeme de la Banque [NOM]. Acces restreint aux personnes autorisees.
Toute activite est journalisee et surveillee.
EOF

# Durcir SSH
cat >> /etc/ssh/sshd_config.d/hardening.conf << 'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
AllowGroups sshusers
X11Forwarding no
AllowTcpForwarding no
EOF
systemctl reload sshd

# Configurer auditd
cat >> /etc/audit/rules.d/superset.rules << 'EOF'
-w /etc/superset/ -p wa -k superset_config
-w /opt/superset/ -p wa -k superset_app
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_commands
EOF
augenrules --load
```

### 4.2 Gestion des certificats

#### PKI interne

```
Racine CA (offline, HSM)
    |
    +-- CA intermediaire Operations
            |
            +-- Certificat Nginx (superset.banque.local)
            +-- Certificat PostgreSQL (pg.banque.local)
            +-- Certificat Redis (redis.banque.local)
            +-- Certificat LDAPS (ldap.banque.local)
```

#### Configuration TLS 1.3 Nginx

```nginx
# /etc/nginx/conf.d/superset-ssl.conf
server {
    listen 443 ssl http2;
    server_name superset.banque.local;

    ssl_certificate /etc/pki/tls/certs/superset.banque.local.pem;
    ssl_certificate_key /etc/pki/tls/private/superset.banque.local.key;
    ssl_trusted_certificate /etc/pki/tls/certs/ca-chain.pem;

    ssl_protocols TLSv1.3 TLSv1.2;
    ssl_ciphers 'TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers on;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:10m;
    ssl_session_tickets off;

    # OCSP Stapling (si PKI le supporte)
    ssl_stapling on;
    ssl_stapling_verify on;

    # HSTS
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;

    location / {
        proxy_pass http://127.0.0.1:8088;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Rate limiting
        limit_req zone=superset_zone burst=20 nodelay;
    }
}

# Rate limiting zone
limit_req_zone $binary_remote_addr zone=superset_zone:10m rate=10r/s;

# Redirection HTTP -> HTTPS
server {
    listen 80;
    server_name superset.banque.local;
    return 301 https://$host$request_uri;
}
```

#### Rotation des certificats

- **Frequence** : 12 mois maximum (recommandation : 90 jours avec automatisation)
- **Procedure** :
  1. Generation CSR sur le serveur
  2. Signature par la CA intermediaire
  3. Deploiement via Ansible (playbook `tls-rotate.yml`)
  4. Rechargement Nginx (`nginx -s reload`), PostgreSQL (`pg_ctl reload`), Redis (`redis-cli CONFIG SET`)
  5. Verification : `openssl s_client -connect superset.banque.local:443 -brief`
- **Alerte** : Configurer un monitoring Nagios/Zabbix sur l'expiration des certificats (seuil : 30 jours)

### 4.3 Firewall et segmentation reseau

#### Architecture reseau

```
[Poste utilisateur] --(VLAN_USERS)-- [Firewall] --(VLAN_DMZ)-- [Nginx]
                                                                   |
                                                             (localhost)
                                                                   |
                                                              [Superset/Gunicorn]
                                                                   |
                                                             (VLAN_APP)
                                                              /        \
                                                    [Redis]     [Celery Workers]
                                                                   |
                                                             (VLAN_DATA)
                                                                   |
                                                            [PostgreSQL]
                                                                   |
                                                             (VLAN_LDAP)
                                                                   |
                                                          [Active Directory]
```

#### Configuration firewalld

```bash
# Zone par defaut : drop (tout rejete)
firewall-cmd --set-default-zone=drop

# Zone publique (Nginx uniquement)
firewall-cmd --permanent --zone=public --add-port=443/tcp
firewall-cmd --permanent --zone=public --add-port=80/tcp  # Redirection uniquement

# Zone trusted pour l'admin (bastion SSH)
firewall-cmd --permanent --new-zone=admin
firewall-cmd --permanent --zone=admin --add-source=10.10.0.0/24  # VLAN bastion
firewall-cmd --permanent --zone=admin --add-port=22/tcp

# Bloquer tout le reste
firewall-cmd --permanent --zone=drop --set-target=DROP

firewall-cmd --reload
firewall-cmd --list-all-zones
```

#### Regles nftables complementaires

```nft
# /etc/nftables/superset.nft
table inet superset_filter {
    chain input {
        type filter hook input priority 0; policy drop;

        # Loopback
        iif lo accept

        # Connexions etablies
        ct state established,related accept

        # SSH depuis bastion uniquement
        ip saddr 10.10.0.0/24 tcp dport 22 accept

        # HTTPS
        tcp dport 443 accept

        # PostgreSQL depuis VLAN app uniquement
        ip saddr 10.20.0.0/24 tcp dport 5432 accept

        # Drop et log le reste
        log prefix "[nftables-drop] " drop
    }

    chain output {
        type filter hook output priority 0; policy accept;

        # Autoriser LDAPS sortant
        tcp dport 636 accept

        # Autoriser DNS interne
        udp dport 53 accept
        tcp dport 53 accept

        # Bloquer tout acces Internet (air-gapped)
        # Les routes ne devraient pas exister, mais defense en profondeur
        ip daddr != { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 } drop
    }
}
```

### 4.4 Securite Redis

```bash
# /etc/redis/redis.conf

# Ecoute localhost uniquement
bind 127.0.0.1 -::1

# Port par defaut (pas d'exposition)
port 6379
protected-mode yes

# Authentification
requirepass "MOTDEPASSE_REDIS_TRES_FORT_64CHARS"

# TLS (si Redis et Superset sur des serveurs separes)
# tls-port 6380
# tls-cert-file /etc/pki/tls/certs/redis.pem
# tls-key-file /etc/pki/tls/private/redis.key
# tls-ca-cert-file /etc/pki/tls/certs/ca-chain.pem
# tls-auth-clients optional

# Desactiver les commandes dangereuses
rename-command FLUSHDB "SUPERSET_FLUSHDB_RESTRICTED"
rename-command FLUSHALL ""
rename-command CONFIG "SUPERSET_CONFIG_RESTRICTED"
rename-command DEBUG ""
rename-command KEYS "SUPERSET_KEYS_RESTRICTED"
rename-command EVAL ""
rename-command SCRIPT ""

# Limiter la memoire
maxmemory 2gb
maxmemory-policy allkeys-lru

# Desactiver la persistance si Redis est utilise uniquement comme cache
save ""
appendonly no

# Logging
loglevel notice
logfile /var/log/redis/redis.log
```

### 4.5 Securite PostgreSQL

#### pg_hba.conf

```
# /var/lib/pgsql/15/data/pg_hba.conf

# TYPE  DATABASE        USER            ADDRESS                 METHOD

# Connexion locale pour l'admin PostgreSQL uniquement
local   all             postgres                                peer

# Superset metadata DB — connexion locale chiffree
hostssl superset        superset_app    127.0.0.1/32            scram-sha-256
hostssl superset        superset_app    ::1/128                 scram-sha-256

# Bases metier en lecture seule — depuis VLAN app
hostssl banque_prod     superset_readonly 10.20.0.0/24          scram-sha-256

# Replication (si HA)
hostssl replication     repl_user       10.20.0.10/32           scram-sha-256

# Tout le reste refuse
hostssl all             all             0.0.0.0/0               reject
host    all             all             0.0.0.0/0               reject
```

#### postgresql.conf (securite)

```ini
# Chiffrement
ssl = on
ssl_cert_file = '/etc/pki/tls/certs/pg.banque.local.pem'
ssl_key_file = '/etc/pki/tls/private/pg.banque.local.key'
ssl_ca_file = '/etc/pki/tls/certs/ca-chain.pem'
ssl_min_protocol_version = 'TLSv1.2'
ssl_ciphers = 'HIGH:!aNULL:!MD5:!3DES:!DES:!RC4'

# Authentification
password_encryption = 'scram-sha-256'

# Logging securite
log_connections = on
log_disconnections = on
log_statement = 'ddl'
log_line_prefix = '%m [%p] %u@%d '
log_min_duration_statement = 1000  # Log requetes > 1s

# Limites
max_connections = 100
statement_timeout = '300s'  # Kill requetes > 5 min
```

#### Roles et privileges

```sql
-- Role applicatif Superset (metadata)
CREATE ROLE superset_app WITH LOGIN PASSWORD 'MOTDEPASSE_FORT' CONNECTION LIMIT 20;
GRANT ALL ON DATABASE superset TO superset_app;

-- Role lecture seule pour les donnees metier
CREATE ROLE superset_readonly WITH LOGIN PASSWORD 'AUTRE_MOTDEPASSE' CONNECTION LIMIT 50;
GRANT CONNECT ON DATABASE banque_prod TO superset_readonly;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO superset_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO superset_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO superset_readonly;

-- Aucun droit CREATE, INSERT, UPDATE, DELETE, TRUNCATE
-- Aucun droit sur pg_catalog ou information_schema sensibles
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM superset_readonly;
```

#### Chiffrement au repos

```bash
# Option 1 : LUKS sur la partition PostgreSQL
cryptsetup luksFormat /dev/sdb1
cryptsetup luksOpen /dev/sdb1 pg_data_crypt
mkfs.xfs /dev/mapper/pg_data_crypt
mount /dev/mapper/pg_data_crypt /var/lib/pgsql/15/data

# Option 2 : pgcrypto pour colonnes sensibles specifiques
# CREATE EXTENSION pgcrypto;
# SELECT pgp_sym_encrypt(data, 'cle_chiffrement');
```

---

## 5. Securite des donnees

### 5.1 Chiffrement en transit

| Flux | Protocole | Version minimum | Verification |
|---|---|---|---|
| Utilisateur -> Nginx | HTTPS | TLS 1.3 (fallback 1.2) | `openssl s_client -connect superset.banque.local:443` |
| Nginx -> Gunicorn | HTTP | N/A (localhost 127.0.0.1) | Acceptable car meme machine |
| Superset -> PostgreSQL | PostgreSQL SSL | TLS 1.2 | `sslmode=verify-full` dans URI |
| Superset -> Redis | Redis AUTH | N/A (localhost) | Acceptable car meme machine |
| Superset -> LDAP | LDAPS | TLS 1.2 | Port 636, certificat verifie |
| Celery -> Redis | Redis AUTH | N/A (localhost) | Acceptable car meme machine |
| Replication PG | PostgreSQL SSL | TLS 1.2 | `sslmode=verify-ca` |

> **Si les composants sont repartis sur plusieurs serveurs**, tous les flux doivent etre chiffres TLS, y compris Redis (TLS natif Redis 6+).

### 5.2 Chiffrement au repos

| Composant | Methode | Cle |
|---|---|---|
| Partition OS RHEL 9 | LUKS2 (aes-xts-plain64, 512 bits) | TPM 2.0 ou passphrase au boot |
| Partition PostgreSQL | LUKS2 | Identique ou cle separee |
| Sauvegardes PostgreSQL | GPG (chiffrement asymetrique) | Cle GPG dediee, partie privee en coffre |
| Exports Superset (CSV) | N/A — **risque** | Voir recommandation 5.3 |

> **ALERTE** : Les exports CSV/Excel depuis Superset ne sont pas chiffres. Desactiver l'export pour les roles non habilites :

```python
# Desactiver les exports pour le role Gamma
# Via les permissions FAB : retirer "can_export" sur les datasets sensibles
```

### 5.3 Anonymisation/pseudonymisation

Strategies a implementer dans les vues SQL :

```sql
-- Vue anonymisee pour Superset
CREATE VIEW v_clients_anonymise AS
SELECT
    md5(client_id::text) AS client_pseudo_id,  -- Pseudonymisation
    LEFT(nom, 1) || '***' AS nom_masque,       -- Masquage partiel
    CASE
        WHEN age BETWEEN 18 AND 25 THEN '18-25'
        WHEN age BETWEEN 26 AND 35 THEN '26-35'
        WHEN age BETWEEN 36 AND 50 THEN '36-50'
        ELSE '50+'
    END AS tranche_age,                        -- Generalisation
    region,                                    -- Donnee non identifiante
    type_compte,
    ROUND(solde / 1000) * 1000 AS solde_arrondi -- Arrondi (k-anonymat)
FROM clients;

GRANT SELECT ON v_clients_anonymise TO superset_readonly;
-- Ne PAS donner acces a la table clients directement
```

### 5.4 Row-Level Security dans Superset

Configuration matricielle :

| Dataset | Role Superset | Clause RLS | Justification |
|---|---|---|---|
| transactions | equipe_agence_paris | `agence_id = 'PAR01'` | Restriction geographique |
| transactions | equipe_agence_lyon | `agence_id = 'LYO01'` | Restriction geographique |
| clients_anonymise | analyste_risque | `type_compte = 'PROFESSIONNEL'` | Perimetre metier |
| tous_datasets | auditeur_interne | *(aucune restriction)* | Acces audit complet |

Configuration dans `superset_config.py` :

```python
# Activer RLS
FEATURE_FLAGS = {
    "ROW_LEVEL_SECURITY": True,
    "DASHBOARD_RBAC": True,
}
```

---

## 6. Gestion des vulnerabilites

### 6.1 Politique de patch management

#### Contraintes air-gapped

```
Internet          |  Zone transfert    |  Reseau interne (air-gapped)
                  |  (diode/SAS)       |
[RHEL repos] ---> | [Miroir RPM]  ---> | [Satellite/Pulp] --> [Serveurs RHEL]
[PyPI]       ---> | [Nexus/devpi] ---> | [PyPI interne]   --> [venv Superset]
[CVE feeds]  ---> | [Fichiers OVAL]--> | [OpenSCAP]       --> [Rapports]
```

#### Procedure de mise a jour

1. **Veille** (J+0) : Abonnement aux listes de securite RHEL, Apache Superset, PostgreSQL
2. **Qualification** (J+1 a J+5) : Test des patchs sur environnement de pre-production air-gapped
3. **Transfert** (J+5) : Import des RPM/paquets via support physique ou diode
4. **Deploiement** (J+5 a J+10) : Application via Ansible, fenetre de maintenance planifiee
5. **Verification** (J+10) : Scan SCAP post-patch, tests de non-regression

```bash
# Scan de vulnerabilites RHEL
oscap oval eval \
  --results /var/log/oscap/vuln-results.xml \
  --report /var/log/oscap/vuln-report.html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-oval.xml

# Verification des paquets installes vs. errata
dnf updateinfo list security
```

**SLA Patchs** :
- Critique (CVSS >= 9.0) : 48h
- Eleve (CVSS 7.0-8.9) : 7 jours
- Moyen (CVSS 4.0-6.9) : 30 jours
- Faible (CVSS < 4.0) : Prochain cycle trimestriel

### 6.2 Veille CVE Superset et dependances Python

```bash
# Scanner les dependances Python
pip install pip-audit  # Pre-installe dans l'environnement

# Audit des vulnerabilites connues
pip-audit --require-hashes -r /opt/superset/requirements.txt \
  --desc \
  --output /var/log/superset/pip-audit-report.json \
  --format json

# Alternative avec safety (si disponible)
safety check -r /opt/superset/requirements.txt --json > /var/log/superset/safety-report.json
```

**CVE notables Superset historiques a surveiller** :
- CVE-2023-27524 : SECRET_KEY par defaut (critique)
- CVE-2023-36388 : Contournement de permissions SQL Lab
- CVE-2023-37941 : Deserialisation non securisee (pickle)
- CVE-2024-24779 : Bypass d'autorisation sur les datasets

> **Action** : Verifier que chaque CVE connue est patchee dans la version deployee.

### 6.3 Hardening Python/pip

```bash
# Environnement virtuel dedie (jamais le Python systeme)
python3.9 -m venv /opt/superset/venv
source /opt/superset/venv/bin/activate

# Installer depuis un index prive avec verification de hash
pip install --require-hashes \
  --index-url https://pypi-interne.banque.local/simple/ \
  --trusted-host pypi-interne.banque.local \
  -r requirements-locked.txt

# Verifier les signatures/hash des paquets
pip install --no-deps --verify apache-superset==4.x.x

# Geler les versions
pip freeze > /opt/superset/requirements-frozen.txt

# Permissions restrictives
chown -R superset:superset /opt/superset/venv
chmod -R 750 /opt/superset/venv
chmod 500 /opt/superset/venv/bin/*
```

---

## 7. Plan de reprise et continuite

### 7.1 Sauvegarde et restauration

#### Strategie de sauvegarde

| Element | Methode | Frequence | Retention | Stockage |
|---|---|---|---|---|
| PostgreSQL metadonnees | `pg_dump` compresse + chiffre GPG | Quotidien 02h00 | 30 jours | NAS interne (VLAN backup) |
| PostgreSQL WAL | Archivage continu (`archive_mode = on`) | Continu | 7 jours | NAS interne |
| Configuration Superset | `tar` de `/etc/superset` + `/opt/superset/superset_config.py` | Hebdomadaire | 90 jours | NAS interne |
| Redis | N/A (cache, non sauvegarde) | - | - | - |
| Certificats TLS | Copie dans coffre-fort numerique | A chaque rotation | Permanent | Coffre |

#### Script de sauvegarde

```bash
#!/bin/bash
# /opt/superset/scripts/backup.sh
set -euo pipefail

BACKUP_DIR="/backup/superset/$(date +%Y%m%d)"
mkdir -p "$BACKUP_DIR"

# Dump PostgreSQL
pg_dump -h 127.0.0.1 -U superset_app -Fc superset \
  | gpg --encrypt --recipient backup@banque.local \
  > "$BACKUP_DIR/superset_meta.dump.gpg"

# Config
tar czf - /etc/superset /opt/superset/superset_config.py \
  | gpg --encrypt --recipient backup@banque.local \
  > "$BACKUP_DIR/superset_config.tar.gz.gpg"

# Verification
gpg --decrypt "$BACKUP_DIR/superset_meta.dump.gpg" | pg_restore --list > /dev/null
echo "[$(date)] Backup OK" >> /var/log/superset/backup.log

# Nettoyage backups > 30 jours
find /backup/superset -maxdepth 1 -type d -mtime +30 -exec rm -rf {} \;
```

#### Procedure de restauration

```bash
# 1. Arreter Superset
systemctl stop superset superset-worker superset-beat

# 2. Restaurer PostgreSQL
gpg --decrypt /backup/superset/20260601/superset_meta.dump.gpg \
  | pg_restore -h 127.0.0.1 -U postgres -d superset --clean --if-exists

# 3. Restaurer la configuration
gpg --decrypt /backup/superset/20260601/superset_config.tar.gz.gpg \
  | tar xzf - -C /

# 4. Redemarrer
systemctl start superset superset-worker superset-beat

# 5. Verification
curl -k https://superset.banque.local/health
```

### 7.2 PRA/PCA

#### Objectifs

| Indicateur | Valeur cible | Justification |
|---|---|---|
| **RTO** (Recovery Time Objective) | 4 heures | Superset = outil de reporting, pas transactionnel |
| **RPO** (Recovery Point Objective) | 1 heure | Archivage WAL continu |
| **MTTR** (Mean Time To Repair) | 2 heures | Procedure documentee, Ansible |
| **Disponibilite cible** | 99.5% | ~44h d'indisponibilite/an acceptables |

#### Scenarios de sinistre

| Scenario | Impact | Action PRA |
|---|---|---|
| Panne serveur (hardware) | Total | Restauration sur serveur standby, restore backup |
| Corruption PostgreSQL | Critique | Point-in-Time Recovery (PITR) via WAL |
| Compromission SECRET_KEY | Critique | Rotation SECRET_KEY, invalidation sessions, re-encrypt secrets |
| Perte datacenter | Total | Bascule sur site DR (si architecture multi-site) |

#### Architecture HA (si requise)

```
Site principal                      Site DR
[Nginx LB] -- VIP                  [Nginx LB] -- VIP standby
    |                                   |
[Superset 1] [Superset 2]         [Superset DR]
    |              |                    |
[PostgreSQL Primary]  <-- streaming --> [PostgreSQL Standby]
    |                                   |
[Redis Sentinel]                   [Redis Sentinel]
```

### 7.3 Tests de securite

| Test | Frequence | Responsable | Outil/Methode |
|---|---|---|---|
| Scan SCAP/CIS | Mensuel | Equipe securite | `oscap` |
| Audit pip/dependances | Mensuel | Equipe DevOps | `pip-audit` |
| Test de restauration backup | Mensuel | DBA | Script restauration |
| Revue des acces RBAC | Trimestriel | RSSI + metier | Extraction roles Superset |
| Test d'intrusion interne | Annuel | Prestataire habilite | Pentest applicatif |
| Exercice PRA complet | Annuel | DSI | Simulation sinistre |
| Revue des logs d'audit | Hebdomadaire | SOC/SIEM | Analyse anomalies |

---

## 8. Matrice de conformite

| # | Exigence | Source | Mesure implementee | Statut | Responsable |
|---|---|---|---|---|---|
| 1 | Chiffrement des donnees en transit | RGPD Art.32, PCI-DSS Req.4 | TLS 1.2+/1.3 sur tous les flux | A implementer | Infra |
| 2 | Chiffrement au repos | RGPD Art.32, PCI-DSS Req.3 | LUKS2 sur partitions, GPG backups | A implementer | Infra |
| 3 | Controle d'acces granulaire | RGPD Art.25, PCI-DSS Req.7 | LDAP + RBAC + RLS | A implementer | Securite + BI |
| 4 | Journalisation des acces | PCI-DSS Req.10, DORA Art.10 | pgaudit + logs Superset + auditd | A implementer | Securite |
| 5 | Minimisation des donnees | RGPD Art.5.1.c | Vues anonymisees, pas d'acces tables brutes | A implementer | DBA + DPO |
| 6 | Registre des traitements | RGPD Art.30 | Documentation par dataset | A rediger | DPO |
| 7 | AIPD | RGPD Art.35 | Analyse d'impact documentee | A rediger | DPO + RSSI |
| 8 | Gestion des vulnerabilites | DORA Art.9, PCI-DSS Req.11 | SCAP + pip-audit + miroir RPM | A implementer | Securite |
| 9 | PRA/PCA | DORA Art.11-12 | Backup quotidien, PITR, procedure restauration | A implementer | Infra + DBA |
| 10 | Hardening OS | CIS Benchmark, ANSSI | Profil SCAP CIS L1 + SELinux enforcing | A implementer | Infra |
| 11 | Gestion des secrets | OWASP ASVS | Env vars, fichier 0600, rotation annuelle | A implementer | Securite |
| 12 | Protection injection SQL | OWASP Top 10, PCI-DSS Req.6 | User readonly + deny patterns SQL Lab | A implementer | Securite + DBA |
| 13 | Resilience operationnelle | DORA Art.5-6 | Registre actifs TIC, tests reguliers | A rediger | RSSI |
| 14 | Suppression donnees (droit a l'oubli) | RGPD Art.17 | Procedure purge cache + logs | A rediger | DPO + DevOps |
| 15 | Segmentation reseau | PCI-DSS Req.1, ANSSI | VLAN + firewalld + nftables | A implementer | Infra |

---

## 9. Alertes et recommandations

### ALERTES CRITIQUES

| # | Alerte | Severite | Action requise |
|---|---|---|---|
| **A1** | SECRET_KEY par defaut ou faible | **CRITIQUE** | Generer immediatement avec `openssl rand -base64 42`. CVE-2023-27524 exploitee activement. |
| **A2** | SQL Lab avec utilisateur DB en ecriture | **CRITIQUE** | Creer un role PostgreSQL `superset_readonly` avec `GRANT SELECT` uniquement. |
| **A3** | Absence de chiffrement au repos | **ELEVEE** | Deployer LUKS2 sur les partitions de donnees avant mise en production. |
| **A4** | Exports CSV non controles | **ELEVEE** | Restreindre la permission `can_export` aux roles strictement necessaires. |
| **A5** | Redis sans authentification | **ELEVEE** | Activer `requirepass` et renommer les commandes dangereuses. |
| **A6** | Pas d'AIPD documentee | **ELEVEE** | Obligatoire avant mise en production (RGPD Art. 35). Bloquer le go-live si absente. |

### RECOMMANDATIONS

| # | Recommandation | Priorite | Effort |
|---|---|---|---|
| R1 | Deployer un WAF (ModSecurity/NAXSI) devant Nginx | Haute | Moyen |
| R2 | Implementer le MFA via l'IdP (Keycloak/ADFS) pour les comptes Admin | Haute | Moyen |
| R3 | Automatiser les scans SCAP via cron + alerting SIEM | Moyenne | Faible |
| R4 | Mettre en place un monitoring Prometheus/Grafana pour Superset | Moyenne | Moyen |
| R5 | Creer un playbook Ansible idempotent pour le deploiement securise | Haute | Eleve |
| R6 | Documenter et tester le PRA avant mise en production | Haute | Moyen |
| R7 | Evaluer l'adoption de Vault (HashiCorp) pour la gestion des secrets | Moyenne | Eleve |
| R8 | Restreindre `SQL Lab` aux seuls analystes habilites avec validation manager | Haute | Faible |
| R9 | Configurer des alertes SIEM sur : echecs auth > 5/min, requetes SQL Lab anormales, acces admin hors heures | Haute | Moyen |
| R10 | Planifier un pentest applicatif avant mise en production | Haute | Moyen (prestataire) |

---

> **Document produit par** : samourai-security-architect
> **Prochaine revue** : Avant go-live, puis trimestrielle
> **Distribution** : RSSI, DSI, DPO, Chef de projet, Equipe infrastructure
