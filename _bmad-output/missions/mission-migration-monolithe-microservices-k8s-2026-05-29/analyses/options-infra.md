---
title: "Options d'infrastructure — Plateforme Kubernetes microservices bancaire"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-cloud-infra"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'Infrastructure — Migration Monolithe Bancaire → Microservices K8s

## Synthèse exécutive

Ce document évalue les choix d'infrastructure pour la plateforme Kubernetes cible. Il complète le document `options-solution.md` (architecture applicative) en traitant les couches plateforme, CI/CD, observabilité, registre de conteneurs, stratégie d'environnements et infrastructure Kafka.

**Rappel des contraintes cardinales** :
- HA multi-AZ, SLA 99,99% (≤52 min/an)
- PCI-DSS v4.0.1 (segmentation CDE, chiffrement, audit)
- DORA (risque tiers ICT Art. 28-44, résilience opérationnelle Art. 24-27, reporting incidents Art. 17-23)
- RGPD / data residency UE
- LPM/OIV potentiel → SecNumCloud à évaluer
- Zero downtime pendant la migration (Strangler Fig)
- Stack cible : Spring Boot 3.x / Java 21 / Kafka / Istio / Kong / Keycloak / Vault / Prometheus

**Convention de scoring** : chaque critère est noté de 1 (faible) à 5 (excellent). Le score pondéré est calculé sur la base des poids indiqués, reflétant les priorités du contexte bancaire réglementé.

---

## 1. Plateforme Kubernetes

### 1.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Amazon EKS** | Kubernetes managé AWS, multi-AZ natif, intégration IAM/KMS/CloudTrail |
| B | **Azure AKS** | Kubernetes managé Azure, intégration AAD/Key Vault, régions EU |
| C | **Google GKE** | Kubernetes managé GCP, Autopilot disponible, leader technique K8s |
| D | **OpenShift (on-prem / cloud hybride)** | Distribution Red Hat, opinionated, support entreprise, déployable on-prem ou cloud |
| E | **K8s vanilla (kubeadm/Kubespray, on-prem)** | Kubernetes upstream auto-géré sur bare metal ou VMs en datacenter privé |

### 1.2 Matrice de décision

| Critère (poids) | A — EKS | B — AKS | C — GKE | D — OpenShift | E — K8s vanilla |
|---|---|---|---|---|---|
| HA multi-AZ / résilience (25%) | 5 — 3 AZ natives, EKS control plane managé HA | 5 — 3 AZ, control plane managé | 5 — Regional clusters, control plane HA | 4 — HA possible mais configuration manuelle (on-prem) | 2 — HA à construire entièrement (etcd, LB, etc.) |
| Conformité PCI-DSS / DORA (25%) | 4 — PCI-DSS Level 1, SOC 2, mais DORA Art.28 : AWS = CTPP potentiel | 4 — Idem Azure, certifications équivalentes | 3 — Moins de références PCI bancaires en Europe | 5 — On-prem = pas de risque tiers ICT cloud, SecNumCloud compatible | 4 — On-prem, pas de tiers, mais certification à prouver soi-même |
| Coût opérationnel / charge SRE (20%) | 4 — Control plane gratuit (workers payants), managed add-ons | 5 — Control plane gratuit, forte intégration PaaS | 4 — Autopilot réduit l'ops, mais coûts GKE Standard | 3 — Licences Red Hat significatives (~$50-100k/an pour un cluster prod) | 1 — Charge SRE maximale, tout est à gérer |
| Écosystème / intégrations (15%) | 5 — ECR, IAM, KMS, CloudTrail, MSK, très mature | 4 — ACR, AAD, Key Vault, Event Hubs | 4 — GCR, Workload Identity, Cloud KMS | 4 — OperatorHub riche, intégration CI/CD native | 2 — Tout à intégrer manuellement |
| Souveraineté / data residency (10%) | 3 — Régions eu-west-1/3, mais entité US (Cloud Act) | 3 — Régions EU, mais entité US | 2 — Moins de régions EU, entité US | 5 — On-prem = souveraineté totale | 5 — On-prem = souveraineté totale |
| Compétences marché / recrutement (5%) | 5 — AWS dominant en France | 4 — En croissance | 3 — Moins répandu secteur bancaire FR | 4 — Connu dans les grands comptes FR | 2 — Expertise K8s bas niveau rare |
| **Score pondéré** | **4,30** | **4,25** | **3,70** | **4,10** | **2,55** |

