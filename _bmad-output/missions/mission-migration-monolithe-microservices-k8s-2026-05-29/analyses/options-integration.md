---
title: "Options d'architecture d'intégration"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-integration-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'Architecture d'Intégration

## Résumé exécutif

Ce document présente les options d'architecture d'intégration pour la migration du monolithe bancaire Spring Boot vers une architecture microservices sur Kubernetes avec Kafka. Cinq choix structurants sont analysés avec pour chacun 2 à 3 options, une matrice de décision pondérée et une recommandation argumentée.

**Contexte de décision** : monolithe Java ~500K-1.5M LOC, base Oracle ~500 tables, intégrations SWIFT/mainframe/DSP2/SEPA, exigence zero downtime (SLA 99,99%), contraintes PCI-DSS v4, DORA, RGPD.

---

## 1. Anti-Corruption Layer (ACL)

### Problématique

Pendant la migration Strangler Fig (18-24 mois), les microservices extraits doivent communiquer avec le monolithe résiduel. Sans isolation, le modèle de données et les contrats d'API du monolithe contaminent les nouveaux services, rendant impossible toute évolution indépendante.

### Option 1A : ACL par service (décentralisé)

Chaque microservice extrait possède son propre ACL, implémenté comme une couche d'adaptation interne (package `acl/` ou module dédié) qui traduit les modèles du monolithe vers le modèle de domaine du service.

**Avantages :**
- Autonomie totale de chaque équipe/service sur son adaptation
- Évolution indépendante : un service peut modifier son ACL sans impacter les autres
- Alignement DDD strict — chaque bounded context contrôle sa propre traduction
- Suppression progressive naturelle : l'ACL d'un service est retiré quand le monolithe n'est plus appelé

**Inconvénients :**
- Duplication de code : logique de mapping similaire dans plusieurs services
- Effort de développement plus élevé (N ACLs à construire et maintenir)
- Risque d'incohérence dans l'interprétation des données du monolithe entre services

### Option 1B : ACL centralisé (service dédié)

Un service « ACL Gateway » ou « Legacy Bridge » unique sert de point de passage entre tous les microservices et le monolithe. Il expose des API propres (domaine cible) et traduit vers les API/base du monolithe.

**Avantages :**
- Point unique de traduction — logique de mapping centralisée, pas de duplication
- Facilité de monitoring et de debug (un seul composant à surveiller)
- Maîtrise centralisée des contrats d'interface avec le monolithe

**Inconvénients :**
- **Point de défaillance unique** (SPOF) — critique dans un contexte bancaire SLA 99,99%
- Goulot d'étranglement en charge : tout le trafic monolithe transite par ce service
- Couplage organisationnel : une seule équipe possède le bridge, créant un bottleneck humain
- Complexité croissante : le service ACL central devient lui-même un mini-monolithe au fil du temps
- Frein à l'autonomie des équipes (Conway's Law)

### Option 1C : Sans ACL

Les microservices consomment directement les API et/ou la base du monolithe sans couche de traduction.

**Avantages :**
- Implémentation rapide, pas de couche supplémentaire
- Moins de code à maintenir à court terme

**Inconvénients :**
- **Contamination du modèle** : les nouveaux services héritent du modèle de données legacy
- Couplage fort : tout changement dans le monolithe casse potentiellement les microservices
- Migration bloquée à terme : impossible de faire évoluer les services indépendamment
- Violation des principes DDD — anti-pattern dans une migration Strangler Fig

### Matrice de décision — ACL

| Critère | Poids | 1A — Par service | 1B — Centralisé | 1C — Sans ACL |
|---------|-------|-------------------|------------------|----------------|
| Autonomie des équipes | 25% | 9 | 4 | 7 |
| Résilience / disponibilité | 25% | 8 | 4 | 6 |
| Alignement DDD | 20% | 9 | 6 | 2 |
| Coût de développement | 15% | 5 | 7 | 9 |
| Maintenabilité long terme | 15% | 8 | 5 | 3 |
| **Score pondéré** | **100%** | **8,00** | **5,05** | **5,30** |

### Recommandation : Option 1A — ACL par service

Dans un contexte bancaire avec des contraintes de résilience et d'autonomie des équipes, l'ACL décentralisé est le choix naturel. Le surcoût de duplication est acceptable et compensé par l'alignement DDD, la résilience (pas de SPOF) et la capacité de chaque squad à évoluer indépendamment. Prévoir une **bibliothèque partagée légère** (`legacy-adapters-commons`) pour factoriser les mappings génériques (codes devises, formats de date, identifiants) sans créer de couplage fort.

