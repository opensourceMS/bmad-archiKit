# ADR-002 : Granularité microservices — Fine-grained (9 bounded contexts)

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, leads techniques
- **Catégorie** : Architecture applicative

---

## Contexte

Le monolithe bancaire a été décomposé en 9 bounded contexts DDD : Comptes, Paiements, Virements, Crédits, KYC/AML, Reporting, Notification, Audit, Référentiel Client. Le choix de granularité des microservices impacte l'autonomie des équipes, la complexité opérationnelle et la scalabilité.

## Décision

Adopter une granularité **fine-grained** avec **1 microservice par bounded context** (9 services cibles), avec un démarrage transitoire coarse-grained (regroupements temporaires) pendant la phase de migration.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Fine-grained (9)** | 1 service = 1 bounded context | **3,95** |
| B — Coarse-grained (5–6) | Regroupement par affinité | 3,65 |
| C — Ultra fine-grained (15–20+) | Découpage sub-domaine | 2,65 |

## Justification

- **Alignement DDD** : correspondance 1:1 avec les bounded contexts, frontières métier claires.
- **Autonomie des squads** : 1 squad = 1 service = 1 domaine, vélocité maximale.
- **Complexité maîtrisable** : 9 services restent opérables sans explosion de la complexité réseau/déploiement.
- **Démarrage pragmatique** : regroupements temporaires (ex. Paiements+Virements) possibles en début de migration, scission ultérieure.

## Conséquences

- Chaque bounded context dispose de son propre cycle de déploiement, sa propre base de données (cf. ADR-004) et son propre contrat API.
- Les équipes doivent posséder les compétences de leur domaine métier et les compétences techniques microservices.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Services coarse-grained jamais scindés | Moyenne | Moyen | Critères objectifs de split : conflits de déploiement, volume, vélocité |
| 9 services = 9 pipelines CI/CD à maintenir | Faible | Moyen | Templates de pipeline partagés (GitLab CI), ArgoCD App of Apps |
