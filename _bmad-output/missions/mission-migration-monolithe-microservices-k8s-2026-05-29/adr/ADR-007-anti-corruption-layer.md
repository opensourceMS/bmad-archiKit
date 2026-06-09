# ADR-007 : Anti-Corruption Layer — ACL par service

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, leads techniques
- **Catégorie** : Architecture d'intégration

---

## Contexte

Pendant la migration Strangler Fig (18–24 mois), les microservices extraits doivent communiquer avec le monolithe résiduel. Sans isolation, le modèle de données legacy contamine les nouveaux services, rendant impossible toute évolution indépendante. L'ACL est un pattern DDD essentiel pour protéger les bounded contexts.

## Décision

Chaque microservice extrait possède son propre **ACL décentralisé**, implémenté comme une couche d'adaptation interne (package `acl/`) qui traduit les modèles du monolithe vers le modèle de domaine du service. Une **bibliothèque partagée légère** (`legacy-adapters-commons`) factorise les mappings génériques.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — ACL par service (décentralisé)** | Chaque service possède son propre ACL | **8,00** |
| B — ACL centralisé (Legacy Bridge) | Service unique de traduction | 5,05 |
| C — Sans ACL | Consommation directe du modèle legacy | 5,30 |

## Justification

- **Autonomie des équipes** : chaque squad contrôle son adaptation, pas de bottleneck organisationnel.
- **Résilience** : pas de SPOF — une panne d'un ACL n'impacte qu'un seul service.
- **Alignement DDD** : chaque bounded context contrôle sa propre traduction de modèle.
- **Suppression progressive naturelle** : l'ACL d'un service est retiré quand le monolithe n'est plus sollicité pour ce domaine.

## Conséquences

- Duplication de code de mapping entre services (acceptable, compensée par la lib partagée).
- Chaque équipe doit comprendre les modèles legacy de son domaine.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Incohérence d'interprétation des données legacy entre services | Moyenne | Moyen | Bibliothèque partagée pour les mappings génériques (devises, dates, identifiants) |
| Effort de développement N ACLs | Moyenne | Moyen | Templates et conventions partagés, revues d'architecture croisées |
