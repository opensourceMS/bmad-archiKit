---
title: "ADR-001 — Choix d'OVN comme backend réseau SDN"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-001 : Choix d'OVN comme backend réseau SDN

## Statut
Accepté

## Contexte
Le déploiement greenfield OpenStack Kolla-Ansible / Kayobe nécessite le choix d'un backend réseau SDN pour Neutron. Ce choix est structurant car il conditionne l'architecture de routage (distribué vs centralisé), la complexité opérationnelle (nombre d'agents à gérer), les performances du trafic Est-Ouest et Nord-Sud, ainsi que la conformité HDS (traçabilité des flux réseau, auditabilité des ACL). Le backend doit supporter un déploiement de 21 nœuds en production avec haute disponibilité native.

## Décision
**OVN (Open Virtual Network)** est retenu comme backend réseau SDN pour Neutron. OVN est configuré via `neutron_plugin_agent: "ovn"` dans Kolla-Ansible, avec le routage distribué natif et les floating IP distribuées (`neutron_ovn_distributed_fip: "yes"`). Cette décision rend le choix DVR vs L3 HA obsolète — OVN implémente nativement le routage distribué sans les inconvénients de DVR ml2/ovs.

## Options considérées

| Critère (poids) | OVN | OVS-Agent (ml2/ovs) | Tungsten Fabric |
|---|---|---|---|
| **Performance** (20%) | 9/10 — Routage distribué natif, optimal Est-Ouest | 7/10 — Dépend du mode DVR/L3HA | 8/10 — Bon avec DPDK, overhead mémoire |
| **Haute disponibilité** (20%) | 9/10 — HA native, pas d'agents à failover | 7/10 — Failover agents, downtime possible | 8/10 — HA native mais complexe |
| **Complexité opérationnelle** (20%) | 8/10 — Moins d'agents, debugging simplifié | 6/10 — 4 types d'agents, debugging complexe | 3/10 — Stack séparée, Cassandra/ZK |
| **Conformité HDS** (15%) | 8/10 — Traçabilité SB DB, ACL auditables | 7/10 — Traçabilité via logs multi-agents | 7/10 — Analytics intégrées mais hors Kolla |
| **Coût** (10%) | 9/10 — Open source, intégré Kolla | 9/10 — Open source, intégré Kolla | 5/10 — Infra supplémentaire, expertise rare |
| **Compétences équipe** (15%) | 7/10 — Courbe d'apprentissage modérée | 8/10 — Bien documenté, largement connu | 4/10 — Expertise niche, communauté réduite |
| **Score pondéré** | **8.35** | **7.15** | **5.70** |

## Conséquences

### Positives
- Routage distribué natif sur chaque hyperviseur sans la complexité de DVR ml2/ovs — gain de latence de 20-30% sur le trafic inter-subnet
- Consolidation du control plane réseau : un seul binaire `ovn-controller` par hyperviseur au lieu de 4 agents Neutron
- Outils de diagnostic puissants (`ovn-trace`, `ovn-detrace`) et base de données Southbound centralisée offrant une vue complète de l'état réseau
- Traçabilité des flux via les tables Southbound DB, facilitant l'audit HDS
- Support natif dans Kolla-Ansible, backend recommandé par la communauté OpenStack depuis le cycle Yoga
- Débit soutenu de 40 Gbps par hyperviseur avec cartes Intel E810 ; support du hardware offloading pour 100 Gbps line-rate

### Négatives
- OVN ne supporte pas nativement VPN-as-a-Service ni FWaaS v2 — des appliances virtuelles (pfSense, StrongSwan) seront nécessaires si ces fonctionnalités sont requises
- Courbe d'apprentissage pour l'équipe si elle a une expertise ml2/ovs existante (nouveaux concepts : Northbound/Southbound DB, logical switches/routers)
- Communauté et documentation moins volumineuses que ml2/ovs (10+ ans de retours d'expérience)

### Neutres
- Les nœuds réseau dédiés deviennent des OVN Gateway Chassis pour le SNAT et le trafic provider sans floating IP — leur rôle change mais ne disparaît pas
- La micro-segmentation OVN (ACL par port, logging) offre des capacités de sécurité avancées à activer progressivement

## Références
- Voir [Options solution — §1 Backend réseau SDN](../analyses/options-solution.md)
- Voir [Options solution — §4 Stratégie Neutron](../analyses/options-solution.md) (OVN natif, score 8.40)
- Voir [Architecture sécurité — §2 Segmentation réseau](../analyses/securite.md)
