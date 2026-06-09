---
title: "ADR-003 : Stratégie de compaction"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-003 : Stratégie de compaction

## Contexte

Le workload IoT/SCADA est de type time-series : ingestion continue append-only, lectures sur fenêtres temporelles récentes, rétention limitée avec TTL. Le choix de la stratégie de compaction impacte directement les performances d'écriture, la purge des données expirées et l'utilisation de l'espace disque.

## Décision

Utiliser **TimeWindowCompactionStrategy (TWCS)** pour toutes les tables de données time-series.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — STCS** | SizeTieredCompactionStrategy (défaut Cassandra) | 84 |
| **B — LCS** | LeveledCompactionStrategy (read-optimized) | 84 |
| **C — TWCS** | TimeWindowCompactionStrategy — **retenue** | 133 |
| **D — UCS** | UnifiedCompactionStrategy (Cassandra 5.0, nouveau) | 102 |

## Justification

- **Alignement parfait avec le workload** : TWCS crée une SSTable par fenêtre temporelle, optimisant l'écriture séquentielle chronologique.
- **Purge native des TTL** : lorsqu'une fenêtre entière expire, la SSTable est simplement supprimée sans réécriture — efficacité maximale en espace disque et I/O.
- **Performances d'écriture** élevées (pas de compaction inter-fenêtres).
- **Maturité** : TWCS est éprouvée en production pour les workloads time-series depuis Cassandra 3.x.
- UCS (Cassandra 5.0) est prometteuse mais manque de retour d'expérience en production industrielle critique.
- STCS et LCS sont inadaptées : STCS a une amplification d'espace disque excessive ; LCS a une amplification d'écriture incompatible avec un workload write-heavy.

## Conséquences

- Les données doivent être insérées en ordre chronologique approximatif (pas de backfill massif de fenêtres anciennes).
- Le paramétrage `compaction_window_unit` / `compaction_window_size` doit être aligné sur le pattern d'insertion et la granularité de rétention.
- Le TTL doit être homogène au sein d'une table (TTL table-level uniquement, pas de TTL mixte).
- Les tables de metadata (référentiel capteurs) utilisent LCS ou STCS, pas TWCS.

## Risques associés

- **[OPT-ALERTE-01]** Ne jamais mélanger données avec et sans TTL dans une même table TWCS.
- **[OPT-ALERTE-02]** Les écritures hors fenêtre (backfill historique) créent des SSTables dans des fenêtres anciennes non compactées. Prévoir un processus séparé.
- **[DATA-ALERTE-04]** `gc_grace_seconds` doit être inférieur à la taille de la fenêtre de compaction.
