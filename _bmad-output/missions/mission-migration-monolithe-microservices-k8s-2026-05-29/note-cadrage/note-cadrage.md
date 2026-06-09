---
title: "Note de Cadrage — Migration Monolithe Bancaire vers Microservices Kubernetes"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-cadrage-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
version: "1.0"
classification: "Confidentiel — Diffusion restreinte"
---

# Note de Cadrage — Migration Monolithe Bancaire vers Microservices Kubernetes

## 1. Objet du document

La présente note de cadrage formalise le projet de migration du monolithe bancaire Java Spring Boot vers une architecture microservices déployée sur Kubernetes (Amazon EKS). Elle définit le périmètre, les objectifs, l'organisation, le planning macro, le budget prévisionnel et les risques majeurs. Ce document constitue la base de décision pour le lancement du projet par le comité exécutif.

**Destinataires** : DSI/CTO (sponsor), Direction Générale, RSSI, Direction de la Conformité, Direction Métier (MOA).

**Décision attendue** : validation du lancement de la Phase 0 (fondations) et sanctuarisation du budget.

---

## 2. Contexte et enjeux

### 2.1 Situation actuelle

L'établissement opère un monolithe Java Spring Boot (~500K-1.5M lignes de code) déployé sur VM, adossé à une base de données unique Oracle/PostgreSQL (~500 tables, ~200 procédures stockées). Ce système concentre l'ensemble des fonctions bancaires : comptes, paiements, virements, crédits, KYC/AML, reporting réglementaire.

### 2.2 Pourquoi migrer

| Enjeu | Situation actuelle | Cible |
|-------|-------------------|-------|
| **Time-to-market** | 4-6 releases/an (cycle trimestriel), déploiement week-end | Déploiement continu, plusieurs fois/jour |
| **Scalabilité** | Scaling du monolithe entier (coûteux, lent) | Scaling granulaire par service (HPA Kubernetes) |
| **Résilience** | Panne d'un module = panne globale | Isolation des pannes (circuit breaker, bulkhead) |
| **Dette technique** | Couplages forts, base partagée, procédures stockées non testables, Java 8/11, Spring Boot 2.x | Services découplés, database per service, stack moderne (Java 21, Spring Boot 3.x) |
| **Attractivité RH** | Stack perçue comme legacy, difficulté de recrutement | Stack cloud-native (K8s, Kafka, event-driven) |
| **Conformité** | DORA, PCI-DSS v4 exigent résilience opérationnelle et segmentation | Architecture nativement résiliente et segmentée |

### 2.3 Risques de l'inaction

- Accumulation de la dette technique rendant le système de plus en plus fragile et coûteux à maintenir.
- Incapacité à répondre aux exigences DORA (tests de résilience, gestion des risques ICT) sur une architecture monolithique.
- Perte de compétitivité face à des néobanques déployant en continu.
- Turnover des équipes dû à une stack vieillissante.

---

## 3. Périmètre du projet

### 3.1 In-scope

- Migration progressive (Strangler Fig) de 9 domaines fonctionnels identifiés (bounded contexts DDD) :
  1. Notification
  2. Audit / Traçabilité
  3. KYC / AML
  4. Reporting (réglementaire et décisionnel)
  5. Paiements
  6. Virements (SEPA, SWIFT, instantané)
  7. Crédits (scoring, octroi, suivi)
  8. Référentiel Client
  9. Comptes
- Mise en place de la plateforme Kubernetes (EKS) et de l'outillage associé (CI/CD, observabilité, sécurité, messaging).
- Migration des données vers un modèle database-per-service (PostgreSQL).
- Mise en conformité PCI-DSS v4 et DORA de l'architecture cible.
- Montée en compétences des équipes (formation, coaching).
- Décommissionnement progressif du monolithe.

### 3.2 Out-of-scope

- Refonte du front-end (portail client, back-office) — sera traité dans un projet distinct.
- Migration du Core Banking mainframe — les intégrations seront encapsulées via des API Wrappers.
- Migration des systèmes SWIFT Alliance — maintien des connecteurs MQ existants.
- Refonte du Data Warehouse / ETL — alimentation via Kafka (CQRS) sans modification de la chaîne BI existante.
- Développement de nouvelles fonctionnalités métier (sauf si nécessaire pour la migration iso-fonctionnelle).

