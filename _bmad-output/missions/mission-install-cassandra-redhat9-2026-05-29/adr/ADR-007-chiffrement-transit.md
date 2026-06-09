---
title: "ADR-007 : Chiffrement en transit"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-decision-writer"
created: 2026-05-29
status: accepted
---

# ADR-007 : Chiffrement en transit

## Contexte

Les communications du cluster Cassandra (inter-nœud et client-nœud) transportent des données industrielles sensibles. La conformité IEC 62443 SL3 et NIS2 exige le chiffrement de toutes les données en transit et l'authentification mutuelle des parties communicantes.

## Décision

Déployer **mTLS complet** (authentification mutuelle TLS) sur les deux canaux : inter-nœud et client-nœud.

## Options considérées

| Option | Description | Score |
|---|---|:---:|
| **A — TLS complet (CA interne)** | TLS inter-nœud + client-nœud, sans mTLS client | 91 |
| **B — TLS client seul** | Chiffrement uniquement des connexions CQL | 64 |
| **C — mTLS complet** | Authentification mutuelle sur les deux canaux — **retenue** | 93 |

## Justification

- **Conformité IEC 62443 SL3** : authentification forte par certificat, defense in depth.
- **Double authentification** : certificat TLS + credentials CQL — un client sans certificat valide est rejeté même avec des credentials valides.
- **Protection inter-nœud** : chiffrement complet du trafic gossip et streaming.
- L'option TLS client seul (B) est non conforme IEC 62443 SL2+ et expose le trafic inter-nœud.
- Cassandra 5.0 supporte le hot-reload des certificats (`nodetool reloadssl`), facilitant le renouvellement sans interruption.

## Conséquences

- Chaque nœud Cassandra dispose d'un keystore (certificat serveur + clé privée) et d'un truststore (certificat CA).
- Chaque application cliente SCADA/IoT doit disposer de son propre keystore avec un certificat signé par la CA interne.
- Configuration `cassandra.yaml` : `internode_encryption: all`, `require_client_auth: true`.
- Protocole : TLSv1.3 préféré, TLSv1.2 minimum. Cipher suites restreintes aux suites AES-GCM 256 bits.

## Risques associés

- **[SEC-ALERTE-01]** Le chiffrement TLS doit être configuré **avant le premier démarrage** du cluster en production.
- **[SEC-ALERTE-04]** Les certificats TLS expirent silencieusement. Un processus de monitoring des dates d'expiration est obligatoire.
- Complexité opérationnelle accrue pour le provisionnement des certificats client.
- Compatibilité à valider avec les drivers CQL des applications IoT existantes (certains clients légers peuvent ne pas supporter mTLS).
