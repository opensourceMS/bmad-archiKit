---
title: "Note de cadrage"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-cadrage-writer"
created: 2026-06-01
updated: 2026-06-01
status: validé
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

# Note de cadrage — Cloud privé OpenStack Kolla-Ansible / Kayobe

**Version** : 1.0
**Date** : 01/06/2026
**Statut** : Soumis pour validation
**Classification** : Confidentiel — Diffusion restreinte

---

## 1. Objet et périmètre du projet

### 1.1 Objet

La présente note de cadrage formalise le projet de déploiement d'un **cloud privé d'entreprise** basé sur **OpenStack**, déployé via **Kolla-Ansible** et orchestré par **Kayobe**, sur une infrastructure bare-metal de 21 nœuds. Ce cloud privé a vocation à devenir la plateforme IaaS (Infrastructure-as-a-Service) de référence du Système d'Information interne de l'entreprise.

### 1.2 Périmètre fonctionnel

Le projet couvre la conception, le déploiement, la mise en service et la mise en exploitation d'une plateforme cloud privée complète, incluant :

- **Compute** : Provisioning de machines virtuelles (Nova) sur 10 hyperviseurs KVM
- **Stockage** : Stockage block (Cinder), images (Glance), objets (Swift/RGW) sur cluster Ceph all-flash NVMe
- **Réseau** : Réseau virtuel SDN (Neutron/OVN) avec segmentation, security groups, floating IP
- **Identité** : Gestion des identités et autorisations (Keystone) fédérée avec l'annuaire d'entreprise
- **Sécurité** : Chiffrement (Barbican/Vault), PKI, TLS, conformité RGPD et HDS
- **Monitoring** : Supervision (Prometheus/Grafana) et centralisation des logs (OpenSearch)
- **PRA** : Plan de reprise d'activité de type Pilot Light avec réplication Ceph RBD mirroring

---

## 2. Contexte et enjeux stratégiques

### 2.1 Contexte

L'entreprise opère un Système d'Information dont l'infrastructure repose actuellement sur des serveurs physiques dédiés par application, avec un faible taux de mutualisation et une agilité limitée. Le time-to-market pour la mise à disposition d'environnements applicatifs (développement, recette, production) est incompatible avec les objectifs de transformation numérique.

Par ailleurs, l'entreprise traite ou est susceptible de traiter des **données de santé**, imposant une conformité au référentiel **HDS** (Hébergement de Données de Santé) certifié par un organisme accrédité COFRAC, ainsi qu'au **RGPD** (Règlement Général sur la Protection des Données).

### 2.2 Enjeux stratégiques

| Enjeu | Description |
|---|---|
| **Souveraineté** | Maîtrise complète de l'hébergement et du cycle de vie des données. Aucune dépendance à un hyperscaler étranger. Immunité aux lois extraterritoriales (Cloud Act, FISA). |
| **Agilité SI** | Mise à disposition de ressources en self-service via API standardisées. Réduction du délai de provisioning de semaines à minutes. |
| **Rationalisation des coûts** | Passage d'un modèle CAPEX rigide (serveurs dédiés) à un modèle de ressources partagées avec facturation interne à l'usage. |
| **Conformité réglementaire** | Mise en conformité RGPD et HDS pour l'hébergement de données personnelles et de santé. Anticipation de la directive NIS2. |
| **Standardisation** | Uniformisation des environnements (dev, recette, production) via des templates et APIs OpenStack. |
| **Réversibilité** | OpenStack est un standard ouvert évitant le vendor lock-in. APIs compatibles avec les principaux clouds publics pour une stratégie hybride future. |

---

## 3. Objectifs (SMART)