### 1.3 Recommandation

**→ Option A — Amazon EKS**, avec évaluation parallèle de **D — OpenShift** si contrainte OIV/SecNumCloud confirmée.

**Justification** :
- EKS offre le meilleur équilibre HA managée / écosystème / compétences marché.
- Multi-AZ natif avec control plane distribué sur 3 AZ, compatible SLA 99,99%.
- Intégration IAM ↔ RBAC K8s (IRSA) pour le zero trust, KMS pour le chiffrement at-rest (PCI-DSS Req. 3).
- AWS est le cloud dominant en France pour le secteur bancaire (BNP, SG, CA utilisent AWS).

**Si OIV/SecNumCloud** : OpenShift sur 3DS Outscale (qualifié SecNumCloud) ou OVHcloud Managed Kubernetes est le fallback.

**Action DORA obligatoire** : audit contractuel AWS immédiat (Art. 28-30), clauses d'auditabilité, plan de sortie (exit strategy vers OpenShift on-prem), inscription au Register of Information.

**Risques résiduels** :
- AWS = CTPP potentiel au sens DORA → surveiller les décisions ESAs.
- Cloud Act US → évaluer le risque avec le DPO et la Conformité.
- Vendor lock-in sur les services managés AWS → abstraction via Terraform/Crossplane.

---

## 2. CI/CD

### 2.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **GitLab CI + ArgoCD** | GitLab CI pour le build/test/scan, ArgoCD pour le déploiement GitOps sur K8s |
| B | **Jenkins + FluxCD** | Jenkins pour le build, FluxCD pour la réconciliation GitOps |
| C | **GitHub Actions + ArgoCD** | GitHub Actions pour le build/test, ArgoCD pour le déploiement |

### 2.2 Matrice de décision

| Critère (poids) | A — GitLab CI + ArgoCD | B — Jenkins + FluxCD | C — GitHub Actions + ArgoCD |
|---|---|---|---|
| GitOps natif / déploiement K8s (25%) | 5 — ArgoCD = référence GitOps, UI riche, multi-cluster, App of Apps | 4 — FluxCD solide mais UI limitée (Weave GitOps) | 5 — ArgoCD identique |
| Sécurité / conformité pipeline (25%) | 5 — GitLab self-hosted possible, SAST/DAST/Secret Detection intégrés, runners privés | 3 — Jenkins = surface d'attaque large, plugins à sécuriser, maintenance lourde | 3 — GitHub.com = SaaS US (DORA tiers ICT), GHES on-prem coûteux |
| Productivité développeur (20%) | 5 — Pipeline-as-code YAML, merge requests, revue de code, CI intégrée | 2 — Jenkinsfile verbeux, UX datée, configuration fragile | 5 — Actions YAML élégant, marketplace riche |
| Maintenabilité / ops (15%) | 4 — GitLab Omnibus ou Helm chart, maintenance modérée | 1 — Jenkins = dette technique connue, plugins incompatibles, upgrades risqués | 4 — SaaS (zéro ops build), ArgoCD à gérer |
| Coût (10%) | 3 — Licence GitLab Premium/Ultimate ~$29-99/user/mois (self-hosted inclus) | 4 — Jenkins gratuit, FluxCD gratuit, mais coût SRE élevé | 3 — GitHub Enterprise ~$21/user/mois + compute Actions |
| Intégration registre / scan (5%) | 5 — GitLab Container Registry + Trivy/Grype intégrés | 3 — À intégrer manuellement | 4 — GHCR + Actions de scan disponibles |
| **Score pondéré** | **4,55** | **2,65** | **4,05** |

