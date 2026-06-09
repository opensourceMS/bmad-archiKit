---
title: "Options d'architecture infrastructure"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-cloud-infra"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'architecture infrastructure

## Conventions

**Notation des matrices de décision** : chaque critère est pondéré (poids de 1 à 5). Chaque option est notée de 1 (faible) à 5 (excellent). Le score pondéré = poids × note. L'option recommandée est celle avec le score total le plus élevé.

**Contexte** : cluster Apache Cassandra 5.0, 6 nœuds (RF=3, 3 racks de 2 nœuds), RHEL 9, air-gapped, workload IoT/SCADA time-series.

---

## 1. Dimensionnement serveurs

### 1.1 Caractérisation du workload

Le workload IoT/SCADA time-series présente les caractéristiques suivantes :

- **Write-heavy** : ratio typique 90% écritures / 10% lectures
- **Ingestion continue** : flux de capteurs 24/7, pas de pic batch prévisible
- **Taille des mutations** : petite (50–500 octets par mesure capteur : timestamp + valeur + métadonnées)
- **Modèle d'accès lecture** : requêtes par équipement sur fenêtre temporelle récente (dernières heures/jours)
- **Compaction TWCS** : I/O de compaction modérés (pas de réécriture inter-fenêtres)
- **Rétention** : TTL typique 6 mois à 2 ans selon la criticité des données

### 1.2 Options

#### Option A — Profil standard (équilibré)

| Ressource | Spécification |
|---|---|
| **CPU** | 16 vCPU / cœurs physiques (Xeon Scalable ou EPYC) |
| **RAM** | 64 Go DDR4/DDR5 ECC |
| **Heap JVM** | 8 Go (Xmx/Xms), reste pour le page cache OS |
| **Stockage données** | 4 × 1 To SSD SATA/NVMe en JBOD (4 To utiles) |
| **Stockage commitlog** | 1 × 200 Go SSD dédié |
| **Stockage OS** | 2 × 480 Go SSD en RAID 1 |
| **Réseau** | 2 × 10 GbE (bonding actif/passif) |

- **Avantages** :
  - Dimensionnement éprouvé pour des clusters Cassandra IoT de taille moyenne
  - Coût matériel maîtrisé (serveurs rack 1U/2U standard)
  - 64 Go RAM laissent ~56 Go de page cache OS après heap JVM — excellent pour les lectures récentes
  - 4 To par nœud × 6 nœuds = 24 To bruts (8 To utiles avec RF=3) — suffisant pour 1–2 ans de rétention à débit modéré
- **Inconvénients** :
  - Peut être sous-dimensionné si le débit d'ingestion dépasse 50 000 écritures/s par nœud
  - 16 cœurs peuvent saturer en cas de compaction intensive + forte charge de lectures simultanées

#### Option B — Profil élevé (haute volumétrie)

| Ressource | Spécification |
|---|---|
| **CPU** | 32 vCPU / cœurs physiques |
| **RAM** | 128 Go DDR4/DDR5 ECC |
| **Heap JVM** | 8–16 Go (ne pas dépasser 16 Go pour éviter les pauses GC longues) |
| **Stockage données** | 6 × 2 To NVMe en JBOD (12 To utiles) |
| **Stockage commitlog** | 1 × 400 Go NVMe dédié |
| **Stockage OS** | 2 × 480 Go SSD en RAID 1 |
| **Réseau** | 2 × 25 GbE (bonding actif/passif) |

- **Avantages** :
  - Marge confortable pour absorber les pics d'ingestion et la croissance
  - 128 Go RAM : page cache OS massif, réduction drastique des lectures disque
  - 12 To par nœud permettent une rétention longue (2+ ans) ou un nombre élevé de capteurs
  - 32 cœurs gèrent les compactions TWCS sans impacter les requêtes client
- **Inconvénients** :
  - Coût matériel ~2× supérieur à l'Option A
  - Surdimensionné pour un débit initial modéré (< 20 000 écritures/s par nœud)
  - La heap JVM ne doit PAS être augmentée proportionnellement à la RAM (8–16 Go maximum)

#### Option C — Profil compact (budget contraint)

| Ressource | Spécification |
|---|---|
| **CPU** | 8 vCPU / cœurs physiques |
| **RAM** | 32 Go DDR4 ECC |
| **Heap JVM** | 8 Go |
| **Stockage données** | 2 × 1 To SSD SATA en JBOD (2 To utiles) |
| **Stockage commitlog** | 1 × 100 Go SSD dédié |
| **Stockage OS** | 2 × 240 Go SSD en RAID 1 |
| **Réseau** | 2 × 10 GbE |

- **Avantages** :
  - Coût matériel minimal
  - Suffisant pour un POC ou un débit très faible (< 5 000 écritures/s par nœud)
- **Inconvénients** :
  - 32 Go RAM laissent seulement 24 Go de page cache — performances de lecture dégradées
  - 8 cœurs insuffisants pour gérer compactions + requêtes sous charge
  - 2 To par nœud limitent la rétention à quelques mois
  - Pas de marge de croissance — remplacement des serveurs nécessaire rapidement
  - **Déconseillé pour la production industrielle**

### 1.3 Matrice de décision

