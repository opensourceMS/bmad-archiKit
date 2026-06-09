---
title: "High Level Design — Cassandra RHEL 9"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-hld-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# High Level Design — Apache Cassandra 5.0 sur RHEL 9

## 1. Vue d'ensemble de la solution

### 1.1 Objectif

Déployer un cluster Apache Cassandra 5.0 en environnement industriel air-gapped pour le stockage et la restitution de données IoT/SCADA (séries temporelles, alarmes, référentiel capteurs). La solution garantit la haute disponibilité, la sécurité renforcée et la souveraineté des données on-premise.

### 1.2 Décisions structurantes

| Axe | Décision | Référence |
|---|---|---|
| Topologie | 6 nœuds, RF=3, 3 racks (2+2+2) | options-solution §1 |
| OS | RHEL 9, durci CIS Benchmark L1 | contexte-metier §3 |
| JDK | OpenJDK 17 (packages RHEL 9) | options-solution §4 |
| Installation | RPM via dépôt miroir YUM interne | options-solution §2 |
| Compaction | TimeWindowCompactionStrategy (TWCS) | options-solution §3 |
| Chiffrement transit | mTLS inter-nœud + client-nœud (TLS 1.3) | contexte-metier §3.2 |
| Chiffrement repos | LUKS sur tous les volumes de données | contexte-metier §4.2 |
| Déploiement | Ansible offline (playbooks + artefacts embarqués) | options-solution §5 |
| Monitoring | Prometheus + Grafana + JMX Exporter | options-infra §4 |
| Backup | Cassandra Medusa (backend local) + copie NAS | options-infra §5 |
| Consistance | LOCAL_QUORUM systématique | options-donnees §4 |
| Modèle de données | Multi-keyspace par type, partitionnement capteur+jour | options-donnees §1–2 |

### 1.3 Périmètre

```
┌─────────────────────────────────────────────────────────┐
│                    PÉRIMÈTRE HLD                        │
├─────────────────────────────────────────────────────────┤
│  ✓ Cluster Cassandra 5.0 (prod + preprod)               │
│  ✓ Infrastructure serveurs, stockage, réseau            │
│  ✓ Sécurité (mTLS, LUKS, CIS L1, RBAC)                 │
│  ✓ Monitoring (Prometheus/Grafana)                      │
│  ✓ Backup/Restore (Medusa)                              │
│  ✓ Modèle de données IoT/SCADA                         │
│  ✓ Déploiement automatisé (Ansible)                     │
│  ✗ Applications clientes (hors périmètre)               │
│  ✗ Infrastructure réseau existante (switches, FW)       │
│  ✗ PKI interne (prérequis fourni par le client)         │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Architecture logique

### 2.1 Composants

![Architecture logique](diagrammes/architecture-logique.md)

```mermaid
graph TB
    subgraph "Couche Applicative"
        SCADA["Applications SCADA/MES"]
        IOT["Gateways IoT<br/>(collecte capteurs)"]
        DASH["Dashboards<br/>(visualisation)"]
    end

    subgraph "Couche Accès"
        CQL["Port CQL 9042<br/>(TLS 1.3)"]
    end

    subgraph "Couche Données — Cassandra 5.0"
        direction LR
        KS_TS["iot_timeseries<br/>(TWCS, TTL 90j)"]
        KS_AL["iot_alarms<br/>(TWCS, TTL 365j)"]
        KS_MD["iot_metadata<br/>(LCS, persistant)"]
    end

    subgraph "Couche Opérations"
        ANS["Ansible<br/>(déploiement)"]
        PROM["Prometheus<br/>(métriques)"]
        GRAF["Grafana<br/>(dashboards ops)"]
        MED["Medusa<br/>(backup)"]
    end

    subgraph "Couche Infrastructure"
        RHEL["RHEL 9<br/>(CIS L1)"]
        LUKS_V["LUKS<br/>(chiffrement disque)"]
        NTP["Chrony<br/>(NTP interne)"]
    end

    IOT -->|INSERT| CQL
    SCADA -->|SELECT/INSERT| CQL
    DASH -->|SELECT| CQL
    CQL --> KS_TS
    CQL --> KS_AL
    CQL --> KS_MD
    PROM -->|scrape :9103| KS_TS
    GRAF --> PROM
    MED -->|snapshot + copie| KS_TS
    ANS -->|SSH| RHEL
