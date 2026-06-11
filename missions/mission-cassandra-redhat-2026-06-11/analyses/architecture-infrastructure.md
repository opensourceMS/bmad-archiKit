---
title: "Architecture infrastructure on-premise — Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-cloud-infra"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Architecture infrastructure on-premise — Apache Cassandra 5.0 sur RHEL 9

## 1. Contexte infrastructure

### 1.1 Environnement cible

L'infrastructure cible est un déploiement **on-premise** d'Apache Cassandra 5.0 sur Red Hat Enterprise Linux 9, dans un cluster de production d'au minimum 5 nœuds, pour un volume de données compris entre 1 et 10 To. La haute disponibilité est une exigence obligatoire (C-004). Le cluster doit être conforme RGPD, PCI-DSS et ISO 27001 (C-005, C-006, C-007).

Ce document analyse les choix structurants d'infrastructure matérielle, réseau, virtualisation, monitoring et sauvegarde en proposant au minimum deux options par choix, évaluées sur les sept axes obligatoires de gouvernance. Chaque recommandation reste au statut `decision_status: proposé` conformément à la gouvernance G1-G2.

### 1.2 Exigences reprises du cadrage

| Exigence | Source | Valeur |
|----------|--------|--------|
| OS | C-001 | RHEL 9 — bloquant |
| Base de données | C-002 | Apache Cassandra 5.0 — bloquant |
| Infrastructure | C-003 | On-premise — bloquant |
| Haute disponibilité | C-004 | Obligatoire — bloquant |
| Conformité | C-005, C-006, C-007 | RGPD + PCI-DSS + ISO 27001 — bloquant |
| Volume de données | C-008 | 1 à 10 To |
| Cluster minimum | H-004 | 5 nœuds |
| JVM | H-005 | OpenJDK 17 (recommandé) — à confirmer |
| Datacenter | H-007 | Un seul DC logique — à confirmer |
| SLO performance | Q-006 | INCONNU — à confirmer |
| Budget | Q-013 | INCONNU — à confirmer |
| Compétences équipe | H-008 / Q-010 | INCONNU — à confirmer |

### 1.3 Hypothèses d'infrastructure

| ID | Hypothèse | Fondement | Impact si fausse |
|----|-----------|-----------|-----------------|
| H-INF-001 | Le facteur de réplication sera RF=3 pour les données de production | Recommandation standard Cassandra + exigence HA (C-004) | Si RF<3 : HA compromise, non-conformité PCI-DSS |
| H-INF-002 | Le cluster sera déployé avec 5 nœuds initiaux, extensible | Confirmation H-004 | Si <5 nœuds : capacité réduite, RF=3 avec CL=QUORUM moins tolérant |
| H-INF-003 | Les nœuds seront homogènes (mêmes spécifications matérielles) | Recommandation communautaire Cassandra (cluster équilibré) | Si hétérogène : hotspots, déséquilibre de charge, compaction inégale |
| H-INF-004 | L'espace disque brut nécessaire par nœud sera dimensionné avec un ratio compaction de 50% + 30% de marge | Recommandation opérationnelle Cassandra (compaction nécessite espace temporaire) | Si marge insuffisante : compactions bloquées, nœud en panne |

### 1.4 Calcul de référence — dimensionnement du stockage

Avec RF=3 et 5 nœuds, chaque nœud héberge `(volume_total × RF) / nb_nœuds` de données brutes. La capacité de compaction exige 50% d'espace libre supplémentaire, et une marge opérationnelle de 30% est recommandée.

| Volume logique | Volume répliqué (RF=3) | Données par nœud | Avec compaction (×1.5) | Avec marge 30% | Espace disque recommandé par nœud |
|---------------|----------------------|------------------|----------------------|----------------|----------------------------------|
| 1 To | 3 To | 600 Go | 900 Go | 1 170 Go | ~1.2 To |
| 5 To | 15 To | 3 To | 4.5 To | 5.85 To | ~6 To |
| 10 To | 30 To | 6 To | 9 To | 11.7 To | ~12 To |

> **Source** : Recommandations de production Apache Cassandra — [Doc officielle 5.0 Hardware](https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html) — la documentation indique que Cassandra nécessite un espace suffisant pour les SSTables et les opérations de compaction concurrentes.

---

## 2. Choix structurant 1 : Dimensionnement matériel des nœuds

### 2.1 Option A : Profil I/O intensif (Storage-heavy)

**Description :** Profil de serveur optimisé pour les charges de travail à forte intensité d'entrées/sorties disque, typique des clusters Cassandra à gros volumes de données avec des patterns de lecture dominants. Ce profil privilégie le stockage rapide et la mémoire vive abondante pour maximiser le cache OS page, au détriment d'un nombre de cœurs CPU plus modeste.

La documentation officielle de Cassandra souligne que les performances de lecture sont directement liées à la capacité du cache OS page à maintenir les données chaudes en mémoire. Un ratio RAM élevé par rapport à la taille du dataset actif réduit significativement les accès disque et améliore la latence P99. Avec 128 Go de RAM par nœud et un heap Cassandra de 16 Go (G1GC), il resterait environ 112 Go disponibles pour le page cache OS, ce qui pourrait couvrir une part significative du dataset actif pour un volume de 1 To (couverture intégrale) à 5 To (couverture partielle ~37% par nœud).

Le dimensionnement est calculé sur la base du volume de 10 To (cas maximal) avec RF=3, soit 6 To de données par nœud. Un serveur de ce profil dispose de suffisamment d'espace pour les compactions et le headroom opérationnel.

**Spécifications par nœud :**

| Composant | Spécification |
|-----------|--------------|
| CPU | 2× Intel Xeon Silver 4314 (16 cœurs / 32 threads chacun) — 32 cœurs / 64 threads total |
| RAM | 128 Go DDR4 ECC 3200 MHz |
| Stockage données | 4× SSD NVMe 3.84 To en JBOD (15.36 To brut) |
| Stockage commitlog | 1× SSD NVMe 960 Go dédié |
| Stockage OS | 2× SSD SATA 480 Go en RAID 1 |
| Réseau | 2× 25 Gbps (bonding LACP) |
| Alimentation | 2× redondante |

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | RAM ECC protège contre la corruption bit-level (recommandation officielle Cassandra). Disques séparés pour OS et données facilitent le chiffrement par partition. |
| Exploitation | 6/10 | JBOD simplifie la gestion disque mais requiert monitoring individuel de chaque disque. Grand volume = compactions plus longues. |
| Performance | 9/10 | NVMe offre latence ~100 µs vs ~500 µs SAS SSD. 128 Go RAM = cache page OS extensif. Commitlog dédié élimine la contention I/O. |
| Coût | 4/10 | Investissement élevé par nœud (128 Go RAM + 4×NVMe). Pour 5 nœuds : INCONNU — dépend des tarifs fournisseur (Q-013). |
| Scalabilité | 7/10 | Grand espace disque permet de retarder l'ajout de nœuds. Mais nœuds plus gros = streaming plus long lors de l'ajout/remplacement. |
| Résilience | 7/10 | Alimentation redondante. RAID 1 sur OS. JBOD sur données = perte d'un disque ne perd qu'une fraction des données, récupérable par réplication Cassandra. |
| Maintenabilité | 6/10 | Grands volumes = repair et compaction plus longs. Rolling upgrade fonctionnel. Remplacement de disque individuel possible en JBOD. |

**Avantages :** Performances I/O optimales pour les lectures intensives. Grande capacité de stockage par nœud, réduisant le nombre total de nœuds nécessaires. Cache OS page capable de couvrir une part significative du dataset actif.

**Inconvénients :** Coût unitaire élevé. Temps de streaming plus long lors de l'ajout ou du remplacement d'un nœud en raison du volume de données important. Compactions et repairs plus longs.

**Trade-offs :** Coût unitaire élevé vs nombre réduit de nœuds. Grands volumes par nœud vs temps de reconstruction plus longs.

### 2.2 Option B : Profil équilibré (Balanced)

**Description :** Profil de serveur offrant un bon équilibre entre CPU, mémoire et stockage. Ce profil est adapté aux charges de travail mixtes (lecture/écriture équilibrées) typiques des clusters Cassandra de taille moyenne. Il représente le compromis le plus courant pour les déploiements Cassandra de production, selon les retours d'expérience de la communauté.

Cassandra est décrit comme « highly concurrent, handling many simultaneous requests using multiple threads running on as many CPU cores as possible » par la documentation officielle (section Hardware Choices). Ce profil alloue suffisamment de cœurs pour la concurrence, tout en maintenant un volume de RAM qui permet un cache OS page confortable et un stockage suffisant pour le cas nominal (1-5 To).

Pour le volume maximal de 10 To, ce profil pourrait nécessiter plus de 5 nœuds ou un ajustement à la hausse du stockage. Avec les dimensions ci-dessous et 5 nœuds, le cluster peut confortablement gérer 5 To de données logiques (6 To par nœud en incluant compaction et marge, soit 90% de la capacité disque).

**Spécifications par nœud :**