| Critère | Poids | Standard (A) | Élevé (B) | Compact (C) |
|---|:---:|:---:|:---:|:---:|
| Capacité d'ingestion IoT | 5 | 4 (20) | 5 (25) | 2 (10) |
| Performance lecture time-series | 4 | 4 (16) | 5 (20) | 2 (8) |
| Marge de croissance | 4 | 3 (12) | 5 (20) | 1 (4) |
| Coût matériel | 3 | 4 (12) | 2 (6) | 5 (15) |
| Ratio performance/coût | 3 | 5 (15) | 3 (9) | 3 (9) |
| Adéquation production industrielle | 5 | 4 (20) | 5 (25) | 1 (5) |
| **Score total** | | **95** | **105** | **51** |

### 1.4 Recommandation

**Option A — Profil standard** est recommandée comme point de départ, avec les conditions suivantes :

- Si le débit d'ingestion estimé dépasse **30 000 écritures/s par nœud** ou si la volumétrie de données dépasse **3 To utiles par nœud sur 2 ans**, passer à l'Option B.
- L'Option C est **exclue** pour la production industrielle.
- **Règle clé** : ne jamais remplir un disque Cassandra au-delà de **50%** de sa capacité (espace nécessaire pour les compactions et réparations).
- La heap JVM doit rester entre **8 et 16 Go**, indépendamment de la RAM totale. Le reste de la RAM sert au page cache Linux, critique pour les performances de lecture Cassandra.

> **[INFRA-ALERTE-01] Overhead LUKS sur le dimensionnement stockage**
> Le chiffrement LUKS (décision sécurité) ajoute un overhead I/O de 5–15%. En dimensionnant le stockage, appliquer un facteur de réduction de 10% sur les IOPS attendus.

---

## 2. Architecture stockage

### 2.1 Options

#### Option A — DAS SSD SATA en JBOD (sans RAID)

- **Description** : Disques SSD SATA directement attachés aux serveurs, présentés individuellement au système (JBOD). Cassandra gère la réplication au niveau applicatif (RF=3). Chaque disque est un point de montage distinct dans `data_file_directories`.
- **Avantages** :
  - **Pas de RAID** : Cassandra gère la redondance via la réplication. Le RAID est inutile et contre-productif (overhead du contrôleur RAID, rebuild coûteux)
  - Bon rapport coût/performance pour un workload write-heavy
  - Fiabilité SSD SATA largement éprouvée en production Cassandra
  - Remplacement à chaud d'un disque simple (nœud en mode dégradé le temps du remplacement)
  - Compatible LUKS (un volume chiffré par disque)
- **Inconvénients** :
  - Débit séquentiel limité à ~550 Mo/s par disque (SATA 6 Gbps)
  - Latence d'écriture supérieure au NVMe (~100 µs vs ~20 µs)
  - Le nombre de disques par serveur est limité par les baies 2.5"/3.5" disponibles

#### Option B — DAS NVMe en JBOD

- **Description** : Disques NVMe connectés directement via PCIe, présentés individuellement au système. Configuration JBOD identique à l'Option A.
- **Avantages** :
  - **Latence minimale** : ~20 µs en écriture, 3–5× plus rapide que le SATA
  - Débit séquentiel élevé : 3–7 Go/s par disque (PCIe Gen4)
  - IOPS très élevés : 500 000–1 000 000 IOPS par disque
  - Excellent pour les compactions (I/O intensifs en lecture/écriture séquentielle)
  - Réduit la latence des commitlogs (écritures synchrones)
