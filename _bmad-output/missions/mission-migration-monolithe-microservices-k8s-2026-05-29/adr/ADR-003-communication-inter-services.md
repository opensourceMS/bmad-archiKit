# ADR-003 : Communication inter-services — Hybride gRPC + Kafka

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture
- **Catégorie** : Architecture d'intégration

---

## Contexte

Les microservices bancaires nécessitent des interactions synchrones (consultation de solde, autorisation de paiement, API DSP2) et asynchrones (notifications, reporting, audit). Le choix du modèle de communication impacte la résilience, la latence et la conformité.

## Décision

Adopter une communication **hybride** :
- **Synchrone (gRPC)** pour les queries de lecture et validations temps réel entre services internes.
- **Synchrone (REST OpenAPI 3.x)** pour les API externes (DSP2, partenaires, portail client).
- **Asynchrone (Kafka)** pour les événements métier, notifications, alimentation du reporting et piste d'audit.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Synchrone pur (REST/gRPC) | Appels directs uniquement | 3,20 |
| B — Asynchrone pur (Kafka) | Communication exclusivement par événements | 3,25 |
| **C — Hybride** | Synchrone pour les queries, asynchrone pour les commandes/événements | **3,60** |

## Justification

- **Latence** : les consultations de solde et autorisations de paiement exigent une réponse < 100 ms, incompatible avec l'eventual consistency.
- **Découplage** : les flux non transactionnels (notifications, reporting, audit) bénéficient du découplage Kafka.
- **Audit trail** : Kafka fournit une piste d'audit native (rétention configurable) conforme DORA Art. 17–23.
- **Performance** : gRPC (Protobuf) est 5–10× plus rapide que REST JSON pour les appels inter-services.

**Règle d'architecture** : tout flux synchrone est protégé par circuit breaker (Resilience4j) + timeout + retry.

## Conséquences

- Deux modèles de communication à maîtriser par les équipes.
- Convention claire nécessaire : liste des flux synchrones autorisés vs asynchrones.
- Tout service expose un contrat OpenAPI pour la documentation, même si la communication interne utilise gRPC.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Abus de flux synchrones (couplage temporel) | Moyenne | Élevé | Revue d'architecture, ADR listant les flux synchrones autorisés |
| Compétences gRPC insuffisantes | Moyenne | Moyen | Formation, démarrage REST puis migration progressive vers gRPC interne |
| Cascading failures sur les appels synchrones | Moyenne | Élevé | Circuit breaker Resilience4j, timeout, retry, fallback |
