---
title: "Analyse du contexte métier"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-business-context"
created: 2026-06-01
updated: 2026-06-01
status: validé
---

# Analyse du contexte métier — OpenStack Kolla-Ansible / Kayobe

## 1. Objectifs business

### 1.1 Pourquoi un cloud privé OpenStack ?

Le déploiement d'un cloud privé OpenStack pour un SI interne d'entreprise répond à plusieurs objectifs stratégiques :

- **Souveraineté des données** : Maîtrise complète de l'hébergement et du cycle de vie des données, condition préalable à la conformité RGPD et HDS. Aucune dépendance à un hyperscaler étranger.
- **Rationalisation des coûts d'infrastructure** : Passage d'un modèle CAPEX rigide (serveurs physiques dédiés par application) à un modèle de ressources partagées (IaaS) avec facturation interne à l'usage.
- **Agilité du SI** : Mise à disposition de ressources compute, storage et réseau en self-service pour les équipes projet, réduction du time-to-market des applications internes.
- **Standardisation** : Uniformisation des environnements (dev, recette, production) via des templates et APIs standardisées OpenStack.
- **Réversibilité et interopérabilité** : OpenStack est un standard ouvert, évitant le vendor lock-in. Les APIs sont compatibles avec les principaux fournisseurs cloud publics, facilitant une stratégie hybride future.
- **Consolidation du datacenter** : Optimisation du taux d'utilisation des serveurs physiques grâce à la virtualisation et au multi-tenancy.

### 1.2 Pourquoi Kolla-Ansible orchestré par Kayobe ?

- **Kolla-Ansible** : Déploiement containerisé d'OpenStack (Docker), offrant isolation des services, reproductibilité des déploiements, et mise à jour rolling (service par service).
- **Kayobe** : Surcouche de Kolla-Ansible qui gère le provisioning bare-metal (via Bifrost/Ironic), la configuration OS des hôtes, et le réseau physique. Kayobe fournit un workflow complet « du métal au cloud ».
- **Infrastructure-as-Code** : L'ensemble de la configuration est versionnée dans Git (Ansible), garantissant traçabilité, auditabilité et reproductibilité — exigences clés pour HDS.

## 2. Parties prenantes

| Partie prenante | Rôle | Responsabilités clés | Niveau d'implication |
|---|---|---|---|
| **DSI / Sponsor** | Commanditaire | Validation du budget, arbitrages stratégiques | Décisionnel |
| **Direction Infrastructure** | MOA technique | Définition des exigences, validation des livrables | Fort |
| **Équipe Cloud / DevOps** | Build & Run | Déploiement Kayobe, opérations day-2, MCO | Très fort |
| **Architecte SI** | Conception | Architecture cible, intégration SI, patterns HA | Fort |
| **RSSI / Équipe Sécurité** | Conformité | Validation sécurité, RGPD, HDS, audit | Fort |
| **DPO** | Protection des données | Conformité RGPD, registre des traitements | Moyen |
| **Équipes applicatives** | Consommateurs | Déploiement de workloads sur le cloud | Moyen |
| **Hébergeur / Exploitant DC** | Infrastructure physique | Racks, alimentation, réseau physique, refroidissement | Moyen |
| **Équipe réseau** | Réseau | Configuration switches, VLANs, routage, firewall | Fort |
| **Équipe stockage** | Storage | Backend Ceph/LVM, dimensionnement | Fort |

## 3. Contraintes client

### 3.1 Haute disponibilité (HA) — Obligatoire

La haute disponibilité est une exigence non négociable. Elle impacte l'architecture à tous les niveaux :

- **Control plane** : Minimum 3 nœuds contrôleurs (nombre impair pour le quorum). Les services API sont load-balancés par HAProxy avec failover assuré par Keepalived (VIP flottante).
- **Base de données** : MariaDB Galera Cluster (3 nœuds minimum) avec réplication synchrone multi-master. Le quorum nécessite une majorité (2/3 nœuds).
- **Message queue** : RabbitMQ en cluster avec mirrored queues (quorum queues recommandées en 2026). 3 nœuds minimum.
- **Réseau** : Neutron agents en HA (L3 HA / DVR), provider networks redondants, bonding réseau sur les hôtes.
- **Stockage** : Backend redondant (Ceph recommandé avec réplication factor 3).
- **Compute** : Evacuation automatique des VMs en cas de panne d'un hyperviseur (nova-compute HA via Masakari ou procédures manuelles).

**Impact Kolla-Ansible** : Kolla-Ansible gère nativement le déploiement HA de HAProxy, Keepalived, MariaDB Galera et RabbitMQ cluster. La VIP interne (`kolla_internal_vip_address`) et optionnellement une VIP externe (`kolla_external_vip_address`) sont configurées automatiquement.

