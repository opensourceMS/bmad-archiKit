---
title: "ADR-019 — Niveau de consistance"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-019 : Niveau de consistance

## Statut

Propose

## Contexte

Le niveau de consistance (CL) definit le nombre de repliques necessaires pour valider une operation. Avec RF=3 (ADR-003), les options pertinentes sont QUORUM, LOCAL_QUORUM, ONE et ALL. RGPD/PCI-DSS exigent la coherence forte pour les donnees sensibles.

## Drivers de decision

- RGPD/PCI-DSS : coherence forte pour donnees sensibles (pas de lectures obsoletes)
- HA obligatoire (C-004) — CL=ALL incompatible (zero tolerance pannes)
- Preparation multi-DC (H-007 a confirmer)
- Performance : latence 1-5 ms en LAN acceptable

## Hypotheses et contraintes

### Hypotheses
- H-007 : Cluster dans un seul datacenter logique — LOCAL_QUORUM se comporte comme QUORUM en single-DC, mais prepare l'evolution multi-DC
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — coherence forte obligatoire pour les donnees soumises RGPD/PCI-DSS
- HD-003 : Repair planifie et execute regulierement — prerequis pour garantir la coherence des repliques

### Contraintes
- C-004 : HA obligatoire — CL=ALL incompatible car zero tolerance aux pannes, CL=QUORUM/LOCAL_QUORUM tolere 1 panne
- C-005 : RGPD — coherence forte obligatoire pour eviter les lectures obsoletes de donnees personnelles
- C-006 : PCI-DSS — coherence forte pour les donnees de paiement

## Options considerees

### Option A : QUORUM — coherence forte. R+W=4>RF=3. Tolere 1 panne.
### Option B : LOCAL_QUORUM — identique a QUORUM en single-DC. Prepare multi-DC.
### Option C : ONE (lectures) / QUORUM (ecritures) — eventuellement coherent. Risque RGPD.
### Option D : ALL — coherence maximale. Incompatible HA (C-004).

## Decision

**Option B — LOCAL_QUORUM** en lecture et ecriture.

Score 124/140 soit 89%. Coherence forte identique a QUORUM en single-DC, mais prepare l'evolution multi-DC sans changement applicatif. Option D eliminee (incompatible C-004).

Option C acceptable uniquement pour les keyspaces contenant des donnees non sensibles et non soumises a RGPD/PCI-DSS, si la classification le permet (Q-018).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-donnees.md` — section CH-DAT-002

## Consequences

### Positives
- Coherence forte (R+W>RF)
- Conforme RGPD/PCI-DSS
- Prepare multi-DC sans modification applicative
- Tolere 1 noeud indisponible

### Negatives
- Latence determinee par le 2e noeud le plus rapide
- Perte de 2 noeuds = indisponibilite

### Neutres
- CL configurable par requete cote driver — changement immediat sans impact donnees

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-001 | Classification des donnees non definie — impossible de determiner si un CL differencie par keyspace est necessaire sans classification | Quasi-certain | Critique | Critique | Realiser un atelier de classification avec le RSSI et le DPO avant G2 |
| R-009 | Resurrection de donnees supprimees — un repair non execute avant gc_grace_seconds compromet la coherence | Possible | Majeur | Elevee | Repair hebdomadaire obligatoire, alerte si noeud down > 7 jours |

## Conditions de validation

1. Classification des donnees (Q-018) pour CL differencie eventuel

## Reversibilite

Totale. Le CL est configurable par requete cote client (driver CQL). Changement immediat, sans impact sur les donnees stockees.
