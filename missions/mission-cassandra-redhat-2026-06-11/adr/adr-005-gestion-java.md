---
title: "ADR-005 — Gestion Java (JVM)"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-005 : Gestion Java (JVM)

## Statut

Propose

## Contexte

Cassandra 5.0 supporte Java 11 et Java 17 en runtime (F-001). Le choix porte sur la distribution JDK a installer sur RHEL 9.

## Drivers de decision

- Integration RHEL 9 (C-001) — gestion unifiee des paquets
- Conformite PCI-DSS/ISO 27001 — tracabilite des patches securite
- Performance — optimisations Java 17 (5-10% latence P99)
- Cycle de patching unifie OS+Java+Cassandra

## Hypotheses et contraintes

### Hypotheses
- H-005 : JVM OpenJDK 17 sera utilisee — recommandation Cassandra 5.0 pour les optimisations de latence P99 (5-10%)

### Contraintes
- C-001 : RHEL 9 impose — le paquet OpenJDK 17 doit provenir des depots officiels Red Hat
- C-002 : Apache Cassandra 5.0 impose — supporte Java 11 et 17, mais Java 17 est recommande
- C-006 : PCI-DSS — tracabilite des patches securite Java imposee, cycle patching unifie OS+Java

## Options considerees

### Option A : OpenJDK 17 Red Hat (paquet RHEL)
Integration YUM/DNF native, support Red Hat, cycle patching RHEL, Java 17 LTS. Commande documentee officiellement pour RHEL.

### Option B : Eclipse Temurin (Adoptium) JDK 17
Builds TCK-certified, cycle release aligne upstream, mais depot tiers a auditer, pas de support Red Hat.

## Decision

**Option A — OpenJDK 17 Red Hat** est recommandee.

Score 126/135 soit 93%. Integration native RHEL 9, support Red Hat, cycle patching unifie. Meme codebase OpenJDK 17, performances identiques.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-solution.md` — section CH-005

## Consequences

### Positives
- Un seul canal de mise a jour (RHEL YUM/DNF)
- Support Red Hat pour les CVE Java
- Coherent avec la methode d'installation RPM (ADR-002)

### Negatives
- Version Java peut etre en retard de 1-4 semaines vs upstream
- Configuration cross-version (build Java 11, run Java 17)

## Risques associes

Aucun risque eleve identifie pour ce choix.

## Conditions de validation

Aucune condition bloquante.

## Reversibilite

Reversible. Migration vers Temurin possible par installation du paquet Adoptium et configuration alternatives. Cout : faible.