```

### 2.2 Interactions entre composants

| Source | Destination | Protocole | Port | Description |
|---|---|---|---|---|
| Gateways IoT | Cassandra | CQL/TLS | 9042 | Ingestion mesures capteurs |
| Applications SCADA | Cassandra | CQL/TLS | 9042 | Lecture/écriture alarmes, données process |
| Dashboards | Cassandra | CQL/TLS | 9042 | Requêtes lecture trending/synoptique |
| Cassandra nœud | Cassandra nœud | Gossip/mTLS | 7000 | Communication inter-nœuds (gossip, streaming) |
| Prometheus | Cassandra (JMX Exporter) | HTTP | 9103 | Collecte métriques JVM/Cassandra |
| Prometheus | Cassandra (node_exporter) | HTTP | 9100 | Collecte métriques OS |
| Grafana | Prometheus | HTTP | 9090 | Requêtes PromQL |
| Ansible (bastion) | Cassandra nœuds | SSH | 22 | Déploiement, configuration, rolling restart |
| Medusa | Cassandra nœuds | SSH + nodetool | 22, 7199 | Orchestration backup/restore |
| Cassandra nœuds | NTP interne | NTP/UDP | 123 | Synchronisation horaire |

---

## 3. Architecture physique

### 3.1 Topologie du cluster

![Topologie cluster](diagrammes/topologie-cluster.md)

```mermaid
graph TB
    subgraph DC1["Datacenter dc1"]
        subgraph RACK1["Rack 1"]
            N1["cass-prod-01<br/>16c / 64Go / 4×1To SSD"]
            N2["cass-prod-02<br/>16c / 64Go / 4×1To SSD"]
        end
        subgraph RACK2["Rack 2"]
            N3["cass-prod-03<br/>16c / 64Go / 4×1To SSD"]
            N4["cass-prod-04<br/>16c / 64Go / 4×1To SSD"]
        end
        subgraph RACK3["Rack 3"]
            N5["cass-prod-05<br/>16c / 64Go / 4×1To SSD"]
            N6["cass-prod-06<br/>16c / 64Go / 4×1To SSD"]
        end
    end

    N1 <--> N3
    N3 <--> N5
    N5 <--> N1
    N2 <--> N4
    N4 <--> N6
    N6 <--> N2

    style RACK1 fill:#e8f5e9
    style RACK2 fill:#e3f2fd
    style RACK3 fill:#fff3e0
```

**Configuration cluster :**

| Paramètre | Valeur |
|---|---|
| `cluster_name` | `iot-cassandra-prod` |
| `num_tokens` | `8` |
| `endpoint_snitch` | `GossipingPropertyFileSnitch` |
| `allocate_tokens_for_local_replication_factor` | `3` |
| Réplication (`NetworkTopologyStrategy`) | `dc1: 3` |
| Consistance par défaut | `LOCAL_QUORUM` |

### 3.2 Dimensionnement par nœud (profil standard)

| Ressource | Spécification |
|---|---|
| CPU | 16 cœurs (Xeon Scalable / EPYC) |
| RAM | 64 Go DDR4/DDR5 ECC |
| Heap JVM | 8 Go (Xmx = Xms) |
| Stockage données | 4 × 1 To SSD SATA, JBOD (pas de RAID) |
| Stockage commitlog | 1 × 200 Go SSD dédié |
| Stockage OS | 2 × 480 Go SSD, RAID 1 |
| Réseau | 2 × 10 GbE (bonding actif/passif) |

> Tous les volumes données et commitlog sont chiffrés LUKS. Overhead I/O estimé : 5–15%.

### 3.3 Architecture réseau

![Architecture réseau](diagrammes/architecture-reseau.md)

```mermaid
graph LR
    subgraph VLAN_INTER["VLAN Inter-nœud<br/>(gossip mTLS)"]
        N1i["cass-01<br/>10.1.1.x"]
        N2i["cass-02"]
        N3i["cass-03"]
        N4i["cass-04"]
        N5i["cass-05"]
        N6i["cass-06"]
    end

    subgraph VLAN_CLIENT["VLAN Client<br/>(CQL TLS)"]
        N1c["cass-01<br/>10.2.1.x"]
        N6c["cass-06"]
        APP["Applications<br/>SCADA / IoT"]
    end

    subgraph VLAN_MGMT["VLAN Management<br/>(SSH, JMX, Prometheus)"]
        N1m["cass-01<br/>10.3.1.x"]
        N6m["cass-06"]
        BASTION["Bastion Ansible"]
        MON["Prometheus/Grafana"]
    end

    APP -->|9042/TLS| N1c
    APP -->|9042/TLS| N6c
    BASTION -->|22/SSH| N1m
    MON -->|9103/HTTP| N1m
