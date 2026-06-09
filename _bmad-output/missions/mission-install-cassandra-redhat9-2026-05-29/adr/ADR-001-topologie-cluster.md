---
title: "ADR-001 : Topologie cluster"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-001 : Topologie cluster

## Contexte

Le déploiement d'Apache Cassandra 5.0 en environnement industriel IoT/SCADA air-gapped nécessite une topologie de cluster garantissant haute disponibilité, tolérance aux pannes matérielles et capacité de maintenance rolling sans interruption de service. Le cluster doit supporter un workload time-series write-heavy 24/7 avec des exigences de fiabilité industrielle.

## Décision

Déployer un cluster de **6 nœuds** avec un facteur de réplication RF=3, répartis sur **3 racks de 2 nœuds chacun** (2+2+2), en utilisant `NetworkTopologyStrategy` pour la réplication.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — 3 nœuds (RF=3)** | Cluster minimal production, 1 nœud par rack | 63 |
| **B — 5 nœuds (RF=3)** | 3 racks asymétriques (2+2+1) | 78 |
| **C — 6 nœuds (RF=3)** | 3 racks symétriques (2+2+2) — **retenue** | 95 |

## Justification

- **Symétrie parfaite des racks** (2+2+2) : simplifie le raisonnement sur la tolérance aux pannes et la distribution des tokens.
- **Maintenance rolling confortable** : un nœud arrêté ne met jamais en risque la disponibilité du cluster (5 nœuds restants, quorum toujours atteint).
- **Capacité et débit supérieurs** : 6 nœuds offrent une meilleure distribution de la charge d'écriture, critique pour l'ingestion IoT continue.
- L'option 3 nœuds est **exclue** pour un environnement industriel : aucune marge lors des maintenances (1 nœud down + 1 panne = perte de quorum).
- L'option 5 nœuds est un compromis acceptable mais la distribution asymétrique (2+2+1) complexifie le placement des tokens.

## Conséquences

- Coût matériel doublé par rapport à un cluster 3 nœuds (6 serveurs physiques en production).
- Infrastructure de monitoring, backup et certificats à dimensionner pour 6 nœuds.
- La configuration `cassandra.yaml` doit spécifier les racks via `GossipingPropertyFileSnitch` et `cassandra-rackdc.properties`.

## Risques associés

- **Coût opérationnel** : maintenance de 6 nœuds (monitoring, patches, certificats) vs 3. Mitigé par l'automatisation Ansible.
- **Surdimensionnement initial** : si le workload est modéré au démarrage, les 6 nœuds peuvent être sous-utilisés. Accepté comme investissement en résilience.
