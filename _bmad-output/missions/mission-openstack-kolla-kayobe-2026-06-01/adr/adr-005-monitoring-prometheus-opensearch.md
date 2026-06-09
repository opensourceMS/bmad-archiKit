---
title: "ADR-005 — Choix de Prometheus + Grafana + OpenSearch pour le monitoring"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-005 : Choix de Prometheus + Grafana + OpenSearch pour le monitoring

## Statut
Accepté

## Contexte
Un déploiement OpenStack production avec conformité HDS/ISO 27001 exige une supervision temps réel des services (détection d'anomalies, alerting), une journalisation centralisée des accès et des opérations (audit trail), et une capacité de corrélation des événements de sécurité (intégration SIEM). Le choix du stack de monitoring doit satisfaire la souveraineté des données (RGPD — logs et métriques contenant des métadonnées sensibles restent on-premise), tout en minimisant la complexité de déploiement et le coût d'infrastructure.

## Décision
**La stack native Kayobe — Prometheus + Grafana + OpenSearch** — est retenue comme solution de monitoring et d'observabilité. Prometheus assure la collecte de métriques et l'alerting (via Alertmanager), Grafana fournit les dashboards de visualisation, et OpenSearch centralise les logs de tous les services pour l'audit trail et l'analyse forensique. L'ensemble est activé via les flags natifs Kolla-Ansible (`enable_prometheus`, `enable_grafana`, `enable_opensearch`) et colocalisé sur les contrôleurs en configuration production moyenne (21 nœuds).

## Options considérées

| Critère (poids) | Prometheus+Grafana+OpenSearch (Kayobe natif) | ELK/OpenSearch dédié | Solution commerciale (Datadog, etc.) |
|---|---|---|---|
| **Performance** (15%) | 9/10 — Prometheus optimal TSDB | 7/10 — Bon pour logs, moyen pour métriques | 9/10 — Scale illimité |
| **Haute disponibilité** (15%) | 7/10 — HA possible mais à configurer | 8/10 — Cluster HA natif | 10/10 — Géré par le fournisseur |
| **Complexité opérationnelle** (20%) | 8/10 — Natif Kayobe, peu de config | 5/10 — Cluster dédié à gérer | 9/10 — SaaS, rien à gérer |
| **Conformité HDS** (25%) | 8/10 — On-premise, données souveraines | 8/10 — On-premise, audit avancé | 3/10 — Export données, souveraineté |
| **Coût** (15%) | 9/10 — Open source, intégré | 5/10 — Infra dédiée coûteuse | 3/10 — 15-30 K€/an minimum |
| **Compétences équipe** (10%) | 7/10 — Prometheus/Grafana répandu | 6/10 — Expertise OpenSearch spécifique | 8/10 — UI intuitive |
| **Score pondéré** | **8.05** | **6.50** | **5.95** |

## Conséquences

### Positives
- Intégration native Kolla-Ansible/Kayobe — pas d'infrastructure supplémentaire à déployer, exporters Prometheus pour OpenStack/Ceph/OVN déployés automatiquement
- Souveraineté complète des données de monitoring — logs et métriques restent on-premise, conformité RGPD/HDS assurée
- Prometheus ingère 1M+ samples/seconde avec 4-8 Go RAM — performance adaptée au dimensionnement cible
- Alertmanager intégré avec canaux de notification multiples (email, Slack, PagerDuty, webhook ITSM)
- OpenSearch fournit le RBAC, l'audit logging, le chiffrement at-rest et la gestion du cycle de vie des index (ILM) pour la rétention conforme HDS (12 mois minimum)
- Dashboards Grafana communautaires pré-configurés pour OpenStack et Ceph
- Coût nul (100% open source)

### Négatives
- OpenSearch colocalisé sur les contrôleurs nécessite un dimensionnement RAM conséquent (192 Go par contrôleur) — pour un volume de logs >50 Go/jour, des nœuds monitoring dédiés seront nécessaires
- La HA de Prometheus nécessite une configuration additionnelle (Thanos ou Prometheus HA pair) — non native
- Pas de corrélation automatique logs/métriques/traces (APM) comme dans les solutions commerciales

### Neutres
- Compléments recommandés : Thanos pour la rétention long terme des métriques (stockage objet Ceph/RGW), node_exporter/ceph_exporter/openstack-exporter pour la couverture complète
- L'export vers un SIEM d'entreprise (Splunk, QRadar) est possible via Logstash/Data Prepper (syslog, Kafka) — exigence HDS pour les organisations disposant déjà d'un SIEM
- Intégration Zabbix/Centreon possible via les endpoints Prometheus ou agents dédiés

## Références
- Voir [Options solution — §6 Monitoring / Observabilité](../analyses/options-solution.md)
- Voir [Architecture sécurité — §8 Détection et réponse aux incidents](../analyses/securite.md)
- Voir [Architecture intégration — §4 Intégration monitoring SI](../analyses/integration.md)