### 3.2 Compétences nécessaires

| Domaine | Compétences requises | Criticité |
|---|---|---|
| Linux (Rocky/Ubuntu) | Administration système, hardening, LVM, systemd | Critique |
| Ansible | Playbooks, rôles, inventaire, troubleshooting | Critique |
| Docker | Gestion des conteneurs, logs, volumes, registry | Élevée |
| OpenStack | APIs, services core (Nova, Neutron, Cinder, Keystone, Glance, Horizon) | Critique |
| Réseau | VLANs, bonding, BGP/OSPF, SDN (OVS/OVN), firewalling | Critique |
| Stockage | Ceph, LVM, iSCSI | Élevée |
| Sécurité | TLS, PKI, RBAC, hardening, audit | Élevée |
| Kayobe/Kolla | Workflows Kayobe, configuration Kolla, upgrade procedures | Critique |

### 3.3 Contraintes opérationnelles

- **Fenêtres de maintenance** : Définir des créneaux pour les upgrades OpenStack (rolling upgrades via Kolla-Ansible).
- **Monitoring** : Stack de supervision obligatoire (Prometheus/Grafana natif Kayobe, OpenSearch pour les logs).
- **Backup** : Sauvegarde MariaDB (mariabackup intégré Kolla-Ansible), backup des volumes Ceph, backup de la configuration Kayobe (Git).
- **PRA/PCA** : Plan de reprise et de continuité à définir en fonction du RPO/RTO client.

## 4. Contexte réglementaire

### 4.1 RGPD (Règlement Général sur la Protection des Données)

Le cloud privé hébergeant potentiellement des données personnelles de collaborateurs, clients ou partenaires, les exigences RGPD suivantes s'appliquent :

- **Localisation des données** : Les données doivent rester sur le territoire de l'UE (ou pays adéquat). Le cloud privé on-premise garantit ce point nativement.
- **Minimisation et finalité** : Les données collectées par la plateforme (logs, métriques, données d'identité Keystone) doivent être justifiées et limitées au strict nécessaire.
- **Durée de conservation** : Politique de rétention des logs et données techniques à définir (ex : 12 mois pour les logs, purge automatique).
- **Droit d'accès et suppression** : Les API OpenStack (Keystone, Barbican) doivent permettre l'exercice des droits des personnes concernées.
- **Sécurité (Art. 32)** : Chiffrement des données au repos et en transit (TLS), contrôle d'accès strict (RBAC Keystone), journalisation des accès.
- **Notification de violation (Art. 33-34)** : Procédure d'alerte en cas de brèche, détection d'intrusion.
- **Sous-traitance (Art. 28)** : Si un prestataire opère la plateforme, un contrat de sous-traitance RGPD est requis.
- **AIPD** : Une Analyse d'Impact relative à la Protection des Données peut être requise si le cloud héberge des traitements à risque.

### 4.2 HDS (Hébergement de Données de Santé)

Si l'entreprise traite des données de santé (directement ou pour le compte de tiers), la certification HDS (conforme au référentiel de l'ANS) est obligatoire :

- **Certification HDS** : L'hébergeur (ici l'entreprise elle-même si elle opère le datacenter) doit être certifié HDS par un organisme accrédité COFRAC. Deux activités couvertes :
  - **Hébergeur d'infrastructure physique** (activités 1-2) : Datacenter, réseau physique.
  - **Hébergeur infogérant** (activités 3-6) : Administration de l'infrastructure virtuelle, sauvegarde, supervision.
- **Exigences ISO 27001** : La certification HDS s'appuie sur ISO 27001 (SMSI) avec des exigences complémentaires :
  - Politique de sécurité formalisée
  - Gestion des incidents de sécurité
  - Plan de continuité d'activité (PCA/PRA)
  - Chiffrement des données de santé au repos et en transit
  - Traçabilité complète des accès aux données de santé
  - Cloisonnement strict entre les tenants
- **Impact architectural** :
  - TLS obligatoire sur tous les endpoints (interne et externe) — Kolla-Ansible supporte le TLS natif
  - Chiffrement des volumes (LUKS via Cinder) et des objets (Barbican pour la gestion des clés)
  - Ségrégation réseau stricte (VLANs dédiés, firewall inter-zones)
  - Journalisation centralisée avec rétention conforme (OpenSearch)
  - Authentification forte (MFA via Keystone federation/SAML/OIDC)
  - Audit trail complet (CloudKitty, Panko/Ceilometer ou intégration SIEM)

### 4.3 Autres réglementations potentielles

