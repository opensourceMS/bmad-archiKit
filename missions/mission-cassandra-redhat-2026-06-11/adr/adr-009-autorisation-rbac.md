---
title: "ADR-009 — Autorisation et RBAC"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-009 : Autorisation et RBAC

## Statut

Propose

## Contexte

L'autorisation controle les operations qu'un role peut executer. Cassandra 5.0 offre CassandraAuthorizer (RBAC), CassandraCIDRAuthorizer (filtrage IP, nouveau 5.0) et Dynamic Data Masking (DDM, nouveau 5.0). La conformite PCI-DSS Req. 3.3 (masquage PAN), Req. 7 (moindre privilege) et RGPD Art. 25 (privacy by design) oriente fortement ce choix.

## Drivers de decision

- PCI-DSS Req. 3.3 : masquage du PAN lors de l'affichage
- PCI-DSS Req. 7 : moindre privilege + segmentation
- RGPD Art. 25 : privacy by design (DDM)
- ISO 27001 A.5.15 : controle d'acces multi-couches

## Hypotheses et contraintes

### Hypotheses
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — la classification des donnees (Q-018) determine les colonnes a masquer via DDM
- H-008 : Equipes d'exploitation competentes ou a former — 3 composants d'autorisation a configurer et synchroniser

### Contraintes
- C-005 : RGPD Art. 25 — privacy by design, DDM pour la minimisation des acces aux donnees personnelles
- C-006 : PCI-DSS Req. 3.3 — masquage du PAN obligatoire, Req. 7 — moindre privilege et segmentation
- C-007 : ISO 27001 A.5.15 — controle d'acces multi-couches

## Options considerees

### Option A : CassandraAuthorizer seul
RBAC standard. Moindre privilege couvert. Pas de filtrage IP ni masquage natif.

### Option B : CassandraAuthorizer + CassandraCIDRAuthorizer + DDM
Defense en profondeur : RBAC + filtrage IP + masquage donnees sensibles. Complexite operationnelle accrue mais conformite maximale.

## Decision

**Option B — CassandraAuthorizer + CIDRAuthorizer + DDM** malgre le score legerement inferieur.

Les exigences reglementaires PCI-DSS Req. 3.3 (masquage PAN via DDM) et Req. 7 (segmentation CIDR) sont des exigences bloquantes qui priment sur le score brut.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-004

## Consequences

### Positives
- Defense en profondeur : 3 couches d'autorisation
- PCI-DSS Req. 3.3 couvert nativement par DDM
- Segmentation applicative par IP (CIDR) renforce firewalld

### Negatives
- 3 composants a configurer et synchroniser
- Risque de confusion operationnelle si roles non documentes
- DDM a configurer par colonne — depend de la classification donnees (Q-018)

## Risques associes

- **RS-001** (Elevee, ouvert) : Classification des donnees inconnue (Q-018) — impossible d'identifier les colonnes a masquer via DDM.

## Conditions de validation

1. Classification des donnees (Q-018) pour identifier les colonnes DDM
2. Documentation des roles et permissions dans les runbooks
3. dynamic_data_masking_enabled: true dans cassandra.yaml

## Reversibilite

Reversible. CIDRAuthorizer et DDM peuvent etre desactives independamment. Cout : faible.
