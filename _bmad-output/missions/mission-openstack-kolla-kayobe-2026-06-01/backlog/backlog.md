---
title: "Backlog technique"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-backlog-writer"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/securite.md
  - analyses/integration.md
  - adr/adr-001-backend-reseau-ovn.md
  - adr/adr-002-stockage-ceph-all-flash.md
  - adr/adr-004-secrets-barbican-vault.md
  - adr/adr-006-topologie-leaf-spine.md
  - adr/adr-008-deploiement-multi-env.md
---

# Backlog technique — OpenStack Kolla-Ansible / Kayobe

Ce backlog technique couvre l'ensemble des travaux nécessaires au déploiement greenfield d'un cloud privé OpenStack via Kolla-Ansible orchestré par Kayobe, sur 21 nœuds en production, avec conformité RGPD/HDS.

---

## Epic 1 : Préparation infrastructure

> **Objectif** : Acquérir, installer et câbler l'ensemble du matériel physique (21 nœuds bare-metal + fabric réseau leaf-spine) dans le datacenter cible.

---

### US-1.1 — Procurement matériel (21 nœuds + switches leaf-spine)

**Description** : Passer commande et réceptionner l'ensemble du matériel serveur (3 contrôleurs, 10 compute, 5 OSD Ceph, 2 réseau, 1 seed) ainsi que les switches réseau (2 spines 100 GbE, 3-4 leaves 48 ports 25 GbE). Vérifier la conformité des livraisons avec le BOM (Bill of Materials) validé dans le DAT.

**Critères d'acceptation** :
- [ ] BOM validé par l'architecte et le sponsor
- [ ] Commandes passées auprès des fournisseurs retenus
- [ ] Matériel réceptionné, inventorié (numéros de série) et vérifié physiquement
- [ ] Garanties et contrats de support activés (3 ans minimum)
- [ ] PV de réception signé

**Estimation** : XL
**Priorité** : Critique
**Dépendances** : Aucune (point de départ)

---

### US-1.2 — Rack & stack datacenter

**Description** : Installer physiquement les 21 serveurs et les switches dans les baies du datacenter. Respecter le plan de rack validé (répartition par domaine fonctionnel : contrôleurs/seed/réseau, compute, OSD Ceph). Connecter l'alimentation électrique redondante (double PSU, deux circuits électriques indépendants).