- **SecNumCloud** : Si l'entreprise vise le label SecNumCloud (ANSSI), des exigences supplémentaires s'appliquent (qualification ANSSI, localisation France, immunité aux lois extraterritoriales).
- **NIS2** : Directive européenne sur la cybersécurité applicable aux entités essentielles et importantes — renforce les obligations de notification d'incidents et de gestion des risques.

## 5. Recherche technique — Kayobe / Kolla-Ansible

### 5.1 Architecture Kayobe

Kayobe structure le déploiement en plusieurs couches d'hôtes :

| Type d'hôte | Rôle | Description |
|---|---|---|
| **Ansible Control Host** | Orchestration | Machine depuis laquelle Kayobe/Ansible est exécuté. Point d'entrée unique pour toutes les opérations. |
| **Seed Hypervisor** (optionnel) | Virtualisation | Hôte physique hébergeant la VM seed (utile si pas de VM dédiée disponible). |
| **Seed** | Provisioning | VM ou hôte dédié exécutant Bifrost (Ironic standalone) pour le provisioning PXE des nœuds du control plane. Registry Docker privé. |
| **Infrastructure VMs** | Services support | VMs pour services annexes (DNS, NTP, monitoring, registry Docker). |
| **Overcloud Controllers** | Control plane OpenStack | Nœuds exécutant les services OpenStack conteneurisés (APIs, DB, MQ, réseau). |
| **Overcloud Compute** | Hyperviseurs | Nœuds nova-compute hébergeant les VMs des tenants. |
| **Overcloud Storage** (optionnel) | Stockage | Nœuds dédiés Ceph OSD ou Cinder-volume. |

### 5.2 Workflow de déploiement Kayobe

Le déploiement suit un workflow séquentiel :

1. **`kayobe control host bootstrap`** — Préparation de l'hôte Ansible (dépendances, venv).
2. **`kayobe seed hypervisor host configure`** — Configuration de l'hyperviseur seed (si applicable).
3. **`kayobe seed host configure`** — Configuration OS du seed, installation de Bifrost.
4. **`kayobe seed service deploy`** — Déploiement de Bifrost et du registry Docker sur le seed.
5. **`kayobe overcloud inventory discover`** — Découverte des nœuds overcloud via Bifrost (introspection IPMI/BMC).
6. **`kayobe overcloud provision`** — Provisioning OS des nœuds overcloud (PXE boot, image deployment).
7. **`kayobe overcloud host configure`** — Configuration OS des nœuds overcloud (réseau, NTP, Docker, hardening).
8. **`kayobe overcloud service deploy`** — Appel à Kolla-Ansible pour le déploiement des services OpenStack conteneurisés.

### 5.3 Patterns HA — Kolla-Ansible

#### HAProxy + Keepalived (Load Balancing & VIP)

- **HAProxy** : Déployé sur les nœuds réseau/contrôleur, agit comme reverse proxy/load balancer pour tous les endpoints API OpenStack.
- **Keepalived** : Fournit une VIP (Virtual IP) flottante via VRRP. En cas de défaillance du nœud HAProxy actif, la VIP bascule automatiquement sur un nœud standby.
- **Configuration Kolla** :
  - `kolla_internal_vip_address` : VIP pour le réseau de management (API internes).
  - `kolla_external_vip_address` : VIP pour le réseau public (Horizon, APIs publiques).
  - `enable_haproxy: yes` (défaut en multinode).

#### MariaDB Galera Cluster

- **Réplication synchrone multi-master** : Tous les nœuds MariaDB acceptent les écritures. La cohérence est garantie par le protocole de certification Galera (wsrep).
- **Quorum** : 3 nœuds minimum (tolérance = 1 panne). 5 nœuds possibles (tolérance = 2 pannes) mais rarement justifié (overhead de communication inter-nœuds).
- **Backup** : Kolla-Ansible intègre `mariadb-backup` pour les sauvegardes à chaud (full + incremental).
- **Split-brain** : Galera gère le partitionnement réseau via le quorum. Un nœud isolé se met en état non-primaire et refuse les écritures.

#### RabbitMQ Cluster

- **Clustering natif** : Les nœuds RabbitMQ forment un cluster Erlang avec réplication des métadonnées (queues, exchanges, bindings).
- **Quorum queues** (recommandé) : Réplication Raft des messages pour la durabilité. Remplace les mirrored queues classiques (dépréciées).
- **3 nœuds minimum** pour le quorum.
- **Considérations performance** : RabbitMQ est souvent le goulot d'étranglement. Dimensionner la RAM (4-8 Go minimum par nœud MQ), utiliser des disques rapides pour la persistance.

#### Memcached

