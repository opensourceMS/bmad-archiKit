---
title: "Analyse des risques — Migration monolithe bancaire → microservices K8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-risk-analyst"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Analyse des Risques — Migration Monolithe Bancaire → Microservices K8s

## Synthèse exécutive

Ce registre de risques couvre la migration du monolithe Java Spring Boot bancaire (~500K-1.5M LOC, ~500 tables, ~200 procédures stockées) vers une architecture microservices sur Amazon EKS avec Kafka (Strimzi), Istio, Kong, Keycloak, Vault, Debezium, Temporal et ArgoCD.

**30 risques identifiés** répartis en 5 catégories :
- 8 risques techniques
- 7 risques sécurité/conformité
- 6 risques opérationnels
- 5 risques projet
- 4 risques business

**Échelle de notation :**

| Niveau | Probabilité | Impact |
|--------|-------------|--------|
| 1 — Faible | < 10% | Dégradation mineure, contournable |
| 2 — Moyen | 10-40% | Retard ou incident maîtrisable |
| 3 — Élevé | 40-70% | Impact significatif sur le planning, les coûts ou la conformité |
| 4 — Très élevé | 70-90% | Impact majeur, escalade direction |
| 5 — Quasi certain | > 90% | Critique, risque existentiel pour le projet |

**Criticité** = Probabilité × Impact (1-25). Seuils : ≤ 4 acceptable, 5-9 à surveiller, 10-15 action requise, ≥ 16 action immédiate.

---

## 1. Risques Techniques

### RT-01 — Incohérence de données lors du découpage de la God Database

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **20 — ACTION IMMÉDIATE** |
| **Phase** | Phase 1-2 (M0-M18) — Extraction progressive des domaines |
| **Responsable** | Tech Lead Data / Architecte données |

**Description :** La base monolithique (~500 tables, FK inter-domaines, séquences partagées) sera découpée progressivement. Pendant la cohabitation, les double-écritures (monolithe + microservice) et le CDC Debezium introduisent un risque d'incohérence entre la base legacy et les nouvelles bases PostgreSQL. Les procédures stockées (~200) continuent de modifier les données sans passer par le CDC applicatif.

**Mitigations :**
1. Jobs de réconciliation automatisés quotidiens comparant les identifiants et soldes inter-domaines
2. Debezium en mode WAL (capture y compris les modifications des procédures stockées)
3. Outbox Pattern transactionnel pour les nouveaux microservices (écriture événement dans la même TX)
4. Tests de non-régression exhaustifs avant chaque cutover de domaine
5. Période de dual-read (lecture depuis les deux bases + comparaison) avant bascule définitive

---

### RT-02 — Transactions distribuées : opérations bancaires partiellement exécutées

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **15 — ACTION REQUISE** |
| **Phase** | Phase 2-3 (M6-M24) — Extraction des domaines transactionnels (Paiements, Virements, Crédits) |
| **Responsable** | Architecte solution / Tech Lead backend |

**Description :** Le passage de transactions ACID monolithiques (`@Transactional` couvrant Comptes+Paiements+Virements) à des Sagas distribuées (Temporal) crée un risque d'état intermédiaire inconsistant si une compensation échoue. Un virement international partiellement exécuté (débit effectué, émission SWIFT échouée, compensation de re-crédit échouée) provoque un écart comptable.

