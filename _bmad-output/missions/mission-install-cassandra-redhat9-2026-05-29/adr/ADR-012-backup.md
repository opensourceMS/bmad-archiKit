---
title: "ADR-012 : Backup"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-012 : Backup

## Contexte

La réplication Cassandra (RF=3) protège contre les pannes matérielles mais pas contre les erreurs humaines (DROP TABLE, TRUNCATE), les corruptions logiques ou les bugs applicatifs. Une stratégie de backup est indispensable pour un environnement industriel, avec la capacité de restaurer le cluster ou des tables individuelles.

## Décision

Utiliser **Cassandra Medusa** (The Last Pickle / DataStax) en mode stockage local, avec **copie secondaire vers un NAS** de backup via rsync.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — nodetool snapshot + scripts** | Snapshots manuels + copie rsync scriptée | 98 |
| **B — Cassandra Medusa (local)** | Backup orchestré + catalogue + copie NAS — **retenue** | 135 |
| **C — Backup disque (LVM)** | Snapshots LVM + outil de backup OS | 68 |

## Justification

- **Orchestration complète** : backup coordonné de l'ensemble du cluster en une commande (`medusa backup`).
- **Catalogue de backups** avec horodatage et métadonnées, purge automatique configurable.
- **Restauration granulaire** : par table, par nœud ou cluster complet.
- **Backup différentiel** : seules les SSTables nouvelles sont copiées, réduisant le temps et le volume.
- **Vérification d'intégrité** des backups (`medusa verify`).
- Le backup LVM (C) est risqué : incohérence potentielle si `nodetool flush` n'est pas appelé avant le snapshot.
- nodetool + scripts (A) est un repli acceptable si Medusa ne peut être installé.

## Conséquences

- Medusa (Python) à installer en air-gapped via pip offline ou RPM.
- Backend : `local` storage (point de montage NFS ou répertoire local).
- Copie secondaire obligatoire vers NAS via rsync (les backups Medusa en mode local ne protègent pas contre la perte du serveur).
- Fréquence : backup différentiel quotidien.
- Rétention : 7 quotidiens + 4 hebdomadaires (ajustable).
- Test de restauration en pré-production au moins trimestriel.

## Risques associés

- **[INFRA-ALERTE-07]** Backup ≠ réplication. La réplication ne protège pas contre les erreurs logiques.
- **[INFRA-ALERTE-08]** Un backup non testé est un backup inexistant. Restauration complète en preprod au moins trimestriellement. Documenter le RTO mesuré.
- Dépendance Python à gérer en air-gapped.
