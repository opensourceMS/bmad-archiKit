---
title: "ADR-008 — Chiffrement client-noeud"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-008 : Chiffrement client-noeud

## Statut

Propose

## Contexte

Le chiffrement client-noeud protege les communications CQL entre les applications et le cluster. Sans TLS, les identifiants et donnees transitent en clair. Nouveau projet sans applications existantes a migrer.

## Drivers de decision

- PCI-DSS Req. 4.2.1 : chiffrement obligatoire des transmissions
- PCI-DSS Req. 8.2.1 : protection des identifiants en transit
- Nouveau projet — pas de contrainte de retrocompatibilite

## Hypotheses et contraintes

### Hypotheses
- H-SEC-002 : Processeurs supportent AES-NI — surcharge TLS negligeable avec acceleration materielle
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — le chiffrement client-noeud est obligatoire si des donnees personnelles ou de paiement transitent

### Contraintes
- C-005 : RGPD Art. 32 — chiffrement en transit des donnees personnelles
- C-006 : PCI-DSS Req. 4.2.1 — chiffrement obligatoire des transmissions, Req. 8.2.1 — protection des identifiants en transit

## Options considerees

### Option A : TLS obligatoire (enabled=true, optional=false)
### Option B : TLS optionnel (enabled=true, optional=true)

## Decision

**Option A — TLS obligatoire.**

Conformite PCI-DSS Req. 4. Nouveau projet, pas d'applications existantes a migrer. Suite coherente avec ADR-007 : TLS 1.3 / AES-256-GCM.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-003

## Consequences

### Positives
- Protection complete du canal CQL
- Identifiants chiffres en transit
- Coherence avec le chiffrement inter-noeuds (ADR-007)

### Negatives
- Toutes les applications doivent etre configurees TLS
- cqlsh necessite configuration SSL specifique

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-012 | Conformite PCI-DSS non validable sans politique detaillee — les suites TLS recommandees doivent etre alignees sur la PSSI | Probable | Majeur | Elevee | Obtenir la PSSI et valider les suites TLS avec le RSSI |

## Conditions de validation

1. Configuration TLS documentee pour les drivers CQL (Java, Python)
2. Configuration cqlsh avec SSL documentee dans les runbooks

## Reversibilite

Passage a optional=true possible mais interdit par PCI-DSS. Non recommande.
