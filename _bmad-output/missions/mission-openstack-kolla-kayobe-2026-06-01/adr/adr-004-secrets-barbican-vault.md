---
title: "ADR-004 — Choix de Barbican + HashiCorp Vault pour la gestion des secrets et PKI"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-decision-writer"
created: 2026-06-01
status: accepté
---

# ADR-004 : Choix de Barbican + HashiCorp Vault pour la gestion des secrets et PKI

## Statut
Accepté

## Contexte
La conformité HDS/ISO 27001 exige une gestion rigoureuse des clés cryptographiques (chiffrement des volumes Cinder, protection des secrets de service) et une PKI automatisée pour les certificats TLS de tous les services OpenStack (rotation obligatoire, audit trail complet). Le backend `simple-crypto` de Barbican, qui stocke la clé master en clair dans un fichier de configuration, est insuffisant pour satisfaire ces exigences. Par ailleurs, la gestion manuelle des certificats TLS (génération, rotation, révocation) représente un risque opérationnel majeur dans un environnement avec TLS activé sur tous les endpoints internes et externes.

## Décision
**Barbican + HashiCorp Vault** est retenu comme solution de gestion des secrets et PKI. Barbican assure l'interface OpenStack standard (API de gestion des clés pour le chiffrement Cinder LUKS), tandis que Vault fournit le stockage sécurisé des secrets (backend Barbican via le plugin `castellan`), la PKI automatisée (CA intermédiaire en ligne avec rotation automatique des certificats à 90 jours), et l'audit trail détaillé de chaque accès. Vault est déployé en cluster HA (3 nœuds, Raft storage backend) sur les VMs d'infrastructure Kayobe.

## Options considérées

| Critère (poids) | Barbican + Vault | Barbican standalone | cert-manager (K8s) |
|---|---|---|---|
| **Performance** (5%) | 8/10 — Overhead minimal | 9/10 — Local, rapide | 7/10 — API distante |
| **Haute disponibilité** (15%) | 9/10 — Vault HA Raft, Barbican HA | 7/10 — Barbican HA, clé master SPOF | 8/10 — K8s HA |
| **Complexité opérationnelle** (20%) | 5/10 — Vault cluster à gérer | 8/10 — Natif Kolla | 3/10 — K8s requis, hors périmètre |
| **Conformité HDS** (30%) | 10/10 — Audit trail, HSM, PKI auto | 5/10 — simple-crypto insuffisant | 4/10 — Inadapté au contexte |
| **Coût** (15%) | 6/10 — Vault Enterprise payant, HSM optionnel | 8/10 — Gratuit (simple-crypto) | 7/10 — Open source mais K8s à gérer |
| **Compétences équipe** (15%) | 5/10 — Expertise Vault requise | 8/10 — Natif OpenStack | 4/10 — Expertise K8s requise |
| **Score pondéré** | **7.15** | **6.90** | **4.50** |

## Conséquences

### Positives
- PKI automatisée via Vault (CA Root offline + CA intermédiaire en ligne) — rotation automatique des certificats TLS à 90 jours sans intervention humaine
- Audit trail détaillé dans Vault de chaque accès aux secrets — exigence HDS/ISO 27001 satisfaite nativement
- Chiffrement des volumes Cinder (LUKS + Barbican) avec clés stockées dans Vault — protection des données de santé au repos
- Support HSM (Hardware Security Module) pour la protection des master keys (FIPS 140-2 Level 2+) — extensible si l'exigence se précise
- Rotation automatisée des mots de passe des comptes de service OpenStack (64 caractères, 90 jours)
- Architecture PKI hiérarchique (Root CA 10 ans → Intermediate CA 3 ans → Leaf certs 90 jours) avec algorithme ECDSA P-384

### Négatives
- Complexité opérationnelle : cluster Vault HA (3 nœuds) à maintenir, procédure d'unseal à gérer (auto-unseal recommandé via Transit ou HSM)
- Coût potentiel : Vault Community Edition (BSL) est gratuit, mais l'Enterprise (namespaces, DR replication, HSM auto-unseal) est payant (~$0.03/heure/instance)
- Intégration Barbican-Vault via le plugin `castellan` nécessite une configuration Kolla-Ansible customisée (non nativement intégrée mais bien documentée)
- Expertise Vault requise dans l'équipe — prévoir formation

### Neutres
- Alternative pragmatique : démarrer avec Barbican standalone (`simple-crypto`) pour le MVP, avec un plan de migration vers Vault avant la certification HDS — la clé master doit alors être protégée par des contrôles compensatoires
- Les 3 nœuds Vault peuvent être colocalisés sur les VMs d'infrastructure Kayobe (2 Go RAM, 2 vCPU chacun) ou dédiés en configuration large

## Références
- Voir [Options solution — §5 Gestion des secrets / PKI](../analyses/options-solution.md)
- Voir [Architecture sécurité — §4 PKI et chiffrement](../analyses/securite.md)
- Voir [Architecture données — §4.3 Gestion des clés avec Vault](../analyses/donnees.md)
