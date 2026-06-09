---
title: "Plan de transformation"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-transformation-writer"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/securite.md
  - analyses/integration.md
  - adr/adr-001-backend-reseau-ovn.md
  - adr/adr-002-stockage-ceph-all-flash.md
  - adr/adr-003-os-rocky-linux-9.md
  - adr/adr-004-secrets-barbican-vault.md
  - adr/adr-005-monitoring-prometheus-opensearch.md
  - adr/adr-006-topologie-leaf-spine.md
  - adr/adr-007-pra-pilot-light.md
  - adr/adr-008-deploiement-multi-env.md
---

# Plan de transformation — Cloud privé OpenStack Kolla-Ansible / Kayobe

## 1. Vue d'ensemble

### 1.1 Approche

Le déploiement du cloud privé OpenStack suit une **approche phasée en 8 phases** (Phase 0 à Phase 7), couvrant l'intégralité du cycle depuis la préparation jusqu'à la certification HDS. Cette approche permet de :

- **Valider incrémentalement** chaque couche (physique → réseau → OS → OpenStack → intégration → sécurité)
- **Réduire les risques** par un déploiement staging avant production
- **Démontrer la valeur** rapidement avec un environnement fonctionnel dès M3
- **Préparer la certification HDS** en parallèle du build technique

### 1.2 Durée totale estimée

**14 mois** (M0 → M14), décomposés en :

- **M0 → M8** : Build technique et go-live (8 mois)
- **M8 → M14** : Certification HDS et stabilisation (6 mois)

### 1.3 Jalons clés

| Jalon | Date cible | Description |
|---|---|---|
| **J0** | M0 | Kick-off projet, validation du plan |
| **J1** | M1 | Fin procurement, équipe formée, dépôt Git initialisé |
| **J2** | M2 | Infrastructure physique opérationnelle, seed déployé |
| **J3** | M3 | Environnement staging fonctionnel, premier workflow validé |
| **J4** | M5 | Production OpenStack opérationnelle, Ceph actif, TLS everywhere |
| **J5** | M6 | Intégration SI complète (LDAP, DNS, SIEM, backup, CI/CD) |
| **J6** | M7 | Validation HA, sécurité, PRA testés |
| **J7** | M8 | Go-live production, premiers workloads pilotes migrés |
| **J8** | M14 | Certification HDS obtenue |

### 1.4 Planification Gantt

| Phase | Début | Fin | Durée | Jalons | Livrables |
|---|---|---|---|---|---|
| **Phase 0 — Préparation** | M0 | M1 | 4 sem. | J0, J1 | Commandes matériel validées, dépôt Kayobe, AIPD initiée |
| **Phase 1 — Infrastructure** | M1 | M2 | 4 sem. | J2 | Rack&stack terminé, seed opérationnel, fabric leaf-spine |
| **Phase 2 — Staging** | M2 | M3 | 4 sem. | J3 | Env. staging OpenStack, workflow Kayobe validé |
| **Phase 3 — Production** | M3 | M5 | 8 sem. | J4 | Prod OpenStack + Ceph + TLS + hardening |
| **Phase 4 — Intégration** | M5 | M6 | 4 sem. | J5 | LDAP/OIDC, DNS, SIEM, backup, CI/CD |
| **Phase 5 — Validation** | M6 | M7 | 4 sem. | J6 | Tests HA, perf, sécu, PRA |
| **Phase 6 — Go-Live** | M7 | M8 | 4 sem. | J7 | Migration pilotes, hypercare |
| **Phase 7 — Certification HDS** | M8 | M14 | 24 sem. | J8 | Audit COFRAC, certification obtenue |

```
M0       M1       M2       M3       M4       M5       M6       M7       M8            M14
│▓▓▓▓▓▓▓▓│        │        │        │        │        │        │        │              │
│ Ph.0   │        │        │        │        │        │        │        │              │
│ Prép.  │▓▓▓▓▓▓▓▓│        │        │        │        │        │        │              │
│        │ Ph.1   │        │        │        │        │        │        │              │
│        │ Infra  │▓▓▓▓▓▓▓▓│        │        │        │        │        │              │
│        │        │ Ph.2   │        │        │        │        │        │              │
│        │        │ Staging│▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│        │        │        │              │
│        │        │        │     Ph.3        │        │        │        │              │
│        │        │        │     Prod        │▓▓▓▓▓▓▓▓│        │        │              │
│        │        │        │                 │ Ph.4   │        │        │              │
│        │        │        │                 │ Intégr.│▓▓▓▓▓▓▓▓│        │              │
│        │        │        │                 │        │ Ph.5   │        │              │
│        │        │        │                 │        │ Valid. │▓▓▓▓▓▓▓▓│              │
│        │        │        │                 │        │        │ Ph.6   │              │
│        │        │        │                 │        │        │GoLive  │▓▓▓▓▓▓▓▓▓▓▓▓▓▓│
│        │        │        │                 │        │        │        │  Ph.7  HDS   │
```

---

## 2. Phase 0 : Préparation (M0 → M1)

### 2.1 Objectifs

- Valider les choix d'architecture et le plan de transformation
- Lancer le procurement matériel (serveurs, switches, câblage)
- Constituer et former l'équipe projet
- Initialiser le dépôt Git Kayobe et le HashiCorp Vault
- Lancer l'AIPD (Analyse d'Impact relative à la Protection des Données)

