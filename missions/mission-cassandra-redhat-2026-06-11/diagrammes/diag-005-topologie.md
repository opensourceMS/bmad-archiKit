---
title: "Diagramme de topologie Cassandra — Token ring et replication"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-diagram-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
type: topologie-donnees
format: mermaid
sources:
  - analyses/architecture-solution.md (CH-001 topologie, CH-003 NTS RF=3)
  - analyses/architecture-donnees.md (choix 1 replication, choix 2 consistance, choix 5 partitionnement, choix 6 snitch)
adr_references:
  - CH-001 — Topologie multi-rack (1 DC, 3 racks, 5 noeuds)
  - CH-003 — NetworkTopologyStrategy RF=3
  - Choix donnees 2 — LOCAL_QUORUM
  - Choix donnees 5 — Murmur3Partitioner
  - Choix donnees 6 — GossipingPropertyFileSnitch
---

# Diagramme de topologie Cassandra — Token ring et replication

## Description

Vue de la topologie logique du cluster Cassandra : l'anneau de tokens (token ring)
avec 5 noeuds, la repartition par racks, le mecanisme de replication (RF=3)
garantissant 1 replique par rack, et le routage des requetes en LOCAL_QUORUM.

## Diagramme de l'anneau de tokens

```mermaid
flowchart TD
    subgraph RING["Token Ring — Murmur3Partitioner"]
        direction TB

        subgraph DC1["Datacenter DC1 — GossipingPropertyFileSnitch"]
            direction TB

            subgraph TOPOLOGY["Topologie 5 noeuds / 3 racks / num_tokens=8"]
                direction LR

                subgraph R1["Rack 1"]
                    NODE1["cass-node-01\nRack 1\nTokens: T1..T8\nReplica pour\npartitions A,C,E"]
                    NODE2["cass-node-02\nRack 1\nTokens: T9..T16\nReplica pour\npartitions B,D,F"]
                end

                subgraph R2["Rack 2"]
                    NODE3["cass-node-03\nRack 2\nTokens: T17..T24\nReplica pour\npartitions A,B,E"]
                    NODE4["cass-node-04\nRack 2\nTokens: T25..T32\nReplica pour\npartitions C,D,F"]
                end

                subgraph R3["Rack 3"]
                    NODE5["cass-node-05\nRack 3\nTokens: T33..T40\nReplica pour\npartitions A,B,C,D,E,F"]
                end
            end
        end
    end

    NODE1 <-->|"Gossip\nTLS 7001"| NODE2
    NODE1 <-->|"Gossip\nTLS 7001"| NODE3
    NODE2 <-->|"Gossip\nTLS 7001"| NODE4
    NODE3 <-->|"Gossip\nTLS 7001"| NODE5
    NODE4 <-->|"Gossip\nTLS 7001"| NODE5

    style R1 fill:#c8e6c9,stroke:#2e7d32,stroke-width:2px
    style R2 fill:#bbdefb,stroke:#1565c0,stroke-width:2px
    style R3 fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    style RING fill:#fafafa,stroke:#616161,stroke-width:2px
    style DC1 fill:#f5f5f5,stroke:#9e9e9e,stroke-width:1px
```

## Diagramme de replication — Exemple partition P

```mermaid
flowchart LR
    subgraph CLIENT["Application cliente"]
        APP["Driver CQL\nToken-aware routing\nLOCAL_QUORUM"]
    end

    subgraph COORD["Noeud coordinateur"]
        C["cass-node-01\nRecoit la requete\nCalcule le token\nMurmur3Hash(PK)"]
    end

    subgraph REPLICAS["3 Repliques — RF=3 — 1 par rack"]
        direction TB
        REP1["Replique 1\ncass-node-01\nRack 1\nReplique primaire"]
        REP2["Replique 2\ncass-node-03\nRack 2\nReplique secondaire"]
        REP3["Replique 3\ncass-node-05\nRack 3\nReplique tertiaire"]
    end

    subgraph QUORUM["LOCAL_QUORUM = 2/3"]
        direction TB
        ACK["2 acquittements requis\nsur 3 repliques\nCoherence forte\nR + W > RF"]
    end

    APP -->|"1. Requete CQL\nTLS 9142"| C
    C -->|"2. Ecriture\nreplique locale"| REP1
    C -->|"3. Ecriture\ninter-rack TLS"| REP2
    C -->|"4. Ecriture\ninter-rack TLS"| REP3
    REP1 -->|"ACK"| ACK
    REP2 -->|"ACK"| ACK
    REP3 -.->|"ACK async"| ACK
    ACK -->|"5. Reponse\n2/3 acquittes"| APP

    style CLIENT fill:#fce4ec,stroke:#c62828
    style COORD fill:#c8e6c9,stroke:#2e7d32
    style REPLICAS fill:#e3f2fd,stroke:#1565c0
    style QUORUM fill:#fff9c4,stroke:#f9a825
    style REP1 fill:#c8e6c9,stroke:#2e7d32
    style REP2 fill:#bbdefb,stroke:#1565c0
    style REP3 fill:#ffe0b2,stroke:#e65100
```