| Composant | Spécification |
|-----------|--------------|
| CPU | 2× Intel Xeon Silver 4314 (16 cœurs / 32 threads chacun) — 32 cœurs / 64 threads total |
| RAM | 64 Go DDR4 ECC 3200 MHz |
| Stockage données | 2× SSD NVMe 3.84 To en JBOD (7.68 To brut) |
| Stockage commitlog | 1× SSD NVMe 480 Go dédié |
| Stockage OS | 2× SSD SATA 480 Go en RAID 1 |
| Réseau | 2× 10 Gbps (bonding LACP) |
| Alimentation | 2× redondante |

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | RAM ECC. Mêmes capacités de chiffrement par partition. |
| Exploitation | 7/10 | Volume modéré par nœud = compactions et repairs plus rapides. Moins de disques à monitorer. |
| Performance | 7/10 | NVMe pour les données et le commitlog. 64 Go RAM = cache page OS de ~48 Go (après heap 16 Go). Suffisant pour dataset 1-3 To. Pour 10 To : cache page insuffisant, latence P99 dégradée. |
| Coût | 7/10 | Investissement modéré. 64 Go RAM + 2×NVMe nettement moins cher que le profil I/O intensif. |
| Scalabilité | 8/10 | Volume modéré par nœud = streaming et ajout de nœuds plus rapides. Extension horizontale naturelle pour dépasser 5 To. |
| Résilience | 7/10 | Mêmes caractéristiques de redondance alimentation et RAID 1 OS. |
| Maintenabilité | 8/10 | Repairs et compactions rapides sur volumes modérés. Nœuds plus légers = remplacement plus rapide. |

**Avantages :** Meilleur rapport coût/capacité. Compactions et streaming plus rapides. Scalabilité horizontale facilitée. Adapté au cas nominal 1-5 To.

**Inconvénients :** Cache page OS limité pour les datasets >5 To. Peut nécessiter 7-8 nœuds pour le volume maximal de 10 To. Stockage par nœud limité à ~6 To utile.

**Trade-offs :** Coût modéré vs capacité réduite par nœud. Plus de nœuds nécessaires à haut volume vs maintenance individuelle plus rapide.

### 2.3 Option C : Profil compute intensif (CPU-heavy)

**Description :** Profil de serveur optimisé pour les charges de travail à forte concurrence d'écriture et de requêtes lourdes (agrégations, SAI, recherche vectorielle). Ce profil privilégie le nombre de cœurs CPU et la puissance de calcul, avec une quantité modérée de RAM et de stockage.

La documentation officielle de Cassandra précise que le chemin d'écriture est « heavily optimized » et « CPU bound ». Les écritures sont d'abord enregistrées dans le commitlog puis insérées en memtable, deux opérations séquentielles qui bénéficient fortement de cœurs rapides. De plus, les nouvelles fonctionnalités de Cassandra 5.0 comme SAI (Storage Attached Indexes) et la recherche vectorielle ajoutent une charge CPU significative lors de l'indexation et des requêtes.

Ce profil est pertinent si le workload est dominé par des écritures intensives ou si les fonctionnalités SAI/vecteur de Cassandra 5.0 sont largement utilisées. Toutefois, ce profil sacrifie la capacité de cache page OS et de stockage, ce qui le rend moins adapté aux très grands volumes.

**Spécifications par nœud :**

| Composant | Spécification |
|-----------|--------------|
| CPU | 2× Intel Xeon Gold 6338 (32 cœurs / 64 threads chacun) — 64 cœurs / 128 threads total |
| RAM | 64 Go DDR4 ECC 3200 MHz |
| Stockage données | 2× SSD NVMe 1.92 To en JBOD (3.84 To brut) |
| Stockage commitlog | 1× SSD NVMe 480 Go dédié |
| Stockage OS | 2× SSD SATA 480 Go en RAID 1 |
| Réseau | 2× 25 Gbps (bonding LACP) |
| Alimentation | 2× redondante |

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | RAM ECC. CPU supplémentaire absorbe la surcharge TLS inter-nœuds et client-nœud sans dégradation. |
| Exploitation | 6/10 | Compactions bénéficient des threads CPU bas priorité. Mais stockage limité = rebalancing fréquent. |
| Performance | 7/10 | Excellent pour les écritures et les requêtes CPU-intensive (SAI, vecteur). Mais cache page OS de ~48 Go = insuffisant pour les lectures sur datasets >3 To. |
| Coût | 5/10 | CPU haut de gamme (Xeon Gold) coûteux. Stockage limité = plus de nœuds nécessaires. |
| Scalabilité | 6/10 | Stockage faible par nœud = nécessite 10+ nœuds pour 10 To. Ajout de nœuds rapide (petits volumes à streamer). |
| Résilience | 7/10 | Mêmes caractéristiques de redondance. Petits volumes = reconstruction rapide. |
| Maintenabilité | 7/10 | Petits volumes = compaction et repair rapides. Mais nombre élevé de nœuds = plus de machines à gérer. |

**Avantages :** Performances d'écriture et requêtes lourdes optimales. Absorption de la surcharge TLS et chiffrement sans impact. Reconstruction rapide des nœuds.

**Inconvénients :** Coût CPU élevé. Stockage limité par nœud nécessitant plus de serveurs. Cache page OS insuffisant pour les grands datasets.

**Trade-offs :** Performance CPU vs nombre de nœuds. Spécialisation write-heavy vs polyvalence.

### 2.4 Recommandation préliminaire — Dimensionnement matériel

**Option recommandée : B (profil équilibré)** — `decision_status: proposé`

**Justification :** Le profil équilibré offre le meilleur compromis coût/performance/exploitabilité pour un cluster Cassandra 5.0 de production on-premise avec un volume de 1-10 To. Il est adapté au cas nominal (1-5 To) avec 5 nœuds et peut être étendu horizontalement pour atteindre 10 To avec 7-8 nœuds. Les compactions et repairs sont plus rapides qu'avec le profil I/O intensif, et le coût est significativement inférieur. Le profil compute intensif est surdimensionné en CPU si le workload n'est pas dominé par des écritures ou des requêtes SAI/vectorielles, information qui dépend des applications clientes (Q-005, pattern de lecture/écriture INCONNU).

**Conditions de validation :**
- Confirmation du volume de données attendu (Q-006 confirmé : 1-10 To)
- Confirmation du pattern de lecture/écriture des applications (Q-005 — **OUVERT**)
- Confirmation du budget (Q-013 — **OUVERT**)

---

## 3. Choix structurant 2 : Stockage

### 3.1 Option A : SSD NVMe local en JBOD — commitlog sur NVMe dédié

**Description :** Architecture de stockage entièrement basée sur des SSD NVMe directement connectés (U.2 ou M.2) dans chaque nœud, sans contrôleur RAID pour les données Cassandra. Les données (SSTables) sont distribuées sur des disques NVMe en JBOD (Just a Bunch Of Disks), et le commitlog est isolé sur un SSD NVMe dédié séparé.

Cette architecture suit explicitement les recommandations de la documentation officielle Cassandra : « it's important that the commitlog be on one physical disk, and the data files be set to a separate physical disk. By separating the commitlog from the data directory, writes can benefit from sequential appends to the commitlog without having to seek around ». De plus, la documentation recommande RAID0 ou JBOD plutôt que RAID1/5 : « replication provided by Cassandra obsoletes the need for replication at the disk layer, so it's typically recommended that operators take advantage of the additional throughput of RAID0 ».

Le NVMe offre des latences de l'ordre de 100 µs en lecture aléatoire et un débit séquentiel de 3-7 Go/s, nettement supérieur aux SSD SAS (~500 µs / ~500 Mo/s). Combiné avec un read-ahead réglé à 4 KB (recommandation officielle Cassandra pour les SSD), ce choix minimise l'amplification de lecture. La production de Cassandra sur SSD NVMe est le standard de l'industrie pour les déploiements haute performance, comme le confirment les retours d'expérience de Netflix, Discord et Apple qui exploitent Cassandra sur NVMe local.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Chiffrement au repos via LUKS sur chaque volume. Pas de données sur réseau SAN/NAS, réduction de la surface d'attaque réseau. Conformité PCI-DSS section 3.4 (chiffrement des données stockées). |
| Exploitation | 7/10 | JBOD = gestion simple, monitoring par `iostat`/`biolatency`. Remplacement hot-swap possible sur la plupart des châssis serveur. `data_file_directories` multiples dans cassandra.yaml pour les disques JBOD. |
| Performance | 9/10 | Latence NVMe ~100 µs, débit 3-7 Go/s. Commitlog séparé élimine la contention. read-ahead 4 KB recommandé pour SSD. |
| Coût | 5/10 | NVMe plus cher que SAS SSD. Disque commitlog dédié = coût additionnel par nœud. INCONNU — budget à confirmer (Q-013). |
| Scalabilité | 8/10 | Ajout de disques dans les slots disponibles. Stockage local = pas de goulot réseau SAN. |
| Résilience | 8/10 | Perte d'un disque = perte partielle de données locales, récupérable par streaming depuis les répliques (RF=3). OS en RAID 1 protégé. |
| Maintenabilité | 8/10 | Hot-swap. Pas de firmware RAID à maintenir. Configuration JBOD simple dans cassandra.yaml. Read-ahead réglable par `blockdev --setra 8 /dev/nvmeXn1`. |

