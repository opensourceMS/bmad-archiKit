---
title: "Note de cadrage — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-cadrage-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Note de cadrage — Projet Apache Superset

## 1. Contexte et enjeux

L'établissement souhaite se doter d'une plateforme de **Business Intelligence (BI) et de data-visualisation** moderne, performante et souveraine, basée sur la solution open source **Apache Superset**.

Le contexte réglementaire du secteur bancaire impose des exigences strictes en matière de **protection des données personnelles (RGPD)**, de **traçabilité des accès** et de **continuité de service**. L'infrastructure cible est un environnement **air-gapped** (déconnecté d'Internet), hébergé on-premise sur des machines virtuelles **Red Hat Enterprise Linux 9**, ce qui exclut toute dépendance à des services cloud publics.

**Enjeux principaux :**

- **Souveraineté des données** : garantir que l'ensemble des données métier reste sous contrôle exclusif de l'établissement, sans flux sortant vers l'extérieur.
- **Conformité réglementaire** : respecter les exigences RGPD, les recommandations ACPR/BCE et les politiques internes de sécurité du SI.
- **Performance et disponibilité** : offrir un service BI disponible 24/7 avec un RPO < 1h et un RTO ≤ 30 minutes, adapté aux besoins des directions métier.
- **Rationalisation des outils** : remplacer ou compléter les solutions BI existantes par une plateforme unifiée, réduisant les coûts de licence et la dette technique.

## 2. Objectifs du projet

### 2.1 Objectifs stratégiques

| # | Objectif | Indicateur |
|---|----------|------------|
| OS-1 | Déployer une plateforme BI souveraine et conforme aux exigences réglementaires bancaires | Validation par la DSSI et le DPO |
| OS-2 | Démocratiser l'accès aux données pour les directions métier (Risques, Finance, Conformité, Marketing) | Nombre d'utilisateurs actifs mensuels > 150 à M+6 |
| OS-3 | Réduire la dépendance aux solutions BI propriétaires | Diminution de 30 % des coûts de licence BI à horizon 18 mois |

### 2.2 Objectifs opérationnels

| # | Objectif | Cible |
|---|----------|-------|
| OO-1 | Installer Apache Superset en haute disponibilité sur 13 VMs RHEL 9 | Cluster opérationnel, architecture N+1 |
| OO-2 | Intégrer l'authentification via LDAP/SSO conformément à la politique IAM | 100 % des accès via annuaire d'entreprise |
| OO-3 | Automatiser le déploiement et la configuration via Ansible | Playbooks reproductibles, idempotents, versionnés |
| OO-4 | Mettre en place la supervision, la sauvegarde et le PRA | Monitoring Prometheus/Grafana, backup quotidien |
| OO-5 | Connecter Superset aux sources de données existantes (PostgreSQL, Oracle, Hive) | Minimum 3 connecteurs validés en recette |

### 2.3 Critères de succès

- Plateforme accessible en production avec SLA de disponibilité >= 99,5 %.
- Temps de réponse des dashboards < 5 secondes pour 95 % des requêtes.
- Zéro finding critique lors de l'audit de sécurité pré-production.
- Validation de la conformité RGPD par le DPO avant mise en production.
- Documentation d'exploitation livrée et validée par l'équipe N2/N3.

## 3. Périmètre

### 3.1 In scope

- **Infrastructure** : provisionnement et durcissement de 13 VMs RHEL 9 (compute, base de données metadata, cache, reverse proxy, supervision).
- **Applicatif** : installation d'Apache Superset (version stable LTS), configuration multi-worker (Gunicorn/uWSGI), Celery pour les requêtes asynchrones.
- **Base de données metadata** : PostgreSQL 15+ en cluster haute disponibilité (Patroni ou repmgr).
- **Cache** : Redis Sentinel en haute disponibilité.
- **Reverse proxy / TLS** : Nginx ou HAProxy avec terminaison TLS, certificats internes (PKI entreprise).
- **Authentification** : intégration LDAP/Active Directory, SSO via SAML 2.0 ou OAuth2/OIDC.
- **Automatisation** : playbooks Ansible pour le déploiement, la configuration et les mises à jour.
- **Supervision** : intégration au stack de monitoring existant (Prometheus, Grafana, alerting).
- **Sauvegarde** : politique de backup de la base metadata et des configurations.
- **Documentation** : DAT, DEX, guide utilisateur, runbooks d'exploitation.

### 3.2 Out of scope

- Migration des dashboards depuis les outils BI existants (phase ultérieure).
- Développement de connecteurs custom vers des sources de données non standard.
- Formation des utilisateurs finaux (couverte par un lot séparé).
- Mise en place d'un Data Lake ou d'un Data Warehouse (infrastructure existante).
- Montée de version majeure de RHEL (le socle RHEL 9 est un prérequis).

## 4. Parties prenantes

