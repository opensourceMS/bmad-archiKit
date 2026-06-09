---
title: "DAT — Installation Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-dat-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Dossier d'Architecture Technique — Apache Superset sur RHEL 9

## 1. Introduction

### 1.1 Objet du document

Ce Dossier d'Architecture Technique (DAT) decrit l'architecture cible pour le deploiement d'Apache Superset 4.x en tant que plateforme de Business Intelligence self-service au sein d'un etablissement bancaire. Il constitue le document de reference pour le comite d'architecture et couvre l'ensemble des dimensions : applicative, technique, securite, donnees, integration et exploitation.

### 1.2 Perimetre

**In scope** :
- Deploiement complet d'Apache Superset (Web, Workers, Beat) sur 13 VMs RHEL 9
- Infrastructure de support : PostgreSQL 15+ (Patroni HA), Redis 7+ (Sentinel), Nginx (Keepalived)
- Integration LDAP/SSO, Row-Level Security
- Pipeline de deploiement air-gapped
- Haute disponibilite, supervision, sauvegarde, PRA/PCA

**Out of scope** :
- Pipelines ETL/ELT en amont
- Moteurs OLAP (Trino, ClickHouse) — traites separement
- Formation des utilisateurs finaux (plan de formation distinct)
- Infrastructure de build DMZ (pre-existante)

### 1.3 Documents de reference

| Ref | Document | Version |
|-----|----------|---------|
| D1 | Analyse du contexte metier | 1.0-draft |
| D2 | Architecture Solution — Apache Superset | 1.0-draft |
| D3 | Architecture d'integration — Apache Superset | 1.0-draft |
| D4 | Architecture Securite — Apache Superset | 1.0-draft |
| D5 | Architecture Infrastructure — Apache Superset | 1.0-draft |
| D6 | Architecture Donnees — Apache Superset | 1.0-draft |
| D7 | Analyse des risques — Apache Superset | 1.0-draft |
| D8 | CIS Benchmark RHEL 9 | v1.0 |
| D9 | ANSSI PA-022 — Recommandations TLS | v1.3 |
| D10 | OWASP ASVS 4.0 | v4.0.3 |

### 1.4 Glossaire et acronymes

| Acronyme | Definition |
|----------|-----------|
| AIPD | Analyse d'Impact relative a la Protection des Donnees |
| CIS | Center for Internet Security |
| CLS | Column-Level Security |
| DORA | Digital Operational Resilience Act |
| DWH | Data Warehouse |
| FAB | Flask-AppBuilder (framework sous-jacent de Superset) |
| HA | Haute Disponibilite |
| LDAPS | LDAP over SSL/TLS |
| LUKS | Linux Unified Key Setup (chiffrement disque) |
| PAN | Primary Account Number (numero de carte) |
| PII | Personally Identifiable Information |
| PITR | Point-in-Time Recovery |
| RBAC | Role-Based Access Control |
| RLS | Row-Level Security |
| RPO | Recovery Point Objective |
| RTO | Recovery Time Objective |
| SPOF | Single Point of Failure |
| VIP | Virtual IP Address |
| VRRP | Virtual Router Redundancy Protocol |

---

## 2. Contexte et objectifs

### 2.1 Contexte metier

L'etablissement bancaire souhaite deployer une plateforme de data visualization self-service a destination des directions metiers (risque, conformite, finance, marketing). Apache Superset remplace ou complete les outils BI proprietaires existants (Tableau, Business Objects) en offrant une solution open-source sans couts de licence recurrents, deployee integralement on-premise en environnement air-gapped.

Les directions cibles et leurs cas d'usage :
- **Direction des risques** : suivi des risques credit, marche, operationnel, liquidite
- **Direction conformite** : reporting reglementaire (COREP, FINREP, LCR, NSFR), surveillance LAB/FT
- **Direction financiere** : P&L, suivi budgetaire, KPI financiers
- **Equipe Data** : exploration de donnees via SQL Lab, creation de datasets

### 2.2 Objectifs du projet

| # | Objectif | Indicateur de succes |
|---|----------|---------------------|
| OS-1 | Autonomie decisionnelle data-driven | Reduction de 60% des demandes ad hoc de rapports sous 12 mois |
| OS-2 | Reduction des couts de licences BI | Economie de licence chiffree vs. solution actuelle sur 3 ans (TCO) |
| OS-3 | Conformite reglementaire continue | Zero non-conformite lors des audits internes et externes |
| OS-4 | Souverainete des donnees | Aucun flux sortant vers Internet depuis la plateforme |
| OS-5 | Acceleration du time-to-insight | Delai moyen de creation d'un dashboard < 2 jours ouvres |
| OO-1 | Haute disponibilite 99,9% | Pas de SPOF, failover automatique < 30 secondes |
| OO-2 | Performances acceptables | Temps de rendu dashboards < 5 secondes pour datasets < 10M lignes |
| OO-3 | Auditabilite complete | Tracabilite de toutes les actions utilisateur avec retention conforme |

### 2.3 Contraintes

