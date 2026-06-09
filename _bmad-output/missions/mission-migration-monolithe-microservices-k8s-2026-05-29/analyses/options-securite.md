---
title: "Options d'architecture sécurité"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-security-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'Architecture Sécurité — Migration Microservices K8s Bancaire

## Synthèse exécutive

Ce document présente les choix d'architecture sécurité pour la migration du monolithe Java Spring Boot vers une architecture microservices sur Kubernetes, dans un contexte bancaire soumis à PCI-DSS v4, DORA et RGPD. Chaque choix est évalué via une matrice pondérée avec recommandation argumentée.

**Principes directeurs** : Zero Trust, Defense in Depth, Least Privilege, Security by Design.

---

## Pondération des critères

Les poids reflètent les priorités du contexte bancaire réglementé :

| Critère | Poids | Justification |
|---------|-------|---------------|
| Conformité réglementaire (PCI-DSS, DORA, RGPD) | 25% | Non négociable en banque |
| Niveau de sécurité intrinsèque | 20% | Zero trust, surface d'attaque |
| Maturité et support | 15% | Production bancaire exige stabilité |
| Complexité opérationnelle | 15% | Gap de compétences identifié (cf. analyse existant) |
| Intégration écosystème K8s/Spring | 15% | Compatibilité stack cible |
| Coût (licences + run) | 10% | Contrainte budgétaire secondaire vs sécurité |

**Notation** : 1 (faible) à 5 (excellent). Score = Σ(note × poids).

---

## 1. Authentification et Autorisation

### Contexte

Le monolithe actuel utilise Spring Security avec sessions HTTP (JSESSIONID, sticky sessions). La migration vers des microservices stateless impose un modèle d'authentification distribué. Les API DSP2/PSD2 existantes nécessitent une continuité de service.

### Option A — OAuth2/OIDC avec Keycloak

- Serveur d'identité Keycloak déployé sur K8s (HA, PostgreSQL dédié)
- Flux OAuth2 Authorization Code + PKCE pour les clients web/mobile
- JWT access tokens signés RS256, validés localement par chaque microservice
- RBAC + fine-grained authorization via Keycloak Authorization Services
- Fédération avec l'annuaire LDAP/AD existant

### Option B — mTLS inter-services + JWT portail

- mTLS pour l'authentification service-to-service (via service mesh)
- JWT émis par un Identity Provider custom (Spring Authorization Server)
- Certificats X.509 gérés par cert-manager + Vault PKI
- Identité du service = certificat, identité utilisateur = JWT

### Option C — SAML legacy + bridge OAuth2

- Conservation du SAML existant pour les flux back-office
- Bridge SAML→OAuth2 via Keycloak (broker SAML)
- Migration progressive des flux vers OIDC
- Coût de maintenance double pendant la transition

### Matrice d'évaluation

| Critère (poids) | Option A — Keycloak | Option B — mTLS+JWT | Option C — SAML bridge |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 5 | 4 | 3 |
| Sécurité (20%) | 4 | 5 | 3 |
| Maturité (15%) | 5 | 4 | 4 |
| Complexité ops (15%) | 4 | 3 | 2 |
| Intégration (15%) | 5 | 4 | 3 |
| Coût (10%) | 5 | 4 | 3 |
| **Score pondéré** | **4,60** | **4,05** | **2,95** |

### Recommandation : Option A — Keycloak OAuth2/OIDC

**Justification** : Keycloak est le standard de facto open source pour l'IAM en environnement bancaire Java/K8s. Il offre la conformité PCI-DSS (Req. 7/8 — contrôle d'accès, authentification forte), la fédération LDAP native, le support OIDC/SAML (migration progressive du legacy), et une intégration transparente avec Spring Security OAuth2. Le mTLS inter-services (Option B) sera implémenté en complément via le service mesh (cf. choix §2), rendant les options A et B complémentaires.

