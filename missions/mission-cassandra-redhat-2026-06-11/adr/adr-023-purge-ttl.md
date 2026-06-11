---
title: "ADR-023 — Strategie de purge et TTL"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-023 : Strategie de purge et TTL

## Statut

Propose

## Contexte

La gestion de la duree de vie des donnees est critique pour la conformite RGPD (droit a l'oubli, minimisation) et PCI-DSS (retention limitee des donnees de paiement). Cassandra offre TTL natif et suppression explicite (DELETE). Le parametre gc_grace_seconds controle la retention des tombstones.

## Drivers de decision

- RGPD Art. 17 : droit a l'effacement (DELETE applicatif obligatoire)
- PCI-DSS : retention limitee des donnees de paiement (TTL)
- gc_grace_seconds : protection contre la resurrection de donnees
- Risque de tombstone storm sur suppressions massives

## Hypotheses et contraintes

### Hypotheses
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — les mecanismes de purge (TTL/DELETE) et le gc_grace_seconds doivent etre calibres en fonction de la classification des donnees
- HD-003 : Repair planifie et execute regulierement — prerequis pour eviter la resurrection de donnees supprimees (gc_grace_seconds = 10 jours)

### Contraintes
- C-005 : RGPD Art. 17 — droit a l'effacement obligatoire, seul le DELETE applicatif permet de supprimer les donnees d'un individu sur demande
- C-006 : PCI-DSS — retention limitee des donnees de paiement, TTL natif impose une duree de vie maximale

## Options considerees

### Option A : TTL natif — purge automatique, pas d'intervention applicative. Ideal pour duree de vie fixe.
### Option B : Suppression applicative (CQL DELETE) — seul mecanisme pour le droit a l'oubli RGPD. Risque tombstone storm.

## Decision

**Approche combinee : TTL + DELETE selon le type de donnees.**

| Type de donnees | Mecanisme | Justification |
|----------------|-----------|---------------|
| Sessions, tokens, cache | TTL natif | Purge automatique |
| Donnees de paiement (PCI-DSS) | TTL (default_time_to_live) | Retention automatique |
| Donnees personnelles (RGPD Art. 17) | DELETE applicatif | Droit a l'oubli |
| Logs, metriques | TTL + TWCS | Expiration temporelle |

Configuration gc_grace_seconds : 10 jours (defaut) avec repair hebdomadaire obligatoire.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-donnees.md` — section CH-DAT-007

## Consequences

### Positives
- Couverture RGPD Art. 17 (DELETE) et PCI-DSS retention (TTL)
- Purge automatique sans intervention pour les donnees a duree fixe
- gc_grace_seconds protege contre la resurrection

### Negatives
- DELETE genere des tombstones impactant les lectures
- Risque de tombstone storm sur suppressions massives
- Logique de retention applicative a developper et maintenir

## Risques associes

- **RS-004** (Elevee, ouvert) : Droit a l'effacement RGPD — Cassandra ne supporte pas la purge physique immediate.
- **RD-001** (Elevee, ouvert) : Resurrection de donnees si repair non execute avant gc_grace_seconds.

## Conditions de validation

1. Classification des donnees (Q-018) pour associer le bon mecanisme
2. Repair hebdomadaire planifie et monitore
3. Procedure de suppression RGPD validee avec le DPO

## Reversibilite

Totale. TTL et DELETE utilisables en parallele. gc_grace_seconds modifiable via ALTER TABLE sans redemarrage.
