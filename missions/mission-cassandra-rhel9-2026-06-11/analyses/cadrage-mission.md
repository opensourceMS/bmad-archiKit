---
title: "Cadrage mission — Deploiement cluster Apache Cassandra sur RHEL 9"
mission: "mission-cassandra-rhel9-2026-06-11"
agent: "samourai-business-context"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Cadrage mission — Deploiement cluster Apache Cassandra sur RHEL 9

## Resume executif

Cette mission vise le deploiement d'un cluster Apache Cassandra en production sur Red Hat Enterprise Linux 9 avec haute disponibilite. Le cadrage initial identifie 3 contraintes bloquantes confirmees, 3 hypotheses a verifier et 8 informations manquantes dont 4 de criticite elevee. Le besoin est clairement formule mais les cibles non fonctionnelles (volumetrie, latence, SLA, RTO/RPO) restent inconnues, ce qui empeche le dimensionnement et la comparaison des options d'architecture. La porte G0 est evaluee **non-conforme** en raison des informations bloquantes manquantes.

## Faits

| ID | Enonce | Source |
|----|--------|--------|
| F-001 | Le systeme d'exploitation cible est Red Hat Enterprise Linux 9 | mission.md — C-001 |
| F-002 | Apache Cassandra est distribue sous licence Apache 2.0, sans cout de licence logicielle | mission.md — Cout |
| F-003 | La haute disponibilite est une exigence bloquante imposant la tolerance a la perte d'au moins un noeud | mission.md — C-002 |
| F-004 | L'environnement est de type production avec exigences de securite et d'exploitation | mission.md — C-003 |
| F-005 | Le perimetre inclut l'architecture, l'installation, la configuration, le durcissement, le monitoring et les procedures d'exploitation | mission.md — Perimetre inclus |
| F-006 | Le developpement applicatif consommant Cassandra est exclu du perimetre | mission.md — Perimetre exclu |
| F-007 | La migration de donnees depuis un systeme existant est exclue sauf precision contraire | mission.md — Perimetre exclu |
| F-008 | Cassandra necessite un minimum de 3 noeuds pour un facteur de replication 3 avec tolerance d'une panne | Specification Apache Cassandra |
| F-009 | Les livrables attendus couvrent HLD et LLD | mission.md — Niveau de conception |

## Perimetre

### Inclus

- Architecture du cluster Cassandra : topologie, dimensionnement, strategie de replication
- Installation et configuration sur RHEL 9
- Haute disponibilite et resilience du cluster
- Securite : chiffrement TLS inter-noeuds et client-noeud, authentification, autorisation, durcissement OS
- Exploitation : monitoring JMX, sauvegarde/restauration, procedures de scaling, runbooks
- Dimensionnement infrastructure (serveurs, stockage, memoire)

### Exclus

- Developpement applicatif (drivers, modeles de donnees applicatifs)
- Migration de donnees depuis un systeme existant
- Infrastructure reseau sous-jacente (supposee existante)

### Interfaces et dependances

| Interface | Description | Statut |
|-----------|-------------|--------|
| RHEL 9 | Systeme d'exploitation cible | Confirme (C-001) |
| Infrastructure serveur | Bare metal, VM ou cloud | INCONNU (Q-003) |
| Reseau inter-noeuds | Latence, bande passante | Hypothese H-003 |
| Systemes consommateurs | Applications clientes Cassandra | INCONNU — hors perimetre direct |

## Exigences fonctionnelles

| ID | Exigence | Source |
|----|----------|--------|
| EF-001 | Stockage et lecture de donnees distribuees via CQL | mission.md |
| EF-002 | Replication automatique des donnees entre les noeuds | mission.md |
| EF-003 | Tolerance aux pannes — perte d'un noeud sans interruption de service | mission.md |
| EF-004 | Scalabilite horizontale — ajout de noeuds sans interruption | mission.md |

## Exigences non fonctionnelles (sept axes)

| Axe | Cible | Statut |
|-----|-------|--------|
| Securite | Chiffrement TLS inter-noeuds et client-noeud, authentification/autorisation, durcissement RHEL 9 | Exigences formulees — details a preciser (Q-005) |
| Exploitation | Monitoring JMX, alerting, sauvegarde/restauration, scaling, runbooks | Exigences formulees |
| Performance | Latence p99 : INCONNU, debit ops/sec : INCONNU | Bloquant (Q-002) |
| Cout | Infrastructure : INCONNU, licences RHEL : INCONNU, Cassandra : gratuit | Non bloquant a ce stade (Q-006) |
| Scalabilite | Horizontale par ajout de noeuds, limites : INCONNU | A confirmer |
| Resilience | Perte 1 noeud minimum, RTO/RPO : INCONNU, multi-DC : INCONNU | Bloquant (Q-007, Q-008) |
| Maintenabilite | MAJ Cassandra et OS, compaction, rotation logs et certificats | Exigences formulees |

## Hypotheses

| ID | Enonce | Fondement | Impact si fausse | Proprietaire | Verification |
|----|--------|-----------|------------------|--------------|-------------|
| H-001 | L'infrastructure RHEL 9 est deja provisionnee et accessible | Declaration mission | Delai et cout supplementaires, risque calendrier | INCONNU — a confirmer | INCONNU — a confirmer |
| H-002 | Les equipes disposent de competences de base en administration Linux | Declaration mission | Besoin de formation, risque operationnel accru | INCONNU — a confirmer | INCONNU — a confirmer |
| H-003 | Le reseau inter-noeuds offre une latence inferieure a 1ms | Declaration mission | Impact direct sur les performances Cassandra, choix de topologie et de snitch | INCONNU — a confirmer | INCONNU — a confirmer |

## Contraintes