- **Déployé sur les contrôleurs** pour le cache des tokens Keystone et autres données éphémères.
- **Pas de clustering natif** : Chaque instance est indépendante. La résilience est assurée par le fait que les clients OpenStack essaient plusieurs instances.

### 5.4 Réseau — Bonnes pratiques production

- **Séparation des réseaux** : Minimum 4 réseaux distincts (management/API, tunnel/overlay, stockage, provider/externe).
- **Bonding** : LACP (802.3ad) sur toutes les interfaces critiques pour la redondance et la bande passante.
- **MTU** : Jumbo frames (MTU 9000) sur les réseaux tunnel et stockage pour les performances.
- **Provider networks** : Utilisation de VLANs pour l'isolation des tenants côté réseau externe.
- **OVN vs OVS** : OVN (Open Virtual Network) est recommandé pour les nouveaux déploiements (architecture distribuée, meilleure scalabilité).

### 5.5 Bonnes pratiques opérationnelles

- **Git-ops** : Toute la configuration Kayobe versionnée dans Git. Branches par environnement (dev, staging, prod).
- **Environnements multiples** : Kayobe supporte nativement les environnements multiples (`kayobe --environment <env>`).
- **Custom playbooks** : Kayobe permet d'ajouter des playbooks personnalisés (hooks pre/post) pour le hardening, la configuration spécifique client, etc.
- **Registry Docker privé** : Le seed héberge un registry Docker pour les images Kolla. Essentiel pour la reproductibilité et l'air-gap.
- **Rolling upgrades** : Kolla-Ansible supporte les mises à jour rolling (service par service) pour minimiser l'impact sur la production.
- **Monitoring** : Kayobe intègre Prometheus + Grafana pour la supervision du control plane, et OpenSearch + OpenSearch Dashboards pour l'agrégation de logs.

## 6. Synthèse et alertes

### 6.1 Points clés pour les agents en aval

1. **Architecture HA non négociable** : 3 nœuds contrôleurs minimum (impair), HAProxy/Keepalived pour les VIP, Galera et RabbitMQ en cluster quorum. Tout composant stateful doit être redondé.

2. **Double conformité RGPD + HDS** : TLS obligatoire partout (interne et externe), chiffrement au repos, cloisonnement réseau strict, journalisation centralisée avec rétention définie, authentification forte, audit trail complet. La certification HDS implique un SMSI ISO 27001 opérationnel.

3. **Kayobe comme orchestrateur complet** : Du bare-metal provisioning (Bifrost) au déploiement OpenStack (Kolla-Ansible), Kayobe couvre l'intégralité du workflow. L'architecture doit prévoir un nœud seed dédié avec registry Docker.

4. **Séparation réseau stricte** : Minimum 4 réseaux (management, tunnel, stockage, provider). Bonding LACP obligatoire. Jumbo frames sur les réseaux de données.

5. **Compétences critiques** : L'équipe doit maîtriser Ansible, Docker, les services core OpenStack et le networking SDN. Un plan de montée en compétences est probablement nécessaire.

6. **Infrastructure-as-Code** : Toute la configuration dans Git. C'est à la fois une bonne pratique et une exigence pour l'auditabilité HDS.

### 6.2 Alertes

| # | Alerte | Sévérité | Impact |
|---|---|---|---|
| A1 | **Certification HDS** : Si des données de santé sont traitées, l'entreprise doit être certifiée HDS avant la mise en production. Le processus de certification prend 6-12 mois. | **Critique** | Bloquant légal |
| A2 | **Compétences Kayobe/Kolla** : Ces outils sont puissants mais exigent une expertise Ansible et OpenStack solide. Prévoir formation ou accompagnement expert. | **Élevée** | Risque opérationnel |
| A3 | **Dimensionnement RabbitMQ** : Sous-dimensionner RabbitMQ est la cause n°1 de dégradation de performance OpenStack en production. Prévoir RAM et disques dédiés. | **Élevée** | Risque performance |
| A4 | **TLS interne** : Le chiffrement TLS sur le réseau interne (entre services OpenStack) ajoute de la complexité opérationnelle (PKI, rotation des certificats). Anticiper avec une PKI interne automatisée. | **Moyenne** | Complexité ops |
| A5 | **Split-brain Galera** : En cas de partitionnement réseau, le cluster MariaDB Galera peut se retrouver en split-brain. L'architecture réseau doit minimiser ce risque (switches redondants, liens dédiés). | **Élevée** | Risque disponibilité |
| A6 | **Backup et PRA** : Kolla-Ansible fournit le backup MariaDB, mais un PRA complet (infrastructure, configuration, données) doit être conçu et testé régulièrement. | **Élevée** | Risque continuité |
