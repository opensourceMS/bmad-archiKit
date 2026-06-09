---
title: "Architecture données"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-data-architect"
created: 2026-06-01
updated: 2026-06-01
status: draft
---

# Architecture données — OpenStack Kolla-Ansible / Kayobe

---

## 1. Cartographie des données

### 1.1 Taxonomie des données OpenStack

| Catégorie | Services producteurs | Nature | Volume estimé | Cycle de vie |
|---|---|---|---|---|
| **Configuration** | Kayobe, Kolla-Ansible, Ansible vars | YAML/JSON, fichiers INI, templates Jinja2 | ~100 Mo | Permanente, versionnée Git |
| **État du control plane** | MariaDB Galera (Keystone, Nova, Neutron, Cinder, Glance, Heat, Barbican) | Relationnel SQL | 5-50 Go | Permanente, sauvegardée |
| **Message queue** | RabbitMQ (quorum queues) | Messages AMQP éphémères | 1-10 Go en mémoire | Transitoire (secondes-minutes) |
| **Images système** | Glance | Fichiers qcow2, raw, vmdk | 50-500 Go | Longue durée, référentiel |
| **Volumes persistants** | Cinder (RBD backend) | Block devices (RBD) | 1-100 To | Cycle de vie VM/application |
| **Disques éphémères** | Nova (RBD ephemeral) | Block devices (RBD) | 100 Go - 10 To | Durée de vie de l'instance |
| **Objets** | Swift / Ceph RGW | Blobs, fichiers, archives | 1-100 To | Variable, policy de rétention |
| **Métriques** | Prometheus, Ceph MGR | Séries temporelles (TSDB) | 10-100 Go | Rétention 15-90 jours |
| **Logs** | OpenSearch (tous services) | Documents JSON structurés | 50-500 Go | Rétention 30-365 jours (HDS: 12 mois min.) |
| **Secrets et clés** | Barbican, Vault | Clés symétriques/asymétriques, certificats | < 1 Go | Permanente, rotation périodique |
| **Données réseau** | OVN Southbound/Northbound DB | Tables OVSDB | 100 Mo - 1 Go | Permanente, reconstruite si perdue |
| **Backups** | mariabackup, RBD snapshots | Dumps SQL, snapshots block | 10-500 Go | Rétention selon politique |

### 1.2 Classification de sensibilité

La classification suit un modèle à 4 niveaux aligné RGPD/HDS :

| Niveau | Label | Exemples | Mesures requises |
|---|---|---|---|
| **C4 — Critique** | Secrets, clés cryptographiques | Clés Barbican, tokens Vault, mots de passe Galera, clés TLS privées | Chiffrement au repos + transit, HSM/Vault, accès strictement limité, audit complet |
| **C3 — Confidentiel** | Données personnelles, données de santé | Identifiants Keystone (users, emails), données applicatives dans volumes Cinder (potentiellement HDS), logs contenant des identifiants | Chiffrement au repos + transit, RBAC strict, journalisation des accès, rétention RGPD |
| **C2 — Interne** | Données opérationnelles | Configuration OpenStack, métriques Prometheus, topologie réseau OVN, images Glance | Chiffrement en transit, contrôle d'accès, sauvegarde |
| **C1 — Public** | Données non sensibles | Documentation, flavors publics, metadata d'images publiques | Intégrité, disponibilité |

> **Point HDS** : Tout volume Cinder susceptible de contenir des données de santé hérite automatiquement du niveau C3. Le project Keystone hébergeant des workloads HDS doit être identifié et tagué (`hds=true` dans les project properties).

---

## 2. Architecture stockage Ceph

### 2.1 Topologie du cluster Ceph all-flash NVMe