| # | Objectif | Spécifique | Mesurable | Atteignable | Réaliste | Temporel |
|---|---|---|---|---|---|---|
| O1 | **Déployer un cloud privé HA** opérationnel avec 21 nœuds bare-metal | Plateforme OpenStack (Nova, Neutron/OVN, Cinder/Ceph, Keystone, Glance, Horizon) | SLA 99,9% du control plane, 0 SPOF | Architecture HA validée (3 contrôleurs, Galera, RabbitMQ quorum) | Dimensionnement Option B validé | **M+6** |
| O2 | **Atteindre la conformité HDS/RGPD** pour les workloads de santé | Chiffrement TLS everywhere, LUKS volumes, RBAC, audit trail, AIPD | Certification HDS obtenue | Pré-audit + plan de remédiation + SMSI ISO 27001 | Processus de 6-12 mois identifié | **M+14** |
| O3 | **Héberger 200 à 500 VMs** applicatives en production | VMs métier migrant depuis l'infrastructure legacy | Nombre de VMs, taux d'utilisation CPU/RAM/stockage | 10 nœuds compute × 512 Go RAM = capacité suffisante | Plan de migration par vagues | **M+9** |
| O4 | **Réduire le time-to-provision** de 2 semaines à < 15 minutes | Self-service via API/Horizon/Terraform | Temps moyen de provisioning mesuré | APIs OpenStack, templates Heat/Terraform | Formation des équipes applicatives | **M+6** |
| O5 | **Garantir un RPO < 15 min et RTO < 4h** via le PRA Pilot Light | Réplication Ceph RBD mirroring vers site secondaire | Lag RBD mirror, temps de bascule testé | Architecture Pilot Light validée | Site secondaire identifié et lien inter-sites disponible | **M+9** |

---

## 4. Périmètre technique

### 4.1 In-scope

| Domaine | Éléments inclus |
|---|---|
| **Infrastructure physique** | 21 nœuds (1 seed + 3 contrôleurs + 10 compute + 5 OSD Ceph + 2 réseau), fabric leaf-spine (2 spines + 3 leaves), câblage 25 GbE/100 GbE |
| **Système d'exploitation** | Rocky Linux 9 avec hardening CIS Benchmark Level 2, SELinux enforcing |
| **Orchestration** | Kayobe (provisioning bare-metal via Bifrost, configuration OS, déploiement OpenStack via Kolla-Ansible) |
| **Services OpenStack** | Nova, Neutron (OVN), Cinder, Keystone, Glance, Horizon, Barbican, Heat, HAProxy, Keepalived, MariaDB Galera, RabbitMQ |
| **Stockage** | Ceph all-flash NVMe (30 OSD, 5 nœuds, ~75 To utile), pools : volumes, images, vms, backups |
| **Réseau SDN** | OVN (routage distribué natif), 9 VLANs (IPMI, management, API interne/externe, tunnel, Ceph public/cluster, provider, floating IP) |
| **Sécurité** | TLS interne et externe (Vault PKI), chiffrement au repos (LUKS/Barbican + dm-crypt OSD), MFA, RBAC Keystone, SELinux, Fail2ban, audit trail CADF |
| **Secrets/PKI** | HashiCorp Vault HA (3 nœuds) + Barbican. Rotation automatique des certificats (90 jours). |
| **Monitoring** | Prometheus + Grafana + Alertmanager + OpenSearch (natif Kayobe) |
| **Intégration SI** | Fédération Keystone OIDC/SAML avec IdP corporate (AD/Keycloak), DNS (Designate), export SIEM, intégration monitoring (Zabbix/Centreon), CI/CD (Terraform) |
| **Backup** | mariabackup (Galera), snapshots RBD (Cinder), Vault snapshots, configuration Git |
| **PRA** | Pilot Light : mini-cluster secondaire + RBD mirroring (RPO < 15 min, RTO < 4h) |
| **Environnements** | Multi-environnement Kayobe : staging + production |
| **Documentation** | DAT, HLD, LLD, note de cadrage, backlog technique, plan de transformation, ADR, runbooks |

### 4.2 Out-of-scope

| Élément | Justification |
|---|---|
| **Migration applicative** | Le projet livre la plateforme IaaS. La migration des applications est un projet distinct piloté par les équipes applicatives. |
| **Kubernetes / PaaS** | Pas de déploiement Magnum ou Kubernetes dans cette phase. Éligible en phase 2. |
| **Object storage avancé (Swift/RGW)** | Ceph RGW déployé en mode minimal. Pas de fonctionnalités S3 avancées (lifecycle policies, replication cross-region). |
| **Load Balancer as-a-Service** | Octavia non inclus dans le périmètre initial. À évaluer en phase 2. |
| **Shared Filesystem (Manila)** | CephFS/Manila non déployé. Évaluation en phase 2. |
| **Facturation interne (CloudKitty)** | Metering activé (Ceilometer/Gnocchi), mais l'outil de refacturation interne est hors périmètre. |
| **Datacenter physique** | Travaux datacenter (rack, alimentation, refroidissement) à la charge de l'exploitant DC. |
| **Certification HDS opérationnelle** | Le projet met en place les prérequis techniques. La démarche de certification (SMSI, audits) est un chantier parallèle piloté par le RSSI. |
| **Formation des utilisateurs finaux** | Formation des équipes applicatives à l'utilisation d'OpenStack hors périmètre projet (chantier parallèle). |