### 2.3 Recommandation

**→ Option A — GitLab CI (self-hosted) + ArgoCD**

**Justification** :
- **GitLab self-hosted** élimine le risque DORA tiers ICT sur le pipeline CI/CD (vs GitHub SaaS).
- Pipeline intégrée : code → build → SAST/DAST → scan image (Trivy) → push Harbor → ArgoCD sync.
- ArgoCD en mode **App of Apps** pour gérer les 9 microservices + infra (Istio, Kong, Kafka) de manière déclarative.
- GitLab offre la meilleure intégration pour la **supply chain sécurisée** : signing d'images (Cosign), SBOM, attestations de provenance (SLSA Level 3).

**Architecture CI/CD cible** :

```
Developer → GitLab MR → GitLab CI Pipeline:
  ├── Build (Maven/Gradle, Java 21)
  ├── Unit Tests + Coverage
  ├── SAST (Semgrep/GitLab SAST)
  ├── Build Image Docker (distroless)
  ├── Scan Image (Trivy)
  ├── Sign Image (Cosign)
  ├── Push → Harbor
  └── Update Helm values (version tag) → Git commit

ArgoCD (pull-based GitOps):
  ├── Detect Git change
  ├── Diff → Apply to K8s cluster
  ├── Health check + Rollback auto
  └── Sync status → Grafana dashboard
```

**Risques résiduels** : GitLab self-hosted = infrastructure à maintenir (PostgreSQL, Redis, Gitaly, runners). Prévoir 2-3 VMs dédiées + runners Kubernetes.

---

## 3. Observabilité

### 3.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Prometheus + Grafana + Loki + Tempo** | Stack open-source complète : métriques (Prometheus), logs (Loki), traces (Tempo), dashboards (Grafana) |
| B | **Datadog** | SaaS tout-en-un : métriques, logs, APM, traces, synthetics, SIEM |
| C | **ELK (Elasticsearch + Logstash + Kibana) + Jaeger** | ELK pour les logs, Jaeger pour le tracing distribué, Prometheus pour les métriques |

### 3.2 Matrice de décision

| Critère (poids) | A — Prometheus+Grafana+Loki+Tempo | B — Datadog | C — ELK + Jaeger |
|---|---|---|---|
| Couverture observabilité (20%) | 4 — Métriques+logs+traces, corrélation via Grafana, OpenTelemetry natif | 5 — Couverture la plus complète (APM, RUM, Synthetics, SIEM, profiling) | 4 — Logs puissants (Elasticsearch), traces (Jaeger), métriques à ajouter |
| Conformité / souveraineté (25%) | 5 — Self-hosted, données on-cluster, rétention maîtrisée, pas de tiers ICT | 1 — SaaS US, données exfiltrées vers Datadog (DORA Art.28, RGPD, PCI-DSS Req.10) | 4 — Self-hosted possible (Elastic self-managed), données internes |
| Coût (20%) | 5 — Open source, coût = infra + SRE | 1 — $23-34/host/mois + $0.10/GB logs ingérés. Pour 50 nodes + rétention PCI : >$100k/an | 3 — Open source mais Elasticsearch gourmand en ressources (3-5 nodes dédié) |
| Intégration K8s / Istio (15%) | 5 — Prometheus = standard K8s, Istio exporte nativement vers Prometheus, Grafana dashboards Istio pré-built | 4 — Agent Datadog K8s mature, intégration Istio via APM | 3 — Intégration possible mais plus de configuration |
| Maintenabilité (15%) | 3 — Stack à opérer (Prometheus HA, Loki, Tempo, Grafana). Thanos/Mimir pour la rétention longue | 5 — Zéro ops, tout est managé | 2 — ELK = stack lourde à opérer (JVM, index management, cluster Elasticsearch) |
| Alerting (5%) | 4 — Alertmanager + Grafana alerting | 5 — Alerting natif, on-call, PagerDuty intégré | 3 — ElastAlert ou Grafana en surcouche |
| **Score pondéré** | **4,30** | **2,90** | **3,15** |

