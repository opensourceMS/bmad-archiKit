---
title: "ADR-010 : PKI"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-010 : PKI

## Contexte

Le mTLS complet (ADR-007) nécessite une infrastructure de gestion des certificats. En environnement air-gapped, la PKI doit fonctionner sans connexion réseau externe. Le périmètre initial est limité à 6 nœuds Cassandra et quelques applications clientes.

## Décision

Mettre en place une **PKI interne manuelle basée sur OpenSSL**, avec distribution automatisée des certificats via **Ansible**.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — PKI manuelle OpenSSL** | CA interne + scripts Ansible — **retenue** | 88 |
| **B — HashiCorp Vault** | PKI automatisée via Vault offline | 92 |
| **C — EJBCA** | CA complète avec interface web | 65 |

## Justification

- **Proportionnée au périmètre** : 6 nœuds + quelques clients ne justifient pas l'infrastructure d'un Vault ou d'un EJBCA.
- **Zéro infrastructure supplémentaire** : OpenSSL est disponible nativement sur RHEL 9.
- **Parfaitement adaptée à l'air-gapped** : aucune dépendance réseau.
- **Note** : le score de Vault (92) est supérieur, mais la recommandation tient compte du ratio coût/bénéfice pour le périmètre initial. Si le périmètre PKI s'élargit (Kafka, Elasticsearch, etc.), Vault deviendra pertinent.

**Configuration retenue :**
- CA racine : RSA 4096 bits ou EC P-384, validité 10 ans, stockée hors-ligne.
- CA intermédiaire : RSA 4096 bits ou EC P-384, validité 5 ans, utilisée pour l'émission.
- Certificats serveur/client : RSA 2048 bits minimum ou EC P-256, validité 1 an.

## Conséquences

- Scripts Ansible pour la génération et le déploiement des keystores/truststores PKCS12.
- Registre des certificats émis (fichier CSV) avec dates d'expiration.
- Alertes de renouvellement 30 jours avant expiration (cron + notification).
- Révocation manuelle par redistribution du truststore (pas de CRL/OCSP).

## Risques associés

- **[SEC-ALERTE-04]** Les certificats expirent silencieusement. Monitoring des dates d'expiration obligatoire.
- Risque d'erreur humaine lors de l'émission ou du renouvellement (format des certificats, SANs).
- Réévaluer cette décision si le périmètre PKI s'élargit au-delà de Cassandra.