```

**Trois VLANs dédiés** (conformité IEC 62443 zones/conduits) :

| VLAN | Fonction | Ports autorisés | Chiffrement |
|---|---|---|---|
| Inter-nœud | Gossip, streaming, réparation | 7000/TCP | mTLS |
| Client | Accès CQL applications | 9042/TCP | TLS 1.3 |
| Management | SSH, JMX, monitoring, NTP | 22, 7199, 9100, 9103, 123/UDP | SSH, TLS JMX |

**Exigences réseau :**
- Latence inter-nœuds : < 1 ms (cible), < 5 ms (maximum)
- Jitter : < 0,5 ms
- Bande passante : 10 GbE minimum

### 3.4 Environnements

| Environnement | Nœuds | Infrastructure | Usage |
|---|---|---|---|
| **Production** | 6 | Serveurs physiques dédiés | Workload réel IoT/SCADA |
| **Pré-production** | 3 | Serveurs physiques dédiés | Validation patches, tests de charge, dry-run backup |
| **Développement** | 1–3 | VMs sur hyperviseur existant | Développement modèle de données, tests fonctionnels |

Chaque environnement est isolé sur un VLAN distinct. Les playbooks Ansible sont identiques ; seul l'inventaire change.

### 3.5 Inventaire matériel consolidé

| Rôle | Qté | CPU | RAM | Stockage |
|---|:---:|---|---|---|
| Cassandra Production | 6 | 16c | 64 Go | 4×1To + 1×200Go + 2×480Go RAID1 |
| Cassandra Pré-production | 3 | 16c | 64 Go | 2×1To + 1×200Go + 2×480Go RAID1 |
| Monitoring (Prometheus/Grafana) | 1 | 4c | 16 Go | 1×500Go SSD |
| Bastion Ansible / dépôt miroir | 1 | 4c | 16 Go | 1×1To SSD |
| NAS backup | 1 | — | — | 10 To+ |
| **Total serveurs dédiés** | **12** | | | |

---

## 4. Flux de données

### 4.1 Flux d'ingestion IoT

![Flux de données](diagrammes/flux-donnees.md)

```mermaid
sequenceDiagram
    participant CAP as Capteurs/PLC
    participant GW as Gateway IoT
    participant CASS as Cluster Cassandra
    participant AGG as Job Agrégation
    participant DASH as Dashboard

    CAP->>GW: Mesures brutes (protocole OT)
    GW->>GW: Mise en forme (sensor_id, ts, value, quality)
    GW->>CASS: INSERT INTO iot_timeseries.sensor_readings<br/>CQL/TLS 9042 — LOCAL_QUORUM
    CASS-->>GW: ACK (2/3 réplicas)

    Note over CASS: Compaction TWCS par fenêtre journalière

    AGG->>CASS: SELECT par capteur + plage horaire
    AGG->>CASS: INSERT INTO iot_timeseries.sensor_aggregates<br/>(min, max, avg pré-calculés)

    DASH->>CASS: SELECT dernière valeur (LIMIT 1)
    CASS-->>DASH: Données synoptique temps-réel