---

## 2. Event Backbone

### Problématique

Le passage d'une architecture synchrone (appels inter-services dans le monolithe) à une architecture event-driven nécessite un backbone événementiel. Le choix du pattern de topics Kafka conditionne la gouvernance des événements, la scalabilité et la capacité d'audit/replay.

### Option 2A : Kafka multi-topic par domaine

Chaque domaine métier (bounded context) possède ses propres topics Kafka, nommés par convention : `<domaine>.<entité>.<événement>` (ex. `paiements.transaction.créée`, `comptes.solde.mis-à-jour`).

**Avantages :**
- Isolation des domaines : chaque équipe gère ses topics, ses schémas, sa rétention
- Scalabilité fine : partitionnement adapté au volume de chaque domaine
- Gouvernance claire : ownership topic = ownership domaine
- Consommation sélective : un service s'abonne uniquement aux topics qui l'intéressent

**Inconvénients :**
- Prolifération de topics (potentiellement 50-200 topics) — gouvernance nécessaire
- Besoin d'un Schema Registry (Confluent/Apicurio) rigoureux pour éviter les incompatibilités
- Complexité de la corrélation cross-domaine (tracing distribué requis)

### Option 2B : Topic unique (event bus)

Tous les événements transitent par un seul topic (ou un petit nombre de topics partagés), chaque message contenant un header de type/domaine pour le routage.

**Avantages :**
- Simplicité de mise en œuvre initiale
- Vue unifiée de tous les événements (debug, audit)

**Inconvénients :**
- **Goulot d'étranglement** : un topic unique ne scale pas avec des volumes bancaires (millions tx/jour)
- Pas d'isolation : un consommateur lent sur un domaine impacte tous les autres (consumer lag)
- Sécurité : impossible d'appliquer des ACL Kafka par domaine (PCI-DSS exige la segmentation)
- Violation du principe de bounded context

### Option 2C : Kafka multi-topic + Event Store (CQRS/ES)

Kafka comme transport événementiel (multi-topic par domaine) combiné avec un Event Store persistant (EventStoreDB, ou Kafka avec rétention infinie + compaction) pour le sourcing d'état et le replay.

**Avantages :**
- **Audit trail natif** : chaque changement d'état est un événement immuable — conformité DORA Art. 17-23 et piste d'audit bancaire
- Replay et reconstitution d'état : capacité à reconstruire l'état d'un agrégat à n'importe quel point dans le temps
- Débug et investigation post-incident facilités
- Synergie naturelle avec CQRS pour le reporting (projection événements → base de lecture)

**Inconvénients :**
- Complexité significative : event sourcing est un changement de paradigme pour les équipes
- Courbe d'apprentissage élevée (eventual consistency, idempotence, versioning d'événements)
- Surcoût de stockage (rétention longue durée des événements)
- Risque d'over-engineering si appliqué à tous les domaines

### Matrice de décision — Event Backbone

| Critère | Poids | 2A — Multi-topic | 2B — Topic unique | 2C — Multi-topic + ES |
|---------|-------|-------------------|--------------------|-----------------------|
| Scalabilité | 25% | 8 | 3 | 8 |
| Conformité / Auditabilité | 25% | 6 | 4 | 9 |
| Simplicité opérationnelle | 20% | 7 | 8 | 4 |
| Isolation des domaines | 15% | 9 | 2 | 9 |
| Capacité de replay/debug | 15% | 5 | 3 | 9 |
| **Score pondéré** | **100%** | **7,00** | **4,05** | **7,80** |

### Recommandation : Option 2C — Kafka multi-topic + Event Store (sélectif)

L'Event Store est un avantage compétitif pour un système bancaire : audit trail natif, conformité DORA, capacité de replay. **Mais** : appliquer l'event sourcing de manière **sélective** — uniquement sur les domaines à forte exigence d'audit et de traçabilité (Paiements, Virements, KYC/AML, Comptes). Les domaines périphériques (Notification, Reporting) utilisent Kafka multi-topic classique sans event sourcing.

**Stack recommandée :** Kafka (Confluent ou Strimzi sur K8s) + Confluent Schema Registry (Avro) + rétention longue durée par topic critique. Évaluer EventStoreDB pour les domaines nécessitant du replay complexe.