| Type | Contrainte | Impact architectural |
|------|-----------|---------------------|
| **Reseau** | Air-gapped — aucun acces Internet en production | Pipeline DMZ build + sas + miroir interne RPM/PyPI |
| **OS** | RHEL 9 impose, pas de conteneurisation Docker en production | Installation native Python (virtualenv), services systemd |
| **Securite** | TLS 1.2+ obligatoire sur tous les flux | PKI interne, certificats serveur et client |
| **Securite** | SELinux enforcing | Module SELinux dedie pour Superset |
| **Securite** | CIS Benchmark Level 1 | Profil SCAP applique sur toutes les VMs |
| **Securite** | Chiffrement au repos obligatoire | LUKS2 sur partitions de donnees |
| **Authentification** | LDAP/SSO obligatoire, pas de comptes locaux (sauf bris-de-glace) | Integration Flask-AppBuilder AUTH_LDAP ou AUTH_OAUTH |
| **Donnees** | Cloisonnement par direction metier | Row-Level Security (RLS) sur tous les datasets sensibles |
| **Reglementaire** | RGPD, PCI-DSS, DORA, recommandations ACPR/BCE | AIPD, registre des traitements, audit trail, PRA/PCA |
| **Organisationnel** | Processus ITIL, CAB pour chaque mise en production | Procedures documentees, rolling updates planifies |

---

## 3. Architecture applicative

### 3.1 Vue d'ensemble

L'architecture suit un modele N-tier (3 tiers) avec separation stricte par zones reseau :

```
                        ZONE UTILISATEURS (VLAN 100)
                                 |
                           TCP/443 HTTPS
                                 |
                    +------- VIP Keepalived -------+
                    |        (10.1.200.10)         |
               +---------+               +---------+
               | Nginx 1 |               | Nginx 2 |     DMZ INTERNE (VLAN 200)
               +----+----+               +----+----+
                    |                          |
                    +---- TCP/8088 ----+-------+
                    |                  |
              +-----+------+   +------+-----+
              | Superset   |   | Superset   |
              | Web 01     |   | Web 02     |        ZONE APPLICATIVE (VLAN 300)
              +-----+------+   +------+-----+
                    |                  |
         +----+----+----+    +--------+---+
         |    |    |    |    |    |   |   |
       Wkr01 Wkr02 Beat01   |    |   |   |
                             |    |   |   |
              +--------------+    |   |   |
              |                   |   |   |
        +-----+------+  +--------+---+---+------+
        | Redis      |  | PostgreSQL Patroni     |   ZONE DONNEES (VLAN 400)
        | Sentinel   |  | 3 noeuds               |
        | 3 noeuds   |  | (Leader + 2 Replicas)  |
        +------------+  +------------------------+
```

**Patterns architecturaux retenus** :

| Pattern | Application | Justification |
|---------|-------------|---------------|
| N-tier (3 tiers) | Presentation → Application → Donnees | Securisation par zone reseau, scalabilite independante |
| Stateless application | Sessions Superset dans Redis | Load balancing sans sticky sessions, failover transparent |
| Worker pattern (async) | Celery Workers via Redis broker | Decouplage requete/execution, scalabilite horizontale |
| Sentinel / Leader election | Redis Sentinel, Patroni, celery-redbeat | Failover automatique sans intervention humaine |
| Cache-aside | Verification Redis avant requete SQL | Reduction de la charge sur les sources de donnees |

### 3.2 Composants applicatifs

| Composant | Technologie | Version | Role | Port | Quantite |
|-----------|-------------|---------|------|------|----------|
| Superset Web | Gunicorn + Flask (Python 3.9+) | 4.x | Serveur d'application, API REST, SQL Lab | 8088/TCP | 2 |
| Celery Workers | Celery 5.x (Python) | 5.x | Execution asynchrone des requetes, rapports planifies, alertes | — | 2 |
| Celery Beat | celery-redbeat | 5.x | Planificateur de taches (schedule stocke dans Redis) | — | 1 |
| Redis | Redis 7.x + Sentinel | 7.2+ | Cache des resultats + broker Celery | 6379, 26379/TCP | 3 |
| PostgreSQL | PostgreSQL 15+ / Patroni | 15+ | Base de metadonnees Superset | 5432/TCP | 3 |
| PgBouncer | PgBouncer 1.21+ | 1.21+ | Connection pooler (mode transaction) | 6432/TCP | 3 (co-localise PG) |
| Nginx | Nginx 1.24+ | 1.24+ | Reverse proxy, terminaison TLS, load balancing | 443/TCP | 2 |
| Keepalived | Keepalived 2.x | 2.x | VIP partagee entre les Nginx (VRRP) | VRRP | 2 |
| etcd | etcd 3.5+ | 3.5+ | DCS pour Patroni (co-localise sur noeuds PG) | 2379, 2380/TCP | 3 |

### 3.3 Flux applicatifs

**Flux utilisateur synchrone** :

1. Utilisateur → Nginx VIP (HTTPS 443) → Superset Web (HTTP 8088, round-robin `least_conn`)
2. Superset Web → Redis (cache hit ?) → reponse immediate
3. Superset Web → PostgreSQL metadata (via PgBouncer 6432) → configuration, permissions
4. Superset Web → Source de donnees (Oracle/PG/Trino) → execution SQL → resultat → cache Redis

**Flux asynchrone (Celery)** :

1. Superset Web publie une tache dans Redis (broker)
2. Celery Worker consomme la tache, execute la requete SQL sur la source
3. Resultat stocke dans Redis (result backend) + PostgreSQL metadata

**Flux d'authentification** :

1. Utilisateur → Nginx → Superset Web
2. Superset Web → LDAP/AD (LDAPS 636) : bind + search groupes
3. Mapping groupes LDAP → roles Superset → creation/MAJ session Redis → cookie session

### 3.4 Diagrammes (references)

| # | Diagramme | Format | Localisation |
|---|-----------|--------|-------------|
| DIAG-01 | Architecture globale (3 tiers) | draw.io | `diagrammes/architecture-globale.drawio` |
| DIAG-02 | Topologie reseau (VLANs) | draw.io | `diagrammes/topologie-reseau.drawio` |
| DIAG-03 | Flux applicatifs (synchrone + async) | draw.io | `diagrammes/flux-applicatifs.drawio` |
| DIAG-04 | Architecture HA (Patroni + Sentinel) | draw.io | `diagrammes/ha-architecture.drawio` |
| DIAG-05 | Pipeline air-gapped | draw.io | `diagrammes/pipeline-airgapped.drawio` |
| DIAG-06 | Flux d'authentification LDAP/SSO | draw.io | `diagrammes/flux-authentification.drawio` |

