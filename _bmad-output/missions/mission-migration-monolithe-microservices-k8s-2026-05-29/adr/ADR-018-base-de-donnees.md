# ADR-018 : Base de données — PostgreSQL + TimescaleDB

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DBA
- **Catégorie** : Architecture de données

---

## Contexte

Chaque microservice dispose de sa propre base de données (cf. ADR-004). Le choix technologique impacte la complexité opérationnelle (DBA, backup, monitoring), la conformité PCI-DSS (chiffrement, audit) et les performances. L'équipe est en montée de compétences microservices et ajoute déjà Kafka, Temporal, Istio et K8s à sa stack.

## Décision

Adopter **PostgreSQL 16 partout** comme base de données unique pour tous les microservices, avec **TimescaleDB** (extension PostgreSQL) pour les domaines Reporting et Audit (séries temporelles).

**Redis** autorisé uniquement comme cache distribué et session store, hors périmètre CDE PCI-DSS.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — PostgreSQL partout** | Une seule technologie de base de données | **4,20** |
| B — Polyglot persistence | PostgreSQL + MongoDB + Redis + Elasticsearch | 2,65 |
| C — PostgreSQL + TimescaleDB | PostgreSQL + extension séries temporelles | 4,00 |

## Justification

- **Complexité opérationnelle minimale** : une seule technologie = un seul DBA, une seule procédure de backup/restore, un seul monitoring. Critère dominant pour une équipe en transformation.
- **Couverture fonctionnelle** : PostgreSQL couvre le transactionnel (ACID), le documentaire (JSONB + GIN), la recherche full-text (tsvector) et le cache applicatif (Spring Cache + Caffeine).
- **PCI-DSS simplifié** : une seule technologie à certifier dans le CDE (chiffrement TDE, pgAudit).
- **TimescaleDB** : extension PgSQL native, même tooling, requêtes temporelles 10–100× plus rapides (Reporting/Audit).
- **Compétence mutualisée** : expertise PostgreSQL partagée entre toutes les équipes.

**Mapping domaine → technologie** : Comptes, Paiements, Virements, Crédits, KYC/AML, Notification, Référentiel Client → PostgreSQL 16 | Reporting, Audit → PostgreSQL 16 + TimescaleDB.

## Conséquences

- 9 instances PostgreSQL à opérer (une par service). Automatisation via opérateur K8s (CloudNativePG ou Zalando Postgres Operator).
- Pas de MongoDB, pas d'Elasticsearch en base primaire. JSONB et tsvector couvrent les cas d'usage.
- Partitionnement par date recommandé pour les tables à fort volume (Paiements, Audit).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| PostgreSQL JSONB moins performant que MongoDB natif | Faible | Faible | Acceptable — pas de requêtes complexes sur documents imbriqués profonds |
| 9 instances PgSQL = charge opérationnelle | Moyenne | Moyen | Opérateur K8s (CloudNativePG), templates standardisés |
| TimescaleDB Community limité (pas de multi-node) | Faible | Faible | Volume Reporting/Audit gérable en single-node, évaluer si besoin |