---

## 3. API Management

### Problématique

Le monolithe expose des API REST/SOAP vers les clients (portail, mobile), les partenaires (DSP2/Open Banking) et les systèmes internes. La migration doit maintenir la stabilité des contrats d'API tout en routant progressivement le trafic vers les microservices (Strangler Fig).

### Option 3A : API Gateway unique (Kong / Spring Cloud Gateway)

Un API Gateway centralisé gère le routage, l'authentification, le rate limiting et la transformation des requêtes pour tous les services.

**Avantages :**
- Point d'entrée unique — simplification de la sécurité (WAF, OAuth2, mTLS externe)
- Routage Strangler Fig naturel : le gateway redirige progressivement les routes du monolithe vers les microservices
- Centralisation des politiques cross-cutting (rate limiting, logging, CORS)
- Conformité DSP2 facilitée : un seul point d'exposition des API réglementaires

**Inconvénients :**
- SPOF potentiel (mitigation : déploiement HA multi-instance)
- Risque de devenir un bottleneck organisationnel (une seule équipe gateway)
- Latence ajoutée (un hop supplémentaire)

### Option 3B : API Gateway par domaine

Plusieurs gateways spécialisés, un par domaine ou groupe de domaines (ex. : gateway paiements, gateway open banking, gateway interne).

**Avantages :**
- Isolation des domaines : une panne du gateway paiements n'impacte pas le gateway open banking
- Scalabilité indépendante par gateway
- Ownership clair par équipe

**Inconvénients :**
- Complexité opérationnelle : N gateways à déployer, monitorer, mettre à jour
- Duplication des politiques de sécurité (OAuth2, mTLS, rate limiting)
- Complexité DNS/routing externe (plusieurs endpoints à exposer)
- Surcoût d'infrastructure

### Option 3C : Service Mesh (Istio) + Ingress Gateway

Istio gère la communication inter-services (mTLS, observabilité, traffic management) tandis qu'un Ingress Gateway (Istio Gateway ou un API Gateway léger) gère le trafic nord-sud (externe).

**Avantages :**
- **mTLS automatique** inter-services — conformité PCI-DSS Req. 4 native
- Observabilité L7 intégrée (métriques, traces, logs) sans code applicatif
- Traffic management avancé : canary releases, fault injection, circuit breaker au niveau réseau
- Séparation des préoccupations : le mesh gère le réseau, le gateway gère l'API externe

**Inconvénients :**
- Complexité opérationnelle d'Istio (courbe d'apprentissage, debug du sidecar proxy Envoy)
- Overhead de performance : chaque requête passe par 2 sidecars (source + destination)
- Ressources supplémentaires (CPU/mémoire pour les sidecars Envoy)
- Compétences Istio rares sur le marché

### Matrice de décision — API Management

| Critère | Poids | 3A — Gateway unique | 3B — Gateway par domaine | 3C — Service Mesh + Ingress |
|---------|-------|----------------------|--------------------------|----------------------------|
| Sécurité (PCI-DSS, mTLS) | 25% | 6 | 6 | 9 |
| Simplicité opérationnelle | 20% | 8 | 4 | 4 |
| Support Strangler Fig | 20% | 9 | 6 | 7 |
| Observabilité | 15% | 5 | 5 | 9 |
| Résilience | 10% | 6 | 8 | 8 |
| Coût / Ressources | 10% | 8 | 5 | 5 |
| **Score pondéré** | **100%** | **7,00** | **5,50** | **7,05** |

### Recommandation : Option 3C — Service Mesh (Istio) + API Gateway (Kong)

**Architecture hybride** : déployer Istio comme service mesh pour le mTLS inter-services, l'observabilité et le traffic management, combiné avec Kong (ou Envoy Gateway) comme API Gateway nord-sud pour le routage externe, l'authentification OAuth2/OIDC et les API DSP2.

Cette combinaison répond nativement aux exigences PCI-DSS (mTLS automatique, segmentation réseau) et DORA (observabilité, résilience testable). Le surcoût opérationnel d'Istio est justifié par les contraintes réglementaires du secteur bancaire.

**Point d'attention :** déployer Istio progressivement — d'abord sur les namespaces des premiers microservices extraits, pas sur le monolithe.

---

## 4. Intégration Legacy

### Problématique

