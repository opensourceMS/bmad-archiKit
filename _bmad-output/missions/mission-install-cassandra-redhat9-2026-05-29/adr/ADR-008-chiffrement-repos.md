---
title: "ADR-008 : Chiffrement au repos"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-008 : Chiffrement au repos

## Contexte

La protection des données stockées sur les disques des nœuds Cassandra est requise pour la conformité RGPD (art. 32), IEC 62443 SL3 et NIS2. Le mécanisme choisi doit couvrir l'intégralité des données (SSTables, commit logs, caches, swap) et être transparent pour l'application Cassandra.

## Décision

Chiffrer les volumes de données via **LUKS2** (Linux Unified Key Setup) sur tous les nœuds du cluster.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — LUKS** | Chiffrement au niveau block device — **retenue** | 108 |
| **B — TDE Cassandra** | Transparent Data Encryption (expérimental) | 57 |
| **C — Sans chiffrement** | Protection par contrôles d'accès OS uniquement | 84 |

## Justification

- **Transparent pour Cassandra** : aucune modification de configuration Cassandra requise.
- **Couverture complète** : données, commit logs, caches, fichiers temporaires, swap.
- **Maturité** : LUKS2 est intégré nativement à RHEL 9, supporté par Red Hat, compatible FIPS 140-2.
- **Performance acceptable** : overhead I/O de 5-15% avec AES-NI (accélération matérielle CPU).
- Le TDE Cassandra (B) est **exclu** : statut expérimental, couverture incomplète (commit logs non chiffrés), retour d'expérience insuffisant.
- L'absence de chiffrement (C) expose à des risques de non-conformité RGPD et NIS2.

## Conséquences

- Configuration LUKS2 avec `aes-xts-plain64`, clé 512 bits.
- Déverrouillage automatique via Clevis + Tang server interne (ou TPM 2.0 si disponible).
- Volumes chiffrés : `data_file_directories`, `commitlog_directory`, `saved_caches_directory`, swap.
- Overhead I/O à intégrer dans le dimensionnement stockage (facteur de réduction 10% sur les IOPS attendus).

## Risques associés

- **[SEC-ALERTE-02]** Perte des clés LUKS = perte irréversible des données. Un processus d'escrow sécurisé (stockage hors-ligne des clés de récupération dans un coffre-fort physique) est un **prérequis absolu**.
- **[INFRA-ALERTE-01]** L'overhead LUKS doit être pris en compte dans le dimensionnement des IOPS.
- Complexité du déverrouillage au boot en air-gapped (nécessite Clevis/Tang ou TPM ou passphrase manuelle).
