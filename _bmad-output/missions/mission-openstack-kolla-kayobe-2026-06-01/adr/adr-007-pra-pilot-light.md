---
title: "ADR-007 — Choix du PRA Pilot Light avec RBD mirroring"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-007 : Choix du PRA Pilot Light avec RBD mirroring

## Statut
Accepté

## Contexte
La conformité HDS impose un PCA/PRA formalisé, documenté et testé régulièrement (exigence ISO 27001 A.17). Le choix du niveau de protection doit équilibrer le RPO/RTO cible avec le coût d'infrastructure secondaire et la complexité opérationnelle. Les workloads hébergés (applications métier, potentiellement données de santé) nécessitent un RPO de quelques minutes et un RTO de quelques heures — les SLA enterprise typiques. Un RPO de plusieurs heures (backup-restore pur) est insuffisant pour les données critiques, tandis qu'un RPO quasi-nul (active-passive) représente un doublement de l'infrastructure difficilement justifiable à ce stade.

## Décision
**L'approche Pilot Light** est retenue comme stratégie PRA. Un cluster OpenStack secondaire minimal est maintenu en veille sur un site distant : 3 contrôleurs en standby, 3 nœuds Ceph OSD (réplica), et 1 seed. Les données sont répliquées en quasi-temps réel via **Ceph RBD mirroring** (mode snapshot-based, RPO de 1-15 minutes). Les nœuds compute ne sont pas pré-provisionnés — ils sont déployés via Kayobe en cas d'activation. La base MariaDB est répliquée en asynchrone vers le site secondaire.

L'implémentation suit un plan progressif :
1. **Phase 1 (J0)** : Backup + Restore — sauvegardes MariaDB, volumes Cinder, configuration Git
2. **Phase 2 (M+3)** : Pilot Light — déploiement du mini-cluster secondaire avec RBD mirroring, test de bascule trimestriel
3. **Phase 3 (M+12, si SLA l'exige)** : Évaluation de l'active-passive pour les workloads critiques

## Options considérées

| Critère (poids) | Backup + Restore | Pilot Light | Active-Passive DC |
|---|---|---|---|
| **RPO** (25%) | 3/10 — Heures (fréquence backup) | 8/10 — 1-15 minutes (RBD mirror) | 10/10 — Secondes/nul (stretched cluster) |
| **RTO** (25%) | 3/10 — Heures à jours (reconstruction) | 7/10 — 1-4 heures (activation) | 9/10 — Minutes (bascule automatique) |
| **Coût** (20%) | 10/10 — Stockage backup uniquement (~2 K€/an) | 6/10 — Infra secondaire réduite (150-250 K€) | 2/10 — Doublement infra (400-600 K€) |
| **Complexité ops** (15%) | 8/10 — Procédures simples | 5/10 — RBD mirror, exercices bascule | 3/10 — 2 clusters complets, split-brain |
| **Conformité HDS** (15%) | 5/10 — RPO/RTO élevés | 8/10 — RPO acceptable HDS | 10/10 — Maximum |
| **Score pondéré** | **5.45** | **6.95** | **6.65** |

## Conséquences

### Positives
- RPO de 1-15 minutes via RBD mirroring — acceptable pour la majorité des workloads enterprise et conforme HDS
- RTO de 1-4 heures — compatible avec les SLA production typiques
- Coût modéré (150-250 K€ d'infrastructure secondaire) par rapport au doublement complet (400-600 K€)
- Données Ceph répliquées et prêtes à l'emploi sur le site secondaire — pas de restauration depuis backup
- Plan progressif permettant de démarrer par du backup-restore (J0) avant d'investir dans l'infrastructure Pilot Light (M+3)

### Négatives
- Nœuds compute non pré-provisionnés — le provisioning bare-metal via Kayobe sur le site secondaire ajoute du temps au RTO
- MariaDB en réplication asynchrone — risque de lag et de perte de transactions récentes (dernières secondes/minutes)
- Tests de bascule complexes et coûteux — nécessitent un exercice trimestriel complet avec validation fonctionnelle
- Lien réseau inter-sites à dimensionner (1-10 Gbps selon le volume d'écritures), sécuriser (IPsec/WireGuard) et redonder (2 liens physiques, opérateurs différents)
- Budget lien réseau inter-sites : 5-15 K€/an

### Neutres
- La configuration RBD mirroring (mode snapshot-based) est gérée par le daemon `rbd-mirror` déployé sur le site secondaire
- L'infrastructure Pilot Light peut évoluer vers un active-passive si le SLA l'exige (Phase 3, M+12) — pas de refonte, ajout de nœuds compute

## Références
- Voir [Options cloud infra — §5 PRA/PCA](../analyses/options-cloud-infra.md)
- Voir [Architecture sécurité — §6.3 Exigences HDS — Continuité](../analyses/securite.md)
- Voir [Architecture données — §5 Sauvegarde et rétention](../analyses/donnees.md)
- Voir [Architecture intégration — §6 Intégration backup SI](../analyses/integration.md)
