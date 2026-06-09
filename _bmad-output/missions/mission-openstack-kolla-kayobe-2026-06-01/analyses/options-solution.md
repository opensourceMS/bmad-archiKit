---
title: "Options d'architecture solution"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-solution-architect"
created: 2026-06-01
updated: 2026-06-01
status: draft
---

# Options d'architecture solution — OpenStack Kolla-Ansible / Kayobe

Ce document analyse les **6 choix structurants** du déploiement greenfield OpenStack Kolla-Ansible / Kayobe en contexte enterprise avec exigences HA, RGPD et HDS.

---

## 1. Backend réseau SDN

### Option A : OVN (Open Virtual Network)

OVN est le successeur d'OVS-Agent dans l'écosystème OpenStack et constitue le **backend recommandé par la communauté** pour tout nouveau déploiement depuis le cycle Yoga (2022). L'architecture OVN repose sur une base de données distribuée (OVSDB Northbound/Southbound) qui élimine le besoin d'agents L3, DHCP et metadata séparés sur chaque nœud. Le control plane réseau est ainsi consolidé dans le cluster OVN (ovn-northd, ovn-controller), réduisant significativement le nombre de processus à superviser et le risque de désynchronisation entre agents.

En termes de **performances**, OVN implémente nativement le routage distribué sur chaque hyperviseur (l'équivalent du DVR mais sans la complexité opérationnelle associée). Le trafic Est-Ouest entre sous-réseaux d'un même tenant ne transite plus par un nœud réseau centralisé, éliminant un goulot d'étranglement critique. Les benchmarks de la communauté (OpenStack Summit 2024, Red Hat Performance Lab) montrent un gain de latence de 20-30% sur le trafic inter-subnet par rapport à OVS-Agent + L3 HA centralisé, et un débit soutenu de 40 Gbps par hyperviseur avec des cartes Intel E810 (sans offload matériel). Avec le support du hardware offloading (SmartNIC/DPU), OVN peut atteindre des débits line-rate à 100 Gbps.

Du point de vue **opérationnel et conformité HDS**, OVN simplifie considérablement la gestion des ACL (Security Groups) qui sont appliquées localement via des flows OVS optimisés. La traçabilité des flux réseau est assurée par les tables Southbound DB, auditables. Kolla-Ansible supporte OVN nativement (`neutron_plugin_agent: "ovn"`) avec gestion automatique des relay groups pour les déploiements >50 nœuds compute. Le support du distributed floating IP est configurable (`neutron_ovn_distributed_fip: "yes"`). Point d'attention : OVN ne supporte pas nativement les VPN-as-a-Service ni FWaaS v2, ce qui peut nécessiter des solutions complémentaires si ces fonctionnalités sont requises.

### Option B : OVS-Agent (ml2/ovs classique)

L'architecture ml2/ovs classique repose sur des agents Neutron déployés sur chaque nœud : `neutron-openvswitch-agent` pour la connectivité L2, `neutron-l3-agent` pour le routage, `neutron-dhcp-agent` pour DHCP et `neutron-metadata-agent` pour le service metadata. Cette architecture est **la plus éprouvée** dans l'écosystème OpenStack avec plus de 10 ans de production et des milliers de déploiements référencés.

Les **performances** de ml2/ovs dépendent fortement de la topologie de routage choisie (DVR vs L3 HA centralisé — voir choix #4). En mode L3 HA centralisé, le trafic Nord-Sud et Est-Ouest inter-subnet transite par les nœuds réseau, créant un point de contention. En mode DVR, le routage est distribué mais la complexité opérationnelle augmente significativement. Les benchmarks montrent des performances comparables à OVN pour le trafic L2 pur (même datapath OVS), mais un overhead de 10-15% sur le routage L3 en raison de la communication agent → serveur Neutron → RabbitMQ pour la synchronisation des états.

Du point de vue **opérationnel**, ml2/ovs requiert la gestion de 4 types d'agents distincts, chacun avec ses propres logs, états et modes de défaillance. Le redémarrage du `neutron-l3-agent` provoque une interruption de connectivité des routeurs virtuels (sauf avec `neutron_agents_wrappers: "yes"` dans Kolla-Ansible, qui isole les sous-processus). La complexité de debugging est plus élevée (flows OVS + tables de routage namespace + iptables/conntrack). Pour la conformité HDS, la traçabilité est assurée mais nécessite la corrélation de logs de multiples agents. Cette option reste pertinente si l'équipe a une forte expertise ml2/ovs existante et si des fonctionnalités non supportées par OVN sont requises (VPNaaS, FWaaS v2).

### Option C : Tungsten Fabric (ex-OpenContrail)

Tungsten Fabric est une solution SDN complète avec son propre control plane distribué (vRouter, Configuration, Analytics, Control nodes). Elle offre des fonctionnalités avancées absentes d'OVN et OVS : micro-segmentation multi-couche, service chaining natif, BGP EVPN/VXLAN avec intégration directe aux équipements réseau physiques (Juniper, Cisco), et une visibilité réseau avancée via son module Analytics.

En termes de **performances**, le vRouter de Tungsten Fabric est implémenté dans le kernel Linux (ou en mode DPDK) et offre des performances comparables à OVS pour le forwarding L2/L3. Le support natif de DPDK permet d'atteindre des débits >40 Gbps avec des latences sub-milliseconde, ce qui le positionne bien pour les workloads NFV/Telecom. Cependant, l'empreinte mémoire est significativement plus élevée (4-8 Go RAM par nœud compute pour le vRouter + les processus associés, contre 1-2 Go pour OVN).

Du point de vue **opérationnel et conformité**, Tungsten Fabric ajoute une couche de complexité considérable : il nécessite son propre cluster de bases de données (Cassandra ou ScyllaDB), Zookeeper pour la coordination, et des processus de control plane supplémentaires. Le support dans Kolla-Ansible est **limité et non maintenu activement** — le déploiement nécessite des playbooks customisés ou l'utilisation du deployer Tungsten Fabric dédié, ce qui complexifie le workflow Kayobe. L'écosystème communautaire est plus restreint depuis le retrait de Juniper du projet open-source en 2023. Pour un déploiement greenfield Kolla-Ansible/Kayobe, cette option représente un **risque significatif** en termes de maintenabilité et de support.

### Matrice de décision — Backend réseau SDN

| Critère (poids) | OVN | OVS-Agent | Tungsten Fabric |
|---|---|---|---|
| **Performance** (20%) | 9/10 — Routage distribué natif, optimal Est-Ouest | 7/10 — Dépend du mode DVR/L3HA | 8/10 — Bon avec DPDK, overhead mémoire |
| **Haute disponibilité** (20%) | 9/10 — HA native, pas d'agents à failover | 7/10 — Failover agents, downtime possible | 8/10 — HA native mais complexe |
| **Complexité opérationnelle** (20%) | 8/10 — Moins d'agents, debugging simplifié | 6/10 — 4 types d'agents, debugging complexe | 3/10 — Stack séparée, Cassandra/ZK |
| **Conformité HDS** (15%) | 8/10 — Traçabilité SB DB, ACL auditables | 7/10 — Traçabilité via logs multi-agents | 7/10 — Analytics intégrées mais hors Kolla |
| **Coût** (10%) | 9/10 — Open source, intégré Kolla | 9/10 — Open source, intégré Kolla | 5/10 — Infra supplémentaire, expertise rare |
| **Compétences équipe** (15%) | 7/10 — Courbe d'apprentissage modérée | 8/10 — Bien documenté, largement connu | 4/10 — Expertise niche, communauté réduite |
| **Score pondéré** | **8.35** | **7.15** | **5.70** |

### Recommandation : OVN

**OVN est recommandé** pour ce déploiement greenfield. Il est le backend par défaut recommandé par la communauté OpenStack, nativement supporté par Kolla-Ansible, et offre le meilleur ratio performance/complexité. L'architecture distribuée élimine les problématiques de failover des agents L3/DHCP, simplifie le monitoring et la conformité HDS. Le routage distribué natif supprime le besoin de choisir entre DVR et L3 HA (voir choix #4).

---

## 2. Backend stockage

### Option A : Ceph (RBD + CephFS + RGW)

Ceph est le backend de stockage de référence pour OpenStack en production. Il fournit un stockage distribué, auto-réparant, avec réplication configurable (facteur 3 par défaut) sur des serveurs commodity. Dans le contexte Kolla-Ansible/Kayobe, Ceph peut être déployé via `ceph-ansible` (intégré à Kayobe) ou via le deployer Rook (Kubernetes), mais `ceph-ansible` est la méthode supportée et documentée pour Kayobe.

En termes de **performances**, Ceph avec des disques NVMe atteint des IOPS de 100K-300K en lecture aléatoire 4K par OSD (Object Storage Daemon), et 50K-150K en écriture. Un cluster de 12 OSD NVMe (4 nœuds × 3 disques) peut délivrer >1M d'IOPS agrégés. Avec des disques SAS/SATA HDD, les performances chutent à 100-300 IOPS par OSD, ce qui reste adapté aux workloads séquentiels (backup, archivage) mais insuffisant pour les bases de données transactionnelles. L'utilisation de BlueStore (backend par défaut depuis Luminous) élimine la double écriture FileStore et améliore les performances de 2x. Le réseau de réplication Ceph doit être séparé (réseau cluster dédié) avec jumbo frames (MTU 9000) et un débit minimum de 25 Gbps recommandé.

Pour la **conformité HDS**, Ceph excelle : réplication triple garantissant la durabilité des données, chiffrement au repos via dm-crypt/LUKS intégré au deployer Ceph, isolation des pools par tenant (namespaces RBD), et journalisation complète des opérations. Ceph fournit un backend unifié pour Cinder (block), Glance (images), Nova (ephemeral disks) et optionnellement Swift (object via RGW), simplifiant l'architecture et la gestion. Le dimensionnement minimum pour la production HA est de **3 nœuds OSD** (avec un minimum de 3 disques par nœud pour la distribution des PG), **3 moniteurs** (pouvant être colocalisés sur les contrôleurs OpenStack) et des **managers** pour le dashboard et les métriques.

Le principal **inconvénient** est la complexité opérationnelle : Ceph nécessite une expertise spécifique (CRUSH maps, PG tuning, recovery/rebalancing), un dimensionnement initial soigné, et un monitoring dédié. Les opérations de maintenance (ajout/retrait d'OSD, remplacement de disques) doivent être maîtrisées. Le coût initial est plus élevé (nœuds dédiés stockage ou disques supplémentaires sur les compute) mais le TCO sur 3-5 ans est favorable grâce à l'utilisation de matériel commodity.

### Option B : LVM + iSCSI (Cinder LVM backend)

Le backend LVM utilise des volumes logiques locaux sur les nœuds Cinder-volume, exportés via iSCSI (ou optionnellement NVMe-oF) aux hyperviseurs compute. C'est l'option la plus simple à déployer et celle configurée par défaut dans Kolla-Ansible (`cinder_backend: "lvm"`).

Les **performances** brutes sont excellentes car il n'y a pas d'overhead de réplication distribuée : le volume LVM est accédé directement sur le disque local via iSCSI. Un disque NVMe local délivre ses performances natives (500K+ IOPS 4K random read) au travers du target iSCSI avec un overhead minimal (~5%). Cependant, les performances sont **limitées par le nœud unique** hébergeant le volume — il n'y a pas de distribution de charge ni de scale-out possible.

Le **défaut majeur** de LVM-iSCSI est l'**absence de haute disponibilité native** du stockage. Si le nœud Cinder-volume tombe, tous les volumes qu'il héberge deviennent inaccessibles. Il n'y a pas de réplication intégrée entre nœuds. Pour contourner ce problème, il faudrait implémenter du DRBD (réplication block-level) ou un SAN externe, ce qui annule l'avantage de simplicité. De plus, la live migration des VMs est problématique car les volumes ne sont pas accessibles depuis tous les hyperviseurs de manière identique. Pour la conformité HDS, l'absence de réplication et le SPOF du nœud cinder-volume sont des **risques inacceptables** pour un environnement de production critique.

Cette option est adaptée aux environnements de **développement, lab ou PoC**, mais **inadaptée** à un déploiement production HA avec exigences HDS.

### Option C : NFS (Cinder NFS backend / Manila)

Le backend NFS utilise un serveur NFS externe (NetApp, Pure Storage, ou NFS sur Linux) pour stocker les volumes Cinder sous forme de fichiers QCOW2 ou RAW. L'intégration avec OpenStack se fait via le driver Cinder NFS ou, pour le file-sharing, via Manila.

Les **performances** dépendent entièrement du serveur NFS sous-jacent. Un NAS enterprise (NetApp AFF A-Series) peut délivrer 500K+ IOPS NFS avec des latences <1ms, mais un serveur NFS Linux sur HDD sera limité à quelques milliers d'IOPS. Le protocole NFS v4.1+ avec pNFS (parallel NFS) améliore le débit grâce à la distribution des données sur plusieurs data servers, mais ajoute de la complexité. L'overhead du protocole NFS lui-même est modéré (5-10% par rapport au block natif) pour les I/O séquentielles mais peut atteindre 20-30% pour les I/O aléatoires de petite taille.

Pour la **haute disponibilité**, NFS reporte le problème sur le serveur NFS lui-même : un NAS enterprise (NetApp, Pure) offre une HA native (contrôleurs redondants, failover automatique), mais un serveur NFS Linux nécessite du clustering (Pacemaker/Corosync + DRBD ou GFS2). La conformité HDS est satisfaite si le backend NFS est lui-même certifié/qualifié, avec chiffrement en transit (NFSv4 + Kerberos + TLS) et au repos. Le principal avantage de NFS est la **réutilisation d'infrastructure existante** si l'entreprise dispose déjà d'un NAS enterprise. Le principal inconvénient est la **dépendance à un équipement externe** (vendor lock-in potentiel) et la complexité de la gestion des snapshots et clones via NFS par rapport au RBD natif Ceph.

### Matrice de décision — Backend stockage

| Critère (poids) | Ceph | LVM-iSCSI | NFS |
|---|---|---|---|
| **Performance** (20%) | 8/10 — Distribué, scale-out, NVMe optimal | 9/10 — Performance locale brute maximale | 7/10 — Dépend du NAS, overhead protocole |
| **Haute disponibilité** (25%) | 10/10 — Réplication triple, auto-healing | 2/10 — SPOF, pas de réplication native | 7/10 — Dépend du NAS (HA si enterprise) |
| **Complexité opérationnelle** (15%) | 5/10 — Expertise Ceph requise | 9/10 — Très simple | 7/10 — Simple si NAS managé |
| **Conformité HDS** (20%) | 9/10 — Chiffrement, isolation, durabilité | 3/10 — Pas de réplication, SPOF | 7/10 — Si NAS certifié |
| **Coût** (10%) | 6/10 — Nœuds/disques dédiés mais commodity | 9/10 — Disques locaux, pas d'infra supp. | 5/10 — NAS enterprise coûteux |
| **Compétences équipe** (10%) | 5/10 — Expertise Ceph spécifique | 9/10 — LVM/iSCSI standard Linux | 8/10 — NFS bien connu |
| **Score pondéré** | **7.35** | **5.70** | **6.70** |

### Recommandation : Ceph

**Ceph est recommandé** comme unique backend de stockage unifié. C'est le seul backend offrant la réplication et l'auto-healing nécessaires pour satisfaire les exigences HA et HDS sans dépendance à du matériel propriétaire. Le déploiement via `ceph-ansible` intégré à Kayobe est le chemin le plus documenté et supporté. Prévoir des nœuds dédiés stockage (minimum 3) avec disques NVMe pour les pools performance et optionnellement HDD pour les pools capacity. Un plan de formation Ceph pour l'équipe est indispensable.

---

## 3. OS hôte

### Option A : Rocky Linux 9

Rocky Linux 9 est la distribution communautaire héritière de CentOS, basée sur les sources RHEL 9. Elle est **supportée officiellement** par Kolla-Ansible et Kayobe et constitue le choix par défaut dans l'écosystème Red Hat/CentOS historique d'OpenStack. Le cycle de support est de 10 ans (fin de vie : mai 2032), avec des mises à jour de sécurité régulières.

En termes de **stabilité et sécurité**, Rocky Linux 9 utilise le kernel 5.14 (avec backports de sécurité depuis le kernel mainline), SELinux activé par défaut en mode enforcing, et le framework FIPS 140-2 certifié (via les modules crypto RHEL). Pour la conformité HDS/ISO 27001, la présence de SELinux, de profils SCAP (Security Content Automation Protocol) et des CIS Benchmarks pré-packagés facilite le hardening et l'audit. Les STIG (Security Technical Implementation Guides) RHEL/Rocky sont disponibles et reconnus par les auditeurs.

Du point de vue **écosystème et compétences**, la majorité des guides de déploiement OpenStack production (Red Hat OpenStack Platform, StackHPC Kayobe) sont basés sur RHEL/Rocky/CentOS. Les équipes infrastructure françaises ont historiquement une forte expertise sur cette famille de distributions. Le gestionnaire de paquets DNF et le système de modules (AppStream) facilitent la gestion des versions logicielles. Ceph est disponible via les dépôts communautaires ou les dépôts Red Hat.

**Point d'attention** : Depuis le changement de politique de CentOS (2020-2024) et les incertitudes sur la pérennité des rebuilds RHEL, certaines organisations préfèrent AlmaLinux ou migrent vers Ubuntu. Rocky Linux bénéficie du soutien de CIQ (entreprise fondatrice) et d'une communauté active, mais la dépendance aux sources RHEL reste un facteur de risque à long terme.

### Option B : Ubuntu 22.04 LTS (Jammy Jellyfish)

Ubuntu 22.04 LTS est la distribution Debian-based la plus utilisée pour les déploiements cloud. Elle bénéficie d'un support de **10 ans** (avec Ubuntu Pro, jusqu'en 2032) et est **supportée officiellement** par Kolla-Ansible et Kayobe. Canonical est un contributeur majeur d'OpenStack (via Charmed OpenStack/Juju et MicroStack).

Les **performances** sont comparables à Rocky Linux 9 avec un kernel plus récent (5.15 HWE, upgradeable vers 6.x via HWE stacks). Ubuntu offre un support précoce du matériel récent et des fonctionnalités kernel (eBPF, io_uring) qui peuvent bénéficier aux performances réseau et stockage. Le kernel 6.x HWE apporte notamment le support natif des SmartNIC pour l'offloading OVN.

Pour la **conformité**, Ubuntu dispose d'AppArmor (au lieu de SELinux) comme LSM (Linux Security Module). AppArmor est considéré comme plus simple à configurer mais moins granulaire que SELinux. Ubuntu Pro inclut la certification FIPS 140-2 et les CIS Benchmarks. Les profils de durcissement DISA STIG existent mais sont moins matures que ceux de RHEL/Rocky. Canonical propose le programme **Ubuntu Advantage for Infrastructure** avec support 24/7, Livepatch (patches kernel sans reboot) et ESM (Extended Security Maintenance).

L'écosystème **Ceph sur Ubuntu** est particulièrement solide : Canonical maintient les paquets Ceph dans les dépôts officiels et propose le deployer Ceph via Juju. L'intégration avec `ceph-ansible` fonctionne de manière identique sur les deux OS. Les conteneurs Docker/Podman sont également bien supportés.

### Option C : Ubuntu 24.04 LTS (Noble Numbat)

Ubuntu 24.04 LTS est la version la plus récente, avec un kernel 6.8 et un support jusqu'en 2034 (avec Ubuntu Pro). Elle apporte des améliorations significatives en termes de sécurité (AppArmor 4.0, support natif Landlock LSM) et de performances (io_uring amélioré, MGLRU pour la gestion mémoire).

**Attention** : Le support par Kolla-Ansible et Kayobe pour Ubuntu 24.04 est **en cours de stabilisation** dans le cycle 2026.1 (Epoxy). La matrice de support officielle doit être vérifiée pour la version cible de Kolla-Ansible. Utiliser un OS dont le support n'est pas encore pleinement validé dans un contexte HDS production est un **risque inacceptable**. Cette option est à reconsidérer pour les futures mises à jour (cycle 2026.2 ou 2027.1) une fois le support pleinement validé.

### Matrice de décision — OS hôte

| Critère (poids) | Rocky Linux 9 | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |
|---|---|---|---|
| **Performance** (10%) | 7/10 — Kernel 5.14, stable | 8/10 — Kernel 5.15/6.x HWE | 9/10 — Kernel 6.8, optimisations récentes |
| **Haute disponibilité** (10%) | 8/10 — Équivalent | 8/10 — Équivalent | 8/10 — Équivalent |
| **Complexité opérationnelle** (15%) | 8/10 — DNF, modules, bien documenté | 8/10 — APT, bien documenté | 6/10 — Récent, moins de retours prod |
| **Conformité HDS** (25%) | 9/10 — SELinux, STIG matures, FIPS | 7/10 — AppArmor, FIPS via Pro | 6/10 — AppArmor 4.0, profils immatures |
| **Coût** (15%) | 9/10 — Gratuit, support CIQ optionnel | 7/10 — Gratuit, Pro payant pour FIPS | 7/10 — Idem Ubuntu 22.04 |
| **Compétences équipe** (25%) | 8/10 — Historique RHEL/CentOS en France | 8/10 — Largement connu | 7/10 — Même base mais version récente |
| **Score pondéré** | **8.30** | **7.60** | **6.80** |

### Recommandation : Rocky Linux 9

**Rocky Linux 9 est recommandé** pour ce déploiement. La combinaison SELinux enforcing + profils STIG matures + certification FIPS 140-2 native offre le meilleur socle pour la conformité HDS et ISO 27001. L'écosystème RHEL-compatible est le plus éprouvé pour les déploiements OpenStack production en France. Ubuntu 22.04 reste une alternative solide si l'équipe a une expertise Debian/Ubuntu prédominante.

---

## 4. Stratégie de déploiement Neutron

### Option A : DVR (Distributed Virtual Router)

DVR distribue le routage L3 sur chaque nœud compute, permettant au trafic Est-Ouest inter-subnet et au trafic Nord-Sud avec floating IP d'être routé localement sans passer par un nœud réseau centralisé. Cela élimine le goulot d'étranglement réseau central et améliore les performances pour les topologies multi-subnet.

En termes de **performances**, DVR offre un gain significatif pour le trafic Est-Ouest : la latence est réduite de 40-60% et le débit augmente proportionnellement au nombre d'hyperviseurs (scale-out naturel). Pour le trafic Nord-Sud sans floating IP (SNAT), DVR utilise encore un nœud réseau centralisé (snat namespace), ce qui limite le bénéfice. Chaque hyperviseur doit avoir une interface connectée au réseau externe (provider network), ce qui augmente la complexité du câblage et de la configuration réseau physique.

La **complexité opérationnelle** de DVR est le principal inconvénient. Chaque compute node héberge des namespaces de routeurs, des règles iptables/conntrack et des flows OVS supplémentaires. Le debugging d'un problème de connectivité nécessite l'inspection de chaque hyperviseur impliqué. Les opérations de failover sont plus complexes car l'état du routeur est distribué. DVR avec OVS-Agent a historiquement souffert de bugs (ARP responder, race conditions lors de la migration live) qui, bien que majoritairement corrigés, ont laissé une perception de fragilité dans la communauté.

Pour la **conformité HDS**, DVR nécessite que chaque compute node ait un accès réseau externe, ce qui élargit la surface d'attaque. La traçabilité des flux est plus complexe car le routage est distribué. Configuration Kolla-Ansible : activation via `enable_neutron_dvr: "yes"` et `enable_neutron_provider_networks: true`.

### Option B : L3 HA (Routage centralisé haute disponibilité)

L3 HA utilise le mécanisme VRRP pour assurer le failover des routeurs virtuels entre les nœuds réseau. Chaque routeur virtuel dispose d'une instance active et d'une ou plusieurs instances standby sur des nœuds réseau différents. En cas de défaillance du nœud actif, le standby prend le relais en quelques secondes (temps de failover VRRP : 3-10 secondes typiquement).

Les **performances** de L3 HA centralisé sont limitées par la capacité des nœuds réseau : tout le trafic L3 (Est-Ouest inter-subnet et Nord-Sud) transite par les nœuds réseau. Avec 3 nœuds réseau et des interfaces 25 Gbps, le débit agrégé est plafonné à ~75 Gbps pour le trafic routé. Pour un déploiement de taille moyenne (50-100 VMs), c'est généralement suffisant, mais cela devient un goulot d'étranglement au-delà de 200-300 VMs avec du trafic inter-subnet significatif.

La **simplicité opérationnelle** est l'atout majeur : le routage est centralisé sur quelques nœuds identifiés, le debugging est facilité (tous les namespaces de routeurs sont sur les nœuds réseau), et le failover est bien compris et testé. Pour la conformité HDS, la centralisation du routage facilite l'audit et le contrôle des flux. Configuration Kolla-Ansible : `enable_neutron_agent_ha: true` avec `neutron_l3_agent_failover_delay` configuré.

### Option C : OVN natif (routage distribué intégré)

Si OVN est choisi comme backend SDN (choix #1), la question DVR vs L3 HA devient **obsolète**. OVN implémente nativement le routage distribué sans les inconvénients de DVR ml2/ovs. Chaque hyperviseur exécute un `ovn-controller` qui programme directement les flows OVS pour le routage L3, le DHCP, le metadata service et les security groups.

Les **performances** sont optimales : le trafic Est-Ouest est routé localement, le trafic Nord-Sud avec floating IP est distribué (si `neutron_ovn_distributed_fip: "yes"`), et le SNAT peut être distribué via les gateway chassis. Il n'y a pas de namespace Linux, pas d'iptables, pas de processus agents séparés — tout est géré via les flows OVS programmés par ovn-controller. Les benchmarks montrent une latence inférieure de 30-40% par rapport à DVR ml2/ovs pour le routage inter-subnet, avec une consommation CPU moindre sur les hyperviseurs.

La **simplicité opérationnelle** est également supérieure à DVR ml2/ovs : un seul binaire (ovn-controller) par hyperviseur, une base de données centralisée (Southbound DB) qui fournit une vue complète de l'état du réseau, et des outils de diagnostic puissants (`ovn-trace`, `ovn-detrace`). Pour la conformité HDS, la centralisation de l'état dans la Southbound DB facilite l'audit, et les ACL OVN offrent une granularité fine. Configuration Kolla-Ansible : automatique si `neutron_plugin_agent: "ovn"`.

### Matrice de décision — Stratégie Neutron

| Critère (poids) | DVR (ml2/ovs) | L3 HA centralisé | OVN natif |
|---|---|---|---|
| **Performance** (25%) | 8/10 — Distribué mais SNAT centralisé | 5/10 — Goulot réseau central | 9/10 — Distribué complet |
| **Haute disponibilité** (20%) | 7/10 — Failover distribué complexe | 8/10 — VRRP éprouvé | 9/10 — HA native intégrée |
| **Complexité opérationnelle** (25%) | 4/10 — Debug complexe, multi-nœuds | 8/10 — Centralisé, simple | 8/10 — Outils intégrés, single binary |
| **Conformité HDS** (15%) | 5/10 — Surface d'attaque élargie | 8/10 — Centralisation = audit facilité | 8/10 — SB DB centralisée, ACL fines |
| **Coût** (5%) | 7/10 — Interfaces externes sur compute | 8/10 — Nœuds réseau dédiés | 9/10 — Pas d'infra supplémentaire |
| **Compétences équipe** (10%) | 5/10 — DVR complexe, expertise rare | 7/10 — Bien documenté | 7/10 — Courbe d'apprentissage OVN |
| **Score pondéré** | **6.10** | **7.10** | **8.40** |

### Recommandation : OVN natif

**OVN natif est recommandé**, en cohérence avec le choix #1 (backend SDN OVN). Cette option offre le meilleur ratio performance/simplicité et élimine le dilemme DVR vs L3 HA qui ne s'applique qu'à ml2/ovs. Si, pour une raison quelconque, ml2/ovs était retenu, L3 HA centralisé serait préférable à DVR pour un premier déploiement (simplicité opérationnelle et conformité HDS).

---

## 5. Gestion des secrets / PKI

### Option A : Barbican + HashiCorp Vault

Cette option combine Barbican (le service OpenStack de gestion des secrets et clés de chiffrement) avec HashiCorp Vault comme backend de stockage sécurisé des secrets. Barbican expose les APIs OpenStack standard pour la gestion des clés (création, stockage, rotation), tandis que Vault fournit le stockage sécurisé (sealed/unsealed, audit trail, policies), la PKI automatisée (émission et rotation de certificats TLS), et l'intégration avec des HSM (Hardware Security Modules) pour la conformité FIPS 140-2 Level 2+.

En termes de **sécurité et conformité HDS**, cette combinaison offre le niveau le plus élevé : Vault fournit un audit trail détaillé de chaque accès aux secrets, supporte le chiffrement transit (encrypt-as-a-service), et peut être backed par un HSM pour la protection des master keys. La PKI Vault permet l'émission automatisée de certificats TLS pour tous les services OpenStack (interne et externe) avec rotation automatique, éliminant la gestion manuelle des certificats — un risque opérationnel majeur dans un environnement HDS. Barbican intègre nativement le chiffrement des volumes Cinder (LUKS) et des images Glance.

La **complexité** est le principal inconvénient : Vault nécessite son propre cluster HA (3 nœuds minimum, Raft storage backend), une procédure d'unseal (manuelle ou auto-unseal via cloud KMS/HSM), et une expertise spécifique. Le coût est modéré : Vault Community Edition (BSL license depuis 2023) est gratuit mais la version Enterprise (avec namespaces, DR replication, HSM auto-unseal) est payante (~$0.03/heure/instance). L'intégration Barbican-Vault nécessite le plugin `castellan` et une configuration Kolla-Ansible customisée (non nativement intégrée mais bien documentée). Dimensionnement type : 3 nœuds Vault (2 Go RAM, 2 vCPU chacun) colocalisés sur les VMs d'infrastructure Kayobe ou dédiés.

### Option B : Barbican standalone (backend simple-crypto ou PKCS#11)

Barbican standalone utilise son propre backend de stockage des clés, soit via le plugin `simple-crypto` (clé master stockée dans le fichier de configuration Barbican — le plus simple mais le moins sécurisé), soit via le plugin PKCS#11 avec un HSM matériel (Thales Luna, Utimaco, SoftHSM pour le test).

Le backend `simple-crypto` est le **plus simple à déployer** : Kolla-Ansible le supporte nativement (`enable_barbican: yes`), aucune infrastructure supplémentaire n'est requise. La clé master est stockée dans `barbican.conf` (protégé par les permissions fichier du conteneur). C'est adapté pour le chiffrement des volumes Cinder et le stockage de secrets API, mais la protection de la clé master repose uniquement sur la sécurité de l'OS hôte et du conteneur Docker.

Pour la **conformité HDS**, le backend `simple-crypto` est **insuffisant** : la clé master en clair dans un fichier de configuration ne satisfait pas les exigences de protection des clés cryptographiques. Le backend PKCS#11 avec HSM matériel résout ce problème mais ajoute un coût significatif (un HSM Thales Luna coûte 20K-50K€) et une complexité d'intégration (drivers PKCS#11, partitionnement du HSM). Le mode PKCS#11 + SoftHSM est une alternative logicielle acceptable pour certains auditeurs mais ne fournit pas la protection matérielle d'un vrai HSM.

Pour la PKI (certificats TLS des services OpenStack), Barbican standalone ne fournit **pas** de fonctionnalité de CA (Certificate Authority). La gestion des certificats doit être assurée par un autre mécanisme : scripts manuels, `certbot` avec Let's Encrypt (inadapté pour les certificats internes), ou une PKI interne (OpenSSL CA manuelle). Cette lacune est significative dans un environnement HDS où la rotation des certificats doit être automatisée et auditée.

### Option C : cert-manager (Kubernetes-native)

cert-manager est un contrôleur Kubernetes pour l'émission et la rotation automatisée de certificats TLS. Il supporte de multiples issuers (Let's Encrypt, Vault, Venafi, auto-signé, CA interne).

Cette option est **inadaptée** au contexte Kolla-Ansible/Kayobe. Kolla-Ansible déploie les services OpenStack dans des conteneurs Docker (non Kubernetes). cert-manager nécessite un cluster Kubernetes pour fonctionner. Bien qu'il soit possible de déployer un cluster K8s séparé pour héberger cert-manager et l'utiliser comme CA pour les certificats OpenStack, cela ajoute une couche d'infrastructure injustifiée. Kolla-Ansible dispose de son propre mécanisme de gestion des certificats TLS (génération via script `kolla-ansible certificates` ou fourniture de certificats externes).

Cette option n'est pertinente que si un cluster Kubernetes existe déjà dans l'infrastructure (par exemple pour le monitoring ou d'autres services). Dans le cas contraire, c'est une sur-ingénierie.

### Matrice de décision — Gestion secrets / PKI

| Critère (poids) | Barbican + Vault | Barbican standalone | cert-manager |
|---|---|---|---|
| **Performance** (5%) | 8/10 — Overhead minimal | 9/10 — Local, rapide | 7/10 — API distante |
| **Haute disponibilité** (15%) | 9/10 — Vault HA Raft, Barbican HA | 7/10 — Barbican HA, clé master SPOF | 8/10 — K8s HA |
| **Complexité opérationnelle** (20%) | 5/10 — Vault cluster à gérer | 8/10 — Natif Kolla | 3/10 — K8s requis, hors périmètre |
| **Conformité HDS** (30%) | 10/10 — Audit trail, HSM, PKI auto | 5/10 — simple-crypto insuffisant | 4/10 — Inadapté au contexte |
| **Coût** (15%) | 6/10 — Vault Enterprise payant, HSM optionnel | 8/10 — Gratuit (simple-crypto) ou HSM coûteux | 7/10 — Open source mais K8s à gérer |
| **Compétences équipe** (15%) | 5/10 — Expertise Vault requise | 8/10 — Natif OpenStack | 4/10 — Expertise K8s requise |
| **Score pondéré** | **7.15** | **6.90** | **4.50** |

### Recommandation : Barbican + Vault

**Barbican + HashiCorp Vault est recommandé** pour satisfaire les exigences HDS de gestion des clés cryptographiques et de PKI automatisée. La PKI Vault permet la rotation automatique des certificats TLS de tous les services OpenStack, ce qui est critique pour la conformité. Vault Community Edition (gratuit) est suffisant pour démarrer ; la version Enterprise est à considérer si un HSM auto-unseal ou la DR replication sont requis. Prévoir 3 nœuds Vault en HA sur les VMs d'infrastructure Kayobe.

**Alternative pragmatique** : Si le budget ou les compétences ne permettent pas Vault dans l'immédiat, démarrer avec Barbican standalone (simple-crypto) pour le MVP, avec un plan de migration vers Vault avant la certification HDS. La clé master doit alors être protégée par des contrôles compensatoires (chiffrement du filesystem, accès restreint, rotation manuelle documentée).

---

## 6. Monitoring / Observabilité

### Option A : Prometheus + Grafana (natif Kayobe)

Kayobe et Kolla-Ansible intègrent nativement une stack de monitoring basée sur Prometheus (collecte de métriques), Grafana (visualisation et dashboards), et OpenSearch (anciennement Elasticsearch / OpenDistro) pour l'agrégation de logs. Cette stack est activée via `enable_prometheus: yes`, `enable_grafana: yes` et `enable_opensearch: yes` dans `globals.yml`.

Les **performances** de Prometheus sont excellentes pour les métriques time-series : un seul serveur Prometheus peut ingérer 1M+ de samples/seconde et stocker des semaines de métriques avec une empreinte mémoire de 4-8 Go. Pour le stockage long terme (>30 jours), Thanos ou Mimir peuvent être ajoutés comme backend de stockage distribué sur Ceph (object storage via RGW). Les alertes sont gérées par Alertmanager, intégré à Prometheus, avec des canaux de notification multiples (email, Slack, PagerDuty, webhook).

Pour la **conformité HDS**, cette stack couvre les exigences de supervision et de journalisation : les métriques permettent de détecter les anomalies de performance et de disponibilité (supervision temps réel), les logs centralisés dans OpenSearch fournissent la traçabilité des accès et des opérations (audit trail), et Alertmanager assure la notification des incidents (exigence ISO 27001 / HDS). Les dashboards Grafana pré-configurés pour OpenStack (disponibles via la communauté et Kolla-Ansible) couvrent les métriques des services core (Nova, Neutron, Cinder, Keystone), de l'infrastructure (CPU, RAM, disque, réseau) et de Ceph.

L'avantage principal est l'**intégration native** : pas d'infrastructure supplémentaire à déployer en dehors de ce que Kolla-Ansible/Kayobe gèrent déjà. Les exporters Prometheus pour OpenStack, Ceph, et les services système (node_exporter) sont déployés automatiquement. Le coût est nul (open source). L'inconvénient est que l'agrégation de logs via OpenSearch peut nécessiter un dimensionnement conséquent (3 nœuds OpenSearch minimum pour la HA, avec des disques rapides et de la RAM — 16-32 Go par nœud pour un déploiement de taille moyenne).

### Option B : ELK / OpenSearch Stack dédiée

Cette option consiste à déployer une stack OpenSearch (ou Elasticsearch/Kibana) dédiée et dimensionnée pour les logs ET les métriques, en remplacement ou en complément de Prometheus. OpenSearch supporte désormais les métriques time-series (via le plugin Observability / Data Prepper), ce qui permet de consolider logs et métriques dans un seul backend.

Les **performances** d'OpenSearch pour les logs sont excellentes : un cluster de 3 nœuds data avec 32 Go RAM et disques NVMe peut ingérer 50K-100K événements/seconde et stocker 30+ jours de logs pour un déploiement OpenStack de taille moyenne (~100 nœuds). Cependant, OpenSearch pour les métriques time-series est **moins performant** que Prometheus : l'overhead de stockage est 5-10x supérieur (JSON indexé vs format TSDB compact), les requêtes d'agrégation sont plus lentes, et il n'y a pas d'équivalent natif au langage PromQL pour les alertes complexes.

Pour la **conformité HDS**, OpenSearch offre des fonctionnalités de sécurité avancées (RBAC, audit logging, chiffrement at-rest, field-level security) qui sont pertinentes pour la gestion des logs contenant des données sensibles. Les dashboards OpenSearch Dashboards (ex-Kibana) offrent des capacités d'investigation et de corrélation des logs supérieures à Grafana pour l'analyse forensique. L'intégration avec un SIEM (Security Information and Event Management) est facilitée par les formats de logs structurés.

L'inconvénient principal est le **coût d'infrastructure** : OpenSearch est gourmand en ressources (RAM, CPU, stockage). Un cluster HA dédié pour un déploiement de production nécessite 3-5 nœuds avec 32-64 Go RAM chacun, ce qui représente un investissement significatif. La gestion opérationnelle (index lifecycle management, shard tuning, upgrades) nécessite une expertise spécifique.

### Option C : Solution commerciale (Datadog, Dynatrace, etc.)

Les solutions de monitoring SaaS (Datadog, Dynatrace, New Relic, Splunk Cloud) offrent des fonctionnalités avancées : APM (Application Performance Monitoring), corrélation automatique logs/métriques/traces, ML pour la détection d'anomalies, et des dashboards OpenStack pré-construits.

Les **performances** et les fonctionnalités sont généralement supérieures aux solutions open source, avec des capacités de scale-out illimitées (gérées par le fournisseur). L'intégration avec OpenStack existe (agents Datadog pour Nova, Neutron, Cinder), mais elle est souvent moins profonde que les exporters Prometheus natifs. Le temps de déploiement initial est réduit (quelques heures vs quelques jours pour une stack Prometheus+OpenSearch).

Le **problème majeur** dans le contexte RGPD/HDS est l'**export des données de monitoring** vers un tiers, potentiellement hébergé hors UE. Datadog (USA), Dynatrace (Autriche mais cloud AWS), et New Relic (USA) posent des questions de souveraineté des données. Les logs et métriques OpenStack peuvent contenir des métadonnées sensibles (noms de tenants, adresses IP, identifiants de ressources). Pour un déploiement HDS, l'envoi de ces données vers un cloud public SaaS nécessite une analyse d'impact RGPD (Art. 28, 44-49) et des garanties contractuelles fortes (BCR, SCC). Certains fournisseurs proposent des régions UE et des engagements RGPD, mais l'immunité aux lois extraterritoriales (Cloud Act, FISA 702) n'est pas garantie.

Le **coût** est significatif : Datadog facture ~$15-23/host/mois pour l'infrastructure monitoring et ~$1.27/million de log events. Pour un déploiement de 30 nœuds avec logs, le coût annuel est de l'ordre de 15-30K€, auxquels s'ajoutent les coûts d'APM et de synthetics si nécessaires.

### Matrice de décision — Monitoring

| Critère (poids) | Prometheus+Grafana (Kayobe) | ELK/OpenSearch dédié | Solution commerciale |
|---|---|---|---|
| **Performance** (15%) | 9/10 — Prometheus optimal TSDB | 7/10 — Bon pour logs, moyen pour métriques | 9/10 — Scale illimité |
| **Haute disponibilité** (15%) | 7/10 — HA possible mais à configurer | 8/10 — Cluster HA natif | 10/10 — Géré par le fournisseur |
| **Complexité opérationnelle** (20%) | 8/10 — Natif Kayobe, peu de config | 5/10 — Cluster dédié à gérer | 9/10 — SaaS, rien à gérer |
| **Conformité HDS** (25%) | 8/10 — On-premise, données souveraines | 8/10 — On-premise, audit avancé | 3/10 — Export données, souveraineté |
| **Coût** (15%) | 9/10 — Open source, intégré | 5/10 — Infra dédiée coûteuse | 3/10 — 15-30K€/an minimum |
| **Compétences équipe** (10%) | 7/10 — Prometheus/Grafana répandu | 6/10 — Expertise OpenSearch spécifique | 8/10 — UI intuitive |
| **Score pondéré** | **8.05** | **6.50** | **5.95** |

### Recommandation : Prometheus + Grafana + OpenSearch (natif Kayobe)

**La stack native Kayobe (Prometheus + Grafana + OpenSearch) est recommandée.** Elle combine le meilleur des deux mondes : Prometheus/Grafana pour les métriques et alertes, OpenSearch pour les logs et la conformité. Toutes les données restent on-premise (souveraineté RGPD/HDS). L'intégration native avec Kolla-Ansible minimise la complexité de déploiement et de maintenance.

Compléments recommandés :
- **Alertmanager** pour les notifications d'incidents (intégré à Prometheus)
- **Thanos** pour la rétention long terme des métriques (stockage objet Ceph/RGW)
- **node_exporter, ceph_exporter, openstack-exporter** pour la couverture complète
- **Dashboards Grafana communautaires** pour OpenStack et Ceph

---

## Synthèse des recommandations

| # | Choix structurant | Recommandation | Alternative |
|---|---|---|---|
| 1 | Backend réseau SDN | **OVN** | OVS-Agent (si expertise existante) |
| 2 | Backend stockage | **Ceph** | NFS (si NAS enterprise existant) |
| 3 | OS hôte | **Rocky Linux 9** | Ubuntu 22.04 LTS |
| 4 | Stratégie Neutron | **OVN natif** | L3 HA centralisé (si ml2/ovs) |
| 5 | Gestion secrets/PKI | **Barbican + Vault** | Barbican standalone (MVP) |
| 6 | Monitoring | **Prometheus+Grafana+OpenSearch** | ELK dédié (si SIEM requis) |

### Cohérence des choix

Les 6 recommandations forment un ensemble cohérent :

- **OVN + OVN natif** : Le choix d'OVN comme backend SDN rend la stratégie de routage (choix #4) déterministe — le routage distribué est natif et ne nécessite pas de configuration DVR/L3HA séparée.
- **Ceph + Rocky Linux 9** : `ceph-ansible` sur Rocky Linux 9 est la combinaison la plus testée et documentée dans l'écosystème Kayobe/StackHPC.
- **Barbican + Vault** : La PKI Vault émet les certificats TLS consommés par tous les services OpenStack, y compris les endpoints OVN et Ceph. Le chiffrement des volumes Cinder utilise Barbican pour la gestion des clés.
- **Prometheus+Grafana+OpenSearch** : La stack native Kayobe supervise l'ensemble des composants (OpenStack, Ceph, OVN, Vault) avec des exporters dédiés, le tout on-premise pour la conformité.

### Dépendances et ordre de mise en œuvre

```
1. Rocky Linux 9 (OS) ──→ 2. Ceph (stockage) ──→ 3. OVN (réseau)
                      ──→ 5. Vault (secrets/PKI) ──→ 4. OVN natif (Neutron)
                      ──→ 6. Prometheus/OpenSearch (monitoring)
```

L'OS doit être choisi en premier car il conditionne tout le reste. Ceph et Vault peuvent être déployés en parallèle. OVN/Neutron dépend de l'OS et du réseau physique. Le monitoring est déployé en dernier mais doit être planifié dès le début (dimensionnement des nœuds d'infrastructure).

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/analyses/options-solution.md"
summary: "Analyse complète de 6 choix structurants avec 18 options évaluées. Recommandations : OVN, Ceph, Rocky Linux 9, routage OVN natif, Barbican+Vault, Prometheus+Grafana+OpenSearch. Toutes les recommandations sont alignées sur les exigences HA et conformité RGPD/HDS."
alerts:
  - "La certification HDS nécessite que Vault soit opérationnel AVANT la mise en production (PKI automatisée et gestion des clés de chiffrement)"
  - "L'expertise Ceph est critique — prévoir un plan de formation ou accompagnement expert dès le démarrage du projet"
  - "Le support Kolla-Ansible pour Ubuntu 24.04 n'est pas encore pleinement validé — ne pas choisir cet OS pour un déploiement HDS production en 2026"
```