### 3.3 Recommandation

**→ Option A — Prometheus + Grafana + Loki + Tempo (stack LGTM)**

**Justification** :
- **Souveraineté des données d'observabilité** : dans un contexte PCI-DSS/DORA, exfiltrer les logs et traces vers un SaaS US (Datadog) est un risque réglementaire majeur. Les logs contiennent potentiellement des données sensibles (PCI-DSS Req. 10).
- Prometheus est le **standard de facto** pour les métriques Kubernetes. Istio, Kong, Spring Boot (Micrometer) exportent nativement vers Prometheus.
- **OpenTelemetry** (OTel) comme couche d'instrumentation unifiée : les applications Spring Boot exportent métriques + traces + logs via le SDK OTel vers le Collector, qui distribue vers Prometheus/Loki/Tempo.
- Coût : open-source, uniquement le coût de l'infrastructure de stockage.

**Architecture observabilité** :

```
Spring Boot (Micrometer + OTel SDK)
       │
       ▼
OTel Collector (DaemonSet)
  ├── Métriques → Prometheus (+ Thanos pour HA et rétention longue PCI 1 an)
  ├── Logs      → Loki (stockage S3/MinIO)
  └── Traces    → Tempo (stockage S3/MinIO)
       │
       ▼
Grafana (dashboards unifiés, alerting)
  ├── Dashboards Istio, Kong, K8s, Spring Boot
  ├── Alertmanager → PagerDuty / OpsGenie
  └── Explore : corrélation logs ↔ traces ↔ métriques
```

**Rétention PCI-DSS** : Req. 10.7 — rétention des logs d'audit ≥ 12 mois, dont 3 mois immédiatement disponibles. Configurer Thanos/Mimir (métriques) et Loki (logs) avec backend objet S3 pour la rétention longue durée.

**Risques résiduels** : charge opérationnelle de la stack (Prometheus HA via Thanos, Loki cluster mode). Prévoir 1-2 SRE dédiés à l'observabilité. Alternative : Grafana Cloud (SaaS avec options EU data residency) comme compromis ops/souveraineté.

---

## 4. Registre de conteneurs

### 4.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Harbor (self-hosted)** | Registre OCI open source (CNCF Graduated), scan Trivy intégré, signing, replication, RBAC |
| B | **Amazon ECR** | Registre managé AWS, intégration IAM, scan basique |
| C | **JFrog Artifactory** | Registre universel (Docker, Maven, npm), gestion d'artefacts complète |

### 4.2 Matrice de décision

| Critère (poids) | A — Harbor | B — ECR | C — Artifactory |
|---|---|---|---|
| Sécurité / scan d'images (30%) | 5 — Trivy intégré, Cosign/Notary v2 pour le signing, policies d'admission (images non scannées bloquées) | 3 — Scan basique (Inspector), signing via Signer | 4 — Xray pour le scan, mais licence payante |
| Souveraineté / conformité (25%) | 5 — Self-hosted, données internes, pas de tiers ICT | 3 — AWS = tiers ICT, images stockées chez AWS | 3 — Self-hosted possible mais licence coûteuse |
| Intégration CI/CD (20%) | 4 — API standard OCI, intégration GitLab CI / ArgoCD | 5 — Intégration native EKS, IAM pour le pull | 4 — Intégration universelle (Maven + Docker dans un seul outil) |
| Coût (15%) | 4 — Open source, coût = VM + stockage (~$200-500/mois) | 4 — $0.10/GB/mois, économique pour des volumes modérés | 2 — Licence Enterprise $30k-80k/an |
| Fonctionnalités additionnelles (10%) | 4 — Replication cross-registry (DR), garbage collection, quotas projet | 3 — Lifecycle policies basiques | 5 — Registre universel (Maven, npm, Docker), gestion de dépendances complète |
| **Score pondéré** | **4,55** | **3,55** | **3,40** |

