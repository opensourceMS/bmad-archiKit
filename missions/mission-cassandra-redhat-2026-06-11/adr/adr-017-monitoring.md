---
title: "ADR-017 — Monitoring"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-017 : Monitoring

## Statut

Propose

## Contexte

Le monitoring du cluster Cassandra est critique pour l'exploitation et la conformite PCI-DSS Req. 10 / ISO 27001 A.12.4. Cassandra expose ses metriques JMX nativement. Deux piles comparees : Prometheus+Grafana (standard communaute Cassandra) et Zabbix (standard enterprise on-premise).

## Drivers de decision

- PCI-DSS Req. 10 : surveillance des acces et anomalies
- ISO 27001 A.12.4 : journalisation et monitoring
- Dashboards Cassandra communautaires (Grafana)
- Cout (open-source vs licences)

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former — Prometheus/Grafana/PromQL necessitent une montee en competence si les equipes utilisent actuellement Zabbix
- H-SEC-003 : VLAN dedie pour le cluster Cassandra — le monitoring doit acceder au VLAN de management du cluster

### Contraintes
- C-006 : PCI-DSS Req. 10 — surveillance des acces et detection des anomalies obligatoire
- C-007 : ISO 27001 A.12.4 — journalisation et monitoring obligatoires

## Options considerees

### Option A : Prometheus + Grafana + Alertmanager + jmx_exporter
### Option B : Zabbix + Java Gateway + agents

## Decision

**Option A — Prometheus + Grafana** standard communaute Cassandra.

Meilleurs dashboards Cassandra, jmx_exporter natif, PromQL pour le troubleshooting, open-source. Deploiement hybride Zabbix+Prometheus envisageable si infrastructure Zabbix existante (Q-016).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-infrastructure.md` — section CH-INF-005

## Consequences

### Positives
- Dashboards Cassandra communautaires immediatement disponibles
- jmx_exporter overhead minimal (~2-5% CPU)
- Open-source, cout nul

### Negatives
- Prometheus single-node = SPOF monitoring
- Infrastructure Prometheus/Grafana a deployer

## Risques associes

| ID | Risque | Probabilite | Impact | Criticite | Mitigation |
|----|--------|-------------|--------|-----------|------------|
| R-005 | Competences Cassandra insuffisantes — le monitoring JMX/Prometheus necessite des competences specifiques pour interpreter les metriques Cassandra | Probable | Majeur | Elevee | Formation exploitation incluant le monitoring, runbooks avec seuils d'alerte documentes |

## Conditions de validation

1. Infrastructure de monitoring existante confirmee (Q-016)
2. Si Zabbix existant : evaluation deploiement hybride

## Reversibilite

Migration vers Zabbix possible par ajout agents. Cout : faible (coexistence possible).