---

## 4. Architecture technique

### 4.1 Infrastructure

**Plateforme de virtualisation** : VMware vSphere 8.x (standard secteur bancaire FR) ou oVirt/RHV.

**Regles de placement** :
- Anti-affinite DRS : VMs de meme role sur hyperviseurs physiques differents
- Reservation CPU/RAM : 100% reservation RAM sur noeuds PostgreSQL
- Snapshots : interdits en production (impact I/O PostgreSQL) — utiliser pg_basebackup
- Golden image : RHEL 9.4 durci (CIS Level 2) avec agent monitoring pre-installe

**Inventaire des serveurs (13 VMs)** :

| # | Hostname | Role | vCPU | RAM | Stockage | Zone |
|---|----------|------|------|-----|----------|------|
| 1 | `sup-lb-01` | Nginx + Keepalived (MASTER) | 2 | 4 Go | 70 Go | DMZ (VLAN 200) |
| 2 | `sup-lb-02` | Nginx + Keepalived (BACKUP) | 2 | 4 Go | 70 Go | DMZ (VLAN 200) |
| 3 | `sup-web-01` | Superset Web (Gunicorn 4w) | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 4 | `sup-web-02` | Superset Web (Gunicorn 4w) | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 5 | `sup-wkr-01` | Celery Worker (concurrency=8) | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 6 | `sup-wkr-02` | Celery Worker (concurrency=8) | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 7 | `sup-beat-01` | Celery Beat (redbeat) | 4 | 8 Go | 70 Go | Applicatif (VLAN 300) |
| 8 | `sup-rds-01` | Redis Sentinel (master) | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 9 | `sup-rds-02` | Redis Sentinel (replica) | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 10 | `sup-rds-03` | Redis Sentinel (replica) | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 11 | `sup-pgs-01` | PostgreSQL Patroni + PgBouncer + etcd | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |
| 12 | `sup-pgs-02` | PostgreSQL Patroni + PgBouncer + etcd | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |
| 13 | `sup-pgs-03` | PostgreSQL Patroni + PgBouncer + etcd | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |

**Totaux** : 78 vCPU, 200 Go RAM, ~2 050 Go stockage brut.

### 4.2 Dimensionnement

**Hypotheses de charge** :

| Parametre | Valeur |
|-----------|--------|
| Utilisateurs totaux | 500 |
| Utilisateurs concurrents (pic) | 100 |
| Dashboards actifs | 200 |
| Requetes SQL concurrentes | 50 |
| Taille metadata DB | 5-20 Go |
| Cache Redis | 2-4 Go |
| Taches Celery/heure (pic) | 500 |

**Stockage LVM — Noeuds PostgreSQL** :

| LV | Taille | Point de montage | Options |
|----|--------|------------------|---------|
| lv_root | 20 Go | / | defaults |
| lv_var | 15 Go | /var | nosuid,nodev |
| lv_tmp | 5 Go | /tmp | nosuid,nodev,noexec |
| lv_varlog | 10 Go | /var/log | nosuid,nodev |
| lv_pgdata | 200 Go | /var/lib/pgsql/16/data | nosuid,nodev,noatime, **LUKS2** |
| lv_pgwal | 100 Go | /var/lib/pgsql/16/pg_wal | nosuid,nodev,noatime, **LUKS2** |
| lv_pgbackup | 50 Go | /var/backups/postgresql | nosuid,nodev, **LUKS2** |

**Performance I/O requise** :
- PostgreSQL data : 3 000 IOPS, < 1 ms latence, SSD/NVMe
- PostgreSQL WAL : 5 000 IOPS, < 0.5 ms latence, SSD/NVMe dedie (separe de data)
- Redis : 1 000 IOPS, SSD

### 4.3 Haute disponibilite

Chaque couche dispose d'un mecanisme d'elimination du SPOF :

| Couche | Composant | Strategie HA | Temps de failover |
|--------|-----------|-------------|-------------------|
| Presentation | Nginx (x2) | Keepalived VRRP (actif/passif) + VIP | < 3 secondes |
| Application | Superset Web (x2) | Active/Active, load balancing Nginx `least_conn` | Transparent (stateless) |
| Application | Celery Workers (x2) | Active/Active, taches redistribuees par Redis | Transparent |
| Application | Celery Beat | celery-redbeat (lock distribue Redis) | < 60 secondes |
| Cache/Broker | Redis (x3) | Sentinel : 1 master + 2 replicas, quorum 2/3 | < 10 secondes |
| Donnees | PostgreSQL (x3) | Patroni : 1 leader + 2 standbys synchrones + etcd | < 30 secondes |
| Pooling | PgBouncer (x3) | Co-localise sur chaque noeud PG, suivi du leader Patroni | Automatique |

**Objectifs HA** :