### 4.3 Recommandation

**→ Option A — Harbor (self-hosted)**

**Justification** :
- **Supply chain sécurisée** : Harbor + Trivy + Cosign offre le pipeline de sécurité d'images le plus complet :
  - Scan de vulnérabilités automatique à chaque push
  - Signing d'images (Cosign) — les images non signées sont rejetées par l'admission controller (OPA/Kyverno)
  - Policies : bloquer le déploiement d'images avec des CVE critiques/hautes
- **Souveraineté** : les images Docker contiennent le code applicatif bancaire. Les stocker en self-hosted élimine le risque tiers ICT.
- **Replication** : Harbor peut répliquer les images vers un registre secondaire pour le DR.
- Coût : projet CNCF Graduated, gratuit, déployable via Helm chart sur le cluster K8s.

**Risques résiduels** : Harbor nécessite PostgreSQL + Redis + stockage objet (S3/MinIO). Prévoir la haute disponibilité (2 replicas minimum, stockage partagé).

---

## 5. Stratégie d'environnements

### 5.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Multi-cluster** | 1 cluster par environnement : prod, preprod, staging, dev |
| B | **Cluster unique multi-namespace** | 1 seul cluster, isolation par namespaces et network policies |
| C | **Hybride** | Cluster dédié prod + cluster partagé non-prod (preprod/staging/dev par namespaces) |

### 5.2 Matrice de décision

| Critère (poids) | A — Multi-cluster | B — Cluster unique | C — Hybride |
|---|---|---|---|
| Isolation sécurité / PCI-DSS (30%) | 5 — Isolation totale, blast radius limité, CDE prod isolé | 1 — Risque d'évasion namespace, non recommandé PCI-DSS pour le CDE | 4 — Prod isolé (CDE), non-prod partagé acceptable |
| Coût (25%) | 1 — 4 clusters = coût infra x4, charge SRE x4 | 5 — 1 cluster, coûts minimaux | 4 — 2 clusters, bon compromis |
| Réalisme opérationnel (20%) | 3 — Gestion multi-cluster (ArgoCD multi-cluster, networking) | 4 — Simple à opérer | 4 — ArgoCD gère nativement 2+ clusters |
| Parité dev/prod (15%) | 5 — Environnements identiques (même infra) | 3 — Même cluster mais configs différentes, resource contention | 4 — Prod identique, non-prod suffisamment fidèle |
| Conformité DORA (tests résilience) (10%) | 5 — Chaos engineering possible sans risquer la prod | 2 — Chaos testing sur un cluster partagé = dangereux | 4 — Chaos testing sur le cluster non-prod |
| **Score pondéré** | **3,40** | **3,05** | **4,00** |

### 5.3 Recommandation

**→ Option C — Hybride (2 clusters)**

**Architecture** :

```
CLUSTER PROD (EKS, 3 AZ, hardened)
├── ns: paiements-prod         ← CDE PCI-DSS
├── ns: virements-prod         ← CDE PCI-DSS
├── ns: comptes-prod
├── ns: credits-prod
├── ns: kyc-prod
├── ns: reporting-prod
├── ns: notification-prod
├── ns: audit-prod
├── ns: auth-prod
├── ns: istio-system
├── ns: kong
├── ns: vault
├── ns: monitoring (Prometheus/Grafana/Loki)
├── ns: kafka-prod
└── ns: argocd

CLUSTER NON-PROD (EKS, 2 AZ, cost-optimized)
├── ns: *-preprod              ← Tests d'intégration, validation métier
├── ns: *-staging              ← Performance, chaos testing
├── ns: *-dev                  ← Développement, feature branches
├── ns: istio-system
├── ns: kafka-nonprod
└── ns: argocd
```

