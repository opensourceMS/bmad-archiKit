---
title: "Diagramme de composants logiques — Cluster Cassandra 5.0"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-diagram-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
type: composants-c4
format: mermaid
sources:
  - analyses/architecture-solution.md (CH-003 NTS RF=3, CH-004 UCS)
  - analyses/architecture-donnees.md (choix replication, consistance, compaction, indexation)
  - analyses/architecture-infrastructure.md (CH-INF-5 monitoring, CH-INF-6 sauvegarde)
adr_references:
  - CH-003 — NetworkTopologyStrategy RF=3
  - CH-004 — Unified Compaction Strategy (UCS)
  - CH-005 — OpenJDK 17 RHEL
  - CH-INF-5 — Prometheus + Grafana
  - CH-INF-6 — Medusa
---

# Diagramme de composants logiques — Cluster Cassandra 5.0

## Description

Vue des composants logiques internes de Cassandra et de son ecosysteme :
le chemin d'ecriture (commitlog, memtable), le chemin de lecture (SSTables, cache),
la compaction (UCS), le repair, le monitoring (JMX, Prometheus, Grafana)
et la sauvegarde (snapshots, Medusa).

## Diagramme

```mermaid
flowchart TD
    subgraph APPS["Applications clientes"]
        APP["Application\nDriver CQL\nJava / Python / Go"]
    end

    subgraph CASSANDRA["Noeud Cassandra 5.0 — RHEL 9 — OpenJDK 17"]
        direction TB

        subgraph CQL_LAYER["Couche CQL"]
            CQL["CQL Native Protocol v5\nPort 9142 TLS\nAuthentification PasswordAuthenticator\nAutorisation RBAC + CIDR + DDM"]
        end

        subgraph COORDINATOR["Coordinateur"]
            COORD["Coordinateur de requete\nRoutage token-aware\nConsistance LOCAL_QUORUM\nGossipingPropertyFileSnitch"]
        end

        subgraph WRITE_PATH["Chemin d ecriture"]
            direction LR
            COMMITLOG["Commitlog\nNVMe dedie 480 Go\nEcriture sequentielle\nJournalisation WAL"]
            MEMTABLE["Memtable\nTrie Memtable (5.0)\nStructure en memoire\nFlush vers SSTable"]
        end

        subgraph READ_PATH["Chemin de lecture"]
            direction LR
            BLOOM["Filtre de Bloom\nProbabiliste\nReduit les lectures disque"]
            KEY_CACHE["Key Cache\nIndex des partitions\nCache en memoire JVM"]
            ROW_CACHE["Row Cache\nDonnees chaudes\nOptionnel"]
        end

        subgraph STORAGE["Stockage SSTables"]
            direction LR
            SSTABLE["SSTables\nNVMe JBOD 2x 3.84 To\nFormat Trie (5.0)\nImmutable apres ecriture"]
            INDEX_SAI["Index SAI\nStorage Attached Index\nAttache aux SSTables\nZero-copy streaming"]
        end

        subgraph COMPACTION["Compaction"]
            UCS["Unified Compaction Strategy\nUCS - Nouveau 5.0\nAdaptatif lecture/ecriture\nParametre scaling_parameters"]
        end

        subgraph REPAIR["Reparation"]
            REP["nodetool repair\nVerification coherence\nEntre 3 replicas RF=3\nMerkle tree hash"]
        end

        subgraph JMX_LAYER["Couche JMX"]
            JMX["JMX MBeans\nPort 7199\nMetriques internes\nOperations nodetool"]
            EXPORTER["jmx_exporter\nAgent JVM\nPort 9103\nFormat Prometheus"]
        end

        subgraph GOSSIP["Protocole Gossip"]
            GOSP["Gossip inter-noeuds\nPort 7001 TLS\nTopologie et etat\nDetection de pannes"]
        end
    end

    subgraph MONITORING["Monitoring"]
        PROM["Prometheus\nCollecte metriques\nScrape toutes les 15s\nRetention locale"]
        GRAFANA["Grafana\nDashboards Cassandra\nLatence, debit, compaction\nAlertmanager"]
    end

    subgraph BACKUP["Sauvegarde"]
        MEDUSA["Medusa\nOrchestration centralisee\nDeduplication SSTables\nBackend SFTP on-premise"]
        SNAPSHOT["nodetool snapshot\nHard links SSTables\nInstantane sans impact I/O\nBase pour Medusa"]
    end

    subgraph REPLICATION["Replication inter-noeuds"]
        NTS["NetworkTopologyStrategy\nRF=3 sur DC1\n1 replique par rack\n3 copies par partition"]
    end

    APP -->|"CQL TLS\nport 9142"| CQL
    CQL --> COORD
    COORD --> COMMITLOG
    COMMITLOG --> MEMTABLE
    MEMTABLE -->|"Flush"| SSTABLE

    COORD --> BLOOM
    BLOOM --> KEY_CACHE
    KEY_CACHE --> SSTABLE
    ROW_CACHE -.->|"Optionnel"| COORD

    SSTABLE --> UCS
    UCS -->|"Fusion SSTables\nPurge tombstones"| SSTABLE

    SSTABLE --> INDEX_SAI

    SSTABLE <-->|"Verification\ncoherence"| REP

    COORD <-->|"Replication\nstreaming"| NTS
    GOSP <-->|"Etat cluster\nTopologie"| NTS

    JMX --> EXPORTER
    EXPORTER -->|"HTTP /metrics\nport 9103"| PROM
    PROM --> GRAFANA

    SNAPSHOT -->|"Hard links\nSSTables"| SSTABLE
    MEDUSA -->|"Orchestration"| SNAPSHOT

    style CASSANDRA fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style APPS fill:#fce4ec,stroke:#c62828,stroke-width:2px
    style MONITORING fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style BACKUP fill:#fff3e0,stroke:#e65100,stroke-width:2px
    style REPLICATION fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px

    style CQL fill:#a5d6a7,stroke:#2e7d32
    style WRITE_PATH fill:#c8e6c9,stroke:#388e3c
    style READ_PATH fill:#c8e6c9,stroke:#388e3c
    style STORAGE fill:#dcedc8,stroke:#558b2f
    style COMPACTION fill:#fff9c4,stroke:#f9a825
    style REPAIR fill:#ffecb3,stroke:#ff8f00
    style JMX_LAYER fill:#b3e5fc,stroke:#0277bd
    style GOSSIP fill:#e1bee7,stroke:#7b1fa2
```

