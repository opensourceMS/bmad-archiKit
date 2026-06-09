# ADR-017 : Observabilité — Prometheus + Grafana + Loki + Tempo

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE
- **Catégorie** : Infrastructure

---

## Contexte

L'architecture microservices nécessite une observabilité complète (métriques, logs, traces distribuées) pour le diagnostic, l'alerting et la conformité PCI-DSS Req. 10 (rétention des logs d'audit ≥ 12 mois). La souveraineté des données d'observabilité est critique (logs contenant potentiellement des données sensibles).

## Décision

Adopter la stack **LGTM** (Loki, Grafana, Tempo, Mimir/Prometheus) :
- **Prometheus** (+ Thanos/Mimir pour HA et rétention longue) : métriques
- **Loki** (stockage S3/MinIO) : logs
- **Tempo** (stockage S3/MinIO) : traces distribuées
- **Grafana** : dashboards unifiés, alerting, corrélation logs ↔ traces ↔ métriques
- **OpenTelemetry** : couche d'instrumentation unifiée (SDK + Collector DaemonSet)

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Prometheus + Grafana + Loki + Tempo** | Stack LGTM open source | **4,30** |
| B — Datadog | SaaS tout-en-un | 2,90 |
| C — ELK + Jaeger | Elasticsearch logs + Jaeger traces | 3,15 |

## Justification

- **Souveraineté** : self-hosted, données on-cluster, pas d'exfiltration vers un SaaS US (Datadog). Critique pour PCI-DSS Req. 10 et DORA.
- **Standard K8s** : Prometheus = standard de facto, Istio/Kong/Spring Boot (Micrometer) exportent nativement.
- **OpenTelemetry** : instrumentation unifiée, vendor-agnostic, exportation vers Prometheus/Loki/Tempo.
- **Coût** : open source, uniquement le coût de l'infrastructure de stockage.
- **Corrélation** : Grafana unifie métriques, logs et traces dans une interface unique (Explore).

**Rétention PCI-DSS Req. 10.7** : ≥ 12 mois, dont 3 mois immédiatement disponibles. Backend S3 pour la rétention longue durée.

## Conséquences

- Stack à opérer : Prometheus HA (Thanos/Mimir), Loki cluster mode, Tempo, Grafana.
- Prévoir 1–2 SRE dédiés à l'observabilité.
- Alternative en fallback : Grafana Cloud (SaaS avec options EU data residency).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Charge opérationnelle de la stack LGTM | Élevée | Moyen | Helm charts, opérateurs, SRE dédiés, runbooks |
| Rétention longue durée coûteuse en stockage | Moyenne | Moyen | Backend S3 (coût faible/GB), tiered storage |
| Corrélation logs/traces insuffisante | Faible | Moyen | OpenTelemetry correlation IDs, Grafana Explore |