### 2.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P0.1 | Validation du DAT, HLD, LLD par le comité d'architecture | Architecte SI | 1 sem. | — |
| P0.2 | Lancement commandes matériel (21 serveurs, switches leaf-spine, câblage, PDU) | Direction Infrastructure | 1-3 sem. | P0.1 |
| P0.3 | Formation équipe Cloud : Kayobe/Kolla-Ansible, Ceph, OVN (3-5 jours) | Équipe Cloud | 1 sem. | — |
| P0.4 | Formation sécurité : CIS Benchmark, hardening, PKI, HDS (2 jours) | RSSI | 0.5 sem. | — |
| P0.5 | Initialisation dépôt Git Kayobe (structure, branches staging/prod, CI lint) | Équipe Cloud | 1 sem. | — |
| P0.6 | Déploiement HashiCorp Vault (dev instance pour les secrets et PKI) | Équipe Cloud | 1 sem. | P0.5 |
| P0.7 | Rédaction AIPD (contexte, traitements, risques, mesures) avec le DPO | RSSI + DPO | 2 sem. | — |
| P0.8 | Définition de la PSSI (Politique de Sécurité du SI) périmètre cloud | RSSI | 2 sem. | — |
| P0.9 | Configuration du pipeline CI/CD pour le dépôt Kayobe (lint Ansible, tests YAML) | Équipe Cloud | 0.5 sem. | P0.5 |
| P0.10 | Commande des licences et contrats de support (si applicable) | Direction Infrastructure | 1 sem. | P0.1 |

### 2.3 Critères Go/No-Go → Phase 1

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G0.1 | DAT/HLD/LLD validés par le comité d'architecture | Architecte SI | Oui |
| G0.2 | Commandes matériel confirmées avec dates de livraison | Direction Infrastructure | Oui |
| G0.3 | Équipe Cloud formée (attestation de formation) | Chef de projet | Oui |
| G0.4 | Dépôt Git Kayobe initialisé et pipeline CI fonctionnel | Équipe Cloud | Oui |
| G0.5 | AIPD initiée et DPO informé | DPO | Oui |
| G0.6 | Vault déployé (instance de dev) | Équipe Cloud | Oui |
| G0.7 | Budget validé et engagé | DSI / Sponsor | Oui |

### 2.4 Risques Phase 0

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R0.1 | Délai de livraison matériel (>6 semaines) | Moyenne | Élevé — décale tout le planning | Commander dès J0, prévoir stock tampon, identifier fournisseurs alternatifs |
| R0.2 | Compétences insuffisantes après formation | Moyenne | Élevé — qualité du déploiement | Prévoir accompagnement expert Kayobe pendant les phases 1-3 |
| R0.3 | AIPD révèle un traitement non conforme bloquant | Faible | Critique — arrêt du projet | Impliquer le DPO et le RSSI dès le kick-off |

---

## 3. Phase 1 : Infrastructure physique (M1 → M2)

### 3.1 Objectifs

- Réceptionner et installer le matériel dans les racks datacenter
- Câbler l'ensemble des nœuds (réseau, alimentation, IPMI)
- Configurer la fabric réseau leaf-spine
- Déployer le nœud seed Kayobe (Bifrost, registry Docker)

### 3.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P1.1 | Réception et inventaire matériel (21 serveurs, switches) | Direction Infrastructure | 0.5 sem. | P0.2 |
| P1.2 | Rack & stack : installation physique dans les baies | Exploitant DC | 1 sem. | P1.1 |
| P1.3 | Câblage réseau (données + IPMI) selon le LLD | Équipe réseau | 1 sem. | P1.2 |
| P1.4 | Câblage alimentation (PDU redondant A+B) | Exploitant DC | 0.5 sem. | P1.2 |
| P1.5 | Configuration firmware/BIOS (RAID, boot PXE, BMC) | Équipe infrastructure | 1 sem. | P1.2 |
| P1.6 | Configuration fabric leaf-spine (BGP underlay, VLANs, LACP, MTU 9000) | Équipe réseau | 1.5 sem. | P1.3 |
| P1.7 | Validation connectivité réseau (tests LLDP, ping, iperf, VLAN tagging) | Équipe réseau | 0.5 sem. | P1.6 |
| P1.8 | Déploiement Ansible Control Host + bootstrap Kayobe | Équipe Cloud | 0.5 sem. | P1.7 |
| P1.9 | Déploiement nœud seed (Bifrost, registry Docker, PXE) | Équipe Cloud | 1 sem. | P1.8 |
| P1.10 | Provisioning OS des nœuds overcloud via Bifrost (Rocky Linux 9) | Équipe Cloud | 0.5 sem. | P1.9 |
| P1.11 | Configuration OS de base des nœuds (NTP, DNS, bonding, SSH keys) via Kayobe | Équipe Cloud | 0.5 sem. | P1.10 |

