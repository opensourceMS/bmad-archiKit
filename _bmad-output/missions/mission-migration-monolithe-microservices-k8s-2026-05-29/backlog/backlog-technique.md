---
title: "Backlog technique — Migration Monolithe Bancaire → Microservices K8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-backlog-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
phases: 5
epics: 18
estimation_totale: "18 mois"
---

# Backlog Technique — Migration Monolithe Bancaire → Microservices K8s

## Légende

| Taille | Effort estimé | Sprints (2 sem.) |
|--------|---------------|------------------|
| **S** | ≤ 5 j/h | < 1 sprint |
| **M** | 5–15 j/h | 1–2 sprints |
| **L** | 15–30 j/h | 2–3 sprints |
| **XL** | > 30 j/h | 3+ sprints |

**Priorités** : P0 (bloquant), P1 (critique), P2 (important), P3 (souhaitable)

---

## Phase 0 : Fondations (3 mois)

### Epic 1 — Plateforme Kubernetes EKS

**Description** : Provisionner l'infrastructure Kubernetes de production et non-production sur AWS EKS, avec architecture multi-AZ, hardening sécurité et conformité PCI-DSS/DORA.

**Dépendances** : Aucune (racine du projet)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E1-S1 | **En tant qu'** ingénieur plateforme, **je veux** provisionner un cluster EKS prod (3 AZ, Kubernetes 1.30+) via Terraform **afin de** disposer d'un control plane HA managé conforme au SLA 99,99%. | L | P0 |
| E1-S2 | **En tant qu'** ingénieur plateforme, **je veux** provisionner un cluster EKS non-prod (2 AZ, spot instances pour dev) via Terraform **afin de** disposer d'environnements dev/staging/preprod à coût maîtrisé. | M | P0 |
| E1-S3 | **En tant qu'** ingénieur sécurité, **je veux** configurer IRSA (IAM Roles for Service Accounts) sur les deux clusters **afin de** mapper les identités K8s aux permissions AWS selon le principe de least privilege. | M | P0 |
| E1-S4 | **En tant qu'** ingénieur plateforme, **je veux** créer un node pool dédié CDE (taints/tolerations) sur le cluster prod **afin d'** isoler physiquement les workloads manipulant les données cartes (PCI-DSS Req. 1). | M | P0 |
| E1-S5 | **En tant qu'** ingénieur plateforme, **je veux** configurer les namespaces prod (paiements-prod, virements-prod, comptes-prod, credits-prod, kyc-prod, reporting-prod, notification-prod, audit-prod, auth-prod) avec ResourceQuotas et LimitRanges **afin de** garantir l'isolation des ressources. | S | P0 |
| E1-S6 | **En tant qu'** ingénieur plateforme, **je veux** configurer les namespaces non-prod (*-dev, *-staging, *-preprod) avec ResourceQuotas **afin d'** éviter la contention entre environnements. | S | P1 |
| E1-S7 | **En tant qu'** ingénieur plateforme, **je veux** activer le chiffrement at-rest des etcd et volumes EBS via AWS KMS **afin de** satisfaire PCI-DSS Req. 3 (protection des données stockées). | S | P0 |
| E1-S8 | **En tant qu'** ingénieur plateforme, **je veux** configurer la politique d'audit Kubernetes (audit policy renforcée) sur le cluster prod **afin de** tracer toutes les actions sensibles (PCI-DSS Req. 10). | M | P0 |

**Critères d'acceptance globaux** :
- [ ] Clusters prod et non-prod accessibles, `kubectl get nodes` retourne les nœuds attendus
- [ ] IRSA fonctionnel — un pod de test assume un rôle IAM et accède à S3
- [ ] Node pool CDE isolé — un pod sans toleration ne se schedule pas sur les nœuds CDE
- [ ] Audit logs K8s visibles dans CloudWatch ou exportés vers le SIEM
- [ ] Terraform state sécurisé (S3 + DynamoDB lock, chiffré)
- [ ] Documentation d'architecture validée (diagramme réseau VPC, subnets, security groups)

---

### Epic 2 — CI/CD GitLab + ArgoCD

**Description** : Déployer le pipeline CI/CD GitOps avec GitLab CI self-hosted pour le build/test/scan et ArgoCD pour le déploiement déclaratif sur Kubernetes.

**Dépendances** : Epic 1 (clusters K8s disponibles)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E2-S1 | **En tant qu'** ingénieur plateforme, **je veux** déployer GitLab self-hosted (Omnibus ou Helm) avec PostgreSQL et Redis en HA **afin de** disposer d'un SCM/CI souverain (pas de tiers ICT DORA). | L | P0 |
| E2-S2 | **En tant qu'** ingénieur plateforme, **je veux** configurer des GitLab Runners Kubernetes sur le cluster non-prod **afin d'** exécuter les jobs CI dans des pods éphémères isolés. | M | P0 |
| E2-S3 | **En tant qu'** ingénieur DevOps, **je veux** créer un pipeline CI template (.gitlab-ci.yml) incluant build Maven/Gradle (Java 21), tests unitaires, couverture, SAST (Semgrep), build Docker (distroless), scan Trivy, signing Cosign, push Harbor **afin de** standardiser le pipeline pour tous les microservices. | L | P0 |
| E2-S4 | **En tant qu'** ingénieur plateforme, **je veux** déployer ArgoCD sur les clusters prod et non-prod en mode multi-cluster (App of Apps) **afin de** gérer le déploiement GitOps de tous les microservices et composants d'infrastructure. | M | P0 |
| E2-S5 | **En tant qu'** ingénieur DevOps, **je veux** configurer ArgoCD avec la stratégie de sync automatique sur non-prod et sync manuelle (avec approval) sur prod **afin de** garantir un contrôle des déploiements en production. | S | P0 |
| E2-S6 | **En tant qu'** ingénieur plateforme, **je veux** déployer Harbor self-hosted avec Trivy intégré, policies d'admission (CVE critiques bloquantes) et réplication DR **afin de** sécuriser la supply chain d'images Docker. | L | P0 |
| E2-S7 | **En tant qu'** ingénieur sécurité, **je veux** configurer Cosign pour la signature des images et l'admission controller (OPA/Kyverno) pour rejeter les images non signées **afin de** garantir l'intégrité de la supply chain (PCI-DSS Req. 6). | M | P1 |
| E2-S8 | **En tant qu'** ingénieur DevOps, **je veux** générer automatiquement les SBOM (Syft/Trivy) à chaque build et les stocker dans Harbor **afin de** tracer les dépendances pour la conformité et la réponse aux CVE. | S | P2 |

