# ADR-009 : CDC — Debezium transitoire → Outbox pattern

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DBA
- **Catégorie** : Architecture de données

---

## Contexte

La migration progressive (Strangler Fig Data) nécessite de capturer les changements de la base monolithique pour alimenter les nouveaux microservices via Kafka. La base monolithique contient des procédures stockées et des jobs batch dont les changements ne passent pas par la couche applicative. À terme, chaque microservice doit contrôler le format de ses événements métier.

## Décision

Adopter une stratégie **en deux temps** :
1. **Phase transitoire (M0–M18)** : **Debezium** (log-based CDC) lit les WAL PostgreSQL/Redo Logs Oracle et publie les change events sur Kafka. Capture non-intrusive de tous les changements, y compris procédures stockées et batch.
2. **État cible (M18+)** : **Transactional Outbox Pattern** — chaque microservice écrit l'événement métier dans une table `outbox` dans la même transaction que la mutation, Debezium (ou poller) lit la table outbox et publie sur Kafka.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Debezium (log-based CDC)** | Lecture des WAL, capture non-intrusive | **4,25** |
| B — Oracle GoldenGate | CDC propriétaire Oracle | 3,55 |
| C — Application-level (Outbox) | Événements écrits par l'application | 3,25 |

## Justification

- **Non-intrusivité** (phase transitoire) : Debezium capture les changements sans modification du code legacy, y compris les procédures stockées.
- **Contrôle du format** (cible) : l'Outbox Pattern permet aux développeurs de définir des événements métier riches (vs change events techniques de Debezium).
- **Garantie transactionnelle** : l'événement outbox est écrit dans la même transaction ACID que la donnée métier — pas de dual-write.
- **Coût** : Debezium est open source (Apache 2.0), pas de licence Oracle GoldenGate.

**Point PCI-DSS critique** : `column.exclude.list` dans la configuration Debezium pour exclure PAN, CVV, SSN des flux CDC.

## Conséquences

- Phase transitoire : les change events ont un format technique (before/after) nécessitant des transformations (SMT Debezium).
- Phase cible : chaque service doit implémenter la table outbox et la logique d'écriture transactionnelle.
- Debezium est un composant d'infrastructure à opérer (connecteurs Kafka Connect, monitoring des slots de réplication).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Accumulation de WAL (slot bloqué) → saturation disque | Moyenne | Critique | Monitoring pg_replication_slots, alerting sur le lag, procédure d'urgence |
| Données sensibles dans les flux CDC | Élevée | Critique | column.exclude.list obligatoire, revue sécurité des connecteurs |
| Transition Debezium→Outbox complexe | Moyenne | Moyen | Migration service par service, cohabitation temporaire des deux patterns |