---

## 5. Parties prenantes et gouvernance

### 5.1 Parties prenantes

| Partie prenante | Rôle | Responsabilités clés |
|---|---|---|
| **DSI / Sponsor** | Commanditaire | Validation du budget, arbitrages stratégiques, levée des blocages |
| **Direction Infrastructure** | MOA technique | Définition des exigences, validation des livrables, allocation des ressources |
| **Chef de Projet** | Pilotage opérationnel | Planning, suivi d'avancement, gestion des risques, reporting |
| **Architecte SI** | Conception | Architecture cible, intégration SI, décisions techniques (ADR) |
| **Équipe Cloud / DevOps** | Build & Run | Déploiement Kayobe, configuration, opérations day-2, MCO |
| **Équipe Réseau** | Réseau | Configuration switches leaf-spine, VLANs, BGP, firewall |
| **Équipe Stockage** | Stockage | Dimensionnement Ceph, opérations OSD, capacity planning |
| **RSSI / Équipe Sécurité** | Conformité sécurité | Validation architecture sécurité, hardening, audit, gestion des incidents |
| **DPO** | Protection des données | Conformité RGPD, registre des traitements, AIPD |
| **Équipes applicatives** | Consommateurs | Expression des besoins, tests d'acceptance, migration des workloads |
| **Exploitant Datacenter** | Infrastructure physique | Rack, alimentation, refroidissement, accès physique |
| **Prestataire expert Kolla/Kayobe** | Accompagnement technique | Expertise déploiement, transfert de compétences, support escalade |

### 5.2 Matrice RACI

| Activité | DSI | Dir. Infra | Chef de Projet | Architecte | Équipe Cloud | Réseau | RSSI | DPO | Prestataire |
|---|---|---|---|---|---|---|---|---|---|
| Validation budget | **A** | C | I | I | I | I | I | I | I |
| Architecture technique | I | **A** | I | **R** | C | C | C | I | C |
| Déploiement Kayobe/Kolla | I | A | I | C | **R** | C | I | I | **C** |
| Configuration réseau physique | I | A | I | C | C | **R** | C | I | I |
| Déploiement Ceph | I | A | I | C | **R** | I | I | I | C |
| Hardening & sécurité | I | A | I | C | **R** | C | **A** | I | C |
| Conformité RGPD/AIPD | I | I | I | I | C | I | C | **R/A** | I |
| Certification HDS (SMSI) | A | C | I | C | C | C | **R** | C | I |
| Monitoring & alerting | I | A | I | C | **R** | I | C | I | C |
| PRA Pilot Light | I | **A** | I | C | **R** | C | C | I | C |
| Tests & recette | I | A | **R** | C | **R** | C | C | I | C |
| Formation équipe Cloud | I | **A** | I | I | **R** | I | I | I | **R** |
| Mise en production | **A** | **R** | I | C | **R** | C | C | I | C |

**Légende** : R = Responsable, A = Approbateur, C = Consulté, I = Informé

### 5.3 Gouvernance

| Instance | Composition | Fréquence | Objectif |
|---|---|---|---|
| **COPIL (Comité de pilotage)** | DSI, Dir. Infra, RSSI, Chef de Projet, Architecte | Mensuel | Arbitrages budgétaires et stratégiques, suivi macro, gestion des risques majeurs |
| **COPROJ (Comité projet)** | Chef de Projet, Architecte, Équipe Cloud, Réseau, Prestataire | Hebdomadaire | Suivi opérationnel, revue des actions, levée des blocages techniques |
| **Revue d'architecture** | Architecte, Équipe Cloud, RSSI, Prestataire | Bimensuel (phase design), puis sur demande | Validation des choix techniques, revue des ADR, cohérence de l'architecture |
| **Comité sécurité** | RSSI, DPO, Architecte, Équipe Cloud | Mensuel | Suivi conformité RGPD/HDS, revue des risques sécurité, préparation audit |

---

## 6. Contraintes

### 6.1 Contraintes techniques

