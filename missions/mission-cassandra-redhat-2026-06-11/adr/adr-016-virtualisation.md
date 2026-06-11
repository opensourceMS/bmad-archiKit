---
title: "ADR-016 — Virtualisation"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-016 : Virtualisation

## Statut

Propose

## Contexte

Le deploiement peut etre sur bare metal, VMware, KVM ou conteneurs. Cassandra est I/O-intensive et gere elle-meme sa topologie et sa replication. L'overhead de virtualisation (5-15%) impacte directement la latence P99.

## Drivers de decision

- Performance I/O (pas d'overhead hyperviseur)
- HA (C-004) — anti-affinite obligatoire si virtualise
- Conformite PCI-DSS/ISO 27001 — maitrise fine de l'infrastructure
- Pratiques communaute Cassandra (Netflix, Apple, Discord : bare metal)

## Hypotheses et contraintes

### Hypotheses
- H-006 : Serveurs equipes de disques SSD dedies — le bare metal necessite un acces direct NVMe sans couche de virtualisation
- H-008 : Equipes d'exploitation competentes ou a former — l'exploitation bare metal differe de VMware (pas de vMotion, pas de snapshots VM)
- H-INF-003 : Noeuds homogenes — en bare metal, l'uniformite materielle est directement maitrisee

### Contraintes
- C-003 : Infrastructure on-premise — des serveurs physiques dedies doivent etre disponibles dans le datacenter
- C-004 : HA obligatoire — en virtualise, anti-affinite DRS obligatoire pour eviter la colocalisation de noeuds

## Options considerees

### Option A : Bare metal — acces materiel direct, pas d'overhead.
### Option B : VMware vSphere — overhead 5-15%, vCenter, conditions strictes obligatoires.
### Option C : KVM/RHEV — overhead 3-8%, RHV deprecie par Red Hat.
### Option D : Conteneurs — overhead reseau/stockage, non recommande pour production critique.

## Decision

**Option A — Bare metal** recommandee.

Score 110/140 soit 79%. Performances optimales, complexite minimale. VMware acceptable si infrastructure existante, avec conditions obligatoires documentees (anti-affinite DRS, reservations CPU/RAM, pas de vMotion, RDM/passthrough).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-004

## Consequences

### Positives
- Pas d'overhead hyperviseur
- Acces direct NVMe, NUMA awareness JVM native
- Conformite aux pratiques communaute Cassandra

### Negatives
- Provisionnement serveur physique : lead time 4-8 semaines
- Pas de snapshots VM pour rollback
- Firmware BIOS/BMC a maintenir

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-006 | Topologie de racks non definie — en bare metal, la disponibilite de serveurs physiques dans 3 domaines de panne doit etre confirmee (Q-015) | Probable | Critique | Elevee | Audit infrastructure physique avant deploiement |

## Conditions de validation

1. Disponibilite de serveurs physiques dediables (Q-015)
2. Competences exploitation bare metal vs VMware (Q-010, H-008)

## Reversibilite

Migration vers VMware possible par reinstallation Cassandra sur VM + streaming. Cout : eleve (migration complete).