**Critères d'acceptance globaux** :
- [ ] Pipeline CI exécuté de bout en bout sur un projet Java de test : build → test → scan → sign → push Harbor → ArgoCD sync → pod déployé sur K8s
- [ ] Image non signée rejetée par l'admission controller en prod
- [ ] Image avec CVE critique bloquée par Harbor et non déployable
- [ ] ArgoCD dashboard accessible, montrant l'état de sync de tous les applicatifs
- [ ] Rollback automatique fonctionnel (ArgoCD health check failed → revert)
- [ ] GitLab + Harbor sauvegardés (backup automatisé, testé)

---

### Epic 3 — Observabilité Prometheus/Grafana/Loki/Tempo

**Description** : Déployer la stack d'observabilité LGTM (Loki, Grafana, Tempo, Mimir/Prometheus) avec OpenTelemetry comme couche d'instrumentation unifiée, conformément aux exigences de rétention PCI-DSS.

**Dépendances** : Epic 1

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E3-S1 | **En tant qu'** ingénieur SRE, **je veux** déployer Prometheus en HA (via kube-prometheus-stack) avec Thanos pour la rétention longue durée (backend S3) **afin de** collecter les métriques K8s, Istio, Kong et applicatives avec rétention ≥ 12 mois (PCI-DSS Req. 10.7). | L | P0 |
| E3-S2 | **En tant qu'** ingénieur SRE, **je veux** déployer Loki en mode cluster avec backend S3 pour les logs **afin de** centraliser les logs applicatifs et système avec rétention 12 mois / 3 mois immédiatement disponibles. | M | P0 |
| E3-S3 | **En tant qu'** ingénieur SRE, **je veux** déployer Tempo avec backend S3 pour le tracing distribué **afin de** corréler les traces inter-services (latence, erreurs, dépendances). | M | P1 |
| E3-S4 | **En tant qu'** ingénieur SRE, **je veux** déployer Grafana avec les dashboards pré-configurés (K8s, Istio, Kong, Spring Boot, Kafka) et la corrélation logs↔traces↔métriques **afin de** fournir une vue unifiée de l'état du système. | M | P0 |
| E3-S5 | **En tant qu'** ingénieur SRE, **je veux** déployer l'OpenTelemetry Collector en DaemonSet sur chaque cluster **afin de** collecter et distribuer métriques, logs et traces vers Prometheus/Loki/Tempo. | M | P1 |
| E3-S6 | **En tant qu'** ingénieur SRE, **je veux** configurer Alertmanager avec des règles d'alerte critiques (pod crash, latence > SLO, erreurs 5xx, disk full, certificate expiry) et intégration PagerDuty/OpsGenie **afin de** détecter les incidents en temps réel. | M | P0 |
| E3-S7 | **En tant qu'** ingénieur SRE, **je veux** créer un dashboard Grafana dédié à la migration Strangler Fig (% trafic monolithe vs microservices par endpoint) **afin de** piloter la progression de la migration. | S | P2 |

**Critères d'acceptance globaux** :
- [ ] Métriques K8s, Istio et applicatives visibles dans Grafana
- [ ] Logs accessibles dans Grafana/Loki avec recherche full-text
- [ ] Traces distribuées visibles dans Grafana/Tempo
- [ ] Corrélation logs↔traces fonctionnelle (click-through)
- [ ] Alertes critiques déclenchées et reçues dans PagerDuty/OpsGenie (test)
- [ ] Rétention métriques et logs vérifiée ≥ 12 mois (Thanos/Loki S3)

---

### Epic 4 — Sécurité fondations (Keycloak, Vault, Istio, Cilium)

**Description** : Déployer les composants de sécurité fondamentaux : IAM (Keycloak), gestion des secrets (Vault), service mesh (Istio), segmentation réseau (Cilium), admission control (OPA/Gatekeeper), détection runtime (Falco).

**Dépendances** : Epic 1, Epic 3 (observabilité pour le monitoring sécurité)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E4-S1 | **En tant qu'** ingénieur sécurité, **je veux** déployer Keycloak en HA (2+ replicas, PostgreSQL dédié) avec fédération LDAP/AD existant **afin de** centraliser l'authentification OAuth2/OIDC pour tous les microservices. | L | P0 |
| E4-S2 | **En tant qu'** ingénieur sécurité, **je veux** configurer les realms, clients OAuth2 et rôles Keycloak pour les 9 bounded contexts **afin de** préparer le RBAC applicatif (PCI-DSS Req. 7-8). | M | P0 |
| E4-S3 | **En tant qu'** ingénieur sécurité, **je veux** déployer HashiCorp Vault en HA (3 replicas, Raft storage) sur le cluster prod **afin de** centraliser la gestion des secrets avec audit trail (PCI-DSS Req. 3, 8). | L | P0 |
| E4-S4 | **En tant qu'** ingénieur sécurité, **je veux** configurer Vault Agent Injector pour l'injection de secrets dans les pods et le PKI engine pour les certificats mTLS **afin d'** éliminer les secrets en clair dans les fichiers de configuration. | M | P0 |
| E4-S5 | **En tant qu'** ingénieur sécurité, **je veux** configurer le Transit engine Vault pour le chiffrement applicatif des données cartes (PAN) **afin de** satisfaire PCI-DSS Req. 3 (protection des données stockées). | M | P0 |
| E4-S6 | **En tant qu'** ingénieur plateforme, **je veux** déployer Istio (mode ambient si stable, sinon sidecar) en mode PERMISSIVE sur le cluster prod **afin de** préparer le mTLS inter-services et les authorization policies L7. | L | P0 |
| E4-S7 | **En tant qu'** ingénieur plateforme, **je veux** installer Cilium comme CNI sur les clusters EKS avec Hubble activé **afin de** disposer des network policies L3/L4/L7 et du chiffrement WireGuard (PCI-DSS Req. 1, 4). | L | P0 |
| E4-S8 | **En tant qu'** ingénieur sécurité, **je veux** configurer les network policies Cilium "default deny" sur le namespace CDE (paiements-prod, virements-prod) avec whitelist explicite **afin d'** isoler le CDE conformément à PCI-DSS Req. 1. | M | P0 |
| E4-S9 | **En tant qu'** ingénieur sécurité, **je veux** déployer OPA/Gatekeeper avec les politiques minimales (pas de root, registry autorisé, images signées, pas de latest, resource limits, read-only rootfs) **afin d'** enforcer les standards de sécurité des pods (PCI-DSS Req. 6). | M | P0 |
| E4-S10 | **En tant qu'** ingénieur sécurité, **je veux** déployer Falco avec des règles personnalisées pour le CDE (accès fichiers sensibles, appels système suspects, connexions réseau non autorisées) **afin de** détecter les comportements anormaux en runtime (DORA Art. 17-23). | M | P1 |
| E4-S11 | **En tant qu'** ingénieur sécurité, **je veux** déployer la stack ELK (Fluent Bit → Elasticsearch → Kibana) pour les logs de sécurité et audit **afin de** centraliser les pistes d'audit (PCI-DSS Req. 10) avec rétention 12 mois. | L | P1 |