| Rôle | Direction / Entité | Responsabilité |
|------|--------------------|----------------|
| **Sponsor** | DSI | Porteur du projet, arbitrages budgétaires |
| **Chef de projet MOA** | Direction des Risques / Finance | Expression des besoins métier, recette fonctionnelle |
| **Chef de projet MOE** | Direction des Infrastructures | Pilotage technique, coordination des équipes |
| **Architecte SI** | Architecture & Urbanisme | Validation de l'architecture cible, conformité au cadre d'urbanisation |
| **Équipe Infrastructure** | Production / Exploitation | Provisionnement VMs, réseau, stockage, supervision |
| **Équipe Sécurité (DSSI)** | Sécurité des SI | Validation sécurité, audit, gestion des certificats |
| **DPO** | Conformité / Juridique | Validation RGPD, registre des traitements |
| **Équipe Data** | Data Office | Connecteurs sources, gouvernance des données |
| **Intégrateur / Prestataire** | Externe | Expertise Superset, déploiement, transfert de compétences |

## 5. Contraintes

### 5.1 Techniques

| # | Contrainte | Impact |
|---|-----------|--------|
| CT-1 | **Environnement air-gapped** : aucun accès Internet depuis les serveurs de production | Nécessité d'un miroir RPM/PyPI interne, transfert des artefacts via sas sécurisé |
| CT-2 | **RHEL 9 uniquement** : socle OS imposé par la PSSI | Compatibilité des dépendances Python/Node.js à valider |
| CT-3 | **Haute disponibilité** : aucun SPOF accepté | Architecture multi-noeud pour chaque composant critique |
| CT-4 | **Déploiement bare-metal** (VMs, pas de conteneurs en production) | Pas de Docker/Kubernetes ; installation native via venv Python |
| CT-5 | **PKI interne** : certificats TLS émis par l'AC interne | Intégration de la chaîne de confiance dans tous les composants |

### 5.2 Réglementaires

| # | Contrainte | Impact |
|---|-----------|--------|
| CR-1 | **RGPD** : protection des données personnelles | Pseudonymisation dans les dashboards, journalisation des accès, DPIA si données sensibles |
| CR-2 | **Secret bancaire** : données couvertes par le secret professionnel | Cloisonnement des accès par profil métier, RBAC strict |
| CR-3 | **Recommandations ACPR/BCE** : externalisation et risques IT | Documentation des risques, plan de réversibilité |
| CR-4 | **Politique de sécurité (PSSI)** : durcissement, gestion des vulnérabilités | Hardening CIS Benchmark RHEL 9, scan de vulnérabilités pré-production |

### 5.3 Organisationnelles

| # | Contrainte | Impact |
|---|-----------|--------|
| CO-1 | **Fenêtres de changement** : déploiements en production uniquement sur créneaux validés (week-end, nuit) | Planification des MEP contrainte |
| CO-2 | **Processus CAB** : tout changement soumis au Change Advisory Board | Délai minimum de 5 jours ouvrés pour validation |
| CO-3 | **Transfert de compétences** : l'équipe interne doit être autonome à l'issue du projet | Sessions de formation et documentation exhaustive requises |

## 6. Risques majeurs

| # | Risque | Probabilité | Impact | Mitigation |
|---|--------|-------------|--------|-----------|
| R-1 | Incompatibilité de dépendances Python dans un environnement air-gapped RHEL 9 | Élevée | Élevé | POC préalable, constitution d'un dépôt offline validé, tests en environnement iso-production |
| R-2 | Performance insuffisante sur des volumes de données bancaires importants | Moyenne | Élevé | Benchmark de charge en recette, tuning Gunicorn/Celery, dimensionnement mémoire/CPU adapté |
| R-3 | Rejet par la DSSI pour non-conformité sécurité | Moyenne | Critique | Implication DSSI dès la phase de conception, audits intermédiaires, hardening CIS |
| R-4 | Résistance au changement des utilisateurs habitués aux outils BI existants | Moyenne | Moyen | Accompagnement au changement, champions métier, dashboards pilotes co-construits |
| R-5 | Indisponibilité des ressources internes (infrastructure, DBA) | Moyenne | Élevé | Planification anticipée, réservation des ressources, escalade au sponsor |
| R-6 | Défaillance du cluster HA en cas de perte simultanée de plusieurs nœuds | Faible | Critique | Tests de bascule réguliers, PRA documenté et testé, répartition multi-rack |

## 7. Planning macro

### 7.1 Phases du projet

| Phase | Intitulé | Durée estimée | Période indicative |
|-------|----------|--------------|---------------------|
| P0 | **Cadrage et architecture** | 3 semaines | S23 — S25 (juin 2026) |
| P1 | **POC / Validation technique** | 3 semaines | S26 — S28 (juil. 2026) |
| P2 | **Build infrastructure & déploiement** | 4 semaines | S29 — S32 (juil. — août 2026) |
| P3 | **Intégration, sécurité et tests** | 3 semaines | S33 — S35 (août — sept. 2026) |
| P4 | **Recette et validation** | 2 semaines | S36 — S37 (sept. 2026) |
| P5 | **Mise en production et hypercare** | 2 semaines | S38 — S39 (sept. — oct. 2026) |
| P6 | **Transfert de compétences et clôture** | 2 semaines | S40 — S41 (oct. 2026) |

