# ADR-019 : CQRS — Sélectif (4 domaines)

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, leads techniques
- **Catégorie** : Architecture de données

---

## Contexte

Certains domaines présentent une asymétrie forte entre les patterns de lecture (haute fréquence, agrégations complexes) et d'écriture (transactionnel ACID). Le pattern CQRS (Command Query Responsibility Segregation) permet d'optimiser chaque côté indépendamment. L'Event Sourcing (ES) est un pattern complémentaire mais complexe qui doit être évalué séparément.

## Décision

Appliquer le **CQRS sélectif** (sans Event Sourcing global) sur **4 domaines** :

| Domaine | CQRS | Justification |
|---------|------|---------------|
| **Reporting** | Oui | Agrégations cross-domaine, base de lecture dénormalisée (TimescaleDB) alimentée par Kafka |
| **Paiements** | Oui | Fort volume de lectures (historique, recherche), écriture transactionnelle séparée |
| **Comptes** | Oui | Consultation de solde (lecture haute fréquence) vs opérations comptables (écriture) |
| **Audit** | Oui | Append-only en écriture, requêtes complexes en lecture (investigations, conformité) |

Les 5 autres domaines (KYC/AML, Crédits, Virements, Notification, Référentiel Client) restent en modèle CRUD classique.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Full Event Sourcing | Kafka source de vérité, reconstitution par projection | 2,80 |
| **B — CQRS sélectif** | Séparation commandes/queries sur 4 domaines ciblés | **4,20** |
| C — Pas de CQRS | Modèle CRUD unique partout | 3,50 |

## Justification

- **Bénéfice ciblé** : CQRS apporte un gain mesurable uniquement là où l'asymétrie lecture/écriture le justifie.
- **Migration incrémentale** : CQRS ajouté domaine par domaine, pas de refonte globale.
- **Pas d'Event Sourcing** : complexité disproportionnée (event versioning, snapshots, upcasting) pour le contexte de migration. Kafka comme transport, pas comme source de vérité.
- **Performance** : modèles de lecture dénormalisés, requêtes rapides sans jointures cross-domain.

## Conséquences

- Eventual consistency entre le modèle d'écriture et le modèle de lecture (latence cible < 2 secondes pour le solde de compte).
- Monitoring du consumer lag Kafka obligatoire.
- Modèle de lecture (read DB) alimenté par des consumers Kafka dédiés.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Décalage lecture/écriture perçu par les utilisateurs | Moyenne | Moyen | Latence cible < 2s, monitoring consumer lag, notification UI si décalage |
| Complexité maintenance 2 modèles (read + write) | Moyenne | Moyen | Convention stricte, tests d'intégration, documentation |
| Tentation d'étendre CQRS à tous les domaines | Faible | Moyen | Critères objectifs d'adoption, revue d'architecture |