### 3.3 Critères Go/No-Go → Phase 2

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G1.1 | 21 nœuds physiquement installés et sous tension | Exploitant DC | Oui |
| G1.2 | Fabric leaf-spine opérationnelle (BGP sessions established, tous VLANs fonctionnels) | Équipe réseau | Oui |
| G1.3 | IPMI accessible sur tous les nœuds (VLAN 10 isolé) | Équipe infrastructure | Oui |
| G1.4 | Seed opérationnel (Bifrost, registry Docker) | Équipe Cloud | Oui |
| G1.5 | Tous les nœuds overcloud provisionnés en Rocky Linux 9 | Équipe Cloud | Oui |
| G1.6 | Connectivité validée sur tous les réseaux (mgmt, API, tunnel, stockage, provider) | Équipe réseau | Oui |
| G1.7 | Bonding LACP actif sur toutes les interfaces critiques | Équipe réseau | Oui |

### 3.4 Risques Phase 1

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R1.1 | Matériel défectueux à réception (DOA) | Faible | Moyen — délai remplacement | Commander 1-2 nœuds supplémentaires (spare) |
| R1.2 | Erreur de câblage réseau (mauvais VLAN, mauvais trunk) | Moyenne | Moyen — délai debug réseau | Schéma de câblage détaillé (LLD), validation systématique post-câblage |
| R1.3 | Incompatibilité firmware BMC avec Bifrost/IPMI | Faible | Élevé — provisioning impossible | Tester le workflow Bifrost sur 1 nœud avant de provisionner les 20 autres |

---

## 4. Phase 2 : Staging (M2 → M3)

### 4.1 Objectifs

- Déployer un environnement staging OpenStack complet via Kayobe
- Valider le workflow de déploiement de bout en bout
- Tester les services core (Nova, Neutron/OVN, Cinder/Ceph, Keystone, Glance, Horizon)
- Documenter les procédures opérationnelles (runbooks)

### 4.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P2.1 | Configuration de l'inventaire Kayobe staging (3 contrôleurs, 2 compute, 3 Ceph OSD) | Équipe Cloud | 0.5 sem. | G1.* |
| P2.2 | Déploiement `kayobe overcloud host configure` (hardening OS, Docker, NTP, bonding) | Équipe Cloud | 0.5 sem. | P2.1 |
| P2.3 | Déploiement Ceph staging (3 nœuds OSD, pools RBD) via ceph-ansible intégré | Équipe Cloud | 1 sem. | P2.2 |
| P2.4 | Déploiement OpenStack staging via `kayobe overcloud service deploy` | Équipe Cloud | 1 sem. | P2.3 |
| P2.5 | Validation des services core : Keystone auth, Glance image upload, Nova instance boot, Cinder volume create/attach, Neutron network/subnet/router | Équipe Cloud | 1 sem. | P2.4 |
| P2.6 | Validation Horizon (accès web, création de ressources) | Équipe Cloud | 0.5 sem. | P2.4 |
| P2.7 | Déploiement monitoring staging (Prometheus, Grafana, OpenSearch) | Équipe Cloud | 0.5 sem. | P2.4 |
| P2.8 | Test de rolling upgrade Kolla-Ansible (simulation de mise à jour) | Équipe Cloud | 0.5 sem. | P2.5 |
| P2.9 | Rédaction des runbooks opérationnels (day-2 operations, troubleshooting) | Équipe Cloud | 1 sem. | P2.5 |
| P2.10 | Revue d'architecture post-staging (ajustements éventuels) | Architecte SI | 0.5 sem. | P2.5 |

### 4.3 Critères Go/No-Go → Phase 3

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G2.1 | Services core OpenStack opérationnels sur staging | Équipe Cloud | Oui |
| G2.2 | Workflow complet validé : création réseau → boot VM → attach volume → accès Internet | Équipe Cloud | Oui |
| G2.3 | Monitoring opérationnel (dashboards Grafana, logs OpenSearch) | Équipe Cloud | Oui |
| G2.4 | Ceph cluster staging healthy (HEALTH_OK, pools fonctionnels) | Équipe Cloud | Oui |
| G2.5 | Rolling upgrade testé avec succès | Équipe Cloud | Oui |
| G2.6 | Runbooks opérationnels rédigés et relus | Équipe Cloud | Oui |
| G2.7 | Aucun bug bloquant identifié | Chef de projet | Oui |

### 4.4 Risques Phase 2

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R2.1 | Échec du déploiement Kolla-Ansible (erreur de configuration, incompatibilité versions) | Moyenne | Élevé — délai de résolution | Environnement staging = droit à l'erreur. Utiliser des versions stables de Kayobe/Kolla. Support communautaire ou expert externe. |
| R2.2 | Performance Ceph insuffisante en staging (sous-dimensionnement NVMe) | Faible | Moyen — pas représentatif de la prod | Le staging utilise un sous-ensemble de nœuds. Le benchmark sera fait en production. |
| R2.3 | Incompatibilité OVN avec les workflows réseau attendus | Faible | Élevé — choix architectural remis en cause | Tester exhaustivement les scénarios réseau en staging (DVR, floating IP, provider networks, security groups) |

---

## 5. Phase 3 : Production (M3 → M5)

### 5.1 Objectifs

- Déployer l'environnement de production OpenStack complet (21 nœuds)
- Configurer le cluster Ceph production all-flash NVMe
- Activer TLS everywhere (interne + externe) via Vault PKI
- Appliquer le hardening complet (CIS Benchmark, SELinux, containers)
- Déployer Barbican + Vault pour la gestion des secrets et le chiffrement

