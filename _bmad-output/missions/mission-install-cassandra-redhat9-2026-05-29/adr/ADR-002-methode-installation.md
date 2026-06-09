---
title: "ADR-002 : Méthode d'installation"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-002 : Méthode d'installation

## Contexte

L'installation de Cassandra 5.0 sur RHEL 9 en environnement air-gapped impose des contraintes d'approvisionnement des artefacts logiciels. La méthode choisie doit garantir l'intégration avec l'écosystème RHEL (systemd, SELinux, dnf), la traçabilité des versions installées et la reproductibilité des mises à jour.

## Décision

Installer Cassandra via **RPM à partir d'un dépôt YUM/DNF miroir interne**. Le dépôt miroir est alimenté manuellement depuis un poste connecté, puis synchronisé dans la zone air-gapped.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — Tarball** | Archive binaire extraite manuellement | 84 |
| **B — RPM / dépôt miroir** | Paquets RPM via dépôt dnf interne — **retenue** | 131 |
| **C — Conteneurs (Podman)** | Image OCI en Podman rootless | 83 |

## Justification

- **Intégration RHEL 9 native** : unit systemd, scripts post-install, politique SELinux standards.
- **Traçabilité** : `dnf history` fournit un audit trail complet des installations et mises à jour.
- **Gestion des dépendances** automatique via le résolveur dnf.
- **Mises à jour reproductibles** : `dnf update cassandra` applique les patches de manière cohérente sur les 6 nœuds.
- **Compatibilité air-gapped** : le dépôt miroir est un pattern éprouvé dans les environnements isolés.
- Les conteneurs sont écartés en raison de la complexité opérationnelle (overlay filesystem, volumes persistants, latence I/O) et du manque d'alignement avec les pratiques DBA industrielles.

## Conséquences

- Un dépôt miroir YUM interne doit être provisionné et maintenu (serveur bastion ou dédié).
- Un processus formalisé de synchronisation du dépôt avec veille sécurité (CVE Java, CVE Cassandra) doit être défini — fréquence mensuelle minimum.
- Les playbooks Ansible utilisent `dnf` comme module d'installation.

## Risques associés

- **[OPT-ALERTE-03]** Processus de synchronisation du dépôt miroir : si non formalisé, le dépôt peut devenir obsolète et exposer le cluster à des vulnérabilités connues.
- Dépendance aux RPM officiels du projet Apache Cassandra (disponibles sur le site officiel).