```

### 4.2 Flux d'alarmes

```mermaid
sequenceDiagram
    participant APP as Application SCADA
    participant CASS as Cluster Cassandra
    participant OP as Opérateur

    APP->>CASS: INSERT INTO iot_alarms.active_alarms<br/>+ INSERT INTO iot_alarms.alarm_history
    CASS-->>APP: ACK

    OP->>APP: Acquittement alarme
    APP->>CASS: DELETE FROM iot_alarms.active_alarms<br/>+ UPDATE iot_alarms.alarm_history (ack_ts, ack_user)
```

### 4.3 Flux opérationnels

| Flux | Fréquence | Description |
|---|---|---|
| Prometheus scrape | 15s | Collecte métriques JMX Exporter + node_exporter |
| Medusa backup | Quotidien | Snapshot coordonné + copie différentielle |
| `nodetool repair` | Hebdomadaire | Réparation incrémentale par keyspace |
| Ansible rolling restart | Ad hoc | Après changement de configuration |
| Synchronisation dépôt miroir | Mensuel | Mise à jour RPM (CVE Java, Cassandra) |

---

## 5. Principes de sécurité

### 5.1 Chiffrement

| Couche | Mécanisme | Détail |
|---|---|---|
| **En transit — inter-nœud** | mTLS | `server_encryption_options.internode_encryption: all`, certificats PKI interne, hot-reload |
| **En transit — client-nœud** | TLS 1.3 | `client_encryption_options.enabled: true`, `optional: false` |
| **Au repos** | LUKS | Volumes données, commitlog, hints chiffrés. Clés gérées hors Cassandra |
| **JMX** | SSL + auth | `LOCAL_JMX=yes` ou JMX SSL avec authentification Cassandra |
| **Backups** | LUKS hérité | Backups Medusa sur volumes LUKS ; copie NAS chiffrée |

### 5.2 Authentification et autorisation

| Paramètre | Valeur |
|---|---|
| `authenticator` | `PasswordAuthenticator` |
| `authorizer` | `CassandraAuthorizer` |
| Politique | Moindre privilège (whitelist) |
| Compte par défaut `cassandra` | Désactivé après création d'un superuser dédié |
| `system_auth` RF | 3 (réplication sur tous les nœuds) |

### 5.3 Durcissement OS

- **CIS Benchmark RHEL 9 Level 1** appliqué via playbook Ansible
- **SELinux** : mode `enforcing`, profil personnalisé pour Cassandra
- **Firewalld** : whitelist stricte par VLAN et par port
- **THP** : désactivé (`transparent_hugepage=never`)
- **Swap** : `vm.swappiness=1`
- **Limites système** : `nofile`, `nproc`, `memlock` configurés pour l'utilisateur `cassandra`

### 5.4 Audit et traçabilité

- Audit logging Cassandra activé (traçabilité des accès CQL)
- Logs centralisés (journald → collecte vers monitoring)
- Ansible Vault pour le chiffrement des secrets dans les playbooks

### 5.5 Conformité

| Norme | Couverture |
|---|---|
| IEC 62443 | Zones/conduits (VLANs), chiffrement, authentification, audit |
| RGPD | Chiffrement au repos (LUKS), audit logging, TTL pour rétention |
| NIS2 | Durcissement CIS, monitoring, gestion des incidents |

---

## 6. Stratégie de déploiement

### 6.1 Pipeline de déploiement air-gapped

```mermaid
graph LR
    subgraph INTERNET["Bastion de build (accès Internet)"]
        DL["Téléchargement<br/>RPM RHEL 9 + Cassandra<br/>+ JDK 17 + outils"]
        REPO["createrepo<br/>→ dépôt miroir"]
    end

    subgraph TRANSFER["Transfert sécurisé"]
        MEDIA["Média chiffré<br/>(USB/disque)"]
    end

    subgraph AIRGAP["Environnement air-gapped"]
        MIRROR["Serveur miroir<br/>YUM interne"]
        BASTION2["Bastion Ansible"]
        NODES["6 nœuds Cassandra"]
    end

    DL --> REPO
    REPO --> MEDIA
    MEDIA --> MIRROR
    MIRROR --> BASTION2
    BASTION2 -->|Ansible playbooks| NODES