Le monolithe interagit avec des systèmes legacy critiques : SWIFT (MQ Series), Core Banking mainframe (CICS/MQ/fichiers plats), systèmes de paiement SEPA (ISO 20022/EBICS). Ces intégrations doivent être maintenues sans interruption pendant et après la migration.

### Option 4A : Adapter Pattern (Hexagonal Architecture)

Chaque microservice qui interagit avec un système legacy implémente un adaptateur (port/adapter — architecture hexagonale). L'adaptateur encapsule le protocole legacy (MQ, fichiers plats, SOAP) et expose une interface propre au domaine.

**Avantages :**
- Isolation du code legacy dans un composant dédié, testable indépendamment
- Le domaine métier ne connaît pas les détails du protocole legacy
- Remplacement transparent : changer le système legacy = changer l'adaptateur
- Alignement naturel avec DDD et l'architecture hexagonale

**Inconvénients :**
- Chaque service doit implémenter et maintenir son propre adaptateur
- Compétences legacy (MQ Series, CICS, ISO 20022) nécessaires dans chaque équipe
- Duplication potentielle si plusieurs services interagissent avec le même système legacy

### Option 4B : API Wrapper (service façade)

Un service dédié expose une API REST/gRPC moderne devant chaque système legacy. Les microservices consomment cette API sans connaître le système sous-jacent.

**Avantages :**
- Abstraction complète du legacy : les microservices voient une API moderne
- Centralisation des compétences legacy dans une équipe spécialisée
- Contrat d'API versionné et documenté (OpenAPI)
- Réutilisation : un seul wrapper SWIFT sert tous les services

**Inconvénients :**
- SPOF : si le wrapper SWIFT tombe, tous les services dépendants sont impactés
- Latence ajoutée (hop supplémentaire)
- Risque de bottleneck organisationnel (une équipe "legacy integration")
- Le wrapper peut devenir complexe s'il doit gérer tous les cas d'usage

### Option 4C : CDC — Change Data Capture (Debezium)

Capture des changements de la base du monolithe (ou des systèmes legacy) via des connecteurs CDC (Debezium) qui publient les changements sous forme d'événements Kafka. Les microservices consomment ces événements pour synchroniser leurs propres bases.

**Avantages :**
- **Zéro modification du système legacy** — capture passive des changements
- Découplage total : le legacy ne sait pas que les microservices existent
- Synchronisation near-real-time des données
- Pattern Outbox natif : garantie de publication d'événements
- Idéal pour la phase de transition (dual-read)

**Inconvénients :**
- Lecture seule : CDC capture les changements mais ne permet pas d'écrire vers le legacy
- Dépendance au schéma de la base legacy (changement de schéma = changement CDC)
- Complexité de Debezium en production (connecteurs, offset management, monitoring)
- Ne couvre pas les intégrations par protocole (MQ Series, CICS) — uniquement les bases de données

### Matrice de décision — Intégration Legacy

| Critère | Poids | 4A — Adapter | 4B — API Wrapper | 4C — CDC |
|---------|-------|--------------|------------------|----------|
| Zero downtime | 25% | 7 | 7 | 9 |
| Découplage legacy | 20% | 7 | 8 | 9 |
| Bidirectionnalité (R/W) | 20% | 9 | 9 | 3 |
| Simplicité opérationnelle | 15% | 6 | 7 | 5 |
| Couverture protocoles | 10% | 9 | 8 | 4 |
| Coût de développement | 10% | 6 | 7 | 7 |
| **Score pondéré** | **100%** | **7,40** | **7,65** | **6,40** |

### Recommandation : Combinaison 4B + 4C — API Wrapper + CDC

L'intégration legacy dans un contexte bancaire nécessite une **approche mixte** :

- **API Wrappers** pour les intégrations bidirectionnelles à protocole spécifique : SWIFT (MQ Series), Core Banking mainframe (CICS/MQ), systèmes de paiement SEPA (EBICS). Chaque wrapper est un microservice dédié avec HA (réplicas multiples) pour éliminer le risque SPOF.
- **CDC (Debezium)** pour la synchronisation de données pendant la phase de transition : capture des changements de la base Oracle du monolithe pour alimenter les bases des microservices extraits. Essentiel pour le pattern Strangler Fig (dual-read → cutover).

Les adaptateurs hexagonaux (4A) sont utilisés **à l'intérieur** des API Wrappers comme pattern d'implémentation, pas comme stratégie d'intégration globale.

---

## 5. Communication Synchrone

### Problématique

