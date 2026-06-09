# ADR-008 : Event backbone — Kafka multi-topic + Strimzi

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE
- **Catégorie** : Architecture d'intégration / Infrastructure

---

## Contexte

Le passage d'une architecture synchrone à une architecture event-driven nécessite un backbone événementiel fiable, scalable et auditable. Le choix du pattern de topics Kafka conditionne la gouvernance des événements, la scalabilité par domaine et la conformité (piste d'audit DORA). Le choix de l'opérateur Kafka impacte l'intégration Kubernetes et la souveraineté.

## Décision

Adopter **Kafka multi-topic par domaine** avec **Event Store sélectif** sur les domaines critiques, déployé via **Strimzi** (opérateur Kubernetes natif) + Schema Registry OSS (Apicurio ou Confluent OSS).

Convention de nommage : `<domaine>.<entité>.<événement>` (ex. `paiements.transaction.créée`).

## Options considérées — Pattern de topics

| Option | Description | Score |
|--------|-------------|-------|
| A — Multi-topic par domaine | Topics dédiés par bounded context | 7,00 |
| B — Topic unique (event bus) | Un seul topic partagé | 4,05 |
| **C — Multi-topic + Event Store sélectif** | Multi-topic + rétention longue sur domaines critiques | **7,80** |

## Options considérées — Opérateur Kafka

| Option | Description | Score |
|--------|-------------|-------|
| A — Confluent Platform | Distribution commerciale complète | 3,30 |
| **B — Strimzi** | Opérateur K8s natif, open source | **4,15** |
| C — Amazon MSK | Kafka managé AWS | 2,75 |

## Justification

- **Isolation des domaines** : chaque équipe gère ses topics, ses schémas et sa rétention.
- **Audit trail DORA** : Event Store sélectif sur Paiements, Virements, KYC/AML, Comptes — historique complet des changements d'état.
- **Scalabilité** : partitionnement adapté au volume de chaque domaine.
- **Strimzi** : Kubernetes-native (CRDs pour topics, utilisateurs, connecteurs), GitOps via ArgoCD, souveraineté totale (pas de tiers ICT), coût open source.

**Dimensionnement prod** : 3 brokers (1/AZ), 4 CPU / 16 GB RAM / 500 GB SSD, replication.factor=3, min.insync.replicas=2, acks=all.

## Conséquences

- Prolifération de topics (50–200) nécessitant une gouvernance stricte (convention de nommage, Schema Registry obligatoire, lifecycle policy).
- Schema Registry à opérer en complément de Kafka.
- Expertise Kafka opérationnelle requise (tuning, monitoring, partition rebalancing).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Prolifération ingérable de topics | Moyenne | Moyen | Convention de nommage stricte, topic lifecycle policy, revue trimestrielle |
| Incompatibilité de schémas entre producteurs/consommateurs | Moyenne | Élevé | Schema Registry obligatoire, compatibility mode BACKWARD |
| Strimzi / Apicurio moins matures que Confluent | Faible | Moyen | Tests de charge, POC sur domaine Notification, fallback Confluent OSS |
