---
title: "Diagramme de securite — Zones de confiance et controles"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-diagram-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
type: securite-zones
format: mermaid
sources:
  - analyses/architecture-securite.md (CS-1 a CS-8)
  - analyses/architecture-infrastructure.md (CH-INF-3 VLAN, CH-INF-5 monitoring)
adr_references:
  - CS-1 — PasswordAuthenticator (initial) puis mTLS
  - CS-2 — TLS internode_encryption=all
  - CS-3 — TLS client obligatoire
  - CS-4 — RBAC + CIDRAuthorizer + DDM
  - CS-5 — Durcissement CIS Benchmark RHEL 9 niveau 2
  - CS-6 — LUKS + NBDE chiffrement au repos
  - CS-7 — Gestion secrets locale puis Vault
  - CS-8 — Audit logging + auditd
---

# Diagramme de securite — Zones de confiance et controles

## Description

Vue de l'architecture de securite du cluster Cassandra 5.0 organise en zones de confiance
avec les controles de securite appliques a chaque frontiere et couche.
Conforme aux exigences RGPD (Art. 32), PCI-DSS (Req. 1-4, 7-8, 10) et ISO 27001 (A.5, A.8).

## Diagramme principal — Zones de confiance

```mermaid
flowchart TB
    subgraph ZONE_UNTRUSTED["Zone Non-fiable"]
        direction TB
        USERS["Utilisateurs\nApplications clientes"]
    end

    subgraph ZONE_CLIENT["Zone Client — VLAN-DATA"]
        direction TB
        TLS_CLIENT["Controle frontiere\n- TLS 1.3 obligatoire port 9142\n- PasswordAuthenticator\n- CIDRAuthorizer filtrage IP\n- Audit logging AUTH"]
    end

    subgraph ZONE_CLUSTER["Zone Cluster — VLAN-CLUSTER"]
        direction TB

        subgraph NODE["Noeud Cassandra — Defense en profondeur"]
            direction TB

            subgraph OS_HARDENING["Durcissement OS — RHEL 9"]
                CIS["CIS Benchmark niveau 2\nSELinux Enforcing\nfirewalld deny-by-default\nauditd fichiers critiques\nSSH cles uniquement"]
            end

            subgraph CASSANDRA_AUTH["Authentification et Autorisation"]
                AUTH["PasswordAuthenticator\nbcrypt hash\nCompte cassandra desactive\nSuperutilisateur custom"]
                RBAC["CassandraAuthorizer\nRBAC par keyspace/table\nHeritage de roles\nPrincipe moindre privilege"]
                CIDR["CassandraCIDRAuthorizer\nFiltrage par sous-reseau\nRestriction IP source"]
                DDM["Dynamic Data Masking\nmask_inner, mask_hash\nPermissions UNMASK\nProtection colonnes sensibles"]
            end

            subgraph CRYPTO["Chiffrement"]
                TLS_NODE["TLS inter-noeuds\ninternode_encryption=all\nTLS 1.3 AES-256-GCM\nACCP Amazon Corretto"]
                LUKS["LUKS dm-crypt\nAES-256-XTS\nChiffrement disque complet\nNBDE Clevis/Tang\nDeverrouillage reseau"]
            end

            subgraph AUDIT_LOG["Journalisation et Audit"]
                CASS_AUDIT["Audit Logging Cassandra\nBinAuditLogger\nblock=true PCI-DSS\nCategories AUTH DCL DDL DML"]
                OS_AUDIT["auditd RHEL 9\nAcces cassandra.yaml\nAcces keystores\nConnexions SSH\nCommandes sudo"]
            end

            subgraph SECRETS["Gestion des secrets"]
                LOCAL_SECRETS["Phase initiale\nFichiers locaux\nPermissions 600\ncassandra:cassandra\nSELinux confine"]
                VAULT_FUTURE["Phase H+3-6 mois\nHashiCorp Vault\nInjection centralisee\nRotation automatique\nAudit acces secrets"]
            end
        end
    end

    subgraph ZONE_MONITORING["Zone Monitoring — VLAN-MGMT"]
        direction TB
        PROM["Prometheus\nScrape metriques\nPort 9103"]
        GRAFANA["Grafana\nDashboards\nAlertes"]
        SIEM["SIEM\nArchivage logs audit\nRetention 12 mois\nPCI-DSS Req. 10.7"]
    end

    subgraph ZONE_BACKUP["Zone Sauvegarde — VLAN-MGMT"]
        direction TB
        MEDUSA_SEC["Medusa\nSFTP chiffre\nSnapshots externalises\nVerification integrite"]
    end

    USERS -->|"1. TLS 1.3 obligatoire\n2. Authentification\n3. Filtrage CIDR"| TLS_CLIENT
    TLS_CLIENT -->|"Connexion autorisee"| AUTH
    AUTH --> RBAC
    RBAC --> CIDR
    CIDR --> DDM

    NODE <-->|"TLS inter-noeuds\ninternode_encryption=all"| TLS_NODE

    CASS_AUDIT -->|"Archive\ncentralisee"| SIEM
    OS_AUDIT -->|"Archive\ncentralisee"| SIEM
    PROM -->|"Scrape\nVLAN-MGMT"| NODE
    PROM --> GRAFANA

    MEDUSA_SEC -->|"SFTP\nchiffre"| NODE

    LOCAL_SECRETS -.->|"Migration\nH+3-6 mois"| VAULT_FUTURE

    style ZONE_UNTRUSTED fill:#ffcdd2,stroke:#c62828,stroke-width:3px
    style ZONE_CLIENT fill:#fff9c4,stroke:#f9a825,stroke-width:3px
    style ZONE_CLUSTER fill:#c8e6c9,stroke:#2e7d32,stroke-width:3px
    style ZONE_MONITORING fill:#bbdefb,stroke:#1565c0,stroke-width:2px
    style ZONE_BACKUP fill:#e1bee7,stroke:#6a1b9a,stroke-width:2px
    style NODE fill:#e8f5e9,stroke:#388e3c,stroke-width:2px

    style OS_HARDENING fill:#dcedc8,stroke:#558b2f
    style CASSANDRA_AUTH fill:#c8e6c9,stroke:#2e7d32
    style CRYPTO fill:#b3e5fc,stroke:#0277bd
    style AUDIT_LOG fill:#fff3e0,stroke:#e65100
    style SECRETS fill:#f3e5f5,stroke:#6a1b9a
```