```

### 6.2 Phases de déploiement

| Phase | Activités | Environnement |
|---|---|---|
| **1 — Préparation** | Provisionnement serveurs, réseau (VLANs), dépôt miroir, PKI (certificats) | Infrastructure |
| **2 — Durcissement OS** | Installation RHEL 9, CIS L1, SELinux, LUKS, chrony, limites système | Tous les nœuds |
| **3 — Installation Cassandra** | `dnf install` via miroir, configuration `cassandra.yaml`, mTLS, RBAC | Dev → Preprod → Prod |
| **4 — Modèle de données** | Création keyspaces, tables, validation avec workload synthétique | Dev → Preprod |
| **5 — Monitoring** | Prometheus, Grafana, JMX Exporter, node_exporter, alertes | Monitoring server + nœuds |
| **6 — Backup** | Installation Medusa, configuration, test backup/restore complet | Preprod → Prod |
| **7 — Validation** | Tests de charge, test de panne nœud, test de restauration, audit sécurité | Preprod |
| **8 — Mise en production** | Déploiement prod, intégration applications, surveillance renforcée | Prod |

### 6.3 Ansible — Structure des playbooks

```
ansible/
├── inventories/
│   ├── prod/
│   ├── preprod/
│   └── dev/
├── playbooks/
│   ├── 01-harden-os.yml
│   ├── 02-install-cassandra.yml
│   ├── 03-configure-tls.yml
│   ├── 04-deploy-monitoring.yml
│   ├── 05-deploy-medusa.yml
│   └── 06-rolling-restart.yml
├── roles/
│   ├── cassandra/
│   ├── cis-hardening/
│   ├── luks/
│   └── monitoring/
├── group_vars/
│   └── all.yml          ← variables communes
└── vault/
    └── secrets.yml      ← Ansible Vault (keystores, mots de passe)
