---
title: "ADR-007 — Chiffrement inter-noeuds"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-007 : Chiffrement inter-noeuds

## Statut

Propose

## Contexte

Le chiffrement inter-noeuds protege les communications gossip, streaming et replication entre les noeuds. PCI-DSS Req. 4 impose le chiffrement de toutes les transmissions. Le cluster est mono-DC (H-007), donc les options dc et rack n'offrent qu'un chiffrement partiel ou nul.

## Drivers de decision

- PCI-DSS Req. 4.1 : chiffrement obligatoire en transit
- ISO 27001 A.8.24 : cryptographie pour la confidentialite
- RGPD Art. 32 : mesures techniques de protection
- Menaces M-001 (ecoute passive) et M-002 (usurpation de noeud)

## Hypotheses et contraintes

### Hypotheses
- H-007 : Cluster deploye dans un seul datacenter logique — en mono-DC, seule l'option internode_encryption=all fournit un chiffrement effectif
- H-SEC-002 : Processeurs supportent AES-NI — la surcharge TLS 3-10% suppose des instructions AES materielles

### Contraintes
- C-005 : RGPD Art. 32 — mesures techniques de protection obligatoires, incluant le chiffrement en transit
- C-006 : PCI-DSS Req. 4.1 — chiffrement obligatoire de toutes les transmissions de donnees sensibles
- C-007 : ISO 27001 A.8.24 — utilisation de la cryptographie pour la confidentialite des communications

## Options considerees

### Option A : TLS internode_encryption=all — chiffrement total
### Option B : TLS internode_encryption=dc — aucun chiffrement en mono-DC
### Option C : TLS internode_encryption=rack — chiffrement partiel

## Decision

**Option A — TLS internode_encryption=all** obligatoire.

Seule option conforme PCI-DSS Req. 4 en cluster mono-DC. Option B equivalente a aucun chiffrement. Surcharge CPU 3-10% acceptable avec ACCP (Cassandra 5.0). Suite recommandee : TLS 1.3 / AES-256-GCM.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-002

## Consequences

### Positives
- Protection complete contre ecoute passive et usurpation
- Conforme PCI-DSS, ISO 27001, RGPD
- ACCP (defaut Cassandra 5.0) optimise les performances TLS

### Negatives
- Gestion des keystores/truststores sur chaque noeud
- Surcharge CPU 3-10%

## Risques associes

Aucun risque eleve specifique. Monitoring des expirations de certificats necessaire.

## Conditions de validation

1. Certificats generes par une CA commune
2. Hot reloading configure (poll 10 min ou nodetool reloadssl)
3. TLS 1.0 et 1.1 desactives

## Reversibilite

Desactiver le chiffrement est possible mais interdit par PCI-DSS. Reversibilite theorique mais non souhaitable.
