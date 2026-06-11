---
title: "Diagramme de flux reseau — Cluster Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-diagram-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
type: flux-reseau
format: mermaid
sources:
  - analyses/architecture-infrastructure.md (CH-INF-3 reseau VLAN)
  - analyses/architecture-securite.md (CS-2 TLS inter-noeuds, CS-3 TLS client)
  - analyses/architecture-solution.md (CH-001 topologie)
adr_references:
  - CH-INF-3 — Reseau 10 Gbps separation logique VLAN
  - CS-2 — TLS internode_encryption=all
  - CS-3 — TLS client obligatoire (enabled=true, optional=false)
  - CH-INF-5 — Prometheus scraping
  - CH-INF-6 — Medusa SFTP
---

# Diagramme de flux reseau — Cluster Cassandra 5.0

## Description

Cartographie de tous les flux reseau du cluster Cassandra avec les ports,
protocoles, chiffrement et VLAN associes. Les flux sont separes en 3 VLANs
conformement a la segmentation PCI-DSS (Req. 1.3) et ISO 27001 (A.13).

## Diagramme

```mermaid
flowchart LR
    subgraph CLIENTS["Zone Applicative"]
        APP1["App cliente 1"]
        APP2["App cliente 2"]
        CQLSH["cqlsh\nAdministration"]
    end

    subgraph VLAN_DATA["VLAN-DATA — Trafic CQL Client"]
        direction TB
        FW_DATA["firewalld\nRegles VLAN-DATA\nACCEPT 9142/tcp"]
    end

    subgraph CLUSTER["Cluster Cassandra — DC1"]
        direction TB

        subgraph RACK1["Rack 1"]
            N1["cass-node-01"]
            N2["cass-node-02"]
        end
        subgraph RACK2["Rack 2"]
            N3["cass-node-03"]
            N4["cass-node-04"]
        end
        subgraph RACK3["Rack 3"]
            N5["cass-node-05"]
        end
    end

    subgraph VLAN_CLUSTER["VLAN-CLUSTER — Trafic Inter-noeuds"]
        direction TB
        FW_CLUSTER["firewalld\nRegles VLAN-CLUSTER\nACCEPT 7001/tcp\nACCEPT 7000/tcp"]
    end

    subgraph VLAN_MGMT["VLAN-MGMT — Administration et Monitoring"]
        direction TB
        FW_MGMT["firewalld\nRegles VLAN-MGMT\nACCEPT 7199/tcp\nACCEPT 9103/tcp\nACCEPT 22/tcp"]
    end

    subgraph MONITORING["Zone Monitoring"]
        PROM["Prometheus"]
        GRAFANA["Grafana"]
        ALERT["Alertmanager"]
    end

    subgraph BACKUP["Zone Sauvegarde"]
        MEDUSA["Medusa\nServeur backup"]
    end

    subgraph ADMIN["Zone Administration"]
        SSH["Bastion SSH"]
        NTP["Serveur NTP"]
    end

    %% Flux CQL Client - VLAN-DATA
    APP1 -->|"CQL TLS 1.3\nport 9142/tcp\nAES-256-GCM\nVLAN-DATA"| FW_DATA
    APP2 -->|"CQL TLS 1.3\nport 9142/tcp\nAES-256-GCM\nVLAN-DATA"| FW_DATA
    CQLSH -->|"CQL TLS 1.3\nport 9142/tcp\nVLAN-DATA"| FW_DATA
    FW_DATA --> N1
    FW_DATA --> N2
    FW_DATA --> N3
    FW_DATA --> N4
    FW_DATA --> N5

    %% Flux Inter-noeuds - VLAN-CLUSTER
    N1 <-->|"Gossip TLS\n7001/tcp"| FW_CLUSTER
    N2 <-->|"Gossip TLS\n7001/tcp"| FW_CLUSTER
    N3 <-->|"Gossip TLS\n7001/tcp"| FW_CLUSTER
    N4 <-->|"Gossip TLS\n7001/tcp"| FW_CLUSTER
    N5 <-->|"Gossip TLS\n7001/tcp"| FW_CLUSTER

    N1 <-->|"Streaming\n7000/tcp"| FW_CLUSTER

    %% Flux Monitoring - VLAN-MGMT
    PROM -->|"HTTP scrape\n9103/tcp\nVLAN-MGMT"| FW_MGMT
    FW_MGMT --> N1
    FW_MGMT --> N2
    FW_MGMT --> N3
    FW_MGMT --> N4
    FW_MGMT --> N5
    PROM --> GRAFANA
    PROM --> ALERT

    %% Flux Sauvegarde - VLAN-MGMT
    MEDUSA -->|"SFTP\n22/tcp\nVLAN-MGMT"| FW_MGMT

    %% Flux Administration - VLAN-MGMT
    SSH -->|"SSH\n22/tcp\ncles uniquement\nVLAN-MGMT"| FW_MGMT
    NTP -->|"NTP\n123/udp\nVLAN-MGMT"| N1

    style VLAN_DATA fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style VLAN_CLUSTER fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style VLAN_MGMT fill:#fff3e0,stroke:#e65100,stroke-width:2px
    style CLIENTS fill:#fce4ec,stroke:#c62828,stroke-width:2px
    style MONITORING fill:#e1bee7,stroke:#6a1b9a,stroke-width:2px
    style BACKUP fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px
    style ADMIN fill:#eceff1,stroke:#455a64,stroke-width:2px
    style CLUSTER fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
```