**Critères d'acceptance globaux** :
- [ ] Keycloak accessible, authentification OIDC fonctionnelle avec un client de test
- [ ] Fédération LDAP/AD opérationnelle — utilisateurs existants authentifiés via Keycloak
- [ ] Vault opérationnel — un pod de test récupère un secret via Vault Agent Injector
- [ ] Dynamic secrets Vault : credentials PostgreSQL éphémères générés et révoqués automatiquement
- [ ] Transit engine : chiffrement/déchiffrement d'un PAN de test via l'API Vault
- [ ] Istio mTLS PERMISSIVE actif — métriques Istio visibles dans Grafana
- [ ] Cilium network policies "default deny" appliquées sur le namespace CDE — trafic non autorisé bloqué (test avec un pod non autorisé)
- [ ] OPA/Gatekeeper : un pod privileged rejeté à l'admission
- [ ] Falco : alerte générée lors d'un `exec` dans un pod du namespace CDE
- [ ] Logs de sécurité visibles dans Kibana avec rétention configurée

---

### Epic 5 — Kafka/Strimzi Setup

**Description** : Déployer l'infrastructure Kafka via l'opérateur Strimzi avec Schema Registry, Kafka Connect (Debezium pour le CDC) et l'outillage d'observabilité Kafka.

**Dépendances** : Epic 1, Epic 3

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E5-S1 | **En tant qu'** ingénieur plateforme, **je veux** déployer l'opérateur Strimzi sur les clusters prod et non-prod **afin de** gérer Kafka de manière Kubernetes-native (CRDs). | S | P0 |
| E5-S2 | **En tant qu'** ingénieur plateforme, **je veux** provisionner un cluster Kafka prod (3 brokers, 3 AZ, replication.factor=3, min.insync.replicas=2, acks=all, volumes EBS gp3 chiffrés 500 Go/broker) **afin de** disposer d'un event backbone HA et durable. | L | P0 |
| E5-S3 | **En tant qu'** ingénieur plateforme, **je veux** provisionner un cluster Kafka non-prod (1-3 brokers, config allégée) **afin de** disposer d'un environnement Kafka pour les tests. | M | P1 |
| E5-S4 | **En tant qu'** ingénieur plateforme, **je veux** déployer le Schema Registry (Apicurio ou Confluent OSS) **afin de** versionner les schémas Avro/Protobuf des événements métier et garantir la compatibilité. | M | P0 |
| E5-S5 | **En tant qu'** ingénieur plateforme, **je veux** déployer Kafka Connect (Strimzi KafkaConnect CRD) avec le connecteur Debezium PostgreSQL **afin de** préparer le Change Data Capture (CDC) du monolithe vers Kafka. | M | P0 |
| E5-S6 | **En tant qu'** ingénieur plateforme, **je veux** configurer le S3 Sink Connector pour l'archivage long terme des événements **afin de** satisfaire les exigences de rétention d'audit (PCI-DSS Req. 10). | S | P1 |
| E5-S7 | **En tant qu'** ingénieur plateforme, **je veux** configurer l'export des métriques JMX Kafka vers Prometheus et créer les dashboards Grafana Kafka **afin de** monitorer la santé du cluster (lag, throughput, ISR). | S | P0 |
| E5-S8 | **En tant qu'** ingénieur plateforme, **je veux** déployer une UI Kafka (Redpanda Console) en lecture seule en prod **afin de** permettre l'inspection des topics et messages pour le debugging et l'audit. | S | P2 |
| E5-S9 | **En tant qu'** ingénieur plateforme, **je veux** créer les topics métier initiaux (notification.*, audit.*) avec les configurations de rétention appropriées **afin de** préparer l'extraction du premier microservice. | S | P0 |

**Critères d'acceptance globaux** :
- [ ] Cluster Kafka prod opérationnel — 3 brokers, replication vérifiée
- [ ] Schema Registry accessible — un schéma Avro de test enregistré et validé
- [ ] Kafka Connect avec Debezium : CDC fonctionnel sur une table de test PostgreSQL → topic Kafka
- [ ] Métriques Kafka visibles dans Grafana (lag consumer, throughput, ISR count)
- [ ] Topics métier créés avec les bons paramètres de rétention
- [ ] Kafka UI accessible en lecture seule sur prod

---

## Phase 1 : Pilote — Service Notification (2 mois)

### Epic 6 — Extraction du service Notification

**Description** : Extraire le premier microservice (Notification) du monolithe selon le pattern Strangler Fig. Ce service est non-critique (pas de données carte, pas dans le CDE) et sert de pilote pour valider l'ensemble de la chaîne : architecture, CI/CD, observabilité, sécurité, communication Kafka.

