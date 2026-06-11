---
title: "ADR-020 — Indexation"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-020 : Indexation

## Statut

Propose

## Contexte

Cassandra 5.0 introduit SAI (Storage Attached Index, CEP-7), qui remplace les index secondaires classiques (2i) comme mecanisme recommande. Les vues materialisees restent experimentales. La modelisation query-driven est la best practice fondamentale de Cassandra.

## Drivers de decision

- Performance : requetes par cle de partition = optimales
- SAI integre au moteur de stockage (zero-copy streaming)
- Vues materialisees experimentales — exclues
- Patterns d'acces applicatifs non definis (Q-019)

## Hypotheses et contraintes

### Hypotheses
- H-005 : JVM OpenJDK 17 — SAI beneficie des optimisations JDK 17 pour les operations de lecture
- H-008 : Equipes d'exploitation competentes ou a former — la modelisation query-driven et l'utilisation de SAI necessitent une comprehension du modele de donnees Cassandra

### Contraintes
- C-002 : Apache Cassandra 5.0 impose — SAI est le mecanisme d'indexation recommande de cette version (CEP-7)
- C-008 : Volumes 1-10 To — les index SAI doivent etre dimensionnes pour ces volumes

## Options considerees

### Option A : SAI — nouveau 5.0, integre, zero-copy streaming, recommande.
### Option B : Index secondaire classique (2i) — legacy, scatter-gather, overhead.
### Option C : Vues materialisees — experimental, bugs de coherence. Exclues.
### Option D : Pas d'index (query-driven pur) — performance maximale, modelisation rigide.

## Decision

**Approche hybride : Option D (query-driven) en principal + Option A (SAI) pour les requetes secondaires non couvertes par la cle de partition.**

Score D=126 (meilleur), A=119 (second). La modelisation query-driven reste la best practice. SAI est le complement recommande pour la flexibilite des requetes. Pre-requis : Murmur3Partitioner (ADR-022).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-donnees.md` — section CH-DAT-004

## Consequences

### Positives
- Performance maximale sur les requetes par cle de partition
- SAI pour la flexibilite (ranges, egalite, AND/OR)
- Zero-copy streaming natif pour SAI

### Negatives
- Modelisation query-driven exige une discipline de denormalisation
- SAI toujours plus lent qu'une requete par cle de partition
- Colonnes a indexer non definissables sans patterns d'acces (Q-019)

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-010 | Patterns d'acces applicatifs non definis — les colonnes a indexer via SAI ne peuvent etre choisies sans connaitre les requetes applicatives | Quasi-certain | Majeur | Elevee | Definir les patterns d'acces avec les equipes de developpement avant le LLD |

## Conditions de validation

1. Patterns d'acces applicatifs definis (Q-019) avant choix des colonnes SAI

## Reversibilite

Totale. Index SAI creables/supprimables a chaud via CQL (CREATE/DROP INDEX). La modelisation query-driven est l'approche par defaut.
