# Patterns Mermaid de référence

## Flowchart — Architecture applicative

```mermaid
flowchart TD
    Client[Client Web] --> API[API Gateway]
    API --> SvcA[Service A]
    API --> SvcB[Service B]
    SvcA --> DB[(Base de données)]
    SvcB --> Queue[[File de messages]]
    Queue --> Worker[Worker]
    Worker --> DB
```

## Diagramme de séquence

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant A as API Gateway
    participant S as Service
    participant D as Base de données

    U->>A: Requête HTTP
    A->>S: Appel interne
    S->>D: Query
    D-->>S: Résultat
    S-->>A: Réponse
    A-->>U: Réponse HTTP
```

## C4 — Contexte système

```mermaid
C4Context
    title Diagramme de contexte

    Person(user, "Utilisateur", "Utilisateur du système")
    System(sys, "Système cible", "Description du système")
    System_Ext(ext, "Système externe", "Description")

    Rel(user, sys, "Utilise")
    Rel(sys, ext, "Consomme")
```

## C4 — Conteneurs

```mermaid
C4Container
    title Diagramme de conteneurs

    Person(user, "Utilisateur")

    Container_Boundary(sys, "Système") {
        Container(web, "Application Web", "React", "Interface utilisateur")
        Container(api, "API", "Spring Boot", "Logique métier")
        ContainerDb(db, "Base de données", "PostgreSQL", "Stockage")
    }

    Rel(user, web, "HTTPS")
    Rel(web, api, "REST/JSON")
    Rel(api, db, "JDBC")
```

## Déploiement

```mermaid
flowchart TD
    subgraph Cloud["Cloud Provider"]
        subgraph AZ1["Zone A"]
            LB[Load Balancer]
            App1[Instance App 1]
            App2[Instance App 2]
        end
        subgraph AZ2["Zone B"]
            App3[Instance App 3]
            DB[(Base de données)]
            DBr[(Réplica lecture)]
        end
    end

    LB --> App1
    LB --> App2
    LB --> App3
    App1 --> DB
    App2 --> DB
    App3 --> DB
    DB --> DBr
```

## Diagramme d'état

```mermaid
stateDiagram-v2
    [*] --> Brouillon
    Brouillon --> EnRevue : Soumettre
    EnRevue --> Validé : Approuver
    EnRevue --> Brouillon : Rejeter
    Validé --> Publié : Publier
    Publié --> [*]