### 5.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P3.1 | Configuration inventaire Kayobe production (3 contrôleurs, 10 compute, 5 Ceph OSD, 3 réseau/monitoring) | Équipe Cloud | 0.5 sem. | G2.* |
| P3.2 | Déploiement `kayobe overcloud host configure` sur tous les nœuds prod | Équipe Cloud | 1 sem. | P3.1 |
| P3.3 | Déploiement Ceph production (5 nœuds OSD all-flash, pools volumes/images/backups) | Équipe Cloud + Stockage | 1.5 sem. | P3.2 |
| P3.4 | Benchmark Ceph (fio, rados bench — validation IOPS/latence) | Équipe Cloud + Stockage | 0.5 sem. | P3.3 |
| P3.5 | Configuration PKI Vault (Root CA, Intermediate CA, rôles OpenStack) | Équipe Cloud + RSSI | 1 sem. | P3.2 |
| P3.6 | Génération et déploiement des certificats TLS (interne + externe) | Équipe Cloud | 0.5 sem. | P3.5 |
| P3.7 | Déploiement OpenStack production (`kayobe overcloud service deploy`) avec TLS | Équipe Cloud | 1.5 sem. | P3.3, P3.6 |
| P3.8 | Déploiement Barbican (backend Vault) + types de volumes chiffrés | Équipe Cloud | 0.5 sem. | P3.7 |
| P3.9 | Application CIS Benchmark Rocky Linux 9 Level 2 (playbook Kayobe custom) | Équipe Cloud + RSSI | 1 sem. | P3.7 |
| P3.10 | Hardening conteneurs Kolla (capabilities, read-only, no-new-privileges) | Équipe Cloud | 0.5 sem. | P3.7 |
| P3.11 | SELinux enforcing — validation fonctionnelle post-hardening | Équipe Cloud + RSSI | 0.5 sem. | P3.9 |
| P3.12 | Déploiement monitoring production (Prometheus, Grafana, OpenSearch, Alertmanager) | Équipe Cloud | 1 sem. | P3.7 |
| P3.13 | Configuration des alertes Prometheus et OpenSearch (seuils, destinations) | Équipe Cloud | 0.5 sem. | P3.12 |
| P3.14 | Validation complète de la production (tests fonctionnels, smoke tests) | Équipe Cloud | 0.5 sem. | P3.7-P3.13 |

### 5.3 Critères Go/No-Go → Phase 4

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G3.1 | OpenStack production opérationnel (tous les services core) | Équipe Cloud | Oui |
| G3.2 | Ceph HEALTH_OK, benchmark IOPS conforme aux attentes | Équipe Cloud + Stockage | Oui |
| G3.3 | TLS actif sur tous les endpoints (interne + externe), certificats valides | RSSI | Oui |
| G3.4 | CIS Benchmark appliqué, rapport de conformité généré | RSSI | Oui |
| G3.5 | SELinux enforcing sur tous les nœuds, aucun AVC bloquant | RSSI | Oui |
| G3.6 | Monitoring opérationnel, alertes configurées et testées | Équipe Cloud | Oui |
| G3.7 | Barbican + Vault opérationnels, chiffrement des volumes fonctionnel | Équipe Cloud | Oui |
| G3.8 | Audit de sécurité interne (scan Trivy images, vérification hardening) | RSSI | Oui |

### 5.4 Risques Phase 3

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R3.1 | TLS interne casse la communication inter-services | Moyenne | Élevé — services inopérants | Tester TLS interne en staging d'abord. Prévoir un rollback (disable TLS internal temporaire) |
| R3.2 | Hardening CIS incompatible avec Kolla-Ansible (conteneurs qui ne démarrent pas) | Moyenne | Élevé — régression fonctionnelle | Appliquer le CIS par blocs, tester chaque bloc. Documenter les dérogations. |
| R3.3 | Performance Ceph dégradée sous charge réelle | Faible | Élevé — impact workloads | Benchmark approfondi (fio, rados bench). Tuning OSD (bluestore, rocksdb cache). |

---

## 6. Phase 4 : Intégration SI (M5 → M6)

### 6.1 Objectifs

- Intégrer l'authentification avec l'annuaire d'entreprise (LDAP/OIDC)
- Configurer l'intégration DNS (Designate ou délégation de zone)
- Connecter les logs au SIEM d'entreprise
- Mettre en place les sauvegardes externalisées
- Intégrer le pipeline CI/CD (Terraform, Packer)