**Critères d'acceptation** :
- [ ] Plan de rack validé et appliqué (répartition sur minimum 2 baies pour la résilience)
- [ ] Tous les serveurs montés, alimentés et démarrant sur le BIOS
- [ ] Double alimentation vérifiée sur chaque serveur (test de coupure d'un circuit)
- [ ] Étiquetage conforme (nom de nœud, ports, câbles)
- [ ] Accès IPMI/iLO/iDRAC fonctionnel sur chaque serveur via le réseau OOB (VLAN 10)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-1.1

---

### US-1.3 — Cabling réseau (bonding, IPMI)

**Description** : Câbler l'ensemble des serveurs aux switches leaf selon le plan de câblage. Chaque serveur dispose de : 2 ports 25 GbE en bonding LACP (802.3ad) pour le trafic de production, 1 port 1 GbE dédié IPMI (VLAN 10 isolé). Les nœuds OSD Ceph disposent de 2 ports 25 GbE supplémentaires pour le réseau Ceph cluster (VLAN 141). Configurer les interfaces IPMI (adresses IP statiques, changement des mots de passe par défaut).

**Critères d'acceptation** :
- [ ] Tous les câbles posés et étiquetés selon le plan de câblage
- [ ] Bonding LACP vérifié sur chaque nœud (link aggregation active)
- [ ] Connectivité IPMI testée sur chaque serveur (ping, accès console web)
- [ ] Mots de passe IPMI par défaut changés (stockés dans Vault)
- [ ] Jumbo frames (MTU 9000) vérifiés sur les liens 25 GbE
- [ ] Documentation du plan de câblage mise à jour (ports switch ↔ serveur)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-1.2

---

### US-1.4 — Configuration switches (VLANs, BGP)

**Description** : Configurer les switches leaf-spine selon l'architecture réseau validée (ADR-006). Créer les 9 VLANs (IPMI 10, management 100, API interne 110, API externe 120, tunnel Geneve 130, Ceph public 140, Ceph cluster 141, provider 200-299, floating IP 300). Configurer le routage BGP ECMP entre les leaves et les spines, et le peering BGP avec le routeur/firewall corporate (AS privés). Activer le port security (802.1X) et SNMP v3.

**Critères d'acceptation** :
- [ ] Tous les VLANs créés et assignés aux ports correspondants
- [ ] BGP ECMP opérationnel entre leaves et spines (sessions established)
- [ ] Peering BGP avec le routeur corporate fonctionnel (préfixes cloud annoncés)
- [ ] BFD activé sur les sessions BGP (détection de panne < 1 s)
- [ ] Authentification MD5 configurée sur les sessions BGP
- [ ] SNMP v3 configuré avec export des traps vers le NMS corporate
- [ ] Port security activé sur les ports d'accès
- [ ] Tests de résilience : perte d'un spine = dégradation sans perte de connectivité
- [ ] Documentation réseau complète (schéma, table de routage, ACL)

**Estimation** : XL
**Priorité** : Critique
**Dépendances** : US-1.3

---

## Epic 2 : Fondations

> **Objectif** : Mettre en place les briques fondamentales nécessaires avant le provisioning Kayobe : contrôle Ansible, gestion des secrets, PKI, registry Docker, dépôt Git.

---

### US-2.1 — Setup Ansible control host

**Description** : Préparer l'hôte de contrôle Ansible (machine physique ou VM) depuis lequel toutes les commandes Kayobe seront exécutées. Installer les dépendances (Python 3.11+, virtualenv, Ansible), cloner le dépôt Kayobe, configurer le virtualenv et exécuter `kayobe control host bootstrap`. Configurer l'accès SSH par clé Ed25519 vers tous les nœuds (via IPMI pour le bootstrap initial).

**Critères d'acceptation** :
- [ ] Hôte de contrôle provisionné (Rocky Linux 9, durci CIS Level 2)
- [ ] `kayobe control host bootstrap` exécuté avec succès
- [ ] Accès SSH par clé Ed25519 vérifié vers tous les nœuds (via IPMI/management)
- [ ] Virtualenv Kayobe fonctionnel (`kayobe --version` retourne la version attendue)
- [ ] Ansible vault password configuré (fichier chiffré ou intégration Vault)
- [ ] Accès réseau vérifié vers les VLANs management (100) et IPMI (10)

**Estimation** : M
**Priorité** : Critique
**Dépendances** : US-1.4

---

### US-2.2 — Configuration Git repository Kayobe

**Description** : Initialiser le dépôt Git versionné contenant l'ensemble de la configuration Kayobe. Structurer le dépôt avec les environnements multiples (staging + production) conformément à l'ADR-008. Configurer les branches protégées (main, develop), les règles de merge request (revue obligatoire, CI/CD), et les hooks pre-commit. Documenter le workflow Git-flow adapté.

**Critères d'acceptation** :
- [ ] Dépôt Git créé sur GitLab/GitHub Enterprise
- [ ] Structure multi-environment configurée (`environments/staging/`, `environments/production/`)
- [ ] Branches `main` et `develop` protégées (MR obligatoire, 1 approbation minimum)
- [ ] Hooks pre-commit configurés (lint YAML, vérification secrets, `ansible-lint`)
- [ ] `.gitignore` configuré (exclusion des fichiers sensibles, `.vault_password`)
- [ ] README documentant le workflow Git-flow et la structure du dépôt
- [ ] Premier commit validé avec la configuration de base Kayobe

**Estimation** : M
**Priorité** : Critique
**Dépendances** : US-2.1

---

### US-2.3 — Setup Vault HA cluster

**Description** : Déployer un cluster HashiCorp Vault en haute disponibilité (3 nœuds, Raft storage backend) sur les VMs d'infrastructure Kayobe, conformément à l'ADR-004. Configurer l'initialisation (init, unseal), les policies d'accès, l'audit logging, et l'intégration avec Ansible pour l'injection des secrets dans Kayobe. Configurer l'auto-unseal (Transit ou cloud KMS) pour éviter les interventions manuelles au redémarrage.

**Critères d'acceptation** :
- [ ] Cluster Vault 3 nœuds déployé et opérationnel (Raft consensus vérifié)
- [ ] Initialisation effectuée avec partage Shamir (5 shares, seuil 3) ou auto-unseal
- [ ] Auto-unseal configuré et testé (redémarrage d'un nœud = unseal automatique)
- [ ] Audit logging activé (syslog ou fichier → OpenSearch)
- [ ] Policies créées pour les rôles Kayobe (`kayobe-deploy`, `kayobe-read`, `pki-issue`)
- [ ] Auth method AppRole configurée pour Ansible/Kayobe
- [ ] Secret engine KV v2 activé pour les secrets OpenStack
- [ ] Backup Raft snapshot automatisé (cron quotidien)
- [ ] Tests de résilience : arrêt d'un nœud Vault = service maintenu

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-2.1

---

### US-2.4 — PKI interne (CA racine, CA intermédiaire)

**Description** : Mettre en place la PKI interne via les secret engines PKI de Vault, conformément à l'architecture de sécurité. Créer la CA racine (offline, durée 10 ans, ECDSA P-384), la CA intermédiaire (online, durée 3 ans, ECDSA P-384), et les rôles d'émission de certificats (openstack-internal, openstack-external, ceph-internal). Configurer la rotation automatique des certificats leaf (90 jours).

**Critères d'acceptation** :
- [ ] CA racine créée dans Vault (PKI secret engine `pki`, TTL 10 ans)
- [ ] CA intermédiaire créée et signée par la CA racine (`pki_int`, TTL 3 ans)
- [ ] Rôles d'émission configurés : `openstack-internal`, `openstack-external`, `ceph-internal`
- [ ] Certificat leaf de test émis et vérifié (chaîne de confiance complète)
- [ ] CRL (Certificate Revocation List) configurée et accessible
- [ ] Playbook Ansible de rotation automatique des certificats fonctionnel
- [ ] Alerte Prometheus configurée pour les certificats expirant dans < 30 jours
- [ ] Documentation de la cérémonie de clé pour la CA racine

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-2.3

---

### US-2.5 — Registry Docker privé

**Description** : Déployer un registry Docker privé sur le nœud seed pour héberger les images Kolla-Ansible. Ce registry est essentiel pour la reproductibilité des déploiements et le fonctionnement en air-gap. Configurer le TLS (certificat issu de la PKI interne), l'authentification, et le pull des images Kolla depuis le registry officiel.

**Critères d'acceptation** :
- [ ] Registry Docker déployé sur le seed (port 4000 ou 5000)
- [ ] TLS activé avec certificat issu de la PKI Vault
- [ ] Images Kolla pour la version OpenStack cible (2025.1 Epoxy ou 2024.2 Dalmatian) téléchargées et poussées dans le registry
- [ ] Tous les nœuds peuvent pull depuis le registry privé (`docker pull seed:4000/kolla/...`)
- [ ] Vérification d'intégrité des images (checksums SHA256)
- [ ] Espace disque suffisant (> 50 Go) et monitoring de l'utilisation
- [ ] Procédure documentée de mise à jour des images (upgrade OpenStack)

**Estimation** : M
**Priorité** : Critique
**Dépendances** : US-2.4 (pour le certificat TLS)

---

## Epic 3 : Provisioning Kayobe

> **Objectif** : Provisionner et configurer les 21 nœuds bare-metal via le workflow Kayobe (Bifrost/PXE), du seed à l'overcloud.

---

### US-3.1 — Seed node deployment (Bifrost)

**Description** : Déployer et configurer le nœud seed via Kayobe. Le seed exécute Bifrost (Ironic standalone) pour le provisioning PXE des nœuds overcloud, ainsi que le registry Docker privé. Exécuter les commandes `kayobe seed host configure` et `kayobe seed service deploy` pour installer Bifrost, le DHCP/TFTP pour le PXE, et le registry.

**Critères d'acceptation** :
- [ ] `kayobe seed host configure` exécuté avec succès (OS configuré, réseau, NTP, Docker)
- [ ] `kayobe seed service deploy` exécuté avec succès (Bifrost opérationnel)
- [ ] Bifrost (Ironic standalone) fonctionnel : API accessible, drivers IPMI configurés
- [ ] Service DHCP/TFTP du seed opérationnel sur le réseau de provisioning
- [ ] Registry Docker fonctionnel et accessible depuis le réseau management
- [ ] Enregistrement des 20 nœuds overcloud dans Bifrost (introspection IPMI)
- [ ] `kayobe overcloud inventory discover` retourne l'inventaire complet

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-2.5, US-2.2

---

### US-3.2 — Overcloud provision (PXE boot, OS deploy)

**Description** : Provisionner le système d'exploitation (Rocky Linux 9, ADR-003) sur les 20 nœuds overcloud via PXE boot piloté par Bifrost. Exécuter `kayobe overcloud provision` pour déployer l'image OS sur chaque nœud. Vérifier que tous les nœuds démarrent correctement sur l'OS installé.

**Critères d'acceptation** :
- [ ] `kayobe overcloud provision` exécuté avec succès sur les 20 nœuds
- [ ] Rocky Linux 9 installé sur tous les nœuds (version vérifiée)
- [ ] Partitionnement conforme aux exigences CIS (partitions séparées : `/tmp`, `/var`, `/var/log`, `/var/log/audit`, `/home`)
- [ ] Accès SSH fonctionnel depuis le control host vers chaque nœud
- [ ] Connectivité réseau de base vérifiée (ping management)
- [ ] Temps d'exécution documenté (baseline pour les futurs re-provisionings)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-3.1

---

### US-3.3 — Overcloud host configure (réseau, NTP, Docker, hardening)

**Description** : Configurer les nœuds overcloud via `kayobe overcloud host configure`. Cette étape inclut : configuration réseau complète (bonding LACP, VLANs, MTU 9000), synchronisation NTP (chrony), installation et configuration Docker (daemon, registry privé), hardening CIS Benchmark Level 2 (SELinux enforcing, auditd, SSH durci, firewalld). Le hardening est appliqué via des custom playbooks Kayobe hooks.

**Critères d'acceptation** :
- [ ] `kayobe overcloud host configure` exécuté avec succès sur les 20 nœuds
- [ ] Bonding LACP actif sur chaque nœud (2 liens, vérifié via `cat /proc/net/bonding/bond0`)
- [ ] VLANs assignés correctement selon le rôle du nœud (contrôleur, compute, OSD, réseau)
- [ ] MTU 9000 vérifié sur les réseaux tunnel (130) et Ceph (140, 141)
- [ ] NTP synchronisé (chrony, offset < 10 ms sur tous les nœuds)
- [ ] Docker opérationnel, configuré pour utiliser le registry privé du seed
- [ ] SELinux en mode `enforcing` sur tous les nœuds
- [ ] auditd actif avec les règles CIS
- [ ] SSH : clés Ed25519 uniquement, `PermitRootLogin no`, `PasswordAuthentication no`
- [ ] firewalld actif et configuré
- [ ] Scan CIS Benchmark validé (score > 90%)

**Estimation** : XL
**Priorité** : Critique
**Dépendances** : US-3.2, US-2.4 (certificats pour Docker TLS)

---

## Epic 4 : Déploiement OpenStack

> **Objectif** : Déployer les services OpenStack via Kolla-Ansible, le cluster Ceph, le backend réseau OVN et activer le chiffrement TLS sur tous les endpoints.

---

### US-4.1 — Kolla-Ansible service deploy (control plane)

**Description** : Déployer l'ensemble des services OpenStack conteneurisés via `kayobe overcloud service deploy`. Cela inclut : Keystone, Nova, Neutron (OVN), Cinder, Glance, Horizon, Heat, Barbican, HAProxy, Keepalived, MariaDB Galera, RabbitMQ cluster, Memcached. Configurer les VIP internes et externes, les endpoints API, et vérifier la haute disponibilité du control plane.

**Critères d'acceptation** :
- [ ] `kayobe overcloud service deploy` exécuté avec succès
- [ ] Tous les conteneurs Kolla en état `healthy` sur les 3 contrôleurs
- [ ] VIP interne (`kolla_internal_vip_address`) accessible et fonctionnelle
- [ ] VIP externe (`kolla_external_vip_address`) accessible et fonctionnelle
- [ ] Keystone : `openstack token issue` retourne un token valide
- [ ] MariaDB Galera : cluster de 3 nœuds, `wsrep_cluster_size = 3`
- [ ] RabbitMQ : cluster de 3 nœuds, quorum queues activées
- [ ] HAProxy : backend servers all UP pour chaque service
- [ ] Keepalived : failover VIP testé (arrêt d'un contrôleur → VIP bascule)
- [ ] Horizon accessible via le navigateur (HTTPS, VIP externe)
- [ ] API catalog complet (`openstack catalog list`)

**Estimation** : XL
**Priorité** : Critique
**Dépendances** : US-3.3

---

### US-4.2 — Ceph cluster deployment

**Description** : Déployer le cluster Ceph all-flash NVMe via `ceph-ansible` intégré à Kayobe, conformément à l'ADR-002. Configurer les 5 nœuds OSD (30 OSD NVMe, 7.68 To chacun), les 3 moniteurs colocalisés sur les contrôleurs, le chiffrement dm-crypt/LUKS sur chaque OSD, et les pools différenciés (réplication ×3 pour performance, erasure coding 4+2 pour capacité).

**Critères d'acceptation** :
- [ ] Cluster Ceph déployé : `ceph health` retourne `HEALTH_OK`
- [ ] 30 OSD actifs et en état `up/in`
- [ ] 3 moniteurs actifs (quorum vérifié)
- [ ] Chiffrement dm-crypt/LUKS actif sur chaque OSD
- [ ] Pools créés : `volumes` (rep ×3), `images` (rep ×3), `vms` (rep ×3), `backups` (EC 4+2)
- [ ] Intégration Cinder vérifiée : création d'un volume test, attachement à une VM
- [ ] Intégration Glance vérifiée : upload d'une image test
- [ ] Performance baseline : test `rados bench` (IOPS, latence, throughput)
- [ ] Ceph messenger v2 avec chiffrement activé (trafic inter-OSD et client-OSD)
- [ ] Dashboard Ceph Manager accessible

**Estimation** : XL
**Priorité** : Critique
**Dépendances** : US-4.1

---

### US-4.3 — OVN configuration

**Description** : Configurer le backend réseau OVN conformément à l'ADR-001. Vérifier le routage distribué natif, les floating IP distribuées, et les OVN Gateway Chassis sur les nœuds réseau. Créer les réseaux provider et les sous-réseaux de base. Configurer les security groups par défaut (deny all ingress).

**Critères d'acceptation** :
- [ ] `neutron_plugin_agent: ovn` configuré dans Kolla-Ansible
- [ ] `ovn-controller` actif sur chaque hyperviseur (compute + réseau)
- [ ] OVN Northbound et Southbound DB en cluster HA sur les contrôleurs
- [ ] Routage distribué vérifié : trafic inter-subnet ne passe pas par les nœuds réseau
- [ ] Floating IP distribuées activées (`neutron_ovn_distributed_fip: yes`)
- [ ] Gateway Chassis configurés sur les 2 nœuds réseau
- [ ] Réseau provider créé et fonctionnel (VLAN, connectivité vers le réseau corporate)
- [ ] Security group par défaut : deny all ingress, allow all egress
- [ ] Test complet : création VM, attribution floating IP, accès SSH depuis le corporate
- [ ] `ovn-trace` fonctionnel pour le diagnostic

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-4.1

---

### US-4.4 — TLS activation (interne + externe)

**Description** : Activer le chiffrement TLS sur tous les endpoints OpenStack (interne et externe) conformément à l'architecture de sécurité. Utiliser les certificats émis par la PKI Vault (US-2.4). Configurer le re-chiffrement HAProxy → backend (pas de passthrough). Activer TLS sur MariaDB Galera, RabbitMQ et les bases OVN NB/SB. Configurer HSTS sur les endpoints externes.

**Critères d'acceptation** :
- [ ] `kolla_enable_tls_internal: yes` et `kolla_enable_tls_external: yes` configurés
- [ ] Tous les endpoints API répondent en HTTPS (vérifié via `openstack endpoint list`)
- [ ] Certificats émis par la PKI Vault (chaîne de confiance vérifiée)
- [ ] TLS 1.3 appliqué sur les endpoints externes (vérifié via `ssl-enum-ciphers`)
- [ ] TLS activé sur MariaDB Galera (`galera_enable_tls: yes`)
- [ ] TLS activé sur RabbitMQ (`rabbitmq_enable_tls: yes`)
- [ ] TLS activé sur OVN NB/SB DB (ports 6641/6642 en mode secure)
- [ ] HSTS activé sur Horizon et les endpoints externes
- [ ] Pas de trafic en clair observé sur les réseaux internes (vérification `tcpdump`)
- [ ] Rotation automatique des certificats testée (renouvellement avant expiration)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-4.1, US-2.4

---

## Epic 5 : Intégration SI

> **Objectif** : Intégrer le cloud privé OpenStack avec les briques existantes du SI (annuaire, DNS, SIEM, backup, CI/CD).

---

### US-5.1 — Keystone OIDC/LDAP federation

**Description** : Intégrer Keystone avec l'IdP corporate (ADFS, Keycloak ou Azure AD) via le protocole OIDC pour l'authentification fédérée. Configurer les mappings groupes AD → projets/rôles OpenStack. Activer le MFA via l'IdP pour les accès administratifs (exigence HDS). Configurer le SSO pour Horizon.

**Critères d'acceptation** :
- [ ] IdP corporate configuré comme Identity Provider dans Keystone
- [ ] Authentification OIDC fonctionnelle (login via l'IdP, token Keystone émis)
- [ ] Mappings AD configurés : `GG_Cloud_Platform_Admins` → admin, `GG_Cloud_Projet_<X>_Member` → member
- [ ] MFA activé pour les comptes administratifs via l'IdP
- [ ] SSO Horizon fonctionnel (WebSSO via `trusted_dashboard`)
- [ ] CLI OpenStack fonctionnel avec `--os-auth-type v3oidcpassword`
- [ ] Déconnexion AD = perte d'accès OpenStack vérifiée (après expiration du token)
- [ ] Comptes de service OpenStack restent en local Keystone (non fédérés)

**Estimation** : L
**Priorité** : Haute
**Dépendances** : US-4.1

---

### US-5.2 — DNS Designate integration

**Description** : Déployer Designate (DNS-as-a-Service) et l'intégrer avec l'infrastructure DNS corporate via délégation de zone. Configurer l'auto-création d'enregistrements DNS lors du provisioning de VMs (handlers nova_fixed et neutron_floatingip). Configurer le split-horizon DNS.

**Critères d'acceptation** :
- [ ] Designate déployé via Kolla-Ansible (`enable_designate: yes`)
- [ ] Zone `cloud.corp.example.com` créée et déléguée depuis le DNS corporate
- [ ] Zone reverse PTR configurée
- [ ] Auto-DNS activé : boot d'une VM → enregistrement A créé automatiquement
- [ ] Attribution d'une floating IP → enregistrement DNS créé automatiquement
- [ ] Résolution bidirectionnelle vérifiée (cloud → corporate et corporate → cloud)
- [ ] Forwarders configurés vers les DNS corporate
- [ ] API Designate fonctionnelle (création manuelle de record sets)

**Estimation** : M
**Priorité** : Haute
**Dépendances** : US-4.1, US-4.3

---

### US-5.3 — SIEM export

**Description** : Configurer l'export des logs et événements de sécurité depuis OpenSearch vers le SIEM d'entreprise (Splunk, QRadar, Elastic Security). Les sources à exporter incluent : audit Keystone (CADF), auditd, logs OVN ACL, logs HAProxy, logs firewall, audit Vault. Configurer le transport sécurisé (syslog TLS ou Kafka).

**Critères d'acceptation** :
- [ ] Pipeline d'export configuré (Logstash/Data Prepper → SIEM)
- [ ] Transport chiffré (TLS) entre OpenSearch et le SIEM
- [ ] Sources exportées : Keystone CADF, auditd, OVN ACL, HAProxy, Vault audit
- [ ] Format de log conforme aux attentes du SIEM (syslog RFC 5424, CEF ou JSON)
- [ ] Latence d'export < 5 minutes (near real-time)
- [ ] Volume d'export estimé et capacité SIEM validée
- [ ] Corrélation testée côté SIEM (événement de sécurité détecté et visualisé)
- [ ] Alertes SIEM configurées pour les événements critiques

**Estimation** : L
**Priorité** : Haute
**Dépendances** : US-7.2 (OpenSearch doit être déployé)

---

### US-5.4 — Backup Veeam integration

**Description** : Déployer Veeam Backup for OpenStack et l'intégrer avec les APIs Cinder/Keystone pour la sauvegarde des VMs et volumes. Configurer les backup jobs (snapshot-based, incremental), les politiques de rétention GFS, et les backup copy jobs vers le repository Veeam corporate pour l'externalisation off-site (exigence HDS activité 6).

**Critères d'acceptation** :
- [ ] VM Veeam Backup for OpenStack déployée dans le cloud
- [ ] Intégration API Keystone/Cinder fonctionnelle (application credential dédié)
- [ ] Backup snapshot-based testé (VM + volumes, quasi-instantané via RBD snapshot)
- [ ] Backup incrémental fonctionnel (CBT via RBD diff)
- [ ] Restore testé : VM complète, volume individuel, fichier individuel
- [ ] Backup copy job vers le repository corporate configuré et opérationnel
- [ ] Politique de rétention GFS configurée (7 quotidiens, 4 hebdomadaires, 12 mensuels)
- [ ] Alerting configuré en cas d'échec de backup
- [ ] Documentation de la procédure de restauration

**Estimation** : L
**Priorité** : Haute
**Dépendances** : US-4.1, US-4.2

---

### US-5.5 — CI/CD pipeline (Terraform)

**Description** : Mettre en place le pipeline CI/CD permettant aux équipes applicatives de déployer leurs ressources sur le cloud via Terraform. Configurer le provider OpenStack Terraform, le backend de state (GitLab ou S3 Ceph RGW), les modules Terraform réutilisables, et le pipeline GitLab CI (validate → plan → apply). Créer les application credentials Keystone dédiés au pipeline.

**Critères d'acceptation** :
- [ ] Provider Terraform OpenStack configuré et fonctionnel
- [ ] Backend de state distant configuré (GitLab HTTP backend ou S3 RGW)
- [ ] Application credential Keystone créé pour le pipeline (droits `member` sur un projet de test)
- [ ] Pipeline GitLab CI fonctionnel : stages validate, plan, apply (apply = manual approval)
- [ ] Modules Terraform de base créés (VM + volume + security group + floating IP)
- [ ] Test complet : MR → plan → approval → apply → ressources créées dans OpenStack
- [ ] Policy-as-Code : validation des plans Terraform (naming, quotas, security groups)
- [ ] Documentation développeur (guide d'utilisation du pipeline)

**Estimation** : L
**Priorité** : Moyenne
**Dépendances** : US-4.1, US-4.3, US-5.1

---

## Epic 6 : Sécurité & conformité

> **Objectif** : Appliquer le durcissement CIS, préparer la conformité RGPD/HDS, et déployer les outils de détection d'intrusion.

---

### US-6.1 — Hardening CIS Benchmark

**Description** : Appliquer le CIS Benchmark Rocky Linux 9 Level 2 — Server sur l'ensemble des 21 nœuds via un playbook Ansible intégré aux custom hooks Kayobe (`overcloud host configure`). Documenter les dérogations nécessaires pour le fonctionnement de Kolla-Ansible/Docker. Valider avec un scan de conformité.

**Critères d'acceptation** :
- [ ] Playbook CIS Benchmark intégré aux hooks Kayobe et exécuté sur tous les nœuds
- [ ] Score CIS > 90% sur un scan de conformité (OpenSCAP ou outil équivalent)
- [ ] Dérogations documentées et validées par le RSSI (avec contrôles compensatoires)
- [ ] SELinux `enforcing` vérifié sur chaque nœud
- [ ] auditd actif avec les règles CIS complètes
- [ ] Politique de mots de passe conforme (minlen=14, complexité, expiration 90 jours)
- [ ] SSH durci (clés uniquement, no root login, MaxAuthTries 4)
- [ ] Partitions séparées vérifiées (`/tmp`, `/var`, `/var/log`, `/var/log/audit`)
- [ ] Fail2ban déployé sur le bastion SSH et les contrôleurs
- [ ] Rapport de conformité archivé (traçabilité HDS)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-3.3

---

### US-6.2 — AIPD RGPD

**Description** : Réaliser l'Analyse d'Impact relative à la Protection des Données (AIPD) conformément à l'article 35 du RGPD. L'AIPD couvre les traitements de données personnelles transitant par la plateforme cloud (identités Keystone, journalisation, monitoring). Documenter les mesures techniques de mitigation implémentées.

**Critères d'acceptation** :
- [ ] AIPD rédigée selon la méthodologie CNIL (PIA)
- [ ] Traitements identifiés : gestion des identités, journalisation, monitoring
- [ ] Risques évalués pour les droits et libertés des personnes
- [ ] Mesures de mitigation documentées : chiffrement, pseudonymisation, contrôle d'accès, rétention
- [ ] Pseudonymisation des logs implémentée (pipeline OpenSearch)
- [ ] Politique de rétention des logs définie et configurée (ILM OpenSearch)
- [ ] AIPD validée par le DPO
- [ ] AIPD archivée (disponible en cas de contrôle CNIL)

**Estimation** : M
**Priorité** : Haute
**Dépendances** : US-4.1, US-7.2

---

### US-6.3 — Certification HDS preparation

**Description** : Préparer le dossier de certification HDS (activités 1-6) en formalisant le SMSI ISO 27001, les procédures opérationnelles, et les preuves techniques de conformité. Identifier l'organisme certificateur (COFRAC). Planifier l'audit blanc et l'audit de certification.

**Critères d'acceptation** :
- [ ] PSSI (Politique de Sécurité du SI) formalisée et approuvée
- [ ] Registre des traitements HDS documenté
- [ ] Procédures opérationnelles rédigées : gestion des incidents, gestion du changement, backup/restore, PRA
- [ ] Preuves techniques collectées : rapports CIS, configurations TLS, audit trail, tests de résilience
- [ ] Organisme certificateur identifié et contacté
- [ ] Calendrier de certification défini (audit blanc → audit de certification)
- [ ] Écarts identifiés lors de l'audit blanc et plan de remédiation établi
- [ ] Formation ISO 27001/HDS dispensée à l'équipe

**Estimation** : XL
**Priorité** : Haute
**Dépendances** : US-6.1, US-6.2, US-7.1, US-7.2

---

### US-6.4 — IDS/IPS deployment

**Description** : Déployer Suricata en mode IDS/IPS sur les nœuds réseau (OVN Gateway Chassis) pour inspecter le trafic Nord-Sud. Configurer les règles Emerging Threats + règles custom OpenStack. Déployer AIDE sur tous les nœuds pour la détection de modification de fichiers système. Exporter les alertes vers OpenSearch/SIEM.

**Critères d'acceptation** :
- [ ] Suricata déployé sur les 2 nœuds réseau
- [ ] Ruleset Emerging Threats (ET Open) chargé et mis à jour automatiquement
- [ ] Alertes Suricata exportées vers OpenSearch (format EVE JSON)
- [ ] AIDE déployé sur tous les nœuds, vérification quotidienne activée (cron)
- [ ] Alertes AIDE exportées vers OpenSearch
- [ ] Test de détection : scan de ports détecté par Suricata, modification de fichier détectée par AIDE
- [ ] Règles custom OpenStack créées (signatures spécifiques : exploitation API, brute-force Keystone)
- [ ] Intégration avec Alertmanager (alerte critique en cas de signature haute sévérité)
- [ ] Performance validée : Suricata ne dégrade pas le trafic réseau (< 5% overhead)

**Estimation** : L
**Priorité** : Moyenne
**Dépendances** : US-4.3, US-7.2

---

## Epic 7 : Observabilité

> **Objectif** : Mettre en place la stack complète d'observabilité (métriques, logs, alerting) et les runbooks opérationnels.

---

### US-7.1 — Prometheus + Grafana dashboards

**Description** : Déployer Prometheus et Grafana via Kolla-Ansible pour la supervision du control plane et de l'infrastructure. Configurer les exporters (node_exporter, ceph_exporter, openstack-exporter, haproxy_exporter, vault_exporter). Créer les dashboards Grafana pour chaque composant (Ceph, Nova, Neutron, MariaDB Galera, RabbitMQ, infrastructure hôte).

**Critères d'acceptation** :
- [ ] Prometheus déployé et scraping tous les targets (vérifier via `/targets`)
- [ ] Exporters déployés : node_exporter (tous les nœuds), ceph_exporter, openstack-exporter, haproxy_exporter, rabbitmq_exporter
- [ ] Grafana accessible via HTTPS (VIP interne ou externe)
- [ ] Dashboards créés : vue infrastructure (CPU/RAM/disque/réseau par nœud), Ceph cluster, OpenStack APIs (latence, erreurs), MariaDB Galera, RabbitMQ, HAProxy backends
- [ ] Rétention Prometheus configurée (90 jours court terme)
- [ ] Authentification Grafana intégrée (LDAP/OIDC ou comptes locaux)
- [ ] Datasource Prometheus configuré dans Grafana
- [ ] Thanos ou VictoriaMetrics configuré pour la rétention long terme (2 ans) — optionnel phase 1

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-4.1

---

### US-7.2 — OpenSearch log aggregation

**Description** : Déployer OpenSearch et OpenSearch Dashboards via Kolla-Ansible pour l'agrégation centralisée des logs. Configurer les sources de logs (services OpenStack, auditd, syslog, OVN, Ceph, Vault). Configurer les index lifecycle management (ILM) pour la rétention conforme HDS.

**Critères d'acceptation** :
- [ ] OpenSearch cluster déployé (3 nœuds minimum pour la HA)
- [ ] OpenSearch Dashboards accessible via HTTPS
- [ ] Sources de logs collectées : OpenStack services, auditd, syslog, OVN, Ceph, Vault
- [ ] Index patterns configurés (par service et par jour)
- [ ] ILM configuré : hot (7 jours) → warm (30 jours) → cold (90 jours) → delete (365 jours)
- [ ] Rétention des logs d'audit Keystone (CADF) : 5 ans (archivage)
- [ ] Dashboards de base créés : vue logs par service, erreurs, audit trail
- [ ] Intégrité des logs : index append-only, hash SHA-256 quotidien stocké dans Vault

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-4.1

---

### US-7.3 — Alerting rules

**Description** : Configurer les règles d'alerting dans Prometheus Alertmanager et OpenSearch Alerting. Définir les seuils d'alerte pour chaque composant (infrastructure, Ceph, OpenStack, sécurité). Configurer les canaux de notification (email, Slack/Teams, PagerDuty, webhook ITSM). Intégrer avec l'ITSM corporate pour la création automatique d'incidents.

**Critères d'acceptation** :
- [ ] Alertmanager configuré avec les receivers : email, Slack/Teams, webhook ITSM
- [ ] Règles d'alerte infrastructure : CPU > 90%, RAM > 90%, disque > 85%, nœud down
- [ ] Règles d'alerte Ceph : OSD down, PG degraded, nearfull, health warning/error
- [ ] Règles d'alerte OpenStack : service API indisponible, latence > 5s, erreurs 5xx
- [ ] Règles d'alerte sécurité : brute-force SSH, certificat expirant, Vault sealed, AVC denial
- [ ] Règles d'alerte HA : Galera cluster size < 3, RabbitMQ partitioned, HAProxy backend down
- [ ] Routing d'alertes : critical → ITSM P1 + PagerDuty, warning → email
- [ ] Silencing/inhibition configurés (éviter le flood d'alertes)
- [ ] Test de bout en bout : alerte déclenchée → notification reçue → incident ITSM créé

**Estimation** : M
**Priorité** : Haute
**Dépendances** : US-7.1, US-7.2

---

### US-7.4 — Runbooks

**Description** : Rédiger les runbooks opérationnels pour les scénarios d'incident et les opérations courantes. Chaque runbook décrit les symptômes, le diagnostic, les actions correctives et l'escalade. Les runbooks sont versionnés dans Git et liés aux alertes Prometheus/OpenSearch.

**Critères d'acceptation** :
- [ ] Runbooks rédigés pour les scénarios critiques :
  - Nœud contrôleur down (failover HA)
  - OSD Ceph down (recovery/rebuild)
  - Split-brain MariaDB Galera
  - RabbitMQ partition
  - Vault sealed (procédure unseal)
  - Certificat TLS expiré (rotation d'urgence)
  - Incident de sécurité (procédure IRP NIST SP 800-61)
- [ ] Runbooks rédigés pour les opérations courantes :
  - Ajout d'un nœud compute
  - Upgrade OpenStack (rolling upgrade)
  - Rotation des secrets/mots de passe
  - Backup et restore MariaDB
  - Extension du cluster Ceph
- [ ] Runbooks liés aux alertes (lien dans les annotations Prometheus/OpenSearch)
- [ ] Runbooks versionnés dans Git
- [ ] Revue et validation par l'équipe ops

**Estimation** : L
**Priorité** : Haute
**Dépendances** : US-7.1, US-7.2, US-7.3

---

## Epic 8 : Validation & mise en production

> **Objectif** : Valider la plateforme (fonctionnel, HA, performance, PRA), documenter les opérations, et procéder au go-live.

---

### US-8.1 — Tests fonctionnels

**Description** : Exécuter une suite complète de tests fonctionnels couvrant tous les services OpenStack déployés. Valider les workflows utilisateur de bout en bout : création de projet, provisioning de VM, attachement de volume, réseau, floating IP, sécurité.

**Critères d'acceptation** :
- [ ] Test Keystone : création de domaine, projet, utilisateur, attribution de rôles
- [ ] Test Nova : création de VM (boot from image, boot from volume), resize, migration live
- [ ] Test Cinder : création de volume, attachement, détachement, snapshot, backup
- [ ] Test Neutron/OVN : création de réseau, sous-réseau, routeur, floating IP, security groups
- [ ] Test Glance : upload d'image, boot depuis l'image
- [ ] Test Heat : déploiement d'une stack multi-ressources
- [ ] Test Barbican : stockage et récupération d'un secret, volume chiffré LUKS
- [ ] Test Horizon : parcours complet via l'interface web
- [ ] Test Designate : création de zone, record set, résolution DNS
- [ ] Tempest (suite de tests OpenStack) exécuté avec > 95% de réussite
- [ ] Rapport de tests archivé

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-4.1, US-4.2, US-4.3, US-4.4

---

### US-8.2 — Tests HA (failover scenarios)

**Description** : Valider la haute disponibilité de la plateforme en simulant des pannes sur chaque composant critique. Mesurer le temps de failover, vérifier l'absence de perte de données et la continuité de service.

**Critères d'acceptation** :
- [ ] Test contrôleur : arrêt d'1 contrôleur sur 3 → APIs toujours accessibles (failover VIP < 5 s)
- [ ] Test MariaDB Galera : arrêt d'1 nœud → cluster opérationnel (`wsrep_cluster_size = 2`), pas de perte d'écriture
- [ ] Test RabbitMQ : arrêt d'1 nœud → cluster opérationnel, quorum queues sans perte de message
- [ ] Test Ceph : arrêt d'1 OSD → cluster `HEALTH_WARN`, pas de perte de données, rebuild automatique
- [ ] Test compute : arrêt d'1 hyperviseur → VMs non impactées (sauf celles hébergées sur le nœud)
- [ ] Test réseau : perte d'un switch spine → dégradation de bande passante sans perte de connectivité
- [ ] Test VIP : failover Keepalived testé (arrêt du master → slave prend le relais)
- [ ] Test Vault : arrêt d'1 nœud Vault → service maintenu
- [ ] Temps de failover mesuré et documenté pour chaque composant
- [ ] Rapport de tests HA archivé

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-8.1

---

### US-8.3 — Tests performance (benchmark)

**Description** : Exécuter des benchmarks de performance pour établir la baseline de la plateforme et valider le dimensionnement. Tester les performances compute (CPU, mémoire), stockage (IOPS, latence, throughput Ceph), réseau (bande passante overlay OVN, latence inter-VM).

**Critères d'acceptation** :
- [ ] Benchmark Ceph : `rados bench` et `fio` via RBD → IOPS et latence conformes aux attentes (sub-ms latence, > 100K IOPS en lecture 4K par OSD)
- [ ] Benchmark réseau : `iperf3` entre VMs → bande passante overlay OVN > 20 Gbps, latence < 0.5 ms intra-leaf
- [ ] Benchmark compute : `sysbench` CPU/mémoire → performances conformes au matériel
- [ ] Benchmark API : Rally ou `openstack-benchmark` → latence API < 1 s pour les opérations CRUD
- [ ] Benchmark boot : temps de boot d'une VM (image Glance → VM ready) < 30 s
- [ ] Test de charge : provisioning simultané de 50 VMs → pas de dégradation du control plane
- [ ] Résultats documentés et comparés aux cibles du DAT
- [ ] Goulots d'étranglement identifiés et plans de mitigation définis

**Estimation** : M
**Priorité** : Haute
**Dépendances** : US-8.1

---

### US-8.4 — PRA test

**Description** : Tester le Plan de Reprise d'Activité (PRA) en mode Pilot Light conformément à l'ADR-007. Valider les procédures de restauration : backup MariaDB, restauration des volumes Ceph (RBD mirroring), re-déploiement Kayobe depuis le dépôt Git, restauration Vault.

**Critères d'acceptation** :
- [ ] Test restore MariaDB : sauvegarde restaurée sur un cluster vierge, données intègres
- [ ] Test restore Vault : snapshot Raft restauré, secrets accessibles
- [ ] Test restore Ceph : volume restauré depuis un backup, données vérifiées
- [ ] Test re-déploiement Kayobe : à partir du dépôt Git et des sauvegardes, infrastructure reconstruite
- [ ] RPO mesuré et conforme aux exigences (minutes pour Ceph RBD mirror, heures pour MariaDB)
- [ ] RTO mesuré et conforme aux exigences (heures pour le control plane, minutes pour les données)
- [ ] Procédure PRA documentée étape par étape
- [ ] Exercice PRA complet réalisé au moins une fois avant le go-live
- [ ] Rapport PRA archivé (preuve HDS)

**Estimation** : L
**Priorité** : Critique
**Dépendances** : US-5.4, US-4.2, US-8.2

---

### US-8.5 — Documentation opérationnelle

**Description** : Rédiger la documentation opérationnelle complète destinée à l'équipe Cloud/DevOps pour l'exploitation day-2. Inclut : guide d'administration, procédures opérationnelles, architecture technique (DAT/HLD/LLD mis à jour), guide utilisateur (self-service).

**Critères d'acceptation** :
- [ ] Guide d'administration Kayobe : commandes courantes, workflow de déploiement, upgrade
- [ ] Procédures opérationnelles : ajout/suppression de nœuds, rotation des secrets, maintenance
- [ ] DAT/HLD/LLD mis à jour avec les valeurs réelles (IPs, hostnames, versions)
- [ ] Guide utilisateur : création de VM, volume, réseau via Horizon et CLI
- [ ] Matrice RACI opérationnelle (qui fait quoi en exploitation)
- [ ] Contacts d'astreinte et procédure d'escalade documentés
- [ ] Documentation versionnée dans Git
- [ ] Revue documentaire validée par l'équipe

**Estimation** : L
**Priorité** : Haute
**Dépendances** : US-8.1, US-8.2, US-8.3, US-8.4

---

### US-8.6 — Go-live

**Description** : Procéder à la mise en production de la plateforme OpenStack. Valider les critères de go-live (tous les tests passés, documentation complète, équipe formée, monitoring opérationnel, astreinte en place). Réaliser le basculement des premiers workloads applicatifs vers le cloud privé.

**Critères d'acceptation** :
- [ ] Checklist go-live validée :
  - Tous les tests fonctionnels passés (US-8.1)
  - Tous les tests HA passés (US-8.2)
  - Performance conforme aux cibles (US-8.3)
  - PRA testé et documenté (US-8.4)
  - Documentation opérationnelle complète (US-8.5)
  - Monitoring et alerting opérationnels (US-7.1, US-7.2, US-7.3)
  - Runbooks validés (US-7.4)
  - Hardening CIS appliqué (US-6.1)
  - TLS activé partout (US-4.4)
- [ ] Comité go-live réuni (DSI, RSSI, architecte, équipe cloud)
- [ ] PV de recette signé
- [ ] Premiers projets tenant créés
- [ ] Premiers workloads applicatifs migrés ou déployés
- [ ] Astreinte 24/7 activée pour la période de stabilisation (30 jours)
- [ ] Hypercare : support renforcé pendant 30 jours post-go-live
- [ ] Communication interne : annonce de disponibilité du cloud privé

**Estimation** : M
**Priorité** : Critique
**Dépendances** : US-8.1, US-8.2, US-8.3, US-8.4, US-8.5, US-7.1, US-7.2, US-7.3, US-7.4, US-6.1

---

## Matrice de synthèse

| ID | Story | Estimation | Priorité | Dépendances |
|---|---|---|---|---|
| **Epic 1 — Préparation infrastructure** | | | | |
| US-1.1 | Procurement matériel | XL | Critique | — |
| US-1.2 | Rack & stack datacenter | L | Critique | US-1.1 |
| US-1.3 | Cabling réseau | L | Critique | US-1.2 |
| US-1.4 | Configuration switches | XL | Critique | US-1.3 |
| **Epic 2 — Fondations** | | | | |
| US-2.1 | Setup Ansible control host | M | Critique | US-1.4 |
| US-2.2 | Configuration Git repository | M | Critique | US-2.1 |
| US-2.3 | Setup Vault HA cluster | L | Critique | US-2.1 |
| US-2.4 | PKI interne | L | Critique | US-2.3 |
| US-2.5 | Registry Docker privé | M | Critique | US-2.4 |
| **Epic 3 — Provisioning Kayobe** | | | | |
| US-3.1 | Seed node deployment | L | Critique | US-2.5, US-2.2 |
| US-3.2 | Overcloud provision | L | Critique | US-3.1 |
| US-3.3 | Overcloud host configure | XL | Critique | US-3.2, US-2.4 |
| **Epic 4 — Déploiement OpenStack** | | | | |
| US-4.1 | Kolla-Ansible service deploy | XL | Critique | US-3.3 |
| US-4.2 | Ceph cluster deployment | XL | Critique | US-4.1 |
| US-4.3 | OVN configuration | L | Critique | US-4.1 |
| US-4.4 | TLS activation | L | Critique | US-4.1, US-2.4 |
| **Epic 5 — Intégration SI** | | | | |
| US-5.1 | Keystone OIDC/LDAP federation | L | Haute | US-4.1 |
| US-5.2 | DNS Designate integration | M | Haute | US-4.1, US-4.3 |
| US-5.3 | SIEM export | L | Haute | US-7.2 |
| US-5.4 | Backup Veeam integration | L | Haute | US-4.1, US-4.2 |
| US-5.5 | CI/CD pipeline Terraform | L | Moyenne | US-4.1, US-4.3, US-5.1 |
| **Epic 6 — Sécurité & conformité** | | | | |
| US-6.1 | Hardening CIS Benchmark | L | Critique | US-3.3 |
| US-6.2 | AIPD RGPD | M | Haute | US-4.1, US-7.2 |
| US-6.3 | Certification HDS preparation | XL | Haute | US-6.1, US-6.2, US-7.1, US-7.2 |
| US-6.4 | IDS/IPS deployment | L | Moyenne | US-4.3, US-7.2 |
| **Epic 7 — Observabilité** | | | | |
| US-7.1 | Prometheus + Grafana dashboards | L | Critique | US-4.1 |
| US-7.2 | OpenSearch log aggregation | L | Critique | US-4.1 |
| US-7.3 | Alerting rules | M | Haute | US-7.1, US-7.2 |
| US-7.4 | Runbooks | L | Haute | US-7.1, US-7.2, US-7.3 |
| **Epic 8 — Validation & MEP** | | | | |
| US-8.1 | Tests fonctionnels | L | Critique | US-4.1, US-4.2, US-4.3, US-4.4 |
| US-8.2 | Tests HA | L | Critique | US-8.1 |
| US-8.3 | Tests performance | M | Haute | US-8.1 |
| US-8.4 | PRA test | L | Critique | US-5.4, US-4.2, US-8.2 |
| US-8.5 | Documentation opérationnelle | L | Haute | US-8.1 à US-8.4 |
| US-8.6 | Go-live | M | Critique | US-8.1 à US-8.5, US-7.x, US-6.1 |

---

## Légende des estimations T-shirt

| Taille | Effort estimé | Durée approximative |
|---|---|---|
| **S** | 1-2 jours/homme | < 1 semaine |
| **M** | 3-5 jours/homme | 1-2 semaines |
| **L** | 5-10 jours/homme | 2-3 semaines |
| **XL** | 10-20 jours/homme | 3-6 semaines |

## Légende des priorités

| Priorité | Description |
|---|---|
| **Critique** | Bloquant pour la mise en production. Pas de contournement possible. |
| **Haute** | Nécessaire pour la conformité ou l'intégration SI. Peut être décalé post-go-live si justifié. |
| **Moyenne** | Amélioration significative. Peut être planifié en phase 2. |