---

## 4. Objectifs et critères de succès

### 4.1 Objectifs stratégiques

| # | Objectif | KPI mesurable | Cible |
|---|----------|--------------|-------|
| O1 | Accélérer le time-to-market | Fréquence de déploiement | ≥ 1 déploiement/jour par service |
| O2 | Améliorer la résilience | Disponibilité des services critiques | SLA ≥ 99,99% (≤ 52 min d'indisponibilité/an) |
| O3 | Permettre le scaling granulaire | Temps de scale-out sous charge | < 2 min (HPA + cluster autoscaler) |
| O4 | Réduire la dette technique | Couverture de tests automatisés | ≥ 80% sur les nouveaux microservices |
| O5 | Assurer la conformité réglementaire | Audits PCI-DSS et DORA | Zéro non-conformité majeure |
| O6 | Réduire le MTTR | Temps moyen de résolution d'incident | < 30 min (vs estimation actuelle > 2h) |
| O7 | Optimiser les coûts d'infrastructure | Coût infra par transaction | Réduction ≥ 20% à iso-volume post-migration |

### 4.2 Critères de succès du projet

- 100% des domaines migrés et monolithe décommissionné dans un délai de 24 mois (+6 mois de marge).
- Zéro interruption de service visible client pendant la migration.
- Zéro perte de données financières.
- Conformité PCI-DSS v4 et DORA validée par les auditeurs sur l'architecture cible.
- Équipes autonomes sur la stack cible (pas de dépendance à un intégrateur externe post-migration).

---

## 5. Organisation projet

### 5.1 Gouvernance

| Instance | Composition | Fréquence | Rôle |
|----------|------------|-----------|------|
| **Comité de pilotage (COPIL)** | DSI (sponsor), DG, RSSI, Dir. Conformité, Dir. Métier, PMO | Mensuel | Arbitrage stratégique, go/no-go par phase, budget |
| **Comité projet (COPROJ)** | PMO, Architecte solution, Tech Leads, SRE Lead, RSSI opérationnel | Bimensuel | Suivi avancement, risques, dépendances |
| **Comité technique** | Architecte solution, Tech Leads, SRE seniors | Hebdomadaire | Décisions d'architecture, revue des extractions |
| **Comité sécurité/conformité** | RSSI, QSA, DPO, Conformité DORA | Mensuel | Validation conformité par phase |

### 5.2 Rôles clés

| Rôle | Responsabilité |
|------|---------------|
| **Sponsor (DSI/CTO)** | Porteur exécutif, arbitrage budget et priorités |
| **PMO** | Pilotage planning, budget, reporting, gestion des risques |
| **Architecte solution** | Architecture cible, patterns, décisions techniques |
| **Product Owner migration** | Priorisation du backlog de migration, périmètre par extraction |
| **Tech Leads (par domaine)** | Responsable technique de l'extraction de son domaine |
| **SRE Lead** | Plateforme K8s, observabilité, CI/CD, incident management |
| **RSSI opérationnel** | Sécurité K8s, conformité PCI-DSS, gestion des secrets |
| **DPO** | Conformité RGPD, cartographie des traitements |
| **Référent DORA** | Conformité DORA, Register of Information, tests de résilience |

### 5.3 RACI (activités clés)

| Activité | Sponsor | PMO | Architecte | Tech Lead | SRE | RSSI | Conformité |
|----------|---------|-----|------------|-----------|-----|------|------------|
| Validation périmètre phase | A | R | C | C | I | C | C |
| Décision architecture | I | I | A/R | C | C | C | I |
| Extraction d'un domaine | I | C | C | R | C | I | I |
| Mise en prod (cutover) | I | C | C | R | A | C | I |
| Validation conformité | A | I | C | I | C | R | R |
| Arbitrage budget | A/R | C | I | I | I | I | I |
| Gestion des risques | I | A/R | C | C | C | C | C |

*A = Accountable, R = Responsible, C = Consulted, I = Informed*

### 5.4 Dimensionnement de l'équipe

| Profil | Effectif | Source |
|--------|---------|--------|
| Architecte solution microservices | 1 | Interne ou consulting senior |
| Développeurs Java/Spring Boot | 8-12 | Internes (reconversion) |
| SRE / DevOps K8s | 2-3 | Recrutement + consulting |
| Expert Kafka/Event-Driven | 1 | Consulting |
| Expert sécurité K8s/PCI-DSS | 1 | Consulting |
| PMO | 1 | Interne |
| Coach DDD / architecture distribuée | 1 | Consulting (12 mois) |

---

## 6. Planning macro

### 6.1 Approche Strangler Fig en 5 phases

La migration suit le pattern Strangler Fig : extraction progressive des domaines fonctionnels, cohabitation monolithe/microservices, décommissionnement incrémental.

```
Phase 0          Phase 1           Phase 2             Phase 3          Phase 4
Fondations       Premiers          Domaines            Domaines         Décommission-
                 services          transactionnels     coeur            nement
M0──────M6──────M12───────────────M18────────────────M24──────────M30
```

### 6.2 Détail des phases

| Phase | Période | Contenu | Jalon de sortie |
|-------|---------|---------|-----------------|
| **Phase 0 — Fondations** | M0 - M6 | Plateforme K8s (EKS), CI/CD (GitLab + ArgoCD), observabilité (OpenTelemetry, Prometheus, Grafana, Loki), Vault, Kafka (Strimzi), Istio, formation des équipes, cartographie des procédures stockées, audit contractuel DORA, définition CDE PCI-DSS | Plateforme opérationnelle, équipes formées, conformité contractuelle DORA validée |
| **Phase 1 — Premiers services** | M4 - M12 | Extraction Notification, Audit/Traçabilité. API Gateway (Kong) devant le monolithe. PoC Strangler Fig validé. Debezium CDC opérationnel. | 2 microservices en production, pattern de migration validé |
| **Phase 2 — Domaines réglementaires et lecture** | M8 - M18 | Extraction KYC/AML, Reporting (CQRS). Saga patterns (Temporal) opérationnels. Tests de résilience DORA. | 4 microservices en production, conformité DORA validée |
| **Phase 3 — Domaines transactionnels** | M14 - M24 | Extraction Paiements, Virements, Crédits, Référentiel Client, Comptes. Migrations de données les plus complexes. Coordination mainframe. | 9 microservices en production, monolithe vidé |
| **Phase 4 — Décommissionnement** | M22 - M30 | Suppression du monolithe, nettoyage des flux CDC transitoires, optimisation des coûts, retrait de l'anti-corruption layer. Audit PCI-DSS sur l'architecture cible. | Monolithe décommissionné, audit PCI-DSS et DORA passés |

**Durée totale estimée** : 24-30 mois (incluant 30% de marge).

### 6.3 Jalons clés

| Jalon | Date cible | Décision |
|-------|-----------|----------|
| J0 — Lancement Phase 0 | M0 | Go/No-Go COPIL |
| J1 — Plateforme prête | M6 | Revue d'architecture |
| J2 — Premier microservice en prod | M8 | Validation du pattern de migration |
| J3 — Domaines réglementaires migrés | M18 | Go/No-Go domaines transactionnels |
| J4 — Tous domaines migrés | M24 | Go décommissionnement |
| J5 — Monolithe décommissionné | M30 | Clôture projet |

---

## 7. Budget prévisionnel

### 7.1 Coûts d'infrastructure (récurrents)

| Poste | Estimation annuelle | Commentaire |
|-------|-------------------|-------------|
| Amazon EKS (clusters prod + non-prod) | $40k - $70k | 3 node groups, multi-AZ |
| Compute EC2 (worker nodes) | $60k - $120k | Mix on-demand (prod) + spot (non-prod) |
| Kafka (Strimzi sur EKS) | $15k - $25k | 3 brokers, stockage EBS |
| Bases PostgreSQL (RDS) | $25k - $40k | 9 instances, multi-AZ |
| Observabilité (Prometheus, Loki, Tempo) | $10k - $15k | Stockage S3 long terme (Thanos) |
| Réseau, load balancers, stockage | $10k - $15k | ALB, EBS, S3 |
| Licences (Vault Enterprise, si applicable) | $10k - $20k | Ou Vault OSS |
| **Total infrastructure** | **$170k - $290k/an** | Surcoût vs monolithe pendant cohabitation |

### 7.2 Coûts RH et prestations (non récurrents, sur la durée du projet)

| Poste | Estimation | Durée |
|-------|-----------|-------|
| Consulting SRE/K8s (2-3 ETP) | $300k - $500k | 18-24 mois |
| Consulting architecte microservices | $150k - $250k | 12-18 mois |
| Coach DDD / architecture distribuée | $100k - $150k | 12 mois |
| Expert sécurité K8s / PCI-DSS | $80k - $120k | 6-12 mois |
| Formation des équipes (K8s, Kafka, DDD) | $50k - $100k | 3-6 mois |
| Audit PCI-DSS (QSA) sur architecture K8s | $30k - $60k | Annuel |
| Audit DORA / tests de résilience | $20k - $40k | Annuel |
| **Total prestations** | **$730k - $1.22M** | Sur la durée du projet |

### 7.3 Synthèse budgétaire

| Catégorie | Année 1 | Année 2 | Total projet |
|-----------|---------|---------|-------------|
| Infrastructure | $170k - $290k | $170k - $290k | $340k - $580k |
| RH / Prestations | $500k - $850k | $230k - $370k | $730k - $1.22M |
| **Total** | **$670k - $1.14M** | **$400k - $660k** | **$1.07M - $1.80M** |

**Note** : ces estimations n'incluent pas les coûts internes (salaires des équipes existantes redéployées sur le projet). Le surcoût de cohabitation (monolithe + microservices en parallèle) est estimé à 1,5x-3x le coût de maintenance annuel du monolithe pendant la période de transition.

---

## 8. Risques majeurs

Les 5 risques les plus critiques extraits du registre de risques (30 risques identifiés) :

| Rang | ID | Risque | P | I | Criticité | Mitigation principale |
|------|----|--------|---|---|-----------|----------------------|
| 1 | RT-01 | **Incohérence de données lors du découpage de la God Database** — Double-écritures, CDC Debezium, procédures stockées modifiant les données en dehors du flux applicatif | 4 | 5 | **20** | Jobs de réconciliation quotidiens, Outbox Pattern, période de dual-read avant bascule |
| 2 | RO-01 | **Gap de compétences K8s/microservices** — Quasi certain. Équipes formées sur monolithe Java/VM, stack cible radicalement différente | 5 | 4 | **20** | Plan de formation 3-6 mois avant migration, recrutement/consulting SRE, PoC Notification comme exercice collectif |
| 3 | RS-01 | **Elargissement du périmètre CDE PCI-DSS** — La décomposition en microservices peut multiplier les composants dans le CDE si la segmentation K8s n'est pas rigoureuse | 4 | 5 | **20** | Définir le CDE avant toute extraction, namespace dédié avec network policies, validation QSA en amont |
| 4 | RT-03 | **Perte de logique métier dans les procédures stockées** — ~200 PL/SQL non documentées, non testables, contenant des règles de gestion critiques | 4 | 4 | **16** | Cartographie exhaustive (prérequis), tests de caractérisation (golden master), réécriture Java avec validation métier |
| 5 | RS-02 | **Non-conformité DORA — Risque tiers ICT (AWS/EKS)** — Contrats actuels ne couvrant pas les exigences DORA Art. 28-30 | 4 | 4 | **16** | Audit contractuel AWS immédiat, clauses d'auditabilité, plan de sortie, Register of Information |

**Risques supplémentaires à action requise** : transactions distribuées partiellement exécutées (RT-02, criticité 15), surface d'attaque élargie pendant la migration (RS-03, criticité 15), brèche sur la gestion des secrets (RS-04, criticité 15), fuite de données PII/PCI via CDC Kafka (RS-05, criticité 15).

Le registre complet (30 risques) est maintenu dans `risques/analyse-risques.md` avec un protocole de revue bimensuelle.

---

## 9. Hypothèses et dépendances

### 9.1 Hypothèses

| # | Hypothèse | Impact si invalidée |
|---|-----------|-------------------|
| H1 | Le monolithe est décomposable en 9 bounded contexts relativement indépendants | Re-analyse DDD, périmètre à redéfinir |
| H2 | Les procédures stockées (~200) sont documentables et réécrivables en Java en 18 mois | Allongement du planning, maintien partiel de la base Oracle |
| H3 | AWS EKS est acceptable du point de vue réglementaire (DORA, LPM/OIV) | Migration vers cloud souverain (SecNumCloud), surcoût et délai significatifs |
| H4 | Les équipes existantes peuvent être reconverties en 3-6 mois | Recrutement externe accru, surcoût consulting |
| H5 | Le SLA 99,99% est maintenable pendant la phase de cohabitation | Allongement des phases de cutover, war rooms |
| H6 | Le Core Banking mainframe peut être encapsulé via un API Wrapper sans modification côté mainframe | Coordination mainframe nécessaire (délai 3-6 mois) |
| H7 | Le budget est sanctuarisé pour la durée du projet (24-30 mois) | Arrêt partiel du projet, migration incomplète (pire scénario) |

### 9.2 Dépendances

| # | Dépendance | Propriétaire | Criticité |
|---|-----------|-------------|-----------|
| D1 | Disponibilité de l'équipe mainframe pour les intégrations Virements/Paiements | Direction IT legacy | Haute (Phase 2-3) |
| D2 | Validation du QSA PCI-DSS sur la segmentation K8s | Cabinet d'audit PCI | Haute (Phase 0-1) |
| D3 | Négociation des clauses contractuelles DORA avec AWS | Direction juridique / AWS | Haute (Phase 0) |
| D4 | Recrutement de 2-3 SRE seniors Kubernetes | Direction RH | Haute (Phase 0) |
| D5 | Clarification du statut OIV/SIIV de l'établissement | RSSI / ANSSI | Moyenne (Phase 0) |
| D6 | Certification SWIFT maintenue après encapsulation via API Wrapper | Équipe SWIFT / certificateur | Moyenne (Phase 2) |
| D7 | Continuité des API DSP2 pendant toute la migration | Architecte API / Conformité | Haute (Phase 2-3) |

---

## 10. Prochaines étapes / Décisions attendues

### 10.1 Décisions attendues du COPIL

| # | Décision | Échéance | Impact |
|---|----------|----------|--------|
| **D1** | **Go/No-Go** pour le lancement de la Phase 0 (fondations) | COPIL M0 | Démarrage du projet |
| **D2** | Validation et sanctuarisation du budget ($1.07M - $1.80M sur 24-30 mois) | COPIL M0 | Engagement financier |
| **D3** | Choix de l'hébergement : AWS EKS vs cloud souverain (SecNumCloud) — dépend du statut OIV | COPIL M0 | Architecture cible, conformité |
| **D4** | Validation du recours à un intégrateur externe (SRE, architecte, coach) | COPIL M0 | Lancement des consultations |
| **D5** | Mandat à la Direction Juridique pour la renégociation des contrats cloud (DORA) | COPIL M0 | Conformité réglementaire |

### 10.2 Prochaines étapes (Phase 0 — M0 à M6)

| # | Action | Responsable | Échéance |
|---|--------|-------------|----------|
| 1 | Lancer l'appel d'offres / consultation pour l'intégrateur externe (SRE, architecte) | PMO / Achats | M0+2 semaines |
| 2 | Clarifier le statut OIV/SIIV auprès de l'ANSSI | RSSI | M0+1 mois |
| 3 | Lancer l'audit contractuel AWS (conformité DORA Art. 28-30) | Direction Juridique | M0+2 semaines |
| 4 | Démarrer la cartographie des procédures stockées | Tech Lead / Experts métier | M0 |
| 5 | Définir le périmètre CDE PCI-DSS sur l'architecture cible et planifier la validation QSA | RSSI / QSA | M0+1 mois |
| 6 | Lancer le plan de formation K8s/Kafka/DDD | DSI / RH | M0+1 mois |
| 7 | Provisionner les clusters EKS (prod + non-prod) et déployer la stack observabilité | SRE | M0 - M3 |
| 8 | Déployer Vault et migrer les secrets existants | SRE / RSSI | M0 - M3 |
| 9 | Lancer le PoC sur le domaine Notification (premier microservice) | Équipe pilote | M1 - M4 |
| 10 | Établir le Register of Information DORA (registre des tiers ICT) | Conformité | M0 - M3 |

---

## Annexes

- **Analyse du contexte métier** : `analyses/contexte-metier.md`
- **Analyse du système existant** : `analyses/analyse-existant.md`
- **Registre des risques (30 risques)** : `risques/analyse-risques.md`
- **Glossaire** : cf. annexe de l'analyse du système existant

---

*Document produit le 29 mai 2026. Version 1.0 — Draft soumis à validation COPIL.*