**Stratégie d'isolation** :
- **Network Policies** : deny-all par défaut, whitelist explicite entre namespaces autorisés.
- **RBAC** : ServiceAccounts par namespace, pas de cluster-admin pour les développeurs.
- **Resource Quotas** : CPU/mémoire/pods par namespace pour éviter la contention sur le cluster non-prod.
- **OPA/Kyverno** : policies d'admission (pas de privileged containers, pas de host network, images signées uniquement).

**CDE PCI-DSS** : les namespaces `paiements-prod` et `virements-prod` (traitant des données carte) sont le CDE. Network Policies strictes : seuls les namespaces autorisés communiquent avec le CDE. mTLS Istio obligatoire. Logs PCI séparés avec rétention 12 mois.

**Risques résiduels** : le cluster non-prod partagé nécessite des resource quotas stricts pour éviter qu'un environnement dev ne dégrade les tests preprod. Limiter les droits dev au namespace dédié.

---

## 6. Infrastructure Kafka

### 6.1 Options

| # | Option | Description |
|---|--------|-------------|
| A | **Confluent Platform (self-managed)** | Distribution Kafka avec Schema Registry, ksqlDB, Confluent Control Center, connecteurs certifiés |
| B | **Strimzi (K8s Operator)** | Opérateur Kubernetes pour Kafka, déploiement déclaratif, intégration native K8s |
| C | **Amazon MSK** | Kafka managé AWS, provisioned ou serverless |

### 6.2 Matrice de décision

| Critère (poids) | A — Confluent Platform | B — Strimzi | C — Amazon MSK |
|---|---|---|---|
| Intégration Kubernetes (20%) | 3 — Confluent for Kubernetes (CFK) existe mais opérateur moins mature que Strimzi | 5 — Natif K8s, CRDs, rolling upgrades déclaratifs, topic/user CRDs | 1 — Externe au cluster K8s, networking cross-VPC, pas de CRDs |
| Fonctionnalités (20%) | 5 — Schema Registry, ksqlDB, Control Center, Replicator, connecteurs certifiés, Tiered Storage | 3 — Kafka vanilla, Schema Registry à ajouter (Apicurio ou Confluent OSS), pas de ksqlDB | 3 — Kafka managé basique, Schema Registry via Glue (limité) |
| Coût (20%) | 1 — Licence Confluent Platform : $100k-300k/an selon le volume. Control Center payant | 5 — Open source, coût = infra K8s uniquement | 3 — ~$0.10/GB + coût brokers, significatif à fort volume |
| Conformité / souveraineté (20%) | 4 — Self-hosted, données internes. Support Enterprise pour les audits | 5 — Self-hosted dans le cluster K8s, souveraineté totale | 2 — AWS = tiers ICT (DORA), données chez AWS |
| Maintenabilité / ops (15%) | 4 — Support Confluent Enterprise, upgrades guidés | 3 — Opérateur facilite les ops mais expertise Kafka nécessaire | 5 — Zéro ops (managed) |
| HA / résilience (5%) | 5 — Replication multi-DC native (Replicator), Tiered Storage | 4 — Replication standard Kafka, MirrorMaker 2 pour multi-DC | 4 — Multi-AZ natif AWS |
| **Score pondéré** | **3,30** | **4,15** | **2,75** |

### 6.3 Recommandation

**→ Option B — Strimzi (K8s Operator)**, enrichi avec Schema Registry Confluent OSS (ou Apicurio)

**Justification** :
- **Kubernetes-native** : Kafka déployé et géré comme n'importe quelle workload K8s. Les topics, utilisateurs et connecteurs sont des CRDs K8s, gérés en GitOps via ArgoCD.
- **Souveraineté** : Kafka dans le cluster K8s, pas de tiers ICT supplémentaire (vs MSK).
- **Coût** : open source, pas de licence. Le coût de licence Confluent Platform ($100-300k/an) n'est pas justifié pour 9 microservices.
- **Rolling upgrades** : Strimzi gère les upgrades Kafka sans downtime (rolling restart des brokers avec PodDisruptionBudgets).