| Contrainte | Description | Impact |
|---|---|---|
| **Haute disponibilité obligatoire** | 3 nœuds contrôleurs (quorum impair), Galera, RabbitMQ, HAProxy/Keepalived, Ceph réplication ×3. Aucun SPOF. | Architecture dimensionnée en conséquence. Coût hardware supérieur. |
| **Séparation des réseaux** | 9 VLANs minimum, ségrégation physique IPMI, jumbo frames sur les réseaux de données. | Fabric leaf-spine nécessaire. Complexité de configuration réseau. |
| **Infrastructure-as-Code** | Toute configuration versionnée dans Git (Kayobe). Aucune modification manuelle en production. | Discipline opérationnelle stricte. Workflow Git-flow obligatoire. |
| **Multi-environnement** | Environnement staging obligatoire pour tester les changements avant production. | Infrastructure staging à provisionner (3 nœuds minimum). |

### 6.2 Contraintes réglementaires

| Contrainte | Description | Impact |
|---|---|---|
| **RGPD** | Données personnelles (utilisateurs Keystone, logs). Registre des traitements, AIPD, droit à l'effacement, notification de violation < 72h. | Pseudonymisation des logs, politique de rétention, procédure d'incident formalisée. |
| **HDS** | Certification obligatoire si données de santé traitées. 6 activités couvertes. SMSI ISO 27001 requis. | Chiffrement au repos et en transit, traçabilité complète, PCA/PRA testé, audit annuel. Délai de certification 6-12 mois. |
| **NIS2** | Si entité essentielle ou importante : obligations renforcées de cybersécurité et notification d'incidents. | Gestion des risques cyber formalisée, notification ANSSI. |

### 6.3 Contraintes budgétaires

| Poste | Estimation CAPEX |
|---|---|
| Serveurs (21 nœuds production) | 400 000 – 600 000 € |
| Réseau (fabric leaf-spine) | 80 000 – 150 000 € |
| Médias Ceph (NVMe all-flash) | 45 000 – 55 000 € |
| Infrastructure staging | 30 000 – 50 000 € |
| PRA Pilot Light (site secondaire) | 150 000 – 250 000 € |
| Câblage, rack, alimentation | 20 000 – 40 000 € |
| **Total CAPEX estimé** | **725 000 € – 1 150 000 €** |
| **OPEX annuel** (lien inter-sites, support, formation, licences Vault Enterprise optionnel) | **40 000 – 85 000 €/an** |

> **Alerte budget** : Le budget CAPEX total (infrastructure primaire + staging + PRA) doit être validé par la DSI avant engagement des commandes hardware. Les délais d'approvisionnement serveurs sont de 8 à 16 semaines.

### 6.4 Contraintes calendaires

| Contrainte | Détail |
|---|---|
| **Disponibilité hardware** | Délai d'approvisionnement 8-16 semaines après commande. Commander dès validation budgétaire. |
| **Certification HDS** | 6-12 mois de processus. Engager l'organisme certificateur dès M0. |
| **Compétences** | Recrutement ou sous-traitance d'experts Kayobe/Kolla avant le démarrage du build. |
| **Site DR** | Le site secondaire (PRA Pilot Light) et le lien inter-sites doivent être disponibles pour M+6. |

---

## 7. Risques majeurs (Top 5)

L'analyse de risques complète identifie 47 risques répartis en 5 catégories. Les 5 risques les plus critiques sont les suivants :

| Rang | ID | Risque | Prob. | Impact | Score | Plan de mitigation |
|---|---|---|---|---|---|---|
| **1** | RO-01 | **Pénurie de compétences Kayobe/Kolla** — expertise combinée Ansible + Docker + OpenStack + SDN rare. Départ d'un expert clé = blocage opérationnel. | 4 | 4 | **16** | Recruter 2 experts, contrat support StackHPC, formation 5 jours pour 4 personnes, knowledge transfer, bus factor ≥ 2 |
| **2** | RC-01 | **Retard de certification HDS** — processus de 6-12 mois. Retard = blocage légal pour les workloads de santé. | 3 | 5 | **15** | Engager l'organisme certificateur dès M0, pré-audit gap analysis, SMSI en parallèle du build, plan B : workloads non-HDS d'abord |
| **3** | RO-06 | **Échec de restauration PRA** — Pilot Light non testé. En sinistre réel, bascule échoue. | 3 | 5 | **15** | Documenter la procédure, test de bascule trimestriel, automatisation, monitoring du lag RBD mirror |
| **4** | RT-16 | **Goulot d'étranglement RabbitMQ** — cause n°1 de dégradation de performance OpenStack en production. | 4 | 3 | **12** | 8 Go RAM/nœud, quorum queues, monitoring queue depth, benchmark sous charge en staging |
| **5** | RS-02 | **Expiration de certificat TLS non détectée** — panne de service potentielle sur l'ensemble du control plane. | 3 | 4 | **12** | Rotation automatique Vault PKI (90 jours), alertes Prometheus (< 30 jours), inventaire centralisé des certificats |