### 3.2 Option B : SSD SAS 12 Gbps en JBOD — commitlog sur SSD SAS dédié

**Description :** Architecture de stockage basée sur des SSD SAS 12 Gbps connectés via un contrôleur HBA (Host Bus Adapter), sans RAID logiciel pour les données Cassandra. Le commitlog est sur un SSD SAS dédié. Cette option utilise des disques SSD enterprise de facteur de forme 2.5" avec interface SAS, largement disponibles chez les constructeurs (Dell, HPE, Lenovo).

Les SSD SAS offrent des performances inférieures au NVMe (latence ~500 µs vs ~100 µs, débit ~500 Mo/s vs 3-7 Go/s) mais restent très acceptables pour Cassandra, qui privilégie les écritures séquentielles (commitlog, SSTables) et les lectures qui bénéficient du cache page OS. La documentation officielle de Cassandra ne distingue pas SSD SAS et SSD NVMe dans ses recommandations, indiquant simplement « Solid state disks (SSDs) » et un read-ahead de 4 KB pour tous les SSD.

Cette option est pertinente si le parc serveur existant est équipé de contrôleurs SAS et si le budget est une contrainte forte. Les SSD SAS enterprise offrent une endurance d'écriture (DWPD — Drive Writes Per Day) souvent supérieure aux NVMe consumer-grade, ce qui peut être un avantage pour les workloads à forte intensité d'écriture comme les compactions Cassandra.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Même capacité de chiffrement LUKS. SSD SAS enterprise avec SED (Self-Encrypting Drive) souvent disponible pour conformité PCI-DSS. |
| Exploitation | 7/10 | Familiarité des équipes infra avec SAS. Contrôleur HBA standard. Hot-swap sur la plupart des châssis. |
| Performance | 6/10 | Latence SAS ~500 µs (5x NVMe). Débit ~500 Mo/s (7-14x moins que NVMe). Suffisant pour la majorité des workloads Cassandra non-critiques en latence. |
| Coût | 7/10 | SSD SAS enterprise moins cher que NVMe par Go. Réutilisation possible du parc serveur existant. |
| Scalabilité | 7/10 | Plus de slots SAS disponibles typiquement (12-24 baies 2.5" vs 4-8 slots NVMe). |
| Résilience | 8/10 | Mêmes caractéristiques de résilience JBOD + RF=3. Endurance DWPD souvent supérieure. |
| Maintenabilité | 7/10 | Pièces de rechange SAS largement disponibles. Maturité des outils de diagnostic SAS. |

### 3.3 Option C : SAN (Storage Area Network) partagé

**Description :** Architecture de stockage basée sur un SAN Fibre Channel ou iSCSI, avec des LUN dédiées par nœud Cassandra. Cette option est parfois envisagée dans les datacenters on-premise disposant déjà d'une infrastructure SAN existante.

**Cette option est explicitement déconseillée par la documentation officielle de Cassandra** : « Using NFS or a SAN for data directories is an antipattern and should typically be avoided. » La raison est que Cassandra est conçu pour fournir la redondance via la réplication au niveau applicatif (RF=3). Ajouter une couche de redondance au niveau stockage (SAN avec RAID5/6) est doublement redondant, coûteux, et introduit des latences réseau supplémentaires (Fibre Channel ~200 µs, iSCSI ~500 µs-1 ms) qui s'ajoutent à la latence du disque.

De plus, un SAN introduit un point de défaillance partagé (SPOF au niveau contrôleur ou fabric SAN) qui contredit l'architecture de résilience distribuée de Cassandra. En contexte PCI-DSS/ISO 27001, le SAN ajoute une surface d'attaque réseau supplémentaire et une complexité de gestion des accès (zoning FC, masking LUN).

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/10 | Surface d'attaque réseau accrue (fabric SAN). Zoning et LUN masking ajoutent de la complexité. Mais SAN enterprise offre chiffrement intégré et snapshots. |
| Exploitation | 4/10 | Complexité opérationnelle : SAN admin + Cassandra DBA nécessaires. Monitoring bi-couche. Dépendance à l'équipe SAN pour toute intervention disque. |
| Performance | 4/10 | Latence réseau ajoutée (200 µs FC, 500 µs-1 ms iSCSI). Contention possible sur les contrôleurs SAN partagés. IOPS partagées entre workloads. |
| Coût | 3/10 | Coût SAN élevé (contrôleurs, switches FC, licences, maintenance). Double redondance inutile (SAN RAID + Cassandra RF=3). |
| Scalabilité | 4/10 | Goulot potentiel au niveau contrôleur SAN et fabric. Ajout de capacité = acquisition SAN. |
| Résilience | 5/10 | SPOF au niveau contrôleur/fabric SAN malgré la redondance. Contredit l'architecture de résilience distribuée de Cassandra. |
| Maintenabilité | 4/10 | Maintenance SAN = fenêtre planifiée impactant potentiellement tous les nœuds. Firmware SAN à maintenir. |

### 3.4 Recommandation préliminaire — Stockage

**Option recommandée : A (SSD NVMe local en JBOD + commitlog NVMe dédié)** — `decision_status: proposé`

**Justification :** Le NVMe local en JBOD avec commitlog dédié est le standard de l'industrie pour les déploiements Cassandra de production haute performance. Il offre les meilleures latences I/O, la meilleure prédictibilité de performance (pas de contention réseau) et la conformité aux recommandations explicites de la documentation officielle. L'option SAN est un antipattern documenté et ne doit pas être retenue. L'option SAS reste viable si le budget ou le parc existant l'impose, mais sacrifie la performance I/O.

**Conditions de validation :**
- Confirmation du budget (Q-013) — si budget contraint, l'option B (SAS) reste viable
- Confirmation de la disponibilité de serveurs avec slots NVMe dans le datacenter on-premise

---

## 4. Choix structurant 3 : Réseau

### 4.1 Option A : 10 Gbps — séparation logique des flux (VLAN)

**Description :** Chaque nœud Cassandra dispose de deux interfaces réseau à 10 Gbps en bonding LACP, avec séparation logique des flux via des VLANs dédiés. Le protocole Gossip inter-nœuds (port 7000/7001), le trafic CQL client (port 9042), le monitoring JMX (port 7199) et le trafic de réplication/streaming sont séparés en VLANs distincts pour la sécurité, la priorisation et la traçabilité.

La documentation officielle de Cassandra souligne l'importance de la latence réseau : « Cassandra makes many internode requests, so network latency between nodes can directly impact performance ». Un réseau 10 Gbps avec bonding offre une bande passante agrégée de 20 Gbps et une redondance physique (tolérance à la perte d'un lien).

Pour un cluster de 5 nœuds avec RF=3 et des volumes de 1-10 To, les opérations de streaming (ajout de nœud, repair, remplacement) peuvent transférer plusieurs To de données. Sur un lien 10 Gbps (débit effectif ~1 Go/s), le streaming de 6 To par nœud prendrait environ 100 minutes, ce qui est acceptable pour les opérations de maintenance planifiée. Sur un lien 1 Gbps, le même streaming prendrait ~17 heures, ce qui est opérationnellement problématique.

La séparation VLAN est recommandée pour la conformité PCI-DSS (exigence 1.3 — segmentation réseau) et ISO 27001 (contrôle A.13 — sécurité des communications). Elle permet également de prioriser le trafic CQL client par rapport au trafic de fond (gossip, streaming) via QoS au niveau réseau.

**Architecture VLAN proposée :**

| VLAN | Fonction | Ports Cassandra | Priorité QoS |
|------|----------|----------------|-------------|
| VLAN-DATA | Trafic CQL client → nœuds | 9042 (CQL natif), 9142 (CQL TLS) | Haute |
| VLAN-CLUSTER | Gossip inter-nœuds + réplication | 7000 (inter-nœud), 7001 (inter-nœud TLS) | Haute |
| VLAN-MGMT | Administration, monitoring, sauvegarde | 7199 (JMX), 22 (SSH), 9103 (Prometheus exporter) | Moyenne |
| VLAN-STREAMING | Streaming de données (repair, bootstrap) | 7000 (partagé avec gossip, flux différencié par QoS) | Basse |

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 8/10 | Séparation VLAN conforme PCI-DSS 1.3 et ISO 27001 A.13. Firewall rules par VLAN. Trafic JMX isolé du trafic client. |
| Exploitation | 7/10 | Configuration réseau standard (VLAN, LACP). Nécessite coordination avec l'équipe réseau pour le provisionnement. Monitoring réseau par VLAN. |
| Performance | 7/10 | 10 Gbps suffisant pour la majorité des workloads Cassandra. Streaming 6 To en ~100 min. QoS permet de prioriser CQL. |
| Coût | 7/10 | Switches et cartes réseau 10 Gbps = coût modéré. Infrastructure 10 GbE largement disponible et mature. |
| Scalabilité | 7/10 | 10 Gbps suffisant pour 5-10 nœuds. Au-delà de 20 nœuds ou avec TLS inter-nœuds activé, la bande passante pourrait devenir un goulot. |
| Résilience | 8/10 | Bonding LACP = tolérance à la perte d'un lien physique. VLANs séparés = une défaillance d'un VLAN n'impacte pas les autres. |
| Maintenabilité | 7/10 | VLANs standard, documentation réseau classique. Troubleshooting facilité par la séparation des flux (tcpdump ciblé par VLAN). |