## Matrice de flux

| # | Source | Destination | Port | Protocole | Chiffrement | VLAN | Direction | Reference |
|---|--------|-------------|------|-----------|-------------|------|-----------|-----------|
| 1 | Applications clientes | Noeuds Cassandra | 9142/tcp | CQL Native v5 | TLS 1.3 AES-256-GCM | VLAN-DATA | Client -> Noeud | CS-3 (TLS client obligatoire) |
| 2 | cqlsh administration | Noeuds Cassandra | 9142/tcp | CQL Native v5 | TLS 1.3 AES-256-GCM | VLAN-DATA | Client -> Noeud | CS-3 |
| 3 | Noeud Cassandra | Noeud Cassandra | 7001/tcp | Gossip + replication | TLS 1.3 AES-256-GCM | VLAN-CLUSTER | Bidirectionnel | CS-2 (internode_encryption=all) |
| 4 | Noeud Cassandra | Noeud Cassandra | 7000/tcp | Streaming (repair, bootstrap) | TLS 1.3 | VLAN-CLUSTER | Bidirectionnel | CS-2 |
| 5 | Prometheus | Noeuds Cassandra | 9103/tcp | HTTP (jmx_exporter) | Non chiffre (VLAN-MGMT isole) | VLAN-MGMT | Prometheus -> Noeud | CH-INF-5 |
| 6 | Prometheus | Noeuds Cassandra | 9100/tcp | HTTP (node_exporter) | Non chiffre (VLAN-MGMT isole) | VLAN-MGMT | Prometheus -> Noeud | CH-INF-5 |
| 7 | Nodetool / JMX | Noeuds Cassandra | 7199/tcp | RMI/JMX | Authentifie (JMX auth) | VLAN-MGMT | Admin -> Noeud | architecture-securite.md |
| 8 | Medusa | Noeuds Cassandra | 22/tcp | SFTP (SSH) | SSH chiffre | VLAN-MGMT | Medusa -> Noeud | CH-INF-6 |
| 9 | Bastion SSH | Noeuds Cassandra | 22/tcp | SSH | SSH (cles uniquement) | VLAN-MGMT | Admin -> Noeud | CS-5 (durcissement) |
| 10 | Serveur NTP | Noeuds Cassandra | 123/udp | NTP | Non chiffre | VLAN-MGMT | NTP -> Noeud | Prerequis Cassandra |

## Regles firewalld par noeud Cassandra

```
# VLAN-DATA
firewall-cmd --zone=data --add-port=9142/tcp --permanent

# VLAN-CLUSTER
firewall-cmd --zone=cluster --add-port=7000/tcp --permanent
firewall-cmd --zone=cluster --add-port=7001/tcp --permanent

# VLAN-MGMT
firewall-cmd --zone=mgmt --add-port=7199/tcp --permanent
firewall-cmd --zone=mgmt --add-port=9103/tcp --permanent
firewall-cmd --zone=mgmt --add-port=9100/tcp --permanent
firewall-cmd --zone=mgmt --add-port=22/tcp --permanent

# Politique par defaut : DROP
firewall-cmd --set-default-zone=drop --permanent
```
