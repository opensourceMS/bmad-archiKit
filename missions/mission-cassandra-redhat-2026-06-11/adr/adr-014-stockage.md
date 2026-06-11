---
title: "ADR-014 — Stockage"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-014 : Stockage

## Statut

Propose

## Contexte

Cassandra est I/O-intensive. La documentation officielle recommande JBOD/RAID0, deconseille explicitement SAN/NAS (antipattern documente). Le commitlog doit etre sur un disque physique separe des donnees.

## Drivers de decision

- Recommandation officielle Cassandra : JBOD, pas de SAN
- Separation commitlog/donnees recommandee (F-INF-002)
- Read-ahead 4 KB pour SSD (F-INF-003)
- Performance I/O critique pour latence

## Hypotheses et contraintes

### Hypotheses
- H-006 : Serveurs equipes de disques SSD dedies — le choix NVMe suppose des serveurs avec slots NVMe disponibles
- H-SEC-002 : Processeurs supportent AES-NI — le chiffrement LUKS au repos (ADR-011) sur les volumes NVMe suppose AES-NI

### Contraintes
- C-003 : Infrastructure on-premise — les disques NVMe doivent etre disponibles dans le datacenter du client
- C-008 : Volumes 1-10 To — avec RF=3, 2x NVMe 3.84 To par noeud couvrent le stockage pour le profil equilibre

## Options considerees

### Option A : SSD NVMe local JBOD + commitlog NVMe dedie. Latence ~100 us, 3-7 Go/s.
### Option B : SSD SAS 12 Gbps JBOD + commitlog SAS dedie. Latence ~500 us, ~500 Mo/s.
### Option C : SAN. Antipattern documente. Latence reseau additionnelle. SPOF.

## Decision

**Option A — SSD NVMe local JBOD + commitlog NVMe dedie.** Standard industrie pour Cassandra haute performance. Option C (SAN) formellement rejetee.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-002

## Consequences

### Positives
- Latence I/O optimale (100 us NVMe)
- Pas de contention reseau ni de SPOF SAN
- Conforme recommandations officielles

### Negatives
- Cout NVMe superieur au SAS
- Disque commitlog dedie = cout additionnel par noeud

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-004 | Budget non confirme — NVMe significativement plus couteux que SAS, option B (SAS) viable si budget contraint | Probable | Majeur | Elevee | Soumettre estimation TCO au sponsor, proposer SAS en alternative |

## Conditions de validation

1. Disponibilite de serveurs avec slots NVMe dans le datacenter
2. Budget valide pour NVMe (Q-013). Si contraint : option B (SAS) viable.

## Reversibilite

Migration NVMe → SAS ou inverse possible par remplacement physique + streaming Cassandra. Cout : eleve (remplacement materiel).
