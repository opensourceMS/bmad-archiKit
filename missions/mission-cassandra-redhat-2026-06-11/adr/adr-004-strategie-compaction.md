---
title: "ADR-004 — Strategie de compaction"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
consolidation: "Consolide CH-004 (solution) et CH-DAT-003 (donnees)"
---

# ADR-004 : Strategie de compaction

## Statut

Propose

## Contexte

Ce choix consolide CH-004 (architecture solution) et CH-DAT-003 (architecture donnees). La compaction fusionne les SSTables pour supprimer les donnees obsoletes et optimiser les lectures. Cassandra 5.0 introduit UCS (CEP-26) comme nouveau defaut, en complement de STCS, LCS et TWCS. Le choix est par table et modifiable a chaud (ALTER TABLE), mais une recompaction sur 1-10 To est longue.

## Drivers de decision

- Nouveau projet sans donnees existantes — adoption du defaut 5.0 naturelle
- Volumes 1-10 To (C-008) — espace temporaire de compaction critique
- Workload non confirme (Q-011) — besoin de flexibilite
- Coherence operationnelle — une seule strategie simplifie exploitation (H-008)

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former sur Cassandra — une seule strategie simplifie la montee en competence
- H-005 : JVM OpenJDK 17 sera utilisee — les performances de compaction beneficient des optimisations JDK 17

### Contraintes
- C-002 : Apache Cassandra 5.0 impose — UCS est le nouveau defaut de cette version
- C-008 : Volumes 1-10 To — l'espace temporaire de compaction est critique (2x pour STCS, moindre pour UCS)

## Options considerees

### Option A : STCS — historique, write-optimized. Espace temporaire 2x. Maturite maximale.
### Option B : LCS — read-optimized. Amplification ecriture 10-30x. Espace +10% seulement.
### Option C : UCS — nouveau defaut 5.0. Adaptatif lecture/ecriture. Maturite limitee.
### Option D : TWCS — specialiste time-series. Inadapte workload mixte.

## Decision

**Option C — Unified Compaction Strategy (UCS)** est recommandee, avec fallback vers STCS si instabilite constatee.

Score 109/135 soit 81%. Choix strategique pour un nouveau projet Cassandra 5.0 : adopter le defaut de la version installee, beneficier de la flexibilite lecture/ecriture, et simplifier l'exploitation avec une strategie unique.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-solution.md` — section CH-004

## Consequences

### Positives
- Flexibilite ajustable (tiering vs leveling) sans changement de strategie
- Defaut Cassandra 5.0 — beneficiera des efforts de developpement futurs
- Coherence operationnelle : un seul runbook, un seul monitoring

### Negatives
- Maturite limitee (nouveau dans 5.0) — historique de production restreint
- Documentation et communaute plus restreintes que STCS
- Parametrage de la densite cible necessite comprehension du compromis

### Neutres
- TWCS recommandee en complement pour les keyspaces time-series (logs, metriques)

## Risques associes

- **R-SOL-003** (Moyenne) : Maturite limitee UCS — comportement inattendu possible.

## Conditions de validation

1. Tests de charge (cassandra-stress) avant production avec profil de donnees reel
2. Runbook de migration UCS → STCS documente et teste

## Reversibilite

Reversible via ALTER TABLE. La transition declenche une recompaction progressive (I/O-intensive). Cout : moyen (heures a jours selon le volume).
