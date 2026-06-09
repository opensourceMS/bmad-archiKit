---
title: "ADR-004 : Distribution Java"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-004 : Distribution Java

## Contexte

Apache Cassandra 5.0 requiert Java 17. En environnement air-gapped sur RHEL 9, le choix de la distribution JDK doit minimiser les artefacts supplémentaires à gérer et garantir la compatibilité avec le profil de sécurité du système (SELinux, FIPS).

## Décision

Utiliser **OpenJDK 17 fourni par les paquets RHEL 9** (`java-17-openjdk`), maintenu par Red Hat.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — OpenJDK 17 RHEL** | Package `java-17-openjdk` natif RHEL 9 — **retenue** | 107 |
| **B — Eclipse Temurin 17** | Build Adoptium, artefact externe | 66 |

## Justification

- **Zéro artefact supplémentaire** : le JDK est déjà disponible dans le dépôt miroir RHEL.
- **Intégration native** : géré par dnf, patches de sécurité alignés sur les cycles RHEL, compatibilité SELinux et FIPS validée.
- **Support Red Hat** : couvert par la souscription RHEL existante.
- La différence de performances avec Temurin est négligeable pour ce cas d'usage.

## Conséquences

- Le cycle de patches JDK suit le calendrier Red Hat (potentiellement légèrement décalé par rapport aux releases upstream OpenJDK).
- La heap JVM doit être configurée entre 8 et 16 Go (indépendamment de la RAM totale du serveur).

## Risques associés

- Risque faible. Les patches de sécurité Java critiques sont généralement disponibles rapidement dans les dépôts RHEL.