**Dépendances** : Epic 1–5 (toutes les fondations)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E6-S1 | **En tant qu'** architecte, **je veux** définir le contrat API OpenAPI 3.x du service Notification (endpoints, modèle de données, événements Kafka consommés/produits) **afin de** formaliser les frontières du bounded context. | M | P0 |
| E6-S2 | **En tant que** développeur, **je veux** créer le squelette du microservice Notification (Spring Boot 3.x, Java 21, structure hexagonale, Dockerfile distroless, Helm chart) **afin de** disposer de la base de code standardisée. | M | P0 |
| E6-S3 | **En tant que** développeur, **je veux** implémenter la logique métier de notification (email, SMS, push) extraite du monolithe **afin de** reproduire le comportement existant dans le microservice. | L | P0 |
| E6-S4 | **En tant que** développeur, **je veux** configurer le microservice Notification pour consommer les événements Kafka (PaiementEffectué, VirementOrdonné, CompteCréé, etc.) **afin de** déclencher les notifications de manière asynchrone. | M | P0 |
| E6-S5 | **En tant que** développeur, **je veux** provisionner la base de données PostgreSQL dédiée au service Notification (templates, historique, préférences) **afin de** respecter le pattern Database per Service. | M | P0 |
| E6-S6 | **En tant que** développeur, **je veux** intégrer Spring Security OAuth2 avec Keycloak pour l'authentification du service Notification **afin de** sécuriser les API REST (PCI-DSS Req. 7-8). | S | P0 |
| E6-S7 | **En tant qu'** ingénieur SRE, **je veux** instrumenter le service Notification avec OpenTelemetry (métriques Micrometer, traces, logs structurés) **afin de** le rendre observable dans Grafana. | S | P0 |
| E6-S8 | **En tant que** QA, **je veux** écrire les tests d'intégration et de contrat (Pact/Spring Cloud Contract) pour le service Notification **afin de** valider la non-régression et la compatibilité avec le monolithe. | M | P1 |
| E6-S9 | **En tant que** développeur, **je veux** déployer le service Notification sur le cluster non-prod via le pipeline CI/CD GitLab + ArgoCD **afin de** valider la chaîne complète de déploiement. | S | P0 |
| E6-S10 | **En tant que** développeur, **je veux** déployer le service Notification en production et vérifier son bon fonctionnement avec des canary tests **afin de** mettre en service le premier microservice. | M | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Notification déployé en prod, pods healthy, métriques dans Grafana
- [ ] Notifications déclenchées par événements Kafka (test end-to-end)
- [ ] API REST sécurisée par OAuth2/Keycloak — accès refusé sans token valide
- [ ] Pipeline CI/CD complet exécuté avec succès (build → scan → deploy)
- [ ] Tests de contrat passants
- [ ] Aucune régression fonctionnelle vs le comportement du monolithe

---

### Epic 7 — Anti-Corruption Layer (ACL) + Intégration Monolithe

**Description** : Mettre en place l'Anti-Corruption Layer entre le monolithe et le microservice Notification, configurer le routage Strangler Fig via Kong, et valider la cohabitation monolithe/microservice.

**Dépendances** : Epic 6

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E7-S1 | **En tant qu'** architecte, **je veux** concevoir et documenter le pattern ACL pour la communication monolithe ↔ microservice Notification (API adapter, event translator) **afin d'** isoler les modèles de domaine. | M | P0 |
| E7-S2 | **En tant que** développeur, **je veux** implémenter l'ACL côté monolithe (adapter REST/Kafka qui traduit les appels internes vers les contrats du microservice Notification) **afin de** permettre au monolithe d'utiliser le service extrait. | L | P0 |
| E7-S3 | **En tant que** développeur, **je veux** configurer Kong API Gateway pour router les requêtes /api/notifications vers le microservice Notification (et non plus le monolithe) **afin de** basculer progressivement le trafic via Strangler Fig. | M | P0 |
| E7-S4 | **En tant que** développeur, **je veux** configurer le routage canary dans Kong (10% → 50% → 100% du trafic vers le microservice) **afin de** migrer progressivement sans interruption de service. | M | P0 |
| E7-S5 | **En tant que** développeur, **je veux** configurer Debezium CDC pour capturer les changements de la table notifications du monolithe et les publier sur Kafka **afin de** synchroniser les données pendant la période de cohabitation. | M | P0 |
| E7-S6 | **En tant que** développeur, **je veux** implémenter un mécanisme de réconciliation automatisée (comparaison des données monolithe vs microservice) **afin de** détecter et corriger les incohérences pendant le dual-write. | M | P1 |
| E7-S7 | **En tant que** QA, **je veux** exécuter les tests de non-régression end-to-end sur les flux de notification (monolithe → Kafka → microservice → notification envoyée) **afin de** valider l'intégration complète. | M | P0 |
| E7-S8 | **En tant que** développeur, **je veux** supprimer le code de notification du monolithe une fois 100% du trafic basculé et stable depuis ≥ 2 semaines **afin de** réduire la dette technique du monolithe. | S | P2 |

**Critères d'acceptance globaux** :
- [ ] ACL fonctionnel — le monolithe appelle le microservice Notification sans connaître son modèle interne
- [ ] Kong route 100% du trafic /api/notifications vers le microservice
- [ ] Zero downtime pendant la bascule (vérification métriques SLI)
- [ ] Réconciliation : aucune incohérence détectée sur les 7 derniers jours
- [ ] Tests de non-régression passants à 100%
- [ ] Retour arrière validé (re-routage vers le monolithe en < 5 min)

---

## Phase 2 : Services non-critiques (4 mois)

### Epic 8 — Service KYC/AML

**Description** : Extraire le service KYC/AML (Know Your Customer / Anti-Money Laundering) du monolithe. Ce domaine est réglementairement sensible (conformité LCB-FT) mais ne manipule pas de données cartes (hors CDE).

**Dépendances** : Epic 6–7 (patterns ACL et Strangler Fig validés)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E8-S1 | **En tant qu'** architecte, **je veux** définir le contrat API et les événements Kafka du service KYC/AML **afin de** formaliser les frontières du bounded context. | M | P0 |
| E8-S2 | **En tant que** développeur, **je veux** créer le microservice KYC/AML (Spring Boot 3.x, architecture hexagonale, base PostgreSQL dédiée) **afin de** disposer d'un service autonome pour la conformité client. | L | P0 |
| E8-S3 | **En tant que** développeur, **je veux** implémenter les flux de vérification d'identité, scoring risque et détection de transactions suspectes **afin de** reproduire les fonctionnalités LCB-FT existantes. | XL | P0 |
| E8-S4 | **En tant que** développeur, **je veux** implémenter l'ACL et le routage Strangler Fig (Kong) pour le service KYC/AML **afin de** basculer progressivement le trafic. | L | P0 |
| E8-S5 | **En tant que** développeur, **je veux** migrer les données KYC de la base monolithique vers la base PostgreSQL dédiée via CDC Debezium **afin de** respecter le pattern Database per Service. | L | P0 |
| E8-S6 | **En tant que** QA, **je veux** exécuter les tests de non-régression sur les flux KYC/AML (vérification identité, alerte LCB-FT) **afin de** garantir la conformité réglementaire. | M | P0 |

**Critères d'acceptance globaux** :
- [ ] Service KYC/AML en prod, 100% du trafic basculé
- [ ] Vérifications d'identité fonctionnelles (test end-to-end)
- [ ] Alertes LCB-FT générées correctement (comparaison avec le monolithe)
- [ ] Base PostgreSQL dédiée, données migrées, pas de requêtes vers la base monolithique
- [ ] Conformité LCB-FT validée par l'équipe Conformité