## Diagramme de defense en profondeur — Couches de securite

```mermaid
flowchart LR
    subgraph L1["Couche 1 — Reseau"]
        FW["firewalld\ndeny-by-default"]
        VLAN["Segmentation VLAN\n3 zones isolees"]
        CIDR_L1["CIDRAuthorizer\nFiltrage IP applicatif"]
    end

    subgraph L2["Couche 2 — Transport"]
        TLS_C["TLS 1.3 client\nport 9142"]
        TLS_N["TLS 1.3 inter-noeuds\nport 7001"]
        ACCP["ACCP Amazon Corretto\nAES-256-GCM\nAcceleration AES-NI"]
    end

    subgraph L3["Couche 3 — Authentification"]
        PWD["PasswordAuthenticator\nbcrypt"]
        MTLS_F["mTLS futur\nMutualTlsAuthenticator\nSPIFFE X.509"]
    end

    subgraph L4["Couche 4 — Autorisation"]
        RBAC_L4["CassandraAuthorizer\nRBAC granulaire"]
        DDM_L4["Dynamic Data Masking\nColonnes sensibles"]
    end

    subgraph L5["Couche 5 — Donnees au repos"]
        LUKS_L5["LUKS AES-256-XTS\nChiffrement disque"]
        NBDE_L5["NBDE Clevis/Tang\nDeverrouillage reseau"]
    end

    subgraph L6["Couche 6 — OS"]
        SEL["SELinux Enforcing\nProfil custom Cassandra"]
        CIS_L6["CIS Benchmark\nNiveau 2 RHEL 9"]
    end

    subgraph L7["Couche 7 — Audit"]
        AUDIT_L7["Audit Logging\nCassandra + auditd"]
        SIEM_L7["SIEM\nArchivage 12 mois"]
    end

    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7

    style L1 fill:#ffcdd2,stroke:#c62828
    style L2 fill:#ffe0b2,stroke:#e65100
    style L3 fill:#fff9c4,stroke:#f9a825
    style L4 fill:#dcedc8,stroke:#558b2f
    style L5 fill:#b3e5fc,stroke:#0277bd
    style L6 fill:#e1bee7,stroke:#6a1b9a
    style L7 fill:#eceff1,stroke:#455a64
```

## Mapping conformite

| Couche | Controle | RGPD | PCI-DSS | ISO 27001 |
|--------|----------|------|---------|-----------|
| Reseau | firewalld + VLAN + CIDRAuthorizer | Art. 32 | Req. 1.3 | A.13 |
| Transport | TLS 1.3 inter-noeuds et client | Art. 32 | Req. 4.1, 4.2 | A.8.24 |
| Authentification | PasswordAuthenticator | Art. 32 | Req. 8.2-8.6 | A.5.17 |
| Autorisation | RBAC + DDM | Art. 25, 32 | Req. 3.3, 7 | A.5.15-5.18 |
| Repos | LUKS + NBDE | Art. 32 | Req. 3.4 | A.8.24 |
| OS | CIS Benchmark + SELinux | Art. 32 | Req. 2.2 | A.8.9 |
| Audit | Audit logging + auditd + SIEM | Art. 30, 33 | Req. 10 | A.8.15-8.16 |
