# ADR-005 : Transactions distribuées — Saga orchestrée (Temporal)

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, leads techniques
- **Catégorie** : Architecture applicative

---

## Contexte

Le passage à des bases de données par service rend impossible les transactions ACID inter-services. Les flux bancaires critiques (virement SEPA/SWIFT, ouverture de compte, octroi de crédit) impliquent 3–5 services avec des compensations obligatoires en cas d'échec partiel. La conformité DORA (Art. 17–23) exige une traçabilité complète des transactions.

## Décision

Adopter le pattern **Saga orchestrée avec Temporal** pour les flux transactionnels critiques. Les flux non critiques (notifications, reporting, audit) utilisent l'**eventual consistency** (chorégraphie Kafka).

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Saga orchestrée (Temporal)** | Orchestrateur central, compensations explicites | **4,25** |
| B — Two-Phase Commit (2PC/XA) | Commit distribué, coordinateur de transaction | 1,65 |
| C — Eventual consistency pure | Réconciliation asynchrone, pas de coordination | 3,35 |

## Justification

- **Traçabilité réglementaire** : Temporal fournit un workflow complet visible, audit trail natif, preuves d'exécution (DORA Art. 17–23).
- **Compensations explicites** : chaque étape a sa compensation définie et testable (ex. re-crédit du compte en cas d'échec SWIFT).
- **Résilience** : retry durable, replay automatique, tolérance aux pannes.
- **Scalabilité** : Temporal scale horizontalement par sharding de namespaces.

**Classification des flux** :
- Saga : Virement SEPA/SWIFT, ouverture de compte, octroi de crédit
- Synchrone (gRPC) : Paiement CB (latence < 100 ms)
- Eventual consistency : notifications, reporting, audit trail

## Conséquences

- Temporal est un composant d'infrastructure critique à opérer (cluster 3+ replicas, PostgreSQL, Elasticsearch).
- Montée en compétence nécessaire sur le modèle workflow-as-code.
- Les scénarios de compensation doivent être testés en CI (chaos testing).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Temporal = SPOF potentiel | Faible | Critique | Déploiement HA (3 replicas min), persistence PostgreSQL, multi-AZ |
| Montée en compétence Temporal | Moyenne | Moyen | Formation dédiée, POC sur le premier workflow (virement) |
| Latence orchestrateur (~10–50 ms/step) | Faible | Faible | Acceptable pour les flux multi-étapes, paiement CB reste synchrone gRPC |
