---
title: "Analyse de contexte métier — Installation Cassandra sur Red Hat"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-business-context"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Analyse de contexte métier — Installation Apache Cassandra 5.0 sur RHEL 9

## 1. Résumé exécutif

Cette analyse couvre le contexte métier de la mission d'installation d'Apache Cassandra 5.0 sur un cluster de 5+ nœuds Red Hat Enterprise Linux 9 en infrastructure on-premise. Il s'agit d'un nouveau projet (pas de migration depuis un existant).

**Constat principal** : les objectifs métier, la valeur attendue, les utilisateurs cibles et la politique de sécurité/conformité restent inconnus. Ces informations sont indispensables pour qualifier la criticité du cluster, dimensionner l'infrastructure et définir les exigences non fonctionnelles. Sans elles, les décisions d'architecture ne peuvent être reliées à une valeur métier mesurable.

Le cadrage technique est suffisant pour démarrer l'étude d'architecture (OS, version Cassandra, topologie, HA confirmés), mais le cadrage métier reste incomplet.

**Statut** : `partiel` — les informations bloquantes Q-005, Q-006, Q-010, Q-011 et Q-012 empêchent de compléter l'analyse métier.

---

## 2. Faits sourcés

| ID | Fait | Source |
|----|------|--------|
| F-001 | Apache Cassandra 5.0 supporte Java 11 et Java 17 (build Java 11, run Java 11 ou 17). Les binaires officiels sont construits avec Java 11. | [Doc officielle Cassandra 5.0 — Support for Java](https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html) |
| F-002 | Cassandra 5.0 peut être installé sur RHEL via le dépôt YUM officiel Apache (distribution `50x`), en tant que package RPM avec création automatique de l'utilisateur OS `cassandra`. | [Doc officielle Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| F-003 | RHEL est explicitement listé comme distribution Linux supportée pour Apache Cassandra. | [Doc officielle Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| F-004 | Cassandra 5.0 introduit : Storage Attached Indexes (SAI), Trie memtables, Trie SSTables, type de données vectoriel, recherche vectorielle, Unified Compaction Strategy (UCS), Dynamic Data Masking, autorisation CIDR, fournisseur cryptographique pluggable. | [Doc officielle Cassandra 5.0 — New Features](https://cassandra.apache.org/doc/5.0/cassandra/new/index.html) |
| F-005 | Les recommandations de production Cassandra préconisent : NetworkTopologyStrategy pour les keyspaces de production, GossipingPropertyFileSnitch pour les déploiements on-premise, configuration des racks dès le déploiement initial (changement ultérieur non supporté), chiffrement inter-nœuds et client-serveur dès l'installation initiale. | [Doc officielle Cassandra 5.0 — Production recommendations](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-006 | Pour RHEL, OpenJDK 11 s'installe via `yum install java-11-openjdk` et OpenJDK 17 via `yum install java-17-openjdk`. | [Doc officielle Cassandra 5.0 — Support for Java](https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html) |
| F-007 | La version 5.0.8 est la dernière release stable de la branche 5.0 au 11/06/2026. | [Doc officielle Cassandra — sélecteur de version](https://cassandra.apache.org/doc/5.0/cassandra/new/index.html) |
| F-008 | Cassandra recommande un read-ahead de 4 KB pour les SSD et 64 KB pour les disques rotatifs en production. | [Doc officielle Cassandra 5.0 — Production recommendations](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-009 | Le projet est un nouveau déploiement (nouveau projet), sans migration de données depuis un système existant. | mission.md |
| F-010 | Le cluster comprendra au minimum 5 nœuds de production. | mission.md — H-004 confirmé |
| F-011 | L'infrastructure est on-premise. | mission.md — C-003 confirmé |
| F-012 | La haute disponibilité est obligatoire. | mission.md — C-004 confirmé |
| F-013 | Le livrable demandé est un DAT complet (HLD + LLD + ADR). | mission.md |
| F-014 | CQL (Cassandra Query Language) est le protocole natif d'accès pour les applications clientes. | [Doc officielle Cassandra 5.0](https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/index.html) |
| F-015 | Cassandra 5.0 supporte le chiffrement TLS inter-nœuds et client-nœud, l'authentification native et le RBAC (Role-Based Access Control). | [Doc officielle Cassandra 5.0 — Security](https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html) |

---

## 3. Objectifs métier

### 3.1 Problème à résoudre

Fournir une architecture validée pour le déploiement d'un cluster Apache Cassandra 5.0 de production sur infrastructure Red Hat Enterprise Linux 9 on-premise, couvrant installation, configuration, sécurité, haute disponibilité et exploitation.

### 3.2 Objectifs mesurables

| ID | Objectif | Métrique | Cible | Statut |
|----|----------|----------|-------|--------|
| OBJ-001 | Cluster opérationnel | Nœuds en état UN (Up/Normal) | 5+ nœuds | Confirmé |
| OBJ-002 | Haute disponibilité | Tolérance à la perte de nœuds | ≥ 1 nœud sans perte de données | Confirmé (C-004) |
| OBJ-003 | Performance | SLO (latence, débit) | INCONNU — à confirmer (Q-006) | **OUVERT** |
| OBJ-004 | Sécurité | Conformité politique sécurité | INCONNU — à confirmer (Q-012) | **OUVERT** |
| OBJ-005 | Valeur métier | Indicateurs de résultat business | INCONNU — à confirmer (Q-011) | **OUVERT** |
| OBJ-006 | Capacité de stockage | Volume de données géré | INCONNU — à confirmer (Q-006) | **OUVERT** |

### 3.3 Critères de succès confirmés

- Cluster Cassandra 5.0 installé et opérationnel sur RHEL 9
- Haute disponibilité assurée (tolérance à la perte d'au moins 1 nœud)
- Sécurité : authentification, chiffrement TLS inter-nœuds et client-nœud, durcissement OS
- Exploitabilité : monitoring, sauvegarde/restauration, runbooks

### 3.4 Critères de succès non confirmés

- Valeur métier attendue — INCONNU — à confirmer (Q-011)
- SLO de performance — INCONNU — à confirmer (Q-006)
- Conformité sécurité — INCONNU — à confirmer (Q-012)

---

## 4. Parties prenantes

| Rôle | Identité | Responsabilité | Pouvoir de décision | Statut |
|------|----------|----------------|---------------------|--------|
| Sponsor / Commanditaire | INCONNU — à confirmer (Q-011) | Validation de la valeur métier, budget, priorités | Décisionnaire | **OUVERT** |
| Architecte SI | À définir | Conception de l'architecture cible | Recommandation | En cours |
| Équipe DBA / Exploitation | INCONNU — à confirmer (Q-010) | Exploitation quotidienne du cluster, monitoring, sauvegarde | Opérationnel | **OUVERT** |
| Équipe infrastructure | INCONNU — à confirmer (Q-010) | Provisionnement serveurs, réseau, stockage | Opérationnel | **OUVERT** |
| Équipes applicatives clientes | INCONNU — à confirmer (Q-005) | Développement et intégration des applications consommatrices | Consultatif | **OUVERT** |
| RSSI / Sécurité | INCONNU — à confirmer (Q-012) | Validation de la politique de sécurité et conformité | Décisionnaire (sécurité) | **OUVERT** |

### 4.1 Conflits d'intérêt potentiels

Sans connaissance des parties prenantes, les conflits suivants sont anticipés à titre de vigilance :

- **Performance vs. Coût** : le dimensionnement matériel (SSD, RAM, CPU) impacte directement les performances mais aussi le budget d'investissement on-premise.
- **Sécurité vs. Performance** : le chiffrement TLS inter-nœuds ajoute une surcharge CPU ; le niveau de chiffrement dépend de la politique de sécurité (Q-012).
- **Simplicité vs. Résilience** : un facteur de réplication élevé (RF=3) améliore la résilience mais consomme plus de stockage et de bande passante réseau.

---

## 5. Capacités métier et processus impactés

### 5.1 Capacité métier principale

**Stockage distribué NoSQL haute disponibilité** : fournir aux applications un service de persistance de données en colonnes larges, distribué sur plusieurs nœuds, tolérant aux pannes et scalable horizontalement.

### 5.2 Processus et parcours impactés

| Processus / Parcours | Impact | Détails |
|-----------------------|--------|---------|
| Accès données applicatives | Direct | Les applications clientes (Q-005) accéderont au cluster via CQL sur le port 9042 |
| Exploitation et monitoring | Direct | L'équipe d'exploitation (Q-010) devra opérer le cluster : monitoring JMX/Prometheus, sauvegarde, compaction, repair |
| Provisionnement infrastructure | Direct | L'équipe infrastructure doit provisionner 5+ serveurs RHEL 9 avec stockage dédié |
| Gestion des capacités | Direct | Planification de la croissance des données et ajout de nœuds (Q-006) |
| Sécurité et conformité | Direct | Application de la politique de sécurité (Q-012) : authentification, chiffrement, durcissement |
| Modèle de données métier | Indirect | Le modèle de données Cassandra dépend des cas d'usage applicatifs (Q-005) |

### 5.3 Dépendances SI identifiées

| Dépendance | Nature | Statut |
|------------|--------|--------|
| Applications clientes Cassandra | Intégration via CQL | INCONNU — à confirmer (Q-005) |
| Infrastructure réseau on-premise | Connectivité inter-nœuds et client-nœud | INCONNU — à confirmer |
| Système de monitoring existant | Intégration métriques JMX/Prometheus | INCONNU — à confirmer |
| Système de sauvegarde existant | Stockage des snapshots Cassandra | INCONNU — à confirmer |
| Service DNS / résolution de noms | Résolution des nœuds du cluster | INCONNU — à confirmer |
| Service NTP | Synchronisation horaire (critique pour Cassandra) | INCONNU — à confirmer |

---

## 6. Contraintes organisationnelles

### 6.1 Contraintes confirmées

| ID | Contrainte | Type | Impact architectural | Bloquant |
|----|-----------|------|---------------------|----------|
| C-001 | RHEL 9 imposé | Technique | Impose YUM/RPM, SELinux, firewalld, systemd | Oui |
| C-002 | Apache Cassandra 5.0 imposé | Technique | Impose Java 11 ou 17, features 5.0 disponibles | Oui |
| C-003 | Infrastructure on-premise | Infrastructure | Pas de cloud, dimensionnement matériel à charge du client | Oui |
| C-004 | Haute disponibilité obligatoire | Non fonctionnelle | RF ≥ 3, topologie multi-rack recommandée, GossipingPropertyFileSnitch | Oui |

### 6.2 Contraintes non confirmées

| ID | Contrainte | Impact | Statut |
|----|-----------|--------|--------|
| C-005 | Politique de sécurité et conformité | Niveau de chiffrement, authentification, audit, conformité réglementaire | INCONNU — à confirmer (Q-012) |

### 6.3 Calendrier

INCONNU — aucune date de livraison, jalons ou planning n'ont été communiqués.

### 6.4 Budget

INCONNU — le budget d'investissement matériel (serveurs, stockage, réseau) et le budget de fonctionnement (licences RHEL, support, personnel) n'ont pas été communiqués.

### 6.5 Compétences

INCONNU — le niveau de compétence des équipes sur Cassandra, RHEL 9 et les bases de données distribuées NoSQL n'a pas été communiqué (Q-010).

### 6.6 Gouvernance

INCONNU — le modèle de gouvernance du projet (comités, circuits de validation, RACI) n'a pas été communiqué.

---

## 7. Recherche technique — Cassandra 5.0 sur RHEL 9

> **Note** : cette section documente les faits techniques vérifiés auprès de la documentation officielle Apache Cassandra. Elle sert de base factuelle aux agents architectes. Aucune recommandation technologique n'est formulée ici.

### 7.1 Compatibilité Cassandra 5.0 / RHEL 9

| Élément | Détail | Source |
|---------|--------|--------|
| OS supporté | RHEL explicitement listé comme distribution supportée | [Doc Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| Méthode d'installation | Package RPM via dépôt YUM Apache (distribution `50x`) | [Doc Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| Java requis | Java 11 (recommandé, builds officiels) ou Java 17 (supporté en run) | [Doc Cassandra 5.0 — Java](https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html) |
| Java sur RHEL 9 | `java-11-openjdk` et `java-17-openjdk` disponibles via `yum` | [Doc Cassandra 5.0 — Java](https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html) |
| Python requis | Python 3.8-3.11 pour cqlsh | [Doc Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| Dernière release stable 5.0.x | 5.0.8 | [Sélecteur de version doc Cassandra](https://cassandra.apache.org/doc/5.0/cassandra/new/index.html) |

### 7.2 Nouvelles fonctionnalités Cassandra 5.0

| Fonctionnalité | Référence | Pertinence mission |
|---------------|-----------|-------------------|
| Storage Attached Indexes (SAI) | CEP-7 | Indexation secondaire performante sans SASI |
| Trie memtables | CEP-19 | Amélioration des performances mémoire |
| Trie SSTables | CEP-25 | Optimisation du format de stockage sur disque |
| Unified Compaction Strategy (UCS) | CEP-26 | Stratégie de compaction unifiée et configurable |
| Dynamic Data Masking (DDM) | CEP-20 | Masquage dynamique des données sensibles (pertinent pour Q-012) |
| Autorisation CIDR | CEP-33 | Filtrage réseau au niveau autorisation Cassandra |
| Fournisseur cryptographique pluggable | CASSANDRA-18624 | Flexibilité du chiffrement (pertinent pour Q-012) |
| Type de données vectoriel + recherche | CEP-30 | Recherche vectorielle intégrée |
| Support Java 17 | CASSANDRA-16895 | Compatibilité JVM moderne |

### 7.3 Recommandations de production (documentation officielle)

| Domaine | Recommandation officielle |
|---------|--------------------------|
| Stratégie de réplication | NetworkTopologyStrategy obligatoire en production |
| Snitch | GossipingPropertyFileSnitch pour on-premise |
| Racks | Configurer dès le déploiement initial (changement non supporté après) |
| Chiffrement | Activer TLS inter-nœuds et client-serveur dès l'installation initiale |
| vnodes | Équilibre entre élasticité et disponibilité ; `num_tokens` recommandé 4-16 selon taille cluster |
| Read-ahead | 4 KB pour SSD, 64 KB pour disques rotatifs |
| Compaction | Choisir la stratégie selon le workload (UCS disponible en 5.0) |

---

## 8. Hypothèses

| ID | Hypothèse | Fondement | Impact si fausse | Propriétaire | Date de vérification |
|----|-----------|-----------|-----------------|-------------|---------------------|
| H-001 | RHEL 9 | Confirmé par le demandeur | N/A — confirmé | Demandeur | Confirmé |
| H-002 | Cassandra 5.0 | Confirmé par le demandeur | N/A — confirmé | Demandeur | Confirmé |
| H-003 | Infrastructure on-premise | Confirmé par le demandeur | N/A — confirmé | Demandeur | Confirmé |
| H-004 | Cluster 5+ nœuds | Confirmé par le demandeur | N/A — confirmé | Demandeur | Confirmé |
| H-005 | JVM OpenJDK 17 utilisée pour le runtime | Prérequis recommandé Cassandra 5.0 (Java 11 ou 17 supporté) | Si Java 11 : fonctionne mais ne bénéficie pas des optimisations JDK 17 | Équipe infrastructure | À confirmer |
| H-006 | Serveurs équipés de disques SSD dédiés pour les données Cassandra | Recommandation standard de performance Cassandra | Si HDD : performances dégradées, read-ahead à ajuster (64 KB vs 4 KB), latence accrue | Équipe infrastructure | À confirmer |
| H-007 | Le cluster sera déployé dans un seul datacenter logique | Pas de demande de DR multi-site | Si multi-DC requis : architecture, réplication et réseau à revoir significativement | Demandeur | À confirmer |
| H-008 | Les équipes d'exploitation disposeront de compétences Cassandra ou seront formées | Nouveau projet impliquant une technologie spécialisée | Si pas de compétences : risque d'exploitation dégradée, incidents non résolus | Équipe exploitation (Q-010) | À confirmer |

---

## 9. Informations manquantes

| ID | Question | Impact | Criticité | Bloquant pour contexte métier | Responsable | Échéance |
|----|----------|--------|-----------|-------------------------------|------------|----------|
| Q-005 | Quelles applications existantes ou futures se connecteront à Cassandra ? | Intégration, modèle de données, dimensionnement des connexions, drivers CQL | Élevée | Oui — impossible de qualifier les parcours applicatifs et les exigences d'intégration | Demandeur / Équipes applicatives | À définir |
| Q-006 | Quels sont les volumes de données attendus (initiales et croissance) et les SLO (latence, débit, disponibilité) ? | Dimensionnement matériel, facteur de réplication, stratégie de compaction, nombre de nœuds | Élevée | Oui — impossible de dimensionner le cluster et de fixer les exigences de performance | Demandeur / Architecte données | À définir |
| Q-010 | Qui sont les utilisateurs/équipes cibles du cluster (DBA, développeurs, exploitants) ? | Exploitation, RBAC, formation, runbooks, organisation du support | Moyenne | Oui — impossible d'identifier les parties prenantes opérationnelles | Demandeur | À définir |
| Q-011 | Quels sont les objectifs mesurables et la valeur attendue du projet ? | Cadrage métier, priorisation des choix d'architecture, justification de l'investissement | Moyenne | Oui — impossible de relier les décisions d'architecture à une valeur métier | Sponsor / Demandeur | À définir |
| Q-012 | Existe-t-il une politique de sécurité ou de conformité à respecter (RGPD, PCI-DSS, HDS, interne) ? | Chiffrement, authentification, audit logging, masquage de données, durcissement OS, conformité | Élevée | Oui — impossible de qualifier les exigences de sécurité et conformité | RSSI / Demandeur | À définir |
| Q-013 | Quel est le budget d'investissement et de fonctionnement prévu ? | Dimensionnement matériel, nombre de nœuds, support RHEL, formation | Moyenne | Non — l'architecture peut être proposée mais le dimensionnement final dépend du budget | Sponsor | À définir |
| Q-014 | Quel est le calendrier cible (date de mise en production, jalons intermédiaires) ? | Planning, priorisation des livrables, séquencement des phases | Moyenne | Non — n'empêche pas de produire l'architecture mais impacte la faisabilité | Chef de projet / Sponsor | À définir |
| Q-015 | L'infrastructure réseau on-premise est-elle déjà provisionnée (VLAN, firewall, bande passante inter-nœuds) ? | Architecture réseau, latence inter-nœuds, segmentation sécurité | Moyenne | Non — l'architecture peut proposer des recommandations réseau | Équipe infrastructure | À définir |
| Q-016 | Un système de monitoring existe-t-il (Prometheus, Grafana, Nagios, Zabbix) ? | Choix de l'intégration monitoring JMX/Prometheus | Faible | Non — l'architecture peut proposer plusieurs options | Équipe exploitation | À définir |
| Q-017 | Un système de sauvegarde centralisé existe-t-il ? | Stratégie de backup des snapshots Cassandra | Faible | Non — l'architecture peut proposer une stratégie autonome | Équipe exploitation | À définir |

---

## 10. Risques métier

| ID | Risque | Probabilité | Impact | Criticité | Mitigation proposée |
|----|--------|-------------|--------|-----------|-------------------|
| RM-001 | Absence de sponsor identifié — les décisions d'architecture ne sont pas reliées à une valeur métier | Élevée | Moyen | Élevée | Identifier le sponsor et les objectifs métier avant G2 (décision) |
| RM-002 | Absence de SLO — le dimensionnement du cluster risque d'être inadapté (sur- ou sous-dimensionné) | Élevée | Élevé | Élevée | Définir les SLO minimaux (latence P99, débit, volume) avant dimensionnement |
| RM-003 | Compétences Cassandra insuffisantes dans l'équipe d'exploitation | Moyenne | Élevé | Élevée | Prévoir un plan de formation et des runbooks détaillés dans le LLD |
| RM-004 | Politique de sécurité non connue — risque de non-conformité découverte tardivement | Moyenne | Élevé | Élevée | Obtenir la politique de sécurité avant la conception des mécanismes de chiffrement et d'authentification |
| RM-005 | Applications clientes non identifiées — risque de modèle de données inadapté et de problèmes d'intégration | Élevée | Moyen | Élevée | Identifier les applications clientes et leurs patterns d'accès avant le LLD |

---

## 11. Recommandations aux architectes

> **Rappel** : ces recommandations sont métier et organisationnelles. Aucune recommandation technologique n'est formulée ici.

1. **Obtenir les informations bloquantes Q-005, Q-006, Q-011 et Q-012 avant toute décision d'architecture G2.** Sans ces informations, les matrices de décision ne peuvent pas être pondérées sur les axes performance, sécurité et valeur métier.

2. **Identifier les parties prenantes opérationnelles (Q-010)** pour s'assurer que l'architecture est exploitable par les équipes en place et que les runbooks répondent à leur niveau de compétence.

3. **Anticiper le besoin de formation** : Apache Cassandra est une base de données distribuée spécialisée qui requiert des compétences spécifiques en exploitation (repair, compaction, monitoring, topologie).

4. **Documenter les critères métier** qui devront alimenter les matrices de décision des agents architectes : criticité du service, fenêtres de maintenance, RTO/RPO, volume de données, patterns de lecture/écriture.

5. **Séparer les contraintes réelles des préférences** : les contraintes C-001 à C-004 sont confirmées et bloquantes. Toute autre exigence non confirmée doit rester sous `Q-xxx` jusqu'à confirmation.

---

## 12. Points ouverts

| ID | Point | Impact | Priorité |
|----|-------|--------|----------|
| PO-001 | Sponsor et objectifs métier non identifiés | Les décisions ne sont pas reliées à une valeur business | Haute |
| PO-002 | SLO et volumes de données non définis | Dimensionnement et choix d'architecture non validables | Haute |
| PO-003 | Applications clientes non identifiées | Intégration et modèle de données non qualifiables | Haute |
| PO-004 | Politique de sécurité non communiquée | Exigences de conformité inconnues | Haute |
| PO-005 | Équipes d'exploitation non identifiées | Exploitabilité et formation non planifiables | Moyenne |
| PO-006 | Budget et calendrier non communiqués | Faisabilité et priorisation non évaluables | Moyenne |
| PO-007 | Infrastructure réseau existante non décrite | Architecture réseau à confirmer | Moyenne |

---

## 13. Niveau de confiance

**Confiance : faible**

Justification :
- Les faits techniques (compatibilité Cassandra 5.0 / RHEL 9, prérequis, features) sont vérifiés et sourcés — confiance élevée sur ce volet.
- Le contexte métier (objectifs, valeur, parties prenantes, SLO, sécurité) reste largement inconnu — confiance faible sur ce volet.
- L'absence de sponsor, d'objectifs mesurables et de SLO empêche de relier l'architecture à une valeur métier, ce qui est l'objectif principal de cette analyse.

---

## 14. Protocole de retour

```yaml
status: partiel
deliverable: "missions/mission-cassandra-redhat-2026-06-11/analyses/contexte-metier.md"
summary: >
  Analyse de contexte métier pour l'installation d'Apache Cassandra 5.0 sur cluster 5+ nœuds
  RHEL 9 on-premise. Le cadrage technique est confirmé (OS, version, topologie, HA). Le contexte
  métier reste incomplet : sponsor, objectifs mesurables, valeur attendue, SLO, applications
  clientes, équipes d'exploitation et politique de sécurité sont inconnus. 15 faits sourcés
  documentés, 8 hypothèses tracées, 13 informations manquantes dont 5 bloquantes, 5 risques
  métier identifiés.
facts:
  - id: F-001
    statement: "Cassandra 5.0 supporte Java 11 et Java 17 en runtime."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html"
  - id: F-002
    statement: "Cassandra 5.0 installable sur RHEL via dépôt YUM Apache (distribution 50x)."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html"
  - id: F-003
    statement: "RHEL est explicitement listé comme distribution supportée."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html"
  - id: F-004
    statement: "Cassandra 5.0 introduit SAI, Trie memtables/SSTables, UCS, DDM, CIDR authorizer, crypto pluggable, vecteurs."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/new/index.html"
  - id: F-005
    statement: "Production recommande NetworkTopologyStrategy, GossipingPropertyFileSnitch, racks et chiffrement dès l'installation."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: F-009
    statement: "Nouveau projet, pas de migration de données."
    source: "mission.md"
  - id: F-010
    statement: "Cluster minimum 5 nœuds de production."
    source: "mission.md — H-004 confirmé"
  - id: F-011
    statement: "Infrastructure on-premise."
    source: "mission.md — C-003 confirmé"
  - id: F-012
    statement: "Haute disponibilité obligatoire."
    source: "mission.md — C-004 confirmé"
  - id: F-013
    statement: "Livrable demandé : DAT complet (HLD + LLD + ADR)."
    source: "mission.md"
assumptions:
  - id: H-005
    statement: "JVM OpenJDK 17 sera utilisée pour le runtime Cassandra."
    impact_if_false: "Fonctionne avec Java 11 mais ne bénéficie pas des optimisations JDK 17."
  - id: H-006
    statement: "Serveurs équipés de disques SSD dédiés pour les données Cassandra."
    impact_if_false: "Performances dégradées, read-ahead à ajuster, latence accrue."
  - id: H-007
    statement: "Cluster déployé dans un seul datacenter logique."
    impact_if_false: "Architecture multi-DC à concevoir, réplication et réseau à revoir."
  - id: H-008
    statement: "Équipes d'exploitation compétentes ou formées sur Cassandra."
    impact_if_false: "Risque d'exploitation dégradée, incidents non résolus."
recommendations:
  - "Obtenir les informations Q-005, Q-006, Q-011 et Q-012 avant toute décision d'architecture G2."
  - "Identifier les parties prenantes opérationnelles (Q-010) pour valider l'exploitabilité."
  - "Anticiper un plan de formation Cassandra pour les équipes d'exploitation."
  - "Documenter les critères métier pour alimenter les matrices de décision."
  - "Séparer contraintes confirmées et préférences non confirmées."
validation:
  gates_checked: [G0]
  verdict: non-conforme
  blockers:
    - "Q-005 : Applications clientes non identifiées — bloquant pour intégration"
    - "Q-006 : SLO et volumes de données non définis — bloquant pour dimensionnement"
    - "Q-010 : Équipes cibles non identifiées — bloquant pour exploitation"
    - "Q-011 : Objectifs mesurables et valeur attendue non définis — bloquant pour cadrage métier"
    - "Q-012 : Politique de sécurité/conformité non communiquée — bloquant pour sécurité"
evidence:
  - type: documentation_officielle
    description: "Documentation Apache Cassandra 5.0 consultée le 11/06/2026"
    urls:
      - "https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/new/index.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html"
  - type: mission
    description: "Fichier mission.md avec hypothèses et contraintes confirmées"
    path: "missions/mission-cassandra-redhat-2026-06-11/mission.md"
missing_information:
  - id: Q-005
    question: "Quelles applications se connecteront à Cassandra ?"
    impact: "Intégration, modèle de données, dimensionnement connexions"
    blocking: true
  - id: Q-006
    question: "Volumes de données attendus et SLO ?"
    impact: "Dimensionnement cluster, exigences performance"
    blocking: true
  - id: Q-010
    question: "Utilisateurs/équipes cibles du cluster ?"
    impact: "Exploitation, RBAC, formation"
    blocking: true
  - id: Q-011
    question: "Objectifs mesurables et valeur attendue ?"
    impact: "Cadrage métier, justification investissement"
    blocking: true
  - id: Q-012
    question: "Politique de sécurité ou de conformité ?"
    impact: "Chiffrement, authentification, audit, conformité"
    blocking: true
  - id: Q-013
    question: "Budget d'investissement et de fonctionnement ?"
    impact: "Dimensionnement, licences RHEL, formation"
    blocking: false
  - id: Q-014
    question: "Calendrier cible ?"
    impact: "Planning, faisabilité"
    blocking: false
  - id: Q-015
    question: "Infrastructure réseau existante ?"
    impact: "Architecture réseau"
    blocking: false
  - id: Q-016
    question: "Système de monitoring existant ?"
    impact: "Intégration monitoring"
    blocking: false
  - id: Q-017
    question: "Système de sauvegarde existant ?"
    impact: "Stratégie de backup"
    blocking: false
open_points:
  - "PO-001 : Sponsor et objectifs métier non identifiés"
  - "PO-002 : SLO et volumes de données non définis"
  - "PO-003 : Applications clientes non identifiées"
  - "PO-004 : Politique de sécurité non communiquée"
  - "PO-005 : Équipes d'exploitation non identifiées"
  - "PO-006 : Budget et calendrier non communiqués"
  - "PO-007 : Infrastructure réseau existante non décrite"
confidence: faible
alerts:
  - "5 informations bloquantes ouvertes (Q-005, Q-006, Q-010, Q-011, Q-012) — le contexte métier ne peut être complété."
  - "Aucun sponsor identifié — les décisions d'architecture ne peuvent être reliées à une valeur business."
  - "Absence de SLO — le dimensionnement du cluster ne sera pas validable sans ces données."
  - "Politique de sécurité inconnue — les choix de chiffrement et d'authentification dépendent de cette information."
  - "Risque de compétences insuffisantes sur Cassandra dans les équipes d'exploitation (H-008)."
```
