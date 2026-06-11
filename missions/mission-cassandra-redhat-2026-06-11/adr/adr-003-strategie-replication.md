---
title: "ADR-003 — Strategie de replication"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
consolidation: "Consolide CH-003 (solution) et CH-DAT-001 (donnees)"
---

# ADR-003 : Strategie de replication

## Statut

Propose

## Contexte

Ce choix consolide CH-003 (architecture solution) et CH-DAT-001 (architecture donnees), tous deux portant sur la strategie de replication. La documentation officielle impose NetworkTopologyStrategy (NTS) pour la production (F-005). Le facteur de replication determine le nombre de copies de chaque donnee, impactant directement la disponibilite, la resilience, la performance et le cout de stockage.

## Drivers de decision

- HA obligatoire (C-004) — tolerance a la perte d'au moins 1 noeud
- Conformite PCI-DSS (C-006) — isolation des repliques par rack
- Volumes 1-10 To (C-008) — cout de stockage proportionnel au RF
- Recommandation officielle production Cassandra 5.0

## Hypotheses et contraintes

### Hypotheses
- H-007 : Cluster deploye dans un seul datacenter logique — a confirmer
- H-INF-003 : Noeuds homogenes (memes specifications) — recommandation Cassandra pour equilibrer la charge des repliques

### Contraintes
- C-004 : Haute disponibilite obligatoire — RF >= 3 minimum pour tolerer la perte d'un noeud avec QUORUM
- C-006 : PCI-DSS — isolation des repliques par rack imposee par la combinaison NTS + multi-rack
- C-008 : Volumes 1-10 To — le stockage brut est proportionnel au RF (3-30 To avec RF=3)

## Options considerees

### Option A : SimpleStrategy RF=3
Explicitement deconseillee en production par la documentation officielle. Pas de conscience rack. Pas d'evolution multi-DC possible.

### Option B : NetworkTopologyStrategy RF=3
Standard industrie. Rack-aware avec GPFS. Tolere 1 panne noeud avec CL=QUORUM. Stockage 3x. Chemin d'evolution multi-DC natif.

### Option C : NetworkTopologyStrategy RF=5
Resilience maximale (tolere 2 pannes). Mais stockage 5x, repair 5x plus couteux, pas de scalabilite horizontale effective avec 5 noeuds.

## Decision

**Option B — NetworkTopologyStrategy RF=3** est recommandee.

Score 128/145 soit 88%. Seule strategie conforme aux recommandations officielles, offrant le meilleur equilibre resilience/cout/scalabilite.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-solution.md` — section CH-003

## Consequences

### Positives
- Conformite recommandations officielles Apache Cassandra 5.0
- Rack-aware : une replique par rack (avec ADR-001 multi-rack)
- Chemin d'evolution multi-DC natif (ALTER KEYSPACE)
- RF=3 = standard industrie, documentation abondante

### Negatives
- Stockage 3x : 3-30 To bruts pour 1-10 To logiques (C-008)
- Latence ecriture : 2 acquittements necessaires en QUORUM

### Neutres
- Repair sur 3 repliques est standard et performant

## Risques associes

- **R-SOL-005** (Moyenne, ouvert) : Budget non confirme (Q-013) pour le cout 3x stockage.

## Conditions de validation

1. Confirmation budget pour le stockage 3x (Q-013)
2. Topologie de racks confirmee (Q-015) pour distribution rack-aware

## Reversibilite

Passage RF=3 → RF=5 possible via ALTER KEYSPACE + repair complet. RF=5 → RF=3 possible via ALTER KEYSPACE + cleanup. Cout : moyen (operation longue mais non destructive).