### 6.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P4.1 | Intégration Keystone ↔ IdP corporate (OIDC/SAML via Keycloak ou ADFS) | Équipe Cloud + IAM | 1 sem. | G3.* |
| P4.2 | Configuration MFA pour les accès administratifs | Équipe Cloud + RSSI | 0.5 sem. | P4.1 |
| P4.3 | Mapping groupes AD → projets/rôles Keystone | Équipe Cloud + IAM | 0.5 sem. | P4.1 |
| P4.4 | Intégration DNS : délégation de zone `cloud.corp.example.com` + Designate | Équipe Cloud + Réseau | 1 sem. | G3.* |
| P4.5 | Intégration BGP : peering spine switches ↔ routeur corporate | Équipe réseau | 1 sem. | G3.* |
| P4.6 | Export logs vers le SIEM (Keystone CADF, auditd, OVN ACL → Syslog/Kafka) | Équipe Cloud + RSSI | 1 sem. | G3.* |
| P4.7 | Déploiement sauvegarde externalisée (Veeam/Commvault for OpenStack ou scripts cron) | Équipe Cloud + Backup | 1 sem. | G3.* |
| P4.8 | Configuration politique de snapshot Cinder (cron, rétention) | Équipe Cloud | 0.5 sem. | P4.7 |
| P4.9 | Intégration CI/CD : provider Terraform OpenStack, pipeline GitLab CI | Équipe Cloud + DevOps | 1 sem. | G3.* |
| P4.10 | Build d'images Packer hardened (Rocky 9 + CIS) dans le pipeline CI | Équipe Cloud + DevOps | 0.5 sem. | P4.9 |
| P4.11 | Intégration monitoring SI (Zabbix Agent 2 ou export Prometheus → Centreon) | Équipe Cloud + Monitoring | 0.5 sem. | G3.* |
| P4.12 | Configuration Alertmanager → ITSM (ServiceNow/GLPI) webhook | Équipe Cloud + Ops | 0.5 sem. | P4.11 |
| P4.13 | Déploiement Fail2ban sur bastion et contrôleurs | Équipe Cloud + RSSI | 0.5 sem. | G3.* |

### 6.3 Critères Go/No-Go → Phase 5

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G4.1 | SSO fonctionnel : un utilisateur AD peut se connecter à Horizon et à l'API CLI | Équipe Cloud + IAM | Oui |
| G4.2 | MFA actif pour les comptes admin | RSSI | Oui |
| G4.3 | DNS résolvable depuis le réseau corporate (`api.cloud.corp.example.com`) | Équipe réseau | Oui |
| G4.4 | Logs de sécurité visibles dans le SIEM d'entreprise | RSSI | Oui |
| G4.5 | Backup testé : restauration d'un volume réussie | Équipe Cloud | Oui |
| G4.6 | Pipeline CI/CD fonctionnel : `terraform plan/apply` crée des ressources OpenStack | Équipe DevOps | Oui |
| G4.7 | BGP peering actif, floating IP routables depuis le réseau corporate | Équipe réseau | Oui |

### 6.4 Risques Phase 4

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R4.1 | Indisponibilité de l'IdP corporate (pas de Keycloak/ADFS existant) | Moyenne | Élevé — retarde l'intégration IAM | Prévoir le déploiement d'un Keycloak dédié sur les infra VMs Kayobe |
| R4.2 | Mapping OIDC incorrect (utilisateurs dans le mauvais projet) | Moyenne | Moyen — problème de sécurité | Tests exhaustifs des mappings en staging. Revue par le RSSI. |
| R4.3 | Volume de logs SIEM sous-estimé (saturation du SIEM corporate) | Faible | Moyen — perte de visibilité sécurité | Dimensionner avec l'équipe SIEM en amont. Filtrage pré-export. |

---

## 7. Phase 5 : Validation (M6 → M7)

### 7.1 Objectifs

