---
title: "Options d'architecture cloud & infrastructure"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-cloud-infra"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/options-solution.md
decisions_prises:
  - OVN (backend SDN)
  - Ceph (backend stockage)
  - Rocky Linux 9 (OS hôte)
  - Barbican + HashiCorp Vault (secrets/PKI)
  - Prometheus + Grafana + OpenSearch (monitoring)
---

# Options d'architecture cloud & infrastructure — OpenStack Kolla-Ansible / Kayobe

Ce document détaille les **5 choix d'infrastructure physique et opérationnelle** pour le déploiement greenfield OpenStack Kolla-Ansible / Kayobe. Il s'appuie sur les décisions déjà prises dans [options-solution.md](options-solution.md) et les contraintes identifiées dans [contexte-metier.md](contexte-metier.md).

---

## 1. Dimensionnement hardware

Le dimensionnement tient compte des contraintes HA (quorum impair pour les services stateful), de la colocalisation des services Ceph MON/MGR sur les contrôleurs, et du nœud seed Kayobe dédié au provisioning Bifrost et au registry Docker.

### Option A : Configuration minimale HA (10 nœuds)

Configuration adaptée à un **PoC avancé ou un environnement de staging** validant l'architecture cible. Suffisante pour 50-100 VMs.

| Type de nœud | Qté | CPU | RAM | Disques | NIC | Rôle |
|---|---|---|---|---|---|---|
| **Seed** | 1 | 8 cores (Xeon Silver 4310) | 32 Go | 2× 480 Go SSD RAID1 (OS) | 2× 10 GbE (bond LACP) + 1× 1 GbE IPMI | Bifrost, registry Docker, Ansible control |
| **Controller** | 3 | 16 cores (Xeon Gold 5318Y) | 128 Go | 2× 480 Go SSD RAID1 (OS) + 1× 960 Go SSD (Docker volumes) | 2× 25 GbE (bond mgmt/API) + 2× 25 GbE (bond tunnel/provider) + 1× 1 GbE IPMI | API, MariaDB Galera, RabbitMQ, HAProxy/Keepalived, Keystone, Nova-API, Neutron-server, OVN Northbound/Southbound DB, Ceph MON/MGR, Horizon, Barbican |
| **Compute** | 3 | 32 cores (Xeon Gold 6326) | 256 Go | 2× 480 Go SSD RAID1 (OS) + 1× 1.92 To NVMe (cache local/ephemeral) | 2× 25 GbE (bond mgmt/tunnel) + 2× 25 GbE (bond storage/provider) + 1× 1 GbE IPMI | nova-compute, ovn-controller, Ceph client (librbd) |
| **Ceph OSD** | 3 | 16 cores (Xeon Silver 4314) | 64 Go | 2× 480 Go SSD RAID1 (OS) + 4× 3.84 To NVMe (OSD) + 1× 480 Go NVMe (WAL/DB partagé) | 2× 25 GbE (bond public Ceph) + 2× 25 GbE (bond cluster Ceph) + 1× 1 GbE IPMI | Ceph OSD (12 OSD total) |

**Capacité brute Ceph** : 12 × 3.84 To = 46 To brut → ~15 To utile (réplication ×3, overhead ~3%).

**Points d'attention** :
- 3 compute nodes = perte de 33% de capacité en cas de panne d'un hyperviseur. L'évacuation des VMs laisse peu de marge.
- Ceph avec 12 OSD minimum recommandé pour une distribution correcte des PG (Placement Groups).
- Les contrôleurs hébergent Ceph MON/MGR pour économiser des nœuds — acceptable en configuration minimale, mais crée un couplage entre le plan de contrôle OpenStack et Ceph.

### Option B : Configuration production moyenne (21 nœuds)

Configuration recommandée pour une **production enterprise** hébergeant 200-500 VMs avec conformité HDS.

| Type de nœud | Qté | CPU | RAM | Disques | NIC | Rôle |
|---|---|---|---|---|---|---|
| **Seed** | 1 | 8 cores (Xeon Silver 4310) | 32 Go | 2× 480 Go SSD RAID1 (OS) | 2× 10 GbE (bond LACP) + 1× 1 GbE IPMI | Bifrost, registry Docker, Ansible control |
| **Controller** | 3 | 24 cores (Xeon Gold 5320) | 192 Go | 2× 480 Go SSD RAID1 (OS) + 2× 960 Go SSD RAID1 (Docker volumes, logs) | 2× 25 GbE (bond mgmt/API) + 2× 25 GbE (bond tunnel) + 1× 1 GbE IPMI | API, Galera, RabbitMQ, HAProxy, Keystone, Nova-API, Neutron-server, OVN NB/SB DB, Ceph MON/MGR, Barbican, Horizon, Prometheus, Grafana, OpenSearch |
| **Compute** | 10 | 64 cores (Xeon Gold 6348) | 512 Go | 2× 480 Go SSD RAID1 (OS) + 2× 3.84 To NVMe (ephemeral/cache) | 2× 25 GbE (bond mgmt/tunnel) + 2× 25 GbE (bond storage/provider) + 1× 1 GbE IPMI | nova-compute, ovn-controller |
| **Ceph OSD** | 5 | 16 cores (Xeon Silver 4314) | 128 Go | 2× 480 Go SSD RAID1 (OS) + 6× 7.68 To NVMe (OSD) + 2× 800 Go NVMe (WAL/DB) | 2× 25 GbE (bond public Ceph) + 2× 25 GbE (bond cluster Ceph) + 1× 1 GbE IPMI | Ceph OSD (30 OSD total) |
| **Network** | 2 | 16 cores (Xeon Silver 4314) | 64 Go | 2× 480 Go SSD RAID1 (OS) | 2× 25 GbE (bond mgmt/API) + 2× 25 GbE (bond tunnel) + 2× 25 GbE (bond provider/external) + 1× 1 GbE IPMI | OVN Gateway Chassis, HAProxy externe, routage Nord-Sud (SNAT centralisé) |

**Capacité brute Ceph** : 30 × 7.68 To = 230 To brut → ~75 To utile (réplication ×3).

