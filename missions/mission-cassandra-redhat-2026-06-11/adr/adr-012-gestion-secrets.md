---
title: "ADR-012 — Gestion des secrets"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-012 : Gestion des secrets

## Statut

Propose

## Contexte

Cassandra stocke par defaut les mots de passe des keystores en clair dans cassandra.yaml. PCI-DSS Req. 3.5 exige la protection des cles cryptographiques. Deux options : fichiers locaux proteges par permissions OS, ou gestionnaire de secrets centralise (Vault).

## Drivers de decision

- PCI-DSS Req. 3.5 : protection des cles cryptographiques
- ISO 27001 A.8.24 : gestion des cles
- Simplicite deploiement initial vs robustesse a terme
- HA (C-004) — Vault down au demarrage = noeud bloque

## Hypotheses et contraintes

### Hypotheses
- H-008 : Equipes d'exploitation competentes ou a former — la gestion des secrets par fichiers locaux est plus simple a operer initialement
- H-SEC-003 : VLAN dedie pour le cluster Cassandra — les fichiers de secrets sont proteges par la segmentation reseau en complement des permissions OS

### Contraintes
- C-004 : HA obligatoire — Vault down au demarrage bloquerait un noeud Cassandra, fichiers locaux sans dependance externe
- C-006 : PCI-DSS Req. 3.5 — protection des cles cryptographiques obligatoire
- C-007 : ISO 27001 A.8.24 — gestion des cles documentee

## Options considerees

### Option A : Fichiers locaux proteges par permissions OS
Permissions 600, proprietaire cassandra:cassandra, SELinux, auditd. Simple, pas de dependance.

### Option B : Vault (HashiCorp) avec injection centralisee
Secrets jamais en clair sur filesystem. Rotation automatique. Audit centralise. Mais infrastructure Vault a deployer, dependance au demarrage.

## Decision

**Option A — Fichiers locaux** pour le deploiement initial, avec migration planifiee vers Vault (H+3-6 mois).

Mesures compensatoires : permissions 600, SELinux Enforcing (ADR-010 phase 3), auditd sur fichiers critiques, pas d'acces root partage.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-007

## Consequences

### Positives
- Aucune dependance externe au demarrage
- Deploiement immediat
- Resilience maximale (secrets locaux)

### Negatives
- Mots de passe en clair dans cassandra.yaml (risque si acces shell compromis)
- Rotation manuelle des secrets sur chaque noeud
- PCI-DSS Req. 3.5 partiellement conforme

### Neutres
- Migration vers Vault planifiee a moyen terme

## Risques associes

- **RS-006** (Moyenne, ouvert) : Dependance Vault au demarrage (pour la phase Vault).

## Conditions de validation

1. Permissions 600 verifiees sur cassandra.yaml, keystores, truststores
2. Regles auditd sur les fichiers sensibles actives
3. Plan de migration Vault documente avec echeance

## Reversibilite

Reversible dans les deux sens. Migration Vault → local ou local → Vault sans impact sur les donnees. Cout : moyen (scripts d'integration a developper pour Vault).