- Valider la haute disponibilité (panne de nœud, failover)
- Tester les performances sous charge
- Réaliser un audit de sécurité (scan, pentest, revue)
- Tester le PRA (Plan de Reprise d'Activité)
- Réaliser un dry-run de l'audit HDS

### 7.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P5.1 | Test HA control plane : arrêt d'un contrôleur, vérification du failover VIP/Galera/RabbitMQ | Équipe Cloud | 0.5 sem. | G4.* |
| P5.2 | Test HA compute : évacuation des VMs lors de l'arrêt d'un hyperviseur | Équipe Cloud | 0.5 sem. | G4.* |
| P5.3 | Test HA Ceph : retrait d'un OSD, vérification de la reconstruction | Équipe Cloud + Stockage | 0.5 sem. | G4.* |
| P5.4 | Test HA réseau : coupure d'un leaf switch, vérification du re-routage | Équipe réseau | 0.5 sem. | G4.* |
| P5.5 | Tests de performance : benchmark Nova (boot time, density), Cinder (IOPS), Neutron (throughput overlay) | Équipe Cloud | 1 sem. | G4.* |
| P5.6 | Test de charge : simulation de 50-100 VMs simultanées, pics d'API | Équipe Cloud | 0.5 sem. | P5.5 |
| P5.7 | Scan de vulnérabilités : Trivy (images Kolla), OpenSCAP (OS hôtes), Nessus/Qualys (réseau) | RSSI | 1 sem. | G4.* |
| P5.8 | Test d'intrusion (pentest) externe et interne (optionnel, recommandé pour HDS) | RSSI + prestataire | 1 sem. | G4.* |
| P5.9 | Test PRA : simulation de perte du site primaire, bascule sur le site DR (pilot light) | Équipe Cloud | 1 sem. | G4.* |
| P5.10 | Dry-run audit HDS : vérification de toutes les évidences documentaires et techniques | RSSI + Qualité | 1 sem. | P5.1-P5.9 |
| P5.11 | Remédiation des findings du dry-run | Équipe Cloud + RSSI | 1 sem. | P5.10 |

### 7.3 Critères Go/No-Go → Phase 6

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G5.1 | Failover control plane validé (perte de 1 nœud sans interruption de service) | Équipe Cloud | Oui |
| G5.2 | Failover compute validé (VMs évacuées avec succès) | Équipe Cloud | Oui |
| G5.3 | Ceph reconstruction après perte d'un OSD réussie | Équipe Cloud + Stockage | Oui |
| G5.4 | Performances conformes aux SLA définis (boot VM <30s, IOPS Cinder conforme) | Équipe Cloud | Oui |
| G5.5 | Aucune vulnérabilité critique non remédiée | RSSI | Oui |
| G5.6 | PRA testé avec succès (RPO/RTO conformes) | Équipe Cloud | Oui |
| G5.7 | Dry-run HDS satisfaisant (>80% des évidences présentes) | RSSI + Qualité | Oui |
| G5.8 | Approbation du RSSI pour la mise en production | RSSI | Oui |

### 7.4 Risques Phase 5

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R5.1 | Failover HA non fonctionnel (split-brain Galera, VIP qui ne bascule pas) | Moyenne | Critique — retarde le go-live | Tester en staging d'abord. Prévoir un créneau de remédiation. |
| R5.2 | Vulnérabilités critiques découvertes lors du scan | Moyenne | Élevé — remédiation nécessaire avant go-live | Prévoir une marge de 1 semaine de remédiation dans le planning |
| R5.3 | PRA échoue (RBD mirroring non fonctionnel ou RPO/RTO non conformes) | Faible | Critique — exigence HDS non satisfaite | Valider le mirroring Ceph en staging. Prévoir un plan B (backup/restore). |

---

## 8. Phase 6 : Go-Live (M7 → M8)

### 8.1 Objectifs

- Migrer les premiers workloads pilotes sur le cloud privé
- Monter en charge progressivement
- Assurer une période de hypercare (support renforcé)
- Transférer les connaissances à l'équipe d'exploitation (run)

### 8.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P6.1 | Identification et sélection des workloads pilotes (2-5 applications non critiques) | Architecte SI + Équipes applicatives | 0.5 sem. | G5.* |
| P6.2 | Création des projets Keystone, quotas, réseaux, security groups pour les pilotes | Équipe Cloud | 0.5 sem. | P6.1 |
| P6.3 | Migration/déploiement des workloads pilotes | Équipes applicatives + Cloud | 1 sem. | P6.2 |
| P6.4 | Validation fonctionnelle des workloads pilotes (tests applicatifs, performances) | Équipes applicatives | 0.5 sem. | P6.3 |
| P6.5 | Hypercare — semaine 1 : support renforcé 12/7, monitoring proactif | Équipe Cloud | 1 sem. | P6.3 |
| P6.6 | Onboarding progressif des équipes applicatives (formation API, CLI, Terraform) | Équipe Cloud + DevOps | 1 sem. | P6.3 |
| P6.7 | Montée en charge : ajout de workloads supplémentaires (5-10 applications) | Équipes applicatives + Cloud | 1 sem. | P6.5 |
| P6.8 | Hypercare — semaine 2-3 : support 8/5, analyse des incidents | Équipe Cloud | 2 sem. | P6.7 |
| P6.9 | Transfert au run : documentation ops, astreinte, procédures d'escalade | Équipe Cloud → Ops | 0.5 sem. | P6.8 |
| P6.10 | Bilan de mise en production (REX, points d'amélioration) | Chef de projet | 0.5 sem. | P6.8 |

### 8.3 Critères Go/No-Go → Phase 7

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G6.1 | Workloads pilotes fonctionnels depuis >2 semaines sans incident majeur | Équipes applicatives | Oui |
| G6.2 | SLA respectés (disponibilité >99.9%, performances conformes) | Équipe Cloud | Oui |
| G6.3 | Équipe run opérationnelle (astreinte, documentation, accès) | Chef de projet | Oui |
| G6.4 | Aucun incident de sécurité en période de hypercare | RSSI | Oui |
| G6.5 | REX formalisé, plan d'amélioration identifié | Chef de projet | Oui |

### 8.4 Risques Phase 6

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R6.1 | Régression en charge réelle (problèmes non détectés en staging) | Moyenne | Élevé — impact utilisateurs | Hypercare avec monitoring renforcé. Procédure de rollback applicatif. |
| R6.2 | Résistance au changement des équipes applicatives | Moyenne | Moyen — adoption lente | Formation, accompagnement, documentation claire, champions par équipe |
| R6.3 | Incidents en cascade (effet domino d'un bug OpenStack) | Faible | Critique — perte de confiance | Limiter les workloads pilotes aux applications non critiques. Failback possible. |

---

## 9. Phase 7 : Certification HDS (M8 → M14)

### 9.1 Objectifs

- Préparer l'ensemble des évidences documentaires et techniques pour l'audit HDS
- Passer l'audit de certification par un organisme accrédité COFRAC
- Remédier aux éventuelles non-conformités identifiées par l'auditeur
- Obtenir la certification HDS (activités 1 à 6)

### 9.2 Activités détaillées

| # | Activité | Responsable | Durée | Dépendances |
|---|---|---|---|---|
| P7.1 | Mise en place du SMSI ISO 27001 (politique, périmètre, déclaration d'applicabilité, appréciation des risques) | RSSI + Qualité | 4 sem. | G6.* |
| P7.2 | Rédaction/finalisation de la documentation HDS (PSSI, PCA/PRA, procédures d'exploitation, registre des traitements) | RSSI + Qualité + DPO | 4 sem. | P7.1 |
| P7.3 | Audit interne ISO 27001 (simulation d'audit) | RSSI + Auditeur interne | 2 sem. | P7.2 |
| P7.4 | Remédiation des findings de l'audit interne | Équipe Cloud + RSSI | 2 sem. | P7.3 |
| P7.5 | Sélection de l'organisme certificateur accrédité COFRAC | Direction + RSSI | 1 sem. | P7.1 |
| P7.6 | Audit de certification — Étape 1 : revue documentaire | Auditeur COFRAC | 1 sem. | P7.4 |
| P7.7 | Remédiation post-étape 1 (si non-conformités documentaires) | RSSI + Qualité | 2 sem. | P7.6 |
| P7.8 | Audit de certification — Étape 2 : audit sur site (évidences techniques, interviews) | Auditeur COFRAC | 1 sem. | P7.7 |
| P7.9 | Remédiation post-étape 2 (non-conformités mineures, observations) | Équipe Cloud + RSSI | 2-4 sem. | P7.8 |
| P7.10 | Obtention du certificat HDS | Organisme COFRAC | 2-4 sem. | P7.9 |

### 9.3 Critères de succès

| # | Critère | Valideur | Obligatoire |
|---|---|---|---|
| G7.1 | SMSI ISO 27001 opérationnel et documenté | RSSI + Qualité | Oui |
| G7.2 | Audit étape 1 passé sans non-conformité majeure | Auditeur COFRAC | Oui |
| G7.3 | Audit étape 2 passé sans non-conformité majeure | Auditeur COFRAC | Oui |
| G7.4 | Toutes les non-conformités mineures remédiées dans les délais | RSSI | Oui |
| G7.5 | Certificat HDS délivré | Organisme COFRAC | Oui |

### 9.4 Risques Phase 7

| # | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R7.1 | Non-conformité majeure lors de l'audit (SMSI insuffisant) | Moyenne | Critique — certification reportée de 3-6 mois | Audit interne rigoureux en amont. Accompagnement par un consultant ISO 27001/HDS. |
| R7.2 | Délai de prise de rendez-vous avec l'organisme COFRAC (>2 mois) | Moyenne | Moyen — retarde la certification | Contacter l'organisme dès M6 pour réserver un créneau. |
| R7.3 | Évolutions réglementaires HDS pendant le processus | Faible | Moyen — exigences supplémentaires | Veille réglementaire continue (ANS, CNIL). |

---

## 10. Équipe projet

### 10.1 Composition et rôles

| Rôle | ETP | Phases d'implication | Responsabilités |
|---|---|---|---|
| **Chef de projet / Scrum Master** | 1.0 | Toutes (M0-M14) | Pilotage, coordination, reporting, gestion des risques, comité de pilotage |
| **Architecte SI / Cloud** | 0.5 | M0-M8 | Architecture cible, décisions techniques, revues, ADR |
| **Ingénieur Cloud Kayobe (Lead)** | 1.0 | M0-M8 | Déploiement Kayobe/Kolla, configuration, troubleshooting |
| **Ingénieur Cloud Kayobe (Build)** | 1.0 | M1-M7 | Build, tests, documentation opérationnelle |
| **Ingénieur réseau** | 0.5 | M1-M6 | Fabric leaf-spine, VLANs, BGP, firewall |
| **Ingénieur stockage Ceph** | 0.5 | M2-M5 | Déploiement Ceph, tuning, benchmark |
| **RSSI / Ingénieur sécurité** | 0.5 | M0-M14 | Hardening, PKI, conformité, audit HDS |
| **DPO** | 0.1 | M0-M1, M7-M14 | AIPD, registre des traitements, conformité RGPD |
| **Expert Kayobe externe** (optionnel) | 0.5 | M1-M5 | Accompagnement, résolution de problèmes complexes |
| **Responsable Qualité / ISO** | 0.5 | M8-M14 | SMSI ISO 27001, documentation HDS, audit interne |
| **Exploitant datacenter** | 0.2 | M1-M2 | Rack & stack, câblage, alimentation |

### 10.2 RACI simplifié

| Activité | Chef de projet | Architecte | Cloud Lead | Réseau | RSSI | DSI |
|---|---|---|---|---|---|---|
| Validation architecture | I | A/R | C | C | C | A |
| Déploiement Kayobe | I | C | A/R | C | I | I |
| Hardening / sécurité | I | C | R | C | A/R | I |
| Intégration SI | I | C | R | R | C | I |
| Tests HA / validation | A | C | R | R | R | I |
| Go-live | A | C | R | C | R | A |
| Certification HDS | I | C | C | I | A/R | A |

*A = Accountable, R = Responsible, C = Consulted, I = Informed*

### 10.3 Total ETP estimé

- **Phase build (M0-M8)** : ~5.5 ETP
- **Phase certification (M8-M14)** : ~2.5 ETP
- **Total effort** : ~55 homme-mois

---

## 11. Risques transverses

### 11.1 Top 10 des risques projet

| # | Risque | Probabilité | Impact | Phase(s) | Mitigation |
|---|---|---|---|---|---|
| RT.1 | **Délai procurement matériel** | Moyenne | Élevé | Ph.0-1 | Commander tôt, fournisseurs alternatifs, spares |
| RT.2 | **Compétences Kayobe/OpenStack insuffisantes** | Moyenne | Élevé | Ph.1-3 | Formation + expert externe |
| RT.3 | **TLS everywhere instable** | Moyenne | Élevé | Ph.3 | Test en staging, rollback possible |
| RT.4 | **Certification HDS non obtenue au 1er audit** | Moyenne | Critique | Ph.7 | Audit interne rigoureux, consultant ISO |
| RT.5 | **Sous-dimensionnement RabbitMQ** | Moyenne | Élevé | Ph.3-6 | Dimensionnement RAM/disque dédié, monitoring |
| RT.6 | **Split-brain Galera** | Faible | Critique | Ph.3-6 | Architecture réseau redondante, liens dédiés |
| RT.7 | **Résistance au changement** | Moyenne | Moyen | Ph.6 | Formation, communication, quick wins |
| RT.8 | **Indisponibilité des équipes (conflits de priorité)** | Moyenne | Élevé | Toutes | Engagement formel du DSI, ETP dédiés |
| RT.9 | **Vulnérabilité 0-day sur un composant OpenStack** | Faible | Élevé | Ph.3-6 | Patch management <72h, segmentation réseau |
| RT.10 | **Dérive du périmètre (scope creep)** | Moyenne | Moyen | Toutes | Cadrage strict, change control, comité de pilotage |

---

## 12. Plan de communication

### 12.1 Instances de gouvernance

| Instance | Fréquence | Participants | Objectif |
|---|---|---|---|
| **Comité de pilotage (COPIL)** | Mensuel | DSI, RSSI, Chef de projet, Architecte | Arbitrages, budget, risques, jalons |
| **Comité technique (COTECH)** | Hebdomadaire | Chef de projet, Cloud Lead, Réseau, Stockage, RSSI | Avancement technique, blocages, décisions |
| **Stand-up quotidien** | Quotidien (Ph.1-6) | Équipe Cloud | Avancement, blocages, coordination |
| **Revue de sécurité** | Bimensuelle | RSSI, Cloud Lead, DPO | Conformité, vulnérabilités, audit prep |
| **Comité Go/No-Go** | À chaque fin de phase | DSI, RSSI, Chef de projet, Architecte | Validation passage à la phase suivante |

### 12.2 Communications projet

| Communication | Cible | Fréquence | Canal | Contenu |
|---|---|---|---|---|
| **Newsletter projet** | Toutes les parties prenantes | Mensuelle | Email | Avancement, jalons atteints, prochaines étapes |
| **Rapport d'avancement** | DSI, Direction Infrastructure | Bimensuel | Confluence / Document | KPI, risques, budget, planning |
| **Alerte bloquante** | DSI, RSSI, Architecte | À la demande | Email + réunion urgente | Risque matérialisé, décision requise |
| **Communication go-live** | Tous les collaborateurs SI | J-14 / J-7 / J-day | Email + intranet | Annonce du cloud privé, modalités d'accès |
| **Formation utilisateurs** | Équipes applicatives | Ph.6 | Atelier (2h) + wiki | API, CLI, Horizon, Terraform, bonnes pratiques |

### 12.3 Livrables documentaires par phase

| Phase | Livrables |
|---|---|
| Phase 0 | Plan de transformation (ce document), AIPD v1, PSSI v1, dépôt Git Kayobe |
| Phase 1 | PV de recette physique, schéma de câblage as-built, rapport de tests réseau |
| Phase 2 | Rapport de déploiement staging, runbooks opérationnels v1, revue d'architecture |
| Phase 3 | Rapport de déploiement production, rapport CIS Benchmark, rapport scan Trivy, certificats TLS |
| Phase 4 | Documentation intégration SI, procédures backup, pipeline CI/CD documenté |
| Phase 5 | Rapport de tests HA, rapport de performance, rapport de pentest, rapport dry-run HDS |
| Phase 6 | PV de mise en production, REX go-live, documentation run |
| Phase 7 | SMSI ISO 27001, dossier de certification HDS, rapport d'audit, certificat HDS |

---

## 13. Synthèse

Ce plan de transformation couvre l'intégralité du cycle de déploiement d'un cloud privé OpenStack via Kayobe, depuis la préparation (M0) jusqu'à la certification HDS (M14). L'approche phasée avec critères Go/No-Go à chaque transition garantit la maîtrise des risques et la qualité du déploiement.

Les facteurs critiques de succès sont :

1. **L'engagement du DSI** pour sécuriser les ETP et le budget sur 14 mois
2. **L'accompagnement expert Kayobe** pendant les phases de build (M1-M5)
3. **L'implication précoce du RSSI et du DPO** pour la conformité HDS/RGPD
4. **La rigueur du staging** comme environnement de validation avant la production
5. **La communication** régulière avec toutes les parties prenantes

---

*Document généré par l'agent samourai-transformation-writer — Mission OpenStack Kolla-Ansible / Kayobe — 2026-06-01*
