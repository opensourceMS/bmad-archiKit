---
title: "ADR-013 — Dimensionnement materiel"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-013 : Dimensionnement materiel

## Statut

Propose

## Contexte

Le dimensionnement des noeuds impacte directement les performances, le cout et l'exploitabilite du cluster. Trois profils compares : I/O intensif (128 Go RAM), equilibre (64 Go RAM), compute intensif (64 coeurs). Volume cible 1-10 To, RF=3.

## Drivers de decision

- Volumes 1-10 To (C-008) — dimensionnement stockage
- Budget non confirme (Q-013)
- Workload non confirme (Q-011) — besoin de polyvalence
- Compactions et repairs doivent etre gerees dans des delais raisonnables

## Hypotheses et contraintes

### Hypotheses
- H-006 : Serveurs equipes de disques SSD dedies — le profil equilibre suppose des NVMe 3.84 To
- H-INF-003 : Noeuds homogenes (memes specifications) — prerequis pour une distribution equilibree des donnees
- H-005 : JVM OpenJDK 17 — le heap Cassandra est calibre pour 16-31 Go, le reste de la RAM sert au cache page OS

### Contraintes
- C-003 : Infrastructure on-premise — dimensionnement a charge du client, lead time serveurs 4-8 semaines
- C-008 : Volumes 1-10 To — avec RF=3, stockage brut 3-30 To reparti sur 5-8 noeuds
- C-004 : HA obligatoire — minimum 5 noeuds pour tolerer la perte d'un noeud avec QUORUM et RF=3

## Options considerees

### Option A : Profil I/O intensif — 128 Go RAM, 4xNVMe 3.84 To. Performances maximales, cout eleve.
### Option B : Profil equilibre — 64 Go RAM, 2xNVMe 3.84 To. Compromis optimal.
### Option C : Profil compute intensif — 64 coeurs, 2xNVMe 1.92 To. Surdimensionne en CPU si workload non write-heavy.

## Decision

**Option B — Profil equilibre** est recommandee.

Score 108/135 soit 80%. Meilleur rapport cout/performance/exploitabilite. Extensible horizontalement (7-8 noeuds pour 10 To).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-001

## Consequences

### Positives
- Compactions et repairs rapides sur volumes moderes
- Cout significativement inferieur au profil I/O intensif
- Extension horizontale naturelle

### Negatives
- Cache page OS limite pour datasets >5 To (48 Go apres heap)
- Peut necessiter 7-8 noeuds pour 10 To

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-003 | SLO de performance non definis — le dimensionnement ne peut etre valide sans latence/debit cibles | Probable | Majeur | Elevee | Definir les SLO avec les equipes applicatives avant G2 |
| R-004 | Budget non confirme — les choix materiels (NVMe vs SAS, 5 vs 8 noeuds) dependent du budget | Probable | Majeur | Elevee | Produire une estimation TCO et la soumettre au sponsor |

## Conditions de validation

1. Confirmation du volume de donnees effectif (C-008 confirme : 1-10 To)
2. Confirmation du budget (Q-013 — OUVERT)
3. Confirmation du pattern lecture/ecriture (Q-011 — OUVERT)

## Reversibilite

Reversible. Ajout de RAM ou de disques possible sur serveurs existants, ou ajout de noeuds au cluster. Cout : moyen.
