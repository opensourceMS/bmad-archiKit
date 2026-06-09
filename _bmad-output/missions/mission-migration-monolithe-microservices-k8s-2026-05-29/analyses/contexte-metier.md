---
title: "Analyse du contexte métier"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-business-context"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Analyse du contexte métier

## 1. Objectifs business

### 1.1 Agilité et time-to-market

- **Déploiements indépendants** : chaque microservice est livré, testé et déployé de manière autonome. L'objectif est de passer d'un cycle de release monolithique (trimestriel/mensuel) à du déploiement continu (plusieurs fois par jour).
- **Autonomie des équipes produit** : alignement équipe/domaine métier (ex. : paiements, crédit, KYC, reporting réglementaire). Chaque squad possède son service de bout en bout (ownership).
- **Expérimentation accélérée** : capacité à tester de nouvelles fonctionnalités (feature flags, canary releases) sans risquer l'ensemble du système.

### 1.2 Scalabilité

- **Scaling horizontal granulaire** : scaler uniquement les services sous charge (ex. : moteur de pricing en période de forte volatilité) au lieu de scaler le monolithe entier.
- **Élasticité Kubernetes** : exploitation du HPA (Horizontal Pod Autoscaler) et du cluster autoscaler pour absorber les pics de charge (fin de mois, campagnes marketing, arrêtés comptables).
- **Optimisation des coûts** : dimensionnement fin des ressources par service (CPU/mémoire requests/limits).

### 1.3 Résilience et haute disponibilité

- **Zero downtime** : déploiements blue-green ou rolling update avec readiness/liveness probes.
- **Isolation des pannes** : un service défaillant (ex. : notification SMS) ne doit pas impacter le coeur transactionnel. Patterns circuit breaker (Resilience4j), bulkhead, retry avec backoff exponentiel.
- **Multi-AZ / multi-région** : déploiement Kubernetes sur au moins 2 zones de disponibilité, avec réplication des données (bases, Kafka) cross-AZ.

### 1.4 Modernisation du legacy

- **Réduction de la dette technique** : le monolithe Spring Boot actuel concentre probablement des couplages forts, des bases de données partagées et du code difficilement testable.
- **Attractivité RH** : les équipes sont plus motivées et plus faciles à recruter sur une stack moderne (Kubernetes, event-driven, cloud-native).

---

## 2. Parties prenantes

| Partie prenante | Rôle dans le projet | Préoccupations clés |
|---|---|---|
| **DSI / CTO** | Sponsor exécutif, arbitrage budget et priorités | ROI, planning, risques de migration, conformité |
| **Équipes développement** | Découpage, implémentation, tests | Montée en compétences K8s/microservices, complexité opérationnelle |
| **Équipes Ops / SRE / Infra** | Plateforme Kubernetes, CI/CD, monitoring | Stabilité production, observabilité, incidents, on-call |
| **RSSI / Équipe sécurité** | Validation sécurité, audits, conformité | PCI-DSS, zero trust, gestion des secrets, surface d'attaque élargie |
| **Métier bancaire (MOA)** | Expression de besoin, validation fonctionnelle | Continuité de service, non-régression, délais |
| **Conformité / Risk** | Validation réglementaire | DORA, PCI-DSS, RGPD, reporting aux régulateurs |
| **Régulateurs (ACPR, BCE, CNIL)** | Supervision | Preuves de conformité, auditabilité, résilience opérationnelle |
| **Prestataires / éditeurs** | Composants tiers, intégrations | Compatibilité, SLA, contractualisation (DORA Art. 28-30) |

---

## 3. Contraintes client

### 3.1 Legacy fort

- **Monolithe Spring Boot** : probablement une base de code de plusieurs centaines de milliers de lignes, avec une base de données relationnelle unique (Oracle/PostgreSQL) et des procédures stockées.
- **Couplage base de données** : tables partagées entre domaines fonctionnels, jointures cross-domaines, transactions distribuées implicites.
- **Intégrations synchrones** : appels REST/SOAP vers des systèmes tiers (core banking, Swift, systèmes de paiement) avec couplage temporel fort.
- **Données de référence** : référentiels clients, produits, tiers souvent centralisés et non segmentables immédiatement.

### 3.2 Zéro downtime

- **SLA 99,99%** : exigence typique du secteur bancaire, soit ~52 min d'indisponibilité max par an.
- **Fenêtres de maintenance** : quasi inexistantes pour les services critiques (paiements, virements SEPA temps réel).
- **Stratégie de migration progressive** : obligation d'utiliser le pattern **Strangler Fig** (cf. section 5.1) pour migrer service par service sans interruption.

### 3.3 Compétences

