---
title: "ADR-009 : Durcissement OS"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-009 : Durcissement OS

## Contexte

Les serveurs RHEL 9 hébergeant Cassandra doivent être durcis conformément aux exigences IEC 62443 (environnement industriel SCADA) et aux bonnes pratiques de sécurité. Le profil de durcissement doit rester compatible avec le fonctionnement de Cassandra et de la JVM.

## Décision

Appliquer le profil **CIS Benchmark RHEL 9 Level 1 Server** comme base, complété par des contrôles spécifiques **IEC 62443**.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — CIS Level 1** | Profil CIS natif RHEL 9 — **retenue (comme base)** | 97 |
| **B — DISA STIG** | Profil militaire américain, très restrictif | 81 |
| **C — Custom CIS + IEC 62443** | Profil personnalisé combinant CIS et IEC 62443 | 92 |

## Justification

- **Standard reconnu internationalement** : CIS Benchmark est largement adopté et reconnu par les auditeurs.
- **Profil natif RHEL 9** : disponible via `scap-security-guide` et automatisable avec OpenSCAP.
- **Level 1** : équilibre entre sécurité et opérabilité, compatible avec Cassandra après ajustements ciblés.
- DISA STIG est trop restrictif et risque de bloquer le fonctionnement de Cassandra (restrictions réseau, auditd intensif).
- L'approche progressive CIS L1 + compléments IEC 62443 est retenue de facto.

## Conséquences

**Exceptions Cassandra documentées :**
- `nofile` / `nproc` / `memlock` : limites élevées requises par Cassandra.
- THP (Transparent Huge Pages) : désactivé (contraire à certaines recommandations CIS).
- Ports ouverts : 7000/7001 (internode), 9042 (CQL), 7199 (JMX), 9103 (Prometheus).
- SELinux : politique custom pour les répertoires de données Cassandra.

**Contrôles complémentaires IEC 62443 :**
- `auditd` : règles d'audit sur les fichiers de configuration Cassandra et les keystores.
- Bannière de connexion SSH conforme IEC 62443.
- Désactivation des services inutiles.
- Chaque exception documentée dans un registre de dérogations signé par le RSSI.

## Risques associés

- **[SEC-ALERTE-03]** Le profil de durcissement doit être testé en pré-production avec Cassandra en charge avant application en production. Un durcissement mal calibré peut provoquer des dysfonctionnements silencieux.
