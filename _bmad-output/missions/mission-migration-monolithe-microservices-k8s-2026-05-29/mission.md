---
title: "Mission — migration-monolithe-microservices-k8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-orchestrator"
created: 2026-05-29
updated: 2026-05-29
status: draft
agents_actifs:
  - samourai-business-context
  - samourai-existing-system
  - samourai-solution-architect
  - samourai-integration-architect
  - samourai-security-architect
  - samourai-cloud-infra
  - samourai-data-architect
  - samourai-risk-analyst
  - samourai-decision-writer
  - samourai-diagram-writer
  - samourai-dat-writer
  - samourai-hld-writer
  - samourai-lld-writer
  - samourai-cadrage-writer
  - samourai-backlog-writer
  - samourai-transformation-writer
  - samourai-reviewer
mode: autonome
---

# Mission : migration-monolithe-microservices-k8s

## Contexte

Migration d'un monolithe Java (Spring Boot) vers une architecture microservices sur Kubernetes dans le secteur bancaire/finance. Le monolithe existant constitue un legacy fort à interfacer progressivement. L'architecture cible utilise Spring Boot pour les microservices et Apache Kafka pour la communication asynchrone inter-services.

## Technologies cibles

- Java / Spring Boot (microservices)
- Kubernetes (orchestration conteneurs)
- Apache Kafka (event streaming / messaging)
- Docker (conteneurisation)

## Domaine métier

Banque / Finance

## Contraintes

- **Haute disponibilité** : zero downtime, multi-AZ
- **Sécurité renforcée** : chiffrement, conformité bancaire, zero trust
- **Legacy fort** : systèmes existants à conserver et interfacer progressivement
- **Réglementaire** : PCI-DSS, DORA, RGPD

## Agents activés

- samourai-business-context — Analyse du contexte métier bancaire
- samourai-existing-system — Analyse du monolithe existant
- samourai-solution-architect — Options de découpage et patterns microservices
- samourai-integration-architect — Architecture intégration (Kafka, API Gateway, legacy)
- samourai-security-architect — Sécurité Zero Trust, PCI-DSS, mTLS
- samourai-cloud-infra — Infrastructure Kubernetes, CI/CD, monitoring
- samourai-data-architect — Décomposition des données, patterns CQRS/Event Sourcing
- samourai-risk-analyst — Analyse des risques migration
- samourai-decision-writer — ADR et matrices de décision
- samourai-diagram-writer — Diagrammes Mermaid
- samourai-dat-writer — DAT complet
- samourai-hld-writer — High Level Design
- samourai-lld-writer — Low Level Design
- samourai-cadrage-writer — Note de cadrage
- samourai-backlog-writer — Backlog technique
- samourai-transformation-writer — Plan de transformation/migration
- samourai-reviewer — Revue de cohérence

## Livrables attendus

- DAT (Dossier d'Architecture Technique)
- HLD (High Level Design)
- LLD (Low Level Design)
- Note de cadrage
- Backlog technique
- Plan de transformation