> **Risque transverse** : Plusieurs risques élevés (RT-01, RT-10, RO-02, RC-04, RP-02, RP-05) partagent un score de 12/25 et disposent chacun d'un plan de mitigation détaillé dans l'analyse de risques complète.

---

## 8. Planning macro

### 8.1 Phases et jalons

| Phase | Durée | Début | Fin | Livrables clés | Jalon |
|---|---|---|---|---|---|
| **P0 — Cadrage et lancement** | 4 semaines | M0 | M+1 | Note de cadrage validée, budget engagé, commande hardware, engagement organisme HDS, recrutement experts | **J0 — GO projet** |
| **P1 — Design et architecture** | 6 semaines | M+1 | M+2.5 | DAT, HLD, LLD, ADR validés, design réseau, CRUSH map Ceph, plan d'adressage, pré-audit HDS | **J1 — Architecture validée** |
| **P2 — Build infrastructure** | 6 semaines | M+2.5 | M+4 | Réception hardware, mise en rack, configuration leaf-spine, déploiement Kayobe (seed, OS, Bifrost), environnement staging opérationnel | **J2 — Infra prête** |
| **P3 — Déploiement OpenStack** | 6 semaines | M+4 | M+5.5 | Kolla-Ansible deploy (control plane, compute, Ceph, OVN), TLS, Vault PKI, monitoring, tests HA | **J3 — Plateforme fonctionnelle** |
| **P4 — Intégration et sécurité** | 4 semaines | M+5.5 | M+6.5 | Fédération Keystone (AD/OIDC), intégration DNS, SIEM, backup, hardening CIS, MFA, tests de sécurité | **J4 — Intégration SI validée** |
| **P5 — PRA et recette** | 4 semaines | M+6.5 | M+7.5 | PRA Pilot Light opérationnel, tests de bascule, recette fonctionnelle et non-fonctionnelle, tests de charge | **J5 — PRA validé, recette OK** |
| **P6 — Mise en production** | 2 semaines | M+7.5 | M+8 | Mise en service production, onboarding premiers tenants, runbooks opérationnels, transfert au Run | **J6 — GO Production** |
| **P7 — Stabilisation et HDS** | 6 mois | M+8 | M+14 | Stabilisation, montée en charge progressive, audit HDS, certification, retour d'expérience | **J7 — Certification HDS** |

### 8.2 Diagramme simplifié

```
M0       M+1      M+2      M+3      M+4      M+5      M+6      M+7      M+8      M+14
│   P0   │      P1       │      P2       │      P3       │  P4  │  P5  │P6│      P7        │
│Cadrage │  Design/Archi │ Build Infra   │ Deploy OS     │Intég.│Recette│  │ Stab. + HDS    │
│        │               │               │               │      │ PRA  │GO│                │
▼────────▼───────────────▼───────────────▼───────────────▼──────▼──────▼──▼────────────────▼
J0       J1              J2              J3              J4     J5     J6                  J7
```

### 8.3 Chemin critique

Le chemin critique du projet est déterminé par trois facteurs séquentiels :

1. **Disponibilité hardware** (8-16 semaines) — Commander dès J0
2. **Montée en compétences Kayobe/Kolla** — Experts disponibles dès M+1
3. **Certification HDS** (6-12 mois) — Engager dès M0, certification visée à M+14

---

## 9. Budget prévisionnel

### 9.1 CAPEX (investissements)

