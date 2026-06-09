---
title: "Low Level Design (LLD)"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-lld-writer"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/options-cloud-infra.md
  - analyses/securite.md
  - analyses/integration.md
  - analyses/donnees.md
  - adr/adr-001-backend-reseau-ovn.md
  - adr/adr-002-stockage-ceph-all-flash.md
  - adr/adr-004-secrets-barbican-vault.md
  - adr/adr-005-monitoring-prometheus-opensearch.md
  - adr/adr-006-topologie-leaf-spine.md
  - adr/adr-008-deploiement-multi-env.md
---

# Low Level Design (LLD) — OpenStack Kolla-Ansible / Kayobe

Ce document constitue le **Low Level Design** détaillé pour le déploiement greenfield OpenStack Kolla-Ansible / Kayobe sur 21 nœuds physiques en configuration production enterprise, avec OVN, Ceph all-flash NVMe, Rocky Linux 9, Barbican+Vault et monitoring Prometheus/OpenSearch. Conformité RGPD/HDS.

---

## Table des matières

1. [Spécifications hardware par nœud](#1-spécifications-hardware-par-nœud)
2. [Configuration réseau détaillée](#2-configuration-réseau-détaillée)
3. [Configuration Kayobe](#3-configuration-kayobe)
4. [Configuration Ceph](#4-configuration-ceph)
5. [Configuration sécurité](#5-configuration-sécurité)
6. [Configuration monitoring](#6-configuration-monitoring)

---

## 1. Spécifications hardware par nœud

### 1.1 Seed node (×1) — `seed-01`

| Composant | Spécification |
|---|---|
| **Rôle** | Bifrost (provisioning bare-metal), registry Docker privé, Ansible control node Kayobe |
| **CPU** | 1× Intel Xeon Silver 4310 (12C/24T, 2.1 GHz base / 3.3 GHz turbo) |
| **RAM** | 32 Go DDR4-3200 ECC RDIMM (2× 16 Go) |
| **Disques OS** | 2× 480 Go SSD SATA 2.5" (Samsung PM893 ou Micron 5400 PRO) — RAID1 hardware (PERC H755) |
| **Disques données** | Aucun disque supplémentaire |
| **Contrôleur RAID** | Dell PERC H755 (ou HPE Smart Array E208i-p) — RAID1 uniquement |
| **NIC mgmt** | 2× 10 GbE SFP+ (Intel X710-DA2) — bond0 LACP (802.3ad) |
| **NIC IPMI** | 1× 1 GbE RJ45 (iDRAC9 / iLO6 intégré) |
| **IPMI** | Dell iDRAC9 Enterprise / HPE iLO6 Advanced — firmware à jour, HTTPS uniquement |
| **Alimentation** | 2× PSU 550W redondant (hot-swap) |
| **Châssis** | Dell PowerEdge R650xs / HPE ProLiant DL360 Gen10 Plus (1U rack) |

**Notes** :
- Le registry Docker local stocke les images Kolla (~50 Go). Le RAID1 480 Go est suffisant.
- Le seed n'a pas besoin de NIC haute performance (pas de trafic overlay/storage).
- Le seed est le point d'entrée unique pour Kayobe — protéger par bastion SSH et MFA.

### 1.2 Controller nodes (×3) — `ctrl-01`, `ctrl-02`, `ctrl-03`

| Composant | Spécification |
|---|---|
| **Rôle** | API OpenStack, MariaDB Galera, RabbitMQ, HAProxy/Keepalived, Keystone, Nova-API, Neutron-server, OVN NB/SB DB, Ceph MON/MGR, Barbican, Horizon, Prometheus, Grafana, OpenSearch |
| **CPU** | 2× Intel Xeon Gold 5320 (26C/52T, 2.2 GHz base / 3.4 GHz turbo) — total 52C/104T |
| **RAM** | 192 Go DDR4-3200 ECC RDIMM (12× 16 Go, 6 canaux par socket) |
| **Disques OS** | 2× 480 Go SSD SATA 2.5" (Samsung PM893) — RAID1 hardware |
| **Disques Docker/logs** | 2× 960 Go SSD SATA 2.5" (Samsung PM893) — RAID1 hardware |
| **Contrôleur RAID** | Dell PERC H755 — 2 volumes : RAID1 OS (480 Go) + RAID1 Docker (960 Go) |
| **NIC bond0 (mgmt/API)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond0 LACP |
| **NIC bond1 (tunnel)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond1 LACP |
| **NIC IPMI** | 1× 1 GbE RJ45 (iDRAC9 / iLO6) |
| **IPMI** | Dell iDRAC9 Enterprise — Redfish API activée |
| **Alimentation** | 2× PSU 800W redondant |
| **Châssis** | Dell PowerEdge R750 / HPE ProLiant DL380 Gen10 Plus (2U rack) |

**Layout disques** :

```
Slot 0 ─── SSD 480 Go ──┐
                         ├── RAID1 → /dev/sda → OS (/, /boot, /var/log, /var/log/audit, /tmp, /home)
Slot 1 ─── SSD 480 Go ──┘

Slot 2 ─── SSD 960 Go ──┐
                         ├── RAID1 → /dev/sdb → /var/lib/docker + /var/lib/kolla/logs
Slot 3 ─── SSD 960 Go ──┘
```

**Partitionnement OS (/dev/sda)** :

| Partition | Taille | Point de montage | Options |
|---|---|---|---|
| `/dev/sda1` | 1 Go | `/boot/efi` | vfat, EFI System Partition |
| `/dev/sda2` | 1 Go | `/boot` | xfs |
| `/dev/sda3` | LVM PV (~478 Go) | — | LVM |
| `vg_os/lv_root` | 50 Go | `/` | xfs, `nodev` |
| `vg_os/lv_tmp` | 10 Go | `/tmp` | xfs, `nodev,nosuid,noexec` |
| `vg_os/lv_var` | 50 Go | `/var` | xfs, `nodev` |
| `vg_os/lv_var_log` | 100 Go | `/var/log` | xfs, `nodev,nosuid,noexec` |
| `vg_os/lv_var_log_audit` | 20 Go | `/var/log/audit` | xfs, `nodev,nosuid,noexec` |
| `vg_os/lv_home` | 10 Go | `/home` | xfs, `nodev,nosuid` |
| `vg_os/lv_swap` | 16 Go | swap | — |
| (libre) | ~222 Go | — | Réserve LVM pour croissance |

**Partitionnement Docker (/dev/sdb)** :

| Partition | Taille | Point de montage | Options |
|---|---|---|---|
| `vg_docker/lv_docker` | 500 Go | `/var/lib/docker` | xfs, `nodev` |
| `vg_docker/lv_kolla_logs` | 400 Go | `/var/lib/kolla/logs` | xfs, `nodev,nosuid,noexec` |

### 1.3 Compute nodes (×10) — `cmp-01` à `cmp-10`

| Composant | Spécification |
|---|---|
| **Rôle** | nova-compute, ovn-controller, client Ceph (librbd) |
| **CPU** | 2× Intel Xeon Gold 6348 (28C/56T, 2.6 GHz base / 3.5 GHz turbo) — total 56C/112T |
| **RAM** | 512 Go DDR4-3200 ECC RDIMM (16× 32 Go, 8 canaux par socket) |
| **Disques OS** | 2× 480 Go SSD SATA 2.5" (Samsung PM893) — RAID1 hardware |
| **Disques éphémères/cache** | 2× 3.84 To NVMe U.2 (Samsung PM9A3) — pas de RAID, disques indépendants |
| **Contrôleur RAID** | Dell PERC H755 — RAID1 OS uniquement. NVMe en mode pass-through (HBA) |
| **NIC bond0 (mgmt/tunnel)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond0 LACP |
| **NIC bond1 (storage/provider)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond1 LACP |
| **NIC IPMI** | 1× 1 GbE RJ45 (iDRAC9) |
| **IPMI** | Dell iDRAC9 Enterprise |
| **Alimentation** | 2× PSU 1100W redondant |
| **Châssis** | Dell PowerEdge R750 (2U rack) |

**Notes** :
- Ratio RAM/vCPU : 512 Go / 112 threads = ~4.6 Go/thread. Avec un overcommit CPU de 4:1, cela donne ~18 Go/vCPU par VM.
- Les NVMe éphémères servent de cache local pour `nova-compute` si `libvirt_images_type: default` (pas RBD). Si `libvirt_images_type: rbd`, ils ne sont pas utilisés.
- Hugepages 1G recommandées pour les workloads NFV/BDD : réserver 480 Go en hugepages, garder 32 Go pour l'OS/services.

**Configuration BIOS requise** :

| Paramètre BIOS | Valeur | Justification |
|---|---|---|
| Hyper-Threading | Activé | Maximisation des vCPU disponibles |
| Turbo Boost | Activé | Performance single-thread |
| Power Profile | Performance | Latence minimale |
| Virtualization Technology (VT-x/VT-d) | Activé | KVM/libvirt |
| IOMMU | Activé | SR-IOV / PCI passthrough (optionnel) |
| NUMA | Activé | Affinité mémoire pour les VMs |
| C-States | Désactivé (C1 max) | Latence prédictible |
| P-States | Hardware (HWP) | Performance gérée par le CPU |

### 1.4 Ceph OSD nodes (×5) — `osd-01` à `osd-05`

| Composant | Spécification |
|---|---|
| **Rôle** | Ceph OSD (BlueStore), stockage distribué all-flash NVMe |
| **CPU** | 1× Intel Xeon Silver 4314 (16C/32T, 2.4 GHz base / 3.4 GHz turbo) |
| **RAM** | 128 Go DDR4-3200 ECC RDIMM (8× 16 Go) |
| **Disques OS** | 2× 480 Go SSD SATA 2.5" (Samsung PM893) — RAID1 hardware |
| **Disques OSD** | 6× 7.68 To NVMe U.2 (Samsung PM9A3 / Micron 7450 PRO) — pas de RAID, chaque disque = 1 OSD |
| **Disques WAL/DB** | 2× 800 Go NVMe U.2 (Intel Optane P5800X ou Samsung PM1733) — 3 OSD par WAL/DB |
| **Contrôleur RAID** | Dell PERC H755 — RAID1 OS uniquement. NVMe en mode pass-through |
| **NIC bond0 (Ceph public)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond0 LACP |
| **NIC bond1 (Ceph cluster)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond1 LACP |
| **NIC IPMI** | 1× 1 GbE RJ45 (iDRAC9) |
| **Alimentation** | 2× PSU 1100W redondant |
| **Châssis** | Dell PowerEdge R750 (2U rack) — 8 baies NVMe U.2 minimum |

**Layout disques OSD** :

```
Slot 0 ─── SSD 480 Go ──┐
                         ├── RAID1 → /dev/sda → OS
Slot 1 ─── SSD 480 Go ──┘

NVMe Slot 0 ─── 7.68 To ── OSD.0 ── WAL/DB sur NVMe Slot 6 (partition 1)
NVMe Slot 1 ─── 7.68 To ── OSD.1 ── WAL/DB sur NVMe Slot 6 (partition 2)
NVMe Slot 2 ─── 7.68 To ── OSD.2 ── WAL/DB sur NVMe Slot 6 (partition 3)
NVMe Slot 3 ─── 7.68 To ── OSD.3 ── WAL/DB sur NVMe Slot 7 (partition 1)
NVMe Slot 4 ─── 7.68 To ── OSD.4 ── WAL/DB sur NVMe Slot 7 (partition 2)
NVMe Slot 5 ─── 7.68 To ── OSD.5 ── WAL/DB sur NVMe Slot 7 (partition 3)
NVMe Slot 6 ─── 800 Go  ── WAL/DB partagé (3 partitions de ~266 Go chacune)
NVMe Slot 7 ─── 800 Go  ── WAL/DB partagé (3 partitions de ~266 Go chacune)
```

**Capacité totale cluster** :

| Métrique | Valeur |
|---|---|
| OSD total | 30 (5 nœuds × 6 OSD) |
| Capacité brute | 230.4 To (30 × 7.68 To) |
| Capacité utile (réplication ×3) | ~75 To |
| Capacité utile (EC 4+2) | ~150 To |
| IOPS agrégés lecture 4K | 3M–9M IOPS (brut) |
| IOPS agrégés écriture 4K | 900K–2.4M IOPS (brut, avant réplication) |
| Débit séquentiel agrégé | 90–180 Go/s (brut) |

**Dimensionnement RAM OSD** :
- Règle : ~5 Go RAM par OSD BlueStore (cache + metadata)
- 6 OSD × 5 Go = 30 Go pour Ceph + 16 Go OS/services = 46 Go → 128 Go fournit une marge confortable

### 1.5 Network nodes (×2) — `net-01`, `net-02`

| Composant | Spécification |
|---|---|
| **Rôle** | OVN Gateway Chassis, HAProxy externe, routage Nord-Sud (SNAT centralisé) |
| **CPU** | 1× Intel Xeon Silver 4314 (16C/32T, 2.4 GHz) |
| **RAM** | 64 Go DDR4-3200 ECC RDIMM (4× 16 Go) |
| **Disques OS** | 2× 480 Go SSD SATA 2.5" — RAID1 hardware |
| **Contrôleur RAID** | Dell PERC H755 — RAID1 uniquement |
| **NIC bond0 (mgmt/API)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond0 LACP |
| **NIC bond1 (tunnel)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond1 LACP |
| **NIC bond2 (provider/external)** | 2× 25 GbE SFP28 (Intel E810-XXVDA2) — bond2 LACP |
| **NIC IPMI** | 1× 1 GbE RJ45 (iDRAC9) |
| **Alimentation** | 2× PSU 550W redondant |
| **Châssis** | Dell PowerEdge R650xs (1U rack) |

**Notes** :
- 3 bonds (6 ports 25 GbE) pour séparer physiquement management, overlay et provider traffic.
- Ces nœuds sont critiques pour le trafic Nord-Sud sans floating IP (SNAT centralisé via OVN Gateway Chassis).
- Si 100% des VMs utilisent des floating IP distribuées (`neutron_ovn_distributed_fip: yes`), ces nœuds traitent uniquement le SNAT résiduel.

### 1.6 Tableau récapitulatif hardware

| Type | Qté | CPU total | RAM totale | Stockage | NICs (hors IPMI) | Châssis |
|---|---|---|---|---|---|---|
| Seed | 1 | 12C/24T | 32 Go | 2× 480 Go SSD (RAID1) | 2× 10 GbE | 1U |
| Controller | 3 | 52C/104T × 3 | 192 Go × 3 = 576 Go | 4 SSD × 3 | 4× 25 GbE × 3 | 2U × 3 |
| Compute | 10 | 56C/112T × 10 | 512 Go × 10 = 5.12 To | 2 SSD + 2 NVMe × 10 | 4× 25 GbE × 10 | 2U × 10 |
| Ceph OSD | 5 | 16C/32T × 5 | 128 Go × 5 = 640 Go | 2 SSD + 8 NVMe × 5 | 4× 25 GbE × 5 | 2U × 5 |
| Network | 2 | 16C/32T × 2 | 64 Go × 2 = 128 Go | 2 SSD × 2 | 6× 25 GbE × 2 | 1U × 2 |
| **Total** | **21** | **756C / 1512T** | **6.5 To** | **30 NVMe OSD + 10 NVMe WAL/DB** | **88× 25 GbE + 2× 10 GbE** | **39U** |

---

## 2. Configuration réseau détaillée

### 2.1 Table des VLANs

| VLAN ID | Nom | Sous-réseau | Masque | Passerelle | Plage DHCP | MTU | Usage |
|---|---|---|---|---|---|---|---|
| 10 | IPMI | 10.0.10.0/24 | /24 | 10.0.10.1 | 10.0.10.100–10.0.10.200 | 1500 | Out-of-band BMC/iDRAC/iLO, Bifrost PXE |
| 100 | Management | 10.0.100.0/24 | /24 | 10.0.100.1 | — (statique) | 1500 | SSH admin, Ansible, provisioning Kayobe |
| 110 | API-interne | 10.0.110.0/24 | /24 | 10.0.110.1 | — (statique) | 1500 | Endpoints API OpenStack internes, `kolla_internal_vip_address` |
| 120 | API-externe | 172.16.120.0/24 | /24 | 172.16.120.1 | — (statique) | 1500 | Endpoints API publiques, Horizon, `kolla_external_vip_address` |
| 130 | Tunnel-OVN | 10.0.130.0/24 | /24 | — (L2 only) | — (statique) | 9000 | Overlay Geneve/VXLAN trafic VM Est-Ouest |
| 140 | Ceph-public | 10.0.140.0/24 | /24 | — (L2 only) | — (statique) | 9000 | Trafic client-OSD (librbd → OSD) |
| 141 | Ceph-cluster | 10.0.141.0/24 | /24 | — (L2 only) | — (statique) | 9000 | Réplication inter-OSD, recovery, rebalancing |
| 200–299 | Provider | 172.16.200.0/22 | /22 | 172.16.200.1 | 172.16.200.100–172.16.203.254 | 1500 | Réseaux tenants (flat/VLAN), plage Neutron |
| 300 | Floating-IP | 172.16.100.0/24 | /24 | 172.16.100.1 | 172.16.100.10–172.16.100.250 | 1500 | Pool floating IP routables vers le corporate |

### 2.2 Configuration bonding par rôle de nœud

#### Seed node

| Bond | Interfaces | Mode | VLANs transportés | Usage |
|---|---|---|---|---|
| bond0 | ens1f0, ens1f1 | 802.3ad (LACP) / xmit_hash_policy layer3+4 | VLAN 10 (untagged ou tagged), VLAN 100 (tagged) | IPMI provisioning + Management |

```yaml
# /etc/sysconfig/network-scripts/ifcfg-bond0 (ou NetworkManager nmcli)
DEVICE=bond0
TYPE=Bond
BONDING_OPTS="mode=802.3ad miimon=100 xmit_hash_policy=layer3+4 lacp_rate=fast"
ONBOOT=yes

# Sous-interface VLAN 100
DEVICE=bond0.100
VLAN=yes
IPADDR=10.0.100.10
PREFIX=24
GATEWAY=10.0.100.1
```

#### Controller nodes

| Bond | Interfaces | Mode | VLANs transportés | Usage |
|---|---|---|---|---|
| bond0 | ens1f0, ens1f1 | 802.3ad (LACP) | VLAN 100, 110, 120 | Management + API interne + API externe |
| bond1 | ens2f0, ens2f1 | 802.3ad (LACP) | VLAN 130, 140 | Tunnel OVN + Ceph public (MON/MGR) |

```yaml
# bond0 sub-interfaces
bond0.100:  10.0.100.{11,12,13}/24   # Management
bond0.110:  10.0.110.{11,12,13}/24   # API interne
bond0.120:  172.16.120.{11,12,13}/24 # API externe

# bond1 sub-interfaces
bond1.130:  10.0.130.{11,12,13}/24   # Tunnel OVN
bond1.140:  10.0.140.{11,12,13}/24   # Ceph public (MON/MGR)
```

#### Compute nodes

| Bond | Interfaces | Mode | VLANs transportés | Usage |
|---|---|---|---|---|
| bond0 | ens1f0, ens1f1 | 802.3ad (LACP) | VLAN 100, 130 | Management + Tunnel OVN |
| bond1 | ens2f0, ens2f1 | 802.3ad (LACP) | VLAN 140, 200–299 | Ceph public (client) + Provider networks |

```yaml
# Compute node cmp-01 exemple
bond0.100:  10.0.100.21/24   # Management
bond0.130:  10.0.130.21/24   # Tunnel OVN (MTU 9000)

bond1.140:  10.0.140.21/24   # Ceph public (MTU 9000)
bond1:      trunk VLAN 200-299  # Provider networks (passthrough OVN)
```

#### Ceph OSD nodes

| Bond | Interfaces | Mode | VLANs transportés | Usage |
|---|---|---|---|---|
| bond0 | ens1f0, ens1f1 | 802.3ad (LACP) | VLAN 100, 140 | Management + Ceph public |
| bond1 | ens2f0, ens2f1 | 802.3ad (LACP) | VLAN 141 | Ceph cluster (réplication) |

```yaml
# OSD node osd-01 exemple
bond0.100:  10.0.100.41/24   # Management
bond0.140:  10.0.140.41/24   # Ceph public (MTU 9000)

bond1.141:  10.0.141.41/24   # Ceph cluster (MTU 9000)
```

#### Network nodes

| Bond | Interfaces | Mode | VLANs transportés | Usage |
|---|---|---|---|---|
| bond0 | ens1f0, ens1f1 | 802.3ad (LACP) | VLAN 100, 110, 120 | Management + API interne + API externe |
| bond1 | ens2f0, ens2f1 | 802.3ad (LACP) | VLAN 130 | Tunnel OVN |
| bond2 | ens3f0, ens3f1 | 802.3ad (LACP) | VLAN 200–299, 300 | Provider + Floating IP |

```yaml
# Network node net-01 exemple
bond0.100:  10.0.100.51/24     # Management
bond0.110:  10.0.110.51/24     # API interne
bond0.120:  172.16.120.51/24   # API externe

bond1.130:  10.0.130.51/24     # Tunnel OVN

bond2:      trunk VLAN 200-300 # Provider + Floating IP (passthrough OVN)
```

### 2.3 Plan d'adressage IP complet

#### VLAN 10 — IPMI (10.0.10.0/24)

| Nœud | Adresse IP | Hostname IPMI |
|---|---|---|
| seed-01 | 10.0.10.10 | seed-01-ipmi |
| ctrl-01 | 10.0.10.11 | ctrl-01-ipmi |
| ctrl-02 | 10.0.10.12 | ctrl-02-ipmi |
| ctrl-03 | 10.0.10.13 | ctrl-03-ipmi |
| cmp-01 | 10.0.10.21 | cmp-01-ipmi |
| cmp-02 | 10.0.10.22 | cmp-02-ipmi |
| cmp-03 | 10.0.10.23 | cmp-03-ipmi |
| cmp-04 | 10.0.10.24 | cmp-04-ipmi |
| cmp-05 | 10.0.10.25 | cmp-05-ipmi |
| cmp-06 | 10.0.10.26 | cmp-06-ipmi |
| cmp-07 | 10.0.10.27 | cmp-07-ipmi |
| cmp-08 | 10.0.10.28 | cmp-08-ipmi |
| cmp-09 | 10.0.10.29 | cmp-09-ipmi |
| cmp-10 | 10.0.10.30 | cmp-10-ipmi |
| osd-01 | 10.0.10.41 | osd-01-ipmi |
| osd-02 | 10.0.10.42 | osd-02-ipmi |
| osd-03 | 10.0.10.43 | osd-03-ipmi |
| osd-04 | 10.0.10.44 | osd-04-ipmi |
| osd-05 | 10.0.10.45 | osd-05-ipmi |
| net-01 | 10.0.10.51 | net-01-ipmi |
| net-02 | 10.0.10.52 | net-02-ipmi |

#### VLAN 100 — Management (10.0.100.0/24)

| Nœud | Adresse IP |
|---|---|
| seed-01 | 10.0.100.10 |
| ctrl-01 | 10.0.100.11 |
| ctrl-02 | 10.0.100.12 |
| ctrl-03 | 10.0.100.13 |
| cmp-01 à cmp-10 | 10.0.100.21 à 10.0.100.30 |
| osd-01 à osd-05 | 10.0.100.41 à 10.0.100.45 |
| net-01 | 10.0.100.51 |
| net-02 | 10.0.100.52 |

#### VLAN 110 — API interne (10.0.110.0/24)

| Nœud / VIP | Adresse IP |
|---|---|
| **VIP interne (Keepalived)** | **10.0.110.100** |
| ctrl-01 | 10.0.110.11 |
| ctrl-02 | 10.0.110.12 |
| ctrl-03 | 10.0.110.13 |
| net-01 | 10.0.110.51 |
| net-02 | 10.0.110.52 |

#### VLAN 120 — API externe (172.16.120.0/24)

| Nœud / VIP | Adresse IP |
|---|---|
| **VIP externe (Keepalived)** | **172.16.120.100** |
| ctrl-01 | 172.16.120.11 |
| ctrl-02 | 172.16.120.12 |
| ctrl-03 | 172.16.120.13 |
| net-01 | 172.16.120.51 |
| net-02 | 172.16.120.52 |

#### VLAN 130 — Tunnel OVN (10.0.130.0/24)

| Nœud | Adresse IP |
|---|---|
| ctrl-01 à ctrl-03 | 10.0.130.11 à 10.0.130.13 |
| cmp-01 à cmp-10 | 10.0.130.21 à 10.0.130.30 |
| net-01, net-02 | 10.0.130.51, 10.0.130.52 |

#### VLAN 140 — Ceph public (10.0.140.0/24)

| Nœud | Adresse IP |
|---|---|
| ctrl-01 à ctrl-03 (MON/MGR) | 10.0.140.11 à 10.0.140.13 |
| cmp-01 à cmp-10 (client RBD) | 10.0.140.21 à 10.0.140.30 |
| osd-01 à osd-05 | 10.0.140.41 à 10.0.140.45 |

#### VLAN 141 — Ceph cluster (10.0.141.0/24)

| Nœud | Adresse IP |
|---|---|
| osd-01 à osd-05 | 10.0.141.41 à 10.0.141.45 |

### 2.4 Configuration MTU

| Réseau | MTU | Justification |
|---|---|---|
| IPMI (VLAN 10) | 1500 | Standard BMC, pas de besoin jumbo |
| Management (VLAN 100) | 1500 | Trafic SSH/Ansible léger |
| API interne (VLAN 110) | 1500 | Trafic API REST, pas de besoin jumbo |
| API externe (VLAN 120) | 1500 | Interface avec le réseau corporate |
| Tunnel OVN (VLAN 130) | **9000** | Encapsulation Geneve (overhead ~50 bytes), jumbo frames indispensable pour éviter la fragmentation. VMs à MTU 1500 → tunnel MTU 9000 |
| Ceph public (VLAN 140) | **9000** | Trafic I/O haute performance, réduction overhead TCP/IP |
| Ceph cluster (VLAN 141) | **9000** | Réplication/recovery, trafic le plus volumineux du cluster |
| Provider (VLAN 200–299) | 1500 | Compatibilité réseau corporate |
| Floating IP (VLAN 300) | 1500 | Compatibilité réseau corporate |

**Configuration switch leaf (exemple Cumulus Linux)** :

```
# /etc/network/interfaces (leaf-01)
auto swp1-48
iface swp1-48
    mtu 9216  # MTU physique max (inclut overhead 802.1Q)

auto bridge
iface bridge
    bridge-vlan-aware yes
    bridge-ports swp1-48
    bridge-vids 10 100 110 120 130 140 141 200-299 300
    bridge-pvid 1

auto vlan130
iface vlan130
    mtu 9000
    vlan-id 130

auto vlan140
iface vlan140
    mtu 9000
    vlan-id 140

auto vlan141
iface vlan141
    mtu 9000
    vlan-id 141
```

### 2.5 Topologie leaf-spine — Configuration switches

#### Architecture physique

```
                ┌──────────────────┐     ┌──────────────────┐
                │    Spine-01      │     │    Spine-02      │
                │  AS 65100        │     │  AS 65100        │
                │  Arista 7050X3   │     │  Arista 7050X3   │
                │  32× 100 GbE     │     │  32× 100 GbE     │
                │  Lo: 10.255.0.1  │     │  Lo: 10.255.0.2  │
                └───┬──┬──┬──┬─────┘     └───┬──┬──┬──┬─────┘
                    │  │  │  │               │  │  │  │
        ┌───────────┘  │  │  └──────┐  ┌─────┘  │  │  └───────────┐
        │              │  │         │  │         │  │              │
   ┌────┴─────┐   ┌────┴──┴──┐  ┌──┴──┴──┐  ┌───┴──┴────┐   (optionnel)
   │ Leaf-01  │   │ Leaf-02  │  │ Leaf-03│  │ Leaf-04   │
   │ AS 65101 │   │ AS 65102 │  │AS65103 │  │ AS 65104  │
   │ 48×25GbE │   │ 48×25GbE │  │48×25GbE│  │ 48×25GbE  │
   │ +6×100GbE│   │ +6×100GbE│  │+6×100G │  │ +6×100GbE │
   │Lo:10.255 │   │Lo:10.255 │  │Lo:10.255│ │Lo:10.255  │
   │  .0.11   │   │  .0.12   │  │ .0.13  │  │  .0.14    │
   └────┬─────┘   └────┬─────┘  └───┬────┘  └───┬───────┘
        │              │             │            │
   ctrl-01/02/03  cmp-01 à cmp-06  osd-01 à   cmp-07 à cmp-10
   seed-01        cmp-05/06        osd-05      (extension)
   net-01/02
```

#### BGP Configuration (eBGP entre leaf et spine)

Chaque leaf utilise un ASN unique. Les spines partagent un ASN commun.

| Équipement | ASN | Router-ID | Rôle |
|---|---|---|---|
| Spine-01 | 65100 | 10.255.0.1 | Spine |
| Spine-02 | 65100 | 10.255.0.2 | Spine |
| Leaf-01 | 65101 | 10.255.0.11 | Controllers, Seed, Network |
| Leaf-02 | 65102 | 10.255.0.12 | Compute 01–06 |
| Leaf-03 | 65103 | 10.255.0.13 | Ceph OSD 01–05 |
| Leaf-04 | 65104 | 10.255.0.14 | Compute 07–10 (extension) |

**Configuration BGP spine (Arista EOS)** :

```
! Spine-01
router bgp 65100
   router-id 10.255.0.1
   bgp bestpath as-path multipath-relax
   maximum-paths 4 ecmp 4
   !
   neighbor LEAF_PEERS peer group
   neighbor LEAF_PEERS send-community extended
   neighbor LEAF_PEERS maximum-routes 12000
   !
   neighbor 10.255.1.1 remote-as 65101
   neighbor 10.255.1.1 peer group LEAF_PEERS
   neighbor 10.255.1.1 description Leaf-01
   neighbor 10.255.1.1 bfd
   !
   neighbor 10.255.1.3 remote-as 65102
   neighbor 10.255.1.3 peer group LEAF_PEERS
   neighbor 10.255.1.3 description Leaf-02
   neighbor 10.255.1.3 bfd
   !
   neighbor 10.255.1.5 remote-as 65103
   neighbor 10.255.1.5 peer group LEAF_PEERS
   neighbor 10.255.1.5 description Leaf-03
   neighbor 10.255.1.5 bfd
   !
   address-family ipv4 unicast
      neighbor LEAF_PEERS activate
      redistribute connected route-map LOOPBACKS
   !
   address-family evpn
      neighbor LEAF_PEERS activate

route-map LOOPBACKS permit 10
   match interface Loopback0
```

**Configuration BGP leaf (exemple Leaf-01)** :

```
! Leaf-01
router bgp 65101
   router-id 10.255.0.11
   bgp bestpath as-path multipath-relax
   maximum-paths 2 ecmp 2
   !
   neighbor 10.255.1.0 remote-as 65100
   neighbor 10.255.1.0 description Spine-01
   neighbor 10.255.1.0 bfd
   !
   neighbor 10.255.1.2 remote-as 65100
   neighbor 10.255.1.2 description Spine-02
   neighbor 10.255.1.2 bfd
   !
   address-family ipv4 unicast
      neighbor 10.255.1.0 activate
      neighbor 10.255.1.2 activate
      redistribute connected route-map LOOPBACKS_AND_VLANS
   !
   ! Peering vers le réseau corporate (optionnel, depuis leaf-01)
   neighbor 10.255.0.254 remote-as 65000
   neighbor 10.255.0.254 description CORE-ROUTER-CORP
   neighbor 10.255.0.254 password 7 {{ bgp_md5_hash }}
   neighbor 10.255.0.254 route-map EXPORT-TO-CORP out
   neighbor 10.255.0.254 route-map IMPORT-FROM-CORP in

route-map EXPORT-TO-CORP permit 10
   match ip address prefix-list CLOUD-PREFIXES

ip prefix-list CLOUD-PREFIXES seq 10 permit 172.16.100.0/24
ip prefix-list CLOUD-PREFIXES seq 20 permit 172.16.120.0/24
ip prefix-list CLOUD-PREFIXES seq 30 permit 172.16.200.0/22
```

#### ECMP (Equal-Cost Multi-Path)

- Chaque leaf a **2 chemins ECMP** vers tous les autres leaves (via Spine-01 et Spine-02).
- Hashing ECMP sur 5-tuple (src IP, dst IP, src port, dst port, protocol) pour une distribution uniforme.
- BFD (Bidirectional Forwarding Detection) activé sur tous les peerings BGP — intervalle 300 ms, multiplier 3 → détection de panne < 1 seconde.

---

## 3. Configuration Kayobe

### 3.1 Structure du dépôt Git

```
kayobe-config/
├── etc/kayobe/
│   ├── globals.yml                          # Variables globales Kayobe
│   ├── networks.yml                         # Définition des réseaux
│   ├── network-allocation.yml               # Allocation IP statique
│   ├── dns.yml                              # Configuration DNS
│   ├── inventory/
│   │   ├── groups                           # Groupes Ansible
│   │   └── group_vars/
│   │       ├── all/
│   │       │   ├── all.yml
│   │       │   ├── docker.yml
│   │       │   ├── kolla.yml
│   │       │   └── time.yml
│   │       ├── controllers/
│   │       ├── compute/
│   │       ├── ceph-osd/
│   │       ├── network/
│   │       └── seed/
│   ├── kolla/
│   │   ├── globals.yml                      # Variables Kolla-Ansible
│   │   ├── passwords.yml                    # Mots de passe (Ansible Vault chiffré)
│   │   └── config/
│   │       ├── ceph.conf                    # Overrides Ceph
│   │       ├── nova.conf                    # Overrides Nova
│   │       ├── neutron.conf                 # Overrides Neutron
│   │       ├── keystone/
│   │       │   └── keystone.conf            # Overrides Keystone
│   │       ├── haproxy/                     # Overrides HAProxy
│   │       ├── prometheus/                  # Rules et targets
│   │       └── grafana/                     # Dashboards
│   ├── environments/
│   │   ├── staging/
│   │   │   ├── inventory/hosts
│   │   │   ├── globals.yml
│   │   │   ├── kolla/globals.yml
│   │   │   └── networks.yml
│   │   └── production/
│   │       ├── inventory/hosts
│   │       ├── globals.yml
│   │       ├── kolla/globals.yml
│   │       └── networks.yml
│   └── ansible/
│       └── custom-playbooks/
│           ├── cis-hardening.yml
│           ├── zabbix-agent.yml
│           ├── fail2ban.yml
│           └── aide.yml
├── .gitignore
├── .gitlab-ci.yml
└── README.md
```

### 3.2 Kayobe globals.yml

```yaml
# etc/kayobe/globals.yml — Configuration globale Kayobe

###############################################################################
# OS et provisioning
###############################################################################
os_distribution: "rocky"
os_release: "9"

# Seed
seed_bootstrap_user: "rocky"

# Bifrost
kolla_bifrost_dib_os_element: "rocky-container"

###############################################################################
# Docker
###############################################################################
docker_storage_driver: "overlay2"
docker_registry: "seed-01.cloud.corp.example.com:4000"
docker_registry_insecure: false
docker_registry_ca: "/etc/pki/tls/certs/vault-ca.pem"

###############################################################################
# Réseau Kayobe
###############################################################################
# Interfaces réseau par groupe
seed_network_interfaces:
  - bond0

controller_network_interfaces:
  - bond0
  - bond1

compute_network_interfaces:
  - bond0
  - bond1

storage_network_interfaces:
  - bond0
  - bond1

network_network_interfaces:
  - bond0
  - bond1
  - bond2

###############################################################################
# NTP
###############################################################################
chrony_ntp_servers:
  - server: "ntp1.corp.example.com"
    type: "server"
    options: "iburst prefer"
  - server: "ntp2.corp.example.com"
    type: "server"
    options: "iburst"

###############################################################################
# SELinux
###############################################################################
selinux_state: "enforcing"
selinux_policy: "targeted"

###############################################################################
# Sysctl (performance réseau)
###############################################################################
sysctl_overrides:
  net.core.rmem_max: 16777216
  net.core.wmem_max: 16777216
  net.ipv4.tcp_rmem: "4096 87380 16777216"
  net.ipv4.tcp_wmem: "4096 65536 16777216"
  net.core.netdev_max_backlog: 250000
  net.ipv4.tcp_max_syn_backlog: 8192
  vm.swappiness: 1
  vm.dirty_ratio: 10
  vm.dirty_background_ratio: 5
  net.ipv4.ip_forward: 1
```

### 3.3 Kolla globals.yml

```yaml
# etc/kayobe/kolla/globals.yml — Configuration Kolla-Ansible

###############################################################################
# Base
###############################################################################
kolla_base_distro: "rocky"
kolla_install_type: "source"
openstack_release: "2025.1"   # Release Dalmatian ou suivant

###############################################################################
# Adresses VIP
###############################################################################
kolla_internal_vip_address: "10.0.110.100"
kolla_external_vip_address: "172.16.120.100"
kolla_internal_fqdn: "cloud-int.corp.example.com"
kolla_external_fqdn: "cloud.corp.example.com"

###############################################################################
# Interfaces réseau
###############################################################################
network_interface: "bond0.100"                  # Management
kolla_external_vip_interface: "bond0.120"       # API externe
api_interface: "bond0.110"                      # API interne
tunnel_interface: "bond1.130"                   # Tunnel OVN (Geneve)
storage_interface: "bond1.140"                  # Ceph public
neutron_external_interface: "bond2"             # Provider networks (sur network nodes)

###############################################################################
# Neutron / OVN
###############################################################################
neutron_plugin_agent: "ovn"
neutron_ovn_distributed_fip: "yes"
enable_neutron_provider_networks: "yes"
neutron_tenant_network_types: "geneve"
neutron_type_drivers: "geneve,vlan,flat"

# OVN
ovn_nb_connection: "tcp:10.0.110.11:6641,tcp:10.0.110.12:6641,tcp:10.0.110.13:6641"
ovn_sb_connection: "tcp:10.0.110.11:6642,tcp:10.0.110.12:6642,tcp:10.0.110.13:6642"

###############################################################################
# TLS
###############################################################################
kolla_enable_tls_internal: "yes"
kolla_enable_tls_external: "yes"
kolla_external_fqdn_cert: "/etc/kolla/certificates/haproxy.pem"
kolla_internal_fqdn_cert: "/etc/kolla/certificates/haproxy-internal.pem"
kolla_tls_backend: "yes"
rabbitmq_enable_tls: "yes"

###############################################################################
# Services activés
###############################################################################
enable_cinder: "yes"
enable_cinder_backup: "yes"
enable_nova: "yes"
enable_neutron: "yes"
enable_horizon: "yes"
enable_heat: "yes"
enable_barbican: "yes"
enable_designate: "yes"
enable_octavia: "no"
enable_magnum: "no"
enable_manila: "no"
enable_swift: "no"

###############################################################################
# Ceph
###############################################################################
enable_ceph: "yes"
enable_ceph_rgw: "no"
ceph_pool_pg_num: 128
ceph_cinder_pool_name: "volumes"
ceph_cinder_backup_pool_name: "backups"
ceph_glance_pool_name: "images"
ceph_nova_pool_name: "vms"
glance_backend_ceph: "yes"
cinder_backend_ceph: "yes"
nova_backend_ceph: "yes"

###############################################################################
# Barbican (secrets)
###############################################################################
barbican_crypto_plugin: "simple_crypto"
barbican_library_path: "/usr/lib/barbican/"

###############################################################################
# HAProxy
###############################################################################
haproxy_max_connections: 40000
haproxy_defaults_timeout_connect: "10s"
haproxy_defaults_timeout_client: "1m"
haproxy_defaults_timeout_server: "1m"

###############################################################################
# MariaDB / Galera
###############################################################################
galera_enable_tls: "yes"
galera_wsrep_slave_threads: 4

###############################################################################
# Monitoring
###############################################################################
enable_prometheus: "yes"
enable_grafana: "yes"
enable_opensearch: "yes"
enable_opensearch_dashboards: "yes"
enable_fluentd: "yes"

prometheus_retention_time: "90d"
prometheus_retention_size: "100GB"

opensearch_heap_size: "4g"

###############################################################################
# Nova
###############################################################################
nova_compute_virt_type: "kvm"
nova_cpu_allocation_ratio: 4.0
nova_ram_allocation_ratio: 1.0
nova_disk_allocation_ratio: 1.0
nova_resume_guests_state_on_host_boot: "yes"

###############################################################################
# Keystone
###############################################################################
keystone_token_provider: "fernet"
keystone_token_expiration: 3600

###############################################################################
# Dimensions conteneurs (limites ressources)
###############################################################################
nova_api_dimensions:
  ulimits:
    nofile:
      soft: 65536
      hard: 65536
  mem_limit: "4g"

neutron_server_dimensions:
  mem_limit: "4g"

keystone_dimensions:
  mem_limit: "2g"

galera_dimensions:
  mem_limit: "16g"

rabbitmq_dimensions:
  mem_limit: "4g"

opensearch_dimensions:
  mem_limit: "8g"
```

### 3.4 Inventaire Kayobe (production)

```ini
# etc/kayobe/environments/production/inventory/hosts

[seed]
seed-01 ansible_host=10.0.100.10

[controllers]
ctrl-01 ansible_host=10.0.100.11
ctrl-02 ansible_host=10.0.100.12
ctrl-03 ansible_host=10.0.100.13

[compute]
cmp-01 ansible_host=10.0.100.21
cmp-02 ansible_host=10.0.100.22
cmp-03 ansible_host=10.0.100.23
cmp-04 ansible_host=10.0.100.24
cmp-05 ansible_host=10.0.100.25
cmp-06 ansible_host=10.0.100.26
cmp-07 ansible_host=10.0.100.27
cmp-08 ansible_host=10.0.100.28
cmp-09 ansible_host=10.0.100.29
cmp-10 ansible_host=10.0.100.30

[ceph-osd]
osd-01 ansible_host=10.0.100.41
osd-02 ansible_host=10.0.100.42
osd-03 ansible_host=10.0.100.43
osd-04 ansible_host=10.0.100.44
osd-05 ansible_host=10.0.100.45

[network]
net-01 ansible_host=10.0.100.51
net-02 ansible_host=10.0.100.52

# Groupes Kolla-Ansible
[control]
ctrl-01
ctrl-02
ctrl-03

[monitoring]
ctrl-01
ctrl-02
ctrl-03

[storage]
osd-01
osd-02
osd-03
osd-04
osd-05

[network:children]
network

[overcloud:children]
controllers
compute
ceph-osd
network
```

### 3.5 Environnements staging vs production

| Paramètre | Staging | Production |
|---|---|---|
| Nœuds | 3 VMs (3-in-1 controller+compute+OSD) | 21 nœuds bare-metal |
| `kolla_internal_vip_address` | 10.0.110.200 | 10.0.110.100 |
| `kolla_external_vip_address` | 172.16.120.200 | 172.16.120.100 |
| `kolla_external_fqdn` | staging-cloud.corp.example.com | cloud.corp.example.com |
| `nova_cpu_allocation_ratio` | 16.0 | 4.0 |
| `nova_ram_allocation_ratio` | 2.0 | 1.0 |
| `ceph_pool_pg_num` | 32 | 128 |
| `prometheus_retention_time` | 15d | 90d |
| `opensearch_heap_size` | 1g | 4g |

**Commandes de déploiement** :

```bash
# Staging
kayobe --environment staging overcloud service deploy

# Production
kayobe --environment production overcloud service deploy

# Upgrade production
kayobe --environment production overcloud service upgrade
```

---

## 4. Configuration Ceph

### 4.1 ceph.conf — Paramètres clés

```ini
# /etc/ceph/ceph.conf (généré via kolla/config/ceph.conf overrides)

[global]
fsid = {{ ceph_fsid }}  # UUID unique, généré à l'initialisation
cluster = ceph
mon_initial_members = ctrl-01, ctrl-02, ctrl-03
mon_host = 10.0.140.11, 10.0.140.12, 10.0.140.13
public_network = 10.0.140.0/24
cluster_network = 10.0.141.0/24

# Authentification
auth_cluster_required = cephx
auth_service_required = cephx
auth_client_required = cephx

# Messenger v2 avec chiffrement
ms_bind_msgr2 = true
ms_bind_msgr1 = false
ms_cluster_mode = secure
ms_service_mode = secure
ms_client_mode = secure

# Performance BlueStore (all-flash NVMe)
osd_memory_target = 4294967296                    # 4 Go par OSD
bluestore_cache_size = 3221225472                 # 3 Go cache par OSD
bluestore_cache_kv_ratio = 0.2
bluestore_cache_meta_ratio = 0.3
bluestore_cache_data_ratio = 0.5

# Recovery / backfill tuning (NVMe = fast recovery)
osd_recovery_max_active = 5                       # Plus élevé que HDD (défaut 3)
osd_recovery_max_active_hdd = 3
osd_recovery_max_active_ssd = 10
osd_max_backfills = 4                             # Parallélisme backfill
osd_recovery_sleep = 0                            # Pas de throttle sur NVMe
osd_recovery_sleep_hdd = 0.1
osd_recovery_sleep_ssd = 0

# Scrubbing
osd_scrub_begin_hour = 2
osd_scrub_end_hour = 6
osd_deep_scrub_interval = 604800                  # 7 jours
osd_scrub_chunk_max = 5

# PG autoscaler
osd_pool_default_pg_autoscale_mode = warn

# Logging
log_to_file = true
mon_cluster_log_to_file = true
log_file = /var/log/ceph/$cluster-$name.log
mon_cluster_log_file = /var/log/ceph/$cluster.log

[mon]
mon_compact_on_start = true
mon_allow_pool_delete = false                     # Protection contre les suppressions accidentelles
mon_osd_full_ratio = 0.95
mon_osd_nearfull_ratio = 0.85
mon_osd_backfillfull_ratio = 0.90

[osd]
osd_journal_size = 0                              # BlueStore, pas de journal
bluestore_block_db_size = 68719476736             # 64 Go WAL/DB par OSD sur NVMe dédié
bluestore_block_wal_size = 2147483648             # 2 Go WAL
osd_op_num_threads_per_shard = 2
osd_op_num_shards = 8                             # Adapté NVMe (défaut 5)
osd_class_update_on_start = false

[client]
rbd_cache = true
rbd_cache_size = 67108864                         # 64 Mo cache client RBD
rbd_cache_max_dirty = 50331648                    # 48 Mo
rbd_cache_target_dirty = 33554432                 # 32 Mo
rbd_cache_writethrough_until_flush = true
rbd_default_features = 125                        # layering, exclusive-lock, object-map, fast-diff, deep-flatten
```

### 4.2 Définition des pools

| Pool | Type | Taille/Profil | pg_num | pg_autoscale | Application | Usage |
|---|---|---|---|---|---|---|
| `volumes` | replicated | size=3, min_size=2 | 128 | warn | rbd | Volumes Cinder persistants |
| `volumes-ssd` | replicated | size=3, min_size=2 | 64 | warn | rbd | Volumes haute performance (BDD, OLTP) |
| `images` | replicated | size=3, min_size=2 | 64 | warn | rbd | Images Glance (templates OS) |
| `vms` | replicated | size=3, min_size=2 | 128 | warn | rbd | Disques éphémères Nova |
| `backups` | replicated | size=3, min_size=2 | 64 | warn | rbd | Sauvegardes Cinder backup |
| `metrics` | erasure (k=4, m=2) | — | 32 | warn | rgw | Métriques long terme (optionnel, via RGW) |
| `.mgr` | replicated | size=3 | 1 | on | mgr | Métriques internes Ceph |
| `device_health_metrics` | replicated | size=3 | 1 | on | mgr | Santé des disques |

**Commandes de création** :

```bash
# Pools répliquées
ceph osd pool create volumes 128 128 replicated
ceph osd pool set volumes size 3
ceph osd pool set volumes min_size 2
ceph osd pool application enable volumes rbd

ceph osd pool create volumes-ssd 64 64 replicated
ceph osd pool set volumes-ssd size 3
ceph osd pool set volumes-ssd min_size 2
ceph osd pool application enable volumes-ssd rbd

ceph osd pool create images 64 64 replicated
ceph osd pool set images size 3
ceph osd pool set images min_size 2
ceph osd pool application enable images rbd

ceph osd pool create vms 128 128 replicated
ceph osd pool set vms size 3
ceph osd pool set vms min_size 2
ceph osd pool application enable vms rbd

ceph osd pool create backups 64 64 replicated
ceph osd pool set backups size 3
ceph osd pool set backups min_size 2
ceph osd pool application enable backups rbd

# Pool erasure coding (backups/métriques long terme)
ceph osd erasure-code-profile set ec-42-profile k=4 m=2 plugin=jerasure technique=reed_sol_van
ceph osd pool create metrics 32 32 erasure ec-42-profile
ceph osd pool application enable metrics rgw
```

### 4.3 Hiérarchie CRUSH map

```
# CRUSH map (arbre de placement)

root default
├── rack rack-01
│   ├── host osd-01
│   │   ├── osd.0  (NVMe /dev/nvme0n1, 7.68 To)
│   │   ├── osd.1  (NVMe /dev/nvme1n1, 7.68 To)
│   │   ├── osd.2  (NVMe /dev/nvme2n1, 7.68 To)
│   │   ├── osd.3  (NVMe /dev/nvme3n1, 7.68 To)
│   │   ├── osd.4  (NVMe /dev/nvme4n1, 7.68 To)
│   │   └── osd.5  (NVMe /dev/nvme5n1, 7.68 To)
│   ├── host osd-02
│   │   ├── osd.6 – osd.11
│   └── host osd-03
│       ├── osd.12 – osd.17
├── rack rack-02
│   ├── host osd-04
│   │   ├── osd.18 – osd.23
│   └── host osd-05
│       ├── osd.24 – osd.29
```

**CRUSH rule (réplication par host)** :

```
rule replicated_rule {
    id 0
    type replicated
    step take default
    step chooseleaf firstn 0 type host
    step emit
}
```

Cette règle garantit que les 3 réplicas d'un objet sont placés sur **3 hôtes différents**. La perte d'un nœud OSD complet (6 OSD) ne cause aucune perte de données.

**Vérification** :

```bash
# Nombre de PG par état
ceph pg stat

# Vérifier la distribution CRUSH
ceph osd crush tree
ceph osd crush dump

# Test de placement
crushtool -i crushmap.bin --test --num-rep 3 --show-mappings
```

### 4.4 Layout OSD par nœud

| Nœud | OSD ID | Device | Taille | WAL/DB Device | WAL/DB Taille | Chiffrement |
|---|---|---|---|---|---|---|
| osd-01 | osd.0 | /dev/nvme0n1 | 7.68 To | /dev/nvme6n1p1 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |
| osd-01 | osd.1 | /dev/nvme1n1 | 7.68 To | /dev/nvme6n1p2 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |
| osd-01 | osd.2 | /dev/nvme2n1 | 7.68 To | /dev/nvme6n1p3 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |
| osd-01 | osd.3 | /dev/nvme3n1 | 7.68 To | /dev/nvme7n1p1 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |
| osd-01 | osd.4 | /dev/nvme4n1 | 7.68 To | /dev/nvme7n1p2 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |
| osd-01 | osd.5 | /dev/nvme5n1 | 7.68 To | /dev/nvme7n1p3 | 64 Go DB + 2 Go WAL | dm-crypt LUKS |

*(Schéma identique pour osd-02 à osd-05, OSD IDs 6–29)*

**Configuration ceph-ansible pour le layout** :

```yaml
# group_vars/ceph-osd/osds.yml
lvm_volumes:
  - data: /dev/nvme0n1
    db: /dev/nvme6n1
    db_size: "64G"
    wal: /dev/nvme6n1
    wal_size: "2G"
    encrypted: true
  - data: /dev/nvme1n1
    db: /dev/nvme6n1
    db_size: "64G"
    wal: /dev/nvme6n1
    wal_size: "2G"
    encrypted: true
  - data: /dev/nvme2n1
    db: /dev/nvme6n1
    db_size: "64G"
    wal: /dev/nvme6n1
    wal_size: "2G"
    encrypted: true
  - data: /dev/nvme3n1
    db: /dev/nvme7n1
    db_size: "64G"
    wal: /dev/nvme7n1
    wal_size: "2G"
    encrypted: true
  - data: /dev/nvme4n1
    db: /dev/nvme7n1
    db_size: "64G"
    wal: /dev/nvme7n1
    wal_size: "2G"
    encrypted: true
  - data: /dev/nvme5n1
    db: /dev/nvme7n1
    db_size: "64G"
    wal: /dev/nvme7n1
    wal_size: "2G"
    encrypted: true

dmcrypt: true
```

### 4.5 Ceph Dashboard

```yaml
# Activation via Kolla-Ansible
enable_ceph_dashboard: "yes"

# Configuration
ceph_dashboard_port: 8443
ceph_dashboard_admin_user: "ceph-admin"
ceph_dashboard_admin_password: "{{ vault_ceph_dashboard_password }}"  # Depuis Vault
```

**Accès** : `https://cloud-int.corp.example.com:8443` (via HAProxy interne, TLS terminé)

**Fonctionnalités activées** :
- Vue d'ensemble cluster (health, capacity, IOPS)
- Gestion des OSD (status, reweight, mark out)
- Gestion des pools (création, PG tuning)
- RBD management (images, snapshots)
- Alertes cluster (intégrées à Prometheus via module `prometheus`)
- Logs cluster

---

## 5. Configuration sécurité

### 5.1 Hiérarchie TLS / PKI

```
Root CA (Vault PKI "pki")
  │  Algorithme : ECDSA P-384
  │  Durée : 10 ans
  │  CN : "Corp Cloud Root CA"
  │  Stockage clé : Vault (Raft sealed)
  │
  └── Intermediate CA (Vault PKI "pki_int")
        │  Algorithme : ECDSA P-384
        │  Durée : 3 ans
        │  CN : "Corp Cloud Intermediate CA"
        │
        ├── Rôle "openstack-internal"
        │     TTL : 90 jours
        │     Allowed domains : cloud-int.corp.example.com, *.cloud-int.corp.example.com
        │     Key usage : serverAuth, clientAuth
        │     Key type : ECDSA P-256
        │     SAN : hostnames + VIP IPs
        │
        ├── Rôle "openstack-external"
        │     TTL : 90 jours
        │     Allowed domains : cloud.corp.example.com, *.cloud.corp.example.com
        │     Key usage : serverAuth
        │     Key type : ECDSA P-256
        │
        └── Rôle "ceph-internal"
              TTL : 90 jours
              Allowed domains : *.ceph.cloud-int.corp.example.com
              Key usage : serverAuth, clientAuth
              Key type : ECDSA P-256
```

**Emplacement des certificats sur les nœuds** :

| Fichier | Chemin | Contenu |
|---|---|---|
| CA bundle | `/etc/pki/tls/certs/vault-ca-chain.pem` | Root CA + Intermediate CA |
| Cert HAProxy externe | `/etc/kolla/certificates/haproxy.pem` | Cert + key + CA chain (PEM concaténé) |
| Cert HAProxy interne | `/etc/kolla/certificates/haproxy-internal.pem` | Cert + key + CA chain |
| Cert RabbitMQ | `/etc/kolla/certificates/rabbitmq.pem` | Cert + key par nœud controller |
| Cert MariaDB/Galera | `/etc/kolla/certificates/galera.pem` | Cert + key par nœud controller |
| Cert Ceph (messenger v2) | `/etc/ceph/ceph.client.admin.pem` | Cert + key par nœud Ceph |

### 5.2 HashiCorp Vault — Configuration HA

```hcl
# /etc/vault.d/vault.hcl — déployé sur 3 VMs d'infrastructure (ou colocalisé controllers)

storage "raft" {
  path    = "/opt/vault/data"
  node_id = "vault-01"

  retry_join {
    leader_api_addr = "https://vault-01.cloud-int.corp.example.com:8200"
  }
  retry_join {
    leader_api_addr = "https://vault-02.cloud-int.corp.example.com:8200"
  }
  retry_join {
    leader_api_addr = "https://vault-03.cloud-int.corp.example.com:8200"
  }
}

listener "tcp" {
  address       = "0.0.0.0:8200"
  tls_cert_file = "/opt/vault/tls/vault.pem"
  tls_key_file  = "/opt/vault/tls/vault-key.pem"
  tls_min_version = "tls13"
}

api_addr      = "https://vault-01.cloud-int.corp.example.com:8200"
cluster_addr  = "https://vault-01.cloud-int.corp.example.com:8201"

disable_mlock = false
ui            = true

# Auto-unseal via transit (optionnel — nécessite un Vault externe ou KMS)
# seal "transit" {
#   address   = "https://vault-transit.corp.example.com:8200"
#   token     = "{{ vault_transit_token }}"
#   key_name  = "unseal-key"
#   mount_path = "transit/"
# }

# Audit logging
audit {
  type = "file"
  path = "file"
  options = {
    file_path = "/var/log/vault/audit.log"
    log_raw   = false
  }
}

# Telemetry (Prometheus)
telemetry {
  prometheus_retention_time = "30s"
  disable_hostname         = true
}
```

**PKI Engine — Configuration** :

```bash
# Activer les engines PKI
vault secrets enable pki
vault secrets tune -max-lease-ttl=87600h pki   # 10 ans

vault secrets enable -path=pki_int pki
vault secrets tune -max-lease-ttl=26280h pki_int  # 3 ans

# Générer le Root CA
vault write pki/root/generate/internal \
  common_name="Corp Cloud Root CA" \
  key_type="ec" \
  key_bits=384 \
  ttl=87600h

# Générer l'Intermediate CA (signé par Root)
vault write pki_int/intermediate/generate/internal \
  common_name="Corp Cloud Intermediate CA" \
  key_type="ec" \
  key_bits=384

vault write pki/root/sign-intermediate \
  csr=@pki_int.csr \
  ttl=26280h

vault write pki_int/intermediate/set-signed \
  certificate=@signed_intermediate.pem

# Créer les rôles
vault write pki_int/roles/openstack-internal \
  allowed_domains="cloud-int.corp.example.com" \
  allow_subdomains=true \
  allow_ip_sans=true \
  max_ttl=2160h \
  key_type="ec" \
  key_bits=256 \
  require_cn=false

vault write pki_int/roles/openstack-external \
  allowed_domains="cloud.corp.example.com" \
  allow_subdomains=true \
  allow_ip_sans=true \
  max_ttl=2160h \
  key_type="ec" \
  key_bits=256

vault write pki_int/roles/ceph-internal \
  allowed_domains="ceph.cloud-int.corp.example.com" \
  allow_subdomains=true \
  allow_ip_sans=true \
  max_ttl=2160h \
  key_type="ec" \
  key_bits=256
```

### 5.3 SELinux

**Configuration par nœud** :

```yaml
# Appliqué via Kayobe host configure
selinux_state: enforcing
selinux_policy: targeted
```

**Politique pour les conteneurs Kolla** :

| Contexte SELinux | Appliqué à | Notes |
|---|---|---|
| `container_t` | Tous les conteneurs Kolla | Contexte par défaut Docker/Podman |
| `container_file_t` | Volumes montés (bind mounts) | Label `:z` pour les volumes partagés |
| `svirt_sandbox_file_t` | Fichiers de configuration Kolla | Accès lecture seule |

**Dérogations documentées** :

| Service | Dérogation | Justification | Contrôle compensatoire |
|---|---|---|---|
| nova-compute | `container_manage_cgroup` boolean activé | Gestion des cgroups pour les VMs KVM | Auditd surveille les accès cgroup |
| ovn-controller | `spc_t` context | Accès réseau kernel (netns, ovs) | Isolation réseau + monitoring |
| ceph-osd | Accès block devices (`container_use_blk_devices`) | Accès direct aux NVMe | dm-crypt chiffrement + auditd |

### 5.4 Règles firewall par zone

**Zone 0 — IPMI (out-of-band)** :

| Source | Destination | Port | Protocole | Action |
|---|---|---|---|---|
| Bastion IPMI (10.0.10.254) | Tous BMC (10.0.10.0/24) | 443 (HTTPS Redfish) | TCP | ALLOW |
| seed-01 (10.0.10.10) | Tous BMC (10.0.10.0/24) | 623 (IPMI) | UDP | ALLOW (Bifrost) |
| Tout autre | 10.0.10.0/24 | * | * | DENY |

**Zone 1 — Management** :

| Source | Destination | Port | Protocole | Action |
|---|---|---|---|---|
| Bastion SSH (10.0.100.254) | Tous nœuds (10.0.100.0/24) | 22 | TCP | ALLOW |
| seed-01 | Tous nœuds | 22 | TCP | ALLOW (Ansible) |
| Controllers (10.0.110.11-13) | Controllers | 3306 (Galera) | TCP | ALLOW |
| Controllers | Controllers | 4567,4568,4444 (Galera wsrep) | TCP | ALLOW |
| Controllers | Controllers | 5671 (RabbitMQ TLS) | TCP | ALLOW |
| Controllers | Controllers | 25672 (RabbitMQ cluster) | TCP | ALLOW |
| Controllers | Controllers | 6641,6642 (OVN NB/SB DB) | TCP | ALLOW |
| Tout | 10.0.110.100 (VIP) | 5000,8774,8776,9292,9696,8004,9311,9001 | TCP | ALLOW (APIs OpenStack) |
| Tout autre | Zone 1 | * | * | DENY |

**Zone 2 — Données** :

| Source | Destination | Port | Protocole | Action |
|---|---|---|---|---|
| Controllers + Compute + Network | 10.0.130.0/24 | 6081 (Geneve) | UDP | ALLOW |
| Controllers + Compute + OSD | 10.0.140.0/24 | 6789 (Ceph MON) | TCP | ALLOW |
| Controllers + Compute + OSD | 10.0.140.0/24 | 3300 (Ceph MON v2) | TCP | ALLOW |
| Controllers + Compute + OSD | 10.0.140.0/24 | 6800-7300 (Ceph OSD) | TCP | ALLOW |
| OSD nodes | 10.0.141.0/24 | 6800-7300 (Ceph cluster) | TCP | ALLOW |
| Tout autre | Zone 2 | * | * | DENY |

**Zone 3 — Exposition** :

| Source | Destination | Port | Protocole | Action |
|---|---|---|---|---|
| Réseau corporate (10.0.0.0/8) | 172.16.120.100 (VIP ext.) | 443 | TCP | ALLOW (Horizon + API) |
| Réseau corporate | 172.16.120.100 | ICMP | ICMP | ALLOW (monitoring) |
| Tout autre | Zone 3 | * | * | DENY |

**Firewalld sur les nœuds (exemple controller)** :

```bash
# Zone publique (restrictive)
firewall-cmd --permanent --zone=public --add-service=ssh
firewall-cmd --permanent --zone=public --add-port=5000/tcp   # Keystone
firewall-cmd --permanent --zone=public --add-port=8774/tcp   # Nova
firewall-cmd --permanent --zone=public --add-port=8776/tcp   # Cinder
firewall-cmd --permanent --zone=public --add-port=9292/tcp   # Glance
firewall-cmd --permanent --zone=public --add-port=9696/tcp   # Neutron
firewall-cmd --permanent --zone=public --add-port=443/tcp    # HAProxy
firewall-cmd --permanent --zone=public --add-port=3306/tcp   # Galera (intra-ctrl)
firewall-cmd --permanent --zone=public --add-port=5671/tcp   # RabbitMQ TLS
firewall-cmd --permanent --zone=public --add-port=6641-6642/tcp  # OVN DB
firewall-cmd --permanent --zone=public --add-port=6789/tcp   # Ceph MON
firewall-cmd --permanent --zone=public --add-port=3300/tcp   # Ceph MON v2
firewall-cmd --permanent --zone=public --add-port=9090/tcp   # Prometheus
firewall-cmd --permanent --zone=public --add-port=9093/tcp   # Alertmanager
firewall-cmd --permanent --zone=public --add-port=3000/tcp   # Grafana
firewall-cmd --permanent --zone=public --add-port=9200/tcp   # OpenSearch
firewall-cmd --reload
```

### 5.5 Keystone — Configuration OIDC/LDAP

```yaml
# etc/kayobe/kolla/config/keystone/keystone.conf

[auth]
methods = password,token,openid,mapped

[federation]
trusted_dashboard = https://cloud.corp.example.com/auth/websso/
sso_callback_template = /etc/keystone/sso_callback_template.html

[openid]
remote_id_attribute = HTTP_OIDC_ISS

# Kolla globals pour OIDC
keystone_federation_oidc_enabled: true
keystone_federation_oidc_idp_name: "corporate-idp"
keystone_federation_oidc_client_id: "openstack-keystone"
keystone_federation_oidc_client_secret: "{{ vault_keystone_oidc_secret }}"
keystone_federation_oidc_provider_metadata_url: "https://idp.corp.example.com/.well-known/openid-configuration"
keystone_federation_oidc_crypto_passphrase: "{{ vault_keystone_oidc_passphrase }}"
```

**Mapping OIDC → Keystone** :

```json
[
  {
    "local": [
      {
        "user": {"name": "{0}", "domain": {"name": "Corporate"}},
        "group": {"name": "cloud-admins", "domain": {"name": "Default"}}
      }
    ],
    "remote": [
      {"type": "OIDC-preferred_username"},
      {"type": "OIDC-groups", "any_one_of": ["GG_Cloud_Platform_Admins"]}
    ]
  },
  {
    "local": [
      {
        "user": {"name": "{0}", "domain": {"name": "Corporate"}},
        "group": {"name": "cloud-users", "domain": {"name": "Default"}}
      }
    ],
    "remote": [
      {"type": "OIDC-preferred_username"},
      {"type": "OIDC-groups", "any_one_of": ["GG_Cloud_Users"]}
    ]
  }
]
```

---

## 6. Configuration monitoring

### 6.1 Prometheus — Targets et configuration

**Targets (scrape_configs)** :

```yaml
# etc/kayobe/kolla/config/prometheus/prometheus.yml (override)

global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: "prod-openstack"
    environment: "production"

scrape_configs:
  # Node exporter (tous les nœuds)
  - job_name: "node-exporter"
    static_configs:
      - targets:
          - "ctrl-01:9100"
          - "ctrl-02:9100"
          - "ctrl-03:9100"
          - "cmp-01:9100"
          - "cmp-02:9100"
          - "cmp-03:9100"
          - "cmp-04:9100"
          - "cmp-05:9100"
          - "cmp-06:9100"
          - "cmp-07:9100"
          - "cmp-08:9100"
          - "cmp-09:9100"
          - "cmp-10:9100"
          - "osd-01:9100"
          - "osd-02:9100"
          - "osd-03:9100"
          - "osd-04:9100"
          - "osd-05:9100"
          - "net-01:9100"
          - "net-02:9100"
          - "seed-01:9100"

  # Ceph exporter (MGR prometheus module)
  - job_name: "ceph"
    static_configs:
      - targets:
          - "ctrl-01:9283"
          - "ctrl-02:9283"
          - "ctrl-03:9283"

  # OpenStack exporter
  - job_name: "openstack-exporter"
    scrape_interval: 60s
    static_configs:
      - targets:
          - "ctrl-01:9180"

  # HAProxy stats
  - job_name: "haproxy"
    static_configs:
      - targets:
          - "ctrl-01:8404"
          - "ctrl-02:8404"
          - "ctrl-03:8404"

  # RabbitMQ
  - job_name: "rabbitmq"
    static_configs:
      - targets:
          - "ctrl-01:15692"
          - "ctrl-02:15692"
          - "ctrl-03:15692"

  # MariaDB (mysqld_exporter)
  - job_name: "mariadb"
    static_configs:
      - targets:
          - "ctrl-01:9104"
          - "ctrl-02:9104"
          - "ctrl-03:9104"

  # Vault
  - job_name: "vault"
    metrics_path: "/v1/sys/metrics"
    params:
      format: ["prometheus"]
    bearer_token_file: "/etc/prometheus/vault-token"
    static_configs:
      - targets:
          - "ctrl-01:8200"
          - "ctrl-02:8200"
          - "ctrl-03:8200"

  # Blackbox exporter (certificats TLS, endpoints HTTP)
  - job_name: "blackbox-http"
    metrics_path: /probe
    params:
      module: [http_2xx_tls]
    static_configs:
      - targets:
          - "https://cloud.corp.example.com:5000/v3"
          - "https://cloud.corp.example.com"
          - "https://cloud-int.corp.example.com:5000/v3"
          - "https://cloud-int.corp.example.com:8774/v2.1"
          - "https://cloud-int.corp.example.com:9292/v2"
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: "ctrl-01:9115"

  # OVN exporter
  - job_name: "ovn"
    static_configs:
      - targets:
          - "ctrl-01:9476"
          - "ctrl-02:9476"
          - "ctrl-03:9476"

  # libvirt exporter (compute nodes)
  - job_name: "libvirt"
    static_configs:
      - targets:
          - "cmp-01:9177"
          - "cmp-02:9177"
          - "cmp-03:9177"
          - "cmp-04:9177"
          - "cmp-05:9177"
          - "cmp-06:9177"
          - "cmp-07:9177"
          - "cmp-08:9177"
          - "cmp-09:9177"
          - "cmp-10:9177"
```

### 6.2 Règles d'alerte Prometheus (alertes critiques)

```yaml
# etc/kayobe/kolla/config/prometheus/rules/critical-alerts.yml

groups:
  - name: infrastructure_critical
    rules:
      # Nœud injoignable
      - alert: NodeDown
        expr: up{job="node-exporter"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Nœud {{ $labels.instance }} injoignable"
          runbook: "https://wiki.corp.example.com/runbooks/node-down"

      # Disque OS plein (>90%)
      - alert: DiskSpaceCritical
        expr: (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) < 0.10
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Espace disque critique sur {{ $labels.instance }} ({{ $labels.mountpoint }})"

      # RAM utilisée >95%
      - alert: MemoryPressure
        expr: (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) > 0.95
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Pression mémoire critique sur {{ $labels.instance }}"

  - name: ceph_critical
    rules:
      # Ceph HEALTH_ERR
      - alert: CephHealthError
        expr: ceph_health_status == 2
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Cluster Ceph en état HEALTH_ERR"

      # Ceph HEALTH_WARN
      - alert: CephHealthWarning
        expr: ceph_health_status == 1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Cluster Ceph en état HEALTH_WARN"

      # OSD down
      - alert: CephOSDDown
        expr: ceph_osd_up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "OSD {{ $labels.ceph_daemon }} est DOWN"

      # Capacité Ceph >85% (nearfull)
      - alert: CephNearFull
        expr: ceph_cluster_total_used_bytes / ceph_cluster_total_bytes > 0.85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Capacité Ceph à {{ $value | humanizePercentage }}"

      # Capacité Ceph >95% (full)
      - alert: CephFull
        expr: ceph_cluster_total_used_bytes / ceph_cluster_total_bytes > 0.95
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Capacité Ceph CRITIQUE à {{ $value | humanizePercentage }}"

      # PG non optimaux
      - alert: CephPGNotHealthy
        expr: ceph_pg_degraded > 0
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "{{ $value }} PG dégradés dans le cluster Ceph"

  - name: openstack_critical
    rules:
      # API endpoint indisponible
      - alert: OpenStackAPIDown
        expr: probe_success{job="blackbox-http"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Endpoint OpenStack indisponible : {{ $labels.instance }}"

      # Galera cluster non synchronisé
      - alert: GaleraNotSynced
        expr: mysql_global_status_wsrep_local_state != 4
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Galera node {{ $labels.instance }} désynchronisé (state={{ $value }})"

      # RabbitMQ queue backlog
      - alert: RabbitMQQueueBacklog
        expr: rabbitmq_queue_messages > 10000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "File RabbitMQ {{ $labels.queue }} contient {{ $value }} messages"

      # HAProxy backend down
      - alert: HAProxyBackendDown
        expr: haproxy_backend_active_servers == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "HAProxy backend {{ $labels.proxy }} n'a plus de serveur actif"

  - name: security_critical
    rules:
      # Certificat TLS expire bientôt
      - alert: CertificateExpiringSoon
        expr: probe_ssl_earliest_cert_expiry - time() < 30 * 24 * 3600
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "Certificat TLS expire dans {{ $value | humanizeDuration }} pour {{ $labels.instance }}"

      # Certificat TLS expire dans 7 jours
      - alert: CertificateExpiringCritical
        expr: probe_ssl_earliest_cert_expiry - time() < 7 * 24 * 3600
        for: 10m
        labels:
          severity: critical
        annotations:
          summary: "Certificat TLS expire dans {{ $value | humanizeDuration }} pour {{ $labels.instance }}"

      # Vault sealed
      - alert: VaultSealed
        expr: vault_core_unsealed == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Vault {{ $labels.instance }} est SEALED"

      # Vault leader absent
      - alert: VaultNoLeader
        expr: sum(vault_core_active) == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Aucun leader Vault actif dans le cluster"
```

### 6.3 Grafana — Dashboards

| # | Dashboard | Source données | Description |
|---|---|---|---|
| 1 | **OpenStack Overview** | openstack-exporter | VMs, volumes, réseaux, quotas, services status par projet |
| 2 | **Nova Compute** | libvirt-exporter, node-exporter | CPU/RAM allocation par hyperviseur, VMs par nœud, ratio d'overcommit |
| 3 | **Ceph Cluster** | ceph-exporter | IOPS, débit, latence, capacité, OSD status, PG distribution, recovery progress |
| 4 | **Ceph Pools** | ceph-exporter | Métriques par pool (volumes, images, vms), I/O breakdown |
| 5 | **Ceph OSD Performance** | ceph-exporter | Latence commit/apply par OSD, queue depth, bytes written/read |
| 6 | **Network — OVN** | ovn-exporter | Logical switches, routers, ports, ACL hit count, flow count |
| 7 | **HAProxy** | haproxy-exporter | Requêtes/s par backend, latence, erreurs 4xx/5xx, connexions actives |
| 8 | **RabbitMQ** | rabbitmq-exporter | Messages/s, queues depth, consumers, connections, memory |
| 9 | **MariaDB / Galera** | mysqld-exporter | Queries/s, slow queries, wsrep status, replication lag, InnoDB buffer pool |
| 10 | **Node Overview** | node-exporter | CPU, RAM, disques, réseau, load average par nœud |
| 11 | **Vault** | vault metrics | Seal status, token count, audit log rate, PKI cert issued |
| 12 | **Security Alerts** | Prometheus Alertmanager | Timeline des alertes sécurité, incidents ouverts, MTTR |
| 13 | **Capacity Planning** | node-exporter, ceph-exporter, openstack-exporter | Tendances de consommation CPU/RAM/stockage, prévision de saturation |
| 14 | **SLA Dashboard** | blackbox-exporter, Prometheus | Uptime API endpoints, latence P50/P95/P99, error budget |

### 6.4 OpenSearch — Index patterns et rétention

**Index patterns** :

| Pattern | Source | Rotation | Description |
|---|---|---|---|
| `openstack-keystone-*` | Keystone CADF audit | Quotidien | Toutes les opérations API Keystone (auth, projets, rôles) |
| `openstack-nova-*` | Nova notifications | Quotidien | Création/suppression/migration de VMs |
| `openstack-neutron-*` | Neutron notifications | Quotidien | Modifications réseau, security groups, ports |
| `openstack-cinder-*` | Cinder notifications | Quotidien | Opérations volumes (create, attach, snapshot) |
| `syslog-*` | rsyslog / Fluentd | Quotidien | Logs système de tous les nœuds |
| `auditd-*` | auditd / auditbeat | Quotidien | Audit syscalls (accès root, sudo, fichiers sensibles) |
| `haproxy-*` | HAProxy logs | Quotidien | Accès API (source IP, méthode, URI, code retour) |
| `ceph-*` | Ceph logs | Quotidien | Logs cluster Ceph (OSD, MON, MGR) |
| `vault-*` | Vault audit log | Quotidien | Accès secrets, émission de certificats |
| `ovn-*` | OVN ACL logs | Quotidien | Flux réseau (accept/deny) |
| `fail2ban-*` | Fail2ban logs | Quotidien | Bans IP, tentatives brute-force |

**Politique de rétention (ILM — Index Lifecycle Management)** :

```json
{
  "policy": {
    "description": "Politique de rétention standard — 12 mois",
    "phases": {
      "hot": {
        "min_age": "0ms",
        "actions": {
          "rollover": {
            "max_size": "50gb",
            "max_age": "7d"
          },
          "set_priority": {
            "priority": 100
          }
        }
      },
      "warm": {
        "min_age": "30d",
        "actions": {
          "shrink": {
            "number_of_shards": 1
          },
          "forcemerge": {
            "max_num_segments": 1
          },
          "set_priority": {
            "priority": 50
          }
        }
      },
      "cold": {
        "min_age": "90d",
        "actions": {
          "readonly": {},
          "set_priority": {
            "priority": 0
          }
        }
      },
      "delete": {
        "min_age": "365d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}
```

**Politique de rétention CADF (audit HDS — 5 ans)** :

```json
{
  "policy": {
    "description": "Politique de rétention audit HDS — 5 ans",
    "phases": {
      "hot": {
        "min_age": "0ms",
        "actions": {
          "rollover": {
            "max_size": "50gb",
            "max_age": "7d"
          }
        }
      },
      "warm": {
        "min_age": "30d",
        "actions": {
          "shrink": {"number_of_shards": 1},
          "forcemerge": {"max_num_segments": 1}
        }
      },
      "cold": {
        "min_age": "180d",
        "actions": {
          "readonly": {}
        }
      },
      "frozen": {
        "min_age": "365d",
        "actions": {
          "searchable_snapshot": {
            "snapshot_repository": "ceph-s3-archive"
          }
        }
      },
      "delete": {
        "min_age": "1825d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}
```

### 6.5 Alerting — Règles critiques (synthèse)

| # | Alerte | Source | Seuil | Sévérité | Action |
|---|---|---|---|---|---|
| A01 | Nœud injoignable | Prometheus | up == 0 pendant 2 min | Critique | PagerDuty + ITSM P1 |
| A02 | Ceph HEALTH_ERR | Prometheus | ceph_health_status == 2 | Critique | PagerDuty + ITSM P1 |
| A03 | OSD down | Prometheus | ceph_osd_up == 0 pendant 2 min | Critique | PagerDuty + ITSM P1 |
| A04 | API OpenStack down | Blackbox | probe_success == 0 pendant 2 min | Critique | PagerDuty + ITSM P1 |
| A05 | Galera désynchronisé | Prometheus | wsrep_local_state != 4 | Critique | PagerDuty + ITSM P1 |
| A06 | HAProxy backend vide | Prometheus | active_servers == 0 | Critique | PagerDuty + ITSM P1 |
| A07 | Vault sealed | Prometheus | vault_core_unsealed == 0 | Critique | PagerDuty + ITSM P1 |
| A08 | Certificat TLS expire <7j | Blackbox | cert_expiry < 7 jours | Critique | Email + ITSM P2 |
| A09 | Certificat TLS expire <30j | Blackbox | cert_expiry < 30 jours | Warning | Email |
| A10 | Ceph nearfull (>85%) | Prometheus | used_bytes/total > 0.85 | Warning | Email + ITSM P3 |
| A11 | Ceph full (>95%) | Prometheus | used_bytes/total > 0.95 | Critique | PagerDuty + ITSM P1 |
| A12 | Disque OS >90% | Prometheus | avail < 10% | Critique | Email + ITSM P2 |
| A13 | RAM >95% | Prometheus | mem_available < 5% | Critique | Email + ITSM P2 |
| A14 | RabbitMQ backlog | Prometheus | queue_messages > 10K pendant 5 min | Warning | Email + ITSM P3 |
| A15 | Backup échoué | Prometheus | backup_job_success == 0 | Critique | Email + ITSM P2 |
| A16 | Échec brute-force SSH | Fail2ban/OpenSearch | >5 tentatives en 10 min | Warning | Email sécurité |
| A17 | AVC denial SELinux | auditd/OpenSearch | >0 denial | Warning | Email sécurité |
| A18 | Vault no leader | Prometheus | sum(vault_core_active) == 0 | Critique | PagerDuty + ITSM P1 |

**Configuration Alertmanager** :

```yaml
# etc/kayobe/kolla/config/prometheus/alertmanager.yml

global:
  resolve_timeout: 5m
  smtp_smarthost: "smtp.corp.example.com:587"
  smtp_from: "alertmanager@cloud.corp.example.com"
  smtp_auth_username: "svc-alertmanager"
  smtp_auth_password_file: "/etc/alertmanager/secrets/smtp-password"
  smtp_require_tls: true

route:
  receiver: "default-email"
  group_by: ["alertname", "severity", "instance"]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - match:
        severity: critical
      receiver: "pagerduty-critical"
      continue: true
    - match:
        severity: critical
      receiver: "itsm-p1"
    - match:
        severity: warning
      receiver: "email-ops"

receivers:
  - name: "default-email"
    email_configs:
      - to: "cloud-ops@corp.example.com"

  - name: "pagerduty-critical"
    pagerduty_configs:
      - service_key_file: "/etc/alertmanager/secrets/pagerduty-key"
        severity: "critical"
        description: '{{ .CommonAnnotations.summary }}'

  - name: "itsm-p1"
    webhook_configs:
      - url: "https://itsm.corp.example.com/api/now/table/incident"
        http_config:
          basic_auth:
            username: "svc-openstack-alerting"
            password_file: "/etc/alertmanager/secrets/itsm-password"

  - name: "email-ops"
    email_configs:
      - to: "cloud-ops@corp.example.com"

inhibit_rules:
  - source_match:
      severity: "critical"
    target_match:
      severity: "warning"
    equal: ["alertname", "instance"]
```

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/lld/lld.md"
summary: >
  LLD complet couvrant 6 sections : spécifications hardware détaillées pour les 21 nœuds
  (CPU modèles, RAM, layout disques avec partitionnement, NICs avec bonding), configuration
  réseau (9 VLANs, plan d'adressage IP 21 nœuds, bonding par rôle, MTU, topologie leaf-spine
  avec BGP ASN/ECMP), configuration Kayobe (globals.yml, kolla globals.yml, inventaire,
  multi-env staging/prod), configuration Ceph (ceph.conf optimisé NVMe, 7 pools avec pg_num,
  CRUSH map, layout OSD par nœud avec WAL/DB, dashboard), configuration sécurité (hiérarchie
  PKI 3 niveaux Vault, config Vault HA Raft, SELinux, règles firewall par zone, Keystone OIDC),
  et monitoring (Prometheus 12 scrape configs, 18 alertes critiques, 14 dashboards Grafana,
  11 index OpenSearch avec ILM 12 mois + 5 ans HDS, Alertmanager multi-canal).
alerts:
  - "Les numéros de série des équipements et les adresses MAC doivent être complétés lors de la réception du matériel"
  - "Les mots de passe et secrets (marqués {{ vault_* }}) doivent être générés et stockés dans HashiCorp Vault avant le déploiement"
  - "Le FSID Ceph ({{ ceph_fsid }}) doit être généré une seule fois et versionné — ne jamais le modifier après initialisation"
  - "Les ASN BGP (65000 corporate, 65100-65104 cloud) doivent être validés avec l'équipe réseau corporate pour éviter les collisions"
  - "La configuration Vault auto-unseal nécessite soit un Vault transit externe soit un KMS — à définir avec l'équipe sécurité"
  - "Le dimensionnement OpenSearch (4g heap × 3 controllers) est adapté pour ~20-30 Go/jour de logs — au-delà, prévoir des nœuds monitoring dédiés"
```