## Diagramme de tolerance aux pannes

```mermaid
flowchart TD
    subgraph SCENARIO1["Scenario 1 — Fonctionnement normal"]
        direction LR
        S1_R1["Rack 1\n2 noeuds UP"]
        S1_R2["Rack 2\n2 noeuds UP"]
        S1_R3["Rack 3\n1 noeud UP"]
        S1_STATUS["Statut: OPERATIONNEL\n5/5 noeuds UP\nToutes partitions\naccessibles en QUORUM"]
    end

    subgraph SCENARIO2["Scenario 2 — Panne 1 noeud"]
        direction LR
        S2_R1["Rack 1\n1 noeud UP\n1 noeud DOWN"]
        S2_R2["Rack 2\n2 noeuds UP"]
        S2_R3["Rack 3\n1 noeud UP"]
        S2_STATUS["Statut: OPERATIONNEL\n4/5 noeuds UP\nQUORUM maintenu\nRF=3 : 2/3 repliques\ndisponibles"]
    end

    subgraph SCENARIO3["Scenario 3 — Panne rack complet"]
        direction LR
        S3_R1["Rack 1\n2 noeuds DOWN"]
        S3_R2["Rack 2\n2 noeuds UP"]
        S3_R3["Rack 3\n1 noeud UP"]
        S3_STATUS["Statut: DEGRADE\n3/5 noeuds UP\nQUORUM maintenu\npour la plupart\ndes partitions\n2/3 repliques OK"]
    end

    subgraph SCENARIO4["Scenario 4 — Panne 2 racks"]
        direction LR
        S4_R1["Rack 1\n2 noeuds DOWN"]
        S4_R2["Rack 2\n2 noeuds DOWN"]
        S4_R3["Rack 3\n1 noeud UP"]
        S4_STATUS["Statut: INDISPONIBLE\n1/5 noeuds UP\nQUORUM impossible\n1/3 repliques\nLecture CL=ONE possible"]
    end

    SCENARIO1 --> SCENARIO2
    SCENARIO2 --> SCENARIO3
    SCENARIO3 --> SCENARIO4

    style SCENARIO1 fill:#c8e6c9,stroke:#2e7d32,stroke-width:2px
    style SCENARIO2 fill:#fff9c4,stroke:#f9a825,stroke-width:2px
    style SCENARIO3 fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    style SCENARIO4 fill:#ffcdd2,stroke:#c62828,stroke-width:2px

    style S1_STATUS fill:#a5d6a7,stroke:#2e7d32
    style S2_STATUS fill:#fff59d,stroke:#f9a825
    style S3_STATUS fill:#ffcc80,stroke:#e65100
    style S4_STATUS fill:#ef9a9a,stroke:#c62828
```

## Parametres de topologie

| Parametre | Valeur | Source |
|-----------|--------|--------|
| Partitioner | Murmur3Partitioner (defaut, irreversible) | architecture-donnees.md choix 5 |
| Snitch | GossipingPropertyFileSnitch | architecture-solution.md F-007, architecture-donnees.md choix 6 |
| num_tokens | 8 (variance ~10%) | architecture-solution.md F-009 |
| Datacenter | dc1 (unique) | H-007 |
| Racks | rack1, rack2, rack3 | CH-001 (configuration definitive — F-006) |
| Strategie replication | NetworkTopologyStrategy | CH-003 |
| Facteur replication | RF=3 (1 replique par rack) | CH-003 |
| Consistance lecture | LOCAL_QUORUM (2/3) | architecture-donnees.md choix 2 |
| Consistance ecriture | LOCAL_QUORUM (2/3) | architecture-donnees.md choix 2 |
| Coherence | Forte (R + W > RF : 2 + 2 > 3) | architecture-donnees.md choix 2 |
| Tolerance panne noeud | 1 noeud (QUORUM maintenu) | C-004 HA obligatoire |
| Tolerance panne rack | 1 rack (QUORUM maintenu si >=2 racks UP) | CH-001 multi-rack |

## Repartition des noeuds

| Noeud | Rack | Donnees par noeud (10 To logiques) | Pourcentage du dataset |
|-------|------|-------------------------------------|------------------------|
| cass-node-01 | rack1 | ~6 To (RF=3, 3/5 des partitions) | ~60% |
| cass-node-02 | rack1 | ~6 To | ~60% |
| cass-node-03 | rack2 | ~6 To | ~60% |
| cass-node-04 | rack2 | ~6 To | ~60% |
| cass-node-05 | rack3 | ~6 To | ~60% |

> Note : rack3 ne contient qu'un seul noeud. Ce noeud recoit autant de repliques de rack que les racks a 2 noeuds
> mais concentre la charge sur une seule machine. L'ajout d'un 6e noeud dans rack3 est planifie (R-SOL-007).
