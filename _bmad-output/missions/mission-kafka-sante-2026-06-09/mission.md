---
title: "Mission — Kafka Santé Azure"
mission: "mission-kafka-sante-2026-06-09"
agent: "samourai-orchestrator"
created: 2026-06-09
updated: 2026-06-09
status: draft
agents_actifs: [samourai-business-context, samourai-solution-architect, samourai-integration-architect, samourai-security-architect, samourai-cloud-infra, samourai-data-architect, samourai-risk-analyst, samourai-decision-writer, samourai-diagram-writer, samourai-cadrage-writer, samourai-dat-writer, samourai-hld-writer, samourai-lld-writer, samourai-backlog-writer, samourai-transformation-writer, samourai-reviewer]
mode: autonome
diagram_format: drawio
---

# Mission : Plateforme Kafka — Secteur Santé — Cloud Azure

## Contexte

Conception d'une nouvelle plateforme de messaging et streaming basée sur Apache Kafka pour le secteur de la santé, déployée sur Azure. La plateforme doit répondre aux exigences de conformité du domaine santé (HDS, RGPD) et exploiter les services managés Azure (Azure Event Hubs for Kafka, Azure Kubernetes Service, etc.).

## Technologies cibles

- Apache Kafka / Azure Event Hubs for Apache Kafka
- Microsoft Azure (AKS, Azure Event Hubs, Azure Monitor, Azure Key Vault)
- Kafka Connect, Kafka Streams, Schema Registry

## Domaine métier

Santé — données patient, flux de données médicales, interopérabilité HL7/FHIR, conformité HDS/RGPD.

## Contraintes identifiées

- Hébergement HDS (Hébergeur de Données de Santé) obligatoire
- Conformité RGPD pour les données patient
- Haute disponibilité et résilience exigées
- Cloud Azure comme plateforme cible

## Agents activés

1. samourai-business-context — Analyse du contexte métier santé
2. samourai-solution-architect — Options d'architecture Kafka
3. samourai-integration-architect — Flux inter-systèmes et intégration
4. samourai-security-architect — Sécurité HDS/RGPD
5. samourai-cloud-infra — Infrastructure Azure
6. samourai-data-architect — Modèle de données et topics Kafka
7. samourai-risk-analyst — Analyse des risques
8. samourai-decision-writer — ADR et matrices de décision
9. samourai-diagram-writer — Diagrammes d'architecture
10. samourai-cadrage-writer — Note de cadrage
11. samourai-dat-writer — DAT complet
12. samourai-hld-writer — High-Level Design
13. samourai-lld-writer — Low-Level Design
14. samourai-backlog-writer — Backlog technique
15. samourai-transformation-writer — Plan de transformation
16. samourai-reviewer — Revue de cohérence finale

## Livrables attendus

- DAT complet
- HLD (High-Level Design)
- LLD (Low-Level Design)
- Note de cadrage
- Backlog technique
- Plan de transformation
