---
title: "Diagramme de deploiement physique — Cluster Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-diagram-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
type: deploiement-infrastructure
format: mermaid
sources:
  - analyses/architecture-infrastructure.md (CH-INF-1 a CH-INF-6)
  - analyses/architecture-solution.md (CH-001 topologie multi-rack, CH-002 RPM/YUM)
adr_references:
  - CH-001 — Topologie multi-rack (1 DC, 3 racks, 5 noeuds)
  - CH-INF-1 — Profil materiel equilibre (32 coeurs, 64 Go RAM, NVMe JBOD)
  - CH-INF-2 — SSD NVMe local JBOD + commitlog dedie
  - CH-INF-3 — Reseau 10 Gbps, separation logique VLAN
  - CH-INF-4 — Bare metal
  - CH-INF-5 — Prometheus + Grafana
  - CH-INF-6 — Sauvegarde Medusa
---

# Diagramme de deploiement physique — Cluster Cassandra 5.0

## Description

Vue de deploiement physique du cluster Apache Cassandra 5.0 sur RHEL 9, en infrastructure on-premise.
Le cluster comprend 5 noeuds repartis sur 3 racks physiques dans un datacenter unique (H-007),
avec des serveurs dedies au monitoring (Prometheus + Grafana) et a la sauvegarde (Medusa).

Les reseaux sont separes logiquement par VLANs (CH-INF-3) : VLAN-DATA (CQL client),
VLAN-CLUSTER (gossip inter-noeuds), VLAN-MGMT (JMX, SSH, monitoring, sauvegarde).

## Diagramme

```mermaid
flowchart TB
    subgraph DC1["Datacenter On-Premise — DC1"]
        direction TB

        subgraph NETWORK["Reseaux separes par VLAN"]
            direction LR
            VLAN_DATA["VLAN-DATA\n9042/9142 CQL TLS"]
            VLAN_CLUSTER["VLAN-CLUSTER\n7000/7001 Gossip TLS"]
            VLAN_MGMT["VLAN-MGMT\n7199 JMX | 22 SSH\n9103 Prometheus | SFTP"]
        end

        subgraph RACK1["Rack 1 — Domaine de panne A"]
            direction TB
            N1["cass-node-01\nRHEL 9 | Cassandra 5.0\n32 coeurs | 64 Go RAM\n2x NVMe 3.84 To JBOD\n1x NVMe 480 Go commitlog\n2x SATA 480 Go RAID1 OS"]
            N2["cass-node-02\nRHEL 9 | Cassandra 5.0\n32 coeurs | 64 Go RAM\n2x NVMe 3.84 To JBOD\n1x NVMe 480 Go commitlog\n2x SATA 480 Go RAID1 OS"]
        end

        subgraph RACK2["Rack 2 — Domaine de panne B"]
            direction TB
            N3["cass-node-03\nRHEL 9 | Cassandra 5.0\n32 coeurs | 64 Go RAM\n2x NVMe 3.84 To JBOD\n1x NVMe 480 Go commitlog\n2x SATA 480 Go RAID1 OS"]
            N4["cass-node-04\nRHEL 9 | Cassandra 5.0\n32 coeurs | 64 Go RAM\n2x NVMe 3.84 To JBOD\n1x NVMe 480 Go commitlog\n2x SATA 480 Go RAID1 OS"]
        end

        subgraph RACK3["Rack 3 — Domaine de panne C"]
            direction TB
            N5["cass-node-05\nRHEL 9 | Cassandra 5.0\n32 coeurs | 64 Go RAM\n2x NVMe 3.84 To JBOD\n1x NVMe 480 Go commitlog\n2x SATA 480 Go RAID1 OS"]
        end

        subgraph INFRA["Infrastructure de support"]
            direction LR
            MON["srv-monitoring\nRHEL 9\nPrometheus + Alertmanager\nGrafana\njmx_exporter scraping"]
            BAK["srv-backup\nRHEL 9\nMedusa (SFTP backend)\nStockage sauvegarde\nSnapshots + deduplication"]
        end
    end

    subgraph CLIENTS["Applications clientes"]
        APP1["App cliente 1\nDriver CQL"]
        APP2["App cliente 2\nDriver CQL"]
    end

    APP1 -->|"CQL TLS\nport 9142\nVLAN-DATA"| N1
    APP2 -->|"CQL TLS\nport 9142\nVLAN-DATA"| N3

    N1 <-->|"Gossip TLS\nport 7001\nVLAN-CLUSTER"| N2
    N1 <-->|"Gossip TLS\nport 7001\nVLAN-CLUSTER"| N3
    N1 <-->|"Gossip TLS\nport 7001\nVLAN-CLUSTER"| N4
    N1 <-->|"Gossip TLS\nport 7001\nVLAN-CLUSTER"| N5

    MON -->|"Prometheus scrape\nport 9103\nVLAN-MGMT"| N1
    MON -->|"Prometheus scrape\nport 9103\nVLAN-MGMT"| N2
    MON -->|"Prometheus scrape\nport 9103\nVLAN-MGMT"| N3
    MON -->|"Prometheus scrape\nport 9103\nVLAN-MGMT"| N4
    MON -->|"Prometheus scrape\nport 9103\nVLAN-MGMT"| N5

    BAK -->|"Medusa backup\nSFTP\nVLAN-MGMT"| N1
    BAK -->|"Medusa backup\nSFTP\nVLAN-MGMT"| N2
    BAK -->|"Medusa backup\nSFTP\nVLAN-MGMT"| N3
    BAK -->|"Medusa backup\nSFTP\nVLAN-MGMT"| N4
    BAK -->|"Medusa backup\nSFTP\nVLAN-MGMT"| N5

    style RACK1 fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style RACK2 fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style RACK3 fill:#fff3e0,stroke:#e65100,stroke-width:2px
    style INFRA fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px
    style CLIENTS fill:#fce4ec,stroke:#c62828,stroke-width:2px
    style NETWORK fill:#eceff1,stroke:#455a64,stroke-width:1px,stroke-dasharray: 5 5

    style N1 fill:#c8e6c9,stroke:#2e7d32
    style N2 fill:#c8e6c9,stroke:#2e7d32
    style N3 fill:#bbdefb,stroke:#1565c0
    style N4 fill:#bbdefb,stroke:#1565c0
    style N5 fill:#ffe0b2,stroke:#e65100
    style MON fill:#e1bee7,stroke:#6a1b9a
    style BAK fill:#e1bee7,stroke:#6a1b9a
```

