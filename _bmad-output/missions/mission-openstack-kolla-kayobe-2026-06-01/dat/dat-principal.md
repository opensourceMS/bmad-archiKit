---
title: "Dossier d'Architecture Technique (DAT)"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-dat-writer"
version: "1.0"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - note-cadrage/note-cadrage.md
  - hld/hld.md
  - lld/lld.md
  - risques/analyse-risques.md
  - plan-transformation/plan-transformation.md
  - adr/index.md
  - diagrammes/index.md
  - analyses/contexte-metier.md
  - analyses/securite.md
  - analyses/integration.md
  - analyses/donnees.md
  - analyses/options-solution.md
  - analyses/options-cloud-infra.md
---

# Dossier d'Architecture Technique (DAT)

## Cloud Privé OpenStack Kolla-Ansible / Kayobe

**Version** : 1.0
**Date** : 01/06/2026
**Classification** : Confidentiel — Diffusion restreinte
**Statut** : Soumis pour validation

---

## Table des matières

1. [Page de garde](#1-page-de-garde)
2. [Introduction](#2-introduction)
3. [Contexte et cadrage](#3-contexte-et-cadrage)
4. [Architecture applicative](#4-architecture-applicative)
5. [Architecture technique](#5-architecture-technique)
6. [Architecture réseau](#6-architecture-réseau)
7. [Architecture stockage](#7-architecture-stockage)
8. [Architecture sécurité](#8-architecture-sécurité)
9. [Haute disponibilité](#9-haute-disponibilité)
10. [Observabilité](#10-observabilité)
11. [Intégration SI](#11-intégration-si)
12. [PRA / PCA](#12-pra--pca)
13. [Conformité réglementaire](#13-conformité-réglementaire)
14. [Synthèse des décisions d'architecture (ADR)](#14-synthèse-des-décisions-darchitecture-adr)
15. [Risques](#15-risques)
16. [Plan de déploiement](#16-plan-de-déploiement)
17. [Annexes](#17-annexes)

---

## 1. Page de garde

| | |
|---|---|
| **Projet** | Cloud privé OpenStack — IaaS entreprise |
| **Type de déploiement** | Greenfield, bare-metal, 21 nœuds |
| **Technologies** | OpenStack (Kolla-Ansible / Kayobe), Rocky Linux 9, OVN, Ceph all-flash NVMe |
| **Conformité** | RGPD, HDS (activités 1-6), ISO 27001, NIS2 |
| **Commanditaire** | DSI / Direction Infrastructure |
| **Budget CAPEX estimé** | 725 K€ — 1,15 M€ |
| **Durée projet** | 14 mois (M0 → M14) |

### Historique des versions

| Version | Date | Auteur | Modifications |
|---|---|---|---|
| 1.0 | 01/06/2026 | samourai-dat-writer | Création initiale — synthèse de l'ensemble des livrables d'architecture |

### Approbations

| Rôle | Nom | Date | Visa |
|---|---|---|---|
| Architecte Infrastructure | | | |
| RSSI | | | |
| DSI / Sponsor | | | |
| DPO | | | |

### Documents de référence

Ce DAT constitue le document de synthèse capstone. Il s'appuie sur les livrables suivants et y renvoie systématiquement par des références croisées relatives :

| Document | Chemin relatif | Description |
|---|---|---|
| Note de cadrage | [note-cadrage/note-cadrage.md](../note-cadrage/note-cadrage.md) | Cadrage projet, périmètre, budget, gouvernance, objectifs SMART |
| High Level Design (HLD) | [hld/hld.md](../hld/hld.md) | Architecture cible en 12 sections (logique, physique, réseau, stockage, sécurité, HA, observabilité, intégration, PRA) |
| Low Level Design (LLD) | [lld/lld.md](../lld/lld.md) | Configurations détaillées (hardware, réseau, Kayobe, Ceph, sécurité, monitoring) |
| Analyse des risques | [risques/analyse-risques.md](../risques/analyse-risques.md) | Matrice des risques (probabilité × impact), plans de mitigation |
| Plan de transformation | [plan-transformation/plan-transformation.md](../plan-transformation/plan-transformation.md) | 8 phases sur 14 mois, jalons, RACI, dépendances |
| Index des ADR | [adr/index.md](../adr/index.md) | 8 Architecture Decision Records |
| Index des diagrammes | [diagrammes/index.md](../diagrammes/index.md) | 7 diagrammes Mermaid (C4, infra, réseau, flux, HA) |
| Analyses | [analyses/](../analyses/) | 6 analyses (contexte métier, options solution/cloud, sécurité, intégration, données) |

---

## 2. Introduction

### 2.1 Objet du document

Le présent Dossier d'Architecture Technique (DAT) constitue le **document de synthèse capstone** pour le projet de déploiement d'un cloud privé OpenStack en mode greenfield. Il consolide l'ensemble des livrables d'architecture (analyses, ADR, HLD, LLD, risques, plan de transformation) en un document unique destiné aux instances de validation (comité d'architecture, RSSI, DSI).

Ce DAT ne duplique pas le contenu des livrables détaillés. Il en fournit une **vue consolidée et synthétique** avec des renvois systématiques vers les documents sources pour les détails opérationnels.

### 2.2 Périmètre

- **Plateforme** : Cloud privé IaaS OpenStack, 21 nœuds bare-metal de production
- **Déploiement** : Kolla-Ansible orchestré par Kayobe, Infrastructure-as-Code (Git)
- **Conformité** : RGPD, HDS (Hébergement de Données de Santé), ISO 27001, NIS2
- **Environnements** : Staging (3 nœuds 3-in-1) + Production (21 nœuds)

### 2.3 Lectorat cible

| Rôle | Usage du DAT |
|---|---|
| Comité d'architecture | Validation des choix techniques et de leur cohérence |
| RSSI / DPO | Validation sécurité, conformité RGPD/HDS |
| DSI / Sponsor | Arbitrage budgétaire, validation stratégique |
| Équipe Cloud / DevOps | Référence architecturale pour le build |
| Auditeurs HDS / ISO 27001 | Preuve de conception conforme |

---

## 3. Contexte et cadrage

> Référence détaillée : [note-cadrage/note-cadrage.md](../note-cadrage/note-cadrage.md) · [analyses/contexte-metier.md](../analyses/contexte-metier.md)

### 3.1 Contexte métier

L'entreprise opère un SI dont l'infrastructure repose sur des serveurs physiques dédiés par application, avec un faible taux de mutualisation et une agilité insuffisante. Le time-to-market pour la mise à disposition d'environnements est incompatible avec les objectifs de transformation numérique. L'entreprise traite ou est susceptible de traiter des **données de santé**, imposant la conformité HDS et RGPD.

### 3.2 Enjeux stratégiques

| Enjeu | Description |
|---|---|
| **Souveraineté** | Maîtrise complète de l'hébergement on-premise. Immunité au Cloud Act / FISA. |
| **Agilité SI** | Provisioning en self-service via APIs OpenStack (de semaines à minutes). |
| **Rationalisation des coûts** | Passage de CAPEX rigide (serveurs dédiés) à ressources partagées avec facturation interne. |
| **Conformité réglementaire** | Certification HDS (activités 1-6), RGPD, anticipation NIS2. |
| **Standardisation** | Uniformisation des environnements via templates et APIs OpenStack. |
| **Réversibilité** | Standard ouvert, pas de vendor lock-in. |

### 3.3 Objectifs SMART

Le projet définit 5 objectifs SMART avec des échéances de M+6 à M+14, détaillés dans la [note de cadrage §3](../note-cadrage/note-cadrage.md). Les objectifs clés :

- **O1** : Cloud privé HA opérationnel (21 nœuds, SLA 99,9%) — **M+6**
- **O2** : Conformité sécuritaire HDS/RGPD complète — **M+8**
- **O3** : Intégration SI corporate validée — **M+6**
- **O4** : PRA Pilot Light opérationnel (RPO < 15 min, RTO < 4h) — **M+8**
- **O5** : Certification HDS obtenue — **M+14**

### 3.4 Contraintes

- HA obligatoire (3 contrôleurs, quorum impair, 0 SPOF)
- Double conformité RGPD + HDS (TLS partout, chiffrement au repos, audit trail complet)
- Infrastructure-as-Code intégrale (Kayobe/Ansible, Git, auditabilité HDS)
- Compétences OpenStack/Kayobe/Ceph/OVN requises (plan de formation nécessaire)

---

## 4. Architecture applicative

> Référence détaillée : [hld/hld.md §2](../hld/hld.md) · Diagramme : [c4-conteneurs.mmd](../diagrammes/c4-conteneurs.mmd)

### 4.1 Services OpenStack déployés

La plateforme déploie les services OpenStack suivants en conteneurs Docker via Kolla-Ansible :

| Service | Fonction |
|---|---|
| **Keystone** | Identité, RBAC, tokens Fernet, fédération OIDC |
| **Nova** | Compute (KVM/libvirt), scheduling sur 10 hyperviseurs |
| **Neutron / OVN** | SDN — overlay Geneve, security groups, routage distribué |
| **Cinder** | Stockage bloc, backend Ceph RBD, chiffrement LUKS/Barbican |
| **Glance** | Images OS, backend Ceph RBD, cloning COW |
| **Heat** | Orchestration IaC via templates HOT |
| **Horizon** | Dashboard web d'administration et self-service |
| **Barbican** | Gestion des secrets et clés de chiffrement, backend Vault |
| **Designate** | DNS-as-a-Service, enregistrements automatiques |

### 4.2 Services d'infrastructure

| Service | Déploiement |
|---|---|
| **MariaDB Galera** | Cluster 3 nœuds, réplication synchrone multi-master |
| **RabbitMQ** | Cluster 3 nœuds, quorum queues (Raft) |
| **Memcached** | 3 instances, cache tokens Keystone |
| **HAProxy + Keepalived** | VIP interne (10.0.110.100) + VIP externe (172.16.120.100) |
| **Ceph** | 5 nœuds OSD all-flash NVMe, 3 MON, 2 MGR |
| **HashiCorp Vault** | Cluster HA 3 nœuds (Raft), PKI automatisée |

### 4.3 Flux applicatifs principaux

Les flux d'interaction entre services sont documentés dans le [HLD §2.3](../hld/hld.md) et le diagramme [flux-donnees.mmd](../diagrammes/flux-donnees.mmd). Les flux critiques :

1. **Authentification** : Utilisateur → HAProxy (VIP) → Keystone → Token Fernet → validation par chaque service
2. **Création d'instance** : Nova API → Keystone (auth) → Neutron/OVN (port réseau) → Glance (image Ceph) → scheduler → nova-compute (KVM) → ovn-controller (flows OVS)
3. **Stockage chiffré** : Cinder → volume RBD → Barbican (clé AES-256) → Vault → nova-compute (dm-crypt)
4. **Messaging** : Tous les services communiquent via RabbitMQ (AMQPS) ; état persisté dans MariaDB Galera (TLS)

### 4.4 Dépendances critiques

Keystone, MariaDB Galera et RabbitMQ constituent le **triangle de dépendances critiques** dont la panne affecte l'ensemble de la plateforme. Leur haute disponibilité est traitée en [section 9](#9-haute-disponibilité).

---

## 5. Architecture technique

> Référence détaillée : [hld/hld.md §3](../hld/hld.md) · [lld/lld.md §1](../lld/lld.md) · Diagramme : [infra-physique.mmd](../diagrammes/infra-physique.mmd)

### 5.1 Topologie des nœuds (production — 21 nœuds)

| Rôle | Qté | CPU | RAM | Stockage | NIC |
|---|---|---|---|---|---|
| **Seed** | 1 | 12C/24T | 32 Go | 2× 480 Go SSD RAID1 | 2× 10 GbE + IPMI |
| **Contrôleur** | 3 | 52C/104T | 192 Go | 2× 480 Go RAID1 (OS) + 2× 960 Go RAID1 (Docker) | 4× 25 GbE + IPMI |
| **Compute** | 10 | 112C/224T (2× Xeon Sapphire Rapids 56C) | 512 Go | 2× 480 Go RAID1 (OS) + 2× 3.84 To NVMe | 4× 25 GbE + IPMI |
| **Ceph OSD** | 5 | 32C/64T | 128 Go | 2× 480 Go RAID1 (OS) + 6× 7.68 To NVMe + 2× 800 Go NVMe (WAL/DB) | 4× 25 GbE + IPMI |
| **Réseau** | 2 | 16C/32T | 64 Go | 2× 480 Go SSD RAID1 | 6× 25 GbE + IPMI |

Les spécifications détaillées par nœud (partitionnement LVM, options de montage, layout RAID, références matérielles) sont documentées dans le [LLD §1](../lld/lld.md).

### 5.2 Réseau physique leaf-spine

La topologie leaf-spine (cf. [ADR-006](../adr/adr-006-topologie-leaf-spine.md)) fournit une bande passante non-bloquante et une latence uniforme (~2-5 µs) :

- **2 switches spine** : 32 ports 100 GbE chacun
- **3-4 switches leaf** : 48 ports 25 GbE + 6 uplinks 100 GbE
- **BGP ECMP** entre les couches spine et leaf
- **Résilience** : perte d'un spine = dégradation de bande passante sans perte de connectivité
- **Scalabilité** : extensible de 21 à 200+ nœuds par ajout de leaves

Les contrôleurs sont répartis sur au moins 2 leaves différents pour protéger le quorum. La topologie détaillée est illustrée dans le [HLD §3.2](../hld/hld.md) et le diagramme [infra-physique.mmd](../diagrammes/infra-physique.mmd).

### 5.3 Environnement staging

Un environnement staging de 3 nœuds « 3-in-1 » (contrôleur + compute + OSD) est déployé en parallèle de la production (cf. [ADR-008](../adr/adr-008-deploiement-multi-env.md)). Il sert de banc de validation pour les changements Kayobe avant promotion en production. Budget estimé : 30-50 K€.

### 5.4 Budget matériel

| Poste | Estimation |
|---|---|
| Serveurs (21 nœuds production) | 400-600 K€ |
| Réseau leaf-spine | 80-150 K€ |
| Médias Ceph NVMe | 45-55 K€ |
| Staging (3 nœuds) | 30-50 K€ |
| PRA Pilot Light (site secondaire) | 150-250 K€ |
| Câblage, racks, alimentation | 20-40 K€ |
| **Total CAPEX** | **725 K€ — 1,15 M€** |

Détails dans la [note de cadrage §6](../note-cadrage/note-cadrage.md).

---

## 6. Architecture réseau

> Référence détaillée : [hld/hld.md §4](../hld/hld.md) · [lld/lld.md §2](../lld/lld.md) · Diagrammes : [reseau-vlans.mmd](../diagrammes/reseau-vlans.mmd) · [infra-physique.mmd](../diagrammes/infra-physique.mmd)

### 6.1 OVN — Backend SDN

OVN (Open Virtual Network) est le backend SDN retenu (cf. [ADR-001](../adr/adr-001-backend-reseau-ovn.md)). Capacités architecturales :

- **Routage distribué** : trafic Est-Ouest routé localement sur chaque hyperviseur (ovn-controller)
- **DHCP distribué** : intégré dans ovn-controller (pas de neutron-dhcp-agent)
- **Security groups** : ACL OVN optimisées et auditables via la Southbound DB
- **Floating IP distribuées** : trafic Nord-Sud avec floating IP routé localement
- **HA** : OVN NB/SB DB en cluster Raft (3 nœuds), 2 Gateway Chassis avec failover BFD

### 6.2 Segmentation réseau — 4 zones de confiance, 9 VLANs

| Zone | VLAN | Réseau | Fonction | MTU |
|---|---|---|---|---|
| **Zone 0 — OOB** | 10 | 10.0.10.0/24 | IPMI/BMC — isolé physiquement | 1500 |
| **Zone 1 — Management** | 100 | 10.0.100.0/24 | Administration SSH, Ansible, Kayobe | 1500 |
| | 110 | 10.0.110.0/24 | API interne — VIP 10.0.110.100 | 1500 |
| | 141 | 10.0.141.0/24 | Ceph cluster (réplication inter-OSD) | 9000 |
| **Zone 2 — Données** | 130 | 10.0.130.0/24 | Tunnel overlay Geneve/VXLAN | 9000 |
| | 140 | 10.0.140.0/24 | Ceph public (client-OSD) | 9000 |
| **Zone 3 — Exposition** | 120 | 172.16.120.0/24 | API externe — VIP 172.16.120.100 | 1500 |
| | 200-299 | 172.16.200.0/22 | Provider networks | 1500 |
| | 300 | 172.16.100.0/24 | Pool floating IP | 1500 |

Les jumbo frames (MTU 9000) sont activées sur les réseaux de données (Ceph, overlay) pour optimiser les performances. La configuration réseau détaillée (bonding LACP, bridges OVS, allocation par nœud) est dans le [LLD §2](../lld/lld.md).

### 6.3 VIPs et load balancing

| VIP | Adresse | VLAN | Fonction |
|---|---|---|---|
| VIP interne | 10.0.110.100 | 110 | APIs internes inter-services |
| VIP externe | 172.16.120.100 | 120 | APIs publiques (Horizon, CLI, Terraform) |

HAProxy en mode actif/passif sur les 3 contrôleurs, failover VIP via Keepalived/VRRP (3-10 secondes).

### 6.4 Connectivité corporate

- **BGP peering** (AS 65100) entre les spines et le routeur/firewall corporate pour l'annonce des préfixes floating IP et provider networks
- **Firewall périmétrique** (Palo Alto/Fortinet) entre le réseau corporate et la Zone 3
- Authentification MD5 et BFD activés sur les sessions BGP

---

## 7. Architecture stockage

> Référence détaillée : [hld/hld.md §5](../hld/hld.md) · [lld/lld.md §4](../lld/lld.md) · [ADR-002](../adr/adr-002-stockage-ceph-all-flash.md)

### 7.1 Cluster Ceph all-flash NVMe

| Composant | Quantité | Localisation |
|---|---|---|
| Ceph MON | 3 | Contrôleurs (ctrl-01..03) |
| Ceph MGR | 2 (actif/standby) | Contrôleurs (ctrl-01, ctrl-02) |
| Ceph OSD | 30 (6 par nœud × 5 nœuds) | Nœuds OSD dédiés (osd-01..05) |
| RGW (optionnel) | 2 | Contrôleurs |

**Capacité** : 230 To brut → **~75 To utile** (réplication ×3) ou ~150 To (EC 4+2).

### 7.2 Design des pools

| Pool | Usage | Protection | Cas d'usage |
|---|---|---|---|
| `volumes` | Cinder | Réplication ×3 | Volumes persistants, IOPS critiques |
| `volumes-ec` | Cinder cold | EC 4+2 | Archivage, ratio stockage optimisé |
| `images` | Glance | Réplication ×3 | Images OS, COW cloning |
| `vms` | Nova éphémère | Réplication ×3 | IOPS élevés |
| `backups` | Cinder-backup | EC 4+2 | Write-once |
| `default.rgw.*` | RGW S3/Swift | EC 4+2 | Object storage |

### 7.3 CRUSH map et failure domains

Règles CRUSH avec failure domain `host` (extensible à `rack`). Réplication ×3 : chaque réplica sur un hôte différent. EC 4+2 : chunks distribués sur 6 hôtes distincts, tolérance 2 pannes simultanées. Détails dans le [HLD §5.3](../hld/hld.md).

### 7.4 Chiffrement au repos — double couche

Défense en profondeur sur 2 couches :

1. **Couche OSD** : dm-crypt/LUKS sur tous les NVMe (`dmcrypt: true` dans ceph-ansible) — protection contre le vol physique
2. **Couche volume** : LUKS + Barbican (AES-XTS-Plain64, clé AES-256) pour les volumes contenant des données HDS/RGPD — chiffrement front-end côté hyperviseur

### 7.5 QoS et performances attendues

- **mClock scheduler** profil `high_client_ops` (priorisation I/O client sur recovery)
- **Cinder QoS specs** (IOPS min/max, bandwidth) par volume type
- Latence : 0.5-2 ms lecture, 1-5 ms écriture
- IOPS agrégés : 1-3M côté client

---

## 8. Architecture sécurité

> Référence détaillée : [hld/hld.md §6](../hld/hld.md) · [lld/lld.md §5](../lld/lld.md) · [analyses/securite.md](../analyses/securite.md) · [ADR-004](../adr/adr-004-secrets-barbican-vault.md)

### 8.1 Modèle de défense en profondeur — 6 couches

| Couche | Contrôles clés |
|---|---|
| **Physique** | Datacenter sécurisé, racks verrouillés, IPMI isolé (VLAN 10), destruction certifiée des supports |
| **Réseau** | 4 zones de confiance, firewall périmétrique, micro-segmentation OVN, Suricata IDS |
| **Hôte (OS)** | Rocky Linux 9 ([ADR-003](../adr/adr-003-os-rocky-linux-9.md)), SELinux enforcing, CIS Benchmark Level 2, auditd, AIDE, Fail2ban |
| **Conteneur** | Registry Docker privé (seed), images signées, scan Trivy, capabilities réduites, non-root |
| **Application** | Keystone RBAC scoped, MFA, tokens Fernet, TLS 1.3, rate limiting HAProxy, CADF audit |
| **Données** | Chiffrement au repos double couche (§7.4), TLS en transit everywhere, classification C1-C4, rétention RGPD |

### 8.2 TLS everywhere

Tout le trafic est chiffré — interne comme externe. Aucun trafic en clair entre composants :

- APIs publiques et internes : TLS 1.2/1.3
- MariaDB Galera, RabbitMQ, Ceph messenger v2, Libvirt, OVN NB/SB : TLS
- Configuration Kolla détaillée dans le [LLD §5](../lld/lld.md)

### 8.3 PKI et gestion des secrets (Vault)

Architecture PKI hiérarchique (cf. [ADR-004](../adr/adr-004-secrets-barbican-vault.md)) :

- **Root CA** (offline) : 10 ans, ECDSA P-384
- **Intermediate CA** (online) : 3 ans
- **Certificats leaf** : 90 jours, rotation automatique via API Vault
- **Vault HA** : cluster 3 nœuds, backend Raft, audit logging
- **Barbican** : interface OpenStack standard, backend Vault via plugin `castellan`

### 8.4 RBAC et identités

- Fédération OIDC avec IdP corporate (Keycloak/ADFS) pour SSO et MFA
- Mapping groupes AD → projets Keystone (admins, members, readers)
- Comptes de service : mots de passe 64 caractères, rotation 90 jours, stockés dans Vault
- `enforce_scope` et `enforce_new_defaults` activés

### 8.5 Zones de confiance et filtrage

Principes de filtrage inter-zones :

- **Zone 0 (OOB)** : isolée, accessible uniquement via bastion dédié
- **Zone 1 → Zone 2** : autorisé pour Ceph uniquement (ports 6789, 3300, 6800-7300)
- **Zone 3 → Zone 1** : interdit (aucun accès tenant au management)
- **Internet → Zone 3** : TCP 443 uniquement, via firewall + WAF optionnel

---

## 9. Haute disponibilité

> Référence détaillée : [hld/hld.md §7](../hld/hld.md) · Diagramme : [flux-ha.mmd](../diagrammes/flux-ha.mmd)

### 9.1 Principe

Chaque composant stateful est déployé en cluster avec quorum impair (3 nœuds, tolérance 1 panne). **Aucun Single Point of Failure** à l'exception du seed (non critique en régime établi).

### 9.2 Matrice de tolérance aux pannes

| Composant | Nœuds | Quorum | Tolérance | Impact perte 1 nœud |
|---|---|---|---|---|
| HAProxy / Keepalived | 3 | VRRP | 2 pannes | Bascule VIP 3-10s, transparent |
| MariaDB Galera | 3 | 2/3 | 1 panne | Quorum maintenu, tolérance réduite à 0 |
| RabbitMQ | 3 | 2/3 | 1 panne | Quorum maintenu, tolérance réduite à 0 |
| OVN NB/SB DB | 3 | 2/3 | 1 panne | Quorum maintenu |
| Ceph MON | 3 | 2/3 | 1 panne | Quorum maintenu |
| Ceph OSD | 30 (5 nœuds) | N/A | 1 nœud | HEALTH_WARN, rebalancing ~10-30 min |
| Compute | 10 | N/A | N pannes | -10% capacité par nœud, évacuation VMs |

### 9.3 Points d'attention HA

- **RabbitMQ** est le composant le plus sensible aux problèmes de performance (risque RT-16, score 12/25). Dimensionnement critique : 8 Go RAM par nœud, NVMe pour la persistance des quorum queues.
- **Galera split-brain** : géré par le quorum (partition minoritaire → état non-primaire). Risque RT-03 (score 10/25).
- **Double panne Ceph** (2 nœuds OSD simultanés) : scénario rare mais catastrophique. Risque RT-05 (score 5/25).

---

## 10. Observabilité

> Référence détaillée : [hld/hld.md §8](../hld/hld.md) · [lld/lld.md §6](../lld/lld.md) · [ADR-005](../adr/adr-005-monitoring-prometheus-opensearch.md)

### 10.1 Stack de monitoring — 3 piliers

| Pilier | Outil | Fonction |
|---|---|---|
| **Métriques** | Prometheus + Alertmanager | Séries temporelles, alerting |
| **Logs** | OpenSearch + Dashboards | Centralisation, audit trail, ILM |
| **Visualisation** | Grafana | Dashboards, corrélation métriques |

### 10.2 Couverture

7 exporters Prometheus couvrent l'ensemble du stack : `node_exporter`, `ceph_exporter`, `openstack-exporter`, `haproxy_exporter`, `rabbitmq_exporter`, `mysqld_exporter`, `blackbox_exporter`. Détails dans le [HLD §8.2](../hld/hld.md).

### 10.3 Alerting — 3 niveaux de sévérité

| Sévérité | Exemples | Canal |
|---|---|---|
| **Critique** | Galera cluster size < 2, Vault sealed, Ceph HEALTH_ERR | ITSM (P1), PagerDuty, SMS |
| **Warning** | Certificat < 30j, RabbitMQ queue > 5K | Email, Slack |
| **Info** | Upgrade disponible, maintenance planifiée | Email |

### 10.4 Rétention

| Type | Rétention |
|---|---|
| Métriques Prometheus | 90 jours |
| Métriques Thanos (long terme) | 2 ans |
| Logs applicatifs (OpenSearch) | 12 mois |
| Logs d'audit Keystone (CADF) | **5 ans** (exigence HDS) |
| Logs système (auditd) | 12 mois |

### 10.5 Export SIEM

Les logs de sécurité sont exportés vers le SIEM d'entreprise via syslog TLS : Keystone CADF, auditd, OVN ACL logs, HAProxy access logs, Vault audit log, alertes Suricata.

---

## 11. Intégration SI

> Référence détaillée : [hld/hld.md §9](../hld/hld.md) · [analyses/integration.md](../analyses/integration.md)

### 11.1 Points d'intégration

| Système | Protocole | Description |
|---|---|---|
| **Annuaire AD/LDAP** | OIDC (Keycloak/ADFS) | SSO, MFA, mapping groupes → projets Keystone |
| **DNS corporate** | Délégation de zone | `cloud.corp.example.com` → Designate |
| **SIEM** | Syslog TLS | Export logs sécurité (§10.5) |
| **CI/CD** | API OpenStack | Terraform (provider OpenStack), Packer (images Glance) |
| **Backup enterprise** | Agent Veeam/Commvault | Externalisation off-site, rétention longue durée HDS |
| **Réseau corporate** | BGP, firewall | Annonce préfixes cloud, filtrage Zone 3 |
| **ITSM** | Webhook | Escalade alertes Prometheus → ITSM (P1-P4) |

### 11.2 Architecture de backup — 3 couches

1. **Ceph native** : réplication ×3, auto-healing, RBD mirroring PRA
2. **OpenStack natif** : Cinder backup → pool `backups`, MariaDB mariabackup, Vault snapshot, config Git
3. **Enterprise** : Veeam/Commvault pour externalisation et rétention HDS (1-10 ans)

---

## 12. PRA / PCA

> Référence détaillée : [hld/hld.md §10](../hld/hld.md) · [ADR-007](../adr/adr-007-pra-pilot-light.md)

### 12.1 Stratégie retenue : Pilot Light

Implémentation progressive en 3 phases :

| Phase | Échéance | Stratégie | RPO | RTO |
|---|---|---|---|---|
| Phase 1 | J0 | Backup + Restore | 1-24h | 4-48h |
| Phase 2 | M+3 | **Pilot Light** (RBD mirroring) | **1-15 min** | **1-4h** |
| Phase 3 | M+12 (si requis) | Active-Passive (évaluation) | Secondes | Minutes |

### 12.2 Architecture Pilot Light

Le site secondaire maintient une infrastructure minimale (3 contrôleurs standby, 3 OSD réplica, 1 seed). Les données sont répliquées via **Ceph RBD mirroring** (snapshot-based, RPO 1-15 min) sur les pools `volumes` et `images`. Le daemon `rbd-mirror` est déployé sur le site secondaire.

### 12.3 Procédure de bascule

1. Détection du sinistre (monitoring / escalade)
2. Promotion des images RBD mirrorées (`rbd mirror image promote`)
3. Démarrage des contrôleurs secondaires
4. Restauration MariaDB depuis réplication async
5. Provisioning compute via Kayobe sur site secondaire
6. Basculement DNS/VIP
7. Validation fonctionnelle

### 12.4 Exigences inter-sites

- Bande passante : 1-10 Gbps
- Latence : < 50 ms RTT
- Chiffrement : IPsec ou WireGuard
- Redondance : 2 liens physiques (opérateurs différents)

### 12.5 Sauvegarde et rétention

Les fréquences et rétentions par composant sont détaillées dans le [HLD §10.6](../hld/hld.md). Points clés : MariaDB full quotidien + incr. 4h (rétention 12 mois HDS), Cinder snapshots quotidiens (30j), logs d'audit Keystone (5 ans).

---

## 13. Conformité réglementaire

> Référence détaillée : [hld/hld.md §6.6](../hld/hld.md) · [analyses/securite.md](../analyses/securite.md) · [analyses/donnees.md](../analyses/donnees.md)

### 13.1 RGPD

| Exigence | Mesure architecturale |
|---|---|
| Minimisation des données | Classification C1-C4, politiques de rétention par niveau |
| Chiffrement (Art. 32) | Double couche au repos + TLS everywhere en transit |
| Droit à l'effacement (Art. 17) | Destruction cryptographique (suppression clé Barbican) |
| Notification de violation (Art. 33) | Procédure < 72h, classification incidents N1-N4 |
| AIPD (Art. 35) | **Obligatoire avant mise en production des workloads HDS** |
| Registre des traitements (Art. 30) | Maintenu par le DPO avec référence à l'architecture cloud |

### 13.2 HDS (Hébergement de Données de Santé)

| Exigence HDS | Mesure |
|---|---|
| Localisation des données | Cloud privé on-premise, aucun transfert hors France |
| Chiffrement au repos | dm-crypt OSD + LUKS Cinder/Barbican |
| Chiffrement en transit | TLS everywhere |
| Traçabilité des accès | CADF Keystone + auditd + OVN ACL logs → OpenSearch (5 ans) |
| PCA/PRA | Pilot Light + RBD mirroring (§12) |
| Gestion des incidents | Procédure N1-N4, escalade ITSM |
| Audit | Infrastructure-as-Code (Git), logs centralisés, SIEM |

### 13.3 ISO 27001 / NIS2

- ISO 27001 : couvert par les contrôles de sécurité (§8), la gestion des risques (§15) et la traçabilité
- NIS2 : anticipé par les mesures de sécurité réseau, la détection d'incidents (Suricata, SIEM) et la procédure de notification

### 13.4 Certification HDS — calendrier

La certification HDS est planifiée en Phase 7 du plan de transformation (M8 → M14, 24 semaines). Elle nécessite l'engagement d'un organisme certificateur accrédité COFRAC. **Risque RC-01 (score 15/25)** : le processus HDS peut prendre 6-12 mois — engagement immédiat recommandé.

---

## 14. Synthèse des décisions d'architecture (ADR)

> Référence détaillée : [adr/index.md](../adr/index.md)

Les 8 ADR forment un ensemble cohérent de décisions structurantes :

| ADR | Décision | Justification clé |
|---|---|---|
| [ADR-001](../adr/adr-001-backend-reseau-ovn.md) | **OVN** (backend réseau SDN) | Routage distribué natif, intégré Neutron, performance overlay |
| [ADR-002](../adr/adr-002-stockage-ceph-all-flash.md) | **Ceph all-flash NVMe** (stockage unifié) | Latence < 2ms, backend unifié (block, image, objet), réplication ×3 |
| [ADR-003](../adr/adr-003-os-rocky-linux-9.md) | **Rocky Linux 9** (OS hôte) | SELinux enforcing, CIS Level 2, écosystème Kayobe/StackHPC validé |
| [ADR-004](../adr/adr-004-secrets-barbican-vault.md) | **Barbican + Vault** (secrets/PKI) | PKI automatisée, rotation certificats, chiffrement Cinder LUKS |
| [ADR-005](../adr/adr-005-monitoring-prometheus-opensearch.md) | **Prometheus + Grafana + OpenSearch** | Natif Kayobe, on-premise RGPD/HDS, 3 piliers observabilité |
| [ADR-006](../adr/adr-006-topologie-leaf-spine.md) | **Leaf-spine fabric** (réseau physique) | Bande passante uniforme, ECMP, scalabilité, latence ~2-5 µs |
| [ADR-007](../adr/adr-007-pra-pilot-light.md) | **Pilot Light** (PRA) | RPO 1-15 min via RBD mirroring, coût maîtrisé vs active-passive |
| [ADR-008](../adr/adr-008-deploiement-multi-env.md) | **Multi-env staging+prod** (Kayobe) | Exigence HDS/ISO 27001, validation des changements avant production |

### Cohérence inter-ADR

- OVN + leaf-spine (001+006) : le fabric fournit la bande passante nécessaire au trafic overlay Geneve
- Ceph + Rocky Linux 9 (002+003) : combinaison la plus testée dans l'écosystème Kayobe/StackHPC
- Barbican + Vault (004) : PKI émet les certificats TLS pour tous les services ; clés LUKS Cinder
- Prometheus + OpenSearch (005) : données on-premise pour conformité RGPD/HDS
- Pilot Light + Ceph (007+002) : RBD mirroring natif Ceph pour la réplication PRA

---

## 15. Risques

> Référence détaillée : [risques/analyse-risques.md](../risques/analyse-risques.md)

### 15.1 Méthodologie

Évaluation Probabilité (1-5) × Impact (1-5). Seuils : 1-4 (faible), 5-9 (moyen), 10-15 (élevé), 16-25 (critique).

### 15.2 Risques critiques et élevés (score ≥ 10)

| ID | Risque | P × I | Score | Plan de mitigation |
|---|---|---|---|---|
| **RO-01** | Pénurie de compétences Kayobe/Kolla/Ceph/OVN | 4 × 4 | **16** | Recrutement + formation StackHPC, contrat support externe |
| **RC-01** | Retard certification HDS | 3 × 5 | **15** | Engager certificateur COFRAC dès M0 |
| **RT-01** | Panne contrôleur (quorum dégradé) | 3 × 4 | **12** | Spare serveur, monitoring quorum, procédure remplacement < 4h |
| **RT-10** | Échec upgrade OpenStack | 3 × 4 | **12** | Validation staging obligatoire (ADR-008), snapshots pre-upgrade |
| **RT-16** | Goulot RabbitMQ | 4 × 3 | **12** | 8 Go RAM/nœud, quorum queues, monitoring queue depth |
| **RT-03** | Split-brain Galera | 2 × 5 | **10** | Quorum 2/3, réseau dédié management, monitoring wsrep |
| **RT-08** | Panne alimentation/onduleur | 2 × 5 | **10** | UPS dimensionné, double alimentation, arrêt gracieux automatisé |

### 15.3 Synthèse par catégorie

La matrice complète contient ~40 risques répartis en 4 catégories :

- **Techniques** (RT-01 à RT-20) : infrastructure, logiciel, performances
- **Opérationnels** (RO-01 à RO-10) : compétences, processus, MCO
- **Conformité** (RC-01 à RC-06) : HDS, RGPD, audit
- **Projet** (RP-01 à RP-05) : budget, planning, périmètre

Tous les risques de score ≥ 10 disposent d'un plan de mitigation obligatoire documenté dans l'[analyse des risques](../risques/analyse-risques.md).

---

## 16. Plan de déploiement

> Référence détaillée : [plan-transformation/plan-transformation.md](../plan-transformation/plan-transformation.md)

### 16.1 Vue d'ensemble — 8 phases, 14 mois

| Phase | Période | Durée | Description | Jalon |
|---|---|---|---|---|
| **Phase 0** | M0 → M1 | 4 sem. | Préparation (procurement, formation, dépôt Kayobe, AIPD) | J0, J1 |
| **Phase 1** | M1 → M2 | 4 sem. | Infrastructure (rack & stack, seed, fabric leaf-spine) | J2 |
| **Phase 2** | M2 → M3 | 4 sem. | Staging (env. staging OpenStack, workflow Kayobe validé) | J3 |
| **Phase 3** | M3 → M5 | 8 sem. | Production (OpenStack + Ceph + TLS + hardening) | J4 |
| **Phase 4** | M5 → M6 | 4 sem. | Intégration SI (LDAP/OIDC, DNS, SIEM, backup, CI/CD) | J5 |
| **Phase 5** | M6 → M7 | 4 sem. | Validation (tests HA, perf, sécurité, PRA) | J6 |
| **Phase 6** | M7 → M8 | 4 sem. | Go-Live (migration pilotes, hypercare) | J7 |
| **Phase 7** | M8 → M14 | 24 sem. | Certification HDS (audit COFRAC) | J8 |

### 16.2 Ordre de mise en œuvre des ADR

```
1. Rocky Linux 9 (ADR-003) → 2. Ceph all-flash (ADR-002) → 3. OVN (ADR-001)
                            → 4. Vault (ADR-004) → OVN + TLS
                            → 5. Prometheus/OpenSearch (ADR-005)
6. Leaf-spine (ADR-006) : en parallèle du provisioning bare-metal
7. Multi-env (ADR-008) : dès le setup du dépôt Kayobe
8. Pilot Light (ADR-007) : Phase 2 à M+3
```

### 16.3 Dépendances critiques

- Le procurement matériel (Phase 0) conditionne toute la suite — délai 4-8 semaines
- La certification HDS nécessite un engagement précoce du certificateur COFRAC
- Le plan de formation/recrutement (risque RO-01) est un prérequis transverse

Le planning détaillé (Gantt, RACI, livrables par phase, critères de sortie) est dans le [plan de transformation](../plan-transformation/plan-transformation.md).

---

## 17. Annexes

### Annexe A — Index des diagrammes

> Source : [diagrammes/index.md](../diagrammes/index.md)

| # | Fichier | Type | Description |
|---|---|---|---|
| 1 | [c4-contexte.mmd](../diagrammes/c4-contexte.mmd) | C4 Context | Cloud privé dans le SI — acteurs, systèmes externes |
| 2 | [c4-conteneurs.mmd](../diagrammes/c4-conteneurs.mmd) | C4 Container | Services internes — OpenStack, infrastructure, interactions |
| 3 | [infra-physique.mmd](../diagrammes/infra-physique.mmd) | Flowchart | 21 nœuds, leaf-spine, répartition sur les leaves |
| 4 | [reseau-vlans.mmd](../diagrammes/reseau-vlans.mmd) | Flowchart | 4 zones de confiance, 9 VLANs |
| 5 | [flux-deploiement.mmd](../diagrammes/flux-deploiement.mmd) | Sequence | Workflow Kayobe — bootstrap au post-déploiement |
| 6 | [flux-ha.mmd](../diagrammes/flux-ha.mmd) | Flowchart | Patterns HA — HAProxy, Galera, RabbitMQ, OVN, Ceph |
| 7 | [flux-donnees.mmd](../diagrammes/flux-donnees.mmd) | Flowchart | Flux de données inter-services |

### Annexe B — Index des ADR

Voir [section 14](#14-synthèse-des-décisions-darchitecture-adr) et [adr/index.md](../adr/index.md).

### Annexe C — Glossaire

| Terme | Définition |
|---|---|
| **ADR** | Architecture Decision Record — décision d'architecture formalisée |
| **AIPD** | Analyse d'Impact relative à la Protection des Données (RGPD Art. 35) |
| **CADF** | Cloud Auditing Data Federation — format d'audit OpenStack |
| **CRUSH** | Controlled Replication Under Scalable Hashing — algorithme de placement Ceph |
| **EC** | Erasure Coding — codage correcteur d'erreurs pour le stockage |
| **HDS** | Hébergement de Données de Santé — certification française |
| **IaC** | Infrastructure-as-Code |
| **ILM** | Index Lifecycle Management — gestion du cycle de vie OpenSearch |
| **Kayobe** | Outil d'orchestration Kolla-Ansible pour bare-metal (StackHPC) |
| **Kolla-Ansible** | Projet OpenStack de déploiement de services en conteneurs Docker |
| **OSD** | Object Storage Daemon — processus de stockage Ceph |
| **OVN** | Open Virtual Network — SDN pour OpenStack |
| **PRA** | Plan de Reprise d'Activité |
| **PCA** | Plan de Continuité d'Activité |
| **RBAC** | Role-Based Access Control |
| **RBD** | RADOS Block Device — stockage bloc Ceph |
| **RPO** | Recovery Point Objective — perte de données maximale tolérée |
| **RTO** | Recovery Time Objective — durée d'interruption maximale tolérée |
| **SPOF** | Single Point of Failure |
| **VIP** | Virtual IP Address |
| **VRRP** | Virtual Router Redundancy Protocol |

### Annexe D — Références aux analyses source

| Analyse | Chemin | Description |
|---|---|---|
| Contexte métier | [analyses/contexte-metier.md](../analyses/contexte-metier.md) | Objectifs, contraintes, réglementation |
| Options solution | [analyses/options-solution.md](../analyses/options-solution.md) | 6 choix structurants, 18 options évaluées |
| Options cloud infra | [analyses/options-cloud-infra.md](../analyses/options-cloud-infra.md) | 5 choix infrastructure, 13 options évaluées |
| Architecture sécurité | [analyses/securite.md](../analyses/securite.md) | Défense en profondeur, conformité HDS/RGPD |
| Architecture intégration | [analyses/integration.md](../analyses/integration.md) | Intégration SI (annuaire, réseau, monitoring, CI/CD) |
| Architecture données | [analyses/donnees.md](../analyses/donnees.md) | Stockage Ceph, protection, gouvernance, classification |

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/dat/dat-principal.md"
summary: >
  DAT complet en 16 sections + annexes, synthétisant l'ensemble des livrables d'architecture
  pour le cloud privé OpenStack Kolla-Ansible/Kayobe (21 nœuds, enterprise, HA/RGPD/HDS).
  Couvre : contexte et cadrage (enjeux, objectifs SMART, contraintes), architecture applicative
  (9 services OpenStack, 6 services infra, flux critiques), architecture technique (21 nœuds,
  leaf-spine, staging, budget 725K€-1.15M€), réseau (OVN SDN, 4 zones de confiance, 9 VLANs,
  VIPs HAProxy, BGP), stockage (Ceph all-flash 230 To brut, 7 pools, CRUSH, chiffrement double
  couche), sécurité (défense en profondeur 6 couches, TLS everywhere, Vault PKI, RBAC OIDC),
  HA (matrice tolérance 7 composants, 0 SPOF), observabilité (Prometheus+Grafana+OpenSearch,
  7 exporters, alerting 3 niveaux, rétention CADF 5 ans), intégration SI (7 points, backup
  3 couches), PRA Pilot Light (RPO 1-15 min, RTO 1-4h, RBD mirroring), conformité (RGPD/HDS/
  ISO 27001/NIS2, certification M8-M14), 8 ADR synthétisés avec cohérence inter-ADR, ~40
  risques (7 critiques/élevés détaillés), plan de déploiement 8 phases/14 mois. Références
  croisées relatives vers tous les livrables sources (HLD, LLD, analyses, ADR, diagrammes,
  risques, plan de transformation, note de cadrage).
alerts:
  - "CAPEX total 725K€-1.15M€ — validation DSI requise avant procurement (Phase 0)"
  - "Certification HDS (Phase 7, M8-M14) — engager le certificateur COFRAC dès M0 (risque RC-01, score 15/25)"
  - "Pénurie compétences Kayobe/Kolla/Ceph/OVN — risque n°1 du projet (RO-01, score 16/25) — plan recrutement/formation critique"
  - "RabbitMQ goulot d'étranglement n°1 en production (RT-16, score 12/25) — dimensionner 8 Go RAM/nœud, activer quorum queues"
  - "AIPD (RGPD Art. 35) obligatoire avant mise en production des workloads HDS (risque RC-04)"
```
