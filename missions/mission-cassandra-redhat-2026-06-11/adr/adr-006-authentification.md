---
title: "ADR-006 — Authentification Cassandra"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-006 : Authentification Cassandra

## Statut

Propose

## Contexte

Cassandra 5.0 par defaut n'active aucune authentification (AllowAllAuthenticator). PCI-DSS Req. 8 et RGPD Art. 32 imposent un controle d'acces. Trois options : PasswordAuthenticator natif, LDAP/Kerberos externe, ou mTLS (MutualTlsAuthenticator, nouveau 5.0).

## Drivers de decision

- PCI-DSS Req. 8.2-8.6 : identification unique, MFA pour admin
- ISO 27001 A.5.15-5.17 : politique de controle d'acces
- Simplicite pour deploiement initial (H-008)
- HA obligatoire (C-004) — pas de SPOF d'authentification

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former — le PasswordAuthenticator est le plus simple a operer pour un deploiement initial
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — les controles d'authentification doivent etre calibres en consequence

### Contraintes
- C-004 : HA obligatoire — pas de SPOF d'authentification (exclut les solutions dependant d'un serveur LDAP unique)
- C-005 : RGPD Art. 32 — controle d'acces obligatoire pour la protection des donnees personnelles
- C-006 : PCI-DSS Req. 8 — identification unique et MFA pour acces administratifs
- C-007 : ISO 27001 A.5.15-5.17 — politique de controle d'acces documentee

## Options considerees

### Option A : PasswordAuthenticator
Natif, simple, bcrypt. Pas de MFA, pas de politique complexite native, pas de verrouillage.

### Option B : LDAP/Kerberos
Centralise, politique robuste. Plugin non officiel, dependance critique LDAP, complexe.

### Option C : mTLS (MutualTlsAuthenticator)
Securite maximale, Zero Trust. PKI requise, complexite operationnelle elevee.

## Decision

**Option A — PasswordAuthenticator** pour le deploiement initial, avec migration planifiee vers mTLS (Option C) a moyen terme (H+6 mois).

Controles compensatoires PCI-DSS : politique de complexite procedurale, supervision des echecs d'authentification via audit logging, segmentation reseau (firewalld, VLAN).

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-001

## Consequences

### Positives
- Deploiement rapide sans dependance externe
- Compatible avec tous les drivers CQL
- Pas de SPOF d'authentification

### Negatives
- Pas de MFA natif — controles compensatoires necessaires pour PCI-DSS
- Rotation des mots de passe manuelle
- Pas de verrouillage natif apres echecs

### Neutres
- Migration vers mTLS necessite une PKI (voir PO-SEC-003)

## Risques associes

- **RS-002** (Moyenne, en cours) : Absence de MFA natif — migration mTLS planifiee H+6 mois.

## Conditions de validation

1. Desactivation du compte par defaut cassandra/cassandra
2. Controles compensatoires documentes dans les runbooks
3. Audit logging active (voir ADR-018)

## Reversibilite

Reversible. Changement d'authenticator via cassandra.yaml + rolling restart. Cout : faible.