| ID | Type | Description | Impact architectural | Bloquant |
|----|------|-------------|----------------------|----------|
| C-001 | Technique / OS | Red Hat Enterprise Linux 9 impose | Compatibilite packages RPM, versions JDK supportees, versions Cassandra certifiees sur RHEL 9 | Oui |
| C-002 | Non fonctionnelle | Haute disponibilite obligatoire — tolerance perte d'un noeud minimum | Minimum 3 noeuds, facteur de replication >= 3, consistency level adapte | Oui |
| C-003 | Organisationnelle | Environnement de production — securite et exploitation | Durcissement obligatoire, monitoring, procedures d'exploitation, gestion des acces | Oui |

## Informations manquantes

| ID | Question | Impact | Criticite | Bloquant | Responsable | Echeance |
|----|----------|--------|-----------|----------|-------------|----------|
| Q-001 | Nombre de noeuds souhaite (3, 5, 7+) ? | Dimensionnement, cout, niveau de resilience | Elevee | Oui — empeche le dimensionnement | INCONNU | INCONNU |
| Q-002 | Volumetrie des donnees (Go/To) et profil de charge (ratio lecture/ecriture) ? | Dimensionnement disques, memoire, strategie de compaction | Elevee | Oui — empeche le dimensionnement | INCONNU | INCONNU |
| Q-003 | Infrastructure cible (bare metal, VM, cloud) ? | Dimensionnement, networking, stockage, cout | Elevee | Oui — conditionne l'architecture infra | INCONNU | INCONNU |
| Q-004 | Version de Cassandra souhaitee (4.x, 5.x) ? | Compatibilite RHEL 9, fonctionnalites disponibles | Moyenne | Non — une recommandation peut etre formulee | INCONNU | INCONNU |
| Q-005 | Exigences de conformite ou reglementaires applicables ? | Chiffrement, audit trail, retention, RGPD, PCI-DSS | Moyenne | Potentiellement bloquant si reglementation stricte | INCONNU | INCONNU |
| Q-006 | Budget infrastructure disponible ? | Nombre de noeuds, type de stockage (SSD/NVMe), environnements | Moyenne | Non a court terme | INCONNU | INCONNU |
| Q-007 | SLA de disponibilite cible (99,9% / 99,99%) ? | Architecture mono-DC vs multi-DC, nombre de noeuds | Elevee | Oui — conditionne la topologie | INCONNU | INCONNU |
| Q-008 | Datacenter unique ou multi-datacenter ? | Topologie, snitch, strategie de replication, cout | Elevee | Oui — conditionne la topologie | INCONNU | INCONNU |

## Dependances SI

| Dependance | Description | Statut |
|------------|-------------|--------|
| RHEL 9 | OS cible — souscription Red Hat active requise | A verifier (H-001) |
| JDK | Java 11 ou 17 selon la version Cassandra | Dependant de Q-004 |
| Reseau | Ports Cassandra (7000, 7001, 9042, 7199) ouverts entre noeuds | A verifier |
| DNS / NTP | Resolution de noms et synchronisation horaire entre noeuds | A verifier |
| Stockage | Disques dedies pour data et commitlog (SSD recommande) | Dependant de Q-003 |
| Monitoring | Infrastructure de collecte de metriques (Prometheus, Grafana ou equivalent) | A confirmer |

## Risques de cadrage

| ID | Risque | Probabilite | Impact | Consequence |
|----|--------|-------------|--------|-------------|
| RC-001 | Informations de dimensionnement absentes (Q-001, Q-002, Q-003) | Elevee | Eleve | Impossibilite de dimensionner et comparer les options — architecture surdimensionnee ou sous-dimensionnee |
| RC-002 | SLA et topologie non definis (Q-007, Q-008) | Elevee | Eleve | Choix mono-DC vs multi-DC non arbitrable — impact cout et resilience |
| RC-003 | Proprietaires des hypotheses non identifies | Moyenne | Moyen | Hypotheses non verifiees, risque de retravail |
| RC-004 | Competences Cassandra de l'equipe non evaluees | Moyenne | Moyen | Risque operationnel, complexite d'exploitation sous-estimee |

## Criteres de validation G0

| Critere | Statut | Commentaire |
|---------|--------|-------------|
| Besoin formule | Conforme | Besoin clairement exprime dans mission.md |
| Perimetre inclus/exclu | Conforme | Inclus et exclus explicites |
| Hypotheses identifiees | Conforme | H-001 a H-003 documentees avec impact |
| Contraintes identifiees | Conforme | C-001 a C-003 documentees avec impact et caractere bloquant |
| Informations manquantes | Conforme | Q-001 a Q-008 documentees — mais proprietaires et echeances INCONNU |
| Objectifs mesurables | Non-conforme | Disponibilite, volumetrie, latence, debit, RTO, RPO tous INCONNU |
| Criteres de succes | Partiel | Criteres qualitatifs presents, criteres quantitatifs absents |
| Niveau HLD/LLD | Conforme | Frontiere HLD/LLD explicite |
| Sept axes qualite | Partiel | Exigences formulees mais cibles quantitatives absentes sur Performance, Cout, Scalabilite, Resilience |

## Points ouverts

1. Aucun proprietaire identifie pour les hypotheses et les informations manquantes
2. Aucune echeance definie pour la resolution des Q-xxx
3. Objectifs mesurables tous INCONNU — la comparaison des options sera limitee
4. Competences Cassandra de l'equipe non evaluees

## Niveau de confiance

**Moyen** — Le besoin, le perimetre et les contraintes sont bien formules. Les informations manquantes sont identifiees et tracees. Cependant, l'absence de cibles quantitatives (SLA, volumetrie, latence, RTO/RPO) et de proprietaires empeche de declarer G0 conforme et limite la capacite a dimensionner et comparer les options d'architecture.
