# ADR-004 : Gestion des données — Database per Service + extraction progressive

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DBA, DPO
- **Catégorie** : Architecture de données

---

## Contexte

Le monolithe bancaire repose sur une God Database (~500 tables, ~200 procédures stockées, schéma Oracle/PostgreSQL unique). Le passage à une architecture microservices impose une stratégie de décomposition de cette base vers un modèle Database per Service, tout en maintenant le zero downtime et la cohérence des données.

## Décision

Adopter le pattern **Database per Service** comme cible, avec une **extraction progressive en 3 phases** (Strangler Fig Data) :

1. **Phase 1 (M0–M6)** : Shared Database — schémas logiquement séparés, Debezium CDC vers Kafka.
2. **Phase 2 (M6–M18)** : Extraction physique domaine par domaine vers des bases PostgreSQL dédiées, CDC bidirectionnel.
3. **Phase 3 (M18+)** : Database per Service complète, procédures stockées réécrites en Java/Spring.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Big Bang split | Découpage simultané de toutes les tables | 1,95 |
| **B — Extraction progressive** | Migration domaine par domaine avec CDC | **3,90** |
| C — Shared DB transitoire (indéfiniment) | Conservation de la base unique | 3,85 |

## Justification

- **Zero downtime** : la migration transparente par domaine évite toute interruption de service.
- **Retour arrière par domaine** : en cas de problème, un seul domaine est impacté.
- **Cohérence transitoire** : le CDC (Debezium) maintient la synchronisation pendant la cohabitation.
- **Alignement cible** : le Database per Service est atteint progressivement sans compromis.

**Ordre de décomposition** : Notification → Audit → KYC/AML → Reporting → Paiements → Virements → Crédits → Référentiel Client → Comptes.

## Conséquences

- Les clés étrangères inter-domaines sont remplacées par des références logiques + validation gRPC + événements Kafka.
- Jobs de réconciliation quotidiens obligatoires pendant la transition.
- Les ~200 procédures stockées Oracle doivent être réécrites (chantier majeur).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Incohérences dual-write pendant les phases 1–2 | Élevée | Élevé | Réconciliation automatisée, monitoring CDC, alerting sur le lag |
| Réécriture des procédures stockées sous-estimée | Élevée | Élevé | Cartographie et planification dédiée, priorisation par criticité |
| Accumulation de WAL Debezium (saturation disque) | Moyenne | Élevé | Monitoring pg_replication_slots, alerting sur le lag |
