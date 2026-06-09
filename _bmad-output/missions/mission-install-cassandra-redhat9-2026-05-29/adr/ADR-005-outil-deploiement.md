---
title: "ADR-005 : Outil de déploiement"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-005 : Outil de déploiement

## Contexte

Le déploiement d'un cluster Cassandra 6 nœuds en air-gapped exige un outil garantissant la reproductibilité, l'idempotence et la capacité d'orchestration des opérations jour 2 (rolling updates, rolling restarts, réparations). L'outil doit fonctionner sans connexion Internet.

## Décision

Utiliser **Ansible en mode offline** (playbooks + artefacts embarqués), exécuté depuis un nœud de contrôle interne (bastion).

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — Déploiement manuel** | Procédure documentée exécutée manuellement | 65 |
| **B — Ansible offline** | Playbooks Ansible avec artefacts embarqués — **retenue** | 123 |
| **C — Red Hat Satellite** | Gestion centralisée packages/patches | 89 |

## Justification

- **Reproductibilité** : même résultat garanti sur chaque nœud, éliminant les dérives de configuration.
- **Idempotence** : réexécution sans risque.
- **Auditabilité** : les playbooks constituent la documentation exécutable du déploiement.
- **Rolling updates natifs** : gestion séquentielle des nœuds via `serial: 1`.
- **Templates Jinja2** : génération de `cassandra.yaml` paramétrique par nœud (listen_address, rack, etc.).
- Ansible est disponible dans les dépôts RHEL 9.
- Red Hat Satellite est surdimensionné pour un périmètre de 6 nœuds et ne remplace pas Ansible pour l'orchestration applicative.

## Conséquences

- Un investissement initial est nécessaire pour écrire les playbooks.
- L'équipe doit disposer de compétences Ansible.
- Un nœud de contrôle Ansible doit être provisionné (peut être le bastion existant).
- Les secrets (mots de passe Cassandra, keystores TLS) doivent être chiffrés via Ansible Vault.

## Risques associés

- **[OPT-ALERTE-04]** Les playbooks manipulent des secrets. Ansible Vault est obligatoire — ne jamais stocker de secrets en clair.
- **[OPT-ALERTE-05]** Compétences Ansible requises dans l'équipe. Prévoir un plan de formation ou de transfert de compétences.
