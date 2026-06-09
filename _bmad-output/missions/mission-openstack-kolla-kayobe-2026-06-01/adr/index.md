---
title: "Index des Architecture Decision Records (ADR)"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: actif
---

# Architecture Decision Records — OpenStack Kolla-Ansible / Kayobe

Ce répertoire contient les décisions d'architecture (ADR) pour le déploiement greenfield OpenStack Kolla-Ansible / Kayobe en contexte enterprise avec exigences HA, RGPD et HDS.

## Index des ADR

| ADR | Titre | Statut | Décision |
|---|---|---|---|
| [ADR-001](adr-001-backend-reseau-ovn.md) | Backend réseau SDN | Accepté | **OVN** (vs OVS-Agent, Tungsten Fabric) |
| [ADR-002](adr-002-stockage-ceph-all-flash.md) | Backend stockage | Accepté | **Ceph all-flash NVMe** (vs LVM-iSCSI, NFS) |
| [ADR-003](adr-003-os-rocky-linux-9.md) | OS hôte | Accepté | **Rocky Linux 9** (vs Ubuntu 22.04/24.04) |
| [ADR-004](adr-004-secrets-barbican-vault.md) | Gestion des secrets et PKI | Accepté | **Barbican + HashiCorp Vault** (vs standalone) |
| [ADR-005](adr-005-monitoring-prometheus-opensearch.md) | Monitoring et observabilité | Accepté | **Prometheus + Grafana + OpenSearch** (vs ELK, commercial) |
| [ADR-006](adr-006-topologie-leaf-spine.md) | Topologie réseau physique | Accepté | **Leaf-spine fabric** (vs flat 2-tier) |
| [ADR-007](adr-007-pra-pilot-light.md) | Plan de Reprise d'Activité | Accepté | **Pilot Light + RBD mirroring** (vs backup-restore, active-passive) |
| [ADR-008](adr-008-deploiement-multi-env.md) | Stratégie de déploiement Kayobe | Accepté | **Multi-environment staging+prod** (vs single env) |

## Cohérence des décisions

Les 8 ADR forment un ensemble cohérent :

- **OVN + leaf-spine** (ADR-001 + ADR-006) : Le fabric leaf-spine fournit la bande passante uniforme nécessaire au trafic overlay Geneve/VXLAN d'OVN.
- **Ceph all-flash + Rocky Linux 9** (ADR-002 + ADR-003) : `ceph-ansible` sur Rocky Linux 9 est la combinaison la plus testée dans l'écosystème Kayobe/StackHPC.
- **Barbican + Vault** (ADR-004) : La PKI Vault émet les certificats TLS consommés par tous les services (OVN, Ceph, API OpenStack). Le chiffrement Cinder LUKS utilise Barbican/Vault pour la gestion des clés.
- **Prometheus + OpenSearch** (ADR-005) : Supervision de l'ensemble du stack (OpenStack, Ceph, OVN, Vault), données on-premise pour la conformité RGPD/HDS.
- **Pilot Light** (ADR-007) : Le RBD mirroring Ceph réplique les données vers le site DR, en cohérence avec le choix Ceph all-flash.
- **Multi-environment** (ADR-008) : Obligatoire pour la conformité HDS/ISO 27001, garantit la qualité des changements appliqués en production.

## Ordre de mise en œuvre

```
1. Rocky Linux 9 (ADR-003) ──→ 2. Ceph all-flash (ADR-002) ──→ 3. OVN (ADR-001)
                          ──→ 4. Vault (ADR-004) ──→ OVN + TLS
                          ──→ 5. Prometheus/OpenSearch (ADR-005)
6. Leaf-spine (ADR-006) : en parallèle du provisioning bare-metal
7. Multi-env (ADR-008) : dès le setup du dépôt Kayobe
8. Pilot Light (ADR-007) : Phase 2 à M+3
```

## Analyses source

Toutes les ADR s'appuient sur les analyses détaillées du répertoire `../analyses/` :

- [Options solution](../analyses/options-solution.md) — 6 choix structurants, 18 options évaluées
- [Options cloud infra](../analyses/options-cloud-infra.md) — 5 choix infrastructure, 13 options évaluées
- [Architecture sécurité](../analyses/securite.md) — Défense en profondeur, conformité HDS/RGPD
- [Architecture données](../analyses/donnees.md) — Stockage Ceph, protection, gouvernance
- [Architecture intégration](../analyses/integration.md) — Intégration SI (annuaire, réseau, monitoring, CI/CD)
- [Contexte métier](../analyses/contexte-metier.md) — Objectifs, contraintes, réglementation