## Legende

| Element | Description | Source |
|---------|-------------|--------|
| Rack 1-3 | 3 domaines de panne physiques distincts (baies, alimentations, switches separes) | CH-001 (topologie multi-rack) |
| cass-node-01 a 05 | Noeuds Cassandra 5.0 sur RHEL 9, profil equilibre | CH-INF-1 (dimensionnement) |
| NVMe JBOD | 2x SSD NVMe 3.84 To en JBOD pour les donnees SSTables | CH-INF-2 (stockage) |
| NVMe commitlog | 1x SSD NVMe 480 Go dedie au commitlog (separation physique) | CH-INF-2 (stockage), F-INF-002 |
| SATA RAID1 | 2x SSD SATA 480 Go en RAID 1 pour l'OS | CH-INF-2 (stockage) |
| VLAN-DATA | Trafic CQL client, ports 9042/9142 | CH-INF-3 (reseau) |
| VLAN-CLUSTER | Gossip inter-noeuds, ports 7000/7001 | CH-INF-3 (reseau) |
| VLAN-MGMT | Administration, monitoring, sauvegarde | CH-INF-3 (reseau) |
| srv-monitoring | Serveur Prometheus + Grafana + Alertmanager | CH-INF-5 (monitoring) |
| srv-backup | Serveur Medusa avec backend SFTP | CH-INF-6 (sauvegarde) |
| Repartition 2-2-1 | Rack 1: 2 noeuds, Rack 2: 2 noeuds, Rack 3: 1 noeud | CH-001 (R-SOL-007 : equilibrage a 6 noeuds planifie) |