**Architecture Kafka cible** :

```
Strimzi Operator (ns: kafka-system)
  │
  ├── Kafka Cluster (ns: kafka-prod)
  │   ├── 3 brokers (min), 3 AZ, replication.factor=3, min.insync.replicas=2
  │   ├── 3 ZooKeeper (ou KRaft mode si Kafka 3.7+)
  │   ├── Persistent Volumes (gp3, encrypted, 500GB/broker)
  │   └── JMX → Prometheus (métriques Kafka)
  │
  ├── Schema Registry (Apicurio ou Confluent OSS)
  │   └── Schemas Avro/Protobuf pour les événements métier
  │
  ├── Kafka Connect (Strimzi KafkaConnect CRD)
  │   ├── Debezium PostgreSQL Connector (CDC monolithe → Kafka)
  │   └── S3 Sink Connector (archivage long terme des événements)
  │
  └── Kafka UI (Redpanda Console ou Conduktor, lecture seule en prod)
```

**Dimensionnement prod** :
- 3 brokers minimum (1 par AZ), 4 CPU / 16 GB RAM / 500 GB SSD chacun
- Replication factor = 3, min.insync.replicas = 2, acks = all
- Topics métier : `paiements.*`, `virements.*`, `comptes.*`, `kyc.*`, `audit.*`
- Rétention : 7 jours par défaut, 90 jours pour les topics d'audit (PCI-DSS), archivage S3 via Kafka Connect pour rétention longue

**Risques résiduels** :
- Strimzi nécessite une expertise Kafka opérationnelle (tuning, monitoring, partition rebalancing). Prévoir une formation Kafka pour l'équipe SRE.
- Schema Registry : Apicurio est moins mature que le Schema Registry Confluent. Tester la compatibilité avec les serializers Spring Kafka.
- KRaft (mode sans ZooKeeper) est GA depuis Kafka 3.7 mais Strimzi le supporte en stable depuis Strimzi 0.40+. Évaluer la maturité avant adoption.

---

## 7. Synthèse des recommandations

| # | Domaine | Recommandation | Score | Justification clé |
|---|---------|----------------|-------|-------------------|
| 1 | Plateforme K8s | **Amazon EKS** (fallback OpenShift si OIV) | 4,30 | HA managée, écosystème AWS, compétences marché FR |
| 2 | CI/CD | **GitLab CI (self-hosted) + ArgoCD** | 4,55 | Souveraineté pipeline, supply chain sécurisée, GitOps |
| 3 | Observabilité | **Prometheus + Grafana + Loki + Tempo** (stack LGTM) | 4,30 | Souveraineté logs PCI, standard K8s, OpenTelemetry |
| 4 | Registre conteneurs | **Harbor (self-hosted)** | 4,55 | Scan Trivy intégré, signing Cosign, souveraineté |
| 5 | Environnements | **Hybride 2 clusters** (prod dédié + non-prod partagé) | 4,00 | Isolation CDE PCI-DSS, coût maîtrisé |
| 6 | Kafka | **Strimzi (K8s Operator)** + Schema Registry OSS | 4,15 | Kubernetes-native, GitOps, souveraineté, coût |

---

## 8. Vue d'ensemble infrastructure