**Point d'attention DORA** : Keycloak étant un composant critique (SPOF d'authentification), il doit être déployé en HA multi-AZ avec PCA/PRA documenté (DORA Art. 11-12).

---

## 2. Service Mesh — Sécurité Inter-services

### Contexte

La stack cible mentionne Istio ou Linkerd. Le choix impacte directement la sécurité inter-services (mTLS, authorization policies), l'observabilité et la conformité PCI-DSS Req. 1/4 (segmentation réseau, chiffrement en transit).

### Option A — Istio

- mTLS automatique entre tous les pods (STRICT mode)
- Authorization Policies L7 (contrôle par path, méthode, header, JWT claims)
- Envoy sidecar proxy : WAF-like capabilities, rate limiting
- Intégration native avec Keycloak (JWT validation au mesh level)
- Telemetry intégrée (métriques, traces, access logs)
- Ambient mesh (ztunnel, sans sidecar) disponible pour réduire l'overhead

### Option B — Linkerd

- mTLS automatique (protocol buffers identités, plus léger qu'Envoy)
- Authorization policies basiques (Server/ServerAuthorization)
- Empreinte mémoire et CPU inférieure à Istio (~50%)
- Moins de fonctionnalités de sécurité L7 (pas de WAF, rate limiting limité)
- Projet CNCF graduated

### Option C — Sans service mesh (Spring Security)

- mTLS configuré manuellement par microservice (Spring Boot TLS)
- Spring Security pour l'autorisation service-to-service
- Pas de sidecar proxy, pas d'overhead réseau
- Gestion manuelle des certificats (ou cert-manager)
- Observabilité réseau absente (dépend d'OpenTelemetry applicatif uniquement)

### Matrice d'évaluation

| Critère (poids) | Option A — Istio | Option B — Linkerd | Option C — Spring Sec |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 5 | 4 | 2 |
| Sécurité (20%) | 5 | 4 | 3 |
| Maturité (15%) | 5 | 4 | 5 |
| Complexité ops (15%) | 2 | 4 | 5 |
| Intégration (15%) | 5 | 4 | 4 |
| Coût (10%) | 3 | 4 | 5 |
| **Score pondéré** | **4,20** | **4,00** | **3,55** |

### Recommandation : Option A — Istio (mode ambient si possible)

**Justification** : Dans un contexte PCI-DSS, le mTLS strict et les Authorization Policies L7 d'Istio sont quasi indispensables pour démontrer la segmentation du CDE et le chiffrement en transit (Req. 1, 4). Les authorization policies permettent un contrôle granulaire (quel service peut appeler quel endpoint) aligné avec le principe de least privilege. Le mode ambient (sans sidecar) réduit la complexité opérationnelle identifiée comme risque.

**Mitigation complexité** : Formation ciblée des SRE (3-4 semaines). Adoption progressive — activer le mesh d'abord en mode PERMISSIVE, puis basculer en STRICT namespace par namespace.

---

## 3. Gestion des Secrets

### Contexte

L'existant utilise des fichiers `.properties` avec secrets en clair. La migration impose une gestion centralisée, auditée et rotative des secrets (PCI-DSS Req. 3, 8 ; DORA Art. 9).

### Option A — HashiCorp Vault

- Vault déployé en HA sur K8s (Raft storage ou Consul)
- Dynamic secrets : credentials DB éphémères (TTL), rotation automatique
- PKI engine pour les certificats mTLS
- Intégration K8s : Vault Agent Injector ou CSI driver
- Audit log intégré (chaque accès est tracé)
- Transit engine pour le chiffrement applicatif (données PCI)
- Politique d'accès fine-grained par namespace/service account

### Option B — K8s Secrets + Sealed Secrets (Bitnami)

- Secrets Kubernetes natifs (base64, chiffrés at-rest via KMS provider)
- Sealed Secrets : chiffrement asymétrique des secrets pour stockage en Git (GitOps)
- External Secrets Operator pour synchroniser depuis un KMS cloud
- Rotation manuelle (ou via pipeline CI/CD)
- Pas d'audit trail natif sur l'accès aux secrets

### Option C — KMS Cloud (AWS KMS / Azure Key Vault)

- Gestion des clés par le cloud provider
- Intégration via External Secrets Operator ou CSI driver
- Audit trail CloudTrail/Azure Monitor
- Dépendance au cloud provider (risque tiers DORA)
- Chiffrement envelope pour les données sensibles

### Matrice d'évaluation

| Critère (poids) | Option A — Vault | Option B — Sealed Secrets | Option C — Cloud KMS |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 5 | 3 | 4 |
| Sécurité (20%) | 5 | 3 | 4 |
| Maturité (15%) | 5 | 4 | 5 |
| Complexité ops (15%) | 3 | 4 | 4 |
| Intégration (15%) | 5 | 4 | 3 |
| Coût (10%) | 3 | 5 | 3 |
| **Score pondéré** | **4,45** | **3,55** | **3,85** |

### Recommandation : Option A — HashiCorp Vault

**Justification** : Vault est le seul à offrir les dynamic secrets (credentials DB éphémères, rotation automatique), l'audit trail exhaustif de chaque accès, et le transit engine pour le chiffrement applicatif des données cartes (PCI-DSS Req. 3). L'intégration K8s est mature (Vault Agent Injector). Le PKI engine centralise la gestion des certificats mTLS, en complément d'Istio.

**Point PCI-DSS** : Vault répond directement aux Req. 3 (protection des données stockées — clés de chiffrement) et Req. 8 (gestion des credentials — rotation, auditabilité).

**Point DORA** : Vault est auto-hébergé, pas de dépendance tiers ICT pour la gestion des secrets (contrairement au Cloud KMS).

---

## 4. Sécurité des Conteneurs et Supply Chain

### Contexte

Les images Docker doivent être sécurisées (PCI-DSS Req. 6 — développement sécurisé). La stack cible utilise Harbor avec Trivy. Le choix porte sur le niveau d'enforcement et la couverture de la supply chain.

### Option A — Trivy + OPA/Gatekeeper + Cosign

- **Trivy** : scan de vulnérabilités des images dans le pipeline CI et dans Harbor
- **OPA/Gatekeeper** : admission controller K8s pour enforcer les politiques (pas de root, images signées uniquement, registry autorisé, pas de `latest`)
- **Cosign** : signature des images (Sigstore), vérification à l'admission
- **SBOM** : génération automatique (Syft/Trivy) pour la traçabilité supply chain
- Stack 100% open source

### Option B — Prisma Cloud (Palo Alto)

- Solution commerciale intégrée : scan d'images, runtime protection, compliance, CSPM
- Admission controller propriétaire
- Console centralisée multi-cluster
- Agent DaemonSet pour la protection runtime
- Coût de licence significatif

### Option C — Aqua Security

- Solution commerciale spécialisée containers/K8s
- vShield (runtime protection), image scanning, compliance checks
- Drift prevention (blocage des modifications en runtime)
- Intégration CI/CD native
- Coût de licence significatif

### Matrice d'évaluation

| Critère (poids) | Option A — Trivy+OPA+Cosign | Option B — Prisma Cloud | Option C — Aqua |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 4 | 5 | 5 |
| Sécurité (20%) | 4 | 5 | 5 |
| Maturité (15%) | 4 | 5 | 4 |
| Complexité ops (15%) | 4 | 3 | 3 |
| Intégration (15%) | 5 | 4 | 4 |
| Coût (10%) | 5 | 2 | 2 |
| **Score pondéré** | **4,30** | **4,15** | **4,05** |

### Recommandation : Option A — Trivy + OPA/Gatekeeper + Cosign

**Justification** : La stack open source couvre les exigences PCI-DSS Req. 6 (scan d'images, admission control, supply chain signée) avec une intégration native K8s et Harbor (déjà retenu dans la stack cible). OPA/Gatekeeper offre une flexibilité de politiques supérieure (Rego). Le coût nul de licences est un avantage significatif, et la communauté CNCF assure la pérennité.

**Complément recommandé** : Ajouter Falco (cf. §7) pour la détection runtime, compensant l'absence de runtime protection des solutions commerciales.

**Politiques OPA minimales à implémenter** :
- Interdiction des containers root / privileged
- Registry autorisé uniquement (Harbor interne)
- Images signées obligatoires (Cosign)
- Pas de tag `latest`
- Resource limits obligatoires
- Read-only root filesystem

---

## 5. Segmentation Réseau Kubernetes

### Contexte

La segmentation réseau est le fondement du périmètre PCI-DSS (CDE). Le monolithe actuel utilise un réseau plat (VLANs). La migration K8s nécessite une microsegmentation inter-pods.

### Option A — Calico Network Policies

- Network Policies L3/L4 (IP, port, protocol)
- GlobalNetworkPolicy pour les règles cluster-wide
- Support de la politique "default deny" par namespace
- DNS policies (restriction des résolutions DNS)
- Intégration BGP pour les réseaux on-premise
- CNCF standard, très mature

### Option B — Cilium eBPF

- Network Policies L3/L4/L7 (inspection HTTP, gRPC, Kafka)
- eBPF : performance native (pas de proxy, pas d'iptables)
- Transparent encryption (WireGuard ou IPsec)
- Hubble : observabilité réseau intégrée (flow logs, service map)
- Network policies basées sur les identités (labels) et non sur les IPs
- CNCF graduated, CNI par défaut de GKE

### Option C — Istio Authorization Policies (seules)

- Contrôle d'accès L7 au niveau du mesh (cf. §2)
- Pas de segmentation réseau L3/L4 native
- Complémentaire mais insuffisant seul pour PCI-DSS
- Dépendance au sidecar/ztunnel pour l'enforcement

### Matrice d'évaluation

| Critère (poids) | Option A — Calico | Option B — Cilium | Option C — Istio seul |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 4 | 5 | 3 |
| Sécurité (20%) | 4 | 5 | 4 |
| Maturité (15%) | 5 | 4 | 4 |
| Complexité ops (15%) | 4 | 3 | 4 |
| Intégration (15%) | 4 | 5 | 5 |
| Coût (10%) | 5 | 5 | 5 |
| **Score pondéré** | **4,30** | **4,55** | **3,95** |

### Recommandation : Option B — Cilium eBPF

**Justification** : Cilium offre le meilleur compromis sécurité/observabilité pour le CDE bancaire. Les network policies L7 permettent de restreindre les communications au niveau applicatif (seul le service Paiement peut envoyer des messages Kafka sur le topic `transactions`). Le chiffrement transparent WireGuard ajoute une couche de defense-in-depth en complément du mTLS Istio. Hubble fournit l'observabilité réseau exigée par DORA (détection d'anomalies).

**Architecture combinée** : Cilium (L3/L4/L7 network policies + encryption) + Istio (mTLS + authorization policies L7). Les deux couches sont complémentaires et offrent une defense in depth conforme PCI-DSS.

---

## 6. Conformité PCI-DSS sur Kubernetes — Isolation du CDE

### Contexte

Le CDE (Cardholder Data Environment) contient les services manipulant les données de cartes bancaires (PAN, CVV, dates d'expiration). Sur Kubernetes, le CDE doit être isolé et auditable. Le QSA validera la segmentation.

### Option A — Namespace dédié CDE + Defense in Depth

- **Namespace `cde`** isolé avec :
  - Network policies "default deny" (Cilium)
  - Istio Authorization Policies restrictives
  - ResourceQuota et LimitRange dédiés
  - Pod Security Standards "restricted"
  - Service accounts dédiés, RBAC minimal
- **Node pool dédié** : taints/tolerations pour isoler les pods CDE sur des nœuds dédiés
- **Vault namespace** : secrets CDE dans un namespace Vault séparé
- **Audit logging** renforcé sur le namespace (K8s audit policy + Falco)
- **Chiffrement at-rest** : StorageClass avec chiffrement KMS pour les volumes CDE

### Option B — Cluster K8s dédié CDE

- Cluster Kubernetes séparé pour les workloads CDE
- Isolation physique totale (réseau, nœuds, control plane)
- Communication inter-clusters via API Gateway sécurisé
- Duplication de l'infrastructure (coût x2)
- Gestion multi-cluster (Rancher, ArgoCD multi-cluster)

### Option C — Segmentation logique uniquement (namespace + policies)

- Namespace dédié avec network policies
- Pas de node pool dédié (nœuds partagés)
- Pod Security Standards
- Isolation logique uniquement, risque de "noisy neighbor" et de compromission latérale

### Matrice d'évaluation

| Critère (poids) | Option A — NS + Defense in Depth | Option B — Cluster dédié | Option C — NS seul |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 5 | 5 | 3 |
| Sécurité (20%) | 4 | 5 | 3 |
| Maturité (15%) | 5 | 4 | 5 |
| Complexité ops (15%) | 4 | 2 | 5 |
| Intégration (15%) | 4 | 3 | 4 |
| Coût (10%) | 4 | 2 | 5 |
| **Score pondéré** | **4,35** | **3,70** | **3,85** |

### Recommandation : Option A — Namespace dédié CDE + Defense in Depth

**Justification** : L'isolation par namespace dédié avec node pool séparé (taints/tolerations) offre un niveau de sécurité suffisant pour la validation QSA PCI-DSS, sans la complexité et le coût d'un cluster dédié. La defense in depth multi-couches (network policies Cilium + Istio authorization + Pod Security Standards + Vault namespace + audit renforcé) compense l'absence d'isolation physique du cluster.

**Validation QSA** : Présenter au QSA l'architecture de segmentation en amont pour validation. Les éléments à documenter :
- Schéma des flux réseau entrants/sortants du namespace CDE
- Liste exhaustive des network policies et authorization policies
- Configuration des node pools et taints
- Politique d'audit logging sur le namespace CDE
- Procédure de test de pénétration (PCI-DSS Req. 11)

---

## 7. Audit, Détection et SIEM

### Contexte

PCI-DSS Req. 10 (logging et monitoring), DORA Art. 17-23 (reporting d'incidents, détection) et RGPD (traçabilité des accès aux données personnelles) imposent une centralisation des logs avec audit trail, détection d'anomalies et rétention conforme.

### Option A — ELK (Elasticsearch + Logstash/Fluentd + Kibana) + Falco

- **Fluentd/Fluent Bit** : collecte des logs (stdout K8s + audit logs + access logs Istio)
- **Elasticsearch** : indexation et recherche
- **Kibana** : dashboards, alerting, investigation
- **Falco** : détection runtime des comportements anormaux (appels système, accès fichiers, réseau) — règles personnalisées pour le CDE
- **K8s Audit Logs** : politique d'audit K8s renforcée envoyée vers ELK
- Rétention configurable (PCI-DSS : 1 an accessible, 3 mois immédiatement disponibles)
- Stack open source, contrôle total

### Option B — Splunk

- Solution commerciale de référence en SIEM bancaire
- Splunk Enterprise ou Splunk Cloud
- Ingestion universelle (logs, métriques, traces)
- Corrélation d'événements et threat intelligence intégrée
- Conformité PCI-DSS out-of-the-box (dashboards pré-configurés)
- Coût de licence basé sur le volume ingéré (très élevé à l'échelle microservices)

### Option C — Solution cloud-native (CloudWatch/Azure Monitor + Sentinel)

- Stack SIEM du cloud provider
- Intégration native avec le cluster K8s managé
- Microsoft Sentinel / AWS Security Hub pour la corrélation
- Dépendance tiers ICT (risque DORA)
- Coût variable, potentiellement élevé

### Matrice d'évaluation

| Critère (poids) | Option A — ELK+Falco | Option B — Splunk | Option C — Cloud SIEM |
|------------------|:---:|:---:|:---:|
| Conformité (25%) | 4 | 5 | 4 |
| Sécurité (20%) | 5 | 5 | 4 |
| Maturité (15%) | 4 | 5 | 4 |
| Complexité ops (15%) | 3 | 4 | 4 |
| Intégration (15%) | 5 | 4 | 3 |
| Coût (10%) | 4 | 2 | 3 |
| **Score pondéré** | **4,20** | **4,35** | **3,75** |

### Recommandation : Option A — ELK + Falco (ou Option B si budget SIEM disponible)

**Justification** : ELK + Falco offre le meilleur rapport couverture/coût avec un contrôle total sur les données (RGPD — pas de transfert vers un tiers). Falco est le standard CNCF pour la détection runtime et compense l'absence de runtime protection dans le choix conteneur (§4). La stack ELK est mature en banque.

**Si le budget le permet**, Splunk reste la référence en SIEM bancaire avec des capacités de corrélation et threat intelligence supérieures. Une architecture hybride (ELK pour les logs applicatifs + Splunk pour le SIEM/corrélation sécurité) est envisageable.

**Exigences minimales de logging (PCI-DSS Req. 10)** :
- Accès aux données du CDE (qui, quoi, quand)
- Actions administratives (RBAC, secrets, network policies)
- Authentification (succès et échecs)
- Création/modification/suppression de comptes et privilèges
- Initialisation des logs d'audit
- Rétention : 12 mois, 3 mois immédiatement disponibles

---

## Synthèse des recommandations

| # | Domaine | Recommandation | Score |
|---|---------|----------------|-------|
| 1 | Authentification/Autorisation | **Keycloak OAuth2/OIDC** | 4,60 |
| 2 | Service Mesh sécurité | **Istio (mode ambient)** | 4,20 |
| 3 | Gestion des secrets | **HashiCorp Vault** | 4,45 |
| 4 | Sécurité des conteneurs | **Trivy + OPA/Gatekeeper + Cosign** | 4,30 |
| 5 | Segmentation réseau K8s | **Cilium eBPF** | 4,55 |
| 6 | Isolation CDE PCI-DSS | **Namespace dédié + Defense in Depth** | 4,35 |
| 7 | Audit et SIEM | **ELK + Falco** (ou Splunk si budget) | 4,20 |

### Architecture sécurité cible — Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────────┐
│                        COUCHE IDENTITÉ                              │
│              Keycloak (OAuth2/OIDC) + LDAP federation               │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ JWT
┌──────────────────────────▼──────────────────────────────────────────┐
│                     SERVICE MESH (Istio)                             │
│         mTLS strict · Authorization Policies L7 · Telemetry         │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐  ┌──────────────────────────────────────┐  │
│  │   NAMESPACE CDE     │  │    NAMESPACES NON-CDE               │  │
│  │  (node pool dédié)  │  │                                      │  │
│  │                     │  │  ┌────────┐ ┌──────┐ ┌───────────┐  │  │
│  │  ┌──────────────┐   │  │  │ Notif. │ │Audit │ │ Reporting │  │  │
│  │  │ Paiements    │   │  │  └────────┘ └──────┘ └───────────┘  │  │
│  │  │ Tokenisation │   │  │  ┌────────┐ ┌──────┐ ┌───────────┐  │  │
│  │  │ Cartes       │   │  │  │ KYC    │ │Crédit│ │ Comptes   │  │  │
│  │  └──────────────┘   │  │  └────────┘ └──────┘ └───────────┘  │  │
│  │  Cilium: deny-all   │  │  Cilium: restricted policies        │  │
│  │  Vault: CDE secrets │  │  Vault: standard secrets             │  │
│  │  Falco: rules CDE   │  │                                      │  │
│  └─────────────────────┘  └──────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────────┤
│                    RÉSEAU (Cilium eBPF)                              │
│        Network Policies L3/L4/L7 · WireGuard encryption             │
│        Hubble observabilité · Identity-based policies               │
├─────────────────────────────────────────────────────────────────────┤
│  ADMISSION CONTROL                    │  SECRETS                    │
│  OPA/Gatekeeper · Cosign (signatures) │  HashiCorp Vault (HA)       │
│  Pod Security Standards               │  Dynamic secrets · PKI      │
│  Trivy (image scan in Harbor)         │  Transit engine · Audit     │
├─────────────────────────────────────────────────────────────────────┤
│                   AUDIT / DÉTECTION / SIEM                          │
│  Fluent Bit → Elasticsearch → Kibana (logs)                        │
│  Falco (runtime detection) · K8s Audit Logs                        │
│  OpenTelemetry (traces distribuées) · Prometheus (métriques)        │
└─────────────────────────────────────────────────────────────────────┘
```

### Couverture réglementaire

| Exigence | Composants répondants |
|----------|----------------------|
| **PCI-DSS Req. 1-2** (réseau) | Cilium network policies, Istio authorization, namespace CDE |
| **PCI-DSS Req. 3** (données stockées) | Vault transit engine, StorageClass encrypted |
| **PCI-DSS Req. 4** (chiffrement transit) | Istio mTLS, Cilium WireGuard |
| **PCI-DSS Req. 6** (dev sécurisé) | Trivy, OPA/Gatekeeper, Cosign, SBOM |
| **PCI-DSS Req. 7-8** (accès) | Keycloak OIDC, K8s RBAC, Vault ACL |
| **PCI-DSS Req. 10** (logging) | ELK, Falco, K8s audit logs |
| **PCI-DSS Req. 11** (tests) | Trivy (scan continu), pen tests K8s |
| **DORA Art. 5-16** (risques ICT) | Architecture zero trust complète |
| **DORA Art. 17-23** (incidents) | Falco détection, ELK corrélation, alerting |
| **DORA Art. 24-27** (tests résilience) | Chaos engineering sur l'infra sécurité |
| **DORA Art. 28-44** (tiers ICT) | Stack auto-hébergée (Vault, Keycloak, ELK) |
| **RGPD** (privacy) | Vault chiffrement, Keycloak consent, audit trail |

---

## Prochaines étapes

1. **Validation** des recommandations par le RSSI et l'équipe sécurité
2. **Validation QSA** de l'architecture CDE avant implémentation
3. **PoC** sur un namespace non-production : Istio + Cilium + Vault + Keycloak
4. **Définition des politiques OPA/Gatekeeper** (Rego)
5. **Rédaction des Falco rules** spécifiques au CDE bancaire
6. **Plan de formation** sécurité K8s pour les équipes (Istio, Vault, Cilium)

---

## Sources

- PCI DSS v4.0.1 — https://www.pcisecuritystandards.org/document_library/
- DORA (EU) 2022/2554 — https://www.digital-operational-resilience-act.com/
- NIST Zero Trust Architecture SP 800-207
- Istio Security — https://istio.io/latest/docs/concepts/security/
- Cilium Network Policies — https://docs.cilium.io/en/stable/security/
- HashiCorp Vault K8s Integration — https://developer.hashicorp.com/vault/docs/platform/k8s
- Falco — https://falco.org/docs/
- OPA Gatekeeper — https://open-policy-agent.github.io/gatekeeper/
- Keycloak — https://www.keycloak.org/documentation
