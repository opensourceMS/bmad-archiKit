# ADR-020 : Data governance — OpenMetadata + crypto-shredding

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DPO, RSSI
- **Catégorie** : Architecture de données / Conformité

---

## Contexte

Le passage au Database per Service multiplie les points de stockage de données personnelles (PII). Le droit à l'oubli RGPD (Art. 17) devient un processus distribué. La conformité PCI-DSS exige l'identification et la classification des données du CDE. DORA impose une cartographie des actifs ICT. Les événements Kafka sont immuables, rendant la suppression de données personnelles techniquement complexe.

## Décision

Adopter **OpenMetadata** comme catalogue de données centralisé avec :
- **Catalogue et lineage automatisés** depuis les schémas PostgreSQL, topics Kafka et jobs
- **Classification automatique** des données (tags PII, CDE, RGPD)
- **Data quality rules** (complétude, unicité, fraîcheur)
- **Droit à l'oubli distribué** orchestré par une **Saga Temporal** interrogeant OpenMetadata pour identifier les services détenant des données du client
- **Crypto-shredding** pour les événements Kafka : chiffrement des données PII avec une clé par client, suppression de la clé = suppression effective des données

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Catalogue centralisé (OpenMetadata)** | Catalogue fédéré, lineage auto, RGPD orchestré | **4,10** |
| B — Data Mesh (governance décentralisée) | Chaque domaine responsable de ses données | 2,95 |
| C — Governance manuelle | Documentation Confluence, cartographie Excel | 1,90 |

## Justification

- **Conformité RGPD auditable** : cartographie automatisée des données personnelles par service, lineage traçable, droit à l'oubli orchestré et prouvable.
- **PCI-DSS** : identification et classification automatiques des données CDE.
- **Crypto-shredding Kafka** : seule solution viable pour le droit à l'oubli sur des topics Kafka à rétention longue (suppression de la clé de chiffrement rend les données illisibles).
- **Responsabilités hybrides** : catalogue centralisé (OpenMetadata) + ownership des données par domaine (emprunt au Data Mesh).

**Processus droit à l'oubli** :
1. Demande d'effacement (DPO/API)
2. Saga Temporal interroge OpenMetadata → liste des services détenant des données client X
3. Appel API d'effacement/pseudonymisation par service
4. Traitement des rétentions légales (transactions < 10 ans → pseudonymisation)
5. Suppression de la clé crypto-shredding (événements Kafka)
6. Certificat d'effacement généré

## Conséquences

- OpenMetadata à déployer et opérer (PostgreSQL, Elasticsearch).
- Chaque service doit implémenter une API d'effacement/pseudonymisation.
- Architecture de crypto-shredding à implémenter dans les producteurs Kafka (chiffrement PII avec clé client via Vault).
- Data stewards désignés par domaine.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Crypto-shredding complexe à implémenter | Élevée | Moyen | Bibliothèque partagée de chiffrement, intégration Vault Transit engine |
| Données PII oubliées dans un service | Moyenne | Élevé | Classification automatique OpenMetadata, audits réguliers, tests du processus d'effacement |
| Rétentions légales vs droit à l'oubli (conflit) | Moyenne | Moyen | Matrice rétention/effacement validée par le DPO et le juridique |
| OpenMetadata immature vs DataHub | Faible | Faible | Évaluer DataHub en alternative, architecture découplée |
