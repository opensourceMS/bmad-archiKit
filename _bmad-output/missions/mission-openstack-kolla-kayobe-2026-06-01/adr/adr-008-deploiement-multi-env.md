---
title: "ADR-008 — Choix du déploiement multi-environment Kayobe"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-008 : Choix du déploiement multi-environment Kayobe

## Statut
Accepté

## Contexte
La conformité ISO 27001 exige des procédures de gestion du changement avec test préalable avant toute application en production (clause A.8.9 — gestion de la configuration, clause A.8.25 — développement sécurisé). Un déploiement single-environment où les changements de configuration Kayobe/Kolla-Ansible sont appliqués directement en production sans validation préalable est un risque opérationnel majeur et un manquement à la conformité HDS. La stratégie de déploiement doit garantir la traçabilité (qui a changé quoi, quand, pourquoi), la reproductibilité (un même commit produit le même résultat) et la réversibilité (rollback documenté).

## Décision
**L'approche multi-environment Kayobe** est retenue avec deux environnements : **staging** et **production**. Kayobe gère nativement les environnements multiples via le flag `--environment <env>`, chaque environnement possédant son propre inventaire et surchargeant les variables globales partagées. Le code partagé (playbooks, rôles, templates) est commun.

La stratégie Git-flow adaptée suit le workflow :
1. Développement sur branches `feature/*`
2. Merge dans `develop` via Merge Request avec revue obligatoire
3. Branche `release/*` depuis `develop` → déploiement staging → tests de validation
4. Merge dans `main` via MR avec approbation → tag de release → déploiement production

L'environnement staging minimal comprend 3 nœuds (VMs ou bare-metal à ressources réduites) en configuration 3-in-1 (controller+compute+OSD colocalisés).

## Options considérées

| Critère (poids) | Single environment | Multi-environment (staging+prod) |
|---|---|---|
| **Sécurité opérationnelle** (30%) | 3/10 — Pas de test avant prod | 9/10 — Test staging validé |
| **Conformité HDS** (25%) | 3/10 — Non conforme gestion du changement | 9/10 — Procédure de changement testée |
| **Coût** (15%) | 9/10 — Pas d'infra staging | 6/10 — Infra staging nécessaire (30-50 K€) |
| **Complexité ops** (15%) | 8/10 — Un seul env à gérer | 6/10 — 2 env, discipline Git requise |
| **Traçabilité** (15%) | 6/10 — Git log uniquement | 9/10 — Git + workflow de release |
| **Score pondéré** | **5.10** | **8.10** |

## Conséquences

### Positives
- Test des changements de configuration et des upgrades OpenStack sur staging avant application en production — réduction drastique du risque de régression
- Conformité ISO 27001 / HDS pour la gestion du changement — procédure de changement testée et documentée
- Traçabilité complète via Git (Git-flow avec branches protégées, MR obligatoires, tags de release)
- Rollback documenté : revert de commit + re-deploy du tag précédent via `kayobe --environment production overcloud service deploy`
- Validation des upgrades OpenStack majeurs (cycle semestriel) sur staging avant migration production
- L'environnement staging peut servir de cible pour les exercices PRA (restauration de backups, test de bascule)

### Négatives
- Coût de l'infrastructure staging (30-50 K€ pour 3 nœuds 3-in-1 ou VMs)
- Maintenance de 2 environnements — risque de dérive si la discipline Git n'est pas respectée (overrides staging vs production)
- Complexité du dépôt Git (structure `environments/staging/` et `environments/production/` avec surcharges)
- Délai de mise en production allongé par le passage obligatoire en staging (1-2 jours supplémentaires par changement)

### Neutres
- L'environnement staging peut être provisionné par le même seed (avec un inventaire staging séparé) ou par un seed staging dédié
- La configuration Kayobe étant identique entre les environnements (seul l'inventaire et les overrides changent), la transition staging → production est fluide
- Le single-environment est considéré comme **non conforme** aux exigences HDS et n'est pas une option viable pour la production

## Références
- Voir [Options cloud infra — §4 Stratégie de déploiement Kayobe](../analyses/options-cloud-infra.md)
- Voir [Architecture sécurité — §6.2 SMSI ISO 27001](../analyses/securite.md) (clauses A.8.9, A.8.25)
- Voir [Contexte métier — §5.5 Bonnes pratiques opérationnelles](../analyses/contexte-metier.md)