```

---

## 7. Exigences non fonctionnelles

### 7.1 Disponibilité

| Exigence | Cible | Mécanisme |
|---|---|---|
| Disponibilité cluster | 99,9 % (≤ 8,76 h/an) | 6 nœuds RF=3, LOCAL_QUORUM, tolérance à 1 panne nœud |
| Maintenance rolling | Sans interruption | Arrêt d'1 nœud à la fois, quorum maintenu (5/6 nœuds) |
| Perte d'un rack complet | Service maintenu | RF=3 sur 3 racks → 2 racks suffisent pour LOCAL_QUORUM |

### 7.2 Performance

| Métrique | Cible | Condition |
|---|---|---|
| Latence écriture (p99) | < 5 ms | LOCAL_QUORUM, mutations 50–500 octets |
| Latence lecture (p99) | < 10 ms | Lecture single-partition, données récentes (page cache) |
| Débit d'ingestion | ≥ 50 000 écritures/s (cluster) | 6 nœuds, profil standard |
| Compaction lag | < 50 pending compactions | Monitoring Prometheus, alerte si dépassement |

### 7.3 Scalabilité

| Axe | Stratégie |
|---|---|
| **Horizontale** | Ajout de nœuds par paires (maintien symétrie rack). Scalabilité linéaire. |
| **Capacité disque** | Règle : ne jamais dépasser 50% d'utilisation disque par nœud |
| **Rétention** | Ajustement TTL par table. Extension stockage ou ajout de nœuds si rétention longue. |

### 7.4 Sauvegarde et restauration

| Métrique | Cible |
|---|---|
| RPO (Recovery Point Objective) | ≤ 24 h (backup quotidien Medusa) |
| RTO (Recovery Time Objective) | ≤ 4 h (restauration cluster complet) — à valider en preprod |
| Rétention backups | 7 quotidiens + 4 hebdomadaires |
| Test de restauration | Trimestriel en pré-production |

---

## 8. Dépendances et prérequis

### 8.1 Prérequis infrastructure

| Prérequis | Responsable | Statut |
|---|---|---|
| 12 serveurs physiques provisionnés (prod 6 + preprod 3 + monitoring 1 + bastion 1 + NAS 1) | Équipe Infrastructure | À valider |
| 3 VLANs configurés (inter-nœud, client, management) avec ACLs | Équipe Réseau | À valider |
| Serveur NTP interne opérationnel (skew < 10 ms) | Équipe Infrastructure | À valider |
| PKI interne opérationnelle (CA, émission de certificats x509) | Équipe Sécurité (RSSI) | À valider |
| NAS backup (10 To+, accès NFS depuis les nœuds Cassandra) | Équipe Infrastructure | À valider |
| Hyperviseur KVM pour environnement dev (existant) | Équipe Infrastructure | À valider |
| Souscription RHEL 9 active (accès aux RPM pour bastion de build) | DSI | À valider |

### 8.2 Prérequis logiciels (à pré-télécharger)

| Artefact | Version | Source |
|---|---|---|
| Apache Cassandra | 5.0.x (dernière stable) | archive.apache.org |
| OpenJDK 17 | java-17-openjdk (RHEL 9) | Dépôt RHEL 9 |
| Ansible | ≥ 2.14 | RHEL 9 AppStream |
| Prometheus | ≥ 2.50 | github.com/prometheus |
| Grafana | ≥ 10.x | grafana.com |
| JMX Exporter | ≥ 0.20 | github.com/prometheus/jmx_exporter |
| node_exporter | ≥ 1.7 | github.com/prometheus/node_exporter |
| Cassandra Medusa | ≥ 0.21 | github.com/thelastpickle/cassandra-medusa |
| Python 3.9+ | (RHEL 9 natif) | Dépôt RHEL 9 |

### 8.3 Prérequis organisationnels

| Prérequis | Description |
|---|---|
| Compétences équipe | Administration Linux avancée, Ansible, Cassandra — formation ou transfert de compétences à prévoir |
| Politique de rétention | Durées de conservation définies par le métier (TTL par type de donnée) |
| Processus de veille sécurité | Circuit formalisé de synchronisation CVE → dépôt miroir → validation preprod → déploiement prod |
| Matrice RACI | Responsabilités clairement définies entre équipes Infra, DBA, Sécu, OT |

---

## Annexe A — Alertes consolidées

Les alertes ci-dessous sont issues des analyses amont et doivent être traitées en phase de conception détaillée (LLD).

| ID | Alerte | Sévérité |
|---|---|---|
| ALERTE-01 | Chiffrement TLS dès le jour 1 (reconfiguration post-prod risquée) | **Critique** |
| ALERTE-02 | Configuration des racks immutable après premier démarrage | **Critique** |
| ALERTE-03 | SELinux RHEL 9 — profil Cassandra à préparer et tester | **Haute** |
| ALERTE-04 | NTP interne obligatoire — skew < 10 ms entre nœuds | **Critique** |
| ALERTE-05 | Processus de mise à jour air-gapped à formaliser | **Haute** |
| ALERTE-06 | TWCS — ne jamais mélanger données avec et sans TTL dans une même table | **Critique** |
| ALERTE-07 | Overhead LUKS — facteur 10% sur les IOPS attendus | **Moyenne** |
| ALERTE-08 | Pas de RAID sur les volumes de données Cassandra | **Haute** |
| ALERTE-09 | Commitlog sur disque physique séparé des données | **Haute** |
| ALERTE-10 | Latence inter-nœuds < 2 ms — tester avant déploiement | **Haute** |
| ALERTE-11 | Ansible Vault obligatoire pour les secrets (keystores, mots de passe) | **Haute** |
| ALERTE-12 | Preprod = miroir exact de la prod (mêmes playbooks, seul l'inventaire change) | **Haute** |
| ALERTE-13 | Agrégats pré-calculés — pas d'agrégation à la volée sur données brutes | **Moyenne** |
| ALERTE-14 | `gc_grace_seconds` < fenêtre TWCS (recommandé : 86400s) | **Haute** |

---

## Annexe B — Références aux diagrammes

Tous les diagrammes Mermaid référencés dans ce document sont disponibles dans le répertoire `diagrammes/` :

| Fichier | Contenu |
|---|---|
| `diagrammes/architecture-logique.md` | Composants logiques et interactions |
| `diagrammes/topologie-cluster.md` | Topologie physique 6 nœuds / 3 racks |
| `diagrammes/architecture-reseau.md` | Segmentation VLAN et flux réseau |
| `diagrammes/flux-donnees.md` | Flux d'ingestion IoT et alarmes |