---

### Epic 9 — Service Référentiel Client

**Description** : Extraire le service Référentiel Client (données client, adresses, contacts, préférences). Source de vérité pour les données client non-carte.

**Dépendances** : Epic 8 (le KYC consomme des données du Référentiel Client)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E9-S1 | **En tant qu'** architecte, **je veux** définir le contrat API (CRUD client, recherche, événements ClientCréé/ClientModifié) du service Référentiel Client **afin de** formaliser le bounded context. | M | P0 |
| E9-S2 | **En tant que** développeur, **je veux** créer le microservice Référentiel Client avec base PostgreSQL dédiée **afin de** centraliser les données client dans un service autonome. | L | P0 |
| E9-S3 | **En tant que** développeur, **je veux** implémenter les API CRUD, la recherche full-text et les événements Kafka de changement client **afin de** fournir la source de vérité pour les données client. | L | P0 |
| E9-S4 | **En tant que** développeur, **je veux** implémenter l'ACL monolithe et le routage Strangler Fig (Kong) **afin de** basculer le trafic Référentiel Client. | M | P0 |
| E9-S5 | **En tant que** développeur, **je veux** migrer les données client (~tables clients, adresses, contacts) via CDC Debezium vers la base dédiée **afin de** compléter l'extraction. | L | P0 |
| E9-S6 | **En tant que** développeur, **je veux** configurer les mécanismes de conformité RGPD (droit d'accès, droit à l'effacement, export données) dans le service Référentiel Client **afin de** satisfaire les obligations de protection des données personnelles. | M | P1 |

**Critères d'acceptance globaux** :
- [ ] Service Référentiel Client en prod, 100% du trafic basculé
- [ ] API CRUD fonctionnelles, événements Kafka publiés
- [ ] Données migrées, base dédiée opérationnelle
- [ ] RGPD : droit d'accès et droit à l'effacement fonctionnels (test)
- [ ] KYC/AML consomme les événements ClientModifié correctement

---

### Epic 10 — Service Reporting

**Description** : Extraire le service Reporting avec architecture CQRS (base de lecture dénormalisée alimentée par événements Kafka). Producteur de rapports réglementaires et analytiques.

**Dépendances** : Epic 5 (Kafka), Epics 6–9 (événements des services déjà extraits)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E10-S1 | **En tant qu'** architecte, **je veux** concevoir l'architecture CQRS du service Reporting (projections en lecture alimentées par les événements Kafka de tous les services) **afin de** découpler le reporting du modèle d'écriture. | M | P0 |
| E10-S2 | **En tant que** développeur, **je veux** créer le microservice Reporting avec base PostgreSQL en lecture dénormalisée **afin de** disposer d'un service de reporting autonome et performant. | L | P0 |
| E10-S3 | **En tant que** développeur, **je veux** implémenter les consumers Kafka qui alimentent les projections de reporting (notifications, KYC, clients) **afin de** construire les vues de données agrégées. | L | P0 |
| E10-S4 | **En tant que** développeur, **je veux** implémenter les API de génération de rapports réglementaires (LCB-FT, COREP, FINREP) **afin de** satisfaire les obligations de reporting. | XL | P0 |
| E10-S5 | **En tant que** développeur, **je veux** migrer les rapports existants du monolithe (stored procedures → code Java/Spring) **afin d'** éliminer la dépendance aux procédures stockées Oracle. | XL | P0 |
| E10-S6 | **En tant que** QA, **je veux** valider la parité des rapports (output microservice vs monolithe) sur un jeu de données de référence **afin de** garantir l'exactitude réglementaire. | L | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Reporting en prod, projections alimentées par Kafka
- [ ] Rapports réglementaires générés et identiques aux rapports du monolithe (parité vérifiée)
- [ ] Latence de projection ≤ 5 secondes (eventual consistency acceptable pour le reporting)
- [ ] Procédures stockées Oracle associées au reporting identifiées et migrées

---

### Epic 11 — Service Audit