| Metrique | Objectif |
|----------|----------|
| Disponibilite | 99,9% (8h46 d'arret/an max) |
| RPO | 0 (replication synchrone Patroni) |
| RTO | < 5 minutes (failover auto + reconnexion) |
| MTTR | < 30 minutes (reintegration noeud via Ansible + pg_rewind) |

### 4.4 Reseau et securite reseau

**Architecture reseau** :

| VLAN | Nom | Sous-reseau | Usage |
|------|-----|-------------|-------|
| 100 | Utilisateurs | 10.1.100.0/24 | Postes de travail, acces HTTPS |
| 200 | DMZ interne | 10.1.200.0/24 | Load balancers Nginx |
| 300 | Applicatif | 10.1.300.0/24 | Superset Web, Celery Workers |
| 400 | Donnees | 10.1.400.0/24 | PostgreSQL, Redis |
| 500 | Management | 10.1.500.0/24 | SSH admin, monitoring, Ansible |
| 600 | Backup | 10.1.600.0/24 | Flux de sauvegarde (NFS/SAN) |

**Routage inter-VLAN** : firewall stateful (ex. Palo Alto, FortiGate) — aucun routage direct entre VLANs sans inspection.

---

## 5. Architecture de donnees

### 5.1 Modele de donnees

**Base de metadonnees Superset (PostgreSQL)** — tables critiques :

| Table | Role | Volume |
|-------|------|--------|
| `dashboards` | Definition JSON des dashboards | Faible (centaines) |
| `slices` | Definition de chaque chart | Moyen (milliers) |
| `tables` / `sql_tables` | Referencement des datasets physiques | Moyen |
| `dbs` | Connexions aux bases sources (URI chiffree) | Faible (dizaines) |
| `ab_user` / `ab_role` | Utilisateurs et roles RBAC | Selon LDAP sync |
| `row_level_security_filters` | Clauses RLS par role | Faible-moyen |
| `logs` | Audit trail (actions utilisateur, requetes) | **Eleve** — croissance continue |
| `query` | Historique des requetes SQL Lab | Eleve |

**Taille estimee** : 500 Mo a 5 Go. Les tables `logs` et `query` representent 60-80% du volume.

**Politique de retention** : purge automatique des tables `logs` et `query` au-dela de 90 jours (job cron hebdomadaire avec batchs de 10 000 lignes).

**Cache Redis** — separation par database logique :

| DB | Contenu | TTL |
|----|---------|-----|
| DB 0 | Cache des resultats de requetes | 1-24h selon type |
| DB 1 | Celery results backend | 24h |
| DB 2 | Sessions et filter states | 24h |
| DB 3 | celery-redbeat schedule | Permanent |

### 5.2 Sources de donnees

Superset se connecte aux sources via SQLAlchemy. Chaque driver doit etre installe en air-gapped (wheels pre-compiles).

| Source | Driver Python | Port | Usage |
|--------|---------------|------|-------|
| Oracle 19c/21c | `oracledb` (thin mode) ou `cx_Oracle` | 1521 | Data warehouse, requetes analytiques |
| SQL Server 2019+ | `pymssql` ou `pyodbc` | 1433 | Donnees transactionnelles, reporting reglementaire |
| PostgreSQL 15+ | `psycopg2-binary` | 5432 | Donnees operationnelles |
| Trino/Presto | `trino[sqlalchemy]` | 8080 | Requetes data lake |
| Apache Hive | `pyhive[hive]` | 10000 | Donnees massives |

**Regle fondamentale** : Superset ne doit jamais se connecter directement aux bases operationnelles de production. Toujours passer par des replicas en lecture seule ou des vues materialisees dans le data warehouse.

### 5.3 Gouvernance

| Element | Responsable | Frequence de revue |
|---------|-------------|-------------------|
| Dataset ownership | Data Owner (metier) | Trimestrielle |
| Certification datasets | Data Steward | A chaque modification |
| Permissions d'acces | CISO / DPO | Semestrielle |
| Revue regles RLS | SecOps + Data Owner | Trimestrielle |

**Semantic Layer** : utiliser des virtual datasets (requetes SQL nommees) pour encapsuler la logique metier. Ne jamais exposer directement les tables physiques du DWH. Nommage normalise : `<domaine>_<entite>_<granularite>`.

---

## 6. Securite

### 6.1 Authentification et autorisation

**Mecanisme retenu** : LDAP direct (`AUTH_TYPE = AUTH_LDAP`) en fallback, OAuth2/OIDC via IdP (Keycloak, ADFS) si disponible (recommande).

**Mapping roles LDAP → Superset** :

| Groupe AD/LDAP | Role(s) Superset | Population | RLS |
|----------------|------------------|-----------|-----|
| `GRP-Superset-Admin` | Admin | Equipe IT (2-5 pers.) | Aucun (acces total) |
| `GRP-Superset-DataAnalyst` | Alpha, sql_lab | Data analysts (20-50 pers.) | Selon datasets |
| `GRP-Direction-Risques` | Gamma, rls_risk | Direction risques | `department = 'RISK'` |
| `GRP-Direction-Conformite` | Gamma, rls_compliance | Direction conformite | `department = 'COMPLIANCE'` |
| `GRP-Direction-Finance` | Gamma, rls_finance | Direction finance | `department = 'FINANCE'` |
| `GRP-Superset-Viewer` | Gamma | Utilisateurs generaux | Dashboards publics uniquement |

**Role Public** : desactive (`PUBLIC_ROLE_LIKE = ""`). Aucun acces anonyme autorise.

**Compte bris-de-glace** : un compte local `superset-breakglass` (Admin), mot de passe 32 caracteres stocke dans un coffre-fort physique et le vault applicatif. Utilisation tracee, alerte SIEM automatique, mot de passe change apres chaque usage.

**Row-Level Security (RLS)** : active via `FEATURE_FLAGS['ROW_LEVEL_SECURITY'] = True`. Chaque role metier a une clause WHERE injectee automatiquement dans toutes les requetes sur les datasets concernes.

### 6.2 Chiffrement

**En transit** :

| Flux | Protocole | Version min. |
|------|-----------|-------------|
| Utilisateur → Nginx | HTTPS | TLS 1.3 (fallback 1.2) |
| Nginx → Superset | HTTP | N/A (meme machine ou VLAN isole) |
| Superset → PostgreSQL | PostgreSQL SSL | TLS 1.2, `sslmode=verify-full` |
| Superset → Redis | Redis TLS | TLS 1.2 (si serveurs separes) |
| Superset → LDAP | LDAPS | TLS 1.2, port 636 |
| Replication PostgreSQL | PostgreSQL SSL | TLS 1.2 |
| Redis replication | Redis TLS | TLS 1.2 |

**Configuration TLS Nginx** : TLS 1.3/1.2, ciphers `ECDHE-ECDSA-AES256-GCM-SHA384`, HSTS `max-age=63072000`, OCSP Stapling.

**Au repos** :

| Composant | Methode | Algorithme |
|-----------|---------|-----------|
| Partitions donnees (PG, Redis, backups) | LUKS2 | aes-xts-plain64, 512 bits, pbkdf argon2id |
| Sauvegardes PostgreSQL | GPG (chiffrement asymetrique) | Cle GPG dediee |
| SECRET_KEY Superset | Variable d'environnement systemd | Fichier 0600, genere avec `openssl rand -base64 42` |

**Gestion des cles LUKS** : Tang/Clevis (NBDE) si un serveur Tang est deployable en zone securisee. Sinon, keyfile avec procedure de deverrouillage manuel documentee.

### 6.3 Hardening

**Profil SCAP** : CIS Level 1 Server applique via `oscap` avec remediation automatique. Profil ANSSI-BP-028 enhanced egalement evalue.

**SELinux** : enforcing obligatoire. Module SELinux dedie (`superset.te`) developpe via `audit2allow`. Contextes fcontext pour `/opt/superset`, `/var/log/superset`. Boolean `httpd_can_network_connect` active pour le reverse proxy Nginx.

**Mesures complementaires** :
- Services inutiles desactives (rpcbind, avahi, cups, bluetooth)
- SSH : `PermitRootLogin no`, `PasswordAuthentication no`, `MaxAuthTries 3`, `AllowGroups sshusers`
- Auditd : regles sur `/etc/superset/`, `/opt/superset/`, `execve` root
- Firewalld : zone par defaut `drop`, seuls les ports strictement necessaires ouverts
- Redis : `requirepass`, commandes dangereuses renommees ou desactivees (`FLUSHALL`, `CONFIG`, `DEBUG`, `EVAL`)
- PostgreSQL : `pg_hba.conf` strict (`scram-sha-256`), `pgaudit` active, role `superset_readonly` pour les sources metier

### 6.4 Conformite reglementaire

**RGPD** :
- Art. 5 — Minimisation : vues SQL pre-filtrees, virtual datasets sans colonnes PII
- Art. 25 — Privacy by design : RLS, pseudonymisation dans les sources, pas de cache PII en clair
- Art. 30 — Registre des traitements : fiche par connexion de base de donnees
- Art. 32 — Securite : chiffrement, RBAC + RLS, logs d'audit, sauvegardes chiffrees
- Art. 35 — AIPD : obligatoire avant mise en production (traitement a grande echelle de donnees financieres)
- Art. 17 — Droit a l'oubli : procedure de purge cache Redis + logs + table query

**PCI-DSS** :
- Les PAN ne doivent jamais etre visibles dans Superset. Vues masquees obligatoires cote source.
- Connexions en lecture seule, comptes nominatifs, logs 12 mois minimum.

**DORA** :
- Superset integre dans le registre des actifs TIC
- PRA/PCA avec RTO < 4h, RPO < 1h
- Tests de resilience semestriels documentes
- Procedure d'escalade en cas d'incident de securite

---

## 7. Integration

### 7.1 Matrice de flux

| # | Source | Destination | Port | Protocole | Chiffrement | Description |
|---|--------|-------------|------|-----------|-------------|-------------|
| NF-01 | Utilisateurs (VLAN 100) | Nginx VIP (VLAN 200) | 443 | HTTPS | TLS 1.2+ | Acces web |
| NF-02 | Nginx (VLAN 200) | Superset Web (VLAN 300) | 8088 | HTTP | Reseau interne | Reverse proxy |
| NF-03 | Superset App (VLAN 300) | PostgreSQL (VLAN 400) | 6432 | PostgreSQL | TLS | Metastore via PgBouncer |
| NF-04 | Superset App (VLAN 300) | Redis (VLAN 400) | 6379, 26379 | Redis | TLS | Cache + broker + Sentinel |
| NF-05 | Superset App (VLAN 300) | Oracle DB | 1521 | SQL*Net | TLS | Requetes analytiques |
| NF-06 | Superset App (VLAN 300) | SQL Server | 1433 | TDS | TLS | Requetes reporting |
| NF-07 | Superset App (VLAN 300) | PostgreSQL sources | 5432 | PostgreSQL | TLS | Requetes donnees |
| NF-08 | Superset App (VLAN 300) | Trino/Hive | 8080/10000 | HTTP/Thrift | TLS | Requetes data lake |
| NF-09 | Superset App (VLAN 300) | LDAP/AD | 636 | LDAPS | TLS implicite | Authentification |
| NF-10 | Superset App (VLAN 300) | SMTP | 587 | SMTP | STARTTLS | Alertes email |
| NF-11 | Composants | SIEM | 514/5044 | Syslog/Beats | TLS | Logs centralises |
| NF-12 | Prometheus (VLAN 500) | Composants | 9100, 9187, 9121 | HTTP | — | Scrape metriques |
| NF-13 | Bastion (VLAN 500) | Toutes VMs | 22 | SSH | SSH | Administration |
| NF-14 | Nginx ↔ Nginx | VLAN 200 | 112 | VRRP | — | Keepalived heartbeat |
| NF-15 | PG ↔ PG (VLAN 400) | VLAN 400 | 5432, 8008 | PG + Patroni API | TLS | Replication + HA |
| NF-16 | Redis ↔ Redis (VLAN 400) | VLAN 400 | 6379, 26379 | Redis | TLS | Replication + Sentinel |
| NF-17 | Backup server (VLAN 600) | PostgreSQL (VLAN 400) | 5432 | PostgreSQL | TLS | pg_dump |

### 7.2 Connecteurs

Tous les connecteurs de donnees utilisent SQLAlchemy comme couche d'abstraction. L'installation en air-gapped necessite :
1. Telechargement des wheels Python sur un poste connecte RHEL 9
2. Pre-compilation des extensions C (cx_Oracle, pymssql, python-ldap) sur une machine RHEL 9 miroir
3. Transfert via sas securise
4. Installation via `pip install --no-index --find-links /opt/superset/wheels/`

**Dependances systeme RHEL 9 a provisionner** : `gcc`, `python3-devel`, `libffi-devel`, `openssl-devel`, `libpq-devel`, `freetds-devel`, `cyrus-sasl-devel`, `openldap-devel`.

### 7.3 API

Superset 4.x expose une API REST complete sous `/api/v1/` :
- Gestion des dashboards, charts, datasets, connexions DB
- Historique des requetes
- Authentification par JWT token
- Export/Import programmatique de dashboards (promotion entre environnements)

**Securisation API** :
- Compte de service LDAP dedie (`svc-superset-api`)
- Rate limiting Nginx (`limit_req_zone`)
- Swagger UI desactive en production (`FAB_API_SWAGGER_UI = False`)
- Tous les appels API logues (audit trail RGPD)

---

## 8. Exploitation

### 8.1 Deploiement

**Mode de deploiement** : natif Python (virtualenv) sur RHEL 9, gere par Ansible.

**Pipeline air-gapped** :

```
ZONE CONNECTEE (DMZ Build)                SAS SECURISE              ZONE PRODUCTION (Air-gapped)
                                     (media chiffre LUKS,
1. Machine build RHEL 9              double signature,         5. Depot sur serveur repos interne
   - dnf download (RPMs)             PV de transfert)          6. Config repo YUM local
   - pip download (wheels)      ──────────────────────>        7. Deploiement Ansible
   - createrepo                                                   ansible-playbook site.yml
2. Compilation wheels C
3. Scan securite (pip-audit)
4. Empaquetage + SHA256SUMS
```

**Structure Ansible** :

| Role | Responsabilites |
|------|----------------|
| `rhel9-base` | CIS hardening, SELinux, firewalld, chrony, LUKS, audit, user `superset` |
| `superset` | Virtualenv, wheels offline, superset_config.py, systemd units |
| `postgresql-patroni` | PG 16, Patroni, etcd, PgBouncer, SSL certs, bootstrap cluster |
| `redis-sentinel` | Redis 7, Sentinel, sysctl tuning |
| `nginx` | Reverse proxy, TLS certs, upstream, hardening |
| `keepalived` | VRRP, health check scripts |
| `backup` | pgBackRest, scripts cron |

**Rolling update** : workers Celery d'abord (drain + upgrade + restart), puis Gunicorn un par un (Nginx health check retire le noeud), `superset db upgrade` execute une seule fois, Nginx/Keepalived en dernier.

### 8.2 Supervision

**Exporters deployes** : Node Exporter (13 VMs), postgres_exporter (3 noeuds PG), redis_exporter (3 noeuds Redis), nginx_exporter (2 noeuds LB), statsd_exporter (metriques Superset).

**Alertes critiques** :

| Alerte | Seuil | Severite |
|--------|-------|----------|
| Patroni no leader | Event | Critical |
| Redis master down | Event | Critical |
| Celery workers actifs < 50% | Ratio | Critical |
| Gunicorn 5xx > 1% | 1% | Critical |
| Backup PG echoue | Event | Critical |
| SSL cert expiry < 30 jours | 30j | Warning |
| CPU > 95% (5 min) | 95% | Critical |
| Disk usage > 90% | 90% | Critical |
| PG replication lag > 100 Mo | 100 Mo | Critical |

### 8.3 Sauvegarde et restauration

| Composant | Methode | Frequence | Retention | Chiffrement |
|-----------|---------|-----------|-----------|-------------|
| PostgreSQL (full) | `pg_basebackup` | Quotidien 02h00 | 14 jours | GPG |
| PostgreSQL (WAL) | Archivage continu | Continu | 14 jours | GPG |
| PostgreSQL (dump logique) | `pg_dump -Fc` | Hebdo dimanche 03h00 | 30 jours | GPG |
| Redis (RDB) | BGSAVE automatique | Toutes les 15 min | 7 jours | LUKS |
| Configuration Superset | tar /etc/superset + config | Quotidien | 30 jours | GPG |
| Certificats TLS | Copie coffre-fort | A chaque rotation | Permanent | Coffre |

**Tests de restauration** :
- Restauration PG complete : mensuel
- PITR : trimestriel
- DR complet (13 VMs) : semestriel (critere : stack fonctionnelle en < 4h)

### 8.4 PRA/PCA

| Indicateur | Valeur cible |
|-----------|-------------|
| RTO | 4 heures (restore complet) |
| RPO | 1 heure (archivage WAL continu) |
| Disponibilite cible | 99,5% (~44h d'indisponibilite/an) |

**Scenarios de sinistre** :

| Scenario | Action PRA |
|----------|-----------|
| Panne serveur (hardware) | Restauration sur VM standby, restore backup |
| Corruption PostgreSQL | Point-in-Time Recovery (PITR) via WAL |
| Compromission SECRET_KEY | Rotation SECRET_KEY, invalidation sessions, re-encrypt secrets |
| Perte datacenter | Bascule sur site DR (si architecture multi-site) |

---

## 9. Decisions d'architecture

| # | Decision | Option retenue | Option rejetee | Justification |
|---|----------|---------------|----------------|---------------|
| ADR-01 | Mode de deploiement | Natif Python (virtualenv) | Podman conteneurise | Simplicite operationnelle, competences existantes, SELinux plus simple, pipeline air-gapped plus leger |
| ADR-02 | HA PostgreSQL | Patroni + etcd (3 noeuds) | repmgr | Failover plus fiable, integration PgBouncer native, RPO=0 avec synchronous_mode |
| ADR-03 | HA Redis | Redis Sentinel (3 noeuds) | Redis Cluster | Sentinel plus simple pour usage cache + broker. Cluster surdimensionne pour ce besoin. |
| ADR-04 | Celery Beat HA | celery-redbeat | systemd failover | Solution applicative propre, schedule dans Redis (deja HA), lock distribue automatique |
| ADR-05 | Load balancer | Nginx + Keepalived | HAProxy, F5 | Nginx deja requis comme reverse proxy. Keepalived evite une brique supplementaire. |
| ADR-06 | Connection pooler | PgBouncer | Pgpool-II | PgBouncer plus leger et plus fiable pour le pooling pur |
| ADR-07 | Miroir PyPI | Nexus Repository | devpi, bandersnatch | Nexus souvent deja present en banque, gere RPM + PyPI + OCI |
| ADR-08 | Authentification | LDAP direct (fallback) / OAuth2 OIDC (recommande) | Comptes locaux | Conformite securite bancaire, gestion centralisee |
| ADR-09 | Chiffrement au repos | LUKS2 (aes-xts-plain64) | pgcrypto seul | Chiffrement transparent, couverture complete (PG + WAL + backup + Redis) |
| ADR-10 | Profil hardening | CIS Level 1 + ANSSI BP-028 | STIG | CIS largement adopte en banque FR, complementaire ANSSI |
| ADR-11 | Politique cache Redis | allkeys-lru, 4 Go | noeviction | Adapte au pattern cache Superset, evite les OOM |
| ADR-12 | Gunicorn worker class | gevent (async) | gthread, sync | Meilleure concurrence pour les requetes I/O-bound. Fallback gthread si problemes de monkey patching. |

---

## 10. Risques et mitigations

**Synthese** : 34 risques identifies — 11 critiques (>=16), 19 eleves (10-15), 4 moderes (5-9).

### Risques critiques (resolution obligatoire avant Go-Live)

| ID | Risque | Crit. | Mitigation | Effort |
|----|--------|-------|------------|--------|
| SEC-01 | SECRET_KEY par defaut (CVE-2023-27524) | **25** | Generer cle unique >42 car., stocker dans Vault, verifier au demarrage | 0.5 j |
| SEC-02 | LDAP bind password en clair | **20** | Integrer Vault, injection via variable d'environnement | 3 j |
| SEC-03 | RLS logique OR — sur-exposition de donnees | **20** | Wrapper SQL AND, tests de non-regression, audit trimestriel | 2 j |
| SEC-04 | Absence de Column-Level Security natif | **20** | Vues SQL sans colonnes PII, interdire acces tables brutes | 3 j |
| DIS-02 | Celery Beat SPOF | **20** | celery-redbeat, deploiement sur 2 noeuds actif/passif | 1 j |
| AIR-01 | Pipeline air-gapped bloquant | **20** | Miroir complet RPM + PyPI, dry-run sur VM de test | 5 j |
| DIS-03 | PgBouncer ne suit pas le failover Patroni | **16** | Callback Patroni `on_role_change` ou HAProxy avec health check | 2 j |
| DIS-04 | LUKS deverrouillage au boot en air-gapped | **16** | Tang/Clevis (NBDE) ou Clevis TPM2 | 2 j |
| AIR-02 | Compilation C extensions en air-gapped | **16** | Pre-compiler wheels sur RHEL 9 miroir connecte | 3 j |
| AIR-03 | Mises a jour securite retardees | **16** | Veille CVE hebdomadaire, pipeline patchs, SLA < 72h critique | Continu |
| PRJ-03 | Bus factor = 1 | **16** | Former un binome, documentation exhaustive, pair-ops | 5 j |

### Risques eleves (mitigation avant mise en production)

| ID | Risque | Crit. | Mitigation |
|----|--------|-------|------------|
| SEC-05 | SQL Lab injection si DB user non read-only | **15** | Compte PostgreSQL `GRANT SELECT` uniquement |
| SEC-06 | Exposition du metadata store PostgreSQL | **15** | LUKS + pg_hba.conf strict + reseau VLAN isole |
| DIS-01 | PostgreSQL metadata = SPOF critique | **15** | Cluster Patroni 3 noeuds, tests failover mensuel |
| AIR-04 | SELinux enforcing bloque Superset | **15** | Module SELinux dedie, test en permissive puis enforcing |
| OPS-04 | DR non teste | **15** | Test trimestriel, mesure RTO/RPO reels |
| REG-01 | Non-conformite RGPD — acces PII | **15** | Vues anonymisees, RLS, AIPD avant MEP |
| REG-03 | Audit trail insuffisant PCI-DSS / DORA | **15** | pgaudit + logs Superset + SIEM |

### KRI (Key Risk Indicators) en production

| KRI | Seuil d'alerte | Seuil critique | Frequence |
|-----|----------------|----------------|-----------|
| Secrets non tournes > 90 jours | >= 1 | >= 3 | Hebdomadaire |
| CVE non patchees (CVSS >= 7) | >= 1 depuis > 7j | >= 1 depuis > 30j | Hebdomadaire |
| Taux memoire Redis | > 70% | > 85% | Temps reel |
| Workers Celery actifs vs. attendus | < 80% | < 50% | Temps reel |
| Disponibilite Superset (uptime) | < 99.5% | < 99.0% | Mensuel |
| Denials SELinux en production | >= 1/jour | >= 10/jour | Quotidien |

---

## 11. Annexes

### 11.1 Inventaire des serveurs

| # | Hostname | IP VLAN 200 | IP VLAN 300 | IP VLAN 400 | IP VLAN 500 | Role |
|---|----------|-------------|-------------|-------------|-------------|------|
| 1 | sup-lb-01 | .11 | — | — | .11 | Nginx MASTER |
| 2 | sup-lb-02 | .12 | — | — | .12 | Nginx BACKUP |
| — | VIP Superset | .10 | — | — | — | VIP Keepalived |
| 3 | sup-web-01 | — | .11 | — | .13 | Superset Web |
| 4 | sup-web-02 | — | .12 | — | .14 | Superset Web |
| 5 | sup-wkr-01 | — | .13 | — | .15 | Celery Worker |
| 6 | sup-wkr-02 | — | .14 | — | .16 | Celery Worker |
| 7 | sup-beat-01 | — | .15 | — | .17 | Celery Beat |
| 8 | sup-rds-01 | — | — | .21 | .21 | Redis master |
| 9 | sup-rds-02 | — | — | .22 | .22 | Redis replica |
| 10 | sup-rds-03 | — | — | .23 | .23 | Redis replica |
| 11 | sup-pgs-01 | — | — | .11 | .18 | PG leader + etcd |
| 12 | sup-pgs-02 | — | — | .12 | .19 | PG standby + etcd |
| 13 | sup-pgs-03 | — | — | .13 | .20 | PG standby + etcd |

**DNS** : `superset.banque-interne.local` → A record 10.1.200.10 (VIP), TTL 300.

### 11.2 Matrice de conformite

| # | Exigence | Source | Mesure implementee | Statut |
|---|----------|--------|--------------------|--------|
| 1 | Chiffrement en transit | RGPD Art.32, PCI-DSS Req.4 | TLS 1.2+/1.3 sur tous les flux | A implementer |
| 2 | Chiffrement au repos | RGPD Art.32, PCI-DSS Req.3 | LUKS2 sur partitions, GPG backups | A implementer |
| 3 | Controle d'acces granulaire | RGPD Art.25, PCI-DSS Req.7 | LDAP + RBAC + RLS | A implementer |
| 4 | Journalisation des acces | PCI-DSS Req.10, DORA Art.10 | pgaudit + logs Superset + auditd | A implementer |
| 5 | Minimisation des donnees | RGPD Art.5.1.c | Vues anonymisees, pas d'acces tables brutes | A implementer |
| 6 | Registre des traitements | RGPD Art.30 | Documentation par dataset | A rediger |
| 7 | AIPD | RGPD Art.35 | Analyse d'impact documentee | A rediger |
| 8 | Gestion des vulnerabilites | DORA Art.9, PCI-DSS Req.11 | SCAP + pip-audit + miroir RPM | A implementer |
| 9 | PRA/PCA | DORA Art.11-12 | Backup quotidien, PITR, procedure restauration | A implementer |
| 10 | Hardening OS | CIS Benchmark, ANSSI | Profil SCAP CIS L1 + SELinux enforcing | A implementer |
| 11 | Gestion des secrets | OWASP ASVS | Env vars, fichier 0600, rotation annuelle | A implementer |
| 12 | Protection injection SQL | OWASP Top 10, PCI-DSS Req.6 | User readonly + deny patterns SQL Lab | A implementer |
| 13 | Resilience operationnelle | DORA Art.5-6 | Registre actifs TIC, tests reguliers | A rediger |
| 14 | Droit a l'oubli | RGPD Art.17 | Procedure purge cache + logs | A rediger |
| 15 | Segmentation reseau | PCI-DSS Req.1, ANSSI | VLAN + firewalld + nftables | A implementer |

### 11.3 Liste des diagrammes

| # | Titre | Format | Description |
|---|-------|--------|-------------|
| DIAG-01 | Architecture globale 3 tiers | draw.io | Vue d'ensemble des composants et zones reseau |
| DIAG-02 | Topologie reseau VLANs | draw.io | VLANs, adressage IP, regles firewall inter-zones |
| DIAG-03 | Flux applicatifs | draw.io | Flux synchrone (utilisateur) et asynchrone (Celery) |
| DIAG-04 | Architecture HA | draw.io | Patroni, Redis Sentinel, Keepalived, failover |
| DIAG-05 | Pipeline air-gapped | draw.io | DMZ build → sas → repo interne → deploy |
| DIAG-06 | Flux d'authentification | draw.io | Sequence LDAP bind/search, mapping roles |
| DIAG-07 | Layout LVM/stockage | draw.io | Partitionnement disque par type de noeud |
| DIAG-08 | Architecture de sauvegarde | draw.io | Flux pg_basebackup, WAL archiving, NFS |

---

> **Document produit par** : samourai-dat-writer — ArchiKit
> **Classification** : Confidentiel — Usage interne restreint
> **Distribution** : DSI, RSSI, DPO, Architectes, Chef de projet, Equipe infrastructure
> **Prochaine revue** : Comite d'architecture, puis avant Go-Live
