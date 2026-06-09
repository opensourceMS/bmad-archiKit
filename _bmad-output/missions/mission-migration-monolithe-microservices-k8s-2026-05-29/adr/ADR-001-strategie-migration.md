# ADR-001 : Stratégie de migration — Strangler Fig

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DSI
- **Catégorie** : Architecture applicative

---

## Contexte

Le système bancaire actuel est un monolithe Java Spring Boot (500K–1,5M LOC, ~500 tables Oracle/PostgreSQL, ~200 procédures stockées, couplage circulaire entre domaines). La migration vers une architecture microservices sur Kubernetes doit respecter un SLA de 99,99 % (zero downtime), la conformité PCI-DSS v4, DORA et RGPD, et permettre des livraisons incrémentales de valeur métier.

## Décision

Adopter la stratégie **Strangler Fig** : extraction progressive des microservices derrière un API Gateway (Kong), avec cohabitation monolithe/microservices pendant 18–24 mois.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Big Bang | Réécriture complète, bascule unique | 1,55 |
| **B — Strangler Fig** | Extraction progressive, routage API Gateway | **4,35** |
| C — Branch by Abstraction | Couches d'abstraction internes puis extraction | 3,35 |

## Justification

- **Zero downtime** : seule stratégie compatible avec le SLA 99,99 %. Le trafic est routé progressivement vers les nouveaux services, sans interruption.
- **Risque projet maîtrisé** : livraison incrémentale, retour arrière par service, pas d'effet tunnel.
- **Conformité réglementaire** : tests de non-régression par domaine migré, preuves auditables pour le QSA PCI-DSS et les régulateurs DORA.
- **Montée en compétence progressive** des équipes sur les technologies microservices.

**Ordre d'extraction recommandé** : Notification → Audit → KYC/AML → Reporting → Paiements → Virements → Crédits → Comptes → Référentiel Client.

## Conséquences

- **Positives** : livraison de valeur dès les premiers mois, capacité de rollback par service, conformité démontrable.
- **Négatives** : surcoût d'infrastructure pendant la cohabitation (estimé 1,5×), complexité du dual-write/CDC, nécessité d'un Anti-Corruption Layer (ACL) par service (cf. ADR-007).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Surcoût infra cohabitation | Élevée | Moyen | Budgéter 1,5× infra pendant 18–24 mois, decommission progressive |
| Dual-write / incohérences CDC | Moyenne | Élevé | Réconciliation automatisée quotidienne, monitoring CDC (cf. ADR-009) |
| Tentation de maintenir le monolithe indéfiniment | Moyenne | Élevé | KPIs de démantèlement par trimestre, objectifs de réduction LOC legacy |