**Description** : Extraire le service Audit (piste d'audit, journal des opérations). Ce service est critique pour PCI-DSS Req. 10 et DORA Art. 17-23.

**Dépendances** : Epic 5 (Kafka), Epic 4 (ELK/Falco)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E11-S1 | **En tant qu'** architecte, **je veux** définir le modèle d'événements d'audit standardisé (qui, quoi, quand, résultat, IP source) **afin de** normaliser la piste d'audit (PCI-DSS Req. 10.2-10.3). | M | P0 |
| E11-S2 | **En tant que** développeur, **je veux** créer le microservice Audit (consumer Kafka, base PostgreSQL immutable/append-only) **afin de** centraliser la piste d'audit de tous les microservices. | L | P0 |
| E11-S3 | **En tant que** développeur, **je veux** implémenter l'API de recherche d'audit (par utilisateur, date, action, service) avec pagination **afin de** permettre les investigations conformité et sécurité. | M | P0 |
| E11-S4 | **En tant que** développeur, **je veux** intégrer le service Audit avec ELK (double écriture PostgreSQL + Elasticsearch) **afin de** offrir la recherche full-text et les dashboards Kibana. | M | P1 |
| E11-S5 | **En tant qu'** ingénieur sécurité, **je veux** configurer la rétention d'audit à 12 mois avec 3 mois immédiatement disponibles et archivage S3 **afin de** satisfaire PCI-DSS Req. 10.7. | S | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Audit en prod, consommant les événements d'audit de tous les services
- [ ] Piste d'audit interrogeable (API + Kibana)
- [ ] Rétention 12 mois configurée et vérifiée
- [ ] Intégrité de la piste d'audit (append-only, pas de modification/suppression possible)

---

## Phase 3 : Services critiques (6 mois)

### Epic 12 — Service Paiements (CDE PCI-DSS)

**Description** : Extraire le service Paiements du monolithe. Ce service est dans le CDE (Cardholder Data Environment) car il manipule les données de cartes bancaires (PAN, CVV). Architecture avec isolation renforcée, Vault transit engine pour le chiffrement, conformité PCI-DSS stricte.

**Dépendances** : Epic 1 (node pool CDE), Epic 4 (Vault transit, Cilium CDE, Istio STRICT), Epic 5 (Kafka)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E12-S1 | **En tant qu'** architecte, **je veux** concevoir l'architecture détaillée du service Paiements (API, modèle de données, tokenisation, flux de paiement, événements Kafka) en conformité PCI-DSS v4 **afin de** documenter le design pour le QSA. | L | P0 |
| E12-S2 | **En tant que** développeur, **je veux** créer le microservice Paiements (Spring Boot 3.x, architecture hexagonale, base PostgreSQL dédiée déployée sur le node pool CDE) **afin de** disposer d'un service isolé dans le CDE. | L | P0 |
| E12-S3 | **En tant que** développeur, **je veux** implémenter la tokenisation des PAN via Vault Transit engine (chiffrement/déchiffrement transparent) **afin de** ne jamais stocker de PAN en clair (PCI-DSS Req. 3). | L | P0 |
| E12-S4 | **En tant que** développeur, **je veux** implémenter les flux de paiement (autorisation, capture, annulation, remboursement) **afin de** reproduire les fonctionnalités existantes du monolithe. | XL | P0 |
| E12-S5 | **En tant que** développeur, **je veux** implémenter la saga orchestrée Temporal pour les flux de paiement multi-services (Paiement → Compte → Notification) avec compensations explicites **afin de** garantir la cohérence transactionnelle distribuée. | XL | P0 |
| E12-S6 | **En tant qu'** ingénieur sécurité, **je veux** basculer Istio en mode STRICT sur le namespace paiements-prod et configurer les Authorization Policies restrictives **afin d'** enforcer le mTLS et le least privilege (PCI-DSS Req. 4). | M | P0 |
| E12-S7 | **En tant qu'** ingénieur sécurité, **je veux** valider les network policies Cilium du namespace CDE (test de pénétration, vérification qu'aucun pod non autorisé ne communique avec le CDE) **afin de** démontrer la segmentation au QSA. | M | P0 |
| E12-S8 | **En tant que** développeur, **je veux** implémenter l'ACL et le routage Strangler Fig (Kong) pour les API de paiement avec bascule canary progressive **afin de** migrer le trafic sans interruption. | L | P0 |
| E12-S9 | **En tant que** développeur, **je veux** migrer les données de paiement (historique, templates, configurations) vers la base PostgreSQL dédiée via CDC Debezium **afin de** compléter la séparation des données. | L | P0 |
| E12-S10 | **En tant que** QA, **je veux** exécuter les tests PCI-DSS spécifiques (scan ASV, test de pénétration réseau et applicatif, revue de code sécurité) sur le service Paiements **afin de** préparer la validation QSA. | L | P0 |
| E12-S11 | **En tant que** conformité, **je veux** documenter le flux de données cartes (data flow diagram), l'inventaire des composants CDE et les contrôles de sécurité pour le QSA **afin de** faciliter l'audit PCI-DSS. | M | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Paiements déployé sur le node pool CDE, pods healthy
- [ ] Tokenisation PAN fonctionnelle — aucun PAN en clair dans les logs, la base ou les messages Kafka
- [ ] Saga Temporal : paiement complet (autorisation → capture) + compensation fonctionnelle (annulation)
- [ ] mTLS STRICT actif, authorization policies enforced
- [ ] Network policies CDE validées — pas de communication non autorisée
- [ ] Tests de pénétration passés sans finding critique
- [ ] Documentation PCI-DSS prête pour le QSA

---

### Epic 13 — Service Virements (CDE PCI-DSS)

**Description** : Extraire le service Virements (SEPA, internationaux). Partiellement dans le CDE (les virements par carte).

**Dépendances** : Epic 12 (patterns CDE validés), Epic 5 (Kafka)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E13-S1 | **En tant qu'** architecte, **je veux** concevoir l'architecture du service Virements (SEPA SCT/SDD, internationaux, événements Kafka) **afin de** formaliser le bounded context. | M | P0 |
| E13-S2 | **En tant que** développeur, **je veux** créer le microservice Virements (Spring Boot 3.x, base PostgreSQL, déployé sur le node pool CDE pour les composants manipulant des données carte) **afin de** disposer d'un service autonome. | L | P0 |
| E13-S3 | **En tant que** développeur, **je veux** implémenter les flux de virement SEPA (SCT, SDD, recall) et internationaux **afin de** reproduire les fonctionnalités existantes. | XL | P0 |
| E13-S4 | **En tant que** développeur, **je veux** implémenter la saga orchestrée Temporal VirementSaga (Virement → Débit Compte → Notification → Audit) avec compensations **afin de** garantir la cohérence transactionnelle. | L | P0 |
| E13-S5 | **En tant que** développeur, **je veux** implémenter l'ACL et le routage Strangler Fig pour les virements **afin de** basculer progressivement le trafic. | L | P0 |
| E13-S6 | **En tant que** développeur, **je veux** migrer les données de virement vers la base PostgreSQL dédiée **afin de** compléter la séparation. | L | P0 |
| E13-S7 | **En tant que** QA, **je veux** exécuter les tests de non-régression sur tous les types de virements (SEPA SCT, SDD, internationaux, recall) **afin de** garantir la parité fonctionnelle. | L | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Virements en prod, 100% du trafic basculé
- [ ] Virements SEPA SCT/SDD fonctionnels (test end-to-end avec partenaire bancaire de test)
- [ ] Saga Temporal VirementSaga : virement complet + compensation en cas d'échec
- [ ] Données migrées, base dédiée opérationnelle

---

### Epic 14 — Service Crédits

**Description** : Extraire le service Crédits (octroi, gestion, amortissement). Flux complexes impliquant le scoring, la création de compte, et les échéanciers.

