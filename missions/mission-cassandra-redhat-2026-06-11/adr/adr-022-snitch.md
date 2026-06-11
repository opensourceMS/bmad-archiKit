---
title: "ADR-022 — Snitch"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-022 : Snitch

## Statut

Propose

## Contexte

Le snitch informe Cassandra de la topologie reseau (DC, racks). La documentation officielle recommande explicitement GossipingPropertyFileSnitch pour les deploiements on-premise : « This should be your go-to snitch for production use. » Le changement de topologie de racks apres provisionnement est non supporte.

## Drivers de decision

- Recommandation officielle Cassandra 5.0
- Pre-requis pour NTS (ADR-003) et topologie multi-rack (ADR-001)
- Configuration rack definitive des le jour 1 (F-006)

## Hypotheses et contraintes

### Hypotheses
- H-007 : Cluster dans un seul datacenter logique — GossipingPropertyFileSnitch configure un seul DC avec 3 racks (ADR-001)

### Contraintes
- C-002 : Apache Cassandra 5.0 impose — GossipingPropertyFileSnitch est explicitement recommande pour les deploiements on-premise
- C-004 : HA obligatoire — le snitch doit etre compatible avec NTS (ADR-003) et la topologie multi-rack (ADR-001)

## Options considerees

### Option A : GossipingPropertyFileSnitch — recommande, fichier local, propagation Gossip.
### Option B : PropertyFileSnitch — fichier centralise a maintenir sur tous les noeuds.
### Option C : SimpleSnitch — incompatible NTS et HA.

## Decision

**Option A — GossipingPropertyFileSnitch.** Score quasi-maximal (141/145).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-donnees.md` — section CH-DAT-006

## Consequences

### Positives
- Recommandation officielle explicite
- Configuration simple (fichier local par noeud)
- Propagation automatique par Gossip
- Compatible evolution multi-DC

### Negatives
- Aucune negative significative

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-006 | Topologie de racks non definie — les racks configures dans cassandra-rackdc.properties doivent correspondre a des domaines de panne physiques reels (Q-015) | Probable | Critique | Elevee | Audit infrastructure physique avant le premier demarrage du cluster |

## Alerte critique

Les racks doivent etre configures correctement AVANT le premier demarrage du cluster. La documentation officielle avertit : changement de racks apres provisionnement = processus non supporte, risque de perte de donnees.

## Conditions de validation

1. Topologie de racks definie (Q-015) AVANT premier demarrage

## Reversibilite

Le changement de snitch est possible (rolling restart). Le changement de topologie de racks est **IRREVERSIBLE**.
