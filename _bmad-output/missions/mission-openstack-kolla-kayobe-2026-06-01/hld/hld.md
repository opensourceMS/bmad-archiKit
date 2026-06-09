---
title: "High Level Design (HLD)"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-hld-writer"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/options-solution.md
  - analyses/options-cloud-infra.md
  - analyses/securite.md
  - analyses/integration.md
  - analyses/donnees.md
  - risques/analyse-risques.md
  - adr/adr-001-backend-reseau-ovn.md
  - adr/adr-002-stockage-ceph-all-flash.md
  - adr/adr-003-os-rocky-linux-9.md
  - adr/adr-004-secrets-barbican-vault.md
  - adr/adr-005-monitoring-prometheus-opensearch.md
  - adr/adr-006-topologie-leaf-spine.md
  - adr/adr-007-pra-pilot-light.md
  - adr/adr-008-deploiement-multi-env.md
---

# High Level Design (HLD) — Cloud Privé OpenStack Kolla-Ansible / Kayobe

---

## Table des matières

1. [Introduction et objectifs](#1-introduction-et-objectifs)
2. [Architecture logique](#2-architecture-logique)
3. [Architecture physique](#3-architecture-physique)
4. [Architecture réseau](#4-architecture-réseau)
5. [Architecture stockage](#5-architecture-stockage)
6. [Architecture sécurité](#6-architecture-sécurité)
7. [Haute disponibilité](#7-haute-disponibilité)
8. [Observabilité](#8-observabilité)
9. [Intégration SI](#9-intégration-si)
10. [PRA/PCA](#10-prapca)
11. [Références aux diagrammes](#11-références-aux-diagrammes)
12. [Références aux ADR](#12-références-aux-adr)

---

## 1. Introduction et objectifs

### 1.1 Objet du document

Ce High Level Design (HLD) décrit l'architecture cible du **cloud privé OpenStack** déployé via **Kolla-Ansible** orchestré par **Kayobe** pour le SI interne de l'entreprise. Il constitue la vue d'ensemble architecturale destinée aux parties prenantes techniques et décisionnelles, en amont du Low Level Design (LLD) qui détaillera les configurations opérationnelles.

### 1.2 Périmètre

- **Type de déploiement** : Greenfield (neuf), cloud privé IaaS
- **Technologies** : OpenStack (Kolla-Ansible / Kayobe), Rocky Linux 9, OVN, Ceph all-flash NVMe
- **Dimensionnement** : 21 nœuds de production (3 contrôleurs, 10 compute, 5 OSD Ceph, 2 réseau, 1 seed)
- **Conformité** : RGPD, HDS (Hébergement de Données de Santé), ISO 27001
- **Environnements** : Multi-environnement Kayobe (staging + production)

### 1.3 Objectifs stratégiques

| # | Objectif | Description |
|---|---|---|
| O1 | **Souveraineté des données** | Maîtrise complète de l'hébergement on-premise, aucune dépendance à un hyperscaler. Conformité RGPD et HDS par conception. |
| O2 | **Agilité du SI** | Mise à disposition de ressources compute, storage et réseau en self-service via les APIs OpenStack. Réduction du time-to-market des applications internes. |
| O3 | **Haute disponibilité** | Tolérance à la panne d'un nœud dans chaque tier (contrôle, compute, stockage, réseau) sans interruption de service. RPO < 15 min, RTO < 4h. |
| O4 | **Standardisation** | Uniformisation des environnements (dev, recette, production) via des templates, APIs et workflows Infrastructure-as-Code versionnés dans Git. |
| O5 | **Conformité réglementaire** | Architecture conçue pour satisfaire la certification HDS (activités 1-6), ISO 27001, RGPD, et les exigences NIS2. |
| O6 | **Réversibilité** | OpenStack est un standard ouvert évitant le vendor lock-in. APIs compatibles avec les principaux fournisseurs cloud publics. |

### 1.4 Contraintes

- **HA obligatoire** : 3 nœuds contrôleurs (quorum impair), composants stateful redondés.
- **Double conformité RGPD + HDS** : TLS partout, chiffrement au repos, cloisonnement réseau, audit trail complet.
- **Infrastructure-as-Code** : Toute la configuration versionnée dans Git (Kayobe/Ansible). Exigence d'auditabilité HDS.
- **Compétences** : Expertise Ansible, Docker, OpenStack, Ceph et SDN requise. Plan de formation nécessaire.

### 1.5 Parties prenantes

| Partie prenante | Rôle | Implication |
|---|---|---|
| DSI / Sponsor | Commanditaire, arbitrages stratégiques | Décisionnel |
| Direction Infrastructure | MOA technique, validation des livrables | Fort |
| Équipe Cloud / DevOps | Build & Run, déploiement Kayobe, MCO | Très fort |
| RSSI / Équipe Sécurité | Conformité sécuritaire, RGPD, HDS, audit | Fort |
| DPO | Conformité RGPD, registre des traitements | Moyen |
| Équipes applicatives | Consommateurs de ressources cloud | Moyen |
| Équipe réseau | Configuration switches, VLANs, routage, firewall | Fort |

---

## 2. Architecture logique

### 2.1 Vue d'ensemble des services OpenStack

L'architecture logique repose sur les services OpenStack core suivants, déployés en conteneurs Docker par Kolla-Ansible :

| Service | Fonction | Rôle dans l'architecture |
|---|---|---|
| **Keystone** | Identité et autorisation | Authentification centralisée, RBAC, tokens Fernet, fédération OIDC avec IdP corporate |
| **Nova** | Compute | Gestion du cycle de vie des VMs (KVM/libvirt), scheduling, placement sur 10 hyperviseurs |
| **Neutron / OVN** | Réseau SDN | Réseaux overlay Geneve, security groups, routage distribué natif, floating IP |
| **Cinder** | Stockage bloc | Volumes persistants, backend Ceph RBD, chiffrement LUKS via Barbican |
| **Glance** | Images | Stockage et gestion des images OS, backend Ceph RBD, cloning COW |
| **Heat** | Orchestration | Templates HOT pour le provisioning automatisé de stacks |
| **Horizon** | Dashboard web | Interface d'administration et self-service via navigateur |
| **Barbican** | Gestion des secrets | Clés de chiffrement (LUKS Cinder), backend HashiCorp Vault |
| **Designate** | DNS-as-a-Service | Gestion des zones DNS tenant, enregistrements automatiques |

### 2.2 Services d'infrastructure

| Service | Fonction | Déploiement |
|---|---|---|
| **MariaDB Galera** | Base de données | Cluster 3 nœuds, réplication synchrone multi-master |
| **RabbitMQ** | Message queue | Cluster 3 nœuds, quorum queues (Raft) |
| **Memcached** | Cache | 3 instances, cache tokens Keystone |
| **HAProxy + Keepalived** | Load balancing + VIP | VIP interne (10.0.110.100) + VIP externe (172.16.120.100) |
| **Ceph** | Stockage distribué | 5 nœuds OSD all-flash NVMe, 3 MON, 2 MGR |
| **HashiCorp Vault** | Secrets / PKI | Cluster HA 3 nœuds (Raft), PKI automatisée |

### 2.3 Interactions et dépendances entre services

Le diagramme C4 Conteneurs (voir [diagrammes/c4-conteneurs.mmd](../diagrammes/c4-conteneurs.mmd)) illustre les interactions détaillées. Les flux principaux sont :

**Flux d'authentification** :
1. Utilisateur → HAProxy (VIP) → Keystone → Token Fernet
2. Chaque appel API ultérieur présente le token à Keystone pour validation

**Flux de création d'instance (VM)** :
1. Nova API reçoit la requête (via HAProxy)
2. Nova vérifie le token auprès de Keystone
3. Nova demande la création d'un port réseau à Neutron/OVN
4. Nova demande l'image à Glance (qui lit depuis le pool Ceph `images`)
5. Le scheduler place l'instance sur un hyperviseur
6. nova-compute crée un disque éphémère (clone COW depuis le pool `vms`)
7. ovn-controller programme les flows OVS sur l'hyperviseur

**Flux de stockage** :
1. Cinder crée un volume RBD dans le pool `volumes`
2. Si le volume est de type chiffré, Cinder demande une clé AES-256 à Barbican
3. Barbican stocke/récupère la clé dans Vault
4. nova-compute attache le volume via librbd + dm-crypt

**Flux de messaging** :
- Tous les services OpenStack communiquent via RabbitMQ (AMQPS) pour les opérations asynchrones (notifications, RPC)
- Toutes les écritures d'état passent par MariaDB Galera (TLS)

### 2.4 Dépendances critiques

```
Keystone ←── tous les services (authentification)
    │
    ├── MariaDB Galera (persistance de l'état)
    ├── RabbitMQ (messaging inter-services)
    ├── Memcached (cache tokens)
    ├── Ceph (stockage données)
    ├── Vault (secrets et PKI)
    └── HAProxy/Keepalived (point d'entrée)
```

**Points de défaillance critiques** : MariaDB Galera, RabbitMQ et Keystone sont les composants dont la panne affecte l'ensemble de la plateforme. Leur haute disponibilité est détaillée en section 7.

---

## 3. Architecture physique

### 3.1 Topologie des nœuds

L'infrastructure de production comprend **21 nœuds** répartis en 5 rôles fonctionnels :

| Rôle | Qté | CPU | RAM | Disques | NIC | Services hébergés |
|---|---|---|---|---|---|---|
| **Seed** | 1 | 8 cores | 32 Go | 2× 480 Go SSD RAID1 | 2× 10 GbE + IPMI | Bifrost (provisioning PXE), registry Docker privé, hôte de contrôle Ansible |
| **Contrôleur** | 3 | 24 cores | 192 Go | 2× 480 Go SSD RAID1 (OS) + 2× 960 Go SSD RAID1 (Docker/logs) | 2× 25 GbE (mgmt/API) + 2× 25 GbE (tunnel) + IPMI | API OpenStack, Galera, RabbitMQ, HAProxy, Keepalived, Keystone, Nova-API, Neutron-server, OVN NB/SB DB, Ceph MON/MGR, Barbican, Horizon, Prometheus, Grafana, OpenSearch |
| **Compute** | 10 | 112 cores (2× Xeon Sapphire Rapids 56C) / 224T | 512 Go | 2× 480 Go SSD RAID1 (OS) + 2× 3.84 To NVMe (ephemeral/cache) | 2× 25 GbE (mgmt/tunnel) + 2× 25 GbE (storage/provider) + IPMI | nova-compute (KVM/libvirt), ovn-controller, client Ceph (librbd) |
| **Ceph OSD** | 5 | 16 cores | 128 Go | 2× 480 Go SSD RAID1 (OS) + 6× 7.68 To NVMe (OSD) + 2× 800 Go NVMe (WAL/DB) | 2× 25 GbE (Ceph public) + 2× 25 GbE (Ceph cluster) + IPMI | Ceph OSD daemons (30 OSD total), BlueStore, dm-crypt |
| **Réseau** | 2 | 16 cores | 64 Go | 2× 480 Go SSD RAID1 | 2× 25 GbE (mgmt/API) + 2× 25 GbE (tunnel) + 2× 25 GbE (provider/external) + IPMI | OVN Gateway Chassis, HAProxy externe, routage Nord-Sud (SNAT centralisé), Suricata IDS |

### 3.2 Réseau physique leaf-spine

La topologie leaf-spine (ADR-006) fournit une bande passante non-bloquante et une latence uniforme (~2-5 µs) entre tous les nœuds :

```
              ┌──────────┐     ┌──────────┐
              │ Spine-01 │     │ Spine-02 │
              │ (100GbE) │     │ (100GbE) │
              └────┬─┬───┘     └───┬─┬────┘
                   │ │             │ │
         ┌─────────┘ └──────┬──────┘ └─────────┐
         │                  │                   │
    ┌────┴─────┐      ┌────┴─────┐       ┌────┴─────┐      ┌──────────┐
    │ Leaf-01  │      │ Leaf-02  │       │ Leaf-03  │      │ Leaf-04  │
    │ (25GbE)  │      │ (25GbE)  │       │ (25GbE)  │      │ (25GbE)  │
    └────┬─────┘      └────┬─────┘       └────┬─────┘      └────┬─────┘
         │                  │                   │                  │
   seed-01            ctrl-03             cmp-01..05          cmp-06..10
   ctrl-01            net-01              osd-01..03          osd-04..05
   ctrl-02            net-02
```

**Caractéristiques** :
- **2 switches spine** : 32 ports 100 GbE (ex : Dell S5248F-ON, Arista 7050X3)
- **3-4 switches leaf** : 48 ports 25 GbE + 6 uplinks 100 GbE
- **BGP ECMP** entre les couches pour une distribution de charge optimale
- **Résilience** : perte d'un spine = dégradation de bande passante sans perte de connectivité
- **Scalabilité** : extensible de 21 à 200+ nœuds par ajout de leaves

### 3.3 Répartition dans les racks

Les nœuds sont distribués sur les leaves par domaine fonctionnel afin d'isoler les domaines de panne. Les 3 contrôleurs sont répartis sur au moins 2 leaves différents pour éviter qu'une panne de leaf n'affecte le quorum.

### 3.4 Budget matériel estimatif

| Poste | Estimation |
|---|---|
| Serveurs (21 nœuds) | 400-600 K€ |
| Réseau leaf-spine (switches + câblage optique) | 80-150 K€ |
| Médias Ceph (all-flash NVMe) | 45-55 K€ |
| Infrastructure staging (3 nœuds 3-in-1) | 30-50 K€ |
| PRA Pilot Light (site secondaire) | 150-250 K€ |
| Câblage, racks, alimentation | 20-40 K€ |
| **Total CAPEX** | **725 K€ — 1.15 M€** |

---

## 4. Architecture réseau

### 4.1 OVN — Architecture SDN

OVN (Open Virtual Network) est le backend SDN retenu (ADR-001). Il implémente nativement :

- **Routage distribué** : Chaque hyperviseur exécute un `ovn-controller` qui programme les flows OVS pour le routage L3 local. Le trafic Est-Ouest inter-subnet est routé directement sur l'hyperviseur sans passer par un nœud réseau centralisé.
- **DHCP distribué** : Le DHCP responder est intégré dans ovn-controller (pas de neutron-dhcp-agent).
- **Security groups** : Appliquées localement via des ACL OVN optimisées, auditables via la Southbound DB.
- **Floating IP distribuées** : Configuré via `neutron_ovn_distributed_fip: "yes"`, le trafic Nord-Sud avec floating IP est routé localement sur l'hyperviseur.

**OVN HA** :
- OVN Northbound DB et Southbound DB déployées en cluster 3 nœuds (protocole Raft) sur les contrôleurs.
- 2 nœuds réseau dédiés servent de **Gateway Chassis** pour le SNAT et le trafic provider sans floating IP, avec failover BFD (Bidirectional Forwarding Detection).

### 4.2 VLANs et segmentation réseau

L'architecture réseau est découpée en **9 réseaux logiques** isolés par VLANs, organisés en **4 zones de confiance** :

| Zone | VLAN | Réseau | Fonction | MTU |
|---|---|---|---|---|
| **Zone 0 — OOB** | 10 | 10.0.10.0/24 | IPMI/BMC — gestion matérielle, isolé physiquement | 1500 |
| **Zone 1 — Management** | 100 | 10.0.100.0/24 | Administration SSH, Ansible, Kayobe | 1500 |
| | 110 | 10.0.110.0/24 | API interne — `kolla_internal_vip_address` (10.0.110.100) | 1500 |
| | 141 | 10.0.141.0/24 | Ceph cluster — réplication inter-OSD | 9000 |
| **Zone 2 — Données** | 130 | 10.0.130.0/24 | Tunnel overlay Geneve/VXLAN (trafic VM Est-Ouest) | 9000 |
| | 140 | 10.0.140.0/24 | Ceph public — trafic client-OSD (librbd) | 9000 |
| **Zone 3 — Exposition** | 120 | 172.16.120.0/24 | API externe — Horizon, endpoints publics (VIP 172.16.120.100) | 1500 |
| | 200-299 | 172.16.200.0/22 | Provider networks — réseaux tenant | 1500 |
| | 300 | 172.16.100.0/24 | Floating IP — pool d'IP routables vers le réseau corporate | 1500 |

### 4.3 Provider networks et tenant networks

**Tenant networks (overlay)** :
- Réseaux virtuels isolés par encapsulation Geneve (UDP 6081) sur le VLAN 130.
- Chaque tenant crée ses propres réseaux, sous-réseaux et routeurs via l'API Neutron.
- Isolation par défaut : deny all ingress, allow all egress via les security groups OVN.

**Provider networks** :
- Réseaux plats ou VLAN (VLAN 200-299) connectés directement au réseau corporate via les nœuds réseau (Gateway Chassis).
- Utilisés pour les workloads nécessitant une connectivité directe avec le réseau d'entreprise.
- Le DHCP est géré par OVN (pas de conflit avec le DHCP corporate).

### 4.4 VIPs HAProxy et load balancing

| VIP | Adresse | VLAN | Fonction |
|---|---|---|---|
| **VIP interne** | 10.0.110.100 | 110 | Point d'accès pour toutes les APIs internes (inter-services OpenStack) |
| **VIP externe** | 172.16.120.100 | 120 | Point d'accès pour les APIs publiques (Horizon, CLI, Terraform, CI/CD) |

HAProxy est déployé sur les 3 contrôleurs en mode actif/passif. Keepalived assure le failover de la VIP via VRRP (temps de bascule : 3-10 secondes). HAProxy assure le reverse proxy et le load balancing vers les backends de chaque service API.

### 4.5 BGP peering avec le réseau corporate

Les switches spine annoncent les préfixes floating IP (172.16.100.0/24) et provider networks (172.16.200.0/22) vers le routeur/firewall corporate via **BGP** (AS privé 65100 côté cloud). Authentification MD5 et BFD activés sur les sessions BGP.

---

## 5. Architecture stockage

### 5.1 Cluster Ceph all-flash NVMe

Le cluster Ceph (ADR-002) constitue le backend de stockage unifié pour l'ensemble des services OpenStack :

| Composant | Quantité | Localisation |
|---|---|---|
| **Ceph MON** | 3 | Colocalisés sur les contrôleurs (ctrl-01, ctrl-02, ctrl-03) |
| **Ceph MGR** | 2 (actif/standby) | Colocalisés sur les contrôleurs (ctrl-01, ctrl-02) |
| **Ceph OSD** | 30 (6 par nœud × 5 nœuds) | Nœuds OSD dédiés (osd-01 à osd-05) |
| **RGW** (optionnel) | 2 | Colocalisés sur les contrôleurs |

**Capacité** :
- Brute : 30 × 7.68 To = **230 To**
- Utile (réplication ×3) : **~75 To**
- Utile (pools EC 4+2) : ~150 To

**Réseau** : 2× 25 GbE (Ceph public, VLAN 140) + 2× 25 GbE (Ceph cluster, VLAN 141), MTU 9000 (jumbo frames).

### 5.2 Design des pools

| Pool | Usage | Type de protection | PG count | Cas d'usage |
|---|---|---|---|---|
| `volumes` | Cinder (block storage) | Réplication ×3 | 128 | Volumes persistants, IOPS critiques |
| `volumes-ec` | Cinder (cold storage) | Erasure coding 4+2 | 128 | Volumes d'archivage, ratio stockage optimisé |
| `images` | Glance | Réplication ×3 | 64 | Images OS, read-heavy, COW cloning vers `volumes` |
| `vms` | Nova (disques éphémères) | Réplication ×3 | 128 | IOPS élevés, lifecycle lié à l'instance |
| `backups` | Cinder-backup | Erasure coding 4+2 | 64 | Write-once, coût optimisé |
| `.rgw.root` | RGW metadata | Réplication ×3 | 32 | Metadata Swift-compatible |
| `default.rgw.buckets.data` | RGW data | Erasure coding 4+2 | 128 | Object storage (S3/Swift compatible) |

### 5.3 CRUSH map

La CRUSH map organise la topologie de placement des données pour garantir la résilience :

```
root default
    rack rack-01
        host osd-node-01 (6 OSD NVMe)
        host osd-node-02 (6 OSD NVMe)
    rack rack-02
        host osd-node-03 (6 OSD NVMe)
        host osd-node-04 (6 OSD NVMe)
    rack rack-03
        host osd-node-05 (6 OSD NVMe)
```

**Règles CRUSH** :
- **Pools répliqués** : `chooseleaf firstn 0 type host` — chaque réplica sur un hôte différent.
- **Pools EC** : `chooseleaf indep 0 type host` — distribution des chunks EC sur des hôtes distincts (profil 4+2 : tolère 2 pannes simultanées).
- **Failure domain** : `host` minimum, extensible à `rack` si ≥3 racks avec distribution uniforme.

### 5.4 Chiffrement au repos

- **Couche OSD** : Tous les OSD NVMe sont chiffrés via **dm-crypt/LUKS** (`dmcrypt: true` dans ceph-ansible). Protection contre le vol physique de disques.
- **Couche volume** : Les volumes Cinder contenant des données sensibles (HDS/RGPD) sont chiffrés par **LUKS + Barbican** (AES-XTS-Plain64, clé AES-256). Chiffrement front-end (côté hyperviseur), les données transitent chiffrées sur le réseau Ceph.
- **Double couche** : Défense en profondeur — les données sont chiffrées par LUKS (volume) ET par dm-crypt (OSD).

### 5.5 QoS et performances

- **mClock scheduler** : Profil `high_client_ops` pour prioriser les I/O client sur la recovery/backfill.
- **Cinder QoS specs** : Définition de QoS (IOPS min/max, bandwidth) attachées aux volume types pour éviter les noisy neighbors.
- **Performances attendues** : Latence 0.5-2 ms en lecture, 1-5 ms en écriture. IOPS agrégés : 1-3M côté client.

---

## 6. Architecture sécurité

### 6.1 Modèle de défense en profondeur

L'architecture de sécurité repose sur **6 couches indépendantes** :

| Couche | Contrôles clés |
|---|---|
| **Physique** | Datacenter sécurisé, racks verrouillés, IPMI isolé (VLAN 10), destruction certifiée des supports |
| **Réseau** | 4 zones de confiance (OOB, Management, Données, Exposition), firewall périmétrique, micro-segmentation OVN |
| **Hôte (OS)** | Rocky Linux 9, SELinux enforcing, CIS Benchmark Level 2, auditd, AIDE, Fail2ban |
| **Conteneur** | Registry Docker privé, images signées, scan Trivy, capabilities réduites, non-root |
| **Application** | Keystone RBAC, MFA, tokens Fernet, TLS 1.3, rate limiting HAProxy, CADF audit |
| **Données** | Chiffrement au repos (LUKS/Barbican + dm-crypt), TLS en transit, classification C1-C4, rétention RGPD |

### 6.2 Zones de confiance et règles de filtrage

Les 4 zones de confiance sont détaillées en section 4.2. Les principes de filtrage :

- **Zone 0 (OOB)** : Aucun accès depuis/vers les autres zones. Accessible uniquement via un bastion dédié.
- **Zone 1 → Zone 2** : Autorisé pour le trafic Ceph (ports 6789, 3300, 6800-7300) uniquement.
- **Zone 3 → Zone 1** : Interdit. Aucun accès des tenants au management.
- **Internet → Zone 3** : TCP 443 uniquement, via firewall périmétrique + WAF optionnel.

### 6.3 TLS everywhere

**Principe** : Tout le trafic est chiffré, interne comme externe. Pas de trafic en clair entre les composants.

| Segment | Configuration |
|---|---|
| API publiques (client → HAProxy) | TLS 1.3, `kolla_enable_tls_external: "yes"` |
| API internes (services → HAProxy) | TLS 1.2/1.3, `kolla_enable_tls_internal: "yes"` |
| MariaDB Galera (inter-nœuds) | TLS, `galera_enable_tls: "yes"` |
| RabbitMQ (inter-nœuds + clients) | TLS, `rabbitmq_enable_tls: "yes"` |
| Ceph (client → OSD, OSD → OSD) | messenger v2 chiffré (`ms_cluster_mode: secure`) |
| Libvirt (live migration) | TLS, `libvirt_tls: "yes"` |
| OVN (NB/SB DB) | SSL, certificats OVN via Kolla |

### 6.4 Gestion des secrets et PKI (Vault)

L'architecture PKI repose sur HashiCorp Vault (ADR-004) :

- **Root CA** (offline) : Durée 10 ans, ECDSA P-384, clé dans Vault.
- **Intermediate CA** (online) : Durée 3 ans, émet les certificats leaf.
- **Certificats leaf** : Durée 90 jours, rotation automatique via API Vault.
- **Vault HA** : Cluster 3 nœuds, storage backend Raft, audit logging activé.
- **Barbican** : Interface OpenStack standard, backend Vault via plugin `castellan`.

### 6.5 RBAC et gestion des identités

- **Fédération OIDC** avec IdP corporate (Keycloak/ADFS) pour le SSO et le MFA (exigence HDS).
- **Mapping groupes AD → projets Keystone** : Cloud admins, project admins/members/readers.
- **Comptes de service** : Mots de passe de 64 caractères, stockés dans Vault, rotation 90 jours.
- **MFA obligatoire** pour les accès administratifs (TOTP ou certificat client TLS).
- **enforce_scope** et **enforce_new_defaults** activés pour le RBAC scoped (system/domain/project).

### 6.6 Conformité HDS / RGPD

| Exigence | Mesure |
|---|---|
| Localisation des données (HDS) | Cloud privé on-premise, pas de transfert hors France |
| Chiffrement au repos (HDS) | dm-crypt OSD + LUKS Cinder/Barbican |
| Chiffrement en transit (HDS) | TLS everywhere |
| Traçabilité des accès (HDS) | CADF Keystone + auditd + OVN ACL logs → OpenSearch |
| PCA/PRA (HDS/ISO 27001) | Pilot Light avec RBD mirroring |
| AIPD (RGPD Art. 35) | Obligatoire avant mise en production des workloads HDS |
| Notification de violation (RGPD Art. 33) | Procédure < 72h, classification incidents N1-N4 |

---

## 7. Haute disponibilité

### 7.1 Principes HA

Chaque composant stateful est déployé en cluster avec un quorum impair (minimum 3 nœuds, tolérance 1 panne). L'architecture ne présente aucun Single Point of Failure (SPOF) à l'exception du nœud seed (non critique pour le fonctionnement en régime établi).

### 7.2 Patterns HA par composant

#### HAProxy + Keepalived (Load Balancing & VIP)

- 3 instances HAProxy (une par contrôleur), mode actif/passif.
- Keepalived fournit la VIP flottante via VRRP.
- Failover automatique : bascule de la VIP en 3-10 secondes.
- Point d'entrée unique pour toutes les APIs OpenStack.

#### MariaDB Galera Cluster

- **3 nœuds**, réplication synchrone multi-master (protocole wsrep).
- **Quorum** : 2/3 nœuds nécessaires. Tolérance : 1 panne.
- Gestion du split-brain par le quorum Galera (partition minoritaire → état non-primaire, refus des écritures).
- Backup via `mariabackup` (full quotidien + incrémental toutes les 4h).

#### RabbitMQ Cluster

- **3 nœuds**, quorum queues (protocole Raft, remplaçant les mirrored queues dépréciées).
- **Quorum** : 2/3 nœuds. Tolérance : 1 panne.
- **Dimensionnement critique** : 8 Go RAM par nœud, disques NVMe pour la persistance (risque RT-16 identifié comme cause n°1 de dégradation OpenStack en production).

#### OVN HA

- OVN Northbound et Southbound DB en cluster 3 nœuds (Raft) sur les contrôleurs.
- 2 Gateway Chassis (nœuds réseau) avec failover BFD pour le trafic SNAT et provider.
- Routage distribué natif sur chaque hyperviseur (pas de dépendance à un nœud réseau pour le trafic Est-Ouest).

#### Ceph HA

- **3 MON** (Paxos, quorum 2/3) sur les contrôleurs.
- **2 MGR** (actif/standby) sur les contrôleurs.
- **30 OSD** répartis sur 5 nœuds avec réplication ×3 : tolérance à la perte d'un nœud OSD complet.
- Auto-healing : reconstruction automatique après panne d'un OSD (minutes sur NVMe all-flash).

#### Memcached

- 3 instances indépendantes (pas de clustering natif).
- Résilience assurée par le fait que les clients OpenStack essaient plusieurs instances.

### 7.3 Matrice de tolérance aux pannes

| Composant | Nœuds | Quorum | Tolérance | Impact perte 1 nœud |
|---|---|---|---|---|
| HAProxy/Keepalived | 3 | VRRP | 2 pannes | Bascule VIP en 3-10s, transparent |
| MariaDB Galera | 3 | 2/3 | 1 panne | Quorum maintenu, tolérance réduite à 0 |
| RabbitMQ | 3 | 2/3 | 1 panne | Quorum maintenu, tolérance réduite à 0 |
| OVN NB/SB DB | 3 | 2/3 | 1 panne | Quorum maintenu |
| Ceph MON | 3 | 2/3 | 1 panne | Quorum maintenu |
| Ceph OSD | 30 (5 nœuds) | N/A | 1 nœud OSD | HEALTH_WARN, rebalancing, -6 OSD |
| Compute | 10 | N/A | N pannes | Perte 10% capacité par nœud, évacuation VMs |

---

## 8. Observabilité

### 8.1 Stack de monitoring

La stack de monitoring native Kayobe (ADR-005) couvre les 3 piliers de l'observabilité :

| Pilier | Outil | Fonction |
|---|---|---|
| **Métriques** | Prometheus + Alertmanager | Collecte de métriques (séries temporelles), alerting |
| **Logs** | OpenSearch + OpenSearch Dashboards | Centralisation des logs, audit trail, recherche, ILM |
| **Visualisation** | Grafana | Dashboards de supervision, corrélation métriques |

### 8.2 Exporters et couverture

| Exporter | Métriques collectées |
|---|---|
| `node_exporter` | CPU, RAM, disque, réseau de chaque nœud |
| `ceph_exporter` | État du cluster, IOPS, latence, PG, OSD, utilisation pools |
| `openstack-exporter` | État des services Nova, Neutron, Cinder, Keystone |
| `haproxy_exporter` | Statistiques de load balancing, backends, connexions |
| `rabbitmq_exporter` | Queue depth, message rate, fd usage, memory alarm |
| `mysqld_exporter` | Statistiques MariaDB Galera, wsrep, réplication |
| `blackbox_exporter` | Probes HTTP/HTTPS, vérification certificats TLS |

### 8.3 Alerting

L'alerting est organisé en 3 niveaux de sévérité avec escalade vers l'ITSM corporate :

| Sévérité | Exemples d'alertes | Canal |
|---|---|---|
| **Critique** | Galera cluster size < 2, Vault sealed, Ceph HEALTH_ERR, échec backup | Webhook → ITSM (P1), PagerDuty, SMS |
| **Warning** | Certificat < 30j, RabbitMQ queue > 5K, Ceph HEALTH_WARN | Email, Slack |
| **Info** | Upgrade disponible, maintenance planifiée | Email |

### 8.4 Rétention des données d'observabilité

| Type | Rétention | Justification |
|---|---|---|
| Métriques Prometheus (court terme) | 90 jours | Capacity planning, debug |
| Métriques Thanos (long terme) | 2 ans | Tendances, SLA |
| Logs applicatifs (OpenSearch) | 12 mois | Exploitation, conformité HDS |
| Logs d'audit Keystone (CADF) | 5 ans | Audit trail HDS |
| Logs système (auditd) | 12 mois | Sécurité, forensic |

### 8.5 Export vers le SIEM

Les logs et événements de sécurité sont exportés vers le SIEM d'entreprise (Splunk, QRadar, Elastic Security) via syslog TLS ou webhook. Sources exportées : Keystone CADF, auditd, OVN ACL logs, HAProxy access logs, Vault audit log, alertes Suricata.

---

## 9. Intégration SI

### 9.1 Annuaire d'entreprise (LDAP/AD)

**Keystone federation OIDC** avec un IdP corporate (Keycloak ou ADFS). Les utilisateurs s'authentifient via le SSO corporate. Les groupes AD sont mappés dynamiquement aux projets et rôles Keystone à chaque connexion.

| Groupe AD | Projet Keystone | Rôle |
|---|---|---|
| `GG_Cloud_Platform_Admins` | tous | `admin` |
| `GG_Cloud_Projet_<X>_Member` | `projet-<X>` | `member` |
| `GG_Cloud_Projet_<X>_Reader` | `projet-<X>` | `reader` |

### 9.2 DNS

**Architecture split-horizon** :
- Délégation de la zone `cloud.corp.example.com` depuis le DNS corporate vers les serveurs DNS cloud (Designate ou BIND sur VMs d'infrastructure).
- Enregistrements API (api, horizon, identity) pointant vers la VIP externe.
- **Designate** (DNS-as-a-Service) pour la gestion self-service des zones DNS tenant et la création automatique d'enregistrements lors du boot des VMs.

### 9.3 SIEM

Export des logs de sécurité vers le SIEM d'entreprise (exigence HDS/ISO 27001) via OpenSearch → syslog TLS. Événements exportés : authentification Keystone, modifications de security groups, alertes Ceph, auditd, Vault audit log.

### 9.4 CI/CD

Intégration avec les pipelines CI/CD existants :
- **Terraform** (provider OpenStack) pour le provisioning IaC des ressources cloud.
- **Packer** pour la construction d'images Glance hardened dans le pipeline CI.
- **Application credentials** Keystone pour l'authentification des pipelines (pas de login/mot de passe utilisateur).
- State Terraform stocké dans le backend GitLab ou dans un bucket S3 Ceph RGW.

### 9.5 Backup enterprise

Architecture de backup à 3 couches :
1. **Couche 1 — Protection Ceph native** : Réplication ×3, auto-healing, RBD mirroring (PRA).
2. **Couche 2 — Backup OpenStack natif** : Cinder backup → pool `backups`, MariaDB mariabackup (cron), Vault snapshot, configuration Git.
3. **Couche 3 — Backup enterprise** : Veeam / Commvault pour l'externalisation off-site et la rétention longue durée (HDS : 1-10 ans).

### 9.6 Réseau corporate

- Firewall périmétrique (Palo Alto/Fortinet) entre le réseau corporate et la Zone 3.
- BGP peering entre les spines et le routeur corporate pour l'annonce des préfixes cloud.
- Accès des VMs au réseau corporate via les provider networks (VLAN 200-299).
- Proxy HTTP/HTTPS d'entreprise pour l'accès Internet des VMs (injection via cloud-init).

---

## 10. PRA/PCA

### 10.1 Stratégie retenue : Pilot Light (ADR-007)

La stratégie PRA retenue est le **Pilot Light** avec un plan d'implémentation progressif :

| Phase | Échéance | Stratégie | RPO | RTO |
|---|---|---|---|---|
| Phase 1 | J0 | Backup + Restore | 1-24h | 4-48h |
| Phase 2 | M+3 | **Pilot Light** (RBD mirroring) | **1-15 min** | **1-4h** |
| Phase 3 | M+12 (si requis) | Active-Passive (évaluation) | Secondes | Minutes |

### 10.2 Architecture Pilot Light

```
Site primaire (actif)                  Site secondaire (pilot light)
┌─────────────────┐                   ┌─────────────────────────┐
│ 3 Controllers   │                   │ 3 Controllers (standby) │
│ 10 Compute      │ ──RBD mirror───→  │ 0 Compute (à provision. │
│ 5 Ceph OSD      │   (snapshot-      │   en cas d'activation)  │
│ 2 Network       │    based)         │ 3 Ceph OSD (réplica)    │
│ 1 Seed          │ ──DB repl.─────→  │ 1 Seed                  │
└─────────────────┘   (MariaDB        └─────────────────────────┘
                       async)
```

### 10.3 Ceph RBD mirroring

- **Mode** : snapshot-based (réplication périodique basée sur des snapshots différentiels).
- **RPO** : 1-15 minutes (configurable).
- **Pools mirrorés** : `volumes`, `images`.
- **Daemon** : `rbd-mirror` déployé sur le site secondaire.

### 10.4 Procédure de bascule

1. Détection du sinistre (monitoring / escalade)
2. Promotion des images RBD mirrorées en primary (`rbd mirror image promote`)
3. Démarrage des contrôleurs secondaires
4. Restauration MariaDB depuis la réplication async
5. Provisioning de nœuds compute via Kayobe sur le site secondaire
6. Basculement DNS/VIP vers le site secondaire
7. Validation fonctionnelle

### 10.5 Exigences réseau inter-sites

- Bande passante : 1-10 Gbps (selon le volume d'écritures)
- Latence : < 50 ms RTT (RBD mirror async)
- Chiffrement : IPsec ou WireGuard sur le lien inter-sites
- Redondance : 2 liens physiques distincts (opérateurs différents)

### 10.6 Sauvegarde et rétention

| Composant | Méthode | Fréquence | RPO | Rétention |
|---|---|---|---|---|
| MariaDB Galera | mariabackup (full + incrémental) | Full quotidien, incr. 4h | 4h | 30j (RGPD), 12 mois (HDS) |
| Volumes Cinder | RBD snapshots + cinder-backup | Snapshot quotidien, backup hebdo | 24h | 30j snap, 90j backup |
| Images Glance | RBD snapshots | Hebdomadaire | 7j | Illimitée |
| Configuration Kayobe | Git | Chaque commit | 0 | Illimitée |
| Secrets Vault | Snapshot Raft | Quotidien | 24h | 90j |
| Logs OpenSearch | Snapshot index → RGW | Quotidien | 24h | 12 mois (HDS) |

---

## 11. Références aux diagrammes

Les diagrammes Mermaid suivants complètent ce HLD et fournissent des vues détaillées de l'architecture :

| Diagramme | Fichier | Description |
|---|---|---|
| **C4 Contexte** | [diagrammes/c4-contexte.mmd](../diagrammes/c4-contexte.mmd) | Vue de contexte du cloud privé dans le SI — acteurs, systèmes externes, flux d'intégration |
| **C4 Conteneurs** | [diagrammes/c4-conteneurs.mmd](../diagrammes/c4-conteneurs.mmd) | Vue détaillée des services internes du cloud — services OpenStack, infrastructure, interactions |
| **Infrastructure physique** | [diagrammes/infra-physique.mmd](../diagrammes/infra-physique.mmd) | Topologie des 21 nœuds, fabric leaf-spine, répartition sur les leaves, VLANs |
| **Réseau VLANs** | [diagrammes/reseau-vlans.mmd](../diagrammes/reseau-vlans.mmd) | Segmentation réseau, zones de confiance, connectivité par type de nœud |
| **Flux de données** | [diagrammes/flux-donnees.mmd](../diagrammes/flux-donnees.mmd) | Parcours des données entre les couches API, compute, stockage, sécurité, monitoring |
| **Flux de déploiement** | [diagrammes/flux-deploiement.mmd](../diagrammes/flux-deploiement.mmd) | Workflow Kayobe complet — du bootstrap au déploiement des services OpenStack |
| **Architecture HA** | [diagrammes/flux-ha.mmd](../diagrammes/flux-ha.mmd) | Patterns de haute disponibilité — HAProxy/Keepalived, Galera, RabbitMQ, OVN, Ceph |

---

## 12. Références aux ADR

Les décisions d'architecture suivantes sont formalisées dans des ADR (Architecture Decision Records) et constituent le socle de ce HLD :

| ADR | Décision | Statut |
|---|---|---|
| [ADR-001](../adr/adr-001-backend-reseau-ovn.md) | **OVN** comme backend réseau SDN | Accepté |
| [ADR-002](../adr/adr-002-stockage-ceph-all-flash.md) | **Ceph all-flash NVMe** comme backend stockage unifié | Accepté |
| [ADR-003](../adr/adr-003-os-rocky-linux-9.md) | **Rocky Linux 9** comme OS hôte (SELinux enforcing, CIS Level 2) | Accepté |
| [ADR-004](../adr/adr-004-secrets-barbican-vault.md) | **Barbican + HashiCorp Vault** pour la gestion des secrets et PKI | Accepté |
| [ADR-005](../adr/adr-005-monitoring-prometheus-opensearch.md) | **Prometheus + Grafana + OpenSearch** pour le monitoring (natif Kayobe) | Accepté |
| [ADR-006](../adr/adr-006-topologie-leaf-spine.md) | **Topologie leaf-spine** pour le réseau physique | Accepté |
| [ADR-007](../adr/adr-007-pra-pilot-light.md) | **Pilot Light** (RBD mirroring) comme stratégie PRA | Accepté |
| [ADR-008](../adr/adr-008-deploiement-multi-env.md) | **Multi-environment** Kayobe (staging + production) | Accepté |

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/hld/hld.md"
summary: "HLD complet en 12 sections couvrant l'architecture logique (services OpenStack, interactions, dépendances), physique (21 nœuds, leaf-spine), réseau (OVN, 9 VLANs, 4 zones de confiance, VIPs HAProxy, BGP), stockage (Ceph all-flash NVMe, pools, CRUSH map, chiffrement double couche), sécurité (défense en profondeur 6 couches, TLS everywhere, Vault PKI, RBAC, conformité HDS/RGPD), HA (Galera, RabbitMQ quorum queues, OVN HA, Ceph), observabilité (Prometheus+Grafana+OpenSearch, alerting 3 niveaux), intégration SI (LDAP/OIDC, DNS, SIEM, CI/CD, backup, réseau corporate), PRA Pilot Light (RPO 1-15 min, RTO 1-4h, RBD mirroring). Références aux 7 diagrammes Mermaid et 8 ADR."
alerts:
  - "Le budget CAPEX total est estimé à 725K€-1.15M€ — validation DSI requise"
  - "La certification HDS prend 6-12 mois — engager l'organisme certificateur immédiatement (risque RC-01, score 15/25)"
  - "La pénurie de compétences Kayobe/Kolla est le risque n°1 du projet (RO-01, score 16/25) — plan de recrutement/formation critique"
  - "RabbitMQ est le goulot d'étranglement n°1 d'OpenStack en production (RT-16) — dimensionner 8 Go RAM/nœud et activer les quorum queues"
  - "L'AIPD (Analyse d'Impact RGPD) est obligatoire avant mise en production des workloads HDS (RC-04)"
```