```
┌─────────────────────────────────────────────────────────┐
│                    Ceph Cluster                         │
│                                                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐                │
│  │  MON x3 │  │  MGR x2 │  │ RGW x2  │  (colocalisés │
│  │(ctrl-01 │  │(ctrl-01 │  │(ctrl-01 │   sur les      │
│  │ ctrl-02 │  │ ctrl-02)│  │ ctrl-02)│   contrôleurs) │
│  │ ctrl-03)│  └─────────┘  └─────────┘                │
│  └─────────┘                                           │
│                                                         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐   │
│  │  OSD Node 1  │ │  OSD Node 2  │ │  OSD Node 3  │   │
│  │  4x NVMe     │ │  4x NVMe     │ │  4x NVMe     │   │
│  │  (4 OSD)     │ │  (4 OSD)     │ │  (4 OSD)     │   │
│  │  BlueStore    │ │  BlueStore    │ │  BlueStore    │   │
│  │  dm-crypt     │ │  dm-crypt     │ │  dm-crypt     │   │
│  └──────────────┘ └──────────────┘ └──────────────┘   │
│                                                         │
│  Réseau cluster : 25 Gbps dédié, MTU 9000              │
│  Réseau public  : 25 Gbps, MTU 9000                    │
└─────────────────────────────────────────────────────────┘
```

**Dimensionnement minimum** : 3 nœuds OSD × 4 NVMe = 12 OSD. Avec des NVMe de 3.84 To, capacité brute = 46 To, capacité utile ≈ 15 To (réplication ×3) ou ≈ 23 To (erasure coding 4+2).

### 2.2 Design des pools

| Pool | Usage | Type | Protection | PG count | Remarques |
|---|---|---|---|---|---|
| `volumes` | Cinder (block storage) | RBD | Réplication ×3 | 128 | Pool principal, performances critiques |
| `volumes-ec` | Cinder (cold storage) | RBD sur EC pool | Erasure coding 4+2 | 128 | Volumes archivage, ratio stockage optimisé |
| `images` | Glance (images système) | RBD | Réplication ×3 | 64 | Read-heavy, COW cloning vers `volumes` |
| `vms` | Nova (disques éphémères) | RBD | Réplication ×3 | 128 | IOPS élevés, lifecycle lié à l'instance |
| `backups` | Cinder-backup | RBD | Erasure coding 4+2 | 64 | Write-once, coût optimisé |
| `.rgw.root` | RGW metadata | RBD | Réplication ×3 | 32 | Metadata Swift-compatible |
| `default.rgw.buckets.data` | RGW data | RBD/EC | Erasure coding 4+2 | 128 | Object storage, ratio coût/capacité |
| `default.rgw.buckets.index` | RGW index | RBD | Réplication ×3 | 32 | Latence critique pour le listing |
| `cephfs_metadata` | CephFS (optionnel) | CephFS | Réplication ×3 | 32 | Si Manila activé |
| `cephfs_data` | CephFS (optionnel) | CephFS | EC 4+2 | 64 | Si Manila activé |

### 2.3 CRUSH map

La CRUSH map définit la topologie de placement des données. Pour un cluster all-flash mono-site :

```
# CRUSH hierarchy
root default
    rack rack-01
        host osd-node-01
            osd.0  (nvme0n1, 3.84T)
            osd.1  (nvme1n1, 3.84T)
            osd.2  (nvme2n1, 3.84T)
            osd.3  (nvme3n1, 3.84T)
    rack rack-02
        host osd-node-02
            osd.4 ... osd.7
    rack rack-03
        host osd-node-03
            osd.8 ... osd.11
```

**Règles CRUSH** :

- **Pools répliqués** : `chooseleaf firstn 0 type host` — chaque réplica sur un hôte différent. Avec ≥3 racks : `type rack` pour tolérer la perte d'un rack complet.
- **Pools EC** : `chooseleaf indep 0 type host` — distribution des chunks EC sur des hôtes distincts. Profil EC 4+2 : tolère la perte de 2 OSD simultanés.
- **Failure domain** : `host` minimum, `rack` recommandé si ≥3 racks avec distribution uniforme.

### 2.4 Erasure coding vs réplication

