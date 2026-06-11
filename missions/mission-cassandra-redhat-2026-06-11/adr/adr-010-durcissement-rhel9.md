---
title: "ADR-010 — Durcissement RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-010 : Durcissement RHEL 9

## Statut

Propose

## Contexte

PCI-DSS Req. 2.2 impose l'application d'une norme de durcissement reconnue. Le CIS Benchmark RHEL 9 niveau 2 est la reference. SELinux en mode Enforcing est necessaire mais un profil custom Cassandra doit etre developpe.

## Drivers de decision

- PCI-DSS Req. 2.2 : norme de durcissement reconnue
- PCI-DSS Req. 1 : firewalld deny-by-default
- ISO 27001 A.8.9 : gestion des configurations securisees
- Processus Cassandra avec acces R/W aux fichiers sensibles

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former — le durcissement CIS L2 et SELinux necessitent des competences specifiques RHEL 9
- H-SEC-002 : Processeurs supportent AES-NI — la surcharge SELinux Enforcing (1-3% CPU) est acceptable sur du materiel recent

### Contraintes
- C-001 : RHEL 9 impose — CIS Benchmark RHEL 9 est la reference de durcissement
- C-006 : PCI-DSS Req. 2.2 — application d'une norme de durcissement reconnue obligatoire, Req. 1 — firewalld deny-by-default
- C-007 : ISO 27001 A.8.9 — gestion des configurations securisees

## Options considerees

### Option A : CIS Benchmark complet niveau 2, approche incrementale
SELinux Enforcing (apres phase Permissive), firewalld, auditd, 200+ controles.

### Option B : Durcissement pragmatique
SELinux Permissive permanent, controles essentiels uniquement.

## Decision

**Option A — CIS L2 incremental** avec 3 phases :
1. Phase 1 (J0) : controles essentiels + SELinux Permissive
2. Phase 2 (J+30) : analyse logs SELinux, profil custom
3. Phase 3 (J+60) : SELinux Enforcing

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-005

## Consequences

### Positives
- Conformite PCI-DSS Req. 2.2 (CIS Benchmark)
- SELinux confine le processus Cassandra
- firewalld deny-by-default + auditd

### Negatives
- Complexite profil SELinux custom
- Surcharge CPU 1-3% avec SELinux Enforcing
- Tests de regression necessaires a chaque mise a jour

## Risques associes

- **RS-003** (Moyenne, en cours) : Profil SELinux custom non disponible.

## Conditions de validation

1. Profil SELinux custom valide en mode Permissive (J+30)
2. Automatisation Ansible du durcissement

## Reversibilite

SELinux peut repasser en Permissive immediatement. Les controles CIS sont individuellement desactivables. Cout : faible.
