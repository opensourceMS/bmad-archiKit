---
title: "Dossier d'Architecture Technique — Cassandra RHEL 9"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-dat-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Dossier d'Architecture Technique — Apache Cassandra 5.0 sur RHEL 9

---

## Table des matières

1. [Introduction](#1-introduction)
2. [Contexte et objectifs](#2-contexte-et-objectifs)
3. [Architecture applicative](#3-architecture-applicative)
4. [Architecture technique](#4-architecture-technique)
5. [Architecture de sécurité](#5-architecture-de-sécurité)
6. [Architecture de déploiement](#6-architecture-de-déploiement)
7. [Exploitation](#7-exploitation)
8. [Matrice de conformité](#8-matrice-de-conformité)
9. [Risques et mitigations](#9-risques-et-mitigations)
10. [Annexes](#10-annexes)

---

## 1. Introduction

### 1.1 Objet du document

Ce Dossier d'Architecture Technique (DAT) décrit l'architecture cible pour le déploiement d'un cluster Apache Cassandra 5.0 sur Red Hat Enterprise Linux 9 dans un environnement industriel air-gapped. Il constitue le document de référence pour la conception, le déploiement, la sécurisation et l'exploitation de la plateforme de stockage de données IoT/SCADA.

### 1.2 Périmètre

| Élément | Périmètre |
|---|---|
| **Base de données** | Apache Cassandra 5.0 (open source) |
| **Système d'exploitation** | Red Hat Enterprise Linux 9 |
| **Topologie** | 6 nœuds, RF=3, 3 racks (2+2+2), 1 datacenter logique |
| **Environnements** | Production (6 nœuds), pré-production (3 nœuds), développement (VMs) |
| **Réseau** | Air-gapped, segmentation VLAN, mTLS |
| **Cas d'usage** | Ingestion et requêtage de données time-series IoT/SCADA |

### 1.3 Documents de référence

| Réf. | Document | Source |
|---|---|---|
| DR-01 | Analyse du contexte métier | `analyses/contexte-metier.md` |
| DR-02 | Options d'architecture solution | `analyses/options-solution.md` |
| DR-03 | Options d'architecture de sécurité | `analyses/options-securite.md` |
| DR-04 | Options d'architecture infrastructure | `analyses/options-infra.md` |
| DR-05 | Options d'architecture données | `analyses/options-donnees.md` |
| DR-06 | Analyse des risques | `risques/analyse-risques.md` |
| DR-07 | Documentation Apache Cassandra 5.0 | cassandra.apache.org |
| DR-08 | CIS Benchmark RHEL 9 | Center for Internet Security |
| DR-09 | IEC 62443 | Cybersécurité des systèmes industriels |
| DR-10 | RGPD | Règlement UE 2016/679 |
| DR-11 | Directive NIS2 | Directive UE 2022/2555 |

### 1.4 Synthèse des décisions d'architecture

| Décision | Choix retenu | Réf. ADR |
|---|---|---|
| Topologie du cluster | 6 nœuds, RF=3, 3 racks (2+2+2) | ADR-001 |
| Méthode d'installation | RPM via dépôt miroir interne | ADR-002 |
| Stratégie de compaction | TimeWindowCompactionStrategy (TWCS) | ADR-003 |
| Distribution Java | OpenJDK 17 RHEL 9 | ADR-004 |
| Outil de déploiement | Ansible offline | ADR-005 |
| Authentification | PasswordAuthenticator (natif) | ADR-006 |
| Chiffrement en transit | mTLS complet (inter-nœud + client-nœud) | ADR-007 |
| Chiffrement au repos | LUKS2 sur volumes de données | ADR-008 |
| Durcissement OS | CIS Benchmark Level 1 | ADR-009 |
| Gestion certificats | PKI interne manuelle (OpenSSL + Ansible) | ADR-010 |
| Monitoring | Prometheus + Grafana + JMX Exporter | ADR-011 |
| Backup | Cassandra Medusa (local) + copie NAS | ADR-012 |
| Modèle de données | Partition capteur+jour, multi-keyspace par type | ADR-013 |
| Consistance | LOCAL_QUORUM systématique | ADR-014 |

---

## 2. Contexte et objectifs

### 2.1 Objectifs business

L'installation d'Apache Cassandra dans un environnement industriel répond aux besoins suivants :

- **Stockage de données IoT/SCADA** : collecte et persistance de flux massifs de données provenant de capteurs industriels, automates programmables (PLC) et systèmes SCADA.
- **Données time-series** : modèle de données adapté aux séries temporelles (clé de partition par équipement/capteur, clustering par timestamp).
- **Haute volumétrie** : scalabilité linéaire horizontale — chaque nœud ajouté augmente proportionnellement le débit. Pas de single point of failure (architecture peer-to-peer).
- **Disponibilité continue** : le facteur de réplication multi-nœuds garantit la continuité de service même en cas de panne matérielle.
- **Souveraineté des données** : déploiement on-premise en environnement air-gapped. Les données industrielles ne quittent jamais le périmètre de l'entreprise.

### 2.2 Parties prenantes

| Partie prenante | Rôle | Responsabilités |
|---|---|---|
| DSI / Direction IT | Sponsor | Validation budget, gouvernance IT, arbitrages |
| Équipe Infrastructure | Opérations | Provisionnement serveurs RHEL 9, réseau, stockage |
| Équipe Base de données (DBA) | Administration | Configuration Cassandra, monitoring, backup, tuning |
| Équipe Sécurité (RSSI) | Conformité | Validation architecture sécurité, audit, PKI |
| Équipe Applicative / OT | Développement | Intégration applications SCADA/IoT, drivers Cassandra |
| Automaticiens / OT | Métier | Définition besoins capteurs, fréquences d'acquisition |
| Intégrateur / Prestataire | Conseil | Architecture, déploiement, transfert de compétences |
| Équipe Réseau | Infrastructure | Segmentation réseau, firewall, règles inter-nœuds |

### 2.3 Contraintes

| Contrainte | Description |
|---|---|
| **Air-gapped** | Aucun accès Internet en production. Installation, mises à jour et transfert de certificats entièrement offline. |
| **Haute disponibilité** | Tolérance à la perte d'au moins un nœud sans interruption de service. |
| **Sécurité renforcée** | Chiffrement en transit et au repos, authentification forte, durcissement OS, audit. |
| **Conformité réglementaire** | IEC 62443, RGPD, NIS2. |
| **Synchronisation temporelle** | Serveur NTP interne obligatoire (chrony). Skew < 10 ms entre tous les nœuds. |

---

## 3. Architecture applicative

### 3.1 Vue de contexte

> **Diagramme** : voir `diagrammes/c4-contexte.mmd`

Le cluster Cassandra est positionné comme le composant central de stockage de données dans l'architecture IoT/SCADA. Il reçoit les données des passerelles IoT (via CQL/TLS), les stocke selon un modèle time-series optimisé (TWCS), et les expose aux applications de lecture (dashboards, rapports, gestion d'alarmes).

**Acteurs principaux** :
- **Passerelle IoT** : collecte et normalise les données capteurs terrain (OPC-UA, Modbus), les insère dans Cassandra via le driver CQL.
- **Système SCADA/DCS** : alimente le cluster en données de process et alarmes.
- **Applications de lecture** : dashboards temps-réel, trending, rapports d'agrégats, export de données.
- **Administrateur** : opère le cluster via le bastion Ansible, supervise via Prometheus/Grafana.

### 3.2 Vue des containers

> **Diagramme** : voir `diagrammes/c4-container.mmd`

Le cluster est composé de 6 nœuds Cassandra répartis sur 3 racks (2 nœuds par rack). Chaque nœud exécute Cassandra 5.0 sur RHEL 9 avec OpenJDK 17. Les services support incluent Prometheus, Grafana, Medusa (backup) et le bastion Ansible.

### 3.3 Modèle de données

Le modèle de données suit l'approche **query-first** de Cassandra : une table par pattern d'accès, avec dénormalisation ciblée.

#### Keyspaces

| Keyspace | Contenu | Compaction | TTL |
|---|---|---|---|
| `iot_timeseries` | Mesures capteurs, agrégats pré-calculés | TWCS | 90 jours |
| `iot_alarms` | Alarmes actives, historique alarmes | TWCS / STCS | 365 jours |
| `iot_metadata` | Référentiel capteurs, configuration, seuils | LCS | Aucun |

Tous les keyspaces utilisent `NetworkTopologyStrategy` avec RF=3 :

```cql
CREATE KEYSPACE IF NOT EXISTS iot_timeseries
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_alarms
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_metadata
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};
```

#### Tables principales

**T1 — Lectures capteurs** (Q1 : dernière valeur, Q2 : historique par plage) :

```cql
CREATE TABLE iot_timeseries.sensor_readings (
    sensor_id    TEXT,
    day          DATE,
    ts           TIMESTAMP,
    value        DOUBLE,
    quality      SMALLINT,
    unit         TEXT STATIC,
    PRIMARY KEY ((sensor_id, day), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {
    'class': 'TimeWindowCompactionStrategy',
    'compaction_window_unit': 'DAYS',
    'compaction_window_size': 1
  }
  AND default_time_to_live = 7776000
  AND compression = {'class': 'LZ4Compressor'};
```

**T2 — Alarmes actives** (Q3) :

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
  AND compaction = {'class': 'SizeTieredCompactionStrategy'};
```

**T3 — Historique alarmes** (Q4) :

```cql
CREATE TABLE iot_alarms.alarm_history (
    equipment_id TEXT,
    month        TEXT,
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
  AND default_time_to_live = 31536000;
```

**T4 — Agrégats pré-calculés** (Q5) :

```cql
CREATE TABLE iot_timeseries.sensor_aggregates (
    sensor_id    TEXT,
    period       TEXT,
    granularity  TEXT,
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
  AND default_time_to_live = 31536000;
```

**T5 — Référentiel capteurs** (Q6) :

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
) WITH compaction = {'class': 'LeveledCompactionStrategy'};
```

#### Synthèse du modèle

```
iot_timeseries (TWCS)
├── sensor_readings       — T1 : données brutes capteurs
└── sensor_aggregates     — T4 : agrégats pré-calculés

iot_alarms (mixte)
├── active_alarms         — T2 : alarmes actives (STCS)
└── alarm_history         — T3 : historique alarmes (TWCS)

iot_metadata (LCS)
└── sensors               — T5 : référentiel capteurs
```

### 3.4 Flux de données

> **Diagramme** : voir `diagrammes/flux-donnees.mmd`

| Flux | Source | Destination | Protocole | Consistance |
|---|---|---|---|---|
| Ingestion capteurs | Passerelle IoT | `iot_timeseries.sensor_readings` | CQL/mTLS port 9042 | LOCAL_QUORUM |
| Ingestion alarmes | Système SCADA | `iot_alarms.active_alarms` | CQL/mTLS port 9042 | LOCAL_QUORUM |
| Lecture temps-réel | Dashboard | `iot_timeseries.sensor_readings` | CQL/mTLS port 9042 | LOCAL_QUORUM |
| Pré-calcul agrégats | Job agrégation | `iot_timeseries.sensor_aggregates` | CQL/mTLS port 9042 | LOCAL_QUORUM |
| Gossip inter-nœud | Nœud Cassandra | Nœud Cassandra | Gossip/mTLS port 7000 | — |
| Métriques monitoring | Nœud Cassandra | Prometheus | HTTP port 9103 | — |

**Niveau de consistance** : `LOCAL_QUORUM` systématique pour toutes les opérations de lecture et d'écriture. Avec RF=3 et un cluster de 6 nœuds, la charge est largement absorbable. La fiabilité des données industrielles prime sur la performance brute.

---

## 4. Architecture technique

### 4.1 Infrastructure — Vue d'ensemble

> **Diagramme** : voir `diagrammes/infra-reseau.mmd`

#### Inventaire matériel

| Rôle | Quantité | CPU | RAM | Stockage | Réseau |
|---|:---:|---|---|---|---|
| Cassandra Production | 6 | 16 cœurs | 64 Go | 4×1 To SSD JBOD + 1×200 Go SSD (commitlog) + 2×480 Go RAID 1 (OS) | 2×10 GbE |
| Cassandra Pré-production | 3 | 16 cœurs | 64 Go | 2×1 To SSD + 1×200 Go SSD (commitlog) + 2×480 Go RAID 1 (OS) | 2×10 GbE |
| Monitoring (Prometheus/Grafana) | 1 | 4 cœurs | 16 Go | 1×500 Go SSD | 1×10 GbE |
| Bastion Ansible / Dépôt miroir | 1 | 4 cœurs | 16 Go | 1×1 To SSD | 1×10 GbE |
| Serveur NTP interne | 1 | mutualisé | — | — | — |
| NAS backup | 1 | existant/dédié | — | 10 To+ | 1×10 GbE |
| **Total serveurs dédiés** | **12** | | | | |

### 4.2 Architecture réseau

#### Segmentation VLAN

| VLAN | Sous-réseau | Usage | Ports autorisés |
|---|---|---|---|
| **Inter-nœud** | 10.10.1.0/24 | Communication Gossip entre nœuds Cassandra | TCP 7000 (mTLS) |
| **Client** | 10.10.2.0/24 | Accès CQL depuis passerelles IoT et applications | TCP 9042 (mTLS) |
| **Management** | 10.10.3.0/24 | SSH, JMX, monitoring, NTP | TCP 22, 7199, 9103 ; UDP 123 |

**Principes** :
- Firewall inter-VLAN avec ACL L3/L4 (pas d'inspection DPI sur le trafic inter-nœud — déjà chiffré mTLS).
- `listen_address` : IP sur le VLAN inter-nœud.
- `rpc_address` : IP sur le VLAN client.
- Latence inter-nœuds cible : < 1 ms, maximum tolérable : < 5 ms.
- Bande passante : 10 GbE minimum.

#### Matrice de flux réseau

| Port | Protocole | Direction | Usage | VLAN |
|---|---|---|---|---|
| 7000 | TCP | Inter-nœud ↔ Inter-nœud | Gossip + streaming (mTLS) | Inter-nœud |
| 9042 | TCP | Client → nœud | CQL natif (mTLS) | Client |
| 7199 | TCP | Management → nœud | JMX (LOCAL_JMX ou SSL) | Management |
| 9103 | TCP | Monitoring → nœud | Prometheus JMX Exporter | Management |
| 22 | TCP | Bastion → nœud | SSH (administration Ansible) | Management |
| 123 | UDP | Nœud → NTP | Synchronisation horaire chrony | Management |

### 4.3 Architecture de stockage

**Principe fondamental** : pas de RAID sur les données Cassandra. La réplication applicative (RF=3) assure la redondance. Le RAID ajouterait un overhead inutile.

#### Séparation des volumes (par nœud)

| Volume | Point de montage | Taille | Contenu | Exigence I/O |
|---|---|---|---|---|
| OS | `/` | 2×480 Go RAID 1 | RHEL 9, binaires Cassandra | Faible |
| Commitlog | `/var/lib/cassandra/commitlog` | 1×200 Go SSD dédié | Write-ahead log | **Critique** — écritures synchrones |
| Données | `/var/lib/cassandra/data` | 4×1 To SSD JBOD | SSTables | Élevé — lectures et compactions |
| Hints | `/var/lib/cassandra/hints` | Partage disque OS | Hints de replay | Modéré, par rafales |
| Saved caches | `/var/lib/cassandra/saved_caches` | Partage disque OS | Caches sérialisés | Faible |

**Le commitlog DOIT résider sur un disque physique distinct des données.** Partager le disque provoque des latences d'écriture imprévisibles pendant les compactions.

Tous les volumes de données sont chiffrés via LUKS2 (cf. §5.3).

### 4.4 Dimensionnement

#### Caractérisation du workload

| Caractéristique | Valeur |
|---|---|
| Ratio écriture/lecture | ~90% / 10% |
| Taille des mutations | 50–500 octets par mesure |
| Ingestion | Continue 24/7 |
| Accès lecture | Requêtes par capteur sur fenêtre temporelle récente |
| Rétention | TTL 90 jours (time-series), 365 jours (alarmes) |

#### Configuration JVM

| Paramètre | Valeur | Justification |
|---|---|---|
| Xmx / Xms | 8 Go | Identique min/max. Ne jamais dépasser 16 Go. |
| GC | G1GC (défaut Cassandra 5.0) | Pauses GC prévisibles |
| Page cache OS | ~56 Go (64 Go RAM - 8 Go heap) | Critique pour les performances de lecture |

**Règle** : la heap JVM doit rester entre 8 et 16 Go, indépendamment de la RAM totale. Le reste sert au page cache Linux.

#### Configuration Cassandra clé

| Paramètre | Valeur |
|---|---|
| `cluster_name` | À définir par le client |
| `num_tokens` | 4–8 |
| `allocate_tokens_for_local_replication_factor` | 3 |
| `endpoint_snitch` | `GossipingPropertyFileSnitch` |
| `listen_address` | IP VLAN inter-nœud |
| `rpc_address` | IP VLAN client |
| `seeds` | 1 nœud seed par rack (3 seeds) |
| `commitlog_sync` | `periodic` (défaut) |
| `commitlog_sync_period` | 10000 ms (défaut) |
| `memtable_flush_writers` | Nombre de disques de données (4) |
| `concurrent_compactors` | 2–4 (selon CPU) |
| `read_request_timeout` | 5000 ms |
| `write_request_timeout` | 2000 ms |

#### Optimisations OS (RHEL 9)

| Paramètre | Valeur | Justification |
|---|---|---|
| `vm.swappiness` | 1 | Minimiser le swap |
| `transparent_hugepage` | never | Impact négatif prouvé sur Cassandra |
| `nofile` | 65535 | Limites de fichiers ouverts |
| `nproc` | 32768 | Limites de processus |
| `memlock` | unlimited | Verrouillage mémoire JVM |
| `read_ahead_kb` | 4 (SSD) | Optimisation pour accès aléatoire |

---

## 5. Architecture de sécurité

> **Diagramme** : voir `diagrammes/securite.mmd`

### 5.1 Chiffrement en transit — mTLS

#### Inter-nœud

Configuration `cassandra.yaml` :

```yaml
server_encryption_options:
  internode_encryption: all
  enable_legacy_ssl_storage_port: false
  keystore: /etc/cassandra/ssl/keystore.p12
  keystore_password: <Ansible Vault>
  truststore: /etc/cassandra/ssl/truststore.p12
  truststore_password: <Ansible Vault>
  require_client_auth: true
  protocol: TLSv1.3
  accepted_protocols:
    - TLSv1.3
    - TLSv1.2
  cipher_suites:
    - TLS_AES_256_GCM_SHA384
    - TLS_AES_128_GCM_SHA256
```

#### Client-nœud

```yaml
client_encryption_options:
  enabled: true
  optional: false
  keystore: /etc/cassandra/ssl/keystore.p12
  keystore_password: <Ansible Vault>
  truststore: /etc/cassandra/ssl/truststore.p12
  truststore_password: <Ansible Vault>
  require_client_auth: true
  protocol: TLSv1.3
  accepted_protocols:
    - TLSv1.3
    - TLSv1.2
  cipher_suites:
    - TLS_AES_256_GCM_SHA384
    - TLS_AES_128_GCM_SHA256
```

**Hot-reload** : Cassandra 5.0 recharge automatiquement les certificats (polling périodique) ou sur commande `nodetool reloadssl`.

### 5.2 Authentification et autorisation

| Paramètre | Valeur |
|---|---|
| `authenticator` | `PasswordAuthenticator` |
| `authorizer` | `CassandraAuthorizer` |
| `role_manager` | `CassandraRoleManager` |
| `system_auth` RF | 3 |

**Politique de comptes** :
- Création d'un superutilisateur dédié avec mot de passe ≥ 16 caractères.
- Désactivation du compte `cassandra` par défaut : `ALTER ROLE cassandra WITH PASSWORD='<random>' AND LOGIN=false`.
- Comptes applicatifs avec moindre privilège (un rôle par application, accès limité aux keyspaces nécessaires).
- Rotation trimestrielle des mots de passe (automatisée via Ansible Vault).

**JMX** :
- `LOCAL_JMX=yes` dans `cassandra-env.sh` (accès local uniquement).
- Si accès distant requis : authentification JMX + SSL obligatoire.
- Port 7199 restreint au VLAN management.

### 5.3 Chiffrement au repos — LUKS

| Paramètre | Valeur |
|---|---|
| Format | LUKS2 |
| Algorithme | `aes-xts-plain64` |
| Taille de clé | 512 bits |
| Volumes chiffrés | `data_file_directories`, `commitlog_directory`, `saved_caches_directory`, swap |
| Déverrouillage | Clevis + Tang server interne (ou TPM 2.0) |
| Escrow | Sauvegarde des clés LUKS dans coffre-fort physique (2 sites distincts) |
| Header backup | `cryptsetup luksHeaderBackup` sur chaque volume |

**Overhead I/O estimé** : 5–15% selon le matériel (accélération AES-NI).

> **ALERTE** : La perte des clés LUKS entraîne une perte irréversible des données. Le processus d'escrow est un prérequis absolu.

### 5.4 Durcissement OS — CIS Benchmark Level 1

Application du profil CIS Level 1 Server via `oscap` (OpenSCAP) avec le `scap-security-guide` natif RHEL 9.

**Exceptions Cassandra documentées** :
- `nofile` / `nproc` / `memlock` : limites élevées requises.
- Transparent Huge Pages : désactivé (contraire à certaines recommandations CIS).
- Ports ouverts : 7000, 9042, 7199, 9103.
- SELinux : politique custom pour les répertoires Cassandra.

**Contrôles complémentaires** :
- `auditd` : règles d'audit sur les fichiers de configuration Cassandra et les keystores.
- Bannière de connexion SSH conforme IEC 62443.
- Désactivation des services inutiles (`postfix`, `cups`, etc.).
- SELinux en mode `enforcing` avec politique custom.

### 5.5 PKI interne

| Élément | Spécification |
|---|---|
| CA racine | RSA 4096 bits (ou EC P-384), validité 10 ans, stockée hors-ligne |
| CA intermédiaire | RSA 4096 bits (ou EC P-384), validité 5 ans, émission courante |
| Certificats serveur/client | RSA 2048 bits min. (ou EC P-256), validité 1 an |
| Format keystore | PKCS12 |
| Distribution | Ansible (playbooks dédiés) |
| Registre | Fichier CSV avec dates d'expiration, alerte 30 jours avant |

**Processus de renouvellement** :
1. Génération des nouveaux certificats sur le bastion (CA intermédiaire).
2. Déploiement des keystores/truststores via Ansible.
3. Hot-reload : `nodetool reloadssl` (pas de redémarrage).
4. Vérification post-déploiement.

### 5.6 Audit et traçabilité

#### Audit logging Cassandra

```yaml
audit_logging_options:
  enabled: true
  logger:
    - class_name: FileAuditLogger
  included_categories: AUTH, DCL, DDL, DML, QUERY
  excluded_keyspaces: system, system_schema, system_distributed, system_virtual_schema
```

**Événements critiques surveillés** :
- Tentatives de login échouées (brute force).
- Opérations DDL (CREATE, ALTER, DROP).
- Opérations DCL (GRANT, REVOKE).
- Connexions depuis des IP non attendues.

#### Audit OS

- `auditd` RHEL 9 : accès fichiers de configuration, commandes privilégiées, connexions SSH.
- Centralisation via `rsyslog` vers un serveur de logs interne.
- Intégration au SIEM existant si disponible.

---

## 6. Architecture de déploiement

> **Diagramme** : voir `diagrammes/deploiement.mmd`

### 6.1 Environnement air-gapped — Processus d'approvisionnement

```
Internet → Poste de build → Média chiffré (USB/DVD) → Dépôt miroir interne → Nœuds
```

**Étapes** :
1. **Poste de build** (connecté Internet) : téléchargement des RPM RHEL 9 (`java-17-openjdk`, dépendances), RPM Cassandra 5.0, binaires Prometheus/Grafana, JMX Exporter, node_exporter, Python + Medusa.
2. **Création du dépôt** : `createrepo` pour constituer le dépôt YUM local.
3. **Transfert** : copie sur média amovible chiffré avec vérification SHA256.
4. **Import** : chargement sur le bastion / serveur de dépôt miroir interne.
5. **Configuration nœuds** : fichiers `.repo` pointant vers le miroir interne.
6. **Installation** : `dnf install` depuis le miroir.

### 6.2 Automatisation Ansible

**Architecture des playbooks** :

| Rôle Ansible | Fonction |
|---|---|
| `rhel9-base` | Configuration OS de base, chrony, limites système, THP, swap |
| `cassandra` | Installation Cassandra via RPM, configuration `cassandra.yaml`, unit systemd |
| `durcissement-cis` | Application CIS Level 1 via OpenSCAP, exceptions Cassandra |
| `mtls` | Déploiement keystores/truststores PKCS12, configuration TLS |
| `luks` | Chiffrement des volumes de données via LUKS2 |
| `monitoring` | Installation JMX Exporter (agent Java), node_exporter |
| `medusa` | Installation Medusa (Python offline), configuration backup |

**Principe d'idempotence** : les playbooks sont identiques entre production et pré-production. Seul l'inventaire Ansible change. Cela garantit que la pré-production est un miroir fidèle de la production.

**Gestion des secrets** : toutes les variables sensibles (mots de passe, keystores) chiffrées via Ansible Vault. Clé Vault stockée séparément du dépôt de code.

### 6.3 Environnements

| Environnement | Nœuds | Infrastructure | Usage |
|---|:---:|---|---|
| **Production** | 6 | Serveurs physiques dédiés | Workload réel |
| **Pré-production** | 3 | Serveurs physiques (identiques prod) | Validation patches, tests de charge, dry-run backups, tests durcissement |
| **Développement** | 1–3 | VMs sur hyperviseur existant | Développement modèle de données, tests fonctionnels |

**Réseau** : chaque environnement sur un VLAN distinct, aucune connectivité entre production et non-production.

**Promotion** : prod ← preprod ← dev. Mêmes playbooks Ansible, seul l'inventaire change.

---

## 7. Exploitation

### 7.1 Monitoring

**Stack** : Prometheus + Grafana + Alertmanager (déploiement air-gapped).

**Architecture** :
- 1 serveur monitoring (4 vCPU, 16 Go RAM, 500 Go SSD).
- JMX Exporter (agent Java) sur chaque nœud Cassandra (port 9103).
- node_exporter sur chaque nœud pour les métriques OS.
- Rétention Prometheus : 30–90 jours.

#### Métriques critiques et seuils d'alerte

| Catégorie | Métrique | Seuil d'alerte |
|---|---|---|
| Latence CQL | `ReadLatency` p99 | > 10 ms |
| Latence CQL | `WriteLatency` p99 | > 5 ms |
| Compaction | `PendingCompactions` | > 50 |
| GC JVM | `GCPauseMillis` | > 500 ms |
| Heap JVM | `HeapMemoryUsage` | > 85% |
| Disque | Utilisation par volume | > 50% |
| Disque | Latence I/O | > 5 ms |
| Thread pools | `PendingTasks` (pools critiques) | > 0 |
| Gossip | `DownEndpoints` | Tout nœud DOWN |
| Hints | `TotalHintsInProgress` | > 0 |
| Tombstones | `TombstoneScannedHistogram` | > 1000 par lecture |
| NTP | Skew (node_exporter) | > 10 ms |
| Certificats TLS | Jours avant expiration | < 30 jours |

### 7.2 Backup et restauration

**Outil** : Cassandra Medusa en mode `local` storage.

| Paramètre | Valeur |
|---|---|
| Backend | `local` (point de montage NFS ou répertoire local) |
| Fréquence | Quotidien (backup différentiel) |
| Rétention | 7 quotidiens + 4 hebdomadaires |
| Copie secondaire | `rsync` vers NAS de backup (obligatoire) |
| Vérification | `medusa verify` après chaque backup |
| Test de restauration | Mensuel en pré-production |

**Processus de backup** :
1. `medusa backup --backup-name=<date>` (orchestre flush + snapshot + copie).
2. `rsync` des backups vers le NAS.
3. `medusa purge` (suppression au-delà de la rétention).
4. `medusa verify` (validation d'intégrité).

**RTO / RPO** :
- **RPO** : 24h (dernier backup quotidien).
- **RTO** : à mesurer lors des tests de restauration en pré-production. Documenter le temps mesuré.

### 7.3 PRA / PCA

#### Plan de Continuité d'Activité (PCA)

| Scénario | Impact | Réponse |
|---|---|---|
| Perte d'1 nœud | Aucune interruption | Cluster tolère avec LOCAL_QUORUM (5 nœuds restants). Remplacement planifié. |
| Perte d'1 rack (2 nœuds) | Aucune interruption | 4 nœuds restants maintiennent le quorum. Remplacement prioritaire. |
| Perte de 2 nœuds sur 2 racks différents | Mode dégradé possible | Selon distribution des tokens. Alerte critique, intervention immédiate. |

**Spare matériel** : un serveur de remplacement pré-provisionné (RHEL 9 installé, playbook Ansible prêt) disponible sur site. Délai air-gapped incompatible avec commande urgente.

#### Plan de Reprise d'Activité (PRA)

| Scénario | Stratégie |
|---|---|
| Perte d'un nœud | Remplacement via `nodetool removenode` + provisionnement Ansible du nouveau nœud + bootstrap. |
| Corruption de données | `nodetool repair` pour réconcilier depuis les réplicas. Si corruption globale : restauration Medusa. |
| Perte complète du cluster | Restauration complète depuis les backups Medusa + NAS. |

### 7.4 Procédures d'exploitation

| Procédure | Fréquence | Outil |
|---|---|---|
| Repair (`nodetool repair`) | Quotidien | Cron job automatisé |
| Backup Medusa | Quotidien | Cron job automatisé |
| Vérification intégrité SSTables (`nodetool verify`) | Hebdomadaire | Cron job |
| Test de restauration backup | Mensuel (minimum trimestriel) | Manuel en préprod |
| Renouvellement certificats TLS | Annuel (alerte à J-30) | Ansible + `nodetool reloadssl` |
| Rotation mots de passe Cassandra | Trimestriel | Ansible Vault |
| Mise à jour sécurité (patches CVE) | Mensuel (SLA 72h pour CVE critiques) | Dépôt miroir + validation préprod |
| Rolling update Cassandra | Selon releases | Ansible playbook dédié |
| Scan conformité CIS | Trimestriel | OpenSCAP |
| Audit des comptes Cassandra | Trimestriel | `SELECT role, login FROM system_auth.roles` |
| Mise à jour dépôt miroir | Mensuel | Processus bastion |

### 7.5 Maintenance rolling

**Procédure de rolling restart** (mise à jour Cassandra, changement de configuration) :
1. Vérifier la santé du cluster (`nodetool status`, tous les nœuds `UN`).
2. Arrêter un nœud (`nodetool drain` puis `systemctl stop cassandra`).
3. Appliquer la modification (update RPM, changement de configuration).
4. Démarrer le nœud (`systemctl start cassandra`).
5. Attendre que le nœud rejoigne le cluster et que les hints soient rejouées.
6. Vérifier la santé du nœud (`nodetool status`, `nodetool info`).
7. Passer au nœud suivant.

**Automatisation** : playbook Ansible de rolling update avec vérification de santé entre chaque nœud.

---

## 8. Matrice de conformité

### 8.1 IEC 62443 — Cybersécurité des systèmes industriels

| Exigence IEC 62443 | Mesure implémentée | Statut |
|---|---|---|
| **Zones et conduits** (3-2) | 3 VLANs (inter-nœud, client, management) + firewall inter-VLAN | ✅ Conforme |
| **Identification et authentification** (3-3 SR 1.1) | PasswordAuthenticator, comptes dédiés, moindre privilège | ✅ Conforme |
| **Contrôle d'accès** (3-3 SR 2.1) | CassandraAuthorizer, rôles par application | ✅ Conforme |
| **Intégrité des communications** (3-3 SR 3.1) | mTLS complet (inter-nœud + client-nœud), TLSv1.3 | ✅ Conforme |
| **Confidentialité des données** (3-3 SR 4.1) | LUKS chiffrement au repos, mTLS en transit | ✅ Conforme |
| **Journalisation des événements** (3-3 SR 6.1) | Audit logging Cassandra + auditd RHEL + rsyslog | ✅ Conforme |
| **Durcissement** (3-3 SR 7.1) | CIS Level 1, SELinux enforcing, services désactivés | ✅ Conforme |
| **Disponibilité** (3-3 SR 7.6) | Cluster 6N RF=3, maintenance rolling, backup Medusa | ✅ Conforme |
| **Gestion des patches** (2-4 SPE 2) | Dépôt miroir, veille CVE, SLA de transfert | ⚠️ Partiel (délai air-gap) |

**Niveau de sécurité cible** : SL2–SL3 selon les fonctions.

### 8.2 RGPD

| Exigence RGPD | Mesure implémentée | Statut |
|---|---|---|
| **Art. 32 — Mesures techniques** | Chiffrement transit (mTLS) + repos (LUKS), contrôle d'accès | ✅ Conforme |
| **Art. 17 — Droit à l'effacement** | TTL natif Cassandra + compaction TWCS. Purge effective documentée (gc_grace_seconds). | ✅ Conforme |
| **Art. 30 — Registre des traitements** | Documentation des keyspaces, tables, données stockées | ✅ À formaliser |
| **Art. 33 — Notification violation** | Audit logging, monitoring d'anomalies | ⚠️ Dépend du SIEM client |

**Note** : le RGPD s'applique si des données à caractère personnel sont stockées (identifiants opérateurs, logs d'accès). La politique de TTL et la purge TWCS garantissent la suppression effective dans les délais configurés.

### 8.3 NIS2

| Exigence NIS2 | Mesure implémentée | Statut |
|---|---|---|
| **Gestion des risques** (Art. 21) | Analyse de risques formalisée (cf. §9) | ✅ Conforme |
| **Sécurité de la chaîne d'approvisionnement** | Dépôt miroir avec vérification SHA256, air-gapped | ✅ Conforme |
| **Chiffrement** (Art. 21-2h) | mTLS + LUKS | ✅ Conforme |
| **Continuité d'activité** | PCA/PRA documenté, backup Medusa, cluster HA | ✅ Conforme |
| **Gestion des incidents** (Art. 23) | Audit logging, monitoring, alerting Prometheus | ⚠️ Dépend du SIEM client |
| **Gestion des vulnérabilités** | Veille CVE, dépôt miroir, SLA de patching | ⚠️ Partiel (délai air-gap) |

---

## 9. Risques et mitigations

### 9.1 Synthèse des risques

| ID | Risque | Prob. | Impact | Criticité | Mitigation principale |
|---|---|:---:|:---:|:---:|---|
| **RS-02** | Expiration silencieuse des certificats TLS | 3 | 4 | **Critique (12)** | Registre certificats, alertes 30j, hot-reload |
| **RO-01** | Manque de compétences Cassandra | 3 | 3 | **Élevée (9)** | Formation avant déploiement, 2 référents |
| **RS-07** | CVE non patchées (délai air-gap) | 3 | 3 | **Élevée (9)** | Veille CVE, SLA transfert dépôt miroir |
| **RO-05** | SELinux bloquant Cassandra | 3 | 3 | **Élevée (9)** | Politique custom testée en préprod |
| **RT-04** | Dérive synchronisation NTP | 2 | 4 | **Élevée (8)** | Serveur NTP interne + monitoring skew |
| **RS-03** | Compte cassandra par défaut actif | 2 | 4 | **Élevée (8)** | Désactivation automatisée Ansible |
| **RO-03** | Échec restauration backup Medusa | 2 | 4 | **Élevée (8)** | Test restauration trimestriel |
| **RT-01** | Panne d'un nœud Cassandra | 3 | 2 | **Moyenne (6)** | Architecture 6N/3R, spare matériel |
| **RT-06** | Tombstones excessives | 2 | 3 | **Moyenne (6)** | Interdiction DELETE, TTL exclusif |
| **RT-08** | Pauses GC (heap oversizée) | 2 | 3 | **Moyenne (6)** | Heap 8–16 Go, monitoring GC |
| **RS-06** | Credentials en clair dans Ansible | 2 | 3 | **Moyenne (6)** | Ansible Vault obligatoire |
| **RO-02** | Rolling update complexe en air-gap | 3 | 2 | **Moyenne (6)** | Playbook Ansible dédié |

### 9.2 Actions prioritaires

#### Criticité CRITIQUE (score ≥ 12)

| Risque | Action immédiate |
|---|---|
| **RS-02** — Expiration certificats TLS | Mettre en place le registre des certificats et les alertes de renouvellement AVANT le déploiement production. Tester le hot-reload en préprod. |

#### Criticité ÉLEVÉE (score 8–9)

| Risque | Action prioritaire |
|---|---|
| **RO-01** — Manque de compétences | Formation Cassandra AVANT le déploiement. Budget formation bloqué. |
| **RS-07** — CVE non patchées | Formaliser le processus veille + transfert patches. SLA par sévérité. |
| **RO-05** — SELinux | Politique SELinux custom en préprod. Pas de déploiement prod sans validation. |
| **RT-04** — Dérive NTP | Serveur NTP interne déployé et validé AVANT le cluster. NTP secondaire prévu. |
| **RS-03** — Compte par défaut | Désactivation intégrée au playbook Ansible d'installation. |
| **RO-03** — Échec restauration | Premier test de restauration dès la mise en service de la préprod. |

---

## 10. Annexes

### 10.1 Index des ADR (Architecture Decision Records)

| ADR | Décision | Justification résumée |
|---|---|---|
| ADR-001 | 6 nœuds, RF=3, 3 racks (2+2+2) | Symétrie parfaite, maintenance rolling confortable |
| ADR-002 | RPM via dépôt miroir interne | Intégration RHEL native, traçabilité, mises à jour reproductibles |
| ADR-003 | TWCS (compaction) | Alignement workload time-series, purge TTL efficace |
| ADR-004 | OpenJDK 17 RHEL 9 | Support Red Hat, intégration native, zéro artefact supplémentaire |
| ADR-005 | Ansible offline | Reproductibilité, idempotence, rolling updates |
| ADR-006 | PasswordAuthenticator | Autonomie air-gapped, comptes M2M, zéro dépendance |
| ADR-007 | mTLS complet | Conformité IEC 62443 SL3, NIS2, defense in depth |
| ADR-008 | LUKS2 | Mature, transparent, couverture complète, compatible FIPS |
| ADR-009 | CIS Benchmark Level 1 | Équilibre sécurité/opérabilité, profil natif RHEL 9 |
| ADR-010 | PKI manuelle (OpenSSL + Ansible) | Proportionné au périmètre (6 nœuds). Réévaluer si élargissement. |
| ADR-011 | Prometheus + Grafana | Standard Cassandra, léger, air-gapped natif |
| ADR-012 | Medusa (local) + copie NAS | Orchestration cluster, catalogue, restauration granulaire |
| ADR-013 | Partition capteur+jour, multi-keyspace | Taille partition maîtrisée, gestion opérationnelle fine |
| ADR-014 | LOCAL_QUORUM systématique | Fiabilité industrielle, cluster 6N absorbe la charge |

### 10.2 Index des diagrammes

| Diagramme | Fichier | Description |
|---|---|---|
| Contexte C4 | `diagrammes/c4-contexte.mmd` | Vue de contexte — acteurs et systèmes externes |
| Containers C4 | `diagrammes/c4-container.mmd` | Vue des containers — cluster 6N + services support |
| Infrastructure réseau | `diagrammes/infra-reseau.mmd` | Segmentation VLAN, adressage, flux réseau |
| Flux de données | `diagrammes/flux-donnees.mmd` | Chaîne d'ingestion terrain → Cassandra → lecture |
| Architecture de sécurité | `diagrammes/securite.mmd` | Zones et conduits IEC 62443, mesures de sécurité |
| Déploiement air-gapped | `diagrammes/deploiement.mmd` | Processus de déploiement offline, rôles Ansible |

### 10.3 Glossaire

| Terme | Définition |
|---|---|
| **Air-gapped** | Environnement sans aucune connexion Internet |
| **CIS** | Center for Internet Security — organisme publiant des benchmarks de durcissement |
| **CQL** | Cassandra Query Language — langage de requête natif de Cassandra |
| **JBOD** | Just a Bunch Of Disks — disques présentés individuellement sans RAID |
| **LUKS** | Linux Unified Key Setup — standard de chiffrement de disque sous Linux |
| **mTLS** | Mutual TLS — authentification mutuelle par certificat client et serveur |
| **NTS** | NetworkTopologyStrategy — stratégie de réplication Cassandra tenant compte de la topologie |
| **OPC-UA** | Open Platform Communications Unified Architecture — protocole de communication industriel |
| **PKI** | Public Key Infrastructure — infrastructure de gestion de clés et certificats |
| **RF** | Replication Factor — nombre de copies de chaque donnée dans le cluster |
| **RPO** | Recovery Point Objective — perte de données maximale tolérée |
| **RTO** | Recovery Time Objective — durée maximale d'interruption tolérée |
| **SCADA** | Supervisory Control and Data Acquisition — système de supervision industrielle |
| **SPOF** | Single Point Of Failure — point de défaillance unique |
| **SSTable** | Sorted Strings Table — format de fichier de stockage immutable de Cassandra |
| **TWCS** | TimeWindowCompactionStrategy — stratégie de compaction pour les données time-series |

### 10.4 Consolidation des alertes

| Réf. | Alerte | Source |
|---|---|---|
| ALERTE-01 | Chiffrement TLS dès le jour 1 (pas de reconfiguration post-déploiement) | contexte-metier |
| ALERTE-02 | Configuration des racks immutable après premier démarrage | contexte-metier |
| ALERTE-03 | SELinux enforcing par défaut sur RHEL 9 — préparer la politique custom | contexte-metier |
| ALERTE-04 | Synchronisation NTP critique — serveur interne obligatoire | contexte-metier |
| SEC-ALERTE-01 | Chiffrement dès le jour 1 | options-securite |
| SEC-ALERTE-02 | Escrow des clés LUKS — perte = perte irréversible des données | options-securite |
| SEC-ALERTE-03 | Test du profil de durcissement en préprod avant production | options-securite |
| SEC-ALERTE-04 | Monitoring des dates d'expiration des certificats TLS | options-securite |
| SEC-ALERTE-06 | Désactivation du compte `cassandra` par défaut | options-securite |
| SEC-ALERTE-07 | JMX — surface d'attaque critique, LOCAL_JMX=yes | options-securite |
| INFRA-ALERTE-02 | Pas de RAID sur les données Cassandra | options-infra |
| INFRA-ALERTE-03 | Séparation commitlog sur disque physique dédié | options-infra |
| INFRA-ALERTE-07 | Backup ≠ réplication — backups indispensables | options-infra |
| INFRA-ALERTE-08 | Test de restauration obligatoire (trimestriel minimum) | options-infra |
| DATA-ALERTE-01 | TTL homogène obligatoire par table TWCS | options-donnees |
| DATA-ALERTE-02 | Agrégats pré-calculés — pas d'agrégation à la volée | options-donnees |
| DATA-ALERTE-06 | Anti-pattern DELETE sur tables time-series | options-donnees |