## Legende

| Composant | Role | Source analyse |
|-----------|------|---------------|
| CQL Native Protocol v5 | Point d'entree client, authentification, autorisation | architecture-securite.md CS-1, CS-3, CS-4 |
| Coordinateur | Routage des requetes vers les replicas, gestion de la consistance | architecture-donnees.md choix 2 (LOCAL_QUORUM) |
| Commitlog | Journal WAL sur NVMe dedie, durabilite des ecritures | architecture-infrastructure.md CH-INF-2, F-INF-002 |
| Memtable (Trie) | Structure en memoire, nouveau format Cassandra 5.0 | architecture-solution.md F-004 |
| SSTables (Trie) | Fichiers immuables sur disque NVMe JBOD | architecture-infrastructure.md CH-INF-2 |
| UCS | Compaction unifiee adaptative (nouveau 5.0) | architecture-solution.md CH-004, architecture-donnees.md choix 3 |
| SAI | Index attache aux SSTables, zero-copy streaming | architecture-donnees.md choix 4 |
| Gossip | Protocole de decouverte et etat du cluster | architecture-solution.md F-007 |
| jmx_exporter | Agent JVM exportant les metriques vers Prometheus | architecture-infrastructure.md CH-INF-5 |
| Prometheus + Grafana | Collecte, stockage et visualisation des metriques | architecture-infrastructure.md CH-INF-5 |
| Medusa | Sauvegarde orchestree avec deduplication SSTables | architecture-infrastructure.md CH-INF-6 |
| NTS RF=3 | Replication sur 3 racks, 1 replique par rack | architecture-solution.md CH-003 |