```
                    ┌─────────────────────────────────────────┐
                    │              DÉVELOPPEURS                │
                    └──────────────────┬──────────────────────┘
                                       │ git push
                    ┌──────────────────▼──────────────────────┐
                    │      GITLAB CI (self-hosted)             │
                    │  Build → Test → SAST → Scan → Sign       │
                    └──────────────────┬──────────────────────┘
                                       │ push image signée
                    ┌──────────────────▼──────────────────────┐
                    │      HARBOR (registre conteneurs)        │
                    │  Trivy scan │ Cosign verify │ RBAC        │
                    └──────────────────┬──────────────────────┘
                                       │ update helm values
                    ┌──────────────────▼──────────────────────┐
                    │            ARGOCD (GitOps)               │
                    │  App of Apps │ Multi-cluster sync         │
                    └───────┬──────────────────┬──────────────┘
                            │                  │
              ┌─────────────▼──────┐  ┌────────▼──────────────┐
              │   CLUSTER PROD     │  │  CLUSTER NON-PROD     │
              │   (EKS, 3 AZ)     │  │  (EKS, 2 AZ)          │
              │                    │  │                        │
              │  Kong (edge GW)    │  │  preprod / staging /   │
              │  Istio (mesh)      │  │  dev namespaces        │
              │  Keycloak (IAM)    │  │                        │
              │  Vault (secrets)   │  │  Kafka (Strimzi)       │
              │  Kafka (Strimzi)   │  │  Prometheus/Grafana    │
              │  Prometheus/Loki   │  │                        │
              │  Grafana/Tempo     │  └────────────────────────┘
              │  9 microservices   │
              └────────────────────┘
```

---

## 9. Estimation de coût infrastructure (ordre de grandeur)

| Composant | Estimation mensuelle | Notes |
|---|---|---|
| EKS Cluster prod (3 AZ, ~15 nodes m6i.xlarge) | $8 000 - $12 000 | Workers + EBS + networking |
| EKS Cluster non-prod (2 AZ, ~8 nodes, spot instances) | $2 500 - $4 000 | Spot pour dev, on-demand pour preprod |
| Kafka prod (3 brokers, Strimzi, EBS gp3) | Inclus dans les workers | ~12 CPU, 48 GB RAM sur le cluster prod |
| Harbor (2 replicas, S3 storage) | $300 - $500 | Stockage images ~500 GB |
| GitLab CI (self-hosted, 3 VMs + runners K8s) | $1 000 - $2 000 | Ou EC2 instances dédiées |
| Observabilité (Thanos, Loki, Tempo, S3 backend) | $1 000 - $2 000 | Stockage métriques/logs rétention 12 mois |
| Networking (ALB, NAT Gateway, data transfer) | $1 500 - $3 000 | NAT Gateway coûteux si trafic sortant élevé |
| **Total estimé** | **$14 000 - $24 000/mois** | **~$170k - $290k/an** |

*Note : estimation indicative hors licences (GitLab Premium, support Red Hat si OpenShift), coûts humains SRE (2-3 ETP), et coûts de cohabitation avec le monolithe pendant la migration.*

---

## 10. Prochaines étapes

1. **Confirmer le statut OIV/SIIV** avec la Conformité → détermine si SecNumCloud est obligatoire (OpenShift fallback)
2. **Audit contractuel AWS** pour conformité DORA Art. 28-30
3. **PoC EKS** : déployer un cluster prod-like (3 AZ, Istio, Kong, Strimzi, Harbor, ArgoCD) avec le premier microservice (Notification)
4. **Valider la stack observabilité** (Prometheus + Loki + Tempo) avec les exigences de rétention PCI-DSS Req. 10.7
5. **Rédiger les ADR** pour chaque choix d'infrastructure
6. **Chiffrage fin** avec l'équipe FinOps / procurement

---

## Annexe : Critères de pondération

Les poids reflètent les priorités du contexte bancaire réglementé :

| Priorité | Justification |
|---|---|
| Conformité / souveraineté (PCI-DSS, DORA, RGPD) | Non négociable. Détermine l'éligibilité de l'option |
| HA / résilience multi-AZ | SLA 99,99%, zero downtime, exigence DORA Art. 24-27 |
| Sécurité (supply chain, scan, signing) | PCI-DSS Req. 6, surface d'attaque conteneurs |
| Coût / maintenabilité | Contrainte réelle mais secondaire face à la conformité |
| Compétences / recrutement | Facteur d'exécution, pas de blocage projet |