Malgré le backbone événementiel Kafka, certaines interactions entre microservices et avec les clients externes nécessitent une communication synchrone : vérification de solde en temps réel, initiation de paiement, API DSP2, back-office. Le choix du protocole impacte la performance, l'interopérabilité et l'expérience développeur.

### Option 5A : REST OpenAPI 3.x

Communication synchrone par API REST JSON avec contrats OpenAPI 3.x. Standard de fait pour les API web.

**Avantages :**
- Standard universel — interopérabilité maximale (partenaires, DSP2, mobile)
- Outillage mature : génération de code (OpenAPI Generator), documentation (Swagger UI), testing (Postman)
- Courbe d'apprentissage quasi nulle pour les équipes Java/Spring
- Compatible API Gateway, cache HTTP, CDN

**Inconvénients :**
- Overhead de sérialisation JSON (verbeux par rapport à Protobuf)
- Pas de contrat fortement typé côté client (risque de drift API)
- Pas de streaming bidirectionnel natif
- Performance inférieure à gRPC pour la communication inter-services à haut débit

### Option 5B : gRPC (Protocol Buffers)

Communication inter-services par gRPC avec sérialisation Protobuf. Contrats `.proto` fortement typés.

**Avantages :**
- **Performance** : sérialisation binaire Protobuf 5-10x plus rapide que JSON, taille des messages réduite
- Contrat fortement typé : les fichiers `.proto` sont le contrat — génération de code client/serveur dans tous les langages
- Streaming bidirectionnel natif (utile pour les flux de données temps réel)
- Intégration native avec Istio/Envoy (load balancing L7 gRPC)

**Inconvénients :**
- Non lisible par un humain (binaire) — debug plus complexe
- Incompatible avec les navigateurs web sans proxy (grpc-web)
- Courbe d'apprentissage pour les équipes (Protobuf, code generation)
- Moins adapté pour les API externes/partenaires (DSP2 impose REST)

### Option 5C : GraphQL (BFF — Backend for Frontend)

API GraphQL comme couche BFF (Backend for Frontend) entre les clients (web, mobile) et les microservices.