| Critère | Réplication ×3 | Erasure coding 4+2 |
|---|---|---|
| **Overhead stockage** | 200% (3× la donnée) | 50% (1.5× la donnée) |
| **Performances écriture** | Élevées (3 écritures parallèles) | Modérées (calcul EC + distribution 6 chunks) |
| **Performances lecture** | Excellentes (lecture depuis n'importe quel réplica) | Bonnes (reconstruction si chunk manquant) |
| **Latence** | Plus faible | 10-20% overhead dû au calcul EC |
| **Tolérance pannes** | Perte de 2 OSD | Perte de 2 OSD (avec k=2) |
| **Cas d'usage** | Volumes actifs, images, éphémères, metadata | Backups, objets, cold storage, archivage |

**Recommandation** : Réplication ×3 pour tous les pools de performance (volumes, images, vms, metadata RGW). Erasure coding 4+2 pour les pools orientés capacité (backups, données RGW, cold volumes).

### 2.5 Tiering et QoS

Sur un cluster all-flash NVMe homogène, le tiering inter-media (SSD/HDD) n'est pas pertinent. En revanche, la QoS Ceph est utilisée pour prioriser les workloads :

- **Classe `rbd_qos_iops_limit`** sur les pools : limiter les IOPS par volume Cinder pour éviter les noisy neighbors.
- **mClock scheduler** (depuis Pacific) : ordonnanceur OSD qui priorise les I/O client sur la recovery/backfill. Configuration recommandée :
  - `osd_mclock_profile = high_client_ops` (priorité aux I/O client)
  - Recovery throttling : `osd_recovery_max_active = 3`, `osd_recovery_sleep = 0`
- **Cinder QoS specs** : Définir des QoS specs (IOPS min/max, bandwidth) attachées aux volume types pour différencier les SLA.

---

## 3. Flux de données

### 3.1 Parcours des données entre services

```
                    ┌──────────────────────────────────────┐
                    │           Ceph Cluster (RBD)         │
                    │  ┌────────┐ ┌────────┐ ┌──────────┐ │
                    │  │volumes │ │images  │ │  vms     │ │
                    │  │(Cinder)│ │(Glance)│ │ (Nova)   │ │
                    │  └───┬────┘ └───┬────┘ └────┬─────┘ │
                    └──────┼──────────┼───────────┼────────┘
                           │          │           │
  ┌─────────┐    Upload    │   COW    │   Boot    │
  │ Utilisat.├─────────────►  Clone   ├───────────┤
  │ (API)   │              │◄─────────┘           │
  └────┬────┘              │                      │
       │                   │    Attach volume     │
       │              ┌────▼────┐            ┌────▼────┐
       │              │ Cinder  │◄───────────│  Nova   │
       │              │  API    │  attach/   │ Compute │
       │              └────┬────┘  detach    └────┬────┘
       │                   │                      │
       │              ┌────▼────┐                 │
       │              │ Cinder  │  RBD snapshot   │
       │              │ Backup  ├──────────────►  │
       │              └─────────┘   pool backups  │
       │                                          │
       │              ┌─────────┐                 │
       └──────────────► Ceph RGW│ (Object storage)│
                      │ (Swift) │                 │
                      └─────────┘                 │
```

### 3.2 Flux critiques détaillés

**Glance → Nova (boot d'instance)** :
1. L'image Glance est stockée dans le pool RBD `images`.
2. Nova demande la création d'un disque éphémère dans le pool `vms`.
3. Ceph effectue un **COW clone** (Copy-On-Write) de l'image → coût quasi nul en I/O et espace disque.
4. L'hyperviseur attache le RBD via `librbd` (pas de copie réseau).
5. **Impact performance** : le boot est quasi instantané grâce au cloning COW. Les premières lectures non modifiées sont servies depuis l'image parent (pool `images`).

**Cinder → Nova (attach volume)** :
1. Cinder crée un volume RBD dans le pool `volumes`.
2. Nova reçoit les coordonnées RBD (pool, image name, monitors, keyring).
3. L'hyperviseur (QEMU/KVM) monte le RBD via `librbd` directement (protocole natif Ceph, pas d'iSCSI).
4. **Live migration** : le volume RBD est accessible depuis tout hyperviseur du cluster → migration transparente.

**Cinder Backup → Ceph** :
1. `cinder-backup` lit le volume source (RBD, pool `volumes`).
2. Sauvegarde incrémentale via **RBD diff** (seuls les blocs modifiés depuis le dernier snapshot sont transférés).
3. Les backups sont écrits dans le pool `backups` (EC 4+2 pour optimiser l'espace).
4. **RPO** : dépend de la fréquence de backup. Les snapshots RBD sont instantanés (métadonnée COW).

**Swift / RGW (Object storage)** :
1. Les objets sont écrits via l'API Swift-compatible ou S3-compatible de Ceph RGW.
2. RGW découpe les objets en chunks, distribués dans le pool `default.rgw.buckets.data`.
3. L'index (listing) est stocké dans `default.rgw.buckets.index` (réplication ×3 pour les performances de listing).
4. **Multi-tenancy** : RGW utilise les users Keystone. Les buckets sont isolés par tenant.

### 3.3 Flux de données sensibles (RGPD/HDS)

| Flux | Source → Destination | Données sensibles | Protection |
|---|---|---|---|
| Authentification | Client → Keystone → MariaDB | Credentials, tokens | TLS + hashing bcrypt |
| Provisioning secrets | Barbican → Vault → Ceph dm-crypt | Clés de chiffrement | mTLS + Vault seal |
| Logs applicatifs | Services → OpenSearch | Identifiants, IP, actions | TLS transit, chiffrement index |
| Backup MariaDB | Galera → mariabackup → stockage | Toutes les BDD OpenStack | Chiffrement backup, accès restreint |
| Volume HDS | Application → Cinder RBD | Données de santé | LUKS + Barbican + TLS transit |

---

## 4. Protection des données

### 4.1 Chiffrement au repos

#### 4.1.1 Chiffrement des OSD Ceph (dm-crypt/LUKS)

Tous les OSD Ceph sont chiffrés au repos via **dm-crypt/LUKS**. Cette couche est transparente pour les services OpenStack et protège contre le vol physique de disques.

Configuration `ceph-ansible` (intégré Kayobe) :

```yaml
# group_vars/osds.yml
dmcrypt: true
```

Les clés LUKS sont stockées dans les monitors Ceph (chiffrées). En cas de remplacement de disque, la clé est automatiquement provisionnée pour le nouvel OSD.

**Limitation** : dm-crypt protège les données at-rest sur le disque physique, mais les données sont déchiffrées en mémoire sur le nœud OSD. Un accès root au nœud OSD expose les données en clair.

#### 4.1.2 Chiffrement des volumes Cinder (LUKS + Barbican)

Pour les volumes contenant des données sensibles (HDS/RGPD C3-C4), Cinder offre le chiffrement **par volume** via LUKS, avec les clés gérées par **Barbican** :

```bash
# Création d'un volume type chiffré
openstack volume type create --encryption-provider luks \
  --encryption-cipher aes-xts-plain64 \
  --encryption-key-size 256 \
  --encryption-control-location front-end \
  encrypted-hds

# Création d'un volume chiffré
openstack volume create --type encrypted-hds --size 100 vol-patient-data
```

- **`control-location: front-end`** : le chiffrement/déchiffrement est effectué sur l'hyperviseur (QEMU), jamais sur le nœud Ceph. Les données transitent chiffrées sur le réseau Ceph.
- **Barbican** stocke la clé AES-256 du volume. Chaque volume a sa propre clé.
- **Double couche** : les données sont chiffrées par LUKS (couche volume) ET par dm-crypt (couche OSD). Défense en profondeur.

#### 4.1.3 Chiffrement MariaDB Galera at-rest

MariaDB supporte le chiffrement des tablespaces (InnoDB encryption at-rest). Activation via Kolla-Ansible :

```yaml
# globals.yml
mariadb_encryption_enabled: true
```

Les clés sont gérées par le plugin `file_key_management` ou intégrées à Barbican via un plugin dédié.

### 4.2 Chiffrement en transit (TLS)

Kolla-Ansible gère le déploiement TLS de bout en bout :

| Segment | Protocole | Configuration Kolla |
|---|---|---|
| API publiques (HAProxy → client) | TLS 1.3 | `kolla_enable_tls_external: "yes"` |
| API internes (services → HAProxy) | TLS 1.2/1.3 | `kolla_enable_tls_internal: "yes"` |
| MariaDB Galera (inter-nœuds) | TLS | `mariadb_tls_enabled: "yes"` |
| RabbitMQ (inter-nœuds + clients) | TLS | `rabbitmq_enable_tls: "yes"` |
| Ceph (client → OSD, OSD → OSD) | msgr2 chiffré | `ceph_conf_overrides: ms_cluster_mode: secure` |
| Libvirt (migration live) | TLS | `libvirt_tls: "yes"` |
| OVN (Northbound/Southbound) | SSL | Certificats OVN via Kolla |

**Gestion des certificats** : PKI interne avec CA autosignée (Kolla-Ansible génère les certs) ou intégration à une CA d'entreprise. Les certificats sont déployés via Kayobe/Kolla et rotés manuellement ou via un automatisme (cert-manager si Kubernetes adjacent).

### 4.3 Gestion des clés avec Vault

L'intégration Barbican + HashiCorp Vault centralise la gestion des secrets :

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Cinder     │     │   Barbican   │     │  HashiCorp   │
│  (demande    ├────►│  (Key Mgmt   ├────►│    Vault     │
│   clé LUKS)  │     │   Service)   │     │  (stockage   │
└──────────────┘     └──────────────┘     │   secrets)   │
                                          └──────┬───────┘
                                                 │
                                          ┌──────▼───────┐
                                          │   Backend    │
                                          │  (Consul /   │
                                          │   fichier    │
                                          │   chiffré)   │
                                          └──────────────┘
```

**Configuration Barbican** (Kolla-Ansible) :

```yaml
# globals.yml
enable_barbican: "yes"
barbican_crypto_plugin: "p11_crypto"  # ou vault_plugin
barbican_library_path: "/usr/lib/libCryptoki2_64.so"
```

**Vault** :
- Déployé hors cluster OpenStack (isolation de sécurité).
- **Auto-unseal** via Cloud KMS ou Transit secret engine (éviter le unseal manuel).
- **Audit logging** activé : toute opération sur un secret est journalisée.
- **Policies** : Barbican a un token Vault avec politique restreinte au path `secret/openstack/barbican/*`.
- **Rotation des clés** : Les KEK (Key Encryption Keys) dans Vault sont rotées périodiquement (90 jours recommandé). Les DEK (Data Encryption Keys) dans Barbican sont immuables (liées au volume).

---

## 5. Sauvegarde et rétention

### 5.1 Stratégie de sauvegarde

| Composant | Méthode | Fréquence | Rétention | RPO | RTO |
|---|---|---|---|---|---|
| **MariaDB Galera** | `mariabackup` (full + incrémental) | Full quotidien, incrémental toutes les 4h | 30 jours (RGPD), 12 mois HDS | 4h | 1h |
| **Volumes Cinder** | RBD snapshots + `cinder-backup` incrémental | Snapshot quotidien, backup hebdomadaire | 30 jours snapshots, 90 jours backups | 24h | 2h (restore depuis backup) |
| **Images Glance** | RBD snapshots du pool `images` | Hebdomadaire | Illimitée (images de référence) | 7 jours | 1h |
| **Configuration Kayobe** | Git (repository versionné) | À chaque changement (commit) | Illimitée | 0 (temps réel) | 30 min (redéploiement) |
| **Secrets Vault** | Snapshot Vault + export chiffré | Quotidien | 90 jours | 24h | 30 min |
| **Logs OpenSearch** | Snapshot index → stockage objet (RGW) | Quotidien | 12 mois (HDS minimum) | 24h | 4h |
| **Ceph config** | Sauvegarde CRUSH map, auth keys, ceph.conf | À chaque changement | 90 jours | 0 | 30 min |

### 5.2 MariaDB Galera — Procédure détaillée

```bash
# Backup full (intégré Kolla-Ansible)
kolla-ansible -i inventory mariadb_backup

# Équivalent manuel dans le conteneur
docker exec mariadb mariabackup --backup --target-dir=/backup/full \
  --user=root --password=${DB_ROOT_PASSWORD}

# Backup incrémental
docker exec mariadb mariabackup --backup --target-dir=/backup/inc_$(date +%Y%m%d_%H%M) \
  --incremental-basedir=/backup/full \
  --user=root --password=${DB_ROOT_PASSWORD}
```

**Stockage des backups** : Exporter vers un volume RBD dédié (pool `backups`, EC 4+2) ou vers le stockage objet RGW. Ne **jamais** stocker les backups uniquement sur le nœud contrôleur local.

**Test de restauration** : Planifier un test de restauration mensuel sur un environnement isolé. Documenter la procédure et le temps de restauration effectif.

### 5.3 RBD Snapshots — Stratégie

Les snapshots RBD sont des opérations COW instantanées (pas de copie de données au moment du snapshot). Ils sont utilisés pour :

- **Protection point-in-time** : Snapshot avant maintenance, upgrade, ou opération à risque.
- **Base pour backup incrémental** : `cinder-backup` utilise `rbd diff` entre deux snapshots pour ne transférer que les blocs modifiés.
- **Cloning** : Création de volumes à partir de snapshots (provisionning rapide).

**Politique de rétention snapshots** :

```
Snapshots quotidiens : conservés 7 jours
Snapshots hebdomadaires : conservés 4 semaines
Snapshots mensuels : conservés 12 mois (HDS)
```

**Attention** : Les snapshots consomment de l'espace proportionnel au taux de modification des données (write amplification). Surveiller l'espace consommé par les snapshots via `rbd du <pool>/<image>`.

### 5.4 Politique de rétention RGPD/HDS

| Type de donnée | Durée de rétention | Base légale | Action à expiration |
|---|---|---|---|
| Données de santé (volumes HDS) | Durée du contrat + 20 ans (Code santé publique) | Obligation légale | Archivage sécurisé ou destruction certifiée |
| Logs d'accès et d'audit | 12 mois minimum (HDS), 6 ans (comptable) | Obligation légale HDS | Archivage froid puis purge |
| Données personnelles utilisateurs Keystone | Durée du compte + 3 ans | Consentement / intérêt légitime | Anonymisation ou suppression |
| Métriques techniques | 90 jours opérationnels, 12 mois agrégées | Intérêt légitime | Purge automatique |
| Backups contenant données personnelles | Alignée sur la donnée source | Obligation légale | Destruction avec la source |
| Données de facturation/metering | 10 ans (obligation comptable) | Obligation légale | Archivage puis purge |

**Droit à l'effacement (RGPD Art. 17)** : La suppression d'un utilisateur Keystone doit déclencher la suppression de ses ressources (VMs, volumes, objets). Procédure à automatiser via Heat/Mistral ou workflow ITSM. Les backups contenant des données personnelles supprimées sont exemptées d'effacement immédiat si la durée de rétention est justifiée (considérant 65 RGPD) mais doivent être purgées à expiration.

---

## 6. Gouvernance des données

### 6.1 Registre des traitements RGPD (Art. 30)

| # | Traitement | Finalité | Base légale | Catégories de données | Destinataires | Durée conservation | Transfert hors UE |
|---|---|---|---|---|---|---|---|
| T-01 | Gestion des identités (Keystone) | Authentification et autorisation | Intérêt légitime | Nom, email, identifiant, rôles | Admins cloud, LDAP/AD | Durée du compte + 3 ans | Non |
| T-02 | Hébergement données de santé (Cinder) | Fourniture IaaS HDS | Contrat + obligation légale | Données de santé (dans volumes) | Personnel habilité HDS | Contrat + 20 ans | Non |
| T-03 | Journalisation des accès | Sécurité et traçabilité HDS | Obligation légale (HDS) | Logs d'accès (IP, user, action, timestamp) | RSSI, auditeurs | 12 mois min. | Non |
| T-04 | Metering et facturation | Facturation interne des ressources | Intérêt légitime | Usage CPU, RAM, stockage par projet | Direction financière | 10 ans | Non |
| T-05 | Monitoring infrastructure | Maintien en conditions opérationnelles | Intérêt légitime | Métriques système, alertes | Équipe Cloud/DevOps | 90 jours (brut), 12 mois (agrégé) | Non |
| T-06 | Sauvegarde et restauration | Continuité de service | Obligation légale (HDS) | Copie de tous les traitements ci-dessus | Équipe backup | Alignée sur source | Non |

### 6.2 Catalogue de données

Le catalogue de données centralise la connaissance sur les assets data du cloud :

```yaml
catalogue:
  - id: DS-001
    nom: "Base Keystone"
    type: relationnel (MariaDB)
    localisation: "MariaDB Galera / pool volumes (RBD)"
    propriétaire: "Équipe Cloud"
    classification: C3
    traitements_associés: [T-01]

  - id: DS-002
    nom: "Volumes Cinder HDS"
    type: block (RBD)
    localisation: "Ceph pool volumes"
    propriétaire: "Responsable applicatif"
    classification: C3
    traitements_associés: [T-02]

  - id: DS-003
    nom: "Logs OpenSearch"
    type: document (JSON)
    localisation: "OpenSearch cluster"
    propriétaire: "Équipe Cloud"
    classification: C3
    traitements_associés: [T-03]

  - id: DS-004
    nom: "Métriques Prometheus"
    type: séries temporelles (TSDB)
    localisation: "Prometheus / volume persistant"
    propriétaire: "Équipe Cloud"
    classification: C2
    traitements_associés: [T-05]

  - id: DS-005
    nom: "Images Glance"
    type: block (RBD)
    localisation: "Ceph pool images"
    propriétaire: "Équipe Cloud"
    classification: C2
    traitements_associés: []

  - id: DS-006
    nom: "Secrets Barbican/Vault"
    type: clés cryptographiques
    localisation: "Vault (hors cluster)"
    propriétaire: "RSSI"
    classification: C4
    traitements_associés: [T-02, T-03]
```

### 6.3 Lineage des données

Le lineage (traçabilité du parcours des données) est assuré par :

1. **Audit Keystone** (CADF) : Chaque appel API est journalisé avec l'identité de l'appelant, la ressource cible, l'action et le résultat. Activé via `keystone_notification_driver: messagingv2`.
2. **Notifications OpenStack** (Oslo.messaging) : Chaque service émet des notifications sur RabbitMQ à chaque opération CRUD. Ces notifications alimentent Ceilometer/Gnocchi (metering) et peuvent être routées vers un bus d'événements externe.
3. **Ceph audit log** : Les opérations sur les objets RGW sont journalisées (bucket logging, ops log).
4. **Vault audit log** : Chaque accès à un secret est journalisé avec timestamp, token, path, opération.

### 6.4 Qualité des données

| Dimension | Mesure | Cible | Outil |
|---|---|---|---|
| **Complétude** | % de ressources avec metadata obligatoires (tags projet, env, owner) | > 95% | Script d'audit OpenStack API |
| **Cohérence** | Écart entre état Nova/Cinder et état réel Ceph | 0 | `nova-manage`, `cinder-manage`, `rbd ls` |
| **Fraîcheur** | Âge du dernier backup vs politique | < politique RPO | Monitoring Prometheus |
| **Intégrité** | Checksums Ceph (deep scrub) | 0 erreurs | `ceph health detail`, deep scrub hebdomadaire |
| **Disponibilité** | Uptime des services data (MariaDB, Ceph) | 99.99% | Prometheus + alerting |

---

## 7. Modèle de données Keystone

### 7.1 Hiérarchie multi-tenant

```
┌───────────────────────────────────────────────────┐
│                  Keystone                         │
│                                                   │
│  ┌─────────────────────────────────────────────┐ │
│  │              Domain: default                │ │
│  │  ┌─────────────┐  ┌─────────────┐          │ │
│  │  │ Project:    │  │ Project:    │          │ │
│  │  │ admin       │  │ services    │          │ │
│  │  └─────────────┘  └─────────────┘          │ │
│  └─────────────────────────────────────────────┘ │
│                                                   │
│  ┌─────────────────────────────────────────────┐ │
│  │         Domain: entreprise-corp             │ │
│  │  ┌─────────────┐  ┌─────────────┐          │ │
│  │  │ Project:    │  │ Project:    │          │ │
│  │  │ prod        │  │ recette     │          │ │
│  │  │ ┌─────────┐ │  └─────────────┘          │ │
│  │  │ │Sub-proj:│ │  ┌─────────────┐          │ │
│  │  │ │app-web  │ │  │ Project:    │          │ │
│  │  │ │app-bdd  │ │  │ dev         │          │ │
│  │  │ └─────────┘ │  └─────────────┘          │ │
│  │  └─────────────┘                            │ │
│  └─────────────────────────────────────────────┘ │
│                                                   │
│  ┌─────────────────────────────────────────────┐ │
│  │          Domain: hds-sante                  │ │
│  │  ┌─────────────┐  ┌─────────────┐          │ │
│  │  │ Project:    │  │ Project:    │          │ │
│  │  │ hds-prod    │  │ hds-preprod │          │ │
│  │  │ (hds=true)  │  │ (hds=true)  │          │ │
│  │  └─────────────┘  └─────────────┘          │ │
│  └─────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────┘
```

### 7.2 Modèle entité-relation

```
Domain ──1:N──► Project ──1:N──► Sous-Project (hiérarchique)
   │                │
   │                ├──1:N──► Volume (Cinder)
   │                ├──1:N──► Instance (Nova)
   │                ├──1:N──► Network (Neutron)
   │                ├──1:N──► Image privée (Glance)
   │                ├──1:N──► Secret (Barbican)
   │                └──1:N──► Quota (Nova, Cinder, Neutron)
   │
   └──1:N──► User ──M:N──► Role (dans un scope Project ou Domain)
                │
                └──► Group ──M:N──► Role
                       │
                       └──1:N──► User (membership)
```

### 7.3 Rôles et RBAC

| Rôle | Scope | Permissions | Usage |
|---|---|---|---|
| `admin` | Domain `default` | Toutes les opérations, tous les domaines | Administrateurs cloud uniquement |
| `domain_admin` | Domain spécifique | Gestion users, projects, quotas dans le domain | Responsable d'un département/BU |
| `member` | Project | CRUD ressources (VMs, volumes, réseaux) dans le project | Utilisateurs consommateurs |
| `reader` | Project ou Domain | Lecture seule sur les ressources | Auditeurs, monitoring, DPO |
| `hds_operator` | Domain `hds-sante` | `member` + accès aux volumes chiffrés HDS | Personnel habilité HDS |

**Fédération d'identité** : Keystone est connecté à l'AD/LDAP d'entreprise via le backend `mapped` (SAML2 ou OpenID Connect). Les utilisateurs s'authentifient via le SSO corporate. Les groupes LDAP sont mappés aux projects/rôles Keystone :

```
Groupe LDAP              →  Domain Keystone     →  Project    →  Rôle
cloud-admins             →  default             →  admin      →  admin
dept-infra-cloud         →  entreprise-corp     →  prod       →  member
dept-infra-cloud-ro      →  entreprise-corp     →  prod       →  reader
equipe-hds-operateurs    →  hds-sante           →  hds-prod   →  hds_operator
```

### 7.4 Quotas multi-tenant

Les quotas Keystone/Nova/Cinder/Neutron assurent l'isolation des ressources entre tenants :

```yaml
# Quotas type par projet
quota_standard:
  nova:
    instances: 20
    cores: 64
    ram: 131072  # Mo (128 Go)
  cinder:
    volumes: 50
    gigabytes: 2048  # 2 To
    snapshots: 100
  neutron:
    network: 10
    subnet: 20
    port: 200
    router: 5
    floatingip: 10

quota_hds:  # Quotas HDS (plus restrictifs, volumes chiffrés obligatoires)
  nova:
    instances: 10
    cores: 32
    ram: 65536
  cinder:
    volumes: 20
    gigabytes: 1024
    snapshots: 50
```

---

## Annexe A — Matrice de conformité données RGPD/HDS

| Exigence | Mesure technique | Composant | Statut |
|---|---|---|---|
| Chiffrement au repos (HDS) | dm-crypt/LUKS sur OSD + LUKS volumes Cinder | Ceph, Barbican | Implémenté |
| Chiffrement en transit (HDS) | TLS 1.2+ sur tous les segments | Kolla-Ansible TLS | Implémenté |
| Contrôle d'accès (RGPD Art. 32) | RBAC Keystone, policies OpenStack | Keystone | Implémenté |
| Journalisation des accès (HDS) | CADF audit, Vault audit, Ceph ops log | Keystone, Vault, Ceph | Implémenté |
| Droit d'accès (RGPD Art. 15) | Export des données personnelles via API Keystone | Script d'export | À implémenter |
| Droit à l'effacement (RGPD Art. 17) | Workflow de suppression user + ressources | Automation | À implémenter |
| Portabilité (RGPD Art. 20) | Export volumes (qcow2), export objets (S3) | Cinder, RGW | Natif |
| Notification de violation (RGPD Art. 33) | Alerting sur accès anormaux, SIEM | Prometheus, OpenSearch | À implémenter |
| PIA / AIPD (RGPD Art. 35) | Analyse d'impact pour traitement HDS | Document gouvernance | À réaliser |
| Hébergement en France (HDS) | Datacenter français, pas de transfert hors UE | Infrastructure physique | Par conception |

---

*Document généré par l'agent samourai-data-architect — Mission OpenStack Kolla-Ansible / Kayobe*
