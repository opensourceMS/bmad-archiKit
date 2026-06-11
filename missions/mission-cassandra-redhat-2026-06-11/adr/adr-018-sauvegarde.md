---
title: "ADR-018 — Sauvegarde"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-018 : Sauvegarde

## Statut

Propose

## Contexte

La sauvegarde est critique pour la resilience et la conformite. Cassandra offre nodetool snapshot natif. Medusa (K8ssandra/Spotify) orchestre les sauvegardes de maniere centralisee avec deduplication SSTable. Les solutions enterprise (Commvault, Veeam) necessitent des scripts d'integration.

## Drivers de decision

- HA obligatoire (C-004) — restauration doit etre testee
- PCI-DSS : retention et protection des sauvegardes
- RTO/RPO non confirmes (Q-INF-006) — strategie a valider
- Orchestration centralisee pour 5+ noeuds

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former — Medusa necessite une montee en competence specifique (orchestration sauvegarde/restauration distribuee)
- H-006 : Serveurs equipes de disques SSD dedies — les snapshots Cassandra (nodetool snapshot) sont quasi-instantanes sur SSD grace aux hard links

### Contraintes
- C-004 : HA obligatoire — la restauration doit etre testee et le RTO connu avant mise en production
- C-006 : PCI-DSS Req. 10.7 — tests de restauration reguliers exiges
- C-007 : ISO 27001 A.8.13 — sauvegarde des informations documentee et testee

## Options considerees

### Option A : nodetool snapshot + scripts. Simple mais non centralise, scripts custom.
### Option B : Medusa. Centralise, deduplication, verification, open-source.
### Option C : Solution enterprise. GUI centralisee mais scripts d'integration a developper.

## Decision

**Option B — Medusa** avec backend SFTP vers serveur de sauvegarde on-premise.

Score 108/135 soit 80%. Meilleure integration Cassandra native, orchestration centralisee, deduplication SSTable, open-source.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-006

## Consequences

### Positives
- Orchestration centralisee (medusa backup / medusa restore-cluster)
- Deduplication SSTable reduit le volume de transfert
- Verification d'integrite integree (medusa verify)
- Open-source (Apache 2.0)

### Negatives
- Dependance a un outil tiers (K8ssandra)
- Backend de stockage a provisionner (SFTP)

## Risques associes

- **RI-005** (Elevee, ouvert) : Test de restauration non planifie avant production.

## Conditions de validation

1. Test de restauration complet (medusa restore-cluster) avant production
2. Definition RTO/RPO (Q-INF-006)
3. Infrastructure de sauvegarde existante confirmee (Q-INF-005)

## Reversibilite

Migration vers scripts nodetool ou solution enterprise possible. Cout : faible (les sauvegardes existantes restent accessibles).