| Poste | Détail | Estimation basse | Estimation haute |
|---|---|---|---|
| **Serveurs** | 21 nœuds prod (1 seed, 3 ctrl, 10 compute, 5 OSD, 2 network) | 400 000 € | 600 000 € |
| **Réseau** | 2 spines 100 GbE + 3 leaves 25 GbE + câblage optique | 80 000 € | 150 000 € |
| **Stockage NVMe** | 30× NVMe 7.68 To + 10× NVMe WAL/DB | 45 000 € | 55 000 € |
| **Staging** | 3 nœuds minimal (physique ou VM) | 30 000 € | 50 000 € |
| **PRA site secondaire** | 3 ctrl + 3 OSD + 1 seed (Pilot Light) | 150 000 € | 250 000 € |
| **Datacenter** | Câblage, rack, alimentation (complémentaire) | 20 000 € | 40 000 € |
| **Total CAPEX** | | **725 000 €** | **1 150 000 €** |

### 9.2 OPEX (coûts récurrents annuels)

| Poste | Estimation annuelle |
|---|---|
| Lien réseau inter-sites (PRA) | 5 000 – 15 000 € |
| Support hardware (NBD, 3 ans) | 10 000 – 20 000 € |
| Support StackHPC / expert Kayobe | 10 000 – 20 000 € |
| Formation continue | 5 000 – 10 000 € |
| Énergie et refroidissement (21 nœuds + réseau) | 10 000 – 20 000 € |
| **Total OPEX annuel** | **40 000 – 85 000 €** |

### 9.3 Prestations projet (one-shot)

| Poste | Estimation |
|---|---|
| Accompagnement expert Kolla/Kayobe (6 mois) | 80 000 – 150 000 € |
| Pré-audit + certification HDS/ISO 27001 | 30 000 – 60 000 € |
| Formation initiale (Kolla-Ansible, Ceph, OVN) | 15 000 – 25 000 € |
| **Total prestations** | **125 000 – 235 000 €** |

### 9.4 Budget total sur 3 ans

| Composante | Estimation |
|---|---|
| CAPEX | 725 000 – 1 150 000 € |
| Prestations projet | 125 000 – 235 000 € |
| OPEX (3 ans) | 120 000 – 255 000 € |
| **Total TCO 3 ans** | **970 000 – 1 640 000 €** |

---

## 10. Critères de succès et KPIs

### 10.1 Critères de succès