**Durée totale estimée : 19 semaines (~5 mois)**

### 7.2 Jalons clés

| Jalon | Date cible | Livrable |
|-------|-----------|----------|
| J0 — Kick-off projet | S23 | Note de cadrage validée |
| J1 — Architecture validée | S25 | DAT approuvée par l'architecte et la DSSI |
| J2 — POC concluant | S28 | Rapport de POC, décision GO/NO-GO |
| J3 — Environnement de recette opérationnel | S32 | Plateforme déployée en pré-production |
| J4 — Audit sécurité passé | S35 | Rapport d'audit, plan de remédiation soldé |
| J5 — Recette métier validée | S37 | PV de recette signé |
| J6 — Mise en production | S38 | PV de MEP, bascule DNS |
| J7 — Clôture projet | S41 | Bilan de projet, transfert de compétences acté |

## 8. Budget estimatif

> *Les montants ci-dessous sont des estimations indicatives soumises à validation lors de la phase de cadrage détaillé.*

### 8.1 Infrastructure

| Poste | Description | Estimation |
|-------|------------|------------|
| VMs (13 instances) | Compute, mémoire, stockage SSD — provisionné sur infrastructure interne | Coût interne (refacturation DSI) |
| Stockage additionnel | Backup, logs, espaces de travail | Coût interne |
| Réseau | VLAN dédié, règles firewall, load balancer | Coût interne |

### 8.2 Licences

| Poste | Description | Estimation |
|-------|------------|------------|
| Apache Superset | Open source — licence Apache 2.0 | 0 € |
| Red Hat Enterprise Linux 9 | 13 souscriptions (si non couvertes par contrat existant) | Inclus dans contrat cadre |
| PostgreSQL, Redis | Open source | 0 € |

### 8.3 Services

| Poste | Description | Estimation (JH) |
|-------|------------|-----------------|
| Architecture et cadrage | Architecte SI + sécurité | 15 JH |
| Intégration et déploiement | Ingénieur DevOps / Ansible | 40 JH |
| Expertise Superset | Consultant spécialisé (externe) | 30 JH |
| Tests et recette | Testeur + pilotage | 15 JH |
| Transfert de compétences | Formation équipes N2/N3 | 10 JH |
| Pilotage projet | Chef de projet MOE | 25 JH |
| **Total services** | | **~135 JH** |

## 9. Gouvernance

### 9.1 Comitologie

| Instance | Fréquence | Participants | Objet |
|----------|-----------|-------------|-------|
| **COPIL** (Comité de pilotage) | Bimensuel | Sponsor, CP MOA, CP MOE, Architecte, DSSI | Arbitrages, suivi avancement, décisions GO/NO-GO |
| **COPROJ** (Comité projet) | Hebdomadaire | CP MOE, équipe technique, intégrateur | Suivi opérationnel, gestion des risques et des points bloquants |
| **Point sécurité** | Bimensuel (phases P2-P4) | DSSI, Architecte, DPO | Revue sécurité, conformité, audit |
| **CAB** | Selon calendrier | Représentants production | Validation des changements en production |

### 9.2 Rôles et responsabilités

| Rôle | Nom / Équipe | Responsabilités clés |
|------|-------------|---------------------|
| Sponsor | DSI | Validation du cadrage, arbitrages budget/planning |
| Chef de projet MOA | À désigner (Direction métier) | Expression de besoin, priorisation, recette |
| Chef de projet MOE | À désigner (Infra/Exploitation) | Coordination technique, reporting, livrables |
| Architecte solution | Architecture SI | Conception, revues d'architecture, DAT |
| Référent sécurité | DSSI | Validation sécurité, audit, PSSI |
| DPO | Conformité | Analyse d'impact (DPIA), registre des traitements |
| Lead technique | Équipe Infrastructure | Déploiement, Ansible, exploitation |
| Expert Superset | Prestataire externe | Installation, configuration, expertise applicative |

## 10. Prochaines étapes

| # | Action | Responsable | Échéance |
|---|--------|------------|----------|
| 1 | Valider la présente note de cadrage en COPIL | Sponsor / CP MOA | S23 |
| 2 | Désigner les chefs de projet MOA et MOE | DSI | S23 |
| 3 | Lancer la phase d'architecture (DAT) | Architecte SI | S23 |
| 4 | Constituer le dépôt offline (miroir RPM, PyPI, artefacts Superset) | Équipe Infrastructure | S24 |
| 5 | Planifier l'atelier sécurité avec la DSSI et le DPO | Référent sécurité | S24 |
| 6 | Provisionner les VMs de l'environnement de POC (3 VMs minimum) | Équipe Infrastructure | S25 |
| 7 | Lancer le POC sur environnement iso-production | Lead technique + Expert | S26 |
| 8 | Produire le rapport de POC et présenter le GO/NO-GO | CP MOE | S28 |

---

*Document rédigé par l'agent samourai-cadrage-writer — ArchiKit. Version draft, soumis à validation en comité de pilotage.*
