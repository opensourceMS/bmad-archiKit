---
title: "ADR-001 — Topologie du cluster Cassandra"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-001 : Topologie du cluster Cassandra

## Statut

Propose

## Contexte

Le cluster Apache Cassandra 5.0 comprend 5+ noeuds deployes sur RHEL 9 en infrastructure on-premise. La topologie definit l'organisation des noeuds en datacenters logiques et racks. La documentation officielle Cassandra 5.0 (F-006) indique que la configuration des racks est **definitive** : un changement apres provisionnement n'est pas supporte et peut entrainer une perte de donnees. Ce choix est donc irreversible.

Le GossipingPropertyFileSnitch est impose pour les deploiements on-premise (F-007). Le cluster est deploye dans un seul datacenter logique (H-007).

## Drivers de decision

- HA obligatoire (C-004) — tolerance a la perte d'au moins un noeud
- Conformite PCI-DSS (C-006) — isolation physique des repliques
- Irreversibilite du choix de racks (F-006)
- Configuration rack definitive des le jour 1

## Hypotheses et contraintes

- H-007 : Cluster dans un seul datacenter logique — a confirmer
- H-008 : Equipes d'exploitation competentes ou a former
- C-004 : HA obligatoire — bloquant
- C-006 : PCI-DSS — isolation exigee
- Q-015 : Infrastructure physique (baies, alimentations, switches) — OUVERT, bloquant

## Options considerees

### Option A : Single-rack (1 DC, 1 rack, 5+ noeuds)
Configuration identique pour tous les noeuds. Distribution uniforme des tokens. Simplicite maximale. Aucune protection contre les pannes correlees physiques. Non conforme aux recommandations officielles.

### Option B : Multi-rack (1 DC, 3 racks, 5+ noeuds)
Repartition 2-2-1 sur 3 racks. Avec RF=3, chaque rack recoit exactement une replique. Resilience aux pannes de rack complet. Configuration differenciee par noeud. Conforme aux recommandations officielles. Desequilibre 2-2-1 corrigeable avec un 6e noeud.

## Decision

**Option B — Multi-rack (1 DC, 3 racks)** est recommandee.

La resilience aux pannes correlees (score +3 sur l'axe resilience, poids 5) est le facteur determinant dans un contexte de HA obligatoire et de conformite PCI-DSS. Le desequilibre 2-2-1 est un compromis acceptable pour le demarrage.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-solution.md` — section CH-001

Score : A = 96/135, B = **100/135**

## Consequences

### Positives
- Resilience aux pannes de baie, alimentation ou switch
- Conforme PCI-DSS et recommandations officielles Cassandra
- Fondation prete pour extension multi-DC future

### Negatives
- Configuration differenciee par noeud (fichier cassandra-rackdc.properties specifique)
- Desequilibre 2-2-1 avec 5 noeuds — hotspot potentiel sur le rack a 1 noeud
- Dependance a l'existence de 3 domaines de panne physiques (Q-015)

### Neutres
- Ajout d'un 6e noeud recommande a court terme pour equilibrer (2-2-2)
- Automatisation (Ansible/Puppet) necessaire pour les configurations differenciees

## Evaluation des attributs qualite

| Axe | Impact |
|-----|--------|
| Securite | Positif — isolation physique des repliques |
| Exploitation | Negatif — complexite de configuration accrue |
| Performance | Neutre a legerement negatif (desequilibre 2-2-1) |
| Cout | Negatif — exige 3 domaines de panne physiques |
| Scalabilite | Positif — fondation multi-DC |
| Resilience | Fortement positif — tolerance panne de rack |
| Maintenabilite | Negatif — rolling restart doit respecter l'ordre des racks |

## Risques associes

- **R-SOL-001** (Elevee, ouvert) : Infrastructure physique non confirmee. Si Q-015 revele l'absence de 3 domaines de panne, le benefice de l'option B est annule.
- **R-SOL-007** (Faible) : Desequilibre rack 2-2-1 avec 5 noeuds.

## Conditions de validation

1. Confirmation Q-015 : existence de 3 domaines de panne physiques distincts (baies, alimentations, switches)
2. Plan de formation exploitation si equipes non expertes (H-008)
3. Runbook de deploiement avec fichiers cassandra-rackdc.properties par noeud

## Reversibilite

**IRREVERSIBLE.** Aucune migration single-rack vers multi-rack ou vice-versa n'est supportee apres provisionnement. Le cout de reversibilite est la reconstruction complete du cluster. Ce choix doit etre valide avant le premier demarrage.