**Dépendances** : Epic 12–13 (patterns sagas validés), Epic 8 (KYC pour le scoring), Epic 9 (Référentiel Client)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E14-S1 | **En tant qu'** architecte, **je veux** concevoir l'architecture du service Crédits (octroi, scoring, amortissement, événements Kafka) **afin de** formaliser le bounded context. | M | P0 |
| E14-S2 | **En tant que** développeur, **je veux** créer le microservice Crédits (Spring Boot 3.x, base PostgreSQL dédiée) **afin de** disposer d'un service autonome pour la gestion des crédits. | L | P0 |
| E14-S3 | **En tant que** développeur, **je veux** implémenter le flux d'octroi de crédit (demande → scoring KYC → décision → création compte → échéancier → notification) **afin de** reproduire les fonctionnalités existantes. | XL | P0 |
| E14-S4 | **En tant que** développeur, **je veux** implémenter la saga orchestrée Temporal OctoiCreditSaga avec compensations **afin de** garantir la cohérence du flux d'octroi multi-services. | L | P0 |
| E14-S5 | **En tant que** développeur, **je veux** migrer les procédures stockées Oracle de calcul d'amortissement vers du code Java/Spring **afin d'** éliminer la dépendance Oracle. | XL | P0 |
| E14-S6 | **En tant que** développeur, **je veux** implémenter l'ACL et le routage Strangler Fig pour les crédits **afin de** basculer progressivement le trafic. | L | P0 |
| E14-S7 | **En tant que** QA, **je veux** valider la parité des calculs d'amortissement (microservice vs procédures stockées Oracle) sur un jeu de données de référence **afin de** garantir l'exactitude financière. | L | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Crédits en prod, 100% du trafic basculé
- [ ] Flux d'octroi complet fonctionnel (test end-to-end)
- [ ] Calculs d'amortissement identiques aux procédures stockées Oracle (parité vérifiée à l'euro-centime)
- [ ] Saga OctoiCreditSaga : octroi complet + compensation en cas de refus

---

### Epic 15 — Déploiement Temporal (Saga Orchestrator)

**Description** : Déployer et configurer Temporal comme orchestrateur de sagas pour les flux transactionnels critiques (paiements, virements, crédits).

**Dépendances** : Epic 1, Epic 3. Doit être prêt avant les Epics 12–14.

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E15-S1 | **En tant qu'** ingénieur plateforme, **je veux** déployer Temporal Server en HA (3 replicas, PostgreSQL dédié) sur le cluster prod **afin de** disposer d'un orchestrateur de sagas résilient. | L | P0 |
| E15-S2 | **En tant qu'** ingénieur plateforme, **je veux** configurer les namespaces Temporal par domaine (paiements, virements, crédits) avec des rétention policies adaptées **afin d'** isoler les workflows par bounded context. | S | P0 |
| E15-S3 | **En tant que** développeur, **je veux** créer les librairies SDK Temporal partagées (worker, activity, error handling, retry policies) **afin de** standardiser l'implémentation des sagas. | M | P0 |
| E15-S4 | **En tant qu'** ingénieur SRE, **je veux** configurer les métriques Temporal dans Prometheus et les dashboards Grafana (workflow latency, failure rate, queue depth) **afin de** monitorer la santé des sagas. | S | P0 |
| E15-S5 | **En tant qu'** ingénieur plateforme, **je veux** déployer Temporal UI avec accès restreint RBAC **afin de** permettre l'inspection des workflows en production (debugging, audit). | S | P1 |

**Critères d'acceptance globaux** :
- [ ] Temporal Server en HA, pods healthy, UI accessible
- [ ] Workflow de test exécuté avec succès (start → complete, start → fail → compensate)
- [ ] Métriques Temporal visibles dans Grafana
- [ ] Namespaces isolés par domaine

---

## Phase 4 : Consolidation (3 mois)

### Epic 16 — Service Comptes

**Description** : Extraire le service Comptes (ouverture, clôture, consultation, solde). Dernier service métier majeur à extraire. Source de vérité pour les soldes.

**Dépendances** : Epic 12–14 (les paiements/virements/crédits dépendent du service Comptes — extraction simultanée ou juste après)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E16-S1 | **En tant qu'** architecte, **je veux** concevoir l'architecture du service Comptes (ouverture, clôture, consultation solde, événements CompteCréé/SoldeModifié) **afin de** formaliser le bounded context. | M | P0 |
| E16-S2 | **En tant que** développeur, **je veux** créer le microservice Comptes (Spring Boot 3.x, base PostgreSQL dédiée) **afin de** disposer de la source de vérité des soldes. | L | P0 |
| E16-S3 | **En tant que** développeur, **je veux** implémenter les opérations de compte (ouverture, clôture, consultation, débit/crédit avec contrôle de solde) **afin de** reproduire les fonctionnalités existantes. | XL | P0 |
| E16-S4 | **En tant que** développeur, **je veux** implémenter l'API de consultation de solde en temps réel (gRPC pour les appels inter-services, REST pour les clients externes) **afin de** fournir une réponse sub-seconde. | M | P0 |
| E16-S5 | **En tant que** développeur, **je veux** migrer les données de comptes vers la base PostgreSQL dédiée et migrer les procédures stockées de calcul de solde en Java **afin de** compléter la séparation. | XL | P0 |
| E16-S6 | **En tant que** développeur, **je veux** implémenter l'ACL et le routage Strangler Fig pour les comptes **afin de** basculer le trafic. | L | P0 |
| E16-S7 | **En tant que** QA, **je veux** valider la parité des soldes (microservice vs monolithe) sur l'intégralité des comptes en production **afin de** garantir l'exactitude financière. | L | P0 |

**Critères d'acceptance globaux** :
- [ ] Service Comptes en prod, 100% du trafic basculé
- [ ] Soldes identiques au centime près entre le microservice et l'ancien monolithe
- [ ] Consultation de solde en temps réel < 200 ms (P99)
- [ ] Événements SoldeModifié publiés sur Kafka et consommés par Reporting

---

### Epic 17 — Service Authentification (migration Keycloak complète)

**Description** : Finaliser la migration de l'authentification du monolithe (sessions HTTP/JSESSIONID) vers Keycloak OAuth2/OIDC pour toutes les applications clientes (web, mobile, API partenaires DSP2).

**Dépendances** : Epic 4 (Keycloak déjà déployé), Epics 6–16 (tous les microservices utilisent déjà Keycloak)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E17-S1 | **En tant que** développeur, **je veux** migrer les clients web du monolithe (authentification session → OAuth2 Authorization Code + PKCE via Keycloak) **afin d'** éliminer les sessions HTTP stateful. | L | P0 |
| E17-S2 | **En tant que** développeur, **je veux** migrer les clients mobiles vers OAuth2/OIDC (Keycloak) avec support du refresh token et biométrie **afin de** sécuriser l'authentification mobile. | L | P0 |
| E17-S3 | **En tant que** développeur, **je veux** migrer les API partenaires DSP2/PSD2 vers OAuth2 Client Credentials + mTLS (Keycloak) **afin de** maintenir la conformité DSP2 avec le nouveau modèle d'authentification. | M | P0 |
| E17-S4 | **En tant qu'** ingénieur sécurité, **je veux** configurer l'authentification multi-facteur (MFA) dans Keycloak (OTP, push notification) **afin de** renforcer la sécurité conformément à PCI-DSS Req. 8.3. | M | P0 |
| E17-S5 | **En tant que** développeur, **je veux** supprimer le module d'authentification du monolithe (Spring Security sessions, tables de sessions) **afin de** réduire la surface d'attaque. | M | P1 |

