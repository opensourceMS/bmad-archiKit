---
title: "Mission — Installation Cassandra sur Red Hat"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-orchestrator"
created: 2026-06-11
updated: 2026-06-11
status: draft
agents_actifs:
  - samourai-business-context
  - samourai-solution-architect
  - samourai-security-architect
  - samourai-cloud-infra
  - samourai-data-architect
  - samourai-risk-analyst
  - samourai-decision-writer
  - samourai-diagram-writer
  - samourai-dat-writer
  - samourai-architecture-reviewer
  - samourai-security-reviewer
  - samourai-operations-reviewer
  - samourai-reviewer
mode: autonome
---

# Mission — Installation Cassandra sur Red Hat

## Besoin et résultats attendus

Définir l'architecture d'installation d'Apache Cassandra 5.0 sur un cluster de 5+ nœuds Red Hat Enterprise Linux 9, en infrastructure on-premise. Produire un Dossier d'Architecture Technique (DAT) complet couvrant le déploiement, la configuration, la sécurité, la haute disponibilité et l'exploitation.

- **Problème** : Besoin d'une architecture validée pour le déploiement d'un cluster Cassandra 5.0 de production sur infrastructure Red Hat on-premise.
- **Utilisateurs cibles** : INCONNU — à confirmer (Q-010)
- **Valeur attendue** : INCONNU — à confirmer (Q-011)
- **Objectifs mesurables** : INCONNU — à confirmer (Q-011)
- **Critères de succès** : Cluster Cassandra 5.0 opérationnel, hautement disponible, sécurisé et exploitable sur RHEL 9, conforme RGPD/PCI-DSS/ISO 27001.

## Périmètre

### Inclus
- Installation et configuration d'Apache Cassandra 5.0 sur RHEL 9
- Architecture de déploiement cluster de production (5+ nœuds)
- Configuration réseau et stockage on-premise
- Sécurité (authentification, chiffrement inter-nœuds et client, durcissement OS, conformité RGPD/PCI-DSS/ISO 27001)
- Haute disponibilité (HA obligatoire)
- Exploitation (monitoring, sauvegarde, restauration, runbooks)
- Dimensionnement matériel et recommandations réseau
- Volumes de données : 1 à 10 To

### Exclus
- Développement applicatif (modélisation des données métier spécifiques — nouvelles applications à développer)
- Disaster Recovery multi-site (non demandé — HA locale uniquement confirmée)
- Migration de données depuis un système existant (nouveau projet)

### Interfaces et dépendances SI
- Nouvelles applications à développer se connectant au cluster via CQL natif — **CONFIRMÉ** (Q-005)
- Infrastructure réseau on-premise existante — INCONNU — à confirmer
- Système de monitoring existant — INCONNU — à confirmer

## Hypothèses

- H-001 : La version de Red Hat Enterprise Linux est RHEL 9 — **CONFIRMÉ**
- H-002 : La version de Cassandra visée est Apache Cassandra 5.0 — **CONFIRMÉ**
- H-003 : L'infrastructure cible est on-premise — **CONFIRMÉ**
- H-004 : Le cluster comprendra au minimum 5 nœuds de production — **CONFIRMÉ**
- H-005 : La JVM utilisée sera OpenJDK 17 (prérequis Cassandra 5.0) — à vérifier
- H-006 : Les serveurs disposent de disques SSD dédiés pour les données Cassandra — à confirmer
- H-007 : Cluster déployé dans un seul datacenter logique — à confirmer
- H-008 : Équipes d'exploitation compétentes ou à former sur Cassandra — à confirmer

## Contraintes

- C-001 : Système d'exploitation imposé : Red Hat Enterprise Linux 9 — bloquant
- C-002 : Base de données imposée : Apache Cassandra 5.0 — bloquant
- C-003 : Infrastructure on-premise imposée — bloquant
- C-004 : Haute disponibilité obligatoire — bloquant
- C-005 : Conformité RGPD obligatoire — bloquant — **CONFIRMÉ** (Q-012)
- C-006 : Conformité PCI-DSS obligatoire — bloquant — **CONFIRMÉ** (Q-012)
- C-007 : Conformité ISO 27001 obligatoire — bloquant — **CONFIRMÉ** (Q-012)
- C-008 : Volumes de données 1 à 10 To — **CONFIRMÉ** (Q-006)