- **Inconvénients** :
  - Coût ~2–3× supérieur au SSD SATA par To
  - Consommation électrique et dissipation thermique supérieures
  - Nombre de slots NVMe limité par la carte mère (typiquement 4–8 slots)
  - Surdimensionné pour un workload write-heavy avec des mutations petites (le goulot d'étranglement est rarement le disque pour des écritures de 50–500 octets)

#### Option C — SAN (Storage Area Network)

- **Description** : Stockage sur un SAN partagé (FC ou iSCSI), avec des LUNs présentées aux serveurs Cassandra.
- **Avantages** :
  - Mutualisation du stockage entre serveurs
  - Snapshots au niveau SAN pour les sauvegardes
  - Provisionnement de capacité flexible
- **Inconvénients** :
  - **Fortement déconseillé pour Cassandra** : latence réseau SAN incompatible avec les exigences de latence d'écriture
  - Point de défaillance centralisé (le SAN devient un SPOF), en contradiction avec l'architecture distribuée de Cassandra
  - Performances I/O imprévisibles (contention avec d'autres workloads sur le SAN)
  - Coût d'infrastructure SAN élevé (switches FC, licences)
  - Anti-pattern reconnu par la communauté Cassandra et les documentation officielles

### 2.2 Séparation des volumes de données

Quelle que soit l'option choisie, la séparation suivante est **obligatoire** :

| Volume | Contenu | Taille type (par nœud) | Exigence I/O |
|---|---|---|---|
| `/` (OS) | Système RHEL 9, binaires Cassandra | 2 × 480 Go RAID 1 | Faible |
| `/var/lib/cassandra/commitlog` | Commitlog (WAL) | 1 disque dédié (100–400 Go) | **Critique** — écritures synchrones séquentielles |
| `/var/lib/cassandra/data` | SSTables (données) | 2–6 disques JBOD | Élevé — lectures et compactions |
| `/var/lib/cassandra/hints` | Hints (replay pour nœuds indisponibles) | Peut partager le disque OS ou commitlog | Modéré, par rafales |
| `/var/lib/cassandra/saved_caches` | Caches sérialisés | Peut partager le disque OS | Faible |

**Le commitlog DOIT résider sur un disque physique distinct des données** pour éviter la contention I/O entre les écritures synchrones du commitlog et les I/O de compaction des SSTables.

### 2.3 Matrice de décision

| Critère | Poids | DAS SSD SATA | DAS NVMe | SAN |
|---|:---:|:---:|:---:|:---:|
| Performance écriture (commitlog) | 5 | 4 (20) | 5 (25) | 2 (10) |
| Performance compaction | 4 | 3 (12) | 5 (20) | 2 (8) |
| Coût par To | 3 | 5 (15) | 2 (6) | 2 (6) |
| Fiabilité / résilience | 4 | 4 (16) | 4 (16) | 3 (12) |
| Latence prévisible | 5 | 4 (20) | 5 (25) | 1 (5) |
| Compatibilité Cassandra (best practice) | 5 | 5 (25) | 5 (25) | 1 (5) |
| Simplicité opérationnelle | 3 | 5 (15) | 4 (12) | 2 (6) |
| **Score total** | | **123** | **129** | **52** |

### 2.4 Recommandation

**Option A — DAS SSD SATA en JBOD** est recommandée pour le déploiement initial, sauf si le budget le permet, auquel cas **Option B — NVMe** est préférable, notamment pour le disque commitlog.

**Compromis optimal** : NVMe pour le commitlog (latence d'écriture critique), SSD SATA pour les données (coût/To avantageux, les compactions TWCS sont peu intensives).

L'**Option C — SAN est exclue**. L'utilisation d'un SAN pour Cassandra est un anti-pattern documenté qui entraîne des latences imprévisibles et une centralisation du point de défaillance.

> **[INFRA-ALERTE-02] Pas de RAID sur les données Cassandra**
> Ne JAMAIS configurer de RAID (0, 1, 5, 6, 10) sur les volumes de données Cassandra. La réplication applicative (RF=3) assure la redondance. Le RAID ajoute un overhead inutile et complexifie le remplacement de disque.

> **[INFRA-ALERTE-03] Séparation commitlog obligatoire**
> Le commitlog DOIT être sur un disque physique séparé des données. Partager le disque entre commitlog et SSTables provoque des latences d'écriture imprévisibles, surtout pendant les compactions.

---

## 3. Architecture réseau

### 3.1 Options

#### Option A — Réseau plat avec firewall host-based (firewalld)

- **Description** : Tous les nœuds Cassandra sur un même VLAN. L'isolation est assurée par les règles `firewalld` sur chaque nœud (whitelist des IP sources par port).
- **Avantages** :
  - Simple à mettre en œuvre (pas de changement réseau requis)
  - Latence inter-nœuds minimale (même segment L2)
  - Configuration firewall via Ansible (reproductible)
- **Inconvénients** :
  - Pas de segmentation réseau réelle (un seul domaine de broadcast)
  - Non conforme IEC 62443 zones/conduits (la base de données et les clients OT sont sur le même segment)
  - Un serveur compromis sur le VLAN peut scanner/attaquer les autres nœuds
  - Pas de visibilité réseau centralisée sur les flux

#### Option B — Segmentation VLAN avec firewall inter-VLAN

- **Description** : Trois VLANs dédiés :
  - **VLAN Cassandra Inter-nœud** : communication gossip et streaming entre les 6 nœuds (ports 7000/7001)
  - **VLAN Cassandra Client** : accès CQL depuis les applications SCADA/IoT (port 9042)
  - **VLAN Management** : accès SSH, JMX, monitoring (ports 22, 7199, 9103)
  
  Chaque nœud dispose de 2–3 interfaces réseau (ou VLAN tagging 802.1Q sur une interface trunk).

- **Avantages** :
  - **Conforme IEC 62443** : zones de sécurité distinctes avec conduits contrôlés
  - Isolation du trafic gossip inter-nœud (haute priorité, faible latence)
  - Trafic client isolé du trafic de management
  - Visibilité et contrôle des flux via firewall/ACL inter-VLAN
  - Possibilité de QoS par VLAN (prioriser le gossip)
- **Inconvénients** :
  - Complexité de configuration réseau supérieure (VLANs, routage inter-VLAN, ACLs)
  - Nécessite la coordination avec l'équipe réseau
  - 2–3 interfaces réseau par serveur (ou trunking 802.1Q)
  - Configuration `cassandra.yaml` avec `listen_address` sur le VLAN inter-nœud et `rpc_address` sur le VLAN client

#### Option C — Segmentation VLAN avec pare-feu dédié (next-gen firewall)

- **Description** : Identique à l'Option B, avec un pare-feu dédié (Palo Alto, Fortinet, Stormshield) entre les VLANs, offrant inspection DPI, IPS et logging centralisé des flux.
- **Avantages** :
  - Niveau de sécurité maximal (inspection applicative, IPS)
  - Logging centralisé des flux réseau
  - Conforme IEC 62443 SL3+
  - Détection d'anomalies réseau (flux inhabituels)
- **Inconvénients** :
  - Coût d'infrastructure significatif (licence pare-feu, matériel)
  - **Risque de latence** : un pare-feu sur le chemin inter-nœud Cassandra peut ajouter de la latence (gossip sensible à la latence)
  - Complexité opérationnelle élevée
  - Point de défaillance potentiel (si le pare-feu tombe, plus de communication inter-nœud)
  - Surdimensionné si le trafic inter-nœud est déjà chiffré en mTLS

### 3.2 Ports et flux réseau

| Port | Protocole | Direction | Usage | VLAN |
|---|---|---|---|---|
| 7000 | TCP | Inter-nœud | Gossip + streaming (ou 7001 avec TLS legacy) | Inter-nœud |
| 9042 | TCP | Client → nœud | CQL natif (chiffré TLS) | Client |
| 7199 | TCP | Management → nœud | JMX (restreint, LOCAL_JMX ou SSL) | Management |
| 9103 | TCP | Monitoring → nœud | Prometheus metrics exporter | Management |
| 22 | TCP | Management → nœud | SSH (accès administration) | Management |
| 123 | UDP | Nœud → NTP server | Synchronisation horaire (chrony) | Management |

### 3.3 Exigence de latence inter-nœuds

La latence inter-nœuds est **critique** pour Cassandra :

- **Cible** : < 1 ms de latence aller-retour entre tout couple de nœuds
- **Maximum tolérable** : < 5 ms (au-delà, risque de timeouts gossip et de faux positifs de détection de panne)
- **Jitter** : < 0.5 ms (la régularité est aussi importante que la valeur absolue)
- **Bande passante** : 10 GbE minimum (streaming de SSTables lors des réparations et ajout de nœuds)

### 3.4 Matrice de décision

| Critère | Poids | Réseau plat (A) | VLAN + firewall (B) | VLAN + NGFW (C) |
|---|:---:|:---:|:---:|:---:|
| Conformité IEC 62443 | 5 | 1 (5) | 5 (25) | 5 (25) |
| Latence inter-nœuds | 5 | 5 (25) | 4 (20) | 3 (15) |
| Isolation des flux | 4 | 1 (4) | 5 (20) | 5 (20) |
| Simplicité opérationnelle | 3 | 5 (15) | 3 (9) | 1 (3) |
| Coût infrastructure | 3 | 5 (15) | 4 (12) | 2 (6) |
| Visibilité / audit réseau | 3 | 1 (3) | 4 (12) | 5 (15) |
| **Score total** | | **67** | **98** | **84** |

### 3.5 Recommandation

**Option B — Segmentation VLAN avec firewall inter-VLAN** est recommandée. Elle offre le meilleur équilibre entre conformité IEC 62443, performance et coût.

**Points clés** :
- Le trafic inter-nœud (gossip) ne doit **pas** traverser un pare-feu avec inspection profonde (risque de latence). Les ACLs L3/L4 sur le switch sont suffisantes car le trafic est déjà chiffré en mTLS.
- `listen_address` : IP sur le VLAN inter-nœud
- `rpc_address` : IP sur le VLAN client (ou `0.0.0.0` avec `broadcast_rpc_address` sur le VLAN client)
- `native_transport_address` (Cassandra 5.0) : à configurer explicitement si différent de `rpc_address`

L'Option C est disproportionnée pour le trafic inter-nœud déjà protégé par mTLS, mais peut être pertinente pour le pare-feu entre le VLAN client et le VLAN inter-nœud si le client l'exige.

> **[INFRA-ALERTE-04] Latence inter-nœuds**
> Toute augmentation de latence inter-nœud au-delà de 2 ms provoque une dégradation des performances globales du cluster (timeouts gossip, streaming ralenti, latence CQL accrue). Tester la latence réseau AVANT le déploiement Cassandra.

> **[INFRA-ALERTE-05] NTP critique**
> La synchronisation horaire (chrony) doit être validée avec un skew < 10 ms entre tous les nœuds. Cassandra utilise les timestamps pour la résolution de conflits (last-write-wins). Un décalage horaire provoque des pertes de données silencieuses.

---

## 4. Supervision et monitoring

### 4.1 Options

#### Option A — Prometheus + Grafana (offline)

- **Description** : Prometheus scrappe les métriques Cassandra via un JMX Exporter (agent Java ou standalone, port 9103). Grafana fournit les dashboards. Alertmanager gère les alertes. Déploiement air-gapped avec les binaires pré-téléchargés.
- **Avantages** :
  - **Standard de facto** pour le monitoring Cassandra : dashboards communautaires matures et maintenus
  - Architecture légère : un seul binaire Prometheus, un seul binaire Grafana
  - Modèle de données time-series natif (adapté aux métriques Cassandra)
  - JMX Exporter : agent Java officiel, métriques exhaustives (latence, compaction, GC, threads, pools, etc.)
  - Alerting flexible via Alertmanager (seuils, agrégation, silencing)
  - Rétention locale des métriques (pas de dépendance réseau pour l'historique)
  - Open source, communauté très active
  - Faible consommation de ressources (un serveur 4 vCPU / 16 Go RAM suffit pour 6 nœuds)
- **Inconvénients** :
  - Pas de monitoring agent-based pour l'OS (nécessite node_exporter en complément)
  - Pas de gestion de configuration centralisée (Prometheus est stateless, config fichier)
  - Dashboards à construire ou importer (pas de wizard)
  - Alerting par notification uniquement (webhook, email) — pas de ticketing intégré

#### Option B — Zabbix (offline)

- **Description** : Serveur Zabbix avec agents Zabbix sur chaque nœud. Monitoring OS + Cassandra via JMX (template Zabbix JMX Gateway ou Zabbix Java Gateway).
- **Avantages** :
  - Solution de monitoring complète (agent OS natif, auto-discovery, triggers, escalades)
  - Interface web intégrée avec dashboards, graphes, inventaire
  - Très populaire dans les entreprises industrielles françaises
  - Gestion des SLA, rapports, historique long terme
  - Agent Zabbix natif pour RHEL 9
  - Templates Cassandra communautaires disponibles
- **Inconvénients** :
  - Architecture plus lourde que Prometheus (serveur Zabbix + PostgreSQL/MySQL + agents + Java Gateway)
  - JMX Gateway Zabbix moins riche que le JMX Exporter Prometheus (métriques moins granulaires)
  - Modèle de polling (actif ou passif) vs scraping — latence de détection potentiellement supérieure
  - Dashboards moins flexibles que Grafana pour les métriques time-series
  - Installation et configuration plus complexes en air-gapped (dépendances PHP, base de données)
  - Communauté Cassandra-spécifique moins active que l'écosystème Prometheus

#### Option C — Solution propriétaire (DataStax Mission Control, Instaclustr, etc.)

- **Description** : Outil de monitoring spécifique à Cassandra, fourni par un éditeur (DataStax, Instaclustr/NetApp, ou équivalent).
- **Avantages** :
  - Conçu spécifiquement pour Cassandra (dashboards dédiés, recommandations automatiques)
  - Support éditeur pour le troubleshooting
  - Fonctionnalités avancées (repair management, capacity planning)
- **Inconvénients** :
  - **Incompatible air-gapped** dans la plupart des cas (SaaS, appels API cloud)
  - Coût de licence significatif
  - Dépendance à un éditeur (vendor lock-in)
  - Souvent lié à DataStax Enterprise (pas Apache Cassandra OSS)
  - Pas d'intégration avec le monitoring existant du client

### 4.2 Métriques Cassandra critiques

| Catégorie | Métriques clés | Seuils d'alerte |
|---|---|---|
| **Latence CQL** | `ReadLatency`, `WriteLatency` (p99) | > 10 ms lecture, > 5 ms écriture |
| **Compaction** | `PendingCompactions`, `CompactionBytesWritten` | PendingCompactions > 50 |
| **GC JVM** | `GCPauseMillis`, `HeapMemoryUsage` | Pause GC > 500 ms, Heap > 85% |
| **Disque** | Utilisation par volume, I/O latence | Utilisation > 50%, latence I/O > 5 ms |
| **Thread pools** | `ActiveTasks`, `PendingTasks` pour chaque pool | PendingTasks > 0 (pools critiques) |
| **Gossip** | `FailureDetector`, `DownEndpoints` | Tout nœud DOWN |
| **Hints** | `TotalHintsInProgress`, `HintsOnDisk` | Hints > 0 (indique un nœud indisponible) |
| **Tombstones** | `TombstoneScannedHistogram` | > 1000 tombstones par lecture |
| **OS (node_exporter)** | CPU, RAM, réseau, NTP skew | NTP skew > 10 ms |

### 4.3 Matrice de décision

| Critère | Poids | Prometheus + Grafana | Zabbix | Propriétaire |
|---|:---:|:---:|:---:|:---:|
| Richesse métriques Cassandra | 5 | 5 (25) | 3 (15) | 5 (25) |
| Compatibilité air-gapped | 5 | 5 (25) | 4 (20) | 1 (5) |
| Légèreté d'infrastructure | 4 | 5 (20) | 3 (12) | 2 (8) |
| Écosystème dashboards Cassandra | 4 | 5 (20) | 3 (12) | 5 (20) |
| Alerting | 3 | 4 (12) | 5 (15) | 4 (12) |
| Intégration monitoring existant | 3 | 4 (12) | 5 (15) | 1 (3) |
| Coût | 3 | 5 (15) | 4 (12) | 1 (3) |
| **Score total** | | **129** | **101** | **76** |

### 4.4 Recommandation

**Option A — Prometheus + Grafana** est recommandée. L'écosystème JMX Exporter + Prometheus est le standard de facto pour le monitoring Cassandra, avec des dashboards communautaires matures et une empreinte infrastructure minimale.

**Architecture cible** :
- 1 serveur monitoring (4 vCPU, 16 Go RAM, 500 Go SSD) — peut être mutualisé
- Prometheus + Alertmanager + Grafana sur ce serveur
- JMX Exporter (agent Java) sur chaque nœud Cassandra
- node_exporter sur chaque nœud pour les métriques OS
- Rétention Prometheus : 30–90 jours (ajustable)

**Si Zabbix est déjà en place** chez le client, l'Option B est un compromis acceptable. Dans ce cas, configurer le JMX Exporter Prometheus en complément pour les métriques Cassandra granulaires, et exporter vers Zabbix via Zabbix Agent 2 (support Prometheus natif).

> **[INFRA-ALERTE-06] JMX Exporter — impact mémoire**
> Le JMX Exporter en mode agent Java consomme de la mémoire dans la JVM Cassandra. Dimensionner la heap en conséquence (+256 Mo). En mode standalone (process séparé), pas d'impact sur la JVM Cassandra mais latence de scraping supérieure.

---

## 5. Stratégie de backup

### 5.1 Options

#### Option A — Snapshots nodetool + scripts de copie offline

- **Description** : Utilisation de `nodetool snapshot` pour créer des snapshots cohérents des SSTables (hardlinks, instantanés). Les fichiers snapshot sont copiés vers un stockage de backup interne (NAS, serveur de backup) via `rsync` ou `scp`. Restauration manuelle via copie des SSTables et `nodetool refresh`.
- **Avantages** :
  - Outil natif Cassandra, zéro dépendance externe
  - Snapshot instantané (hardlinks, pas de copie de données au moment du snapshot)
  - Granularité : snapshot par keyspace ou par table
  - Processus simple et compréhensible
  - Restauration testable facilement
- **Inconvénients** :
  - Snapshots consomment de l'espace disque jusqu'à purge manuelle (`nodetool clearsnapshot`)
  - La copie vers le stockage de backup est manuelle (à scripter/automatiser via cron + Ansible)
  - Pas de gestion centralisée du catalogue de backups
  - Restauration laborieuse sur un cluster complet (6 nœuds × N tables)
  - Pas de compression ni déduplication native
  - Le snapshot ne capture PAS le commitlog non flushé (appeler `nodetool flush` avant le snapshot)

#### Option B — Cassandra Medusa (backup/restore offline)

- **Description** : [Medusa](https://github.com/thelastpickle/cassandra-medusa) est un outil open source de The Last Pickle (Datastax) pour le backup et la restauration de clusters Cassandra. En mode air-gapped, configuré avec un backend de stockage local (filesystem local ou NFS). Gère le catalogue de backups, la purge, la vérification et la restauration coordonnée.
- **Avantages** :
  - **Orchestration complète** : backup coordonné de l'ensemble du cluster en une commande
  - Catalogue de backups avec horodatage et métadonnées
  - Restauration de cluster complète ou partielle (par table, par nœud)
  - Vérification d'intégrité des backups
  - Purge automatique des anciens backups (politique de rétention configurable)
  - Backup différentiel (seules les SSTables nouvelles sont copiées)
  - Supporté par la communauté, utilisé en production
  - Backend local (`local` storage) compatible air-gapped
- **Inconvénients** :
  - Dépendance Python (à installer en air-gapped via pip offline ou RPM)
  - Configuration initiale (fichier `medusa.ini`, accès SSH inter-nœuds pour l'orchestration)
  - En mode `local` storage : les backups sont sur le même serveur que les données (pas de protection contre la perte du serveur → nécessite une copie vers un stockage externe)
  - Documentation principalement orientée cloud (S3, GCS) — configuration `local` moins documentée
  - Pas de chiffrement natif des backups (délégué au stockage sous-jacent ou à LUKS)

#### Option C — Backup au niveau disque (LVM snapshots ou outil de backup OS)

- **Description** : Snapshot LVM des volumes de données Cassandra, puis copie vers un stockage de backup via un outil de backup entreprise (Bacula, Bareos, Veeam Agent for Linux).
- **Avantages** :
  - Backup au niveau bloc, indépendant de Cassandra
  - Intégration avec les outils de backup existants du client
  - Snapshot LVM rapide (CoW)
  - Possibilité de restaurer un nœud complet (OS + données)
- **Inconvénients** :
  - **Incohérence potentielle** : un snapshot LVM capture l'état du filesystem à un instant T, mais Cassandra peut avoir des écritures en vol (memtables, commitlog). Le snapshot peut être incohérent si `nodetool flush` n'est pas appelé avant
  - Pas de granularité par keyspace/table
  - Volume de backup élevé (copie de tout le volume, pas uniquement les SSTables actives)
  - Restauration d'un nœud unique simple, mais restauration de cluster complexe (reconsistance nécessaire)
  - LVM snapshots dégradent les performances I/O du volume source (CoW overhead)

### 5.2 Matrice de décision

| Critère | Poids | nodetool + scripts (A) | Medusa offline (B) | Backup disque (C) |
|---|:---:|:---:|:---:|:---:|
| Cohérence du backup | 5 | 5 (25) | 5 (25) | 2 (10) |
| Orchestration cluster | 5 | 1 (5) | 5 (25) | 1 (5) |
| Granularité (par table) | 4 | 5 (20) | 5 (20) | 1 (4) |
| Facilité de restauration | 5 | 2 (10) | 5 (25) | 3 (15) |
| Autonomie air-gapped | 4 | 5 (20) | 4 (16) | 4 (16) |
| Gestion du catalogue / rétention | 3 | 1 (3) | 5 (15) | 3 (9) |
| Simplicité de mise en place | 3 | 5 (15) | 3 (9) | 3 (9) |
| **Score total** | | **98** | **135** | **68** |

### 5.3 Recommandation

**Option B — Cassandra Medusa (offline)** est recommandée. L'orchestration de backup/restore coordonnée, le catalogue de backups et la restauration granulaire sont des fonctionnalités essentielles pour un cluster de production.

**Configuration recommandée** :
- Backend : `local` (stockage sur un point de montage NFS ou répertoire local)
- **Copie secondaire obligatoire** : les backups Medusa en mode `local` doivent être répliqués vers un stockage externe (NAS, serveur de backup) via `rsync` ou outil de backup (Bacula/Bareos)
- Fréquence de backup : quotidien (backup différentiel)
- Rétention : 7 backups quotidiens + 4 hebdomadaires (ajustable selon la politique client)
- Test de restauration : mensuel en environnement de pré-production

**Processus de backup** :
1. `medusa backup --backup-name=<date>` (orchestre `nodetool flush` + snapshot + copie sur tous les nœuds)
2. `rsync` des backups Medusa vers le NAS de backup
3. `medusa purge` pour supprimer les backups au-delà de la rétention
4. `medusa verify` pour valider l'intégrité

**Si Medusa ne peut pas être installé** (contrainte de dépendances Python en air-gapped), l'Option A (nodetool + scripts Ansible) est un repli acceptable, avec un effort de scripting supplémentaire pour l'orchestration et la gestion de la rétention.

> **[INFRA-ALERTE-07] Backup ≠ réplication**
> La réplication Cassandra (RF=3) protège contre les pannes matérielles mais PAS contre les erreurs humaines (DROP TABLE, TRUNCATE), les corruptions logiques ou les bugs applicatifs. Les backups réguliers sont indispensables en complément de la réplication.

> **[INFRA-ALERTE-08] Test de restauration obligatoire**
> Un backup non testé est un backup inexistant. Effectuer une restauration complète en pré-production au moins une fois par trimestre. Documenter le RTO (Recovery Time Objective) mesuré.

---

## 6. Environnements (prod / preprod / dev)

### 6.1 Options

#### Option A — 3 environnements physiquement isolés

- **Description** : Trois clusters Cassandra distincts, chacun sur des serveurs dédiés, avec isolation réseau (VLANs séparés ou réseaux physiques distincts).

| Environnement | Nœuds | RAM/nœud | CPU/nœud | Stockage/nœud | Usage |
|---|:---:|:---:|:---:|:---:|---|
| **Production** | 6 | 64 Go | 16 cœurs | 4 × 1 To SSD | Cluster cible, workload réel |
| **Pré-production** | 3 | 64 Go | 16 cœurs | 2 × 1 To SSD | Validation patches, tests de charge, dry-run des backups/restaurations, tests de durcissement |
| **Développement** | 3 | 32 Go | 8 cœurs | 1 × 500 Go SSD | Développement applicatif, tests de modèle de données, intégration |

- **Avantages** :
  - Isolation complète — aucun risque d'impact entre environnements
  - Pré-production dimensionnée de façon réaliste pour les tests de performances
  - Développement libre sans risque pour la production
  - Conforme aux exigences IEC 62443 (séparation des zones)
- **Inconvénients** :
  - Coût matériel élevé : 12 serveurs au total (6 prod + 3 preprod + 3 dev)
  - Maintenance opérationnelle de 3 clusters (monitoring, mises à jour, certificats)
  - Consommation énergétique et espace rack conséquents

#### Option B — 2 environnements (prod + preprod/dev mutualisé)

- **Description** : Cluster de production dédié (6 nœuds). Un cluster unique mutualisé pour la pré-production et le développement (3 nœuds), avec séparation par keyspace.

| Environnement | Nœuds | RAM/nœud | CPU/nœud | Stockage/nœud | Usage |
|---|:---:|:---:|:---:|:---:|---|
| **Production** | 6 | 64 Go | 16 cœurs | 4 × 1 To SSD | Cluster cible |
| **Preprod + Dev** | 3 | 32 Go | 8 cœurs | 2 × 500 Go SSD | Mutualisation preprod et dev |

- **Avantages** :
  - Réduction du nombre de serveurs (9 au lieu de 12)
  - Coût matériel réduit
  - Maintenance de 2 clusters au lieu de 3
- **Inconvénients** :
  - **Risque d'interférence** : un test de charge dev peut impacter les validations preprod
  - Pas de séparation des profils de sécurité (mêmes credentials, même réseau)
  - Tests de performances en preprod non représentatifs (cluster 3 nœuds vs 6 en prod)
  - Le développeur a accès à l'environnement de preprod (risque d'erreur)

#### Option C — Prod + preprod physiques, dev en VM/conteneur

- **Description** : Cluster prod et preprod sur serveurs dédiés. Environnement de développement sur 1–3 VMs (KVM/libvirt sur un serveur physique existant) ou en mode Cassandra single-node (conteneur Podman ou VM).

| Environnement | Nœuds | Infrastructure | Usage |
|---|:---:|---|---|
| **Production** | 6 | Serveurs physiques dédiés | Cluster cible |
| **Pré-production** | 3 | Serveurs physiques dédiés | Validation, tests de charge |
| **Développement** | 1–3 | VMs sur hyperviseur existant | Développement, tests fonctionnels |

- **Avantages** :
  - Compromis coût/isolation optimal
  - Prod et preprod physiques : performances réalistes
  - Dev en VM : coût quasi nul si un hyperviseur existe, provisionné en minutes via Ansible
  - Dev en single-node suffisant pour le développement de modèle de données et les tests fonctionnels
  - Nombre total de serveurs physiques : 9 (+1 hyperviseur existant)
- **Inconvénients** :
  - Dev en VM : performances non représentatives (acceptable pour le dev)
  - Dev en single-node : pas de test de réplication ou de tolérance aux pannes

### 6.2 Matrice de décision

| Critère | Poids | 3 env physiques (A) | 2 env mutualisés (B) | Prod+preprod phys, dev VM (C) |
|---|:---:|:---:|:---:|:---:|
| Isolation des environnements | 5 | 5 (25) | 2 (10) | 4 (20) |
| Réalisme des tests preprod | 5 | 5 (25) | 3 (15) | 5 (25) |
| Coût matériel | 4 | 2 (8) | 4 (16) | 4 (16) |
| Simplicité opérationnelle | 3 | 2 (6) | 4 (12) | 3 (9) |
| Conformité IEC 62443 | 4 | 5 (20) | 3 (12) | 4 (16) |
| Flexibilité développement | 3 | 4 (12) | 3 (9) | 4 (12) |
| **Score total** | | **96** | **74** | **98** |

### 6.3 Recommandation

**Option C — Prod + preprod physiques, dev en VM** est recommandée. Ce compromis offre une isolation forte entre les environnements critiques (prod, preprod) tout en minimisant le coût matériel pour le développement.

**Configuration recommandée** :
- **Production** : 6 nœuds physiques, dimensionnement complet (Option A du §1)
- **Pré-production** : 3 nœuds physiques, même configuration matérielle que la prod (dimensionnement identique pour les tests de charge réalistes). RF=3 pour valider le comportement de réplication.
- **Développement** : 1–3 VMs (4 vCPU, 16 Go RAM, 100 Go SSD par VM) sur un hyperviseur KVM existant. Single-node Cassandra suffisant pour le développement du modèle de données. Cluster 3 nœuds VM si test de réplication nécessaire.

**Réseau** : chaque environnement sur un VLAN distinct, aucune connectivité entre prod et non-prod.

**Promotion du code/config** : prod ← preprod ← dev. Les playbooks Ansible sont identiques entre environnements, seul l'inventaire change.

> **[INFRA-ALERTE-09] Preprod = miroir de la prod**
> La pré-production doit reproduire fidèlement la configuration de production (OS, JVM, Cassandra, durcissement CIS, mTLS, LUKS). Toute divergence rend les tests de validation non fiables. Les playbooks Ansible doivent être les mêmes avec des variables d'inventaire différentes.

---

## 7. Synthèse des recommandations infrastructure

| Choix infrastructure | Recommandation | Justification clé |
|---|---|---|
| **Dimensionnement serveurs** | Profil standard (16 cœurs, 64 Go RAM, 4 × 1 To SSD) | Ratio performance/coût optimal pour workload IoT |
| **Architecture stockage** | DAS SSD SATA JBOD (NVMe pour commitlog si budget) | Best practice Cassandra, pas de RAID, séparation commitlog |
| **Architecture réseau** | 3 VLANs (inter-nœud, client, management) | Conformité IEC 62443, latence inter-nœuds préservée |
| **Monitoring** | Prometheus + Grafana + JMX Exporter | Standard Cassandra, léger, air-gapped natif |
| **Backup** | Cassandra Medusa (local) + copie NAS | Orchestration cluster, catalogue, restauration granulaire |
| **Environnements** | Prod 6n + preprod 3n physiques, dev en VM | Isolation, réalisme preprod, coût dev minimal |

## 8. Inventaire matériel consolidé

| Rôle | Quantité | CPU | RAM | Stockage | Réseau |
|---|:---:|---|---|---|---|
| Cassandra Production | 6 | 16 cœurs | 64 Go | 4×1To SSD + 1×200Go SSD (commitlog) + 2×480Go RAID1 (OS) | 2×10 GbE |
| Cassandra Pré-production | 3 | 16 cœurs | 64 Go | 2×1To SSD + 1×200Go SSD (commitlog) + 2×480Go RAID1 (OS) | 2×10 GbE |
| Monitoring (Prometheus/Grafana) | 1 | 4 cœurs | 16 Go | 1×500Go SSD | 1×10 GbE |
| Bastion Ansible / dépôt miroir | 1 | 4 cœurs | 16 Go | 1×1To SSD | 1×10 GbE |
| Serveur NTP interne | 1 (existant ou mutualisé) | — | — | — | — |
| NAS backup | 1 (existant ou dédié) | — | — | 10 To+ | 1×10 GbE |
| **Total serveurs dédiés** | **12** | | | | |

## 9. Alertes consolidées

> **[INFRA-ALERTE-01] Overhead LUKS sur le dimensionnement stockage**
> Le chiffrement LUKS ajoute un overhead I/O de 5–15%. Appliquer un facteur de réduction de 10% sur les IOPS attendus lors du dimensionnement.

> **[INFRA-ALERTE-02] Pas de RAID sur les données Cassandra**
> Ne JAMAIS configurer de RAID sur les volumes de données Cassandra. La réplication applicative (RF=3) assure la redondance. Le RAID ajoute un overhead inutile.

> **[INFRA-ALERTE-03] Séparation commitlog obligatoire**
> Le commitlog DOIT résider sur un disque physique séparé des données. Partager le disque provoque des latences d'écriture imprévisibles pendant les compactions.

> **[INFRA-ALERTE-04] Latence inter-nœuds**
> Toute latence inter-nœud > 2 ms dégrade les performances globales du cluster. Tester la latence réseau AVANT le déploiement.

> **[INFRA-ALERTE-05] NTP critique**
> Synchronisation chrony avec skew < 10 ms entre tous les nœuds. Un décalage horaire provoque des pertes de données silencieuses (last-write-wins).

> **[INFRA-ALERTE-06] JMX Exporter — impact mémoire**
> Le JMX Exporter agent Java consomme de la mémoire dans la JVM Cassandra (+256 Mo). Dimensionner la heap en conséquence.

> **[INFRA-ALERTE-07] Backup ≠ réplication**
> La réplication (RF=3) ne protège PAS contre les erreurs humaines ou corruptions logiques. Les backups réguliers sont indispensables.

> **[INFRA-ALERTE-08] Test de restauration obligatoire**
> Un backup non testé est un backup inexistant. Restauration complète en preprod au moins trimestriellement.

> **[INFRA-ALERTE-09] Preprod = miroir de la prod**
> La pré-production doit reproduire fidèlement la configuration de production. Mêmes playbooks Ansible, seul l'inventaire change.