### 4.2 Option B : 25 Gbps — séparation physique des flux

**Description :** Chaque nœud Cassandra dispose de quatre interfaces réseau à 25 Gbps, avec séparation physique des flux sur des réseaux physiquement distincts. Le trafic CQL client, le trafic inter-nœuds (gossip + réplication), le trafic de management/monitoring et le trafic de streaming circulent sur des réseaux physiquement séparés.

Cette architecture offre la meilleure isolation et les meilleures performances, mais au prix d'une infrastructure réseau significativement plus coûteuse et complexe. Elle est justifiée pour les clusters à très haute charge (>50 000 opérations/seconde par nœud) ou lorsque les exigences de sécurité imposent une séparation physique stricte (air gap partiel entre le réseau client et le réseau cluster).

Sur un lien 25 Gbps (débit effectif ~2.5 Go/s), le streaming de 6 To par nœud prendrait environ 40 minutes. Avec le TLS inter-nœuds activé (exigence conformité), la surcharge CPU du chiffrement est compensée par le surplus de bande passante disponible.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 9/10 | Séparation physique = isolation maximale. Pas de risque de fuite inter-VLAN. Conformité PCI-DSS/ISO 27001 renforcée. |
| Exploitation | 5/10 | 4 interfaces par nœud = câblage et configuration complexes. 4 switches distincts à gérer. Monitoring réseau multi-couche. |
| Performance | 9/10 | 25 Gbps par flux. Streaming ultra-rapide (40 min pour 6 To). Aucune contention entre CQL et gossip/streaming. |
| Coût | 3/10 | 4 interfaces 25 Gbps + 4 switches = coût très élevé. Justifié uniquement pour des SLO de performance très agressifs. |
| Scalabilité | 9/10 | Bande passante abondante même avec TLS et 20+ nœuds. |
| Résilience | 9/10 | Séparation physique = tolérance aux pannes réseau par domaine de défaillance. |
| Maintenabilité | 5/10 | Câblage et inventaire réseau complexes. 4 switches par rack = maintenance accrue. |

### 4.3 Recommandation préliminaire — Réseau

**Option recommandée : A (10 Gbps, séparation logique VLAN)** — `decision_status: proposé`

**Justification :** Pour un cluster de 5-8 nœuds avec 1-10 To, le 10 Gbps avec séparation VLAN offre un bon équilibre entre performance, sécurité et coût. Le streaming de 6 To en ~100 min est opérationnellement acceptable. La séparation VLAN satisfait les exigences PCI-DSS et ISO 27001. Le 25 Gbps avec séparation physique est surdimensionné sauf si les SLO de performance imposent des latences réseau sub-milliseconde ou un streaming ultra-rapide — information dépendant des SLO non confirmés (Q-006).

**Conditions de validation :**
- Confirmation de l'infrastructure réseau existante (Q-015)
- Confirmation des SLO de performance (Q-006)

---

## 5. Choix structurant 4 : Virtualisation

### 5.1 Option A : Bare metal (serveurs physiques dédiés)

**Description :** Déploiement de Cassandra directement sur des serveurs physiques dédiés, sans couche de virtualisation. Chaque nœud Cassandra dispose de l'intégralité des ressources matérielles du serveur (CPU, RAM, disques) sans overhead de virtualisation.

Le déploiement bare metal est la méthode historique et la plus performante pour Cassandra. Il élimine toute couche intermédiaire entre Cassandra et le matériel, garantissant une utilisation optimale des ressources et une latence minimale. C'est le choix privilégié par les grands opérateurs Cassandra (Netflix, Apple, Discord) pour leurs clusters de production à haute charge.

Le bare metal offre un accès direct aux disques NVMe via le pilote natif du noyau Linux (contrôleur NVMe), sans la couche d'abstraction d'un hyperviseur qui peut introduire une latence supplémentaire de 5-15% sur les opérations I/O selon les benchmarks publiés. Pour une base de données I/O-intensive comme Cassandra, cette différence de latence se traduit directement en latence P99 visible par les clients.

Sur RHEL 9, le déploiement bare metal bénéficie de la pile systèmed native, du SELinux renforcé, et du firewalld pour le contrôle d'accès réseau — tous directement gérés sans couche d'abstraction supplémentaire.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | SELinux natif sur RHEL 9. Pas de surface d'attaque hyperviseur. Durcissement CIS Benchmark RHEL 9 applicable directement. |
| Exploitation | 7/10 | Simplicité : un OS, un processus Cassandra par serveur. Pas de couche vSphere/KVM à gérer. Provisionnement initial plus long (installation OS par serveur). |
| Performance | 9/10 | Accès matériel direct. Pas d'overhead hyperviseur. Latence I/O et CPU optimales. NUMA awareness native du JVM. |
| Coût | 6/10 | Serveurs dédiés = pas de mutualisation. Mais pas de licences hyperviseur. INCONNU — dépend du coût serveur vs VM existantes (Q-013). |
| Scalabilité | 6/10 | Ajout de nœud = achat et provisionnement d'un serveur physique (lead time 4-8 semaines typiquement). Pas d'élasticité rapide. |
| Résilience | 7/10 | Pas de SPOF hyperviseur. Mais remplacement d'un serveur physique plus long qu'une VM. |
| Maintenabilité | 7/10 | Mises à jour OS directes via `yum`. Firmware BIOS/BMC à maintenir. Pas de snapshots VM pour le rollback. |

### 5.2 Option B : Virtualisation VMware vSphere

**Description :** Déploiement de Cassandra dans des machines virtuelles VMware vSphere, avec des VM dédiées par nœud Cassandra. Chaque VM dispose de ressources réservées (CPU, RAM) et d'un accès aux disques via vSAN, RDM (Raw Device Mapping) ou DirectPath I/O (passthrough PCI).

La virtualisation VMware est courante dans les datacenters on-premise d'entreprise. Elle offre des avantages opérationnels significatifs (snapshots VM, vMotion, provisionnement rapide) mais introduit une couche d'abstraction qui peut impacter les performances I/O de Cassandra. L'overhead de virtualisation est estimé entre 5-15% pour les workloads I/O-intensifs, et peut être plus élevé si les disques passent par vSAN plutôt que par RDM ou passthrough PCI.

**Points d'attention critiques pour Cassandra sur VMware :**
- **Ne pas surcommitter la RAM** : Cassandra dépend fortement du page cache OS. Le ballooning VMware peut évacuer le page cache et dégrader dramatiquement les performances.
- **Réservation CPU obligatoire** : éviter la contention CPU avec d'autres VM, notamment lors des compactions.
- **Éviter vMotion en production** : le déplacement à chaud d'un nœud Cassandra peut déclencher des timeouts gossip et des instabilités cluster.
- **Préférer RDM ou passthrough PCI** plutôt que vSAN pour les disques de données et de commitlog, afin de minimiser l'overhead I/O.
- **Anti-affinité obligatoire** : règles DRS pour garantir qu'aucun deux nœuds Cassandra ne partagent le même hôte ESXi (sinon la perte d'un hôte = perte de 2+ nœuds = perte de quorum potentielle).

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Isolation VM. NSX pour micro-segmentation. Mais surface d'attaque hyperviseur ajoutée (vulnérabilités ESXi). |
| Exploitation | 8/10 | vCenter pour la gestion centralisée. Snapshots VM pour le rollback (attention : snapshots Cassandra ≠ snapshots VM). Provisionnement rapide de nouveaux nœuds (<1h). |
| Performance | 5/10 | Overhead hyperviseur 5-15% sur I/O. Ballooning = risque majeur de dégradation. vSAN = latence additionnelle. RDM/passthrough atténuent mais complexifient. |
| Coût | 4/10 | Licences VMware vSphere Enterprise significatives. + licences vSAN si utilisé. Mutualisation théorique mais réservations obligatoires limitent la mutualisation effective. |
| Scalabilité | 8/10 | Provisionnement de nouvelles VM rapide. Mais dépendant de la capacité du cluster vSphere. |
| Résilience | 6/10 | HA vSphere peut redémarrer automatiquement les VM. Mais règles d'anti-affinité obligatoires. vMotion déconseillé = perte de l'avantage mobilité VM. |
| Maintenabilité | 7/10 | vCenter centralise la gestion. Mais double couche de maintenance (ESXi + RHEL). Firmware ESXi + RHEL + Cassandra à coordonner. |