```

## ERD — Entity Relationship Diagram

```mermaid
erDiagram
    UTILISATEUR {
        int id PK
        string nom
        string email UK
        date date_creation
    }
    PROJET {
        int id PK
        string titre
        string description
        int responsable_id FK
    }
    TACHE {
        int id PK
        string titre
        enum statut
        int projet_id FK
        int assignee_id FK
    }
    COMMENTAIRE {
        int id PK
        text contenu
        date date_creation
        int tache_id FK
        int auteur_id FK
    }

    UTILISATEUR ||--o{ PROJET : "est responsable de"
    UTILISATEUR ||--o{ TACHE : "est assigné à"
    UTILISATEUR ||--o{ COMMENTAIRE : "rédige"
    PROJET ||--o{ TACHE : "contient"
    TACHE ||--o{ COMMENTAIRE : "reçoit"
```

## Diagramme de classes UML

```mermaid
classDiagram
    class Vehicule {
        <<abstract>>
        -String marque
        -int annee
        +demarrer() void
        +arreter() void
        +getInfo() String
    }
    class Voiture {
        -int nombrePortes
        +ouvrir_coffre() void
    }
    class Camion {
        -float chargeMax
        +charger(poids float) bool
    }
    class Moteur {
        -String type
        -int puissance
        +demarrer() void
    }
    class Conducteur {
        -String nom
        -String permis
        +conduire(v Vehicule) void
    }

    Vehicule <|-- Voiture : hérite
    Vehicule <|-- Camion : hérite
    Vehicule *-- Moteur : composition
    Conducteur --> Vehicule : conduit
```

## Mind Map

```mermaid
mindmap
    root((Architecture SI))
        Infrastructure
            Réseau
                VLANs
                Firewalls
                Load Balancers
            Compute
                Serveurs physiques
                VMs
                Conteneurs
            Stockage
                SAN
                NAS
                Object Storage
        Applications
            Frontend
                Web
                Mobile
            Backend
                APIs REST
                Microservices
                Batch
            Middleware
                ESB
                MOM
                API Gateway
        Données
            SGBD Relationnels
            NoSQL
            Data Lake
            Cache
        Sécurité
            IAM
            Chiffrement
            Audit
            SIEM
```

## Diagramme de Gantt

```mermaid
gantt
    title Plan de transformation SI
    dateFormat YYYY-MM-DD
    axisFormat %d/%m

    section Phase 1 - Cadrage
        Analyse existant          :done, a1, 2026-01-06, 10d
        Note de cadrage           :done, a2, after a1, 5d
        Validation comité         :milestone, m1, after a2, 0d

    section Phase 2 - Conception
        Architecture cible        :active, b1, after m1, 15d
        DAT                       :b2, after b1, 10d
        HLD                       :b3, after b1, 10d
        Revue architecture        :milestone, m2, after b3, 0d

    section Phase 3 - Build
        Sprint 1                  :c1, after m2, 14d
        Sprint 2                  :c2, after c1, 14d
        Sprint 3                  :c3, after c2, 14d
        Tests intégration         :c4, after c3, 7d

    section Phase 4 - Déploiement
        Environnement production  :d1, after c4, 5d
        Migration données         :d2, after d1, 3d
        Bascule                   :milestone, m3, after d2, 0d
        Hypercare                 :d3, after m3, 14d
```

## Flux de données

```mermaid
flowchart LR
    subgraph Sources["Sources de données"]
        S1[ERP]
        S2[CRM]
        S3[IoT Sensors]
    end

    subgraph Ingestion["Ingestion"]
        K[Kafka]
        ETL[ETL Pipeline]
    end

    subgraph Stockage["Stockage"]
        DL[(Data Lake)]
        DW[(Data Warehouse)]
        Cache[(Redis Cache)]
    end

    subgraph Consommation["Consommation"]
        API[API REST]
        BI[Dashboard BI]
        ML[Modèle ML]
    end

    S1 --> K
    S2 --> K
    S3 --> K
    K --> ETL
    ETL --> DL
    ETL --> DW
    DW --> Cache
    Cache --> API
    DW --> BI
    DL --> ML
```

## Réseau — VLANs et zones

```mermaid
flowchart TB
    subgraph Internet["Internet"]
        Client[Clients externes]
    end

    subgraph DMZ["DMZ - Zone démilitarisée"]
        FW1[Firewall externe]
        WAF[WAF]
        LB[Load Balancer]
    end

    subgraph AppZone["Zone applicative"]
        FW2[Firewall interne]
        subgraph VLAN10["VLAN 10 - Frontend"]
            Web1[Web Server 1]
            Web2[Web Server 2]
        end
        subgraph VLAN20["VLAN 20 - Backend"]
            App1[App Server 1]
            App2[App Server 2]
        end
    end

    subgraph DataZone["Zone données"]
        subgraph VLAN30["VLAN 30 - Bases"]
            DB1[(DB Primaire)]
            DB2[(DB Réplica)]
        end
    end

    Client --> FW1
    FW1 --> WAF
    WAF --> LB
    LB --> Web1 & Web2
    Web1 & Web2 --> FW2
    FW2 --> App1 & App2
    App1 & App2 --> DB1
    DB1 --> DB2
```

## Diagramme de composants (architecture microservices)

```mermaid
flowchart TD
    subgraph Gateway["API Gateway"]
        GW[Kong / Traefik]
    end

    subgraph Services["Microservices"]
        US[User Service]
        PS[Product Service]
        OS[Order Service]
        NS[Notification Service]
    end

    subgraph Data["Couche données"]
        UDB[(Users DB)]
        PDB[(Products DB)]
        ODB[(Orders DB)]
    end

    subgraph Infra["Infrastructure"]
        MQ[[RabbitMQ]]
        Cache[(Redis)]
        REG[Service Registry]
    end

    GW --> US & PS & OS
    US --> UDB
    PS --> PDB
    OS --> ODB
    OS --> MQ
    MQ --> NS
    US --> Cache
    PS --> Cache
    US & PS & OS -.-> REG
```