| # | Critère | Cible | Mesure |
|---|---|---|---|
| CS1 | **Disponibilité du control plane** | ≥ 99,9% (< 8,7h d'indisponibilité/an) | Monitoring Prometheus (uptime APIs) |
| CS2 | **Temps de provisioning VM** | < 15 minutes (API call → VM opérationnelle) | Métriques Nova + tests automatisés |
| CS3 | **Capacité d'hébergement** | ≥ 200 VMs en production à M+9 | Inventaire Nova |
| CS4 | **RPO PRA** | < 15 minutes | Lag RBD mirroring mesuré en continu |
| CS5 | **RTO PRA** | < 4 heures | Exercice de bascule trimestriel chronométré |
| CS6 | **Conformité HDS** | Certification obtenue | Rapport d'audit organisme accrédité |
| CS7 | **Zéro donnée personnelle non chiffrée** | 100% volumes HDS chiffrés (LUKS/Barbican) | Audit Cinder volume types |
| CS8 | **Satisfaction utilisateurs** | NPS ≥ 7/10 auprès des équipes applicatives | Enquête post-onboarding |

### 10.2 KPIs opérationnels

| KPI | Seuil vert | Seuil orange | Seuil rouge | Fréquence |
|---|---|---|---|---|
| Uptime API OpenStack | ≥ 99,9% | 99,5%-99,9% | < 99,5% | Mensuel |
| Incidents P1/P2 | 0 | 1-2 | ≥ 3 | Mensuel |
| CVE critiques non patchées > 72h | 0 | 1 | ≥ 3 | Hebdomadaire |
| Ceph HEALTH_OK | 100% du temps | HEALTH_WARN < 4h | HEALTH_ERR | Temps réel |
| Galera cluster size | 3/3 | 2/3 | 1/3 | Temps réel |
| Certificats expirant < 30j | 0 | 1-2 | ≥ 5 | Quotidien |
| Lag RBD mirror (PRA) | < 5 min | 5-30 min | > 30 min | Temps réel |
| Taux occupation compute | 40%-70% | 70%-85% | > 85% | Hebdomadaire |
| Taux occupation Ceph | < 60% | 60%-75% | > 75% | Hebdomadaire |
| Bus factor compétences Kolla | ≥ 3 | 2 | 1 | Mensuel |

---

## 11. Prochaines étapes

| # | Action | Responsable | Échéance | Dépendances |
|---|---|---|---|---|
| 1 | **Valider la note de cadrage** en COPIL | DSI | S+1 | — |
| 2 | **Valider et engager le budget** CAPEX + prestations | DSI / Direction Financière | S+2 | Validation note de cadrage |
| 3 | **Commander le hardware** (serveurs + switches) | Responsable Achats | S+2 | Budget engagé |
| 4 | **Recruter / contracter 2 experts Kayobe/Kolla** | Direction Infrastructure | S+2 | Budget engagé |
| 5 | **Engager l'organisme certificateur HDS** et planifier le pré-audit | RSSI | S+3 | — |
| 6 | **Lancer l'AIPD** avec le DPO | DPO | S+4 | — |
| 7 | **Finaliser le design d'architecture** (DAT/HLD/LLD) | Architecte SI | M+1-M+2.5 | Experts disponibles |
| 8 | **Provisionner le site DR** (PRA Pilot Light) et le lien inter-sites | Direction Infrastructure | M+3 | Budget, contrat opérateur |
| 9 | **Planifier la formation** Kolla-Ansible + Ceph + OVN pour l'équipe Cloud | Responsable Formation | M+1 | Experts contractés |
| 10 | **Préparer l'environnement staging** (3 nœuds) | Équipe Cloud | M+2 | Hardware reçu |

---

## Annexe — Décisions d'architecture validées (ADR)

Les décisions structurantes suivantes ont été validées et documentées dans des Architecture Decision Records (ADR) :

| ADR | Décision | Justification |
|---|---|---|
| ADR-001 | **OVN** comme backend réseau SDN | Routage distribué natif, HA intégrée, score 8.35/10 |
| ADR-002 | **Ceph all-flash NVMe** comme backend stockage unifié | Réplication ×3, auto-healing, recovery rapide, score 8.25/10 |
| ADR-003 | **Rocky Linux 9** comme OS hôte | SELinux enforcing, STIG matures, FIPS 140-2, score 8.30/10 |
| ADR-004 | **Barbican + HashiCorp Vault** pour les secrets et la PKI | Audit trail, PKI automatisée, rotation certificats, score 7.15/10 |
| ADR-005 | **Prometheus + Grafana + OpenSearch** pour le monitoring | Stack native Kayobe, on-premise (souveraineté RGPD/HDS), score 8.05/10 |
| ADR-006 | **Topologie leaf-spine** pour le réseau physique | Bande passante non-bloquante, scalabilité, score 7.85/10 |
| ADR-007 | **Pilot Light** comme stratégie PRA | RPO < 15 min, RTO < 4h, coût modéré vs active-passive, score 6.95/10 |
| ADR-008 | **Multi-environnement Kayobe** (staging + production) | Exigence HDS/ISO 27001, test des changements avant production, score 8.10/10 |

---

*Document rédigé par l'agent samourai-cadrage-writer — Mission OpenStack Kolla-Ansible / Kayobe*

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/note-cadrage/note-cadrage.md"
summary: "Note de cadrage complète couvrant les 11 sections requises. Projet de cloud privé OpenStack Kolla-Ansible/Kayobe, 21 nœuds, HA, RGPD/HDS. Budget CAPEX 725K€-1.15M€, TCO 3 ans 970K€-1.64M€. Planning 8 mois jusqu'au GO Production, 12 mois jusqu'à la certification HDS. 5 risques majeurs identifiés avec plans de mitigation. 8 ADR structurantes validées."
alerts:
  - "CRITIQUE — Le risque n°1 (pénurie compétences Kayobe/Kolla, score 16/25) nécessite une action immédiate : recrutement d'experts et contrat de support avant le démarrage du build."
  - "BLOQUANT — La certification HDS prend 6-12 mois. Engager l'organisme certificateur dès la validation de la note de cadrage, sous peine de bloquer la mise en production des workloads de santé."
  - "BUDGET — Le CAPEX total (725K€-1.15M€) + prestations (125K€-235K€) doit être validé en COPIL avant engagement des commandes hardware (délai 8-16 semaines)."
  - "PRA — Le site secondaire et le lien inter-sites doivent être identifiés et contractualisés rapidement pour respecter l'objectif PRA à M+9."
```