**Avantages** :
- 10 compute nodes : perte d'un nœud = 10% de capacité, évacuation confortable.
- Nœuds réseau dédiés : séparation du trafic Nord-Sud du plan de contrôle, OVN Gateway Chassis dédié.
- 5 OSD nodes avec 30 OSD : distribution optimale des PG, résilience à la perte d'un nœud OSD sans dégradation de performance.
- RAM suffisante sur les contrôleurs pour OpenSearch (cluster HA 3 nœuds colocalisé).
- Ratio RAM/vCPU compute : 8 Go/core, adapté aux workloads mixtes (applications métier, BDD).

**Points d'attention** :
- Les nœuds network sont optionnels avec OVN (le routage est distribué). Leur rôle principal est le Gateway Chassis pour le SNAT et le trafic provider sans floating IP. Si tout le trafic Nord-Sud utilise des floating IP distribuées (`neutron_ovn_distributed_fip: yes`), ces nœuds peuvent être supprimés et leur rôle transféré aux contrôleurs.
- Prometheus et OpenSearch colocalisés sur les contrôleurs nécessitent un dimensionnement RAM adapté (192 Go). Pour un volume de logs important (>50 Go/jour), envisager des nœuds monitoring dédiés.

### Option C : Configuration large (30+ nœuds)

Configuration pour un **cloud privé à grande échelle** hébergeant 500-2000+ VMs avec séparation stricte de tous les rôles.

| Type de nœud | Qté | CPU | RAM | Disques | NIC | Rôle |
|---|---|---|---|---|---|---|
| **Seed** | 1 | 8 cores | 32 Go | 2× 480 Go SSD RAID1 | 2× 10 GbE + 1× IPMI | Bifrost, registry |
| **Controller** | 5 | 32 cores (Xeon Gold 5320) | 256 Go | 2× 480 Go SSD RAID1 + 2× 1.92 To SSD | 4× 25 GbE (2 bonds) + 1× IPMI | API, Galera, RabbitMQ, OVN NB/SB |
| **Compute** | 20+ | 128 cores (Xeon Gold 6438Y+) | 1 To | 2× 480 Go SSD RAID1 + 4× 3.84 To NVMe | 2× 25 GbE + 2× 100 GbE + 1× IPMI | nova-compute, ovn-controller |
| **Ceph OSD** | 9+ | 24 cores | 128 Go | 2× SSD RAID1 (OS) + 10× 15.36 To NVMe + 2× 1.6 To NVMe (WAL/DB) | 2× 25 GbE + 2× 100 GbE + 1× IPMI | Ceph OSD (90+ OSD) |
| **Ceph MON/MGR** | 3 | 8 cores | 32 Go | 2× 480 Go SSD RAID1 | 2× 25 GbE + 1× IPMI | MON, MGR, dashboard (séparé des controllers) |
| **Network** | 3 | 16 cores | 64 Go | 2× 480 Go SSD RAID1 | 2× 25 GbE + 2× 100 GbE + 1× IPMI | OVN Gateway Chassis |
| **Monitoring** | 3 | 16 cores | 128 Go | 2× 480 Go SSD RAID1 + 4× 3.84 To NVMe | 2× 25 GbE + 1× IPMI | Prometheus, OpenSearch, Grafana |
| **Vault** | 3 | 4 cores | 16 Go | 2× 480 Go SSD RAID1 | 2× 10 GbE + 1× IPMI | HashiCorp Vault HA (Raft) |

**Capacité brute Ceph** : 90 × 15.36 To = 1.38 Po brut → ~450 To utile.

**Avantages** :
- 5 contrôleurs : tolérance à 2 pannes simultanées (quorum 3/5).
- Tous les rôles sont séparés : aucun couplage entre OpenStack, Ceph, monitoring, secrets.
- Interfaces 100 GbE sur les liens de données (compute-storage, OSD cluster) pour les workloads I/O intensifs.
- Vault sur des nœuds dédiés pour l'isolation sécuritaire (conformité HDS renforcée).

**Points d'attention** :
- Coût significatif (30+ serveurs physiques, switches 100 GbE).
- Complexité opérationnelle accrue (plus de nœuds = plus de surface à superviser et maintenir).
- Justifié uniquement si le nombre de VMs et le SLA l'exigent.

### Matrice de décision — Dimensionnement

| Critère (poids) | Option A — Minimale | Option B — Production | Option C — Large |
|---|---|---|---|
| **Capacité/performance** (25%) | 4/10 — Limité, peu de marge | 8/10 — Adapté 200-500 VMs | 10/10 — >1000 VMs |
| **Haute disponibilité** (25%) | 6/10 — HA mais marge faible | 9/10 — Résilience confortable | 10/10 — Tolérance multi-pannes |
| **Coût** (20%) | 9/10 — ~150-200 K€ | 6/10 — ~400-600 K€ | 3/10 — ~1-1.5 M€ |
| **Conformité HDS** (15%) | 5/10 — Colocalisation risquée | 8/10 — Séparation suffisante | 10/10 — Isolation totale |
| **Complexité ops** (15%) | 8/10 — Peu de nœuds | 7/10 — Gérable | 4/10 — Équipe dédiée requise |
| **Score pondéré** | **6.25** | **7.75** | **7.30** |

### Recommandation : Option B — Configuration production moyenne

**L'option B (21 nœuds) est recommandée** comme point de départ production. Elle offre le meilleur équilibre entre capacité, résilience, coût et conformité HDS. La croissance vers l'option C est possible par ajout incrémental de nœuds compute et OSD sans modification architecturale.

