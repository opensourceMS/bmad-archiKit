# Index des diagrammes — Cloud Privé OpenStack Kolla-Ansible / Kayobe

> Mission : `mission-openstack-kolla-kayobe-2026-06-01`
> Agent : `samourai-diagram-writer`
> Date : 2026-06-01

## Diagrammes disponibles

| # | Fichier | Type | Description |
|---|---------|------|-------------|
| 1 | [c4-contexte.mmd](c4-contexte.mmd) | C4 Context | Positionnement du cloud privé OpenStack dans le paysage SI de l'entreprise — utilisateurs, systèmes externes (AD, SIEM, CI/CD, backup, firewall, ITSM) |
| 2 | [c4-conteneurs.mmd](c4-conteneurs.mmd) | C4 Container | Services internes de la plateforme — Keystone, Nova, Neutron/OVN, Cinder, Glance, Heat, Barbican, Ceph, MariaDB Galera, RabbitMQ, Vault, Prometheus, OpenSearch, HAProxy |
| 3 | [infra-physique.mmd](infra-physique.mmd) | Flowchart | Infrastructure physique — 21 nœuds (3 contrôleurs, 10 compute, 5 Ceph OSD, 2 réseau, 1 seed) avec topologie leaf-spine et réseaux logiques |
| 4 | [reseau-vlans.mmd](reseau-vlans.mmd) | Flowchart | Architecture réseau VLAN — 4 zones de confiance (OOB, Management, Données, Exposition), 9 VLANs, connectivité par type de nœud |
| 5 | [flux-deploiement.mmd](flux-deploiement.mmd) | Sequence | Workflow de déploiement Kayobe — 6 phases du bootstrap au post-déploiement (control host → seed → overcloud provision → configure → service deploy → validation) |
| 6 | [flux-ha.mmd](flux-ha.mmd) | Flowchart | Architecture haute disponibilité — HAProxy/Keepalived VIP, MariaDB Galera, RabbitMQ quorum queues, OVN Gateway HA, Ceph MON/MGR, règles de quorum |
| 7 | [flux-donnees.mmd](flux-donnees.mmd) | Flowchart | Flux de données inter-services — authentification, création VM, gestion volumes, chiffrement Barbican/Vault, backup, orchestration Heat, observabilité |

## Conventions

- **Format** : Mermaid (.mmd), compatible avec les renderers GitHub, GitLab, VS Code, et Mermaid CLI
- **Langue** : Français (labels, descriptions, titres)
- **Syntaxe** : Flowchart TB/LR, C4Context, C4Container, sequenceDiagram
- **Rendu** : `mmdc -i <fichier>.mmd -o <fichier>.svg` (via `@mermaid-js/mermaid-cli`)
