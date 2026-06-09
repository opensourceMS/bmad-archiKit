---
title: "Index des ADR — Mission Cassandra RHEL 9"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
---

# Index des Architecture Decision Records (ADR)

## Mission

Installation Apache Cassandra 5.0 sur RHEL 9 — Environnement industriel IoT/SCADA air-gapped.

## Registre des décisions

| ADR | Titre | Décision | Source |
|---|---|---|---|
| [ADR-001](ADR-001-topologie-cluster.md) | Topologie cluster | 6 nœuds RF=3, 3 racks (2+2+2), NetworkTopologyStrategy | options-solution |
| [ADR-002](ADR-002-methode-installation.md) | Méthode d'installation | RPM via dépôt miroir interne | options-solution |
| [ADR-003](ADR-003-strategie-compaction.md) | Stratégie de compaction | TWCS pour workload time-series | options-solution |
| [ADR-004](ADR-004-distribution-java.md) | Distribution Java | OpenJDK 17 RHEL natif | options-solution |
| [ADR-005](ADR-005-outil-deploiement.md) | Outil de déploiement | Ansible offline | options-solution |
| [ADR-006](ADR-006-authentification.md) | Authentification | PasswordAuthenticator natif | options-securite |
| [ADR-007](ADR-007-chiffrement-transit.md) | Chiffrement en transit | mTLS complet (inter-nœud + client-nœud) | options-securite |
| [ADR-008](ADR-008-chiffrement-repos.md) | Chiffrement au repos | LUKS2 sur volumes de données | options-securite |
| [ADR-009](ADR-009-durcissement-os.md) | Durcissement OS | CIS Level 1 + compléments IEC 62443 | options-securite |
| [ADR-010](ADR-010-pki.md) | PKI | Manuelle OpenSSL + distribution Ansible | options-securite |
| [ADR-011](ADR-011-monitoring.md) | Monitoring | Prometheus + Grafana + JMX Exporter | options-infra |
| [ADR-012](ADR-012-backup.md) | Backup | Cassandra Medusa + copie NAS | options-infra |
| [ADR-013](ADR-013-modele-donnees.md) | Modèle de données | Partitionnement capteur+jour, multi-keyspace, TTL table-level, LOCAL_QUORUM | options-donnees |

## Statut

Toutes les décisions sont au statut **accepted** à la date du 2026-05-29.

## Alertes transverses

Les alertes suivantes sont référencées dans les ADR et doivent faire l'objet d'un suivi opérationnel :

| Réf. | Alerte | ADR concernés |
|---|---|---|
| SEC-ALERTE-01 | Chiffrement TLS dès le jour 1 | ADR-007 |
| SEC-ALERTE-02 | Escrow des clés LUKS | ADR-008 |
| SEC-ALERTE-03 | Test du profil de durcissement en pré-prod | ADR-009 |
| SEC-ALERTE-04 | Monitoring expiration des certificats | ADR-007, ADR-010 |
| SEC-ALERTE-06 | Désactivation du compte cassandra par défaut | ADR-006 |
| SEC-ALERTE-07 | Sécurisation JMX | ADR-011 |
| OPT-ALERTE-01 | Pas de mix TTL/non-TTL sur table TWCS | ADR-003 |
| OPT-ALERTE-02 | Backfill hors fenêtre TWCS | ADR-003 |
| OPT-ALERTE-03 | Synchronisation dépôt miroir | ADR-002 |
| OPT-ALERTE-04 | Secrets Ansible Vault | ADR-005 |
| OPT-ALERTE-05 | Compétences équipe | ADR-005 |
| INFRA-ALERTE-01 | Overhead LUKS sur dimensionnement | ADR-008 |
| INFRA-ALERTE-06 | JMX Exporter impact mémoire | ADR-011 |
| INFRA-ALERTE-07 | Backup ≠ réplication | ADR-012 |
| INFRA-ALERTE-08 | Test de restauration obligatoire | ADR-012 |
| DATA-ALERTE-01 | TTL homogène par table TWCS | ADR-003, ADR-013 |
| DATA-ALERTE-02 | Agrégats pré-calculés | ADR-013 |
| DATA-ALERTE-04 | gc_grace_seconds < fenêtre TWCS | ADR-003, ADR-013 |