**Mitigations :**
1. Sagas orchestrées Temporal avec compensations explicites et testées unitairement
2. Idempotence obligatoire sur toutes les opérations (idempotency_key UUID)
3. Temporal retry durable avec backoff exponentiel (compensation rejouée jusqu'à succès)
4. Alerting temps réel sur les workflows Temporal en état FAILED ou TIMED_OUT
5. Procédure manuelle d'escalade pour les compensations bloquées (équipe Ops + métier)
6. Tests chaos engineering sur les scénarios de compensation

---

### RT-03 — Perte de logique métier embarquée dans les procédures stockées

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **16 — ACTION IMMÉDIATE** |
| **Phase** | Phase 1-3 (M0-M24) — Tout au long de la migration |
| **Responsable** | Tech Lead backend / Experts métier bancaire |

**Description :** ~200 procédures PL/SQL/PL/pgSQL contiennent de la logique métier critique (calcul d'intérêts, réconciliation, reporting réglementaire COREP/FINREP). Cette logique est non documentée, non testable unitairement et non versionnée. Son extraction et réécriture en Java/Spring risque d'introduire des régressions fonctionnelles invisibles.

**Mitigations :**
1. Cartographie exhaustive des procédures stockées (inventaire, dépendances, fréquence d'exécution) — **prérequis avant migration**
2. Tests de caractérisation (golden master) : capturer les entrées/sorties de chaque procédure comme baseline
3. Réécriture en Java avec tests de non-régression automatisés (comparaison résultat Java vs résultat PL/SQL)
4. Impliquer les experts métier bancaires pour valider les règles de gestion
5. Migration progressive : maintenir la procédure stockée en parallèle pendant la période de validation

---

### RT-04 — Latence et dégradation de performance en architecture distribuée

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **9 — À SURVEILLER** |
| **Phase** | Phase 2-3 (M6+) — Dès les premières extractions transactionnelles |
| **Responsable** | Architecte performance / SRE |

**Description :** Un appel interne au monolithe (appel de méthode Java, ~0ms) devient un appel réseau gRPC inter-services (~1-10ms) + sidecar Istio (~1-5ms) + potentiellement un hop Kafka (~10-50ms). La latence cumulée d'une opération composite (ex. virement = 4-5 appels inter-services) peut dépasser les SLA des API DSP2 et paiements (~100ms pour l'autorisation CB).

**Mitigations :**
1. gRPC pour la communication synchrone interne (5-10x plus rapide que REST JSON)
2. Budget latence par API : définir et monitorer le p99 par endpoint
3. Tests de charge iso-production avant chaque cutover de domaine
4. Cache local (Caffeine) pour les données de référence fréquemment consultées
5. Connection pooling optimisé (HikariCP) et circuit breaker (Resilience4j) avec timeouts stricts

---

### RT-05 — Complexité du CDC Debezium en production

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 1-2 (M0-M18) — Toute la période de cohabitation |
| **Responsable** | SRE / Tech Lead infrastructure |

**Description :** Debezium lit les WAL PostgreSQL/Redo Logs Oracle via un slot de réplication. Un blocage du connecteur (crash, problème réseau, consumer lag) provoque une accumulation de WAL pouvant saturer le disque de la base monolithique et provoquer un arrêt de la base en production. De plus, les changements de schéma (ALTER TABLE) peuvent casser le connecteur.

**Mitigations :**
1. Monitoring obligatoire : `pg_replication_slots` lag, taille WAL, consumer lag Kafka — alerting < 5 min
2. Slot de réplication avec failover automatique
3. Procédure de purge manuelle des slots bloqués (runbook documenté)
4. Tests de compatibilité schéma avant tout ALTER TABLE en production
5. Heartbeat Debezium (10s) pour éviter l'accumulation sur les tables à faible activité
6. Exclusion des colonnes sensibles PCI-DSS/RGPD (`column.exclude.list`)

---

### RT-06 — Temporal comme point de défaillance unique (SPOF)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 2 — Moyenne |
| **Impact** | 5 — Critique |
| **Criticité** | **10 — ACTION REQUISE** |
| **Phase** | Phase 2+ (M6+) — Dès l'extraction des domaines transactionnels |
| **Responsable** | SRE / Architecte infrastructure |

**Description :** Temporal orchestre toutes les Sagas bancaires critiques (virements, octroi crédit, ouverture compte). Une indisponibilité de Temporal bloque toutes les transactions multi-services en cours et empêche l'initiation de nouvelles transactions.

**Mitigations :**
1. Déploiement HA : 3+ replicas Temporal server, persistence PostgreSQL HA, Elasticsearch pour la visibilité
2. PodDisruptionBudgets pour garantir la disponibilité pendant les rolling updates
3. Circuit breaker côté appelant : fallback vers un mode dégradé (queue de retry) si Temporal est indisponible
4. Monitoring temps réel du cluster Temporal (métriques Prometheus + dashboards Grafana)
5. Tests de résilience réguliers (kill d'un noeud Temporal, validation du failover)

---

### RT-07 — Complexité de l'Event Sourcing sélectif mal maîtrisée

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **9 — À SURVEILLER** |
| **Phase** | Phase 2 (M6-M18) — Implémentation CQRS sur Paiements/Comptes/Reporting |
| **Responsable** | Architecte solution / Tech Lead backend |

**Description :** Le CQRS sélectif (Reporting, Paiements, Comptes, Audit) avec bases de lecture dénormalisées alimentées par Kafka introduit de l'eventual consistency. Le décalage temporel entre écriture et lecture (consumer lag) peut provoquer des incohérences perçues par les utilisateurs (solde affiché incorrect) et des difficultés de debug.

**Mitigations :**
1. SLA de latence lecture : consumer lag < 2 secondes pour le solde de compte, monitoring continu
2. Pattern read-your-write pour les opérations critiques (lecture directe depuis la base d'écriture après mutation)
3. Formation équipes sur eventual consistency et debugging de consumer lag
4. Projections idempotentes obligatoires (re-processing sûr en cas de replay)

---

### RT-08 — Prolifération et gouvernance des topics Kafka

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 2 — Moyen |
| **Criticité** | **6 — À SURVEILLER** |
| **Phase** | Phase 1+ (M0+) — Continu |
| **Responsable** | Architecte intégration / Data architect |

**Description :** L'architecture multi-topic par domaine avec Event Store sélectif peut générer 50-200+ topics Kafka. Sans gouvernance stricte, prolifération de topics orphelins, schémas incompatibles, rétentions incohérentes.

**Mitigations :**
1. Convention de nommage stricte : `<domaine>.<entité>.<événement>` enforced par CI
2. Schema Registry obligatoire (Confluent OSS / Apicurio) avec compatibilité BACKWARD
3. Topic lifecycle policy : revue trimestrielle, suppression des topics inactifs
4. ACL Kafka par domaine (PCI-DSS segmentation)
5. Documentation automatisée via OpenMetadata (lineage topics → services)

---

## 2. Risques Sécurité et Conformité

### RS-01 — Élargissement du périmètre CDE PCI-DSS

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **20 — ACTION IMMÉDIATE** |
| **Phase** | Phase 0-1 (M0-M6) — Conception de l'architecture |
| **Responsable** | RSSI / QSA PCI-DSS |

**Description :** La décomposition en microservices multiplie les composants manipulant des données de carte (PAN, CVV). Sans segmentation rigoureuse (namespace CDE dédié, network policies, mTLS), le périmètre PCI-DSS s'élargit à l'ensemble du cluster Kubernetes, multipliant le coût d'audit et la surface d'attaque. Le QSA doit valider la segmentation K8s, ce qui est encore peu courant.

**Mitigations :**
1. Définir le périmètre CDE **avant** toute extraction de service — validation QSA en amont
2. Namespace `cde` dédié avec node pool isolé (taints/tolerations), network policies Cilium deny-all, Istio authorization policies strictes
3. Tokenisation des données carte : les services hors CDE ne manipulent que des tokens, jamais les PAN
4. Vault Transit Engine pour le chiffrement applicatif des données carte
5. Audit logging renforcé sur le namespace CDE (Falco + K8s audit logs)
6. Pen test annuel sur l'infrastructure K8s du CDE (PCI-DSS Req. 11)

---

### RS-02 — Non-conformité DORA — Risque tiers ICT (AWS/EKS)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **16 — ACTION IMMÉDIATE** |
| **Phase** | Phase 0 (M0) — Cadrage contractuel et réglementaire |
| **Responsable** | Conformité / Direction juridique / DSI |

**Description :** AWS est potentiellement un CTPP (Critical Third-Party Provider) au sens de DORA. Les contrats actuels ne couvrent probablement pas les exigences des Art. 28-30 (auditabilité, plans de sortie, localisation des données, notification d'incidents, sous-traitance). Le non-respect expose à des sanctions ACPR/BCE.

**Mitigations :**
1. Audit contractuel AWS immédiat : vérifier la couverture des clauses DORA Art. 30
2. Négocier les clauses d'auditabilité et de droit d'accès/inspection
3. Rédiger un plan de sortie (exit strategy) vers OpenShift on-prem / cloud souverain
4. Établir le Register of Information (registre des accords contractuels avec les tiers ICT)
5. Si OIV/SIIV confirmé : évaluer les offres SecNumCloud (3DS Outscale, OVHcloud)
6. Surveiller les décisions ESAs sur la désignation des CTPP

---

### RS-03 — Surface d'attaque élargie pendant la migration

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **15 — ACTION REQUISE** |
| **Phase** | Phase 1-3 (M0-M24) — Toute la durée de cohabitation |
| **Responsable** | RSSI / Équipe sécurité |

**Description :** Pendant 18-24 mois, le monolithe ET les microservices coexistent. La surface d'attaque est temporairement maximale : deux systèmes à protéger, des flux de données transitoires (CDC, dual-write, ACL), des composants supplémentaires (Kong, Istio, Keycloak, Vault, Kafka, Temporal, Debezium) dont chacun a sa propre surface de vulnérabilité.

**Mitigations :**
1. Scan de vulnérabilités continu : Trivy (images), OPA/Gatekeeper (admission), Falco (runtime)
2. mTLS strict Istio sur tous les namespaces microservices dès le déploiement
3. Signature d'images obligatoire (Cosign) — rejet des images non signées
4. SBOM (Software Bill of Materials) généré à chaque build pour la traçabilité supply chain
5. Pen test spécifique sur l'architecture transitoire (monolithe + microservices + flux CDC)
6. Revue de sécurité à chaque extraction de domaine (checklist sécurité par service)

---

### RS-04 — Brèche sur la gestion des secrets pendant la transition

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **15 — ACTION REQUISE** |
| **Phase** | Phase 0-1 (M0-M6) — Migration des secrets |
| **Responsable** | RSSI / SRE sécurité |

**Description :** Le monolithe stocke les secrets en fichiers `.properties` en clair. La migration vers Vault nécessite une phase transitoire où les secrets coexistent entre l'ancien système (fichiers) et le nouveau (Vault). Risque d'exposition de credentials database, clés API, certificats pendant la transition.

**Mitigations :**
1. Migration vers Vault comme **prérequis** (Phase 0) — avant toute extraction de service
2. Dynamic secrets Vault : credentials DB éphémères avec TTL et rotation automatique
3. Audit trail Vault : chaque accès à un secret est tracé
4. Rotation immédiate de tous les secrets existants lors de la migration vers Vault
5. Scan de secrets dans le code (GitLab Secret Detection, git-secrets) dans le pipeline CI
6. Pod Security Standards : interdiction des volumes hostPath et des variables d'environnement pour les secrets

---

### RS-05 — Fuite de données PII/PCI via les flux CDC Kafka

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 5 — Critique |
| **Criticité** | **15 — ACTION REQUISE** |
| **Phase** | Phase 1-2 (M0-M18) — Flux CDC Debezium actifs |
| **Responsable** | Architecte données / DPO / RSSI |

**Description :** Debezium capture les changements au niveau WAL et publie sur Kafka. Sans filtrage, les données sensibles (PAN, CVV, SSN, données personnelles RGPD) transitent en clair dans les topics Kafka, où elles sont persistées avec la rétention configurée. Violation PCI-DSS Req. 3/4 et RGPD.

**Mitigations :**
1. `column.exclude.list` Debezium obligatoire : exclure PAN, CVV, SSN, données biométriques
2. Chiffrement Kafka at-rest (EBS encrypted) et in-transit (TLS inter-brokers)
3. ACL Kafka par topic : seuls les services autorisés accèdent aux topics sensibles
4. Crypto-shredding pour le droit à l'oubli RGPD : chiffrement PII par clé client dans Kafka
5. Classification automatique des données via OpenMetadata (tags PII, CDE, RGPD)
6. Audit des topics Kafka : revue mensuelle du contenu des topics CDE

---

### RS-06 — Non-conformité RGPD — Droit à l'oubli distribué

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 2+ (M6+) — Dès que les données sont distribuées sur plusieurs bases |
| **Responsable** | DPO / Architecte données |

**Description :** Le Database per Service multiplie les points de stockage de données personnelles (9 bases PostgreSQL + topics Kafka). Le droit à l'effacement (Art. 17 RGPD) devient un processus distribué complexe : il faut identifier tous les services détenant des données du client, exécuter l'effacement/pseudonymisation dans chacun, et gérer les rétentions légales différentes par domaine (10 ans pour les transactions, 5 ans pour le KYC).

**Mitigations :**
1. Saga d'effacement orchestrée par Temporal : workflow automatisé interrogeant OpenMetadata pour la liste des services
2. Cartographie PII × services × rétention légale maintenue dans OpenMetadata
3. Pseudonymisation irréversible (SHA-256) pour les données sous rétention légale
4. Crypto-shredding Kafka : suppression de la clé client = données inaccessibles
5. Certificat d'effacement généré automatiquement en fin de Saga
6. Tests annuels du processus d'effacement (simulation de demande Art. 17)

---

### RS-07 — Conformité DORA — Tests de résilience insuffisants

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 2+ (M6+) — Continu |
| **Responsable** | RSSI / SRE / Conformité |

**Description :** DORA Art. 24-27 impose des tests de résilience opérationnelle annuels (et TLPT/red team tous les 3 ans pour les entités significatives). L'architecture microservices sur K8s multiplie les points de défaillance à tester. L'absence d'un programme de chaos engineering structuré expose à un constat de non-conformité.

**Mitigations :**
1. Programme de chaos engineering : Litmus ou Chaos Mesh sur K8s, exécuté sur le cluster non-prod
2. Scénarios de test priorisés : perte d'un broker Kafka, crash Temporal, partition réseau inter-AZ, indisponibilité Keycloak
3. Game days trimestriels impliquant les équipes SRE et métier
4. Documentation des résultats pour les régulateurs (ACPR)
5. Tests TLPT (Threat-Led Penetration Testing) planifiés selon le calendrier DORA

---

## 3. Risques Opérationnels

### RO-01 — Gap de compétences Kubernetes / microservices

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 5 — Quasi certaine |
| **Impact** | 4 — Majeur |
| **Criticité** | **20 — ACTION IMMÉDIATE** |
| **Phase** | Phase 0-1 (M0-M6) — Montée en compétences |
| **Responsable** | DSI / RH / Responsable formation |

**Description :** Les équipes actuelles (Dev + Ops) sont formées sur un monolithe Java/VM. La stack cible requiert des compétences sur : Kubernetes (pods, services, ingress, RBAC, network policies), Kafka (topics, consumer groups, partitions, exactly-once), Istio (mTLS, authorization policies, traffic management), Temporal (workflow-as-code, compensations), Debezium (CDC, WAL), DDD (bounded contexts, event-driven), GitOps (ArgoCD), Observabilité (OpenTelemetry, Prometheus, Grafana). Le gap est massif et quasi certain.

**Mitigations :**
1. Plan de formation structuré sur 3-6 mois **avant** le début de la migration
2. Recrutement / consulting ciblé : 2-3 SRE seniors K8s, 1 architecte microservices
3. Pair programming et katas architecture (exercices pratiques de migration)
4. Inner source et communautés de pratique (guildes Kafka, K8s, DDD)
5. Accompagnement externe (coaching architecture distribuée) pendant les 12 premiers mois
6. PoC sur le premier microservice (Notification) comme exercice d'apprentissage collectif

---

### RO-02 — Observabilité insuffisante dans l'architecture distribuée

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 1+ (M0+) — Dès les premières extractions |
| **Responsable** | SRE / Architecte observabilité |

**Description :** Passer de 1 monolithe à 9+ microservices multiplie la complexité de debugging. Un appel utilisateur traverse Kong → Istio sidecar → Service A → gRPC → Service B → Kafka → Service C. Sans distributed tracing end-to-end, identifier la cause d'une latence ou d'une erreur devient impossible. Les logs non corrélés rendent l'investigation d'incident inopérante.

**Mitigations :**
1. Déployer la stack observabilité (Prometheus + Loki + Tempo + Grafana) **avant** la première extraction — prérequis
2. OpenTelemetry SDK dans chaque microservice dès le premier jour (traces + métriques + logs corrélés)
3. Instrumentation du monolithe existant avec OTel (tracing distribué traversant monolithe → microservice)
4. Dashboards Grafana par service avec SLI/SLO (latence p99, taux d'erreur, disponibilité)
5. Alerting structuré (Alertmanager → PagerDuty/OpsGenie) avec runbooks par service
6. Rétention conforme PCI-DSS Req. 10 : 12 mois de logs, 3 mois immédiatement disponibles (Thanos + Loki S3)

---

### RO-03 — Incident management inadapté à l'architecture microservices

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 2+ (M6+) — Dès la mise en production des premiers microservices transactionnels |
| **Responsable** | SRE Lead / RSSI |

**Description :** Les processus actuels d'incident management sont conçus pour un monolithe (1 application, 1 base, 1 équipe on-call). Avec 9 microservices, Kafka, Temporal, Istio, Keycloak et Vault, un incident peut impliquer plusieurs services, plusieurs équipes et plusieurs composants d'infrastructure. Les procédures de reporting DORA Art. 17-23 exigent une notification rapide aux autorités.

**Mitigations :**
1. Refonte du processus d'incident management : matrice d'escalade par service et par composant d'infrastructure
2. Service map dynamique (Kiali / Hubble) pour la visualisation des dépendances en temps réel
3. On-call rotation par domaine fonctionnel (squad ownership) avec escalade SRE plateforme
4. Runbooks par service et par composant d'infrastructure (Kafka, Temporal, Istio, Vault, Keycloak)
5. Post-mortem systématique avec blameless culture
6. Classification des incidents DORA : critères de notification aux autorités documentés et testés

---

### RO-04 — Complexité opérationnelle de la stack infrastructure

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 0+ (M0+) — Continu |
| **Responsable** | SRE Lead / Architecte infrastructure |

**Description :** La stack cible comprend 12+ composants d'infrastructure à opérer : EKS, Istio, Kong, Keycloak, Vault, Strimzi/Kafka, Temporal, Debezium, ArgoCD, Harbor, Prometheus/Grafana/Loki/Tempo, Cilium, OPA/Gatekeeper, Falco. Chaque composant a son propre cycle de mises à jour, ses CVE, ses breaking changes. La charge SRE est considérable.

**Mitigations :**
1. Adoption progressive : déployer les composants par couche (K8s → observabilité → mesh → messaging → workflow)
2. 2-3 SRE dédiés à la plateforme (vs les squads applicatives)
3. Automatisation maximale : Terraform/Crossplane pour l'infra, Helm + ArgoCD pour les composants K8s
4. Matrice de responsabilité composant × équipe (RACI)
5. Veille sécurité automatisée (Dependabot, Renovate) pour les mises à jour de composants
6. Documentation opérationnelle (runbooks) pour chaque composant critique

---

### RO-05 — Gestion des mises à jour et patches Kubernetes

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **9 — À SURVEILLER** |
| **Phase** | Phase 1+ (M3+) — Continu |
| **Responsable** | SRE / Équipe infrastructure |

**Description :** EKS supporte les versions K8s pendant ~14 mois. Les mises à jour (control plane + worker nodes) doivent être planifiées régulièrement. Incompatibilités potentielles avec Istio, Strimzi, OPA/Gatekeeper et les CRDs existantes. Risque de downtime pendant les rolling updates des worker nodes.

**Mitigations :**
1. Tester les mises à jour K8s sur le cluster non-prod avant la prod (délai de 2-4 semaines)
2. PodDisruptionBudgets sur tous les composants critiques
3. Matrice de compatibilité composants × version K8s maintenue à jour
4. Blue-green node group updates (nouveau node group → drain ancien)
5. Fenêtre de maintenance planifiée pour les mises à jour majeures

---

### RO-06 — Charge GitLab CI self-hosted

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 2 — Moyenne |
| **Impact** | 3 — Significatif |
| **Criticité** | **6 — À SURVEILLER** |
| **Phase** | Phase 0+ (M0+) — Continu |
| **Responsable** | SRE / DevOps |

**Description :** GitLab self-hosted (PostgreSQL, Redis, Gitaly, runners K8s) est une infrastructure critique à maintenir. Les mises à jour mensuelles, les backups, le dimensionnement des runners et la sécurité de la plateforme CI/CD sont à la charge de l'équipe interne.

**Mitigations :**
1. Déploiement GitLab via Helm chart sur K8s avec backups automatisés
2. Runners Kubernetes avec autoscaling (scale-to-zero en heures creuses)
3. Monitoring dédié (métriques GitLab → Prometheus)
4. Procédure de disaster recovery testée trimestriellement

---

## 4. Risques Projet

### RP-01 — Dépassement budgétaire (surcoût de cohabitation)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 1-3 (M0-M24) — Toute la durée de migration |
| **Responsable** | DSI / PMO / FinOps |

**Description :** Pendant 18-24 mois de cohabitation Strangler Fig, le monolithe ET les microservices tournent en parallèle. Coût estimé de l'infrastructure cible : $170k-$290k/an (EKS + composants). Ce coût s'ajoute au coût du monolithe existant. Le surcoût total est estimé à 1,5x-3x le coût de maintenance annuel du monolithe pendant la période de transition.

**Mitigations :**
1. Budget de migration validé et sanctuarisé par la direction avant le lancement
2. Suivi FinOps mensuel : coût réel vs budget par composant (AWS Cost Explorer, tags par service)
3. Décommissionnement progressif des composants monolithiques libérés (réduction proactive des coûts)
4. Spot instances sur le cluster non-prod (économie ~60-70%)
5. Right-sizing des ressources K8s (requests/limits ajustés après profiling)
6. Revue budgétaire trimestrielle avec go/no-go

---

### RP-02 — Dérive du planning (migration plus longue que prévu)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 1-3 (M0-M24+) |
| **Responsable** | PMO / DSI |

**Description :** Les migrations monolithe → microservices dépassent quasi systématiquement le planning initial. Causes typiques : sous-estimation de la complexité du découpage de données, procédures stockées plus nombreuses que prévu, résistance au changement, dépendances techniques non anticipées (coordination mainframe = 3-6 mois de délai), montée en compétences plus lente.

**Mitigations :**
1. Planning avec 30% de marge sur chaque phase
2. Livraison incrémentale avec valeur métier à chaque extraction (pas d'effet tunnel)
3. Critères de sortie de phase (definition of done) clairs et mesurables
4. Rétrospective à chaque extraction de domaine pour ajuster le planning
5. Priorisation stricte : si dérive, reporter les domaines les moins critiques (Reporting, Notification avant Comptes)
6. Gouvernance : comité de pilotage mensuel avec arbitrage scope/planning/budget

---

### RP-03 — Scope creep (extension non contrôlée du périmètre)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **9 — À SURVEILLER** |
| **Phase** | Phase 1-3 (M0-M24) |
| **Responsable** | PMO / Product Owner migration |

**Description :** Tentation d'ajouter des fonctionnalités métier lors de l'extraction (« tant qu'on y est, on refactorise aussi X »), de sur-ingénierer l'architecture (Event Sourcing global, polyglot persistence, GraphQL), ou d'élargir le périmètre à des systèmes non prévus (refonte du front-end, migration mainframe).

**Mitigations :**
1. Périmètre de chaque extraction figé et validé avant lancement (story map par domaine)
2. Règle stricte : extraction iso-fonctionnelle d'abord, améliorations fonctionnelles ensuite (dans un sprint ultérieur)
3. Change request formalisé pour tout ajout au périmètre (avec impact budget/planning)
4. Product Owner dédié à la migration avec autorité de priorisation
5. Backlog de migration séparé du backlog produit

---

### RP-04 — Dépendances externes non maîtrisées (mainframe, SWIFT, régulateurs)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 3 — Élevée |
| **Impact** | 4 — Majeur |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 2-3 (M6-M24) — Extraction des domaines connectés (Virements, Paiements) |
| **Responsable** | PMO / Architecte intégration |

**Description :** L'extraction des domaines Virements et Paiements dépend de systèmes tiers avec des cycles de changement longs : Core Banking mainframe (délais de coordination 3-6 mois), SWIFT Alliance (certification nécessaire), systèmes SEPA (EBICS), fournisseurs KYC/AML. Un retard sur une intégration bloque l'extraction du domaine.

**Mitigations :**
1. API Wrappers (services façade) devant chaque système legacy : les microservices communiquent avec le wrapper, pas directement avec le legacy — découplage du calendrier
2. Coordination anticipée avec les équipes mainframe dès M0 (planification 6 mois à l'avance)
3. Environnement de simulation (stubs/mocks) des systèmes tiers pour les tests
4. Contrats d'interface (OpenAPI) figés et versionnés entre les wrappers et les microservices
5. Plan de contingence : si un wrapper n'est pas prêt, le microservice continue d'appeler le monolithe via l'ACL

---

### RP-05 — Résistance organisationnelle au changement

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 4 — Très élevée |
| **Impact** | 3 — Significatif |
| **Criticité** | **12 — ACTION REQUISE** |
| **Phase** | Phase 0-3 (M0-M24+) — Continu |
| **Responsable** | DSI / Managers / RH |

**Description :** La migration impacte profondément l'organisation : passage de silos fonctionnels à des squads produit autonomes (Conway's Law), responsabilité end-to-end (you build it, you run it), nouvelles compétences requises, on-call. Les équipes habituées au monolithe peuvent résister au changement, ralentir l'adoption ou contourner les nouvelles pratiques.

**Mitigations :**
1. Sponsorship exécutif visible et constant (DSI/CTO)
2. Communication transparente : pourquoi la migration, bénéfices pour les équipes, timeline
3. Champions techniques dans chaque équipe (early adopters, relais de la transformation)
4. Formation comme levier de motivation (nouvelles compétences = attractivité CV)
5. Transition progressive de l'organisation (pas de réorg big bang)
6. Célébration des victoires intermédiaires (chaque extraction réussie)

---

## 5. Risques Business

### RB-01 — Interruption de service bancaire pendant la migration

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 2 — Moyenne |
| **Impact** | 5 — Critique |
| **Criticité** | **10 — ACTION REQUISE** |
| **Phase** | Phase 2-3 (M6-M24) — Extraction des domaines critiques |
| **Responsable** | DSI / SRE / Responsable production |

**Description :** Malgré le Strangler Fig (zero downtime théorique), un bug lors du cutover d'un domaine critique (Paiements, Comptes) peut provoquer une interruption de service. Impact : impossibilité pour les clients d'effectuer des opérations, non-respect du SLA 99,99% (~52 min/an max), sanctions ACPR, atteinte réputationnelle.

**Mitigations :**
1. Canary deployment systématique : 1% → 10% → 50% → 100% du trafic, avec monitoring à chaque palier
2. Rollback automatisé (ArgoCD auto-rollback sur health check failure) < 5 minutes
3. Feature flags pour activer/désactiver le routage vers le nouveau service
4. Tests de charge iso-production avant chaque cutover
5. Fenêtre de cutover planifiée en période de faible activité (nuit, week-end) pour les domaines les plus critiques
6. War room pendant les cutover critiques (SRE + Dev + Ops + métier)

---

### RB-02 — Perte de données financières

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 1 — Faible |
| **Impact** | 5 — Critique |
| **Criticité** | **5 — À SURVEILLER** |
| **Phase** | Phase 1-3 (M0-M24) — Toute la durée de migration |
| **Responsable** | Architecte données / DBA / SRE |

**Description :** Perte de transactions financières pendant le dual-write, le CDC ou le cutover d'une base de données. Impact : écarts comptables, litiges clients, sanctions réglementaires, impossibilité de réconciliation.

**Mitigations :**
1. Backup des bases PostgreSQL avec PITR (Point-in-Time Recovery) — RPO < 1 minute
2. Réplication synchrone PostgreSQL cross-AZ
3. Kafka replication.factor=3, min.insync.replicas=2, acks=all — aucune perte de message
4. Jobs de réconciliation quotidiens entre bases source et cible
5. Procédure de rollback documentée pour chaque phase de migration de données
6. Tests de disaster recovery trimestriels (restauration de backup + replay Kafka)

---

### RB-03 — Interruption des API DSP2 (sanctions réglementaires)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 2 — Moyenne |
| **Impact** | 5 — Critique |
| **Criticité** | **10 — ACTION REQUISE** |
| **Phase** | Phase 2-3 (M6-M24) — Extraction des domaines Comptes/Paiements |
| **Responsable** | Conformité / Architecte API |

**Description :** Les API DSP2 (AISP/PISP) sont réglementairement obligatoires. Toute interruption expose à des sanctions ACPR/BCE. L'extraction des domaines Comptes et Paiements impacte directement ces API.

**Mitigations :**
1. Façade API stable (Kong) : le contrat d'API externe ne change jamais, seul le backend est migré
2. Monitoring spécifique des API DSP2 : disponibilité, latence, taux d'erreur (SLO dédié)
3. Tests de non-régression API automatisés (contract testing avec Pact ou Spring Cloud Contract)
4. Environnement de certification DSP2 dédié (sandbox réglementaire)
5. Plan de communication régulateur en cas d'incident sur les API DSP2

---

### RB-04 — Atteinte réputationnelle (incident visible client)

| Attribut | Valeur |
|----------|--------|
| **Probabilité** | 2 — Moyenne |
| **Impact** | 4 — Majeur |
| **Criticité** | **8 — À SURVEILLER** |
| **Phase** | Phase 2-3 (M6-M24) — Extraction des domaines client-facing |
| **Responsable** | Direction générale / Communication |

**Description :** Un incident visible par les clients (portail indisponible, solde incorrect, virement en retard) pendant la migration peut provoquer une perte de confiance, un bad buzz médiatique et une fuite de clients. Le secteur bancaire est particulièrement sensible à la confiance.

**Mitigations :**
1. Migration transparente pour les clients : aucune communication publique sur la migration technique
2. Canary deployment + rollback rapide (cf. RB-01)
3. Status page interne pour le support client (visibilité sur les migrations en cours)
4. Plan de communication de crise pré-rédigé en cas d'incident majeur
5. Tests utilisateurs (UAT) avant chaque cutover visible

---

## Matrice de Synthèse — Vue d'ensemble

### Risques par criticité décroissante

| Rang | ID | Risque | P | I | Crit. | Catégorie |
|------|-----|--------|---|---|-------|-----------|
| 1 | RT-01 | Incohérence données découpage God Database | 4 | 5 | **20** | Technique |
| 2 | RO-01 | Gap compétences K8s/microservices | 5 | 4 | **20** | Opérationnel |
| 3 | RS-01 | Élargissement périmètre CDE PCI-DSS | 4 | 5 | **20** | Sécurité |
| 4 | RT-03 | Perte logique métier procédures stockées | 4 | 4 | **16** | Technique |
| 5 | RS-02 | Non-conformité DORA risque tiers ICT (AWS) | 4 | 4 | **16** | Sécurité |
| 6 | RT-02 | Transactions distribuées partiellement exécutées | 3 | 5 | **15** | Technique |
| 7 | RS-03 | Surface d'attaque élargie pendant migration | 3 | 5 | **15** | Sécurité |
| 8 | RS-04 | Brèche gestion des secrets pendant transition | 3 | 5 | **15** | Sécurité |
| 9 | RS-05 | Fuite données PII/PCI via flux CDC Kafka | 3 | 5 | **15** | Sécurité |
| 10 | RT-05 | Complexité CDC Debezium en production | 3 | 4 | **12** | Technique |
| 11 | RS-06 | Non-conformité RGPD droit à l'oubli distribué | 3 | 4 | **12** | Sécurité |
| 12 | RS-07 | Tests de résilience DORA insuffisants | 3 | 4 | **12** | Sécurité |
| 13 | RO-02 | Observabilité insuffisante | 3 | 4 | **12** | Opérationnel |
| 14 | RO-03 | Incident management inadapté | 3 | 4 | **12** | Opérationnel |
| 15 | RO-04 | Complexité stack infrastructure | 4 | 3 | **12** | Opérationnel |
| 16 | RP-01 | Dépassement budgétaire | 4 | 3 | **12** | Projet |
| 17 | RP-02 | Dérive du planning | 4 | 3 | **12** | Projet |
| 18 | RP-04 | Dépendances externes non maîtrisées | 3 | 4 | **12** | Projet |
| 19 | RP-05 | Résistance organisationnelle | 4 | 3 | **12** | Projet |
| 20 | RT-06 | Temporal SPOF | 2 | 5 | **10** | Technique |
| 21 | RB-01 | Interruption service bancaire | 2 | 5 | **10** | Business |
| 22 | RB-03 | Interruption API DSP2 | 2 | 5 | **10** | Business |
| 23 | RT-04 | Latence/performance architecture distribuée | 3 | 3 | **9** | Technique |
| 24 | RT-07 | Complexité CQRS sélectif | 3 | 3 | **9** | Technique |
| 25 | RP-03 | Scope creep | 3 | 3 | **9** | Projet |
| 26 | RO-05 | Mises à jour et patches K8s | 3 | 3 | **9** | Opérationnel |
| 27 | RB-04 | Atteinte réputationnelle | 2 | 4 | **8** | Business |
| 28 | RT-08 | Prolifération topics Kafka | 3 | 2 | **6** | Technique |
| 29 | RO-06 | Charge GitLab CI self-hosted | 2 | 3 | **6** | Opérationnel |
| 30 | RB-02 | Perte données financières | 1 | 5 | **5** | Business |

### Répartition par niveau de criticité

| Niveau | Nombre | IDs |
|--------|--------|-----|
| **ACTION IMMÉDIATE (≥16)** | 5 | RT-01, RO-01, RS-01, RT-03, RS-02 |
| **ACTION REQUISE (10-15)** | 14 | RT-02, RT-05, RT-06, RS-03, RS-04, RS-05, RS-06, RS-07, RO-02, RO-03, RO-04, RP-01, RP-02, RP-04, RP-05, RB-01, RB-03 |
| **À SURVEILLER (5-9)** | 8 | RT-04, RT-07, RT-08, RP-03, RO-05, RO-06, RB-02, RB-04 |
| **ACCEPTABLE (≤4)** | 0 | — |

---

## Actions prioritaires (Phase 0 — Prérequis avant migration)

| # | Action | Risques adressés | Responsable | Échéance |
|---|--------|-----------------|-------------|----------|
| 1 | Définir le périmètre CDE PCI-DSS dans l'architecture cible et valider avec le QSA | RS-01 | RSSI / QSA | M0 |
| 2 | Audit contractuel AWS pour conformité DORA Art. 28-30 | RS-02 | Conformité / Juridique | M0 |
| 3 | Plan de formation K8s/microservices/Kafka/DDD (3-6 mois) | RO-01 | DSI / RH | M0 |
| 4 | Cartographie exhaustive des procédures stockées | RT-03 | Tech Lead / Experts métier | M0-M2 |
| 5 | Déployer Vault + migration des secrets | RS-04 | SRE / RSSI | M0-M3 |
| 6 | Déployer la stack observabilité (Prometheus/Loki/Tempo/Grafana) | RO-02 | SRE | M0-M3 |
| 7 | Valider le budget de migration (surcoût 1,5-3x) avec la direction | RP-01 | DSI / FinOps | M0 |
| 8 | PoC complet sur le domaine Notification (premier microservice) | RT-01, RO-01, RO-04 | Équipe pilote | M1-M4 |

---

## Protocole de suivi des risques

| Activité | Fréquence | Responsable |
|----------|-----------|-------------|
| Revue du registre de risques | Bimensuelle | PMO / Architecte solution |
| Mise à jour des scores (probabilité/impact) | Mensuelle | Risk owner de chaque risque |
| Comité de pilotage risques | Mensuelle | DSI + RSSI + Conformité + PMO |
| Tests de résilience DORA | Trimestrielle (game days) + annuelle (tests formels) | SRE / RSSI |
| Audit PCI-DSS de la segmentation K8s | Annuelle | QSA |
| Revue budgétaire FinOps | Mensuelle | FinOps / DSI |
| Revue des dépendances externes | Mensuelle | Architecte intégration |

---

## Sources

- Analyses internes : contexte-metier.md, analyse-existant.md, options-solution.md, options-integration.md, options-securite.md, options-infra.md, options-donnees.md
- PCI DSS v4.0.1 — https://www.pcisecuritystandards.org/document_library/
- DORA (EU) 2022/2554 — https://www.digital-operational-resilience-act.com/
- RGPD (EU) 2016/679
- NIST Risk Management Framework SP 800-37
- Martin Fowler, *Strangler Fig Application*, 2024
