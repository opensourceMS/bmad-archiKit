---
title: "Mission — install-cassandra-redhat9"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-orchestrator"
created: 2026-05-29
updated: 2026-05-29
status: draft
agents_actifs:
  - samourai-business-context
  - samourai-solution-architect
  - samourai-security-architect
  - samourai-cloud-infra
  - samourai-data-architect
  - samourai-risk-analyst
  - samourai-decision-writer
  - samourai-diagram-writer
  - samourai-dat-writer
  - samourai-hld-writer
  - samourai-lld-writer
  - samourai-reviewer
mode: guidé
---

# Mission : install-cassandra-redhat9

## Contexte

Installation d'Apache Cassandra sur Red Hat Enterprise Linux 9 dans un contexte industriel. Cluster haute disponibilité avec sécurité renforcée en environnement air-gapped (sans accès Internet).

## Technologies cibles

- Apache Cassandra (dernière version stable)
- Red Hat Enterprise Linux 9
- Infrastructure on-premise / air-gapped

## Domaine métier

Industrie

## Contraintes

- **Haute disponibilité** : cluster multi-nœuds avec réplication
- **Sécurité renforcée** : chiffrement, authentification, conformité
- **Environnement air-gapped** : pas d'accès Internet sur les serveurs

## Agents activés

- samourai-business-context — Analyse du contexte métier (toujours activé)
- samourai-solution-architect — Choix d'architecture Cassandra
- samourai-security-architect — Contraintes sécurité renforcée
- samourai-cloud-infra — Architecture infra on-premise
- samourai-data-architect — Modèle de données Cassandra
- samourai-risk-analyst — Analyse des risques (toujours activé)
- samourai-decision-writer — ADR et matrices de décision
- samourai-diagram-writer — Diagrammes Mermaid (toujours activé)
- samourai-dat-writer — DAT complet
- samourai-hld-writer — High Level Design
- samourai-lld-writer — Low Level Design
- samourai-reviewer — Revue de cohérence (toujours activé)

## Livrables attendus

- DAT (Dossier d'Architecture Technique)
- HLD (High Level Design)
- LLD (Low Level Design)
