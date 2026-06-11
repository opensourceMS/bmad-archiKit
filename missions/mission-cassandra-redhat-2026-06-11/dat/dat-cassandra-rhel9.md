---
title: "DAT — Installation Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-dat-writer"
version: "0.1"
auteur: "samourai-dat-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
classification: "interne"
---

> **BROUILLON NON VALIDE — Verdict G4 : REFUSE**
>
> Ce document est un brouillon assemble a partir des livrables des agents architectes. Il ne constitue pas une architecture validee. Le verdict G4 rendu par `samourai-reviewer` est **REFUSE** en raison de 12 risques de criticite Elevee ou Critique au statut `ouvert` ou `en cours`. Les bloqueurs sont majoritairement organisationnels et reglementaires, pas techniques.
>
> **Consequences :**
> - Tous les livrables restent en `status: draft`
> - Les 23 ADR restent en `decision_status: propose`
> - Aucune decision n'est formellement acceptee
> - Ce document ne peut pas etre presente comme une architecture validee

---

# Dossier d'Architecture Technique — Installation Apache Cassandra 5.0 sur RHEL 9

## Table des matieres

1. [Introduction](#1-introduction)
2. [Contexte et objectifs](#2-contexte-et-objectifs)
3. [Perimetre](#3-perimetre)
4. [Hypotheses, contraintes et informations manquantes](#4-hypotheses-contraintes-et-informations-manquantes)
5. [Architecture solution (HLD)](#5-architecture-solution-hld)
6. [Architecture donnees](#6-architecture-donnees)
7. [Architecture securite](#7-architecture-securite)
8. [Architecture infrastructure](#8-architecture-infrastructure)
9. [Exploitation](#9-exploitation)
10. [Conformite reglementaire](#10-conformite-reglementaire)
11. [Diagrammes](#11-diagrammes)
12. [Registre des decisions](#12-registre-des-decisions)
13. [Registre des risques](#13-registre-des-risques)
14. [Attributs qualite](#14-attributs-qualite)
15. [Verdict et plan d'action](#15-verdict-et-plan-daction)
16. [Annexes](#16-annexes)

---

## 1. Introduction

### 1.1 Objet du document

Ce Dossier d'Architecture Technique (DAT) consolide l'ensemble des analyses, decisions et diagrammes produits pour le deploiement d'un cluster Apache Cassandra 5.0 de production sur Red Hat Enterprise Linux 9 en infrastructure on-premise. Il constitue le livrable central de la mission, assemblant les travaux des agents contexte metier, solution, securite, infrastructure, donnees, risques et decisions.

Le DAT couvre les niveaux HLD (vues macro : topologie, composants, flux, principes) et LLD (configurations, dimensionnement, procedures). Il ne remplace pas les ADR individuelles ni l'analyse de risques detaillee : il les synthetise et les reference par lien.

Ce document est au statut `draft` et porte la mention **BROUILLON NON VALIDE** en raison du verdict G4 REFUSE. Aucune decision ne peut etre consideree comme acceptee tant que les conditions de levee du verdict ne sont pas satisfaites.

### 1.2 Documents de reference

| Ref | Titre | Version | Date | Localisation |
|-----|-------|---------|------|-------------|
| REF-001 | Mission — Installation Cassandra sur Red Hat | draft | 2026-06-11 | [mission.md](../mission.md) |
| REF-002 | Analyse de contexte metier | draft | 2026-06-11 | [contexte-metier.md](../analyses/contexte-metier.md) |
| REF-003 | Analyse d'architecture solution | draft | 2026-06-11 | [architecture-solution.md](../analyses/architecture-solution.md) |
| REF-004 | Options d'architecture securite | draft | 2026-06-11 | [architecture-securite.md](../analyses/architecture-securite.md) |
| REF-005 | Architecture infrastructure on-premise | draft | 2026-06-11 | [architecture-infrastructure.md](../analyses/architecture-infrastructure.md) |
| REF-006 | Architecture de donnees | draft | 2026-06-11 | [architecture-donnees.md](../analyses/architecture-donnees.md) |
| REF-007 | Analyse des risques consolidee | draft | 2026-06-11 | [analyse-risques.md](../risques/analyse-risques.md) |
| REF-008 | Rapport de validation (verdict final) | review | 2026-06-11 | [verdict-final.md](../revue/verdict-final.md) |
| REF-009 | Documentation officielle Apache Cassandra 5.0 | 5.0.8 | 2026-06-11 | [cassandra.apache.org](https://cassandra.apache.org/doc/5.0/) |

### 1.3 Glossaire

| Terme | Definition |
|-------|-----------|
| CQL | Cassandra Query Language — langage de requete natif d'Apache Cassandra |
| RF | Replication Factor — nombre de copies de chaque donnee dans le cluster |
| NTS | NetworkTopologyStrategy — strategie de replication tenant compte de la topologie (racks, DC) |
| GPFS | GossipingPropertyFileSnitch — snitch recommande pour les deploiements on-premise |
| UCS | Unified Compaction Strategy — nouvelle strategie de compaction introduite dans Cassandra 5.0 |
| SAI | Storage Attached Index — nouveau mecanisme d'indexation secondaire de Cassandra 5.0 |
| DDM | Dynamic Data Masking — masquage dynamique des donnees sensibles (Cassandra 5.0) |
| LUKS | Linux Unified Key Setup — solution de chiffrement de disque standard RHEL |
| NBDE | Network Bound Disk Encryption — deverrouillage automatique de disque via reseau (Clevis/Tang) |
| JBOD | Just a Bunch Of Disks — disques non en RAID, geres individuellement |
| SSTable | Sorted String Table — fichier de donnees immuable sur disque dans Cassandra |
| Tombstone | Marqueur de suppression dans Cassandra, conserve pendant `gc_grace_seconds` |
| gc_grace_seconds | Duree de retention des tombstones (10 jours par defaut) |
| ACCP | Amazon Corretto Crypto Provider — fournisseur cryptographique par defaut de Cassandra 5.0 |

### 1.4 Historique des versions

| Version | Date | Auteur | Modifications |
|---------|------|--------|--------------|
| 0.1 | 2026-06-11 | samourai-dat-writer | Assemblage initial du DAT depuis les livrables des agents — status: draft |

---

## 2. Contexte et objectifs

### 2.1 Contexte metier

Il s'agit d'un **nouveau projet** (pas de migration depuis un systeme existant) visant a deployer un cluster Apache Cassandra 5.0 de production sur infrastructure on-premise Red Hat Enterprise Linux 9. Le cluster servira de couche de persistance distribuee NoSQL pour de nouvelles applications a developper, qui accederont aux donnees via le protocole CQL natif.

Le cadrage technique est confirme : OS (RHEL 9), base de donnees (Cassandra 5.0), infrastructure (on-premise), topologie (5+ noeuds), haute disponibilite (obligatoire) et volumes de donnees (1 a 10 To). En revanche, le cadrage metier reste incomplet : le sponsor, les utilisateurs cibles, la valeur attendue et les objectifs mesurables ne sont pas identifies.

_Source : [contexte-metier.md](../analyses/contexte-metier.md) — F-009 a F-013_

### 2.2 Objectifs

| ID | Objectif | Metrique | Cible | Statut |
|----|----------|----------|-------|--------|
| OBJ-001 | Cluster operationnel | Noeuds en etat UN (Up/Normal) | 5+ noeuds | Confirme |
| OBJ-002 | Haute disponibilite | Tolerance a la perte de noeuds | >= 1 noeud sans perte de donnees | Confirme (C-004) |
| OBJ-003 | Performance | SLO (latence, debit) | INCONNU — a confirmer (Q-006) | **OUVERT** |
| OBJ-004 | Securite | Conformite RGPD/PCI-DSS/ISO 27001 | Triple conformite | Confirme (C-005/C-006/C-007) |
| OBJ-005 | Valeur metier | Indicateurs de resultat business | INCONNU — a confirmer (Q-011) | **OUVERT** |

### 2.3 Parties prenantes

| Partie prenante | Role | Responsabilite | Statut |
|----------------|------|---------------|--------|
| Sponsor / Commanditaire | Decideur | Validation valeur metier, budget, priorites | **INCONNU** (Q-011) |
| Architecte SI | Recommandation | Conception de l'architecture cible | En cours |
| Equipe DBA / Exploitation | Operationnel | Exploitation quotidienne du cluster | **INCONNU** (Q-010) |
| Equipe infrastructure | Operationnel | Provisionnement serveurs, reseau, stockage | **INCONNU** (Q-010) |
| RSSI | Decideur securite | Validation politique securite et conformite | **INCONNU** (Q-012) |
| DPO | Decideur RGPD | Validation procedures de purge et droit a l'oubli | **INCONNU** |

_Source : [contexte-metier.md](../analyses/contexte-metier.md) — section 4_

### 2.4 Perimetre de conception HLD / LLD

| Niveau | Couverture | Contenu | Exclusions |
|--------|------------|---------|------------|
| HLD | Oui | Topologie cluster, flux, composants, principes securite et exploitation | Configurations detaillees cassandra.yaml, scripts, procedures pas-a-pas |
| LLD | Oui (attendu) | Configurations, dimensionnement detaille, procédures d'installation, runbooks | **Non produit a ce stade** |

---

## 3. Perimetre

### 3.1 Inclus

- Installation et configuration d'Apache Cassandra 5.0 sur RHEL 9
- Architecture de deploiement cluster de production (5+ noeuds)
- Configuration reseau et stockage on-premise
- Securite (authentification, chiffrement TLS inter-noeuds et client-noeud, durcissement OS, conformite RGPD/PCI-DSS/ISO 27001)
- Haute disponibilite (HA obligatoire)
- Exploitation (monitoring, sauvegarde, restauration, runbooks)
- Dimensionnement materiel et recommandations reseau
- Volumes de donnees : 1 a 10 To

### 3.2 Exclus

- Developpement applicatif (modelisation des donnees metier specifiques)
- Disaster Recovery multi-site (HA locale uniquement)
- Migration de donnees depuis un systeme existant (nouveau projet)

### 3.3 Interfaces et dependances SI

| Dependance | Nature | Statut |
|------------|--------|--------|
| Applications clientes Cassandra | Integration via CQL natif (port 9042) | **CONFIRME** (Q-005) — nouvelles applications a developper |
| Infrastructure reseau on-premise | Connectivite inter-noeuds et client-noeud | INCONNU — a confirmer (Q-015) |
| Systeme de monitoring existant | Integration metriques JMX/Prometheus | INCONNU — a confirmer (Q-016) |
| Service NTP | Synchronisation horaire (critique pour Cassandra) | INCONNU — a confirmer |
| Service DNS | Resolution des noeuds du cluster | INCONNU — a confirmer |

_Source : [mission.md](../mission.md) — section Perimetre_

---

## 4. Hypotheses, contraintes et informations manquantes

### 4.1 Contraintes confirmees

| ID | Type | Description | Impact architectural | Bloquant |
|----|------|-------------|----------------------|----------|
| C-001 | Technique | RHEL 9 impose | YUM/RPM, SELinux, firewalld, systemd | Oui |
| C-002 | Technique | Apache Cassandra 5.0 impose | Java 11 ou 17, features 5.0 (UCS, SAI, DDM) | Oui |
| C-003 | Technique | Infrastructure on-premise | Pas de cloud, dimensionnement materiel a charge | Oui |
| C-004 | Non fonctionnelle | Haute disponibilite obligatoire | RF >= 3, topologie multi-rack, CL=QUORUM minimum | Oui |
| C-005 | Reglementaire | RGPD obligatoire | Chiffrement, droit a l'effacement, minimisation, audit | Oui |
| C-006 | Reglementaire | PCI-DSS v4.0 obligatoire | Chiffrement TLS, MFA, durcissement, audit logging, segmentation reseau | Oui |
| C-007 | Reglementaire | ISO 27001:2022 obligatoire | Classification donnees, controle d'acces, tracabilite | Oui |
| C-008 | Technique | Volumes 1 a 10 To | Dimensionnement stockage (3-30 To avec RF=3) | Oui |

### 4.2 Hypotheses

| ID | Hypothese | Impact si fausse | Statut |
|----|-----------|-----------------|--------|
| H-005 | JVM OpenJDK 17 utilisee pour le runtime | Fonctionne avec Java 11 mais sans optimisations JDK 17 (5-10% latence P99) | A confirmer |
| H-006 | Serveurs equipes de disques SSD dedies | Performances degradees, read-ahead a ajuster (64 KB vs 4 KB) | A confirmer |
| H-007 | Cluster dans un seul datacenter logique | Si multi-DC : architecture de replication a revoir | A confirmer |
| H-008 | Equipes competentes ou formees sur Cassandra | Risque d'exploitation degradee, incidents non resolus (R-005) | A confirmer |
| H-SEC-001 | Le cluster peut heberger des donnees sensibles | Controles disproportionnes si aucune donnee sensible | A confirmer |
| H-INF-003 | Noeuds homogenes (memes specifications) | Hotspots, desequilibre de charge | A confirmer |

### 4.3 Informations manquantes bloquantes

| ID | Question | Impact | Criticite | Responsable |
|----|----------|--------|-----------|-------------|
| Q-010 | Utilisateurs/equipes cibles du cluster ? | RBAC, formation, exploitation, cadrage | Elevee | Demandeur |
| Q-011 | Objectifs mesurables et valeur metier ? | Cadrage G0, justification investissement | Moyenne | Demandeur |
| Q-013 | Budget d'investissement et fonctionnement ? | Dimensionnement materiel, TCO | Elevee | Sponsor |
| Q-015 | Infrastructure physique (racks, baies, switches, reseau) ? | Topologie irreversible, VLAN | Elevee | Equipe infra |
| Q-018 | Classification des donnees par keyspace/table ? | Calibrage DDM, audit, purge, chiffrement, RBAC | Critique | RSSI + DPO |
| Q-019 | Patterns d'acces applicatifs ? | Modele de donnees physique, indexation SAI, compaction | Elevee | Equipes applicatives |
| Q-INF-006 | RTO et RPO attendus ? | Strategie sauvegarde/restauration | Elevee | Metier + Exploitation |

_Source : [mission.md](../mission.md) — section Informations manquantes ; [analyse-risques.md](../risques/analyse-risques.md) — section 8_

---

## 5. Architecture solution (HLD)

### 5.1 Topologie du cluster

La topologie recommandee est un cluster **mono-datacenter avec 3 racks logiques** (1 DC, 3 racks, 5+ noeuds). Cette configuration offre la meilleure resilience aux pannes correlees physiques : avec RF=3 et 3 racks, chaque rack contient exactement une replique de chaque partition. Une panne d'une baie entiere (alimentation, switch) n'impacte qu'un tiers des replicas.

Avec 5 noeuds et 3 racks, la repartition est 2-2-1 (desequilibre mineur, risque R-019, resolvable par ajout d'un 6e noeud). La configuration des racks est **irreversible** apres le deploiement initial — toute erreur est non recuperable (F-006).

Le **GossipingPropertyFileSnitch** est impose pour les deploiements on-premise (F-007). Chaque noeud definit son rack dans `cassandra-rackdc.properties` ; la topologie est propagee automatiquement via le protocole Gossip.

**Condition bloquante** : l'infrastructure physique doit disposer de 3 domaines de panne distincts (Q-015). Si ce n'est pas le cas, la topologie single-rack est le fallback.

Voir [ADR-001 — Topologie du cluster](../adr/adr-001-topologie-cluster.md) | Score : 100/135 | `decision_status: propose`

### 5.2 Methode d'installation

L'installation recommandee est via **package RPM depuis le depot YUM officiel Apache** (distribution `50x`). Cette methode offre l'integration native RHEL 9 (systemd, SELinux, YUM/DNF), la creation automatique de l'utilisateur OS `cassandra`, les chemins standards Linux (`/etc/cassandra`, `/var/lib/cassandra`, `/var/log/cassandra`) et la gestion des mises a jour via `yum update cassandra`.

L'installation tarball est ecartee (pas d'integration systemd, maintenance manuelle). La conteneurisation Docker/Podman est deconseilllee pour la production sans orchestrateur Kubernetes (hors perimetre).

Voir [ADR-002 — Methode d'installation](../adr/adr-002-methode-installation.md) | Score : 133/140 | `decision_status: propose`

### 5.3 Stack technologique

| Couche | Technologie | Version | Justification |
|--------|------------|---------|--------------|
| OS | Red Hat Enterprise Linux | 9 | C-001 — impose |
| Base de donnees | Apache Cassandra | 5.0.8 (derniere release stable) | C-002 — impose, F-007 |
| JVM | OpenJDK 17 Red Hat | 17.x (paquet RHEL) | Integration native RHEL, support Red Hat, cycle patching unifie |
| Monitoring | Prometheus + Grafana + Alertmanager | derniere stable | Standard communaute Cassandra, open-source |
| Monitoring agent | jmx_exporter + Node Exporter | derniere stable | Metriques JMX Cassandra + metriques OS |
| Sauvegarde | Medusa (K8ssandra) | derniere stable | Sauvegarde/restauration specifique Cassandra, deduplication SSTable |
| Chiffrement disque | LUKS + NBDE (Clevis/Tang) | natif RHEL 9 | Chiffrement at-rest transparent, conformite PCI-DSS Req. 3.4 |

Voir [ADR-005 — Gestion Java](../adr/adr-005-gestion-java.md) | Score : 126/135 | `decision_status: propose`

---

## 6. Architecture donnees

### 6.1 Replication et consistance

**Strategie de replication** : NetworkTopologyStrategy (NTS) avec RF=3. C'est la seule strategie recommandee en production par la documentation officielle Cassandra 5.0. SimpleStrategy est explicitement deconseilee. Avec RF=3 et 5 noeuds, chaque noeud porte environ 60% des donnees totales. Le stockage physique total est de 3x le volume logique (3-30 To pour 1-10 To de donnees utiles).

**Niveau de consistance** : LOCAL_QUORUM en lecture et ecriture. Cette configuration garantit la coherence forte (R + W > RF, soit 2 + 2 > 3) et la conformite RGPD/PCI-DSS (pas de lecture de donnees obsoletes). LOCAL_QUORUM est fonctionnellement identique a QUORUM en single-DC mais prepare l'evolution multi-DC sans changement applicatif. La tolerance aux pannes est de 1 noeud avec QUORUM (2/3).

Voir [ADR-003 — Strategie de replication](../adr/adr-003-strategie-replication.md) | Score : 128/145 | `decision_status: propose`
Voir [ADR-019 — Niveau de consistance](../adr/adr-019-niveau-consistance.md) | `decision_status: propose`

### 6.2 Compaction et indexation

**Strategie de compaction** : Unified Compaction Strategy (UCS), nouveau defaut de Cassandra 5.0 (CEP-26). UCS unifie les comportements de STCS et LCS en un framework configurable via le parametre `scaling_parameters`. Pour un nouveau projet sur Cassandra 5.0, adopter le defaut natif est strategiquement pertinent. STCS est le fallback eprouve en cas d'instabilite constatee lors des tests de charge (risque R-013).

Pour les tables de type time-series (logs, metriques), TWCS est recommande en complement d'UCS pour les tables transactionnelles.

**Indexation** : approche hybride — modelisation query-driven (best practice Cassandra fondamentale) en principal, completee par Storage Attached Index (SAI) pour les requetes secondaires non couvertes par la cle de partition. SAI est le mecanisme d'indexation recommande par Cassandra 5.0, integre au moteur de stockage avec zero-copy streaming. Les vues materialisees sont ecartees (statut experimental). Les index secondaires classiques (2i) sont consideres legacy.

Voir [ADR-004 — Strategie de compaction](../adr/adr-004-strategie-compaction.md) | Score : 109/135 | `decision_status: propose`
Voir [ADR-020 — Indexation](../adr/adr-020-indexation.md) | `decision_status: propose`

### 6.3 Partitionnement et snitch

**Partitioner** : Murmur3Partitioner (defaut depuis Cassandra 1.2). Distribution uniforme via MurmurHash3. Ce choix est **irreversible** apres le deploiement. Murmur3 est un pre-requis pour SAI et le standard de l'industrie. RandomPartitioner (MD5) est legacy et deconseille.

**Snitch** : GossipingPropertyFileSnitch (GPFS), recommandation officielle pour les deploiements on-premise. Configuration par fichier local `cassandra-rackdc.properties`, propagation automatique via Gossip. Compatible avec l'evolution future (ajout de racks, multi-DC).

Voir [ADR-021 — Partitionnement](../adr/adr-021-partitionnement.md) | `decision_status: propose`
Voir [ADR-022 — Snitch](../adr/adr-022-snitch.md) | `decision_status: propose`

### 6.4 Purge et gestion du cycle de vie des donnees

La strategie de purge combine TTL natif et DELETE applicatif selon le type de donnees :

| Type de donnees | Mecanisme | Justification |
|----------------|-----------|---------------|
| Donnees a duree de vie fixe (sessions, tokens, cache) | TTL natif | Purge automatique sans intervention applicative |
| Donnees de paiement (PCI-DSS, retention 12-18 mois) | TTL avec `default_time_to_live` | Retention automatique conforme PCI-DSS |
| Donnees personnelles (RGPD, droit a l'oubli) | DELETE applicatif | Seul mecanisme pour la suppression sur demande individuelle |
| Donnees operationnelles (logs, metriques) | TTL + TWCS | Expiration temporelle naturelle |

Le parametre `gc_grace_seconds` est maintenu a la valeur par defaut (10 jours) avec un cycle de repair hebdomadaire obligatoire. La reduction de `gc_grace_seconds` n'est envisageable qu'apres validation de la fiabilite du cycle de repair.

**Condition bloquante** : la classification des donnees (Q-018) doit etre produite pour associer le bon mecanisme de purge a chaque keyspace.

Voir [ADR-023 — Purge et TTL](../adr/adr-023-purge-ttl.md) | `decision_status: propose`

---

## 7. Architecture securite

### 7.1 Authentification et autorisation

**Authentification** : PasswordAuthenticator (natif Cassandra) pour le deploiement initial. Les mots de passe sont haches en bcrypt dans `system_auth.roles`. Les controles compensatoires PCI-DSS (politique de complexite procedurale, supervision des echecs, segmentation reseau) couvrent les lacunes natives (pas de MFA, pas de verrouillage apres echecs). La migration vers MutualTlsAuthenticator (mTLS) avec SpiffeCertificateValidator est planifiee a H+6 mois.

**Autorisation** : defense en profondeur avec trois couches natives Cassandra 5.0 :
1. **CassandraAuthorizer** (RBAC) — permissions SELECT, MODIFY, CREATE, etc. par keyspace/table
2. **CassandraCIDRAuthorizer** (nouveaute 5.0) — filtrage d'acces par plage IP source
3. **Dynamic Data Masking (DDM)** — masquage dynamique des colonnes sensibles (PAN, donnees personnelles) via fonctions `mask_inner`, `mask_default`, etc.

Cette combinaison couvre PCI-DSS Req. 3.3 (masquage PAN), Req. 7 (moindre privilege), RGPD Art. 25 (privacy by design) et ISO 27001 A.5.15 (controle d'acces).

Voir [ADR-006 — Authentification](../adr/adr-006-authentification.md) | `decision_status: propose`
Voir [ADR-009 — Autorisation RBAC](../adr/adr-009-autorisation-rbac.md) | `decision_status: propose`

### 7.2 Chiffrement en transit

**Inter-noeuds** : TLS avec `internode_encryption=all` obligatoire. Toutes les communications entre noeuds (gossip, streaming, messages internes) sont chiffrees. C'est la seule option conforme PCI-DSS Req. 4 et ISO 27001 A.8.24 dans un cluster mono-DC. La surcharge CPU (3-10%) est attenuee par ACCP (Amazon Corretto Crypto Provider, defaut Cassandra 5.0) et AES-NI. Suite cryptographique recommandee : TLS 1.3 / AES-256-GCM.

**Client-noeud** : TLS obligatoire (`enabled: true, optional: false`). Toute connexion CQL non chiffree est refusee. Cette configuration garantit que les identifiants d'authentification et les donnees ne transitent jamais en clair. Etant un nouveau projet sans applications existantes, TLS obligatoire est impose des le jour 1.

Voir [ADR-007 — Chiffrement inter-noeuds](../adr/adr-007-chiffrement-internoeuds.md) | `decision_status: propose`
Voir [ADR-008 — Chiffrement client](../adr/adr-008-chiffrement-client.md) | `decision_status: propose`

### 7.3 Chiffrement au repos

**LUKS (dm-crypt)** avec NBDE (Network Bound Disk Encryption via Clevis/Tang) sur RHEL 9. Le chiffrement est transparent pour Cassandra (niveau block device). AES-256-XTS, impact I/O 2-5% avec AES-NI. Le deverrouillage automatique au demarrage est assure par NBDE sans stockage de passphrase en clair.

Cassandra 5.0 ne fournit pas de Transparent Data Encryption (TDE) native dans la distribution Apache community. LUKS est la seule option viable pour le chiffrement au repos conforme PCI-DSS Req. 3.4.

Les headers LUKS doivent etre sauvegardes dans un lieu securise comme prerequis a la mise en production.

Voir [ADR-011 — Chiffrement au repos](../adr/adr-011-chiffrement-repos.md) | `decision_status: propose`

### 7.4 Durcissement OS

**CIS Benchmark RHEL 9 niveau 2** avec approche incrementale :

| Phase | Echeance | Actions |
|-------|----------|---------|
| Phase 1 (J0) | Deploiement | Controles essentiels : firewalld deny-by-default, auditd, SSH cles uniquement, permissions 600 sur cassandra.yaml/keystores, services inutiles desactives, SELinux Permissive |
| Phase 2 (J+30) | Post-deploiement | Analyse des logs SELinux Permissive, developpement du profil custom Cassandra |
| Phase 3 (J+60) | Stabilisation | Basculement SELinux en mode Enforcing avec le profil valide |

Un profil SELinux specifique a Cassandra n'existe pas dans les policies RHEL 9 standard et doit etre developpe (risque R-014).

**Ports firewalld** : 9042/9142 (CQL), 7000/7001 (inter-noeuds), 7199 (JMX), 22 (SSH), 9103 (Prometheus exporter).

Voir [ADR-010 — Durcissement RHEL 9](../adr/adr-010-durcissement-rhel9.md) | `decision_status: propose`

### 7.5 Gestion des secrets

Fichiers locaux proteges par permissions OS (mode 600, proprietaire `cassandra:cassandra`) pour le deploiement initial. Controles compensatoires : SELinux, auditd sur fichiers critiques, pas d'acces root partage. Migration planifiee vers HashiCorp Vault a H+3-6 mois pour la rotation automatique des secrets, la conformite PCI-DSS Req. 3.5 renforcee et l'integration PKI pour les certificats TLS.

Voir [ADR-012 — Gestion des secrets](../adr/adr-012-gestion-secrets.md) | `decision_status: propose`

### 7.6 Journalisation et audit

L'audit logging Cassandra est active sur chaque noeud avec `block: true` (PCI-DSS — aucun log d'audit ne doit etre perdu), categories `AUTH, DCL, DDL, DML, QUERY, ERROR`, rotation horaire et archivage centralise via `archive_command`. La retention est de 12 mois minimum (PCI-DSS Req. 10.7). L'audit logging OS (auditd RHEL 9) complete avec les acces fichiers, SSH et commandes privilegiees.

Les logs d'audit Cassandra ne sont pas repliques entre noeuds (F-SEC-010) — l'archivage centralise en quasi-temps reel est indispensable (risque R-015).

---

## 8. Architecture infrastructure

### 8.1 Dimensionnement materiel

Le profil recommande est le **profil equilibre (Balanced)** offrant le meilleur compromis cout/performance/exploitabilite :

| Composant | Specification par noeud |
|-----------|------------------------|
| CPU | 2x Intel Xeon Silver 4314 (32 coeurs / 64 threads) |
| RAM | 64 Go DDR4 ECC 3200 MHz |
| Stockage donnees | 2x SSD NVMe 3.84 To en JBOD (7.68 To brut) |
| Stockage commitlog | 1x SSD NVMe 480 Go dedie |
| Stockage OS | 2x SSD SATA 480 Go en RAID 1 |
| Reseau | 2x 10 Gbps (bonding LACP) |
| Alimentation | 2x redondante |

**Dimensionnement stockage par noeud** (avec RF=3, 5 noeuds, compaction 50%, marge 30%) :

| Volume logique | Donnees par noeud | Espace disque recommande |
|---------------|------------------|--------------------------|
| 1 To | 600 Go | ~1.2 To |
| 5 To | 3 To | ~6 To |
| 10 To | 6 To | ~12 To |

Pour le volume maximal de 10 To, 7-8 noeuds sont necessaires avec le profil equilibre (capacite utile ~6 To par noeud).

Voir [ADR-013 — Dimensionnement materiel](../adr/adr-013-dimensionnement-materiel.md) | `decision_status: propose`

### 8.2 Stockage et reseau

**Stockage** : SSD NVMe local en JBOD avec commitlog sur NVMe dedie. Cette architecture suit les recommandations officielles Cassandra : separation physique commitlog/donnees, JBOD (pas de RAID pour les donnees, la replication Cassandra RF=3 remplace le RAID), read-ahead 4 KB pour SSD. Le SAN est un antipattern documente et est formellement rejete.

**Reseau** : 10 Gbps avec separation logique VLAN :

| VLAN | Fonction | Ports | Priorite QoS |
|------|----------|-------|-------------|
| VLAN-DATA | Trafic CQL client | 9042, 9142 (TLS) | Haute |
| VLAN-CLUSTER | Gossip + replication inter-noeuds | 7000, 7001 (TLS) | Haute |
| VLAN-MGMT | Administration, monitoring, sauvegarde | 7199, 22, 9103 | Moyenne |

Le streaming de 6 To par noeud prend environ 100 minutes en 10 Gbps (acceptable) contre 17 heures en 1 Gbps (operationnellement problematique).

Voir [ADR-014 — Stockage](../adr/adr-014-stockage.md) | `decision_status: propose`
Voir [ADR-015 — Reseau](../adr/adr-015-reseau.md) | `decision_status: propose`

### 8.3 Virtualisation

Le deploiement **bare metal** est recommande pour les meilleures performances I/O, la conformite aux recommandations communaute Cassandra et l'absence de couche d'abstraction (pas de contention I/O, pas de ballooning memoire). VMware reste une option viable si l'organisation l'impose, sous conditions strictes : reservation CPU/RAM, RDM ou passthrough PCI pour les disques, anti-affinite DRS obligatoire, pas de vMotion en production.

Les conteneurs (Podman/OpenShift) sont deconseilles pour un cluster de production critique.

Voir [ADR-016 — Virtualisation](../adr/adr-016-virtualisation.md) | `decision_status: propose`

---

## 9. Exploitation

### 9.1 Monitoring et alerting

**Pile de monitoring** : Prometheus + Grafana + Alertmanager + jmx_exporter (agent JVM sur chaque noeud Cassandra) + Node Exporter (metriques OS). Dashboards Grafana communautaires Cassandra couvrant latence par table, debit requetes, compaction en cours, etat gossip, charge disque et metriques JVM.

**Metriques cles a surveiller** : `ReadLatency`, `WriteLatency`, `TotalDiskSpaceUsed`, `LiveDiskSpaceUsed`, `KeyCacheHitRate`, `PendingCompactions`, `DroppedMessages`, `GarbageCollector`, `StorageLoad`.

**Alerte** : Prometheus single-node est un SPOF monitoring (risque F-016). Un plan HA Prometheus (2e instance ou Thanos) est recommande avant la mise en production.

**Seuils d'alerte** : INCONNU — a definir (finding F-026). Les seuils warning/critical pour chaque metrique cle doivent etre definis avant la mise en production.

Voir [ADR-017 — Monitoring](../adr/adr-017-monitoring.md) | `decision_status: propose`

### 9.2 Sauvegarde et restauration

**Outil** : Medusa (K8ssandra), outil de sauvegarde/restauration specifique Cassandra. Deduplication des SSTables, execution centralisee, verification d'integrite, restauration orchestree d'un cluster complet. Backend SFTP vers un serveur de sauvegarde on-premise.

**Processus de sauvegarde** :
1. `medusa backup` — orchestre snapshot + transfert vers backend
2. Verification d'integrite (`medusa verify`)
3. Purge automatique des anciennes sauvegardes selon la politique de retention

**RTO et RPO** : **INCONNUS** — a confirmer (Q-INF-006). La strategie de sauvegarde ne peut etre validee sans ces indicateurs.

**Test de restauration** : **NON PLANIFIE** (risque R-008). Un test de restauration complet en environnement de recette est une condition minimale de mise en production.

Voir [ADR-018 — Sauvegarde](../adr/adr-018-sauvegarde.md) | `decision_status: propose`

### 9.3 Maintenance

**Compaction** : UCS gere automatiquement la compaction en arriere-plan. Le monitoring de `PendingCompactions` et `CompactionBytesWritten` est obligatoire. Un runbook de migration UCS vers STCS doit etre prepare comme plan de contingence.

**Repair** : cycle hebdomadaire obligatoire (< `gc_grace_seconds` de 10 jours). L'outil Reaper est recommande pour l'automatisation du repair. Le monitoring du dernier repair par noeud via les metriques JMX `LastRepair` est obligatoire. Une alerte doit etre configuree si un noeud est indisponible > 7 jours (seuil < gc_grace). Si un noeud est down > gc_grace, il ne doit pas etre reintroduit par repair mais par remplacement complet (wipe + streaming).

**Mises a jour** : rolling upgrade via `yum update cassandra`. La procedure pas-a-pas (arret, mise a jour, redemarrage, verification) doit etre documentee dans les runbooks LLD.

**Procedures non documentees a ce stade** (finding F-015) : repair, compaction, rolling upgrade, ajout/remplacement de noeud, sauvegarde/restauration, purge RGPD, PCA local. Ces procedures sont attendues dans le LLD.

---

## 10. Conformite reglementaire

### 10.1 RGPD

| Article RGPD | Exigence | Controles proposes | Statut |
|-------------|----------|-------------------|--------|
| Art. 5 (1)(f) | Integrite et confidentialite | TLS inter-noeuds (all), TLS client (obligatoire), RBAC, LUKS | Couvert |
| Art. 17 | Droit a l'effacement | DELETE CQL + compaction pour purge physique | **OUVERT** — procedure non definie (R-007) |
| Art. 25 | Privacy by design | DDM sur colonnes sensibles, moindre privilege, chiffrement | Couvert |
| Art. 32 | Mesures techniques | Chiffrement (transit + repos), authentification, audit, durcissement OS | Couvert |
| Art. 33-34 | Notification de violation | Audit logging + SIEM pour detection rapide | Partiel — SIEM non confirme |

### 10.2 PCI-DSS v4.0

| Requirement | Exigence | Controles proposes | Statut |
|-------------|----------|-------------------|--------|
| Req. 1 | Segmentation reseau | firewalld deny-by-default + CIDRAuthorizer + VLAN | Couvert |
| Req. 2 | Durcissement | CIS Benchmark RHEL 9 niveau 2 (incremental) | Couvert |
| Req. 3 | Protection donnees stockees | LUKS + DDM (masquage PAN) | Couvert |
| Req. 4 | Chiffrement en transit | TLS all inter-noeuds + TLS obligatoire client | Couvert |
| Req. 7 | Moindre privilege | CassandraAuthorizer + CIDR + roles minimaux | Couvert |
| Req. 8 | Authentification | PasswordAuthenticator initial + controles compensatoires | **PARTIEL** — MFA absent (R-011) |
| Req. 10 | Journalisation | Audit logging + auditd + archivage SIEM | Couvert |
| Req. 11 | Tests de securite | Non couvert — phase ulterieure | **OUVERT** |
| Req. 12 | Programme securite | RSSI non identifie | **OUVERT** (R-002) |

### 10.3 ISO 27001:2022

| Controle | Exigence | Controles proposes | Statut |
|----------|----------|-------------------|--------|
| A.5.12-5.13 | Classification et marquage | Classification des donnees Cassandra | **OUVERT** (Q-018) |
| A.5.15-5.18 | Controle d'acces | RBAC + CIDR + authentification + DDM | Couvert |
| A.8.9 | Gestion des configurations | CIS Benchmark + durcissement | Couvert |
| A.8.15-8.16 | Journalisation et surveillance | Audit logging + auditd + SIEM | Partiel |
| A.8.24 | Cryptographie | TLS transit + LUKS repos + gestion des cles | Couvert |

_Source : [architecture-securite.md](../analyses/architecture-securite.md) — sections 10.1, 10.2, 10.3_

---

## 11. Diagrammes

| Nom | Type | Description | Lien |
|-----|------|------------|------|
| diag-001 | Deploiement infrastructure | Deploiement physique du cluster Cassandra 5.0 sur RHEL 9 : serveurs, disques, reseau, racks | [diag-001-deploiement.md](../diagrammes/diag-001-deploiement.md) |
| diag-002 | Composants logiques (C4) | Composants logiques du cluster : noeuds Cassandra, monitoring, sauvegarde, clients | [diag-002-composants.md](../diagrammes/diag-002-composants.md) |
| diag-003 | Flux reseau | Flux reseau entre les composants : CQL, gossip, JMX, monitoring, sauvegarde avec ports et VLAN | [diag-003-flux-reseau.md](../diagrammes/diag-003-flux-reseau.md) |
| diag-004 | Securite | Zones de confiance, controles de securite, surfaces d'attaque et mecanismes de protection | [diag-004-securite.md](../diagrammes/diag-004-securite.md) |
| diag-005 | Topologie donnees | Token ring Cassandra, distribution des partitions, replication RF=3, racks | [diag-005-topologie.md](../diagrammes/diag-005-topologie.md) |

---

## 12. Registre des decisions

### Index des ADR

| ADR | Titre | Domaine | Score | decision_status |
|-----|-------|---------|-------|-----------------|
| [ADR-001](../adr/adr-001-topologie-cluster.md) | Topologie du cluster | Solution | 100/135 | propose |
| [ADR-002](../adr/adr-002-methode-installation.md) | Methode d'installation | Solution | 133/140 | propose |
| [ADR-003](../adr/adr-003-strategie-replication.md) | Strategie de replication | Solution / Donnees | 128/145 | propose |
| [ADR-004](../adr/adr-004-strategie-compaction.md) | Strategie de compaction | Solution / Donnees | 109/135 | propose |
| [ADR-005](../adr/adr-005-gestion-java.md) | Gestion Java (JVM) | Solution | 126/135 | propose |
| [ADR-006](../adr/adr-006-authentification.md) | Authentification | Securite | — | propose |
| [ADR-007](../adr/adr-007-chiffrement-internoeuds.md) | Chiffrement inter-noeuds | Securite | — | propose |
| [ADR-008](../adr/adr-008-chiffrement-client.md) | Chiffrement client-noeud | Securite | — | propose |
| [ADR-009](../adr/adr-009-autorisation-rbac.md) | Autorisation / RBAC | Securite | — | propose |
| [ADR-010](../adr/adr-010-durcissement-rhel9.md) | Durcissement RHEL 9 | Securite | — | propose |
| [ADR-011](../adr/adr-011-chiffrement-repos.md) | Chiffrement au repos | Securite | — | propose |
| [ADR-012](../adr/adr-012-gestion-secrets.md) | Gestion des secrets | Securite | — | propose |
| [ADR-013](../adr/adr-013-dimensionnement-materiel.md) | Dimensionnement materiel | Infrastructure | — | propose |
| [ADR-014](../adr/adr-014-stockage.md) | Stockage | Infrastructure | — | propose |
| [ADR-015](../adr/adr-015-reseau.md) | Reseau | Infrastructure | — | propose |
| [ADR-016](../adr/adr-016-virtualisation.md) | Virtualisation | Infrastructure | — | propose |
| [ADR-017](../adr/adr-017-monitoring.md) | Monitoring | Infrastructure | — | propose |
| [ADR-018](../adr/adr-018-sauvegarde.md) | Sauvegarde | Infrastructure | — | propose |
| [ADR-019](../adr/adr-019-niveau-consistance.md) | Niveau de consistance | Donnees | — | propose |
| [ADR-020](../adr/adr-020-indexation.md) | Indexation | Donnees | — | propose |
| [ADR-021](../adr/adr-021-partitionnement.md) | Partitionnement | Donnees | — | propose |
| [ADR-022](../adr/adr-022-snitch.md) | Snitch | Donnees | — | propose |
| [ADR-023](../adr/adr-023-purge-ttl.md) | Purge et TTL | Donnees | — | propose |

**23 ADR produites — toutes en `decision_status: propose`. Aucune ne peut passer a `accepte` tant que le verdict G4 est REFUSE.**

---

## 13. Registre des risques

_Reference complete : [analyse-risques.md](../risques/analyse-risques.md)_

### Synthese des 20 risques identifies

| Domaine | Total | Critiques | Eleves | Moyens | Faibles |
|---------|-------|-----------|--------|--------|---------|
| Reglementaire/Conformite | 5 | 1 (R-001) | 3 | 0 | 0 |
| Organisationnel | 3 | 0 | 2 | 1 | 0 |
| Technique | 5 | 0 | 2 | 2 | 1 |
| Securite | 3 | 0 | 0 | 2 | 1 |
| Operationnel | 2 | 0 | 1 | 1 | 0 |
| Financier | 1 | 0 | 1 | 0 | 0 |
| Donnees | 1 | 0 | 1 | 0 | 0 |
| **Total** | **20** | **1** | **11** | **6** | **2** |

### Top 12 des risques bloquants (Eleves/Critiques non couverts)

| ID | Risque | Criticite | Statut | Action prioritaire |
|----|--------|-----------|--------|-------------------|
| R-001 | Classification des donnees non definie | **Critique** | ouvert | Atelier classification avec RSSI + DPO |
| R-002 | RSSI non identifie | Elevee | ouvert | Nomination du RSSI |
| R-003 | SLO de performance non definis | Elevee | ouvert | Definir SLO avec equipes applicatives |
| R-004 | Budget non confirme | Elevee | ouvert | Estimation TCO et validation sponsor |
| R-005 | Competences Cassandra insuffisantes | Elevee | ouvert | Identifier equipes, formation 3-5 jours |
| R-006 | Topologie de racks non definie | Elevee | ouvert | Audit infrastructure physique |
| R-007 | Droit a l'effacement RGPD non natif | Elevee | ouvert | Procedure de purge validee par DPO |
| R-008 | Test de restauration non planifie | Elevee | ouvert | Test Medusa restore-cluster |
| R-009 | Resurrection de donnees (zombie data) | Elevee | ouvert | Repair hebdomadaire, alertes |
| R-010 | Patterns d'acces non definis | Elevee | ouvert | Definition avec equipes dev |
| R-011 | Absence de MFA natif (PCI-DSS) | Elevee | en cours | Controles compensatoires + migration mTLS |
| R-012 | Conformite PCI-DSS/ISO non validable sans PSSI | Elevee | ouvert | Obtenir PSSI de l'organisation |

**12 risques Eleves/Critiques au statut `ouvert` ou `en cours` — verdict REFUSE obligatoire selon le contrat de gouvernance.**

---

## 14. Attributs qualite

| Axe obligatoire | Exigence / cible | Reponse d'architecture | Preuve / test | Statut |
|-----------------|------------------|-------------------------|---------------|--------|
| Securite | RGPD + PCI-DSS + ISO 27001 | Defense en profondeur : TLS all, LUKS, RBAC + CIDR + DDM, CIS L2, audit logging | Modele de menaces (8 menaces), 7 ADR securite | **KO** — classification absente (R-001), RSSI absent (R-002), PSSI absente (R-012) |
| Exploitation | Monitoring, sauvegarde, runbooks | Prometheus+Grafana, Medusa, jmx_exporter | ADR-017, ADR-018 | **KO** — SLO absents (R-003), RTO/RPO absents, runbooks absents (F-015) |
| Performance | Latence adaptee 1-10 To, SLO a confirmer | 5-8 noeuds bare metal, NVMe, 64 Go RAM, UCS | Calculs dimensionnement | **KO** — SLO non definis, benchmarks non planifies |
| Cout | Dimensionnement materiel a optimiser | Profil equilibre x 5 noeuds | Calculs documentes | **KO** — budget non communique (R-004), TCO non estime |
| Scalabilite | Extension sans interruption, 1-10 To | Cassandra natif (vnodes, ajout noeuds) | Analyse conforme | **OK sous conditions** — procedure ajout noeud a documenter |
| Resilience | HA obligatoire, tolerance >= 1 noeud | RF=3, NTS, multi-rack, QUORUM, Medusa | Conception conforme | **KO** — RTO/RPO absents, test restauration absent (R-008) |
| Maintenabilite | Rolling upgrade, monitoring, compactions | UCS, repair recommande, rolling update YUM | Choix pertinents | **KO** — aucune procedure documentee (F-015) |

---

## 15. Verdict et plan d'action

### 15.1 Verdict G4

**REFUSE**

L'architecture proposee est **techniquement solide et methodologiquement rigoureuse** (25 choix structurants, 7 axes, matrices ponderees, 23 ADR, faits sources sur la documentation officielle Cassandra 5.0). Les bloqueurs sont **majoritairement organisationnels et reglementaires**, pas techniques.

| Porte | Statut | Motif |
|-------|--------|-------|
| G0 — Cadrage | **KO** | 6 informations bloquantes ouvertes |
| G1 — Options | **OK** | 25 choix structurants avec >= 2 options sur 7 axes |
| G2 — Decision | **KO** | 23 ADR en `propose`, conditions non satisfaites |
| G3 — Risques | **KO** | 12 risques Eleves/Critiques non couverts |
| G4 — Revue | **KO** | 2 revues NON CONFORMES, 1 CONFORME SOUS CONDITIONS |

### 15.2 Plan d'action — Phase 1 (pre-requis G0/G2)

| # | Action | Risques adresses | Responsable | Echeance |
|---|--------|-----------------|-------------|----------|
| 1 | Identifier le sponsor du projet | R-018 | Demandeur | Immediat |
| 2 | Nommer le RSSI | R-002 | Demandeur | Immediat |
| 3 | Designer le DPO | R-007 | Demandeur | Immediat |
| 4 | Realiser la classification des donnees | R-001 | RSSI + DPO + Metier | Avant G2 |
| 5 | Definir les SLO de performance | R-003 | Architecte + Metier | Avant G2 |
| 6 | Definir les RTO et RPO | F-014 | Metier + Exploitation | Avant G2 |
| 7 | Confirmer le budget + estimation TCO 3 ans | R-004 | Sponsor + Finance | Avant G2 |
| 8 | Obtenir la PSSI de l'organisation | R-012 | RSSI + Demandeur | Avant G2 |
| 9 | Identifier les equipes d'exploitation | R-005 | Demandeur + RH | Avant G2 |
| 10 | Definir les patterns d'acces applicatifs | R-010 | Equipes applicatives | Avant LLD |

### 15.3 Plan d'action — Phase 2 (pre-requis deploiement)

| # | Action | Risques adresses | Responsable | Echeance |
|---|--------|-----------------|-------------|----------|
| 11 | Auditer l'infrastructure physique | R-006, R-016 | Equipe infrastructure | Avant deploiement |
| 12 | Test de restauration complet | R-008 | Exploitation + Architecte | Avant MEP |
| 13 | Outiller le repair hebdomadaire (Reaper) | R-009 | Exploitation | Avant MEP |
| 14 | Procedure de purge RGPD validee par DPO | R-007 | Architecte donnees + DPO | Avant MEP |
| 15 | Produire les runbooks d'exploitation | F-015 | Architecte LLD | Avant MEP |
| 16 | Controles compensatoires PCI-DSS MFA | R-011 | Architecte securite + RSSI | Avant audit PCI |
| 17 | Formation Cassandra (3-5 jours) | R-005 | RH + Exploitation | Avant MEP |
| 18 | Documenter le PCA local | F-019 | Exploitation + Architecte | Avant MEP |
| 19 | Plan HA Prometheus | F-016 | Architecte infra | Avant MEP |

### 15.4 Phase 3 — Apres corrections

1. Mettre a jour les livrables avec les informations obtenues
2. Soumettre les livrables corriges a une **nouvelle revue** des portes G0, G2, G3 et G4
3. Le reviewer (`samourai-reviewer`) rendra un **nouveau verdict**

_Source : [verdict-final.md](../revue/verdict-final.md) — section 7_

---

## 16. Annexes

### 16.1 Informations manquantes consolidees

| ID | Information | Impact | Bloquante | Responsable |
|----|-------------|--------|-----------|-------------|
| Q-010 | Utilisateurs/equipes cibles | RBAC, formation, exploitation | Oui | Demandeur |
| Q-011 | Objectifs mesurables et valeur metier | Cadrage G0 | Oui | Demandeur |
| Q-013 | Budget d'investissement et fonctionnement | Dimensionnement, TCO | Oui | Sponsor |
| Q-015 | Infrastructure physique (racks, reseau) | Topologie irreversible | Oui | Equipe infra |
| Q-018 | Classification des donnees par keyspace | DDM, audit, purge, RBAC | Oui | RSSI + DPO |
| Q-019 | Patterns d'acces applicatifs | Modele de donnees, SAI | Oui | Equipes applicatives |
| Q-INF-006 | RTO et RPO | Sauvegarde/restauration | Oui | Metier + Exploitation |
| Q-SEC-001 | PSSI de l'organisation | Conformite PCI-DSS/ISO | Oui | RSSI + Demandeur |
| Q-SEC-006 | DPO designe | Procedure purge RGPD | Oui | Demandeur |
| Q-OPS-003 | Competences equipes exploitation | Formation, ownership | Oui | Demandeur |
| Q-OPS-004 | PCA local existant | Resilience locale | Oui | Exploitation + Metier |
| Q-OPS-007 | Modele d'astreinte (24/7, HO, HNO) | Temps de reaction incidents | Oui | Exploitation + Metier |

### 16.2 Stack technique complete

| Couche | Technologie | Version | Justification | ADR |
|--------|------------|---------|--------------|-----|
| OS | Red Hat Enterprise Linux | 9 | C-001 impose | — |
| Base de donnees | Apache Cassandra | 5.0.8 | C-002 impose | — |
| JVM | OpenJDK 17 Red Hat | 17.x | Integration RHEL, support Red Hat | ADR-005 |
| Compaction | UCS (defaut 5.0) | — | Flexibilite, coherence operationnelle | ADR-004 |
| Indexation | SAI (Cassandra 5.0) | — | Integration moteur, ZCS | ADR-020 |
| Partitioner | Murmur3Partitioner | — | Defaut, pre-requis SAI | ADR-021 |
| Snitch | GossipingPropertyFileSnitch | — | Recommandation on-premise | ADR-022 |
| Chiffrement transit | TLS 1.3 / AES-256-GCM | — | PCI-DSS Req. 4, ACCP | ADR-007, ADR-008 |
| Chiffrement repos | LUKS + NBDE (Clevis/Tang) | natif RHEL 9 | PCI-DSS Req. 3.4 | ADR-011 |
| Monitoring | Prometheus + Grafana + Alertmanager | derniere stable | Standard communaute, open-source | ADR-017 |
| Monitoring agent | jmx_exporter + Node Exporter | derniere stable | Metriques JMX + OS | ADR-017 |
| Sauvegarde | Medusa (K8ssandra) | derniere stable | Deduplication SSTable, restauration orchestree | ADR-018 |
| Durcissement | CIS Benchmark RHEL 9 L2 | — | PCI-DSS Req. 2 | ADR-010 |
| Authentification | PasswordAuthenticator (initial) | — | Migration mTLS planifiee H+6 | ADR-006 |
| Autorisation | CassandraAuthorizer + CIDRAuthorizer + DDM | — | Defense en profondeur | ADR-009 |

### 16.3 Etat de validation

- **Dernier verdict reviewer :** REFUSE
- **Bloqueurs :** R-001 (Critique), R-002 a R-012 (Eleves) — 12 risques non couverts
- **Conditions :** 19 actions du plan en 3 phases (voir section 15)
- **Date de revue :** 2026-06-11
- **Prochaine action :** resolution des actions P1 (phase 1) puis nouvelle revue G0/G2/G3/G4

### 16.4 Sources et preuves

| Source | URL / Reference |
|--------|-----------------|
| Documentation officielle Apache Cassandra 5.0 — Installing | https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html |
| Documentation officielle Cassandra 5.0 — Production Recommendations | https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html |
| Documentation officielle Cassandra 5.0 — Security | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html |
| Documentation officielle Cassandra 5.0 — Hardware | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/hardware.html |
| Documentation officielle Cassandra 5.0 — New Features | https://cassandra.apache.org/doc/5.0/cassandra/new/index.html |
| Documentation officielle Cassandra 5.0 — Compaction | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/compaction/index.html |
| Documentation officielle Cassandra 5.0 — SAI | https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/indexing/sai/sai-concepts.html |
| Documentation officielle Cassandra 5.0 — Audit Logging | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/auditlogging.html |
| Documentation officielle Cassandra 5.0 — Dynamic Data Masking | https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/dynamic-data-masking.html |
| Documentation officielle Cassandra 5.0 — Backups | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/backups.html |
| Documentation officielle Cassandra 5.0 — Snitches | https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/snitch.html |
| Medusa (K8ssandra) — GitHub | https://github.com/thelastpickle/cassandra-medusa |
| RGPD — Reglement (UE) 2016/679 | Referentiel |
| PCI-DSS v4.0 | Referentiel |
| ISO/IEC 27001:2022 | Referentiel |
