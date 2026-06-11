---
title: "ADR-015 — Reseau"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-015 : Reseau

## Statut

Propose

## Contexte

Cassandra genere un trafic inter-noeuds significatif (gossip, replication, streaming). La segmentation reseau est exigee par PCI-DSS (Req. 1.3) et ISO 27001. Deux options : 10 Gbps avec VLAN logique ou 25 Gbps avec separation physique.

## Drivers de decision

- PCI-DSS Req. 1.3 : segmentation reseau
- ISO 27001 A.13 : securite des communications
- Streaming 6 To en ~100 min (10G) vs ~40 min (25G)
- Budget non confirme (Q-013)

## Hypotheses et contraintes

### Hypotheses
- H-SEC-003 : VLAN dedie pour le cluster Cassandra — la separation logique VLAN suppose une infrastructure switch L2/L3 avec support VLAN
- H-007 : Cluster dans un seul datacenter logique — le reseau 10 Gbps est dimensionne pour un trafic intra-DC

### Contraintes
- C-003 : Infrastructure on-premise — le reseau existant doit supporter 10 Gbps et VLAN
- C-006 : PCI-DSS Req. 1.3 — segmentation reseau obligatoire entre le cluster et les autres zones
- C-007 : ISO 27001 A.13 — securite des communications

## Options considerees

### Option A : 10 Gbps — bonding LACP, separation logique VLAN (DATA, CLUSTER, MGMT)
### Option B : 25 Gbps — 4 interfaces, separation physique des flux

## Decision

**Option A — 10 Gbps VLAN.**

Score equivalent mais cout nettement inferieur. 10 Gbps suffisant pour 5-8 noeuds avec 1-10 To. Streaming 6 To en ~100 min acceptable.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-003

## Consequences

### Positives
- Cout modere (infrastructure 10 GbE mature)
- Separation VLAN conforme PCI-DSS/ISO 27001
- Bonding LACP = tolerance perte d'un lien

### Negatives
- Streaming plus lent qu'en 25 Gbps
- Bande passante potentiellement limitante au-dela de 20 noeuds

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-016 | Infrastructure reseau non confirmee — si le reseau existant ne supporte que 1 Gbps, le streaming de 6 To par noeud prendrait ~17h | Possible | Modere | Moyenne | Audit reseau avant deploiement, planifier migration 10 Gbps si necessaire |

## Conditions de validation

1. Confirmation infrastructure reseau existante (Q-015)
2. Confirmation SLO de performance (Q-006)

## Reversibilite

Upgrade vers 25 Gbps possible par remplacement cartes et switches. Cout : eleve (materiel reseau).
