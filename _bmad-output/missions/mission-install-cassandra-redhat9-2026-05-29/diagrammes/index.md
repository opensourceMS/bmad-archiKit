---
title: "Index des diagrammes d'architecture"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-diagram-writer"
created: 2026-05-29
status: draft
---

# Diagrammes d'architecture — Cassandra 5.0 RHEL 9

## Liste des diagrammes

| Fichier | Type | Description |
|---|---|---|
| [c4-contexte.mmd](c4-contexte.mmd) | C4 Context | Vue d'ensemble du système : systèmes IoT/SCADA, cluster Cassandra, monitoring, backup, administration |
| [c4-container.mmd](c4-container.mmd) | C4 Container | Détail du cluster : 6 nœuds répartis en 3 racks (2+2+2), services support (Prometheus, Grafana, Medusa, Bastion) |
| [infra-reseau.mmd](infra-reseau.mmd) | Réseau | Segmentation en 3 VLANs (inter-nœud, client, management), firewall inter-VLAN, ports et flux |
| [flux-donnees.mmd](flux-donnees.mmd) | Flux de données | Parcours des données : capteurs terrain → passerelle IoT → Cassandra → applications de lecture et agrégation |
| [deploiement.mmd](deploiement.mmd) | Déploiement | Processus de déploiement air-gapped : poste de build → média chiffré → dépôt miroir → Ansible → nœuds |
| [securite.mmd](securite.mmd) | Sécurité | Zones et conduits IEC 62443 : 4 zones de sécurité (terrain, contrôle, données, management), flux TLS, mesures transverses |

## Conventions

- Format : Mermaid (`.mmd`)
- Langue : français
- Rendu : compatible avec tout outil supportant Mermaid (VS Code, GitHub, GitLab, mermaid-cli)
- Les diagrammes C4 utilisent la syntaxe C4 Mermaid (`C4Context`, `C4Container`)

## Sources

- [options-infra.md](../analyses/options-infra.md) — Architecture infrastructure
- [options-securite.md](../analyses/options-securite.md) — Architecture de sécurité
- [options-donnees.md](../analyses/options-donnees.md) — Architecture données