**Critères d'acceptance globaux** :
- [ ] Toutes les applications clientes authentifiées via Keycloak (plus de sessions HTTP)
- [ ] API DSP2 fonctionnelles avec le nouveau modèle OAuth2 + mTLS
- [ ] MFA activé et fonctionnel pour les utilisateurs privilégiés
- [ ] Module d'authentification du monolithe supprimé

---

### Epic 18 — Décommissionnement du monolithe

**Description** : Décommissionner progressivement le monolithe une fois tous les services migrés. Valider que tous les flux sont portés par les microservices, supprimer les composants obsolètes, décommissionner l'infrastructure legacy.

**Dépendances** : Epics 6–17 (tous les services extraits et en production)

| ID | Story | Estimation | Priorité |
|----|-------|------------|----------|
| E18-S1 | **En tant qu'** architecte, **je veux** réaliser un inventaire exhaustif des fonctionnalités restantes du monolithe (endpoints, batch jobs, intégrations, procédures stockées non migrées) **afin d'** identifier les éléments résiduels à traiter. | M | P0 |
| E18-S2 | **En tant que** développeur, **je veux** migrer les batch jobs restants du monolithe (Spring Batch/Quartz) vers des CronJobs Kubernetes ou des workflows Temporal **afin d'** éliminer la dernière dépendance au monolithe. | L | P0 |
| E18-S3 | **En tant que** développeur, **je veux** supprimer les ACL et les connecteurs CDC Debezium devenus obsolètes **afin de** simplifier l'architecture. | M | P1 |
| E18-S4 | **En tant qu'** ingénieur plateforme, **je veux** supprimer le routage Kong vers le monolithe (plus aucun trafic routé) et le remplacer par un routage direct vers les microservices **afin de** finaliser le Strangler Fig. | S | P0 |
| E18-S5 | **En tant qu'** ingénieur sécurité, **je veux** basculer Istio en mode STRICT sur tous les namespaces prod (plus de PERMISSIVE) **afin d'** enforcer le mTLS global et le zero trust. | M | P0 |
| E18-S6 | **En tant qu'** ingénieur plateforme, **je veux** décommissionner les serveurs du monolithe (VMs, base Oracle, load balancers legacy) après une période d'observation de 1 mois **afin de** libérer les ressources et réduire les coûts. | M | P0 |
| E18-S7 | **En tant que** conformité, **je veux** réaliser un audit PCI-DSS post-migration avec le QSA sur l'architecture microservices complète **afin de** valider la conformité de la nouvelle architecture. | L | P0 |
| E18-S8 | **En tant qu'** architecte, **je veux** documenter l'architecture finale (diagrammes C4, ADR, runbooks, architecture de sécurité) **afin de** constituer la documentation de référence pour l'exploitation. | L | P1 |

**Critères d'acceptance globaux** :
- [ ] Monolithe éteint — plus aucune requête traitée par le monolithe
- [ ] Base Oracle décommissionnée (après archivage conforme des données)
- [ ] Istio STRICT sur tous les namespaces
- [ ] Audit PCI-DSS post-migration passé avec succès (ou plan de remédiation si findings)
- [ ] Documentation d'architecture complète et à jour
- [ ] Coûts d'infrastructure legacy éliminés

---

## Matrice des dépendances

```
Phase 0 (Fondations)         Phase 1 (Pilote)      Phase 2 (Non-critiques)     Phase 3 (Critiques)      Phase 4 (Consolidation)
                                                                                                          
E1 (K8s EKS) ─────────────► E6 (Notification) ──► E8 (KYC/AML) ──────────► E12 (Paiements CDE) ──► E16 (Comptes)
  │                            │                     │                         │                        │
E2 (CI/CD) ───────────────► E7 (ACL/Strangler) ─► E9 (Réf. Client) ──────► E13 (Virements CDE) ──► E17 (Auth Keycloak)
  │                                                  │                         │                        │
E3 (Observabilité) ────────────────────────────────► E10 (Reporting CQRS)  ► E14 (Crédits) ──────────► E18 (Décommissionnement)
  │                                                  │                         │
E4 (Sécurité) ────────────────────────────────────► E11 (Audit)            ► E15 (Temporal)
  │
E5 (Kafka/Strimzi) ──────────────────────────────────────────────────────────►
```

---

## Synthèse des estimations

| Phase | Durée | Epics | Stories | Effort dominant |
|-------|-------|-------|---------|-----------------|
| **Phase 0** — Fondations | 3 mois | 5 | 43 | Infrastructure, sécurité, CI/CD |
| **Phase 1** — Pilote Notification | 2 mois | 2 | 18 | Développement, intégration, validation chaîne |
| **Phase 2** — Services non-critiques | 4 mois | 4 | 23 | Développement, migration données, CDC |
| **Phase 3** — Services critiques | 6 mois | 4 | 30 | PCI-DSS, sagas Temporal, migration procédures Oracle |
| **Phase 4** — Consolidation | 3 mois | 3 | 18 | Migration auth, décommissionnement, audit |
| **Total** | **18 mois** | **18** | **132** | |

---

## Risques transverses

| Risque | Impact | Mitigation |
|--------|--------|------------|
| Migration des ~200 procédures stockées Oracle | Retard Phase 2-3 | Inventaire dès Phase 0, priorisation par criticité, tests de parité automatisés |
| Dual-write / incohérences pendant la cohabitation | Données corrompues | Réconciliation automatisée, monitoring CDC lag, alertes |
| Montée en compétences K8s/Istio/Kafka | Vélocité réduite | Formations ciblées Phase 0, pair programming, documentation |
| Validation QSA PCI-DSS sur K8s | Blocage Phase 3 | Engagement QSA dès Phase 0, validation architecture CDE en amont |
| Surcoût infrastructure cohabitation (~1,5x) | Dépassement budget | FinOps dès Phase 0, spot instances non-prod, monitoring coûts |
| Complexité Temporal (workflow-as-code) | Bugs sagas critiques | PoC Phase 1, formation, tests de compensation exhaustifs |

---

## Sources

- Options de solution : `analyses/options-solution.md`
- Options d'infrastructure : `analyses/options-infra.md`
- Options de sécurité : `analyses/options-securite.md`