## Informations manquantes

- Q-001 : ~~Contexte métier~~ — **RÉPONDU** : Nouveau projet
- Q-002 : ~~Taille du cluster~~ — **RÉPONDU** : Cluster 5+ nœuds
- Q-003 : ~~Version RHEL~~ — **RÉPONDU** : RHEL 9
- Q-004 : ~~Version Cassandra~~ — **RÉPONDU** : Cassandra 5.0
- Q-005 : ~~Applications clientes~~ — **RÉPONDU** : Nouvelles applications à développer
- Q-006 : ~~Volumes de données~~ — **RÉPONDU** : Grand (1 - 10 To)
- Q-007 : ~~Infrastructure~~ — **RÉPONDU** : On-premise
- Q-008 : ~~Livrables~~ — **RÉPONDU** : DAT complet
- Q-009 : ~~HA/DR~~ — **RÉPONDU** : HA obligatoire
- Q-010 : Qui sont les utilisateurs/équipes cibles du cluster ? — impact : exploitation — criticité : moyenne — **OUVERT**
- Q-011 : Quels sont les objectifs mesurables et la valeur attendue ? — impact : cadrage — criticité : moyenne — **OUVERT**
- Q-012 : ~~Conformité~~ — **RÉPONDU** : RGPD + PCI-DSS + ISO 27001
- Q-013 : Budget d'investissement et de fonctionnement ? — impact : coût — criticité : faible — **OUVERT**
- Q-014 : Calendrier cible ? — impact : planning — criticité : faible — **OUVERT**

## Niveau de conception

- **HLD attendu** : Oui — composants majeurs, flux, topologie cluster, principes de sécurité et exploitation
- **LLD attendu** : Oui — configurations détaillées, procédures d'installation, dimensionnement, runbooks
- **Frontière HLD/LLD** : HLD = vue composants, topologie, flux, principes ; LLD = configurations cassandra.yaml, scripts, dimensionnement, procédures pas-à-pas
- **DAT** : Assemblage HLD + LLD + ADR en un dossier unique

## Exigences fonctionnelles

- Stockage distribué NoSQL colonnes larges (Cassandra)
- Réplication multi-nœuds avec facteur de réplication configurable
- Accès CQL natif pour les nouvelles applications clientes
- Capacité de stockage 1 à 10 To de données distribuées

## Exigences qualité (sept axes)

| Axe | Exigence |
|-----|----------|
| Sécurité | Authentification, chiffrement TLS inter-nœuds et client-nœud, durcissement RHEL 9, RBAC Cassandra, conformité RGPD/PCI-DSS/ISO 27001 |
| Exploitation | Monitoring (JMX/Prometheus), alerting, sauvegarde/restauration, runbooks d'exploitation |
| Performance | Latence adaptée aux volumes 1-10 To — SLO détaillés à confirmer |
| Coût | On-premise — dimensionnement matériel à optimiser pour 5+ nœuds |
| Scalabilité | Architecture cluster extensible (ajout de nœuds sans interruption), 1-10 To |
| Résilience | HA obligatoire — tolérance à la perte d'au moins un nœud sans perte de données |
| Maintenabilité | Mises à jour rolling, monitoring de santé, gestion des compactions |

## Agents et livrables attendus

### Agents obligatoires (architecture cible)
- `samourai-business-context` — Contexte métier et cadrage G0 — **COMPLÉTÉ (partiel)**
- `samourai-solution-architect` — Options d'architecture (topologie, installation)
- `samourai-security-architect` — Architecture sécurité (RGPD/PCI-DSS/ISO 27001)
- `samourai-cloud-infra` — Architecture infrastructure on-premise
- `samourai-data-architect` — Architecture données Cassandra
- `samourai-risk-analyst` — Analyse des risques
- `samourai-decision-writer` — ADR et matrices de décision
- `samourai-diagram-writer` — Diagrammes d'architecture
- `samourai-dat-writer` — Assemblage du DAT complet

### Reviewers obligatoires
- `samourai-architecture-reviewer` — Revue architecture
- `samourai-security-reviewer` — Revue sécurité
- `samourai-operations-reviewer` — Revue exploitation
- `samourai-reviewer` — Verdict final G4
