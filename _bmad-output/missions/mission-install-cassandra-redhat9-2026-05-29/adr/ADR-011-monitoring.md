---
title: "ADR-011 : Monitoring"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-011 : Monitoring

## Contexte

Le cluster Cassandra en environnement industriel nécessite une supervision continue des métriques de performance (latence CQL, compaction, GC JVM, disque, gossip) et des métriques OS. La solution doit fonctionner en air-gapped avec une empreinte infrastructure minimale.

## Décision

Déployer **Prometheus + Grafana + JMX Exporter** pour le monitoring du cluster, avec node_exporter pour les métriques OS.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — Prometheus + Grafana** | Stack légère, standard Cassandra — **retenue** | 129 |
| **B — Zabbix** | Monitoring entreprise, JMX Gateway | 101 |
| **C — Propriétaire** | DataStax Mission Control, etc. | 76 |

## Justification

- **Standard de facto** pour le monitoring Cassandra : dashboards communautaires matures et maintenus.
- **Architecture légère** : un seul serveur (4 vCPU, 16 Go RAM, 500 Go SSD) suffit pour 6 nœuds.
- **JMX Exporter** : agent Java officiel exposant des métriques exhaustives (latence, compaction, GC, threads, pools).
- **Alerting** via Alertmanager (seuils, agrégation, silencing).
- **Rétention locale** des métriques (30-90 jours), pas de dépendance réseau.
- Les solutions propriétaires sont incompatibles avec l'air-gapped (SaaS).
- Si Zabbix est déjà en place chez le client, il peut être utilisé en complément.

## Conséquences

- 1 serveur monitoring dédié (ou mutualisé) à provisionner.
- JMX Exporter (agent Java) déployé sur chaque nœud Cassandra (port 9103).
- node_exporter déployé sur chaque nœud pour les métriques OS (CPU, RAM, réseau, NTP skew).
- Dashboards Grafana à importer ou construire.
- Métriques critiques à configurer : ReadLatency/WriteLatency p99, PendingCompactions, GCPauseMillis, utilisation disque, DownEndpoints, NTP skew.

## Risques associés

- **[INFRA-ALERTE-06]** Le JMX Exporter en mode agent Java consomme de la mémoire dans la JVM Cassandra (+256 Mo). Dimensionner la heap en conséquence.
- **[SEC-ALERTE-07]** JMX (port 7199) donne un accès administratif complet. Restreindre à `LOCAL_JMX=yes` ou activer l'authentification JMX + SSL.
