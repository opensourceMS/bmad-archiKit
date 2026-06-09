---
title: "ADR-006 — Choix de la topologie réseau leaf-spine"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-006 : Choix de la topologie réseau leaf-spine

## Statut
Accepté

## Contexte
Le déploiement de 21 nœuds en production (3 contrôleurs, 10 compute, 5 OSD Ceph, 2 réseau, 1 seed) avec 9 réseaux logiques isolés par VLANs (IPMI, management, API interne/externe, tunnel Geneve, Ceph public/cluster, provider, floating IP) exige une topologie réseau physique capable de fournir une bande passante non-bloquante pour le trafic Ceph (réplication inter-OSD en 25 GbE jumbo frames) et le trafic overlay OVN, tout en offrant une résilience aux pannes de switches et une scalabilité horizontale pour accompagner la croissance vers 30+ nœuds sans refonte.

## Décision
**La topologie leaf-spine** est retenue pour le réseau physique du datacenter. L'architecture comprend 2 switches spine (100 GbE) et 3-4 switches leaf (48 ports 25 GbE + uplinks 100 GbE), avec une interconnexion full-mesh entre les couches. Le routage entre leaves est assuré par BGP ECMP (Equal-Cost Multi-Path) pour une distribution de charge optimale. Les nœuds sont répartis sur les leaves par domaine fonctionnel (contrôleurs/seed/réseau, compute, OSD Ceph/monitoring).

## Options considérées

| Critère (poids) | Leaf-Spine | Flat 2-tier (Access + Core) |
|---|---|---|
| **Performance** (25%) | 9/10 — Bande passante non-bloquante, latence uniforme ~2-5 µs | 7/10 — Suffisant si <25 nœuds, bande passante partagée |
| **Haute disponibilité** (25%) | 9/10 — Multi-path, domaines de panne isolés par leaf | 7/10 — MLAG, mais SPOF sur le stack |
| **Scalabilité** (20%) | 10/10 — Linéaire (ajout de leaves/spines) | 4/10 — Limité par le nombre de ports (~12 nœuds avec 4 ports/nœud) |
| **Coût** (15%) | 5/10 — 80-150 K€ (switches + câblage optique) | 9/10 — 30-60 K€ (2 switches empilés) |
| **Complexité ops** (15%) | 5/10 — BGP/ECMP/EVPN à maîtriser | 8/10 — VLANs classiques |
| **Score pondéré** | **7.85** | **6.85** |

## Conséquences

### Positives
- Bande passante non-bloquante entre n'importe quels deux nœuds (exactement 2 hops, latence prévisible ~2-5 µs) — optimal pour la réplication Ceph et le trafic overlay OVN
- Résilience : perte d'un spine = dégradation de bande passante sans perte de connectivité ; perte d'un leaf = impact limité aux nœuds connectés
- Scalabilité horizontale naturelle de 10 à 200+ nœuds sans refonte — ajout de leaves pour les nœuds, ajout de spines pour la bande passante
- Standard des datacenters modernes avec large écosystème d'automatisation (Ansible, Cumulus Linux, SONiC)
- BGP peering possible avec le réseau corporate pour l'annonce dynamique des préfixes floating IP et provider networks

### Négatives
- Coût initial plus élevé (80-150 K€) vs flat 2-tier (30-60 K€) — surcoût de 50-90 K€
- Complexité de configuration réseau (BGP, ECMP, éventuellement EVPN) nécessitant des compétences ou un accompagnement réseau
- Sur-dimensionné pour la phase PoC (<15 nœuds) — le flat 2-tier est suffisant pour le staging

### Neutres
- Pour le PoC/staging (option A de dimensionnement, 10 nœuds), le flat 2-tier est recommandé pour des raisons économiques — la migration vers leaf-spine se fait lors du passage en production sans impact sur la configuration Kayobe
- Matériel type recommandé : Dell S5248F-ON, Arista 7050X3/CX3, ou NVIDIA SN3700 (Cumulus Linux)

## Références
- Voir [Options cloud infra — §2 Topologie réseau physique](../analyses/options-cloud-infra.md)
- Voir [Architecture sécurité — §2 Segmentation réseau](../analyses/securite.md)
- Voir [Architecture intégration — §2 Intégration réseau SI](../analyses/integration.md)
