---
title: "ADR-003 — Choix de Rocky Linux 9 comme OS hôte"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-003 : Choix de Rocky Linux 9 comme OS hôte

## Statut
Accepté

## Contexte
L'OS hôte déployé sur tous les nœuds bare-metal (seed, contrôleurs, compute, OSD, réseau) est un choix fondateur qui conditionne le support Kolla-Ansible/Kayobe, les capacités de durcissement sécuritaire (SELinux vs AppArmor), la conformité réglementaire (FIPS 140-2, CIS Benchmarks, STIG), et les compétences requises de l'équipe. L'OS doit être officiellement supporté par Kolla-Ansible et Kayobe, disposer d'un cycle de support long terme (≥5 ans), et offrir un socle de sécurité robuste pour la certification HDS/ISO 27001.

## Décision
**Rocky Linux 9** est retenu comme OS hôte pour l'ensemble des nœuds du déploiement. SELinux est activé en mode `enforcing` avec la politique `targeted` sur tous les nœuds. Le durcissement suit le CIS Benchmark Rocky Linux 9 Level 2, avec les profils SCAP et STIG RHEL appliqués via un playbook Ansible intégré au workflow Kayobe (`kayobe overcloud host configure`).

## Options considérées

| Critère (poids) | Rocky Linux 9 | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |
|---|---|---|---|
| **Performance** (10%) | 7/10 — Kernel 5.14, stable | 8/10 — Kernel 5.15/6.x HWE | 9/10 — Kernel 6.8, optimisations récentes |
| **Haute disponibilité** (10%) | 8/10 — Équivalent | 8/10 — Équivalent | 8/10 — Équivalent |
| **Complexité opérationnelle** (15%) | 8/10 — DNF, modules, bien documenté | 8/10 — APT, bien documenté | 6/10 — Récent, peu de retours prod |
| **Conformité HDS** (25%) | 9/10 — SELinux, STIG matures, FIPS | 7/10 — AppArmor, FIPS via Pro | 6/10 — AppArmor 4.0, profils immatures |
| **Coût** (15%) | 9/10 — Gratuit, support CIQ optionnel | 7/10 — Gratuit, Pro payant pour FIPS | 7/10 — Idem Ubuntu 22.04 |
| **Compétences équipe** (25%) | 8/10 — Historique RHEL/CentOS en France | 8/10 — Largement connu | 7/10 — Même base mais version récente |
| **Score pondéré** | **8.30** | **7.60** | **6.80** |

## Conséquences

### Positives
- SELinux en mode `enforcing` avec politique `targeted` — confinement des processus, profils de sécurité les plus matures de l'écosystème Linux
- Certification FIPS 140-2 native (modules cryptographiques RHEL) — exigence pour le chiffrement HDS
- Profils SCAP et STIG DISA disponibles et reconnus par les auditeurs — facilite la certification HDS/ISO 27001
- CIS Benchmark Rocky Linux 9 Level 2 directement applicable via Ansible
- Cycle de support de 10 ans (fin de vie mai 2032) avec mises à jour de sécurité régulières
- Combinaison `ceph-ansible` + Rocky Linux 9 la plus testée dans l'écosystème Kayobe/StackHPC
- Écosystème RHEL-compatible le plus éprouvé pour les déploiements OpenStack production en France

### Négatives
- Kernel 5.14 plus ancien que les kernels Ubuntu HWE (5.15/6.x) — support matériel récent potentiellement retardé (SmartNIC, io_uring avancé)
- Dépendance aux sources RHEL — risque à long terme si Red Hat modifie sa politique de diffusion des sources (précédent CentOS Stream 2020-2024)
- Pas de fonctionnalité Livepatch native (patches kernel sans reboot) — nécessite KSplice (Oracle) ou une solution tierce

### Neutres
- Ubuntu 22.04 LTS reste une alternative solide si l'équipe a une expertise Debian/Ubuntu prédominante — le changement d'OS ne nécessite pas de refonte architecturale
- Ubuntu 24.04 LTS est à reconsidérer pour les futures mises à jour (cycle 2026.2 ou 2027.1) une fois le support Kolla-Ansible pleinement validé

## Références
- Voir [Options solution — §3 OS hôte](../analyses/options-solution.md)
- Voir [Architecture sécurité — §7 Hardening](../analyses/securite.md)
- Voir [Contexte métier — §3.2 Compétences nécessaires](../analyses/contexte-metier.md)
