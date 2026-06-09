---
title: "ADR-006 : Authentification"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-006 : Authentification

## Contexte

L'accès au cluster Cassandra doit être authentifié conformément aux exigences IEC 62443 et NIS2. En environnement air-gapped, les comptes sont essentiellement applicatifs (machine-to-machine entre les applications SCADA/IoT et le cluster). La solution d'authentification ne doit pas introduire de dépendance à une infrastructure tierce.

## Décision

Utiliser **PasswordAuthenticator**, le mécanisme d'authentification natif de Cassandra, avec des mesures compensatoires de gouvernance.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — PasswordAuthenticator** | Authentification native Cassandra (bcrypt) — **retenue** | 114 |
| **B — LDAP** | Plugin communautaire vers annuaire LDAP/AD | 83 |
| **C — Kerberos (GSSAPI)** | Authentification par tickets Kerberos | 73 |

## Justification

- **Zéro dépendance externe** : fonctionne nativement sans infrastructure tierce, maximisant la résilience en air-gapped.
- **Adéquation au profil d'utilisation** : les comptes sont principalement des comptes applicatifs M2M, en nombre limité et prévisible.
- LDAP et Kerberos introduisent un point de défaillance unique pour l'authentification (indisponibilité annuaire/KDC = cluster inaccessible).
- Pas de plugin LDAP/Kerberos officiel dans Apache Cassandra OSS.
- La conformité IEC 62443 est satisfaite par les mesures compensatoires ci-dessous.

## Conséquences

**Mesures compensatoires obligatoires :**
- Politique de mots de passe : minimum 16 caractères, complexité imposée, rotation trimestrielle.
- Création d'un superutilisateur dédié, désactivation du compte `cassandra` par défaut.
- Réplication du keyspace `system_auth` en RF=3.
- Automatisation de la rotation des credentials via Ansible Vault.
- Documentation et audit des comptes actifs à chaque revue de sécurité.
- Utilisation de `CassandraAuthorizer` pour le principe du moindre privilège.

## Risques associés

- **[SEC-ALERTE-06]** Le compte `cassandra/cassandra` par défaut doit être désactivé après création d'un superutilisateur dédié.
- Dérive des comptes si la gouvernance n'est pas formalisée (comptes orphelins, mots de passe non rotés).
- Pas de MFA possible avec PasswordAuthenticator.
