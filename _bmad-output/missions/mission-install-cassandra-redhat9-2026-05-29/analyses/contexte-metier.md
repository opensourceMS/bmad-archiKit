---
title: "Analyse du contexte métier"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-business-context"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Analyse du contexte métier

## 1. Objectifs business

L'installation d'Apache Cassandra dans un environnement industriel répond aux besoins suivants :

- **Stockage de données IoT/SCADA** : collecte et persistance de flux massifs de données provenant de capteurs industriels, automates programmables (PLC) et systèmes SCADA. Cassandra est conçu pour absorber des écritures intensives avec des latences faibles et prévisibles.
- **Données time-series** : modèle de données naturellement adapté aux séries temporelles (clé de partition par équipement/capteur, clustering par timestamp), permettant des requêtes performantes sur des fenêtres temporelles.
- **Haute volumétrie** : scalabilité linéaire horizontale — chaque nœud ajouté augmente proportionnellement le débit. Pas de single point of failure grâce à l'architecture peer-to-peer.
- **Disponibilité continue** : dans un contexte industriel, toute interruption de service peut entraîner des pertes de données critiques ou des arrêts de production. Le facteur de réplication multi-nœuds garantit la continuité de service même en cas de panne matérielle.
- **Souveraineté des données** : déploiement on-premise en environnement air-gapped, garantissant que les données industrielles sensibles ne quittent jamais le périmètre de l'entreprise.

## 2. Parties prenantes

| Partie prenante | Rôle | Responsabilités | Interactions clés |
|---|---|---|---|
| **DSI / Direction IT** | Sponsor | Validation budget, gouvernance IT, arbitrages | Comité de pilotage |
| **Équipe Infrastructure** | Opérations | Provisionnement serveurs RHEL 9, réseau, stockage | Installation, MCO |
| **Équipe Base de données (DBA)** | Administration | Configuration Cassandra, monitoring, backup, tuning | Exploitation quotidienne |
| **Équipe Sécurité (RSSI)** | Conformité | Validation architecture sécurité, audit, PKI | Revue sécurité, certificats |
| **Équipe Applicative / OT** | Développement | Intégration applications SCADA/IoT, drivers Cassandra | Modèle de données, requêtes |
| **Automaticiens / OT** | Métier | Définition des besoins capteurs, fréquences d'acquisition | Spécifications fonctionnelles |
| **Intégrateur / Prestataire** | Conseil | Architecture, déploiement, transfert de compétences | Phases projet |
| **Équipe Réseau** | Infrastructure | Segmentation réseau, firewall, règles inter-nœuds | Ports Cassandra (7000, 9042, 7199) |

## 3. Contraintes client

### 3.1 Haute disponibilité

- **Cluster multi-nœuds** : minimum 3 nœuds recommandé, idéalement 5+ pour une production industrielle.
- **Facteur de réplication** : RF=3 minimum avec `NetworkTopologyStrategy` (NTS). Ne jamais utiliser `SimpleStrategy` en production.
- **Niveau de consistance** : `LOCAL_QUORUM` pour les écritures et lectures critiques, permettant de tolérer la perte d'un nœud.
- **Tokens** : configuration de `num_tokens` à 4 ou 8 selon la taille cible du cluster (recommandation officielle Cassandra 5.0). Configurer `allocate_tokens_for_local_replication_factor` en cohérence.
- **Rack awareness** : utilisation de `GossipingPropertyFileSnitch` pour la topologie multi-rack on-premise. La configuration des racks doit être définie avant le premier démarrage du cluster (changement non supporté après provisionnement).
- **Réplication system_auth** : RF=3 minimum pour le keyspace `system_auth` afin de garantir l'accès même en cas de perte de nœud.

### 3.2 Sécurité renforcée

- **Chiffrement inter-nœuds (TLS)** : activation de `server_encryption_options` avec `internode_encryption: all`. Utilisation de keystores JKS ou PKCS12 avec certificats émis par la PKI interne.
- **Chiffrement client-nœud (TLS)** : activation de `client_encryption_options` avec `enabled: true` et `optional: false` (toutes les connexions client doivent être chiffrées).
- **Authentification** : passage de `AllowAllAuthenticator` à `PasswordAuthenticator`. Création d'un superutilisateur dédié et désactivation du compte `cassandra` par défaut.
- **Autorisation** : passage de `AllowAllAuthorizer` à `CassandraAuthorizer` avec politique de moindre privilège (whitelist).
- **Sécurité JMX** : restriction aux connexions locales (`LOCAL_JMX=yes`) ou, si accès distant requis, activation de l'authentification intégrée Cassandra avec SSL JMX.
- **Audit logging** : activation de l'audit logging natif de Cassandra pour la traçabilité des accès.
- **Hot-reloading des certificats** : Cassandra 5.0 supporte le rechargement à chaud des certificats SSL (polling toutes les 10 minutes ou via `nodetool reloadssl`).

