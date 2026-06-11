---
title: "ADR-021 — Partitionnement"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-021 : Partitionnement

## Statut

Propose

## Contexte

Le partitioner determine la distribution des donnees sur les noeuds. Ce choix est **irreversible** : changer de partitioner necessite une migration complete. Murmur3Partitioner est le defaut depuis Cassandra 1.2, et le pre-requis pour SAI.

## Drivers de decision

- Pre-requis SAI (ADR-020)
- Standard industrie depuis Cassandra 1.2
- Distribution uniforme des donnees
- Choix irreversible

## Hypotheses et contraintes

### Hypotheses
- H-INF-003 : Noeuds homogenes — Murmur3Partitioner distribue uniformement les tokens, ce qui suppose des noeuds de capacite identique

### Contraintes
- C-002 : Apache Cassandra 5.0 impose — Murmur3Partitioner est le defaut et le prerequis pour SAI (ADR-020)

## Options considerees

### Option A : Murmur3Partitioner — defaut, rapide, supporte SAI. Score quasi-parfait.
### Option B : RandomPartitioner — legacy, MD5 plus lent, incompatible SAI.

## Decision

**Option A — Murmur3Partitioner.** Score 137/140 soit 98%. Choix evident.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-donnees.md` — section CH-DAT-005

## Consequences

### Positives
- Distribution uniforme des donnees
- Pre-requis SAI satisfait
- Compatibilite totale avec tous les outils et drivers

### Negatives
- Aucune negative identifiee

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-010 | Patterns d'acces non definis — une mauvaise conception des cles de partition entrainera des hotspots meme avec Murmur3 | Quasi-certain | Majeur | Elevee | Definir les patterns d'acces et revoir le modele de donnees avec un expert Cassandra |

## Conditions de validation

Aucune condition bloquante.

## Reversibilite

**IRREVERSIBLE.** Changement de partitioner = migration complete des donnees (dump + rechargement). Pour un nouveau projet sans donnees existantes, ce n'est pas un probleme.