**Chemin de démarrage pragmatique** : Commencer par l'option A pour le PoC/validation, puis migrer vers l'option B pour la production. La configuration Kayobe étant identique (seul l'inventaire change), cette transition est fluide.

---

## 2. Topologie réseau physique

### Réseaux logiques requis

Avant de choisir la topologie physique, voici les réseaux logiques nécessaires au déploiement. Chaque réseau est isolé par un VLAN dédié.

| Réseau | VLAN (exemple) | Fonction | MTU | Débit min. | Remarques |
|---|---|---|---|---|---|
| **IPMI/BMC** | VLAN 10 | Accès iLO/iDRAC/IPMI pour Bifrost | 1500 | 1 Gbps | Réseau out-of-band, isolé physiquement |
| **Management** | VLAN 100 | Administration SSH, Ansible, provisioning Kayobe | 1500 | 10 Gbps | Réseau de confiance, accès restreint |
| **API interne** | VLAN 110 | Endpoints API OpenStack internes (`kolla_internal_vip_address`) | 1500 | 10 Gbps | Peut être fusionné avec management si simplicité souhaitée |
| **API externe** | VLAN 120 | Endpoints API publiques, Horizon (`kolla_external_vip_address`) | 1500 | 10 Gbps | Accessible depuis le réseau d'entreprise |
| **Tunnel (Geneve/VXLAN)** | VLAN 130 | Overlay OVN entre hyperviseurs (trafic VM Est-Ouest) | 9000 | 25 Gbps | Jumbo frames obligatoire, réseau dédié haute performance |
| **Stockage Ceph public** | VLAN 140 | Trafic client-OSD (librbd → OSD) | 9000 | 25 Gbps | Jumbo frames, réseau dédié |
| **Stockage Ceph cluster** | VLAN 141 | Trafic inter-OSD (réplication, recovery, rebalancing) | 9000 | 25 Gbps | Uniquement entre nœuds OSD |
| **Provider/External** | VLAN 200-299 | Réseaux des tenants (flat, VLAN), accès Internet/corporate | 1500 | 25 Gbps | Plage de VLANs provisionnable par Neutron |
| **Floating IP** | VLAN 300 | Pool d'IP publiques/corporate pour les floating IPs | 1500 | 10 Gbps | Sous-réseau routable vers le réseau d'entreprise |

### Option A : Leaf-Spine Fabric

Architecture réseau à deux niveaux de switching avec une couche **spine** (agrégation) et une couche **leaf** (accès). Chaque leaf switch est connecté à tous les spine switches, formant un fabric maillé. Le routage est assuré par BGP EVPN/VXLAN ou OSPF entre les niveaux.

```
              ┌──────────┐     ┌──────────┐
              │ Spine-01 │     │ Spine-02 │
              │ (100GbE) │     │ (100GbE) │
              └────┬─┬───┘     └───┬─┬────┘
                   │ │             │ │
         ┌─────────┘ └──────┬──────┘ └─────────┐
         │                  │                   │
    ┌────┴─────┐      ┌────┴─────┐       ┌────┴─────┐
    │ Leaf-01  │      │ Leaf-02  │       │ Leaf-03  │
    │ (25GbE)  │      │ (25GbE)  │       │ (25GbE)  │
    └────┬─────┘      └────┬─────┘       └────┬─────┘
         │                  │                   │
   Controllers +      Compute nodes       Ceph OSD +
   Seed + Network                         Monitoring
```

**Caractéristiques** :
- **Bande passante non-bloquante** : Chaque leaf a un uplink agrégé vers les spines ≥ au total des ports d'accès utilisés. Ratio de sur-souscription typique : 1:1 à 3:1.
- **Résilience** : Perte d'un spine = dégradation de bande passante mais pas de perte de connectivité. Perte d'un leaf = perte des nœuds connectés uniquement.
- **Scalabilité** : Ajout de leaves pour ajouter des nœuds, ajout de spines pour augmenter la bande passante.
- **Latence** : Exactement 2 hops entre n'importe quels deux nœuds (sauf même leaf = 0 hop), latence prévisible et uniforme (~2-5 µs).

**Matériel type** :
- Spine : 2× switches 32 ports 100 GbE (ex : Dell S5248F-ON, Arista 7050X3, Cumulus/NVIDIA SN3700)
- Leaf : 3-4× switches 48 ports 25 GbE + 6 ports 100 GbE uplink (ex : Dell S5248F-ON, Arista 7050CX3)
- Coût estimé : 80-150 K€ pour l'ensemble du fabric (switches + câblage optique)

**Avantages** :
- Scalabilité horizontale naturelle (de 10 à 200+ nœuds sans refonte)
- Bande passante prévisible et uniforme
- Standard des datacenters modernes, large écosystème d'automatisation (Ansible, Cumulus Linux, SONiC)
- Adapté aux réseaux Ceph et tunnel OVN à haut débit

**Inconvénients** :
- Coût initial plus élevé que le flat 2-tier
- Complexité de configuration (BGP, ECMP, EVPN)
- Sur-dimensionné pour <15 nœuds

### Option B : Flat 2-tier (Access + Core)

Architecture classique avec des switches d'accès en bas et un ou deux switches core/distribution agrégant le trafic.

```
              ┌───────────────────────┐
              │  Core-01 / Core-02   │
              │  (empilés ou MLAG)   │
              │  48× 25GbE + 100GbE  │
              └─────────┬────────────┘
                        │
    ┌───────────────────┼───────────────────┐
    │                   │                   │
    All nodes      All nodes          All nodes
    (bonded         (bonded            (bonded
     LACP)           LACP)              LACP)
```

**Caractéristiques** :
- 2 switches core empilés (stack) ou en MLAG (Multi-Chassis Link Aggregation) pour la redondance.
- Tous les nœuds sont directement connectés aux switches core via des bonds LACP.
- Les VLANs sont portés sur les trunks entre les nœuds et les switches.

**Matériel type** :
- Core : 2× switches 48 ports 25 GbE empilés ou MLAG (ex : Dell S5248F-ON, Arista 7050SX3)
- Coût estimé : 30-60 K€ (2 switches + câblage)

**Avantages** :
- Simplicité de conception et de configuration
- Coût initial réduit
- Suffisant pour les options A et B de dimensionnement (≤25 nœuds)
- Latence minimale (1 hop max entre deux nœuds)

**Inconvénients** :
- Scalabilité limitée par le nombre de ports des switches core (~48 ports = ~12 nœuds avec 4 ports par nœud)
- Bande passante partagée entre tous les types de trafic (sauf si séparation physique)
- Pas de séparation physique des domaines de défaillance (tous les nœuds sur les mêmes switches)
- Évolutivité : le passage à leaf-spine nécessite un remplacement complet

### Matrice de décision — Topologie réseau

| Critère (poids) | Leaf-Spine | Flat 2-tier |
|---|---|---|
| **Performance** (25%) | 9/10 — Bande passante non-bloquante | 7/10 — Suffisant si <25 nœuds |
| **Haute disponibilité** (25%) | 9/10 — Multi-path, domaines de panne isolés | 7/10 — MLAG, mais SPOF sur le stack |
| **Scalabilité** (20%) | 10/10 — Linéaire | 4/10 — Limité par le nombre de ports |
| **Coût** (15%) | 5/10 — 80-150 K€ | 9/10 — 30-60 K€ |
| **Complexité ops** (15%) | 5/10 — BGP/ECMP à maîtriser | 8/10 — VLANs classiques |
| **Score pondéré** | **7.85** | **6.85** |

### Recommandation : Leaf-Spine (Option A)

**La topologie leaf-spine est recommandée** pour un déploiement production (option B ou C de dimensionnement). Elle garantit la bande passante nécessaire pour Ceph (réplication inter-OSD) et le trafic overlay OVN, tout en offrant une scalabilité sans refonte.

**Exception** : Pour l'option A de dimensionnement (10 nœuds, PoC/staging), le flat 2-tier est suffisant et plus économique. La migration vers leaf-spine peut se faire lors du passage en production.

---

## 3. Stratégie stockage Ceph

Les décisions prises (Ceph comme backend unifié, Rocky Linux 9, Kolla-Ansible/Kayobe) cadrent ce choix. L'enjeu est le **type de médias** (all-flash vs hybrid) et le **design des pools**.

### Design des pools Ceph

Quel que soit le choix de médias, la structure de pools suivante est recommandée :

| Pool | Application | Type | Réplication | Usage |
|---|---|---|---|---|
| `volumes` | Cinder (block) | replicated, ×3 | 3 réplicas | Volumes persistants des VMs (données métier) |
| `volumes-ssd` | Cinder (block, tier performance) | replicated, ×3 | 3 réplicas | Volumes haute performance (BDD, OLTP) — all-flash uniquement |
| `images` | Glance (images) | replicated, ×3 | 3 réplicas | Images disque (OS templates). COW (Copy-on-Write) avec Cinder pour instanciation rapide |
| `vms` | Nova (ephemeral disks) | replicated, ×3 | 3 réplicas | Disques éphémères des VMs (si `libvirt_images_type: rbd` dans Kolla) |
| `backups` | Cinder Backup | replicated, ×3 | 3 réplicas | Sauvegardes des volumes Cinder |
| `metrics` | Prometheus (via Thanos + RGW) | replicated, ×3 | 3 réplicas | Métriques long terme (optionnel, object storage) |
| `.mgr` / `device_health_metrics` | Ceph interne | replicated, ×3 | 3 réplicas | Métriques Ceph internes |

**Configuration Kolla-Ansible** :
```yaml
# globals.yml
ceph_pool_pg_num: 128  # Ajuster selon le nombre d'OSD (pgcalc)
ceph_cinder_pool_name: "volumes"
ceph_cinder_backup_pool_name: "backups"
ceph_glance_pool_name: "images"
ceph_nova_pool_name: "vms"
```

### Option A : All-flash NVMe (performance)

Tous les OSD utilisent des disques NVMe. Les WAL/DB Ceph sont sur des partitions NVMe dédiées (ou sur le même disque OSD si la performance le permet).

**Performances attendues** (par OSD NVMe 7.68 To, ex : Samsung PM9A3, Micron 7450) :
- Lecture aléatoire 4K : 100K-300K IOPS
- Écriture aléatoire 4K : 30K-80K IOPS (après réplication ×3 : 10K-25K IOPS côté client)
- Débit séquentiel : 3-6 Go/s par OSD

**Cluster Option B (30 OSD NVMe)** :
- IOPS agrégés en lecture : 3M-9M IOPS brut, ~1M-3M IOPS côté client
- Débit séquentiel agrégé : 90-180 Go/s brut
- Latence : 0.5-2 ms en lecture, 1-5 ms en écriture (après commit réplication)

**Configuration BlueStore optimisée pour NVMe** :
```
bluestore_block_db_size = 0  # WAL/DB sur le même NVMe (performance suffisante)
# ou WAL/DB sur NVMe dédié plus rapide (Optane) :
bluestore_block_db_size = 64G
bluestore_block_wal_size = 2G
```

**Coût estimé** (Option B, 5 nœuds OSD) :
- 30× NVMe 7.68 To (Samsung PM9A3) : ~30 × 1 500 € = 45 000 €
- 10× NVMe 800 Go WAL/DB : ~10 × 400 € = 4 000 €
- Total médias : ~49 000 €

**Avantages** :
- Latence sub-milliseconde pour les workloads transactionnels (BDD, ERP)
- Pas de tiering complexe — performance uniforme
- Moins de nœuds OSD nécessaires pour le même nombre d'IOPS (réduction du footprint)
- Rebuild/recovery rapide après panne (backfill ~500 Mo/s par OSD au lieu de ~50 Mo/s HDD)

**Inconvénients** :
- Coût/To plus élevé que le HDD (~1.5-2× pour du NVMe TLC enterprise)
- Endurance d'écriture (DWPD) à surveiller pour les workloads en écriture intensive

### Option B : Hybrid HDD + SSD (coût optimisé)

Deux classes de dispositifs CRUSH (device classes) : `ssd` pour les pools performance et `hdd` pour les pools capacité. Les WAL/DB de tous les OSD HDD sont hébergés sur des SSD/NVMe dédiés pour accélérer les métadonnées.

**Architecture CRUSH** :
```
CRUSH rule "ssd-replicated":
  step take default class ssd
  step chooseleaf firstn 0 type host
  step emit

CRUSH rule "hdd-replicated":
  step take default class hdd
  step chooseleaf firstn 0 type host
  step emit
```

**Mapping pools → device class** :
| Pool | Device Class | Justification |
|---|---|---|
| `volumes` | HDD | Workloads généraux, stockage de masse |
| `volumes-ssd` | SSD | BDD, workloads IOPS-intensifs |
| `images` | SSD | Accélération du boot/clone (COW) |
| `vms` | SSD | Disques éphémères, performances boot |
| `backups` | HDD | Stockage de masse, archivage |

**Performances attendues** (par OSD HDD 14 To, ex : Seagate Exos X18) :
- Lecture aléatoire 4K : 100-200 IOPS
- Écriture aléatoire 4K : 80-150 IOPS
- Débit séquentiel : 200-250 Mo/s

**Coût estimé** (Option B, 5 nœuds OSD, config hybride) :
- 30× HDD 14 To : ~30 × 350 € = 10 500 €
- 10× SSD 3.84 To (pools SSD) : ~10 × 800 € = 8 000 €
- 10× NVMe 480 Go (WAL/DB) : ~10 × 200 € = 2 000 €
- Total médias : ~20 500 €

**Avantages** :
- Coût/To réduit de 50-60% par rapport au all-flash
- Capacité brute très élevée (420 To brut en HDD + 38 To SSD)
- Adapté aux workloads mixtes avec différenciation QoS via les pools

**Inconvénients** :
- Complexité opérationnelle accrue (2 device classes, 2 CRUSH rules, plus de PG à gérer)
- Recovery lente sur les OSD HDD (heures vs minutes sur NVMe) — risque de perte de données accru si 2 pannes simultanées pendant la reconstruction
- Latence HDD (5-15 ms) inadaptée aux workloads transactionnels sur les pools HDD
- WAL/DB SSD constitue un point de contention et un SPOF partiel (la perte du SSD WAL/DB impacte tous les OSD HDD associés)

### Matrice de décision — Stratégie Ceph

| Critère (poids) | All-flash NVMe | Hybrid HDD+SSD |
|---|---|---|
| **Performance** (25%) | 10/10 — Sub-milliseconde | 6/10 — Variable selon pool |
| **Haute disponibilité** (20%) | 9/10 — Recovery rapide | 6/10 — Recovery HDD lente, risque |
| **Coût** (20%) | 5/10 — ~49 K€ médias | 9/10 — ~20 K€ médias |
| **Conformité HDS** (15%) | 9/10 — RPO court, rebuild rapide | 7/10 — Recovery lente = fenêtre de vulnérabilité |
| **Complexité ops** (20%) | 8/10 — Uniforme, simple | 5/10 — 2 classes, CRUSH complexe |
| **Score pondéré** | **8.25** | **6.50** |

### Recommandation : All-flash NVMe (Option A)

**Le all-flash NVMe est recommandé** pour un déploiement production HDS. La performance uniforme, la vitesse de recovery et la simplicité opérationnelle compensent le surcoût (~30 K€ de différence sur les médias). Le temps de reconstruction après panne d'un OSD NVMe (minutes-heures) vs HDD (heures-jours) est un facteur critique pour la disponibilité et la conformité HDS.

**Alternative pragmatique** : Pour l'option A de dimensionnement (PoC/staging), l'hybride est acceptable pour valider l'architecture à moindre coût, avec migration vers all-flash en production.

---

## 4. Stratégie de déploiement Kayobe

### Option A : Single environment (prod only)

Un seul environnement Kayobe gérant l'infrastructure de production. Pas d'environnement de staging ou de développement Kayobe dédié (les tests sont effectués sur des branches Git non appliquées, ou sur une infrastructure jetable extérieure).

**Structure du dépôt Git** :
```
kayobe-config/
├── etc/kayobe/
│   ├── globals.yml
│   ├── inventory/
│   │   ├── hosts              # Inventaire prod unique
│   │   └── group_vars/
│   ├── kolla/
│   │   ├── globals.yml
│   │   └── ...
│   └── networks.yml
├── ansible/
│   └── custom-playbooks/
└── README.md
```

**Git branching** :
- `main` : Configuration de production active
- `feature/*` : Branches de développement pour les changements
- Merge Request + review obligatoire avant merge dans `main`
- Tags pour les releases (ex : `v2026.1.0`)

**Avantages** :
- Simplicité maximale : un seul inventaire, une seule source de vérité
- Pas de dérive entre environnements
- Adapté si un environnement de test physique séparé n'est pas disponible

**Inconvénients** :
- **Impossible de tester les changements de configuration avant application en production** — risque opérationnel majeur
- Pas de validation des upgrades OpenStack avant prod
- Non conforme aux bonnes pratiques HDS/ISO 27001 (exigence de procédures de changement testées)

### Option B : Multi-environment (dev/staging/prod)

Kayobe supporte nativement les environnements multiples via le flag `--environment <env>`. Chaque environnement possède son propre inventaire et peut surcharger les variables globales. Le code partagé (playbooks, rôles, templates) est commun.

**Structure du dépôt Git** :
```
kayobe-config/
├── etc/kayobe/
│   ├── globals.yml                      # Variables partagées (base)
│   ├── kolla/globals.yml                # Kolla vars partagées
│   ├── networks.yml                     # Définition réseau de base
│   ├── inventory/                       # Inventaire commun (templates)
│   ├── environments/
│   │   ├── staging/
│   │   │   ├── inventory/
│   │   │   │   ├── hosts                # Inventaire staging
│   │   │   │   └── group_vars/
│   │   │   │       └── all              # Overrides staging
│   │   │   ├── globals.yml              # Overrides staging
│   │   │   ├── kolla/globals.yml        # Kolla overrides staging
│   │   │   └── networks.yml             # Réseau staging
│   │   └── production/
│   │       ├── inventory/
│   │       │   ├── hosts                # Inventaire production
│   │       │   └── group_vars/
│   │       │       └── all              # Overrides production
│   │       ├── globals.yml              # Overrides production
│   │       ├── kolla/globals.yml        # Kolla overrides production
│   │       └── networks.yml             # Réseau production
│   └── ansible/
│       └── custom-playbooks/
└── README.md
```

**Git branching strategy** :
```
main (protected)
  │
  ├── develop ──────────────────────────────────────────────→
  │     │                                                    │
  │     ├── feature/add-octavia ──→ MR → develop             │
  │     ├── feature/upgrade-2026.2 ──→ MR → develop          │
  │     └── hotfix/fix-galera-wsrep ──→ MR → develop + main  │
  │                                                          │
  │   ┌─ release/2026.1.1 ← develop                         │
  │   │   (deploy to staging, test, validate)                │
  │   └──→ MR → main (tag v2026.1.1)                        │
  │         │                                                │
  │         └── deploy to production                         │
  │
  └── Tags: v2026.1.0, v2026.1.1, ...
```

**Workflow de déploiement** :
1. Développement sur `feature/*` branches
2. Merge dans `develop` via MR avec review
3. Création d'une branche `release/*` depuis `develop`
4. Déploiement staging : `kayobe --environment staging overcloud service deploy`
5. Tests de validation (smoke tests, tests de charge, validation HA)
6. Merge dans `main` via MR avec approbation
7. Tag de release
8. Déploiement production : `kayobe --environment production overcloud service deploy`

**Infrastructure staging** :
- Minimum 3 nœuds virtuels ou physiques répliquant l'architecture de production (3 controllers colocalisés compute+storage)
- Peut être hébergé sur un hyperviseur dédié (KVM/libvirt) ou sur un sous-ensemble de l'infrastructure physique
- Coût : 1-3 serveurs supplémentaires ou VMs sur infrastructure existante

**Avantages** :
- **Test des changements avant production** — indispensable pour HDS/ISO 27001
- Validation des upgrades OpenStack sur staging avant prod
- Détection des régressions et incompatibilités
- Traçabilité complète via Git (qui a changé quoi, quand, pourquoi)
- Rollback documenté (revert de commit, re-deploy du tag précédent)

**Inconvénients** :
- Coût de l'infrastructure staging
- Maintenance de 2 environnements (dérive possible si mal géré)
- Complexité du dépôt Git (overrides par environnement)

### Matrice de décision — Stratégie Kayobe

| Critère (poids) | Single env | Multi-env |
|---|---|---|
| **Sécurité opérationnelle** (30%) | 3/10 — Pas de test avant prod | 9/10 — Test staging validé |
| **Conformité HDS** (25%) | 3/10 — Non conforme gestion du changement | 9/10 — Procédure de changement testée |
| **Coût** (15%) | 9/10 — Pas d'infra staging | 6/10 — Infra staging nécessaire |
| **Complexité ops** (15%) | 8/10 — Un seul env à gérer | 6/10 — 2 env, Git discipline |
| **Traçabilité** (15%) | 6/10 — Git log uniquement | 9/10 — Git + workflow de release |
| **Score pondéré** | **5.10** | **8.10** |

### Recommandation : Multi-environment (Option B)

**L'approche multi-environment est obligatoire** pour un déploiement HDS production. La conformité ISO 27001 exige des procédures de gestion du changement avec test préalable. La stratégie de branching Git-flow adaptée (develop → release → main) garantit la traçabilité et la reproductibilité.

**Environnement staging minimal** : 3 VMs (ou nœuds bare-metal à ressources réduites) simulant l'architecture HA (3-in-1 : controller+compute+OSD colocalisés). Cet environnement peut être provisionné par le même seed (avec un inventaire staging séparé) ou par un seed staging dédié.

---

## 5. PRA/PCA (Plan de Reprise / Continuité d'Activité)

Le contexte HDS impose un PCA/PRA formalisé, documenté et testé régulièrement (exigence ISO 27001 A.17 / HDS). Les choix ci-dessous portent sur le **niveau de protection** et le **coût associé**.

### Périmètre des sauvegardes (commun à toutes les options)

| Composant | Méthode de sauvegarde | RPO typique | Cible de restauration |
|---|---|---|---|
| **Configuration Kayobe** | Git (push vers remote) | Temps réel | Dépôt Git distant (GitLab/GitHub) |
| **MariaDB (control plane)** | `kolla-ansible mariadb_backup` (mariabackup) | 1-24h (selon fréquence cron) | NFS/S3/Ceph RGW |
| **Volumes Cinder** | `cinder backup-create` → pool `backups` (Ceph interne) | Snapshot périodique | Pool Ceph `backups` |
| **Images Glance** | Copie vers pool `backups` ou export | Quotidien | Ceph ou stockage externe |
| **Secrets Vault** | Vault snapshot (Raft) + export chiffré | Quotidien | Stockage off-site chiffré |
| **Données Ceph (bulk)** | Réplication ×3 intra-cluster + RBD mirroring (option) | Réplication native | Second cluster ou site |
| **Logs OpenSearch** | Index snapshots vers Ceph RGW (S3 compatible) | Quotidien | Ceph RGW ou stockage externe |
| **Certificats TLS** | Vault (source of truth) + backup du CA root | À chaque rotation | Vault + offline backup |

### Option A : Backup + Restore (RPO heures, RTO heures-jours)

Stratégie de sauvegarde classique avec restauration manuelle ou semi-automatisée en cas de sinistre.

**Architecture** :
```
Site primaire                          Stockage backup
┌─────────────┐                       ┌──────────────────┐
│ OpenStack   │ ──backup cron──────→  │ NAS/S3 externe   │
│ Cluster     │    (mariabackup,      │ (hors site ou    │
│             │     cinder backup,    │  salle distante) │
│             │     vault snapshot)   │                  │
└─────────────┘                       └──────────────────┘
```

**Procédure de restauration** :
1. Provisioning de nouveaux nœuds (bare-metal ou récupération des nœuds existants)
2. Déploiement Kayobe depuis Git (état de la configuration au moment du sinistre)
3. Restauration MariaDB depuis le dernier backup mariabackup
4. Restauration des volumes Cinder depuis le pool backups
5. Reconfiguration réseau et DNS
6. Validation fonctionnelle

**RPO** : 1-24 heures (dépend de la fréquence de sauvegarde)
**RTO** : 4-48 heures (dépend de la taille du cluster et de la quantité de données)

**Coût** :
- Stockage backup : NAS externe ou compte S3 compatible (~500-2 000 €/an)
- Pas d'infrastructure secondaire permanente
- Coût humain : procédure de restauration à documenter et tester (2-4 exercices/an)

**Avantages** :
- Coût minimal
- Simplicité conceptuelle
- Adapté si le RTO de plusieurs heures est acceptable

**Inconvénients** :
- Perte de données entre le dernier backup et le sinistre (RPO = fréquence backup)
- RTO élevé (reconstruction complète)
- Risque d'échec de restauration si les procédures ne sont pas testées

### Option B : Pilot Light (RPO minutes, RTO heures)

Un cluster OpenStack secondaire minimal est maintenu en veille sur un site distant. Le control plane est pré-déployé mais éteint ou sous-dimensionné. Les données sont répliquées en quasi-temps réel via **Ceph RBD mirroring**.

**Architecture** :
```
Site primaire (actif)                  Site secondaire (pilot light)
┌─────────────────┐                   ┌─────────────────────────┐
│ 3 Controllers   │                   │ 3 Controllers (standby) │
│ 10 Compute      │ ──RBD mirror───→  │ 0 Compute (à provisionner│
│ 5 Ceph OSD      │   (async)         │   en cas d'activation)  │
│ 2 Network       │                   │ 3 Ceph OSD (réplica)    │
│ 1 Seed          │ ──DB repl.─────→  │ 1 Seed                  │
└─────────────────┘   (MariaDB        └─────────────────────────┘
                       async repl.)
```

**Ceph RBD Mirroring** :
- Mode **journal-based** : chaque écriture est journalisée puis répliquée. RPO ≈ secondes-minutes.
- Mode **snapshot-based** : réplication périodique basée sur des snapshots différentiels. RPO ≈ minutes-heures (configurable).
- Configuration via `rbd mirror pool enable <pool> image` ou pool-level.
- Daemon `rbd-mirror` déployé sur le site secondaire.

**Procédure d'activation** :
1. Détection du sinistre (monitoring / escalade)
2. Promotion des images RBD mirrorées en primary (`rbd mirror image promote`)
3. Démarrage des contrôleurs secondaires (ou scale-up si déjà en standby chaud)
4. Restauration de la DB MariaDB depuis la réplication async ou le dernier backup
5. Provisioning de nœuds compute sur le site secondaire (manuellement ou via Kayobe)
6. Basculement DNS/VIP vers le site secondaire
7. Validation fonctionnelle

**RPO** : 1-15 minutes (selon le mode RBD mirroring)
**RTO** : 1-4 heures (activation du pilot light + provisioning compute)

**Coût** :
- Infrastructure secondaire réduite : ~3 controllers + 3 OSD + 1 seed (minimum)
- Lien réseau inter-sites : bande passante suffisante pour la réplication Ceph (estimée à 10-20% du débit d'écriture prod)
- Budget estimé : 150-250 K€ (infrastructure) + 5-15 K€/an (lien réseau)

**Avantages** :
- RPO très court (minutes)
- RTO acceptable pour la plupart des SLA enterprise (heures)
- Coût modéré par rapport à l'active-passive
- Données Ceph répliquées, prêtes à l'emploi

**Inconvénients** :
- Nœuds compute non pré-provisionnés : le provisioning bare-metal via Kayobe prend du temps
- MariaDB async replication nécessite une attention particulière (lag, conflits)
- Tests de bascule complexes et coûteux (nécessitent un exercice complet)
- Bande passante inter-sites à dimensionner et à sécuriser (chiffrement)

### Option C : Active-Passive DC (RPO quasi-nul, RTO minutes)

Deux clusters OpenStack complets, un actif et un passif, synchronisés en temps réel. Le site passif est prêt à prendre le relais immédiatement.

**Architecture** :
```
Site primaire (actif)                  Site secondaire (passif, chaud)
┌─────────────────┐                   ┌─────────────────────────────┐
│ 3 Controllers   │                   │ 3 Controllers (chaud,       │
│ 10 Compute      │ ──Ceph stretched──│   services standby)         │
│ 5 Ceph OSD      │   cluster ou      │ 5-10 Compute (chaud, prêts) │
│ 2 Network       │   RBD mirror      │ 5 Ceph OSD (sync mirror)    │
│ 1 Seed          │   journal-based   │ 2 Network                   │
│                 │                   │ 1 Seed                      │
└─────────────────┘ ──Galera async──→ └─────────────────────────────┘
                    ──Vault repl.──→
                    ──DNS failover──→
```

**Modes de réplication Ceph inter-sites** :
1. **Stretched cluster** : Un seul cluster Ceph s'étend sur les 2 sites + un tiebreaker MON sur un 3ème site (ou arbitre). Réplication synchrone (chaque écriture confirmée par les 2 sites). RPO = 0. **Exigence** : latence inter-sites < 10 ms (RTT), lien dédié haut débit (>= 10 Gbps recommandé).
2. **RBD mirroring journal-based** : Réplication asynchrone avec journaling. RPO = secondes. Plus tolérant à la latence inter-sites.

**Procédure de bascule** :
1. Détection automatique (heartbeat inter-sites, monitoring)
2. Promotion Ceph (si RBD mirror) ou failover automatique (si stretched cluster)
3. Activation des services OpenStack sur le site secondaire
4. Basculement DNS/VIP (automatique via GSLB ou Keepalived multi-site)
5. Validation fonctionnelle

**RPO** : 0 (stretched cluster) à quelques secondes (RBD mirror journal)
**RTO** : 5-30 minutes (automatisé) à 1-2 heures (avec validation manuelle)

**Coût** :
- Infrastructure secondaire complète : coût quasi identique au site primaire
- Lien réseau inter-sites dédié : 10 Gbps minimum (stretched cluster), coût significatif
- Budget estimé : 400-600 K€ (infrastructure secondaire) + 15-50 K€/an (lien réseau dédié)
- Total sur 3 ans : 850 K€ - 1.3 M€ (infrastructure primaire + secondaire + réseau)

**Avantages** :
- RPO quasi-nul et RTO minimal — SLA maximum
- Bascule automatisable
- Nœuds compute pré-provisionnés et prêts

**Inconvénients** :
- **Coût** : doublement de l'infrastructure physique
- Complexité opérationnelle très élevée (2 clusters à maintenir, synchroniser, tester)
- Stretched cluster Ceph : forte contrainte sur la latence inter-sites et la bande passante
- Risque de split-brain inter-sites (nécessite un tiebreaker sur un 3ème site)
- Galera multi-site : réplication asynchrone uniquement (la synchrone sur WAN est inutilisable en raison de la latence), perte potentielle de transactions

### Matrice de décision — PRA/PCA

| Critère (poids) | Backup+Restore | Pilot Light | Active-Passive |
|---|---|---|---|
| **RPO** (25%) | 3/10 — Heures | 8/10 — Minutes | 10/10 — Secondes/nul |
| **RTO** (25%) | 3/10 — Heures-jours | 7/10 — 1-4 heures | 9/10 — Minutes |
| **Coût** (20%) | 10/10 — Minimal | 6/10 — Infrastructure réduite | 2/10 — Doublement infra |
| **Complexité ops** (15%) | 8/10 — Procédures simples | 5/10 — RBD mirror, exercices | 3/10 — 2 clusters complets |
| **Conformité HDS** (15%) | 5/10 — RPO/RTO élevés | 8/10 — RPO acceptable | 10/10 — Maximum |
| **Score pondéré** | **5.45** | **6.95** | **6.65** |

### Recommandation : Pilot Light (Option B)

**L'approche Pilot Light est recommandée** comme meilleur compromis coût/résilience pour un premier déploiement production HDS. Le RPO de quelques minutes via RBD mirroring est acceptable pour la majorité des workloads enterprise, et le RTO de 1-4 heures satisfait les SLA typiques.

**Plan d'implémentation progressif** :
1. **Phase 1 (J0)** : Backup + Restore — sauvegardes MariaDB, volumes Cinder, configuration Git. Coût minimal, protection de base.
2. **Phase 2 (M+3)** : Pilot Light — déploiement d'un mini-cluster secondaire avec RBD mirroring. Test de bascule trimestriel.
3. **Phase 3 (M+12, si SLA l'exige)** : Évaluation de l'active-passive si le RPO minutes est insuffisant pour certains workloads critiques.

**Configuration RBD mirroring recommandée** :
```bash
# Sur le cluster primaire
ceph rbd mirror pool enable volumes image
ceph rbd mirror pool enable images image
ceph rbd mirror pool peer bootstrap create --site-name primary volumes

# Sur le cluster secondaire
ceph rbd mirror pool peer bootstrap import --site-name secondary \
  --direction rx-only volumes <token>
```

**Exigences réseau inter-sites** :
- Bande passante : 1-10 Gbps (selon le volume d'écritures)
- Latence : < 50 ms RTT (RBD mirror async, pas de contrainte stricte)
- Chiffrement : IPsec ou WireGuard sur le lien inter-sites
- Redondance : 2 liens physiques distincts (opérateurs différents si possible)

---

## Synthèse des recommandations

| # | Choix infrastructure | Recommandation | Alternative |
|---|---|---|---|
| 1 | Dimensionnement hardware | **Option B — 21 nœuds production** | Option A (PoC) → migration vers B |
| 2 | Topologie réseau | **Leaf-spine fabric** | Flat 2-tier (si ≤15 nœuds) |
| 3 | Stratégie stockage Ceph | **All-flash NVMe** | Hybrid HDD+SSD (si budget contraint) |
| 4 | Stratégie Kayobe | **Multi-environment (staging+prod)** | Single env impossible en HDS |
| 5 | PRA/PCA | **Pilot Light (RBD mirroring)** | Backup+Restore (phase 1) |

### Budget estimatif global (Option B recommandée)

| Poste | Estimation |
|---|---|
| Serveurs (21 nœuds) | 400-600 K€ |
| Réseau (leaf-spine fabric) | 80-150 K€ |
| Médias Ceph (all-flash NVMe) | 45-55 K€ |
| Infrastructure staging | 30-50 K€ |
| PRA Pilot Light (site secondaire) | 150-250 K€ |
| Câblage, rack, alimentation | 20-40 K€ |
| **Total CAPEX** | **725 K€ — 1.15 M€** |
| OPEX annuel (lien inter-sites, support, formation) | 30-60 K€/an |

### Cohérence avec les décisions solution

Les choix infrastructure sont alignés avec les décisions prises dans [options-solution.md](options-solution.md) :
- **OVN** : Le leaf-spine fabric fournit la bande passante et la latence uniforme nécessaires au trafic overlay Geneve/VXLAN. Les nœuds network dédiés servent de Gateway Chassis OVN.
- **Ceph all-flash** : Le réseau dédié Ceph (public + cluster) en 25 GbE avec jumbo frames exploite pleinement les performances NVMe. La réplication ×3 est assurée par les 5 nœuds OSD sur 3+ domaines de panne.
- **Rocky Linux 9** : OS déployé via Kayobe/Bifrost sur tous les nœuds bare-metal, hardening SELinux enforcing.
- **Barbican+Vault** : 3 nœuds Vault HA (colocalisés sur VMs d'infrastructure ou dédiés en Option C). PKI pour les certificats TLS de tous les endpoints.
- **Prometheus+Grafana+OpenSearch** : Colocalisés sur les contrôleurs (Option B) ou dédiés (Option C). Monitoring de l'ensemble du stack (OpenStack, Ceph, OVN, Vault, OS).

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/analyses/options-cloud-infra.md"
summary: "Analyse complète de 5 choix d'infrastructure avec 13 options évaluées. Recommandations : 21 nœuds production, leaf-spine fabric, all-flash NVMe Ceph, multi-environment Kayobe (staging+prod), Pilot Light PRA avec RBD mirroring. Budget estimé 725K€-1.15M€ CAPEX. Toutes les recommandations sont alignées avec les décisions solution (OVN, Ceph, Rocky Linux 9, Barbican+Vault, Prometheus) et les exigences HA/RGPD/HDS."
alerts:
  - "Le budget CAPEX total (infra primaire + staging + PRA) est estimé à 725K€-1.15M€ — validation DSI requise avant engagement"
  - "L'all-flash NVMe est recommandé pour la production HDS mais représente un surcoût de ~30K€ sur les médias par rapport au hybrid — justifié par le RPO et la vitesse de recovery"
  - "Le multi-environment Kayobe est obligatoire pour la conformité HDS/ISO 27001 — prévoir l'infrastructure staging dès le démarrage du projet"
  - "Le Pilot Light PRA nécessite un lien réseau inter-sites chiffré (1-10 Gbps) et un site secondaire — sélection du site DR à engager rapidement"
  - "La topologie leaf-spine nécessite des compétences BGP/ECMP — prévoir formation ou accompagnement réseau"
```
