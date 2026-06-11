---
title: "ADR-002 — Methode d'installation Cassandra"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-002 : Methode d'installation Cassandra

## Statut

Propose

## Contexte

Apache Cassandra 5.0 peut etre installe sur RHEL 9 via trois methodes : package RPM/YUM, tarball binaire ou conteneurisation. RHEL est explicitement liste comme distribution supportee (F-003). La documentation officielle propose la methode YUM pour RHEL (F-002).

## Drivers de decision

- Integration native RHEL 9 (C-001)
- Conformite PCI-DSS/ISO 27001 — tracabilite des mises a jour
- Simplicite d'exploitation pour equipes en montee de competence (H-008)
- Mises a jour de securite gerees

## Hypotheses et contraintes

- C-001 : RHEL 9 impose — bloquant
- C-002 : Apache Cassandra 5.0 impose — bloquant
- H-008 : Competences exploitation a confirmer

## Options considerees

### Option A : Package RPM via depot YUM Apache
Creation automatique utilisateur cassandra, integration systemd/SELinux/firewalld, chemins standards, mises a jour via yum update. Documentation officielle explicite.

### Option B : Installation tarball binaire
Flexibilite totale des chemins, pas de dependance depot, mais aucune integration RHEL native, tout est manuel (systemd, utilisateur, permissions, SELinux).

### Option C : Conteneurisation Docker/Podman
Isolation et reproductibilite, mais surcoute performance (5-15%), non recommande en production sans orchestrateur Kubernetes.

## Decision

**Option A — Package RPM via depot YUM Apache** est recommandee.

Score 133/140 soit 95%, nettement au-dessus des alternatives. L'integration native RHEL 9 est un avantage determinant.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-solution.md` — section CH-002

## Consequences

### Positives
- Integration systemd, SELinux, YUM/DNF native
- Mises a jour gerees et tracables
- Utilisateur de service cree automatiquement (moindre privilege)
- Chemins standards conformes aux bonnes pratiques RHEL

### Negatives
- Dependance au depot Apache (miroir interne recommande pour PCI-DSS)
- Version Java liee au cycle Red Hat pour OpenJDK

### Neutres
- Chemins de donnees configurables dans cassandra.yaml malgre chemins d'installation standard

## Risques associes

- **R-SOL-006** (Faible) : Depot YUM Apache necessite un miroir interne en environnement PCI-DSS.

## Conditions de validation

1. Miroir YUM interne a mettre en place si pas d'acces internet direct (PCI-DSS)
2. Verification de l'acces au depot Apache depuis les noeuds

## Reversibilite

Reversible. Migration vers tarball possible mais operationnellement couteuse (reinstallation, reconfiguration). Cout : faible a moyen.
