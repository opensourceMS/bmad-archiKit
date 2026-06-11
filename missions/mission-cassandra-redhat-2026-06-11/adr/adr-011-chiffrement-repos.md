---
title: "ADR-011 — Chiffrement au repos"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: propose
---

# ADR-011 : Chiffrement au repos

## Statut

Propose

## Contexte

PCI-DSS Req. 3.4 impose que les donnees de carte soient illisibles sur le support physique. Cassandra 5.0 Apache ne fournit pas de TDE native (fonctionnalite DSE uniquement). LUKS (dm-crypt) est la solution standard RHEL 9. DDM ne protege pas les SSTables sur disque (F-SEC-008).

## Drivers de decision

- PCI-DSS Req. 3.4 : chiffrement donnees de carte au repos — bloquant
- PCI-DSS Req. 3.5 : protection des cles de chiffrement
- Menace M-006 : vol de disque ou acces physique
- RGPD Art. 32 : chiffrement comme mesure technique

## Hypotheses et contraintes

### Hypotheses
- H-SEC-001 : Le cluster peut heberger des donnees sensibles — si des donnees de carte (PCI-DSS) sont stockees, le chiffrement au repos est une exigence bloquante
- H-SEC-002 : Processeurs supportent AES-NI — impact I/O LUKS 2-5% suppose AES-NI disponible
- H-006 : Serveurs equipes de disques SSD dedies — LUKS s'applique sur les partitions de stockage Cassandra

### Contraintes
- C-005 : RGPD Art. 32 — chiffrement comme mesure technique de protection des donnees personnelles
- C-006 : PCI-DSS Req. 3.4 — donnees de carte illisibles sur support physique, Req. 3.5 — protection des cles de chiffrement

## Options considerees

### Option A : LUKS (dm-crypt) avec NBDE (Clevis/Tang)
Chiffrement transparent au niveau block device. AES-256-XTS. Deverrouillage automatique via reseau local (NBDE). Impact 2-5% I/O avec AES-NI.

### Option B : Pas de chiffrement au repos
Non conforme PCI-DSS Req. 3.4. Donnees lisibles sur support physique.

## Decision

**Option A — LUKS avec NBDE.** Exigence reglementaire bloquante (PCI-DSS Req. 3.4). L'option B rend la conformite PCI-DSS impossible.

## Matrice de decision associee

Voir : `missions/mission-cassandra-redhat-2026-06-11/matrices/matrice-securite.md` — section CH-SEC-006

## Consequences

### Positives
- Conformite PCI-DSS Req. 3.4 et 3.5
- Transparent pour Cassandra
- NBDE evite le stockage de passphrase en clair
- Natif RHEL 9 (Clevis/Tang integres)

### Negatives
- Surcharge I/O 2-5%
- Risque de perte de donnees si cle LUKS perdue
- Rotation des cles LUKS non triviale

## Risques associes

- Sauvegarde obligatoire des headers LUKS dans un lieu securise (coffre-fort physique).

## Conditions de validation

1. Headers LUKS sauvegardes avant mise en production
2. Serveur Tang deploye et operationnel (NBDE)
3. Test de redemarrage automatique avec NBDE valide

## Reversibilite

Le dechiffrement LUKS est possible (copie des donnees, reformatage) mais l'operation est lourde et non conforme PCI-DSS. Non recommande.