- **Gap Kubernetes** : les équipes Ops sont souvent formées sur des déploiements traditionnels (VM, bare metal). La montée en compétences sur K8s, Helm, GitOps (ArgoCD/Flux), observabilité (Prometheus/Grafana/OpenTelemetry) est un prérequis.
- **Gap architecture distribuée** : passage de la pensée monolithique (transactions ACID, appels synchrones) aux patterns distribués (eventual consistency, saga, CQRS, event sourcing).
- **Plan de formation** : prévoir 3-6 mois de ramp-up avec du pair programming, des katas architecture, et un accompagnement externe si nécessaire.

### 3.4 Budget

- **Coûts de migration** : la migration est un investissement (estimé généralement entre 1,5x et 3x le coût de maintenance du monolithe sur la période de transition).
- **Surcoût infra temporaire** : pendant la phase de cohabitation, le monolithe ET les microservices tournent en parallèle.
- **TCO Kubernetes** : ne pas sous-estimer les coûts de la plateforme (cluster managé, licences, monitoring, sécurité, équipes SRE).

---

## 4. Contexte réglementaire

### 4.1 PCI-DSS v4.0.1

Le standard PCI-DSS v4.0.1 (publié en 2024, pleinement applicable depuis mars 2025) impose des exigences directement impactées par une migration vers Kubernetes :

| Exigence PCI-DSS | Impact microservices/K8s |
|---|---|
| **Req. 1 & 2** : Sécurité réseau | Network policies Kubernetes, segmentation namespace, service mesh (Istio/Linkerd) pour le chiffrement mTLS inter-services |
| **Req. 3** : Protection des données stockées | Chiffrement at-rest des volumes (StorageClass encrypted), gestion des clés (Vault/KMS) |
| **Req. 4** : Chiffrement en transit | mTLS obligatoire entre tous les services dans le CDE (Cardholder Data Environment) |
| **Req. 6** : Développement sécurisé | Scan d'images Docker (Trivy, Snyk), admission controllers (OPA/Gatekeeper), supply chain sécurisée (Cosign, SBOM) |
| **Req. 7 & 8** : Contrôle d'accès | RBAC Kubernetes, service accounts dédiés, authentification forte (OIDC), pas de privilèges root dans les containers |
| **Req. 10** : Logging et monitoring | Centralisation des logs (ELK/Loki), audit logs K8s, traces distribuées (OpenTelemetry), rétention conforme |
| **Req. 11** : Tests de sécurité | Pen tests sur l'infra K8s, scan de vulnérabilités des images et du cluster |
| **Req. 12** : Politiques de sécurité | Documentation des politiques adaptées à l'environnement containerisé |

**Point d'attention** : le périmètre PCI-DSS (CDE) doit être clairement défini dans l'architecture microservices. La segmentation par namespaces et network policies doit être validée par un QSA (Qualified Security Assessor).

### 4.2 DORA (Regulation (EU) 2022/2554)

DORA est applicable depuis le **17 janvier 2025**. C'est un règlement (pas une directive), directement applicable dans tous les États membres de l'UE. Implications majeures pour ce projet :

- **Art. 5-16 - Gestion des risques ICT** : obligation d'un cadre de gestion des risques ICT couvrant protection, détection, réponse, reprise. La migration doit démontrer que le nouveau système améliore (ou au minimum maintient) le niveau de résilience.
- **Art. 17-23 - Reporting d'incidents** : obligation de notifier les incidents ICT majeurs aux autorités compétentes (ACPR en France). Les microservices multiplient les points de défaillance potentiels -> l'observabilité et la détection doivent être renforcées.
- **Art. 24-27 - Tests de résilience opérationnelle** : obligation de tests de résilience (tests de base annuels, TLPT/red team tous les 3 ans pour les entités significatives). Le chaos engineering (Litmus, Chaos Mesh) sur Kubernetes devient un outil de conformité DORA.
- **Art. 28-44 - Risque tiers ICT** : les fournisseurs cloud/K8s managés sont des tiers ICT. Obligation de registre d'information (Register of Information), clauses contractuelles spécifiques, plans de sortie. Les ESAs ont désigné les CTPP (Critical Third-Party Providers) en novembre 2025.
- **Art. 45 - Partage d'informations** : participation aux dispositifs de partage de threat intelligence.

**Alerte** : si le cluster Kubernetes est managé (EKS, AKS, GKE), le fournisseur cloud est un tiers ICT au sens de DORA. Les contrats doivent inclure les clauses de l'Art. 30 (auditabilité, plans de sortie, localisation des données, sous-traitance).

### 4.3 RGPD