### 3.3 Environnement air-gapped

- **Aucun accès Internet** sur les serveurs de production.
- **Installation offline obligatoire** : tous les packages (Cassandra, JDK, dépendances) doivent être pré-téléchargés et transférés via un média sécurisé ou un dépôt miroir interne.
- **Dépôt YUM local** : création d'un dépôt RPM miroir interne pour RHEL 9 et les packages Cassandra (tarball ou RPM).
- **Gestion des dépendances Java** : Cassandra 5.0 requiert Java 17 (supporté sur RHEL 9). Le JDK doit être provisionné offline.
- **Mises à jour et patches** : processus de mise à jour via dépôt miroir avec validation préalable en environnement de pré-production.
- **Transfert de certificats PKI** : les certificats TLS doivent être générés et distribués via un processus sécurisé hors-ligne.
- **NTP/Chrony** : synchronisation temporelle critique pour Cassandra — doit être assurée via serveur NTP interne (pas de pool public).

## 4. Contexte réglementaire

### 4.1 IEC 62443 — Cybersécurité des systèmes industriels

La norme IEC 62443 définit les exigences de sécurité pour les systèmes d'automatisation et de contrôle industriels (IACS). Les implications pour le déploiement Cassandra :

- **Zones et conduits** (IEC 62443-3-2) : le cluster Cassandra doit être positionné dans une zone de sécurité définie, avec des conduits contrôlés vers les systèmes SCADA/IoT.
- **Niveaux de sécurité (SL)** : selon le niveau cible (SL1 à SL4), les exigences de chiffrement, d'authentification et d'audit varient. Un environnement industriel typique vise SL2 ou SL3.
- **Durcissement système** : RHEL 9 doit être durci conformément aux profils CIS Benchmark ou STIG (Security Technical Implementation Guide) de DISA.
- **Gestion des comptes** : politique de mots de passe robustes, rotation des credentials, principe du moindre privilège.

### 4.2 RGPD — Règlement Général sur la Protection des Données