### 5.3 Option C : KVM/RHEV sur RHEL 9

**Description :** Déploiement de Cassandra dans des machines virtuelles KVM gérées par Red Hat Virtualization (RHV) ou la solution cockpit/libvirt native de RHEL 9. L'hyperviseur KVM étant intégré au noyau Linux, l'overhead est théoriquement plus faible que VMware (estimé 3-8% vs 5-15%).

Cette option est intéressante car elle reste dans l'écosystème Red Hat (conformément à la contrainte C-001) et ne nécessite pas de licences VMware supplémentaires. Le virtio-blk et virtio-scsi offrent des performances I/O proches du bare metal. Le passthrough PCI (VFIO) est également disponible pour un accès direct aux NVMe.

Toutefois, RHV a été officiellement déprécié par Red Hat au profit de Red Hat OpenShift Virtualization. Les organisations doivent planifier une transition vers OpenShift Virtualization ou une alternative.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | KVM dans le noyau Linux = surface d'attaque réduite vs hyperviseur dédié. SELinux sVirt pour l'isolation VM. |
| Exploitation | 6/10 | Outillage moins mature que vSphere (cockpit/virsh vs vCenter). Pas d'équivalent vMotion transparent. |
| Performance | 7/10 | Overhead KVM 3-8%. virtio-blk performant. Passthrough VFIO disponible pour NVMe. |
| Coût | 7/10 | Pas de licence hyperviseur additionnelle (inclus dans RHEL). Mais RHV déprécié = coût de migration futur. |
| Scalabilité | 7/10 | Provisionnement via templates KVM. Capacité limitée par les hôtes physiques. |
| Résilience | 6/10 | Pas de HA automatique comparable à vSphere HA sans cluster RHV. Anti-affinité manuelle. |
| Maintenabilité | 5/10 | RHV déprécié par Red Hat. Migration vers OpenShift Virtualization = projet additionnel. |

### 5.4 Option D : Conteneurs (Podman/OpenShift)

**Description :** Déploiement de Cassandra dans des conteneurs Podman rootless sur RHEL 9 ou via un opérateur Kubernetes sur Red Hat OpenShift. L'opérateur cass-operator (K8ssandra) peut gérer le cycle de vie du cluster Cassandra sur Kubernetes/OpenShift.

**Points d'attention critiques :**
- Cassandra est une application **stateful** qui gère elle-même sa topologie et sa réplication. L'orchestration Kubernetes entre en conflit partiel avec la gestion de topologie native de Cassandra.
- Le stockage persistant Kubernetes (PVC) ajoute une couche d'abstraction sur les disques qui dégrade les performances I/O.
- La gestion des identités des nœuds (seed nodes, IP, rack awareness) est complexe dans un environnement de pods éphémères.
- L'opérateur cass-operator (K8ssandra) est en version 1.x et n'a pas encore atteint la maturité d'un déploiement bare metal pour les clusters de production critiques.

Cette approche est envisageable pour les environnements de développement/test, mais **déconseillée pour un cluster de production à haute exigence de performance et de résilience**, surtout avec des contraintes PCI-DSS/ISO 27001 qui imposent une maîtrise fine de l'infrastructure.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 6/10 | Podman rootless + SELinux. Mais complexité de la sécurité réseau Kubernetes (NetworkPolicies). Surface d'attaque OpenShift significative. |
| Exploitation | 4/10 | Opérateur K8ssandra = double complexité (Kubernetes + Cassandra). Troubleshooting en environnement conteneurisé plus complexe. Compétences Kubernetes requises en plus de Cassandra (H-008). |
| Performance | 5/10 | Overlay réseau Kubernetes = latence additionnelle. PVC = overhead I/O. Pas d'accès NVMe natif sans hostPath (qui contourne l'abstraction Kubernetes). |
| Coût | 5/10 | OpenShift = licences Red Hat significatives. Complexité opérationnelle accrue = coût de compétences. |
| Scalabilité | 7/10 | Kubernetes facilite le scaling déclaratif. Mais StatefulSet = scaling ordonné, pas instantané. |
| Résilience | 5/10 | Kubernetes peut redémarrer les pods, mais le redémarrage d'un nœud Cassandra nécessite du streaming et du repair, pas un simple restart. Anti-affinité de pods à configurer finement. |
| Maintenabilité | 4/10 | Double stack Kubernetes + Cassandra à maintenir. Mise à jour de l'opérateur + mise à jour Cassandra = matrice de compatibilité complexe. |

### 5.5 Recommandation préliminaire — Virtualisation

**Option recommandée : A (Bare metal)** — `decision_status: proposé`

**Justification :** Pour un cluster Cassandra 5.0 de production avec exigences HA, PCI-DSS et ISO 27001, le bare metal offre les meilleures performances, la plus faible complexité opérationnelle et la plus grande conformité aux recommandations de la communauté Cassandra. L'absence de couche d'abstraction élimine les risques de contention I/O, de ballooning mémoire et de conflits avec la gestion de topologie native de Cassandra.

La virtualisation VMware reste une option viable (score exploitation 8/10) si l'organisation dispose déjà d'une infrastructure vSphere mature et si les équipes ne sont pas en mesure de gérer un parc bare metal. Dans ce cas, les conditions strictes (réservation CPU/RAM, RDM/passthrough, anti-affinité DRS) doivent être documentées et appliquées.

Les conteneurs sont déconseillés pour ce contexte de production critique.

**Conditions de validation :**
- Confirmation de la disponibilité de serveurs physiques dédiables dans le datacenter (Q-015)
- Confirmation des compétences d'exploitation bare metal vs VMware (Q-010, H-008)
- Si VMware est retenu : documentation des conditions obligatoires (anti-affinité, réservations, pas de vMotion)

---

## 6. Choix structurant 5 : Monitoring

### 6.1 Option A : Prometheus + Grafana + alertes

**Description :** Pile de monitoring open-source composée de Prometheus pour la collecte et le stockage des métriques, de Grafana pour la visualisation et d'Alertmanager pour les alertes. Cassandra 5.0 expose ses métriques JMX nativement, et l'exporteur `jmx_exporter` (ou le `cassandra-metrics-reporter` plus récent) convertit ces métriques au format Prometheus.

Cette pile est le standard de facto pour le monitoring des clusters Cassandra dans la communauté open-source. Elle bénéficie de dashboards Grafana communautaires dédiés à Cassandra (disponibles sur grafana.com) couvrant la latence par table, le débit de requêtes, la compaction en cours, l'état du gossip, la charge disque et les métriques JVM (heap, GC, threads).

La documentation officielle Cassandra (section Monitoring Metrics) expose les métriques clés à surveiller : `ReadLatency`, `WriteLatency`, `TotalDiskSpaceUsed`, `LiveDiskSpaceUsed`, `KeyCacheHitRate`, `PendingCompactions`, `DroppedMessages`, `GarbageCollector`, `StorageLoad`. Le jmx_exporter permet de collecter toutes ces métriques et de les stocker dans Prometheus avec une rétention configurable.

Pour la conformité PCI-DSS (exigence 10 — journalisation et monitoring), Prometheus + Grafana + Alertmanager fournissent la traçabilité, la visualisation et les alertes en temps réel. ISO 27001 (contrôle A.12.4 — journalisation et monitoring) est également couvert par cette pile.

**Composants :**

| Composant | Rôle | Déploiement |
|-----------|------|-------------|
| jmx_exporter (Java agent) | Exporte les métriques JMX Cassandra au format Prometheus sur le port 9103 | Sur chaque nœud Cassandra (agent JVM) |
| Prometheus | Collecte et stocke les métriques. Scrape des endpoints jmx_exporter toutes les 15-30 s | Serveur dédié hors cluster Cassandra |
| Alertmanager | Gestion des alertes (email, PagerDuty, Slack, webhook) | Colocalisé avec Prometheus ou dédié |
| Grafana | Dashboards de visualisation | Serveur dédié ou colocalisé avec Prometheus |
| Node Exporter | Métriques OS (CPU, RAM, disque, réseau) | Sur chaque nœud Cassandra |

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Endpoints Prometheus protégeables par TLS et authentification. Alertes en temps réel pour les anomalies. Compatible PCI-DSS 10 et ISO 27001 A.12.4. |
| Exploitation | 8/10 | Dashboards Grafana communautaires immédiatement disponibles. Alertes configurables finement. Requêtes PromQL puissantes pour le troubleshooting. |
| Performance | 8/10 | jmx_exporter = overhead CPU minimal (~2-5%). Prometheus conçu pour le pull léger. Pas d'impact sur les performances Cassandra. |
| Coût | 9/10 | Entièrement open-source (licence Apache 2.0). Seul le serveur de monitoring à provisionner. |
| Scalabilité | 7/10 | Prometheus single-node gère confortablement 5-20 nœuds Cassandra. Thanos ou Mimir pour la fédération si >50 nœuds. |
| Résilience | 6/10 | Prometheus single-node = SPOF monitoring. Ajouter un second Prometheus en HA ou Thanos pour la redondance. |
| Maintenabilité | 8/10 | Communauté active. Mises à jour régulières. Dashboards versionnés en JSON. Intégration native avec l'écosystème Kubernetes/Podman si migration future. |

