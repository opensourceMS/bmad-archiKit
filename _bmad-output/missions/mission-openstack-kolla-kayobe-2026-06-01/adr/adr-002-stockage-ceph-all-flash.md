---
title: "ADR-002 — Choix de Ceph all-flash NVMe comme backend stockage"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-002 : Choix de Ceph all-flash NVMe comme backend stockage

## Statut
Accepté

## Contexte
Le déploiement OpenStack nécessite un backend de stockage unifié pour Cinder (block), Glance (images), Nova (disques éphémères) et optionnellement Swift (object via RGW). Les exigences de haute disponibilité (réplication, auto-healing), de conformité HDS (chiffrement au repos, durabilité des données, RPO court) et de performance (workloads transactionnels BDD/ERP) imposent un backend distribué et résilient. Le choix du type de médias (all-flash NVMe vs hybrid HDD+SSD) est un second axe structurant impactant les performances, le coût et la vitesse de recovery après panne.

## Décision
**Ceph** est retenu comme backend de stockage unifié, déployé via `ceph-ansible` intégré à Kayobe, avec une stratégie **all-flash NVMe** pour tous les OSD. Le cluster minimum de production comprend 5 nœuds OSD avec 30 OSD NVMe (7.68 To chacun), 3 moniteurs colocalisés sur les contrôleurs OpenStack, et un chiffrement au repos via dm-crypt/LUKS sur chaque OSD. Les pools sont différenciés par type de protection : réplication ×3 pour les pools de performance (volumes, images, vms) et erasure coding 4+2 pour les pools de capacité (backups, objets RGW).

## Options considérées

### Backend stockage

| Critère (poids) | Ceph | LVM-iSCSI | NFS |
|---|---|---|---|
| **Performance** (20%) | 8/10 — Distribué, scale-out, NVMe optimal | 9/10 — Performance locale brute maximale | 7/10 — Dépend du NAS, overhead protocole |
| **Haute disponibilité** (25%) | 10/10 — Réplication triple, auto-healing | 2/10 — SPOF, pas de réplication native | 7/10 — Dépend du NAS (HA si enterprise) |
| **Complexité opérationnelle** (15%) | 5/10 — Expertise Ceph requise | 9/10 — Très simple | 7/10 — Simple si NAS managé |
| **Conformité HDS** (20%) | 9/10 — Chiffrement, isolation, durabilité | 3/10 — Pas de réplication, SPOF | 7/10 — Si NAS certifié |
| **Coût** (10%) | 6/10 — Nœuds/disques dédiés mais commodity | 9/10 — Disques locaux, pas d'infra supp. | 5/10 — NAS enterprise coûteux |
| **Compétences équipe** (10%) | 5/10 — Expertise Ceph spécifique | 9/10 — LVM/iSCSI standard Linux | 8/10 — NFS bien connu |
| **Score pondéré** | **7.35** | **5.70** | **6.70** |

### Stratégie médias

| Critère (poids) | All-flash NVMe | Hybrid HDD+SSD |
|---|---|---|
| **Performance** (25%) | 10/10 — Sub-milliseconde | 6/10 — Variable selon pool |
| **Haute disponibilité** (20%) | 9/10 — Recovery rapide (minutes) | 6/10 — Recovery HDD lente (heures-jours) |
| **Coût** (20%) | 5/10 — ~49 K€ médias | 9/10 — ~20 K€ médias |
| **Conformité HDS** (15%) | 9/10 — RPO court, rebuild rapide | 7/10 — Fenêtre de vulnérabilité longue |
| **Complexité ops** (20%) | 8/10 — Uniforme, simple | 5/10 — 2 classes CRUSH, complexe |
| **Score pondéré** | **8.25** | **6.50** |

## Conséquences

### Positives
- Backend unifié pour Cinder, Glance, Nova et Swift/RGW — architecture simplifiée, une seule technologie de stockage à maîtriser
- Réplication ×3 et auto-healing natifs satisfaisant les exigences HA et HDS sans matériel propriétaire
- Performance sub-milliseconde en latence pour les workloads transactionnels (100K-300K IOPS par OSD en lecture 4K)
- Rebuild/recovery rapide après panne d'un OSD NVMe (minutes vs heures sur HDD) — réduction critique de la fenêtre de vulnérabilité
- Chiffrement au repos intégré (dm-crypt + LUKS Barbican) pour la conformité HDS
- Live migration transparente des VMs (volumes RBD accessibles depuis tout hyperviseur)
- Cloning COW instantané Glance → Nova pour des boots quasi immédiats

### Négatives
- Surcoût de ~30 K€ sur les médias par rapport à une solution hybride (49 K€ vs 20 K€)
- Expertise Ceph requise (CRUSH maps, PG tuning, recovery/rebalancing) — plan de formation indispensable
- Nœuds OSD dédiés nécessaires (5 nœuds minimum en production) augmentant le footprint physique
- Endurance d'écriture (DWPD) des NVMe à surveiller pour les workloads en écriture intensive

### Neutres
- Le déploiement via `ceph-ansible` intégré à Kayobe est le chemin le plus documenté et supporté — pas d'écart par rapport aux bonnes pratiques
- Capacité brute de 230 To (30 × 7.68 To) soit ~75 To utile en réplication ×3 — extensible par ajout de nœuds OSD

## Références
- Voir [Options solution — §2 Backend stockage](../analyses/options-solution.md)
- Voir [Options cloud infra — §3 Stratégie stockage Ceph](../analyses/options-cloud-infra.md)
- Voir [Architecture données — §2 Architecture stockage Ceph](../analyses/donnees.md)
- Voir [Architecture données — §4 Protection des données](../analyses/donnees.md)