**Avantages :**
- Requêtes flexibles : le client demande exactement les données dont il a besoin (pas d'over/under-fetching)
- Réduction du nombre d'appels API (une seule requête GraphQL vs N appels REST)
- Idéal pour les expériences front-end riches (portail client, mobile)
- Schema strongly typed avec introspection

**Inconvénients :**
- Complexité côté serveur : résolution de requêtes, N+1 queries, batching (DataLoader)
- Cache HTTP impossible (toutes les requêtes sont POST) — cache applicatif nécessaire
- Sécurité : risque de requêtes abusives (query depth, complexity limiting)
- Non adapté pour les API partenaires réglementaires (DSP2 = REST)
- Compétences GraphQL nécessaires

### Matrice de décision — Communication Synchrone

| Critère | Poids | 5A — REST OpenAPI | 5B — gRPC | 5C — GraphQL BFF |
|---------|-------|-------------------|-----------|-------------------|
| Interopérabilité externe | 25% | 9 | 4 | 5 |
| Performance inter-services | 20% | 5 | 9 | 6 |
| Expérience développeur | 20% | 8 | 6 | 7 |
| Typage / Contrat fort | 15% | 6 | 9 | 8 |
| Conformité DSP2 | 10% | 9 | 3 | 4 |
| Flexibilité front-end | 10% | 5 | 4 | 9 |
| **Score pondéré** | **100%** | **7,00** | **6,20** | **6,35** |

### Recommandation : Architecture polyglotte 5A + 5B (+ 5C optionnel)

- **REST OpenAPI 3.x** pour toutes les API externes : DSP2/Open Banking, partenaires, portail client, mobile. Standard imposé par la réglementation et l'interopérabilité.
- **gRPC** pour la communication inter-services interne à haut débit : appels synchrones entre microservices (ex. : vérification de solde par le service Paiements vers le service Comptes). La performance et le contrat fort justifient la complexité.
- **GraphQL** (optionnel, phase 2) : couche BFF pour le portail client et l'application mobile si les besoins front-end le justifient (agrégation de données multi-services).

**Convention :** tout service expose un contrat OpenAPI pour la documentation et le testing, même si la communication interne utilise gRPC.

---

## Synthèse des Recommandations

| # | Choix d'intégration | Recommandation | Justification clé |
|---|---------------------|----------------|-------------------|
| 1 | Anti-Corruption Layer | **ACL par service** + lib partagée légère | Autonomie équipes, résilience, alignement DDD |
| 2 | Event Backbone | **Kafka multi-topic + Event Store sélectif** | Audit trail DORA, replay, scalabilité par domaine |
| 3 | API Management | **Istio (mesh) + Kong (gateway nord-sud)** | mTLS PCI-DSS natif, observabilité L7, Strangler Fig |
| 4 | Intégration Legacy | **API Wrappers (SWIFT/mainframe) + CDC (transition)** | Bidirectionnalité + zero-impact migration |
| 5 | Communication Synchrone | **REST (externe) + gRPC (interne)** | Conformité DSP2 + performance inter-services |

### Vue d'architecture cible

```
                          ┌─────────────────────────┐
                          │   Clients Externes      │
                          │  (Mobile, Web, DSP2)    │
                          └───────────┬─────────────┘
                                      │ REST OpenAPI
                          ┌───────────▼─────────────┐
                          │   Kong API Gateway      │
                          │  (Auth, Rate Limit,     │
                          │   Routing Strangler)    │
                          └───────────┬─────────────┘
                                      │
                    ┌─────────────────▼─────────────────┐
                    │        ISTIO SERVICE MESH          │
                    │     (mTLS, Observabilité L7)       │
                    │                                    │
                    │  ┌──────────┐    ┌──────────┐     │
                    │  │Paiements │◄──►│ Comptes  │     │
                    │  │  + ACL   │gRPC│  + ACL   │     │
                    │  └────┬─────┘    └────┬─────┘     │
                    │       │               │            │
                    │  ┌────▼─────┐    ┌────▼─────┐     │
                    │  │ KYC/AML  │    │ Crédits  │     │
                    │  │  + ACL   │    │  + ACL   │     │
                    │  └──────────┘    └──────────┘     │
                    │                                    │
                    │  ┌──────────┐    ┌──────────┐     │
                    │  │Notificat.│    │Reporting │     │
                    │  └──────────┘    │  (CQRS)  │     │
                    │                  └──────────┘     │
                    └──────────┬───────────┬────────────┘
                               │           │
              ┌────────────────▼──┐  ┌─────▼──────────────┐
              │  KAFKA (multi-    │  │   MONOLITHE        │
              │  topic + ES       │  │   (résiduel)       │
              │  sélectif)        │  └─────┬──────────────┘
              └───────────────────┘        │ CDC (Debezium)
                                           │
              ┌────────────────────────────▼───────────────┐
              │          API WRAPPERS LEGACY               │
              │  ┌─────────┐ ┌──────────┐ ┌────────────┐  │
              │  │ SWIFT   │ │  Core    │ │   SEPA     │  │
              │  │ Wrapper │ │ Banking  │ │  Wrapper   │  │
              │  │ (MQ)    │ │ Wrapper  │ │ (EBICS)    │  │
              │  └─────────┘ └──────────┘ └────────────┘  │
              └────────────────────────────────────────────┘
```

### Risques et mitigations

| Risque | Impact | Mitigation |
|--------|--------|------------|
| Complexité opérationnelle Istio | Incidents prod, temps de debug | Formation, adoption progressive namespace par namespace, Kiali pour visualisation |
| Event sourcing mal maîtrisé | Bugs de reconstitution d'état, données incohérentes | Application sélective (domaines critiques uniquement), POC sur domaine Notification d'abord |
| Prolifération de topics Kafka | Gouvernance ingérable | Convention de nommage stricte, Schema Registry obligatoire, topic lifecycle policy |
| API Wrapper SPOF | Indisponibilité SWIFT/mainframe | Déploiement HA (3+ réplicas), circuit breaker, fallback queue |
| Compétences gRPC insuffisantes | Retard, bugs d'intégration | Formation, démarrage REST-only puis migration progressive vers gRPC interne |

---

## Annexe : Critères de pondération

Les poids des matrices de décision reflètent les priorités du contexte bancaire :

- **Résilience / Disponibilité** (poids élevé) : SLA 99,99%, zero downtime
- **Conformité réglementaire** (poids élevé) : PCI-DSS v4, DORA, DSP2
- **Autonomie des équipes** (poids moyen-élevé) : transformation organisationnelle, Conway's Law
- **Coût / Simplicité** (poids moyen) : important mais secondaire face aux exigences réglementaires
- **Performance** (poids variable) : critique pour les paiements, moins pour le reporting