- **Données personnelles** : si des données à caractère personnel sont stockées dans Cassandra (ex. identifiants opérateurs, logs d'accès), le RGPD s'applique.
- **Droit à l'effacement** : Cassandra utilise des tombstones pour les suppressions. La purge effective (compaction + gc_grace_seconds) doit être documentée pour démontrer la conformité.
- **Chiffrement au repos** : considérer le chiffrement des volumes de stockage (LUKS sur RHEL 9) en complément du chiffrement en transit.
- **Journalisation des accès** : l'audit logging Cassandra contribue à la traçabilité exigée par le RGPD.

### 4.3 Autres considérations réglementaires

- **LPM (Loi de Programmation Militaire)** : si le client est un OIV (Opérateur d'Importance Vitale), des contraintes supplémentaires ANSSI s'appliquent.
- **NIS2** : directive européenne sur la sécurité des réseaux et de l'information, applicable aux entités essentielles et importantes du secteur industriel.
- **Politique de rétention** : définir les durées de conservation des données time-series en accord avec les exigences métier et réglementaires (TTL Cassandra).

## 5. Recherche technique

### 5.1 Best practices Apache Cassandra (production)

Source : documentation officielle Cassandra 5.0

| Aspect | Recommandation |
|---|---|
| **Stratégie de réplication** | `NetworkTopologyStrategy` obligatoire en production, RF ≥ 3 par datacenter |
| **Tokens (vnodes)** | 4 à 8 tokens par nœud selon taille cluster. 16 pour clusters très élastiques (< 50 nœuds) |
| **Compression** | LZ4Compressor par défaut, `chunk_length_in_kb` ajusté selon taille des enregistrements |
| **Read ahead** | 4 KB pour SSD, 64 KB pour disques rotatifs |
| **Compaction** | Choisir la stratégie selon le workload (STCS, LCS, TWCS pour time-series) |
| **Chiffrement** | Configurer TLS inter-nœud et client-nœud dès l'installation initiale |
| **Snitch** | `GossipingPropertyFileSnitch` pour on-premise |
| **system_auth** | RF ≥ 3 dès l'activation de l'authentification |

### 5.2 Contraintes RHEL 9

- **SELinux** : activé par défaut en mode enforcing sur RHEL 9. Nécessite des règles SELinux personnalisées ou un profil pour Cassandra (ports, répertoires de données).
- **Firewalld** : configuration des règles pour les ports Cassandra :
  - `7000` : communication inter-nœuds (ou `7001` avec SSL)
  - `9042` : port CQL natif client
  - `7199` : JMX
- **Systemd** : création d'un unit file systemd pour Cassandra (service `cassandra.service`).
- **Limites système** : configuration de `nofile`, `nproc`, `memlock` via `/etc/security/limits.d/` pour l'utilisateur cassandra.
- **Huge pages transparentes** : désactiver THP (`transparent_hugepage=never`) — impact négatif prouvé sur les performances Cassandra.
- **Swap** : désactiver ou réduire `vm.swappiness=1`.
- **Java 17** : disponible nativement sur RHEL 9 via les packages OpenJDK. Cassandra 5.0 supporte Java 17.
- **Chrony** : service de synchronisation NTP par défaut sur RHEL 9. Configurer vers un serveur NTP interne.

### 5.3 Patterns de déploiement air-gapped

| Pattern | Description | Recommandation |
|---|---|---|
| **Dépôt miroir RPM** | Créer un miroir local des dépôts RHEL 9 et Cassandra | Recommandé — méthode la plus maintenable |
| **Installation tarball** | Télécharger le tarball Cassandra + JDK, transférer via média sécurisé | Alternative si pas de dépôt miroir |
| **Conteneurs offline** | Images Docker/Podman pré-construites, chargées via `podman load` | Possible mais ajoute de la complexité pour un SGBD |
| **Ansible offline** | Playbooks Ansible avec tous les artefacts embarqués | Recommandé pour l'automatisation du déploiement |
| **Satellite/Spacewalk** | Red Hat Satellite pour la gestion centralisée des packages en air-gapped | Recommandé si déjà en place chez le client |

**Processus type d'installation air-gapped :**

1. Sur une machine avec accès Internet (bastion de build) :
   - Télécharger les RPM RHEL 9 nécessaires (`java-17-openjdk`, dépendances système)
   - Télécharger le tarball Apache Cassandra 5.0.x ou les RPM depuis le dépôt officiel
   - Télécharger les certificats racine nécessaires
   - Construire le dépôt local avec `createrepo`
2. Transférer le dépôt sur un serveur miroir interne (via média chiffré)
3. Configurer les fichiers `.repo` sur chaque nœud RHEL 9 pour pointer vers le miroir interne
4. Installer via `dnf install` ou déployer le tarball manuellement
5. Distribuer les certificats TLS et keystores via un processus sécurisé

## 6. Synthèse et alertes

### Synthèse

Le déploiement d'Apache Cassandra 5.0 sur RHEL 9 dans un contexte industriel air-gapped est techniquement viable et bien documenté. Cassandra est particulièrement adapté aux cas d'usage industriels (IoT, time-series, haute volumétrie) grâce à son architecture distribuée sans SPOF et ses performances en écriture. Les trois contraintes principales (haute disponibilité, sécurité renforcée, air-gapped) sont toutes adressables avec les fonctionnalités natives de Cassandra et les outils RHEL 9, mais nécessitent une planification rigoureuse en amont.

### Alertes

> **[ALERTE-01] Chiffrement dès le jour 1**
> La documentation officielle Cassandra insiste sur la nécessité de configurer le chiffrement TLS (inter-nœud et client-nœud) **dès l'installation initiale**. Le reconfigurer après mise en production est risqué et peut entraîner des interruptions de service ou des pertes de données.

> **[ALERTE-02] Configuration des racks immutable**
> La configuration des racks (snitch) doit être définie avant le premier démarrage du cluster. Toute migration de rack après provisionnement est un processus non supporté qui peut entraîner des pertes de données.

> **[ALERTE-03] SELinux sur RHEL 9**
> RHEL 9 active SELinux en mode enforcing par défaut. Sans profil SELinux adapté à Cassandra, le service peut échouer au démarrage. Il est impératif de préparer et tester les règles SELinux avant le déploiement.

> **[ALERTE-04] Synchronisation temporelle critique**
> Cassandra dépend fortement de la synchronisation horaire entre les nœuds (timestamps des mutations). En environnement air-gapped, un serveur NTP interne fiable est un prérequis absolu.

> **[ALERTE-05] Processus de mise à jour en air-gapped**
> L'absence d'accès Internet rend les mises à jour de sécurité et les patches critiques plus lents à déployer. Un processus de veille et de transfert sécurisé des correctifs doit être formalisé.

> **[ALERTE-06] Compaction time-series**
> Pour les données time-series industrielles, la stratégie de compaction `TimeWindowCompactionStrategy` (TWCS) est recommandée. Un mauvais choix de stratégie peut entraîner une dégradation progressive des performances et une explosion de l'espace disque.

> **[ALERTE-07] Capacité de stockage et rétention**
> Les données IoT/SCADA à haute fréquence d'acquisition peuvent générer des volumes très importants. La politique de TTL et la capacité disque doivent être dimensionnées dès la phase d'architecture.