### 6.2 Option B : Zabbix + agents

**Description :** Pile de monitoring enterprise basée sur Zabbix Server avec des agents Zabbix déployés sur chaque nœud Cassandra. Zabbix supporte nativement la collecte JMX via le Zabbix Java Gateway et propose des templates communautaires pour Cassandra.

Zabbix est un choix courant dans les datacenters on-premise d'entreprise, surtout lorsqu'une infrastructure Zabbix existante est déjà en place. Il offre une gestion centralisée des alertes, une historisation longue durée des métriques et un système de reporting intégré. Pour les organisations soumises à PCI-DSS et ISO 27001, Zabbix fournit des rapports d'audit et des tableaux de bord de conformité.

Toutefois, Zabbix est moins flexible que Prometheus pour les requêtes ad hoc (pas d'équivalent PromQL) et les dashboards de Zabbix sont moins riches visuellement que Grafana. Le Zabbix Java Gateway pour la collecte JMX peut introduire une latence de collecte plus importante et nécessite une configuration plus complexe que le jmx_exporter Prometheus.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Agents Zabbix chiffrés (TLS). Reporting d'audit intégré. Compatible PCI-DSS/ISO 27001. |
| Exploitation | 6/10 | Templates Cassandra communautaires disponibles mais moins riches que Grafana. Java Gateway = configuration supplémentaire. Reporting intégré utile pour les audits. |
| Performance | 6/10 | Agent Zabbix + Java Gateway = overhead plus élevé que jmx_exporter. Polling interval typiquement 30-60 s (moins granulaire). |
| Coût | 7/10 | Zabbix open-source (GPLv2). Support commercial Zabbix LLC disponible. Réutilisation de l'infrastructure Zabbix existante si applicable (Q-016). |
| Scalabilité | 7/10 | Zabbix Server gère des milliers de hosts. Proxies Zabbix pour la distribution. |
| Résilience | 7/10 | Zabbix HA natif disponible depuis Zabbix 6.0 (active/standby). Base PostgreSQL/MySQL pour l'historisation. |
| Maintenabilité | 6/10 | Mises à jour Zabbix Server + agents à coordonner. Configuration moins déclarative que Prometheus (GUI vs fichiers de config). |

### 6.3 Recommandation préliminaire — Monitoring

**Option recommandée : A (Prometheus + Grafana + Alertmanager)** — `decision_status: proposé`

**Justification :** La pile Prometheus + Grafana est le standard de la communauté Cassandra pour le monitoring de production. Elle offre les meilleurs dashboards Cassandra, la meilleure granularité de collecte (jmx_exporter natif), le meilleur outillage de requêtage (PromQL) et le coût le plus bas (open-source). Si une infrastructure Zabbix existante est déjà en place (Q-016), un déploiement hybride est envisageable (Zabbix pour l'infrastructure OS, Prometheus pour les métriques Cassandra spécifiques).

**Conditions de validation :**
- Confirmation de l'infrastructure de monitoring existante (Q-016)
- Si Zabbix existant : évaluer un déploiement hybride Zabbix (infra) + Prometheus (Cassandra)

---

## 7. Choix structurant 6 : Sauvegarde

### 7.1 Option A : Snapshots nodetool + scripts d'externalisation

**Description :** Stratégie de sauvegarde basée sur les fonctionnalités natives de Cassandra : `nodetool snapshot` pour les snapshots et les backups incrémentaux. Les snapshots sont des copies instantanées (hard links) des SSTables à un instant T, sans impact sur les performances. Les backups incrémentaux capturent chaque nouveau SSTable flushed.

La documentation officielle Cassandra décrit le processus : les snapshots créent des hard links vers les fichiers SSTable existants dans un répertoire `snapshots/` sous chaque table. Un fichier `schema.cql` est inclus pour la reconstruction du schéma. Les snapshots sont créés par `nodetool snapshot --tag <nom>` et nettoyés par `nodetool clearsnapshot`.

Pour l'externalisation, des scripts shell/Ansible copient les snapshots vers un stockage externe (NFS, serveur de sauvegarde dédié, bande). Le processus typique est : snapshot → flush → copie vers stockage externe → purge des snapshots locaux anciens. La restauration se fait par `sstableloader` ou `nodetool refresh` après rechargement des SSTables.

**Processus de sauvegarde proposé :**

1. `nodetool flush` — forcer le flush des memtables en SSTables
2. `nodetool snapshot --tag backup-YYYYMMDD` — créer un snapshot (instantané, ~0 impact I/O)
3. Script rsync/scp vers le serveur de sauvegarde externe
4. Vérification de l'intégrité (checksum) sur la destination
5. `nodetool clearsnapshot -t backup-YYYYMMDD` — purge du snapshot local
6. Rétention : 7 jours de snapshots quotidiens + 4 hebdomadaires + 3 mensuels (à ajuster)

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 6/10 | Snapshots locaux non chiffrés par défaut. Chiffrement du transport (SCP/rsync over SSH) et du stockage externe nécessaire pour PCI-DSS 3.4. |
| Exploitation | 6/10 | Scripts à développer et maintenir. Pas de GUI de gestion. Monitoring de l'exécution des sauvegardes à intégrer (cron + alertes). |
| Performance | 8/10 | Snapshot = hard links, quasi instantané, pas d'impact I/O pendant la création. Impact uniquement pendant la copie externe (bande passante réseau). |
| Coût | 9/10 | Fonctionnalité native Cassandra, pas de logiciel additionnel. Seul le stockage externe est un coût. |
| Scalabilité | 5/10 | Scripts à exécuter sur chaque nœud. Pas de coordination centralisée native. Avec 5+ nœuds = parallélisation des sauvegardes à orchestrer. |
| Résilience | 5/10 | Pas de vérification automatique de restaurabilité. RTO/RPO dépend de la fréquence des snapshots et de la vitesse de copie externe. RPO = durée entre deux snapshots (ex: 24h). RTO = temps de restauration des SSTables + streaming (INCONNU — dépend du volume). |
| Maintenabilité | 5/10 | Scripts custom = maintenance manuelle. Pas de changelog de sauvegarde intégré. Tests de restauration manuels. |

### 7.2 Option B : Medusa (Spotify/K8ssandra)

**Description :** Medusa est un outil de sauvegarde et restauration spécifiquement conçu pour Apache Cassandra, initialement développé par Spotify et maintenu par le projet K8ssandra. Il orchestre les sauvegardes de manière centralisée, gère les snapshots nodetool en arrière-plan, et supporte plusieurs backends de stockage (S3, GCS, Azure Blob, local, SFTP).

Medusa offre des avantages significatifs par rapport aux scripts custom : exécution centralisée (`medusa backup`), sauvegarde incrémentale via déduplication des SSTables, vérification de la sauvegarde (`medusa verify`), restauration orchestrée (`medusa restore-cluster`), et purge automatique des anciennes sauvegardes.

Pour un déploiement on-premise sans accès cloud, Medusa supporte le backend SFTP (serveur de sauvegarde local via SSH/SFTP) et le backend `local` (copie vers un répertoire monté, ex: NFS). L'intégration avec Ansible permet l'installation et la configuration standardisée sur tous les nœuds.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 7/10 | Chiffrement des sauvegardes supporté. Transport via SFTP (SSH). Contrôle d'accès au backend de stockage. |
| Exploitation | 8/10 | CLI centralisé. Sauvegarde/restauration en une commande. Vérification intégrée. Purge automatique des anciennes sauvegardes. |
| Performance | 8/10 | Déduplication SSTable = transfert uniquement des SSTables modifiés. Réduction significative du volume de sauvegarde pour les sauvegardes incrémentales. |
| Coût | 8/10 | Open-source (licence Apache 2.0). Coût = serveur de stockage + bande passante réseau. |
| Scalabilité | 8/10 | Exécution parallèle sur tous les nœuds. Coordination centralisée. Conçu pour les clusters de production multi-nœuds. |
| Résilience | 7/10 | Restauration de cluster complet orchestrée. Vérification de l'intégrité des sauvegardes. Mais dépendant du backend de stockage pour la durabilité. |
| Maintenabilité | 7/10 | Outil maintenu par la communauté K8ssandra. Configuration YAML standardisée. Mises à jour via pip/package. |

### 7.3 Option C : Solution de sauvegarde enterprise (Commvault, Veeam, NetBackup)

**Description :** Utilisation d'une solution de sauvegarde enterprise existante dans le datacenter pour sauvegarder les données Cassandra. Ces solutions offrent une gestion centralisée, une déduplication, un chiffrement, une rétention configurable et des rapports de conformité, mais nécessitent des scripts ou plugins spécifiques pour s'intégrer avec Cassandra (pre/post scripts pour `nodetool snapshot` et `nodetool clearsnapshot`).

Cette option est pertinente si l'organisation dispose déjà d'une solution enterprise avec des politiques de rétention et de conformité établies, et si les équipes d'exploitation sont formées sur cet outil. Toutefois, l'intégration avec Cassandra n'est pas native et nécessite un développement de scripts d'intégration similaire à l'option A, avec l'avantage de la gestion centralisée de la rétention, du chiffrement et du reporting.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 8/10 | Chiffrement natif. Rapports de conformité PCI-DSS/ISO 27001 intégrés. Gestion centralisée des droits d'accès. |
| Exploitation | 6/10 | GUI centralisée pour la gestion des sauvegardes. Mais scripts d'intégration Cassandra à développer. Support vendor pour l'outil de sauvegarde (pas pour l'intégration Cassandra). |
| Performance | 6/10 | Agent de sauvegarde = overhead supplémentaire. Transfert réseau vers le média de sauvegarde. Déduplication côté serveur réduit le volume stocké. |
| Coût | 4/10 | Licences enterprise significatives. Mais réutilisation de l'infrastructure existante si disponible (Q-017). |
| Scalabilité | 7/10 | Conçu pour gérer des centaines de serveurs. Mais l'intégration Cassandra reste un développement spécifique. |
| Résilience | 8/10 | Infrastructure de sauvegarde enterprise avec redondance, réplication des médias, disaster recovery intégré. |
| Maintenabilité | 6/10 | Maintenance de l'outil gérée par le vendor. Mais maintenance des scripts d'intégration Cassandra en interne. |

### 7.4 Recommandation préliminaire — Sauvegarde

**Option recommandée : B (Medusa)** — `decision_status: proposé`

**Justification :** Medusa est l'outil de sauvegarde recommandé par la communauté Cassandra pour les clusters de production. Il offre la meilleure intégration native avec Cassandra (déduplication SSTable, restauration de cluster orchestrée, vérification), un coût nul (open-source) et une exploitation centralisée. L'option A (scripts nodetool) est viable pour un déploiement initial simple mais devient difficile à maintenir au-delà de 5 nœuds. L'option C (enterprise) est pertinente si une solution existante est déjà en place (Q-017), mais l'intégration Cassandra reste un développement spécifique.

**Conditions de validation :**
- Confirmation de l'infrastructure de sauvegarde existante (Q-017)
- Test de restauration complet à planifier avant la mise en production
- Définition des RTO/RPO (INCONNU — à confirmer)

---

## 8. Synthèse des recommandations

| # | Choix structurant | Option recommandée | Score moyen (/10) | decision_status |
|---|-------------------|--------------------|-------------------|-----------------|
| 1 | Dimensionnement matériel | B — Profil équilibré (32 cœurs, 64 Go RAM, 2×NVMe 3.84 To) | 7.3 | proposé |
| 2 | Stockage | A — SSD NVMe local JBOD + commitlog NVMe dédié | 7.4 | proposé |
| 3 | Réseau | A — 10 Gbps, séparation logique VLAN | 7.3 | proposé |
| 4 | Virtualisation | A — Bare metal | 7.0 | proposé |
| 5 | Monitoring | A — Prometheus + Grafana + Alertmanager | 7.6 | proposé |
| 6 | Sauvegarde | B — Medusa (K8ssandra) | 7.6 | proposé |

### Dimensionnement cible du cluster (recommandation consolidée)

| Paramètre | Valeur recommandée | Condition |
|-----------|-------------------|-----------|
| Nombre de nœuds initial | 5 (1-5 To) à 8 (10 To) | Confirmé 5+ (H-004). Ajuster selon volume réel. |
| CPU par nœud | 32 cœurs / 64 threads | Profil équilibré |
| RAM par nœud | 64 Go DDR4 ECC | Heap 16 Go (G1GC) + ~48 Go page cache OS |
| Stockage données par nœud | 2× SSD NVMe 3.84 To JBOD | 7.68 To brut, ~6 To utile après compaction et marge |
| Stockage commitlog par nœud | 1× SSD NVMe 480 Go dédié | Séparé physiquement des données |
| Stockage OS par nœud | 2× SSD SATA 480 Go RAID 1 | OS + logs |
| Réseau par nœud | 2× 10 Gbps LACP | Séparation VLAN (DATA, CLUSTER, MGMT) |
| Alimentation | 2× redondante | Par nœud |
| Facteur de réplication | RF=3 | NetworkTopologyStrategy |
| vnodes | `num_tokens: 8` | Recommandation officielle pour cluster 5-50 nœuds |
| Snitch | GossipingPropertyFileSnitch | Recommandation officielle on-premise |
| RTO | INCONNU — à confirmer | Dépend de la criticité métier (Q-011) |
| RPO | INCONNU — à confirmer | Dépend de la fréquence de sauvegarde et de la criticité |

---

## 9. Alertes et risques identifiés

| ID | Risque | Probabilité | Impact | Criticité | Mitigation | Statut |
|----|--------|-------------|--------|-----------|------------|--------|
| RI-001 | Sous-dimensionnement ou surdimensionnement du cluster dû à l'absence de SLO de performance (Q-006 partiellement répondu — volumes confirmés, SLO latence/débit NON confirmés) | Élevée | Élevé | Élevée | Définir les SLO avant G2. Prévoir un test de charge avec `cassandra-stress` avant la mise en production. | ouvert |
| RI-002 | Budget insuffisant pour le profil matériel recommandé (Q-013) | Moyenne | Élevé | Élevée | Obtenir le budget avant la finalisation du dimensionnement. Option B (SAS) comme fallback si budget contraint. | ouvert |
| RI-003 | Compétences insuffisantes pour l'exploitation bare metal + Cassandra (H-008, Q-010) | Moyenne | Élevé | Élevée | Plan de formation Cassandra + RHEL 9. Runbooks détaillés dans le LLD. Si VMware préféré par les équipes, documenter les conditions obligatoires. | ouvert |
| RI-004 | Infrastructure réseau on-premise incompatible avec les recommandations VLAN/10 Gbps (Q-015) | Faible | Moyen | Moyenne | Audit réseau préalable. Option 1 Gbps acceptable pour 1-3 To mais déconseillée au-delà. | ouvert |
| RI-005 | Absence de test de restauration avant la mise en production | Moyenne | Élevé | Élevée | Planifier un test de restauration complet (Medusa restore-cluster) en environnement de recette. | ouvert |
| RI-006 | Conformité PCI-DSS/ISO 27001 non validable sans politique de sécurité détaillée | Moyenne | Élevé | Élevée | Les recommandations de chiffrement TLS, RBAC, segmentation réseau et audit logging sont incluses mais la validation formelle dépend de la politique de sécurité (Q-012 confirmé mais détails INCONNUS). | ouvert |

> **Alerte G3** : Les risques RI-001, RI-002, RI-003, RI-005 et RI-006 sont de criticité Élevée avec statut `ouvert`. Selon le contrat de gouvernance, cela impose le verdict `REFUSE` en G4. Ces risques doivent être traités avant la validation de l'architecture.

---

## 10. Informations manquantes spécifiques à l'infrastructure

| ID | Question | Impact sur l'infrastructure | Criticité | Bloquant | Responsable |
|----|----------|-----------------------------|-----------|----------|-------------|
| Q-INF-001 | Quels sont les SLO de latence et débit (P50, P95, P99) ? | Dimensionnement CPU/RAM, choix NVMe vs SAS, nombre de nœuds | Élevée | Oui — dimensionnement non validable | Architecte + Métier |
| Q-INF-002 | Quel est le budget d'investissement pour les serveurs, le réseau et le stockage ? | Choix du profil matériel, nombre de nœuds, NVMe vs SAS | Élevée | Oui — choix matériel non finalisable | Sponsor / Finance |
| Q-INF-003 | Quelles sont les compétences des équipes sur le bare metal, VMware, RHEL 9 et Cassandra ? | Choix virtualisation (bare metal vs VMware) et plan de formation | Moyenne | Non — recommandation formulable mais exploitabilité non validable | Équipe exploitation (Q-010) |
| Q-INF-004 | Quelle est l'infrastructure réseau existante (bande passante, switches, VLAN, firewall) ? | Architecture réseau, choix 10 Gbps vs 1 Gbps, segmentation VLAN | Moyenne | Non — recommandation formulable mais déploiement non planifiable | Équipe réseau |
| Q-INF-005 | Existe-t-il une solution de sauvegarde centralisée (Commvault, Veeam, NetBackup) ? | Choix de la stratégie de sauvegarde (Medusa vs enterprise) | Faible | Non | Équipe exploitation |
| Q-INF-006 | Quels sont les RTO et RPO attendus ? | Dimensionnement de la sauvegarde, fréquence des snapshots, architecture de restauration | Élevée | Oui — stratégie de sauvegarde non validable | Métier + Exploitation |

---

## 11. Points ouverts

| ID | Point | Impact | Priorité |
|----|-------|--------|----------|
| PO-INF-001 | SLO de latence/débit non définis | Dimensionnement matériel non validable | Haute |
| PO-INF-002 | Budget non communiqué | Choix matériel et nombre de nœuds non finalisable | Haute |
| PO-INF-003 | RTO/RPO non définis | Stratégie de sauvegarde non validable | Haute |
| PO-INF-004 | Infrastructure réseau existante non décrite | Déploiement réseau non planifiable | Moyenne |
| PO-INF-005 | Compétences équipe non confirmées | Choix bare metal vs VMware non arbitrable | Moyenne |
| PO-INF-006 | Solution de sauvegarde existante non identifiée | Intégration sauvegarde non planifiable | Faible |

---

## 12. Preuves et sources

| Source | URL / Référence | Date consultation |
|--------|-----------------|-------------------|
| Doc officielle Cassandra 5.0 — Hardware Choices | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html | 11/06/2026 |
| Doc officielle Cassandra 5.0 — Production Recommendations | https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html | 11/06/2026 |
| Doc officielle Cassandra 5.0 — Backups | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/backups.html | 11/06/2026 |
| Doc officielle Cassandra 5.0 — Troubleshooting/Use Tools | https://cassandra.apache.org/doc/5.0/cassandra/troubleshooting/use_tools.html | 11/06/2026 |
| Doc officielle Cassandra 5.0 — Installing | https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html | 11/06/2026 |
| Medusa (K8ssandra) — GitHub | https://github.com/thelastpickle/cassandra-medusa | Référence communautaire |
| Cassandra vnodes — Availability whitepaper (Lynch/Snyder) | https://github.com/jolynch/python_performance_toolkit/raw/master/notebooks/cassandra_availability/whitepaper/cassandra-availability-virtual.pdf | Référence dans doc officielle |

---

## 13. Protocole de retour

```yaml
status: partiel
deliverable: "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-infrastructure.md"
summary: >
  Analyse d'architecture infrastructure on-premise pour Apache Cassandra 5.0 sur RHEL 9,
  cluster 5+ nœuds, 1-10 To. Six choix structurants analysés avec 2-4 options chacun,
  évalués sur les 7 axes obligatoires. Recommandations : profil matériel équilibré (32 cœurs,
  64 Go RAM), SSD NVMe local JBOD + commitlog dédié, réseau 10 Gbps avec VLAN, bare metal,
  Prometheus+Grafana, sauvegarde Medusa. Toutes les recommandations en decision_status: proposé.
  5 risques de criticité Élevée avec statut ouvert (SLO, budget, compétences, test restauration,
  conformité) imposent le verdict REFUSE en G4. 6 informations manquantes dont 3 bloquantes.
facts:
  - id: F-INF-001
    statement: "Cassandra recommande JBOD ou RAID0, déconseille explicitement SAN/NAS pour les données."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html"
  - id: F-INF-002
    statement: "Cassandra recommande de séparer le commitlog et les données sur des disques physiques distincts."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html"
  - id: F-INF-003
    statement: "Cassandra recommande un read-ahead de 4 KB pour SSD et 64 KB pour disques rotatifs."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: F-INF-004
    statement: "Cassandra recommande un minimum de 8 Go RAM et 2 cœurs pour la production, avec un heap max de 50% de la RAM et ECC RAM obligatoire."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html"
  - id: F-INF-005
    statement: "Les snapshots Cassandra sont des hard links vers les fichiers SSTable existants, créés quasi instantanément sans impact I/O."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/backups.html"
  - id: F-INF-006
    statement: "Cassandra est hautement concurrent et bénéficie de plus de cœurs CPU. Le chemin d'écriture est CPU-bound."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html"
  - id: F-INF-007
    statement: "Le chiffrement inter-nœuds et client-serveur doit être configuré dès l'installation initiale."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: F-INF-008
    statement: "Les racks doivent être configurés dès le déploiement initial. Le changement ultérieur est non supporté."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: F-INF-009
    statement: "GossipingPropertyFileSnitch est recommandé pour les environnements on-premise."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: F-INF-010
    statement: "num_tokens: 8 offre un bon équilibre avec ~10% de variance de charge et un impact minimal sur les performances."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
assumptions:
  - id: H-INF-001
    statement: "Le facteur de réplication sera RF=3 pour les données de production."
    impact_if_false: "HA compromise, non-conformité PCI-DSS."
  - id: H-INF-002
    statement: "Le cluster sera déployé avec 5 nœuds initiaux, extensible."
    impact_if_false: "Capacité réduite, RF=3 avec CL=QUORUM moins tolérant."
  - id: H-INF-003
    statement: "Les nœuds seront homogènes (mêmes spécifications matérielles)."
    impact_if_false: "Hotspots, déséquilibre de charge."
  - id: H-INF-004
    statement: "L'espace disque sera dimensionné avec un ratio compaction 50% + marge 30%."
    impact_if_false: "Compactions bloquées, nœud en panne."
recommendations:
  - "Retenir le profil matériel équilibré (option B) comme baseline — ajuster après confirmation des SLO et du budget."
  - "Imposer SSD NVMe local en JBOD avec commitlog séparé — éviter le SAN (antipattern documenté)."
  - "Déployer en bare metal sauf si l'organisation impose VMware — dans ce cas documenter les conditions obligatoires."
  - "Déployer Prometheus + Grafana pour le monitoring avec jmx_exporter sur chaque nœud."
  - "Adopter Medusa pour les sauvegardes avec backend SFTP vers un serveur de sauvegarde on-premise."
  - "Planifier un test de restauration complet avant la mise en production."
  - "Obtenir les SLO de performance, le budget et les RTO/RPO avant la finalisation du dimensionnement."
  - "Configurer les racks, le snitch et le chiffrement TLS dès l'installation initiale (non modifiable après)."
validation:
  gates_checked: [G1, G3]
  verdict: non-conforme
  blockers:
    - "RI-001 : SLO de performance non définis — criticité Élevée, statut ouvert"
    - "RI-002 : Budget non confirmé — criticité Élevée, statut ouvert"
    - "RI-003 : Compétences non confirmées — criticité Élevée, statut ouvert"
    - "RI-005 : Test de restauration non planifié — criticité Élevée, statut ouvert"
    - "RI-006 : Conformité PCI-DSS/ISO 27001 non validable sans détails politique sécurité — criticité Élevée, statut ouvert"
evidence:
  - type: documentation_officielle
    description: "Documentation Apache Cassandra 5.0 — Hardware, Production, Backups, Troubleshooting"
    urls:
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/backups.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/troubleshooting/use_tools.html"
  - type: mission
    description: "Fichier mission.md et analyse contexte-metier.md"
    paths:
      - "missions/mission-cassandra-redhat-2026-06-11/mission.md"
      - "missions/mission-cassandra-redhat-2026-06-11/analyses/contexte-metier.md"
missing_information:
  - id: Q-INF-001
    question: "Quels sont les SLO de latence et débit (P50, P95, P99) ?"
    impact: "Dimensionnement CPU/RAM, choix NVMe vs SAS, nombre de nœuds"
    blocking: true
  - id: Q-INF-002
    question: "Quel est le budget d'investissement pour les serveurs, le réseau et le stockage ?"
    impact: "Choix du profil matériel, nombre de nœuds, NVMe vs SAS"
    blocking: true
  - id: Q-INF-003
    question: "Quelles sont les compétences des équipes sur bare metal, VMware, RHEL 9, Cassandra ?"
    impact: "Choix virtualisation et plan de formation"
    blocking: false
  - id: Q-INF-004
    question: "Quelle est l'infrastructure réseau existante ?"
    impact: "Architecture réseau et déploiement"
    blocking: false
  - id: Q-INF-005
    question: "Existe-t-il une solution de sauvegarde centralisée ?"
    impact: "Stratégie de sauvegarde"
    blocking: false
  - id: Q-INF-006
    question: "Quels sont les RTO et RPO attendus ?"
    impact: "Stratégie de sauvegarde et architecture de restauration"
    blocking: true
open_points:
  - "PO-INF-001 : SLO de latence/débit non définis"
  - "PO-INF-002 : Budget non communiqué"
  - "PO-INF-003 : RTO/RPO non définis"
  - "PO-INF-004 : Infrastructure réseau existante non décrite"
  - "PO-INF-005 : Compétences équipe non confirmées"
  - "PO-INF-006 : Solution de sauvegarde existante non identifiée"
confidence: moyen
alerts:
  - "5 risques de criticité Élevée avec statut ouvert — verdict G4 = REFUSE obligatoire selon la gouvernance."
  - "SLO de performance (latence, débit) non confirmés — dimensionnement matériel basé sur des hypothèses à valider."
  - "Budget non communiqué — le choix entre profil I/O intensif et équilibré ne peut être finalisé."
  - "RTO/RPO non définis — la stratégie de sauvegarde et le test de restauration ne peuvent pas être validés."
  - "Compétences Cassandra non confirmées — le choix bare metal vs VMware et le plan de formation dépendent de cette information."
  - "Le SAN est un antipattern documenté par Cassandra — à rejeter formellement si proposé par les équipes infrastructure."
  - "Les racks et le chiffrement TLS doivent être configurés dès l'installation initiale — changement ultérieur non supporté (F-INF-007, F-INF-008)."
```