- **Privacy by design** : chaque microservice traitant des données personnelles doit intégrer les principes RGPD dès la conception (minimisation, pseudonymisation, droit à l'effacement).
- **Registre des traitements** : la décomposition en microservices facilite la cartographie des traitements mais nécessite un registre mis à jour.
- **Transferts de données** : si le cluster K8s est hébergé hors UE ou si des services cloud US sont utilisés, vérifier la conformité des transferts (décision d'adéquation, clauses contractuelles types).
- **Data residency** : les données bancaires et personnelles des clients européens doivent rester dans l'UE (ou dans des juridictions adéquates).

### 4.4 LPM / OIV (si applicable)

Si l'établissement est désigné **Opérateur d'Importance Vitale (OIV)** au titre de la Loi de Programmation Militaire :

- **SIIV (Systèmes d'Information d'Importance Vitale)** : les systèmes critiques migrant vers Kubernetes doivent rester qualifiés SIIV.
- **Obligations ANSSI** : notification d'incidents, audits de sécurité, produits qualifiés.
- **Hébergement** : potentielles restrictions sur l'hébergement cloud (qualification SecNumCloud pour les données sensibles).

---

## 5. Recherche technique

### 5.1 Pattern Strangler Fig

Référence : Martin Fowler (2024, mise à jour de l'article original de 2004).

Le Strangler Fig est le pattern de migration recommandé pour ce type de projet :

1. **Identifier les domaines fonctionnels** (Domain-Driven Design - bounded contexts) : paiements, KYC, scoring crédit, gestion de comptes, notifications, reporting...
2. **Placer un API Gateway / reverse proxy** devant le monolithe (Kong, Envoy, Spring Cloud Gateway).
3. **Extraire un premier microservice** : choisir un domaine à faible risque et fort ROI (ex. : notifications, reporting, ou un nouveau besoin métier).
4. **Router le trafic** progressivement vers le nouveau service via le gateway.
5. **Itérer** : extraire service par service, en commençant par la périphérie et en terminant par le coeur transactionnel.

**Activités clés** (Cartwright, Horn, Lewis - Patterns of Legacy Displacement) :
- Comprendre les résultats attendus et aligner les parties prenantes.
- Découper le problème en sous-parties migrables.
- Livrer de manière incrémentale avec de la valeur à chaque itération.
- Transformer l'organisation en parallèle (Conway's Law).

**Architecture transitoire** : accepter le coût d'une architecture de transition (anti-corruption layer, dual writes, event sourcing temporaire) qui sera retirée une fois la migration terminée.

### 5.2 Patterns microservices essentiels

| Pattern | Usage | Implémentation recommandée |
|---|---|---|
| **API Gateway** | Point d'entrée unique, routage, auth | Kong, Envoy, Spring Cloud Gateway |
| **Service Mesh** | mTLS, observabilité, traffic management | Istio, Linkerd |
| **Circuit Breaker** | Isolation des pannes, fail-fast | Resilience4j (Spring Boot), Envoy |
| **Saga** | Transactions distribuées | Orchestration (Temporal, Axon) ou chorégraphie (Kafka events) |
| **CQRS** | Séparation lecture/écriture | Projections Kafka -> base de lecture optimisée |
| **Event Sourcing** | Audit trail, reconstitution d'état | Kafka + event store |
| **Outbox Pattern** | Garantie de publication d'événements | Debezium CDC depuis la base transactionnelle vers Kafka |
| **Database per Service** | Découplage données | Chaque service possède sa base (PostgreSQL, MongoDB selon besoin) |
| **Sidecar** | Cross-cutting concerns | Envoy proxy, agents de logging/monitoring |

### 5.3 12-Factor App

Les 12 facteurs sont le socle de conception cloud-native. Points critiques pour ce projet :

1. **Codebase** : un repo par service (ou monorepo avec build indépendant).
2. **Dependencies** : déclarées explicitement (Maven/Gradle, pas de dépendances implicites du monolithe).
3. **Config** : externalisée (ConfigMaps, Secrets K8s, Vault). Aucun secret dans le code ou les images.
4. **Backing Services** : bases de données, Kafka, Redis traités comme des ressources attachées.
5. **Build, Release, Run** : pipeline CI/CD distincte (build image -> push registry -> deploy K8s).
6. **Processes** : services stateless. État externalisé (Redis, base de données).
7. **Port Binding** : chaque service expose un port (container port -> K8s service).
8. **Concurrency** : scaling horizontal via les replicas K8s.
9. **Disposability** : démarrage rapide, arrêt graceful (preStop hooks, SIGTERM handling).
10. **Dev/Prod Parity** : environnements identiques grâce à Kubernetes + Helm/Kustomize.
11. **Logs** : traités comme des flux d'événements (stdout -> collecteur -> backend centralisé).
12. **Admin Processes** : jobs K8s pour les tâches ponctuelles (migrations de schéma, batch).

### 5.4 Stack technique cible

```
Application    : Spring Boot 3.x, Java 21+, Resilience4j
Messaging      : Apache Kafka (event backbone)
Containers     : Docker (images distroless/slim pour la sécurité)
Orchestration  : Kubernetes (managé ou on-premise)
Service Mesh   : Istio ou Linkerd (mTLS, observabilité)
CI/CD          : GitLab CI / GitHub Actions + ArgoCD (GitOps)
Observabilité  : OpenTelemetry + Prometheus + Grafana + Loki/ELK
Secrets        : HashiCorp Vault / K8s External Secrets Operator
Registry       : Harbor (avec scan Trivy intégré)
IaC            : Terraform / Crossplane pour l'infra K8s
```

---

## 6. Synthèse et alertes

### 6.1 Synthèse

Ce projet de migration est à la fois une transformation technique (monolithe -> microservices sur Kubernetes) et une transformation organisationnelle (silos -> squads produit autonomes). Le contexte bancaire ajoute une couche de complexité réglementaire significative (PCI-DSS v4, DORA, RGPD) qui contraint fortement les choix d'architecture et d'hébergement.

L'approche recommandée est une migration **progressive par Strangler Fig**, pilotée par la valeur métier, avec un investissement fort sur la plateforme (Kubernetes, observabilité, sécurité) et la montée en compétences des équipes.

### 6.2 Alertes

| # | Niveau | Alerte | Mitigation |
|---|---|---|---|
| A1 | CRITIQUE | **DORA - Risque tiers ICT** : si K8s managé, le cloud provider est un CTPP potentiel. Les contrats actuels ne couvrent probablement pas les exigences DORA Art. 28-30. | Audit contractuel immédiat. Intégrer les clauses DORA dans les contrats cloud. Préparer le Register of Information. |
| A2 | CRITIQUE | **PCI-DSS CDE** : la décomposition en microservices peut élargir le périmètre PCI-DSS si la segmentation n'est pas rigoureuse. | Définir le CDE dès la phase d'architecture. Valider la segmentation K8s (namespaces, network policies, mTLS) avec le QSA. |
| A3 | HAUT | **Zéro downtime pendant la migration** : la cohabitation monolithe/microservices crée des risques de double écriture, d'incohérence de données et de latence accrue. | Pattern Strangler Fig strict. Anti-corruption layer. Tests de charge en environnement iso-prod. Rollback automatisé. |
| A4 | HAUT | **Compétences** : gap significatif probable entre les compétences actuelles (Java monolithe, VM) et les compétences cibles (K8s, event-driven, observabilité distribuée). | Plan de formation structuré (3-6 mois). Recrutement/consulting ciblé. Inner source et communautés de pratique. |
| A5 | HAUT | **Complexité opérationnelle** : passer de 1 monolithe à N microservices multiplie la complexité de monitoring, debugging et incident management. | Investir dans l'observabilité (OpenTelemetry, distributed tracing) AVANT de commencer la migration. Runbooks. Alerting structuré. |
| A6 | MOYEN | **RGPD - localisation des données** : si des services cloud hors UE sont utilisés (ou des sous-traitants du cloud provider), risque de non-conformité sur les transferts. | Vérifier la localisation des données et des backups. Exiger des garanties contractuelles. Privilégier les régions UE. |
| A7 | MOYEN | **LPM/OIV** : si l'établissement est OIV, l'hébergement cloud non qualifié SecNumCloud peut être un blocage. | Clarifier le statut OIV/SIIV dès le cadrage. Si applicable, évaluer les offres SecNumCloud (OVH, Scaleway, 3DS Outscale). |
| A8 | MOYEN | **Coût de la migration** : risque de dépassement budgétaire si le périmètre n'est pas strictement contrôlé (scope creep, refactoring non planifié). | Approche MVP par service. Backlog de migration priorisé. Revues de coût régulières. |

---

## Annexe : Sources

- Martin Fowler, *Strangler Fig Application*, 2024 - https://martinfowler.com/bliki/StranglerFigApplication.html
- Ian Cartwright, Rob Horn, James Lewis, *Patterns of Legacy Displacement* - https://martinfowler.com/articles/patterns-legacy-displacement/
- PCI Security Standards Council, *PCI DSS v4.0.1* - https://www.pcisecuritystandards.org/document_library/
- Regulation (EU) 2022/2554 (DORA) - https://www.digital-operational-resilience-act.com/
- AWS Microservices - https://aws.amazon.com/microservices/
- 12-Factor App - https://12factor.net/
