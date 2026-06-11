---
title: "Architecture de données — Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-data-architect"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Architecture de données — Apache Cassandra 5.0 sur RHEL 9

## 1. Résumé exécutif

Cette analyse couvre les sept choix structurants données identifiés pour le déploiement d'Apache Cassandra 5.0 sur un cluster 5+ nœuds RHEL 9 on-premise : stratégie de réplication, niveau de consistance, stratégie de compaction, indexation, partitionnement, snitch et stratégie de purge/TTL. Chaque choix est évalué sur les sept axes obligatoires (sécurité, exploitation, performance, coût, scalabilité, résilience, maintenabilité) avec au moins deux options comparées.

**Contexte données** : il s'agit d'un nouveau projet sans migration, avec des volumes de 1 à 10 To, des nouvelles applications clientes à développer accédant via CQL natif, et des contraintes de conformité RGPD, PCI-DSS et ISO 27001. Le cluster est déployé dans un seul datacenter logique (H-007) sur infrastructure on-premise.

**Constat principal** : les recommandations de production officielles Apache Cassandra 5.0 orientent fortement certains choix (NetworkTopologyStrategy, GossipingPropertyFileSnitch, Murmur3Partitioner). L'analyse identifie néanmoins les alternatives et les trade-offs pour chaque choix, en soulignant les implications sur la conformité réglementaire et l'exploitabilité.

---

## 2. Contexte données

### 2.1 Entités métier et modèle de données

Le modèle de données métier détaillé dépend des applications clientes à développer (Q-005 répondu : nouvelles applications, mais patterns d'accès non définis). À ce stade, le périmètre de l'architecte données se concentre sur les choix de configuration du moteur de stockage Cassandra, indépendamment du modèle logique applicatif.

Cassandra utilise un modèle de données en colonnes larges (wide-column) avec les concepts fondamentaux suivants : keyspace (conteneur avec stratégie de réplication), table (schéma partitionné), partition (unité de distribution basée sur la clé de partition), row (collection de colonnes identifiée par une clé primaire composite) et column (donnée typée). La modélisation Cassandra est query-driven : le modèle physique est dérivé des requêtes applicatives, ce qui impose de connaître les patterns d'accès avant de finaliser les schémas de table.

Les contraintes RGPD et PCI-DSS impliquent que certaines données seront classifiées comme données personnelles ou données de paiement. Cassandra 5.0 offre le Dynamic Data Masking (DDM, CEP-20) pour masquer dynamiquement les données sensibles en fonction des rôles. Cette fonctionnalité est pertinente pour la conformité, mais ne remplace pas le chiffrement at-rest et in-transit, ni les mécanismes de pseudonymisation/anonymisation applicatifs.

### 2.2 Flux de données identifiés

| Flux | Source | Destination | Volume estimé | Fréquence | Protocole |
|------|--------|-------------|---------------|-----------|-----------|
| Écritures applicatives | Applications clientes (nouvelles) | Cluster Cassandra | 1-10 To total | Continue | CQL natif (port 9042) |
| Lectures applicatives | Cluster Cassandra | Applications clientes | Proportionnel aux écritures | Continue | CQL natif (port 9042) |
| Réplication inter-nœuds | Nœud Cassandra | Nœud Cassandra | × RF (facteur de réplication) | Continue, asynchrone | Protocole Gossip + streaming (port 7000/7001) |
| Sauvegarde (snapshots) | Nœuds Cassandra | Stockage de backup | 1-10 To par snapshot complet | Périodique — INCONNU (Q-017) | nodetool snapshot + copie fichiers |
| Monitoring | Nœuds Cassandra | Système de monitoring | Métriques JMX | Continue (scrape) | JMX / Prometheus exporter |

### 2.3 Contraintes données

| ID | Contrainte | Impact sur les données |
|----|-----------|----------------------|
| C-005 | RGPD | Droit à l'oubli, minimisation des données, pseudonymisation, chiffrement, consentement traçable |
| C-006 | PCI-DSS | Chiffrement des données de paiement (at-rest et in-transit), audit logging, rétention des logs, accès restreint |
| C-007 | ISO 27001 | Politique de classification, contrôle d'accès, traçabilité, gestion des incidents données |
| C-008 | Volume 1-10 To | Dimensionnement du cluster, stratégie de compaction, partitionnement |

### 2.4 Données RGPD et PCI-DSS — classification préliminaire

La classification exacte des données dépend du modèle métier applicatif (hors périmètre — exclu du périmètre mission). Les catégories suivantes sont anticipées à titre de vigilance :

| Catégorie | Exemples potentiels | Exigence réglementaire | Mécanismes Cassandra 5.0 applicables |
|-----------|--------------------|-----------------------|--------------------------------------|
| Données personnelles (RGPD) | Identifiants, profils, historique | Droit à l'oubli, portabilité, minimisation | DDM, TTL, DELETE par partition, chiffrement TLS |
| Données de paiement (PCI-DSS) | PAN, CVV, montants | Chiffrement obligatoire, tokenisation, audit trail | Chiffrement at-rest (transparent ou applicatif), audit logging, RBAC |
| Données techniques | Métriques, logs Cassandra, topologie | Rétention opérationnelle | TTL, gc_grace_seconds |

> **Avertissement** : aucune classification de données n'est inventée. Les catégories ci-dessus sont des exemples anticipés qui devront être confirmés par le responsable métier et le RSSI (Q-018).

---

## 3. Choix structurant 1 : Stratégie de réplication

### 3.1 Contexte

La stratégie de réplication définit comment Cassandra distribue les répliques de données sur les nœuds du cluster. Ce choix est fondamental : il impacte directement la disponibilité, la résilience, la performance et le coût de stockage. Pour un cluster de 5+ nœuds avec HA obligatoire (C-004) et conformité RGPD/PCI-DSS, le facteur de réplication (RF) détermine combien de copies de chaque donnée existent.

La documentation officielle Cassandra 5.0 est explicite : « Production clusters should never use SimpleStrategy. Production keyspaces should use the NetworkTopologyStrategy (NTS). » Cette recommandation est motivée par la capacité de NTS à gérer des topologies multi-rack et multi-datacenter, ce qui est essentiel même dans un déploiement single-datacenter pour bénéficier de la conscience des racks et de l'évolution future du cluster.

### 3.2 Option A : NetworkTopologyStrategy avec RF=3

**Description :** Stratégie de réplication recommandée en production. Chaque keyspace définit un facteur de réplication par datacenter. Avec RF=3 sur un cluster de 5 nœuds en single-datacenter, chaque donnée est répliquée sur 3 nœuds distincts, en respectant la distribution par rack si des racks sont configurés.

Le facteur de réplication 3 est le standard de l'industrie Cassandra et représente le meilleur compromis entre disponibilité et coût de stockage. Avec RF=3, le cluster tolère la perte d'un nœud sans aucune perte de données et sans interruption de service lorsque le niveau de consistance est QUORUM ou inférieur. Sur un cluster de 5 nœuds, RF=3 signifie que 60 % de la capacité de stockage brute est consommée par les répliques (3/5 des nœuds portent chaque donnée), ce qui est raisonnable pour des volumes de 1 à 10 To.

En termes de performance réseau, RF=3 génère 2 écritures supplémentaires par mutation (coordinateur + 2 répliques), ce qui est supportable sur un réseau local on-premise à faible latence. Le ratio écriture/lecture est favorable : chaque écriture est amplifiée par 3 mais les lectures en QUORUM ne contactent que 2 nœuds.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | RF=3 offre une redondance suffisante pour protéger contre la perte de données sur panne simple. Compatible RGPD/PCI-DSS — pas de réplique excédentaire augmentant la surface d'exposition. |
| Exploitation | 5/5 | Standard de l'industrie — documentation abondante, runbooks standard. Repair et streaming gérables sur 3 répliques. |
| Performance | 4/5 | 2 écritures réseau supplémentaires par mutation — acceptable en on-premise LAN. Lectures QUORUM sur 2 nœuds. |
| Coût | 4/5 | Stockage ×3 (3-30 To bruts pour 1-10 To utiles). Acceptable pour on-premise avec SSD dédiés (H-006). |
| Scalabilité | 5/5 | NTS permet l'ajout de nœuds sans interruption. RF=3 se redistribue naturellement avec vnodes. |
| Résilience | 4/5 | Tolère la perte de 1 nœud sans perte de données. Avec QUORUM (2/3), le service reste disponible. |
| Maintenabilité | 5/5 | Repair sur 3 répliques est standard et performant. Rolling restart sans impact sur la disponibilité. |

**Avantages :**
- Standard de l'industrie, largement documenté et testé
- Ratio coût/résilience optimal pour un cluster de 5 nœuds
- Compatible avec tous les niveaux de consistance (ONE, QUORUM, ALL)
- Permet l'évolution future vers un multi-datacenter sans reconfiguration de la stratégie

**Inconvénients :**
- Ne tolère qu'un seul nœud indisponible en QUORUM (2 nœuds requis sur 3)
- Sur un cluster de 5 nœuds, une panne de 2 nœuds simultanés rend les données QUORUM indisponibles

**Trade-offs :**
- Compromis résilience/coût : RF=3 est le point d'équilibre. RF plus élevé augmente la résilience mais aussi le coût et la charge réseau.

### 3.3 Option B : NetworkTopologyStrategy avec RF=5

**Description :** Réplication maximale sur un cluster de 5 nœuds — chaque donnée est répliquée sur tous les nœuds. C'est l'équivalent d'un full-mesh de données.

Avec RF=5 sur 5 nœuds, chaque nœud porte l'intégralité des données. Cette configuration maximise la disponibilité en lecture (n'importe quel nœud peut servir n'importe quelle donnée) et tolère la perte de jusqu'à 4 nœuds en CL=ONE. En QUORUM (3/5), le cluster tolère la perte de 2 nœuds.

Cependant, RF=5 a un coût majeur : chaque écriture génère 5 répliques réseau, le stockage est multiplié par 5 (5-50 To bruts pour 1-10 To utiles), et les opérations de repair deviennent significativement plus coûteuses car elles doivent comparer 5 copies de chaque donnée. Pour un cluster on-premise avec SSD dédiés, le coût de stockage peut devenir prohibitif au-delà de quelques To.

De plus, RF=5 sur 5 nœuds signifie que l'ajout d'un 6ème nœud ne redistribue pas les données de manière équitable — il faudrait augmenter le RF ou accepter une asymétrie. Cette configuration est rigide et ne suit pas les best practices de scalabilité horizontale de Cassandra.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 3/5 | Davantage de répliques = surface d'exposition plus large. Chaque nœud contient toutes les données, y compris sensibles. En cas de compromission d'un nœud, toutes les données sont exposées (identique à RF=3, mais plus de points d'accès physiques). |
| Exploitation | 2/5 | Repair 5× plus coûteux en I/O et réseau. Streaming complet à chaque ajout/retrait de nœud. Runbooks non standard (RF=5 rarement déployé). |
| Performance | 3/5 | Lectures très rapides en CL=ONE (tous les nœuds servent toutes les données). Écritures 67% plus coûteuses que RF=3 (5 vs 3 répliques réseau). |
| Coût | 2/5 | Stockage ×5 (5-50 To bruts). Sur 10 To utiles, 50 To de SSD nécessaires — coût on-premise significatif. |
| Scalabilité | 2/5 | RF=nombre de nœuds : pas de scalabilité horizontale. L'ajout d'un nœud n'allège pas la charge par nœud. |
| Résilience | 5/5 | Tolère la perte de 2 nœuds en QUORUM, 4 nœuds en CL=ONE. Maximum de redondance possible. |
| Maintenabilité | 2/5 | Repair complet sur 5 répliques — durée et I/O multiplié. Compaction génère plus de données. Rolling restart long (chaque nœud porte toutes les données). |

**Avantages :**
- Résilience maximale — tolère la perte de 2 nœuds en QUORUM
- Performance de lecture optimale en CL=ONE (tout nœud peut servir toute donnée)
- Simplicité de routage — pas de notion de « bon nœud » pour une partition

**Inconvénients :**
- Coût de stockage ×5 — potentiellement prohibitif pour 10 To utiles
- Écritures amplifiées ×5 — charge réseau et I/O élevée
- Repair et streaming massifs — exploitation complexe
- Pas de scalabilité horizontale réelle : ajout de nœud sans réduction de charge

**Trade-offs :**
- Résilience maximale au détriment du coût et de l'exploitabilité. Justifiable uniquement pour des données critiques à très faible volume.

### 3.4 Option C : SimpleStrategy avec RF=3

**Description :** Stratégie de réplication simplifiée qui ne tient pas compte de la topologie (racks, datacenters). Les répliques sont placées sur les nœuds suivants dans l'anneau de tokens, sans considération de rack.

SimpleStrategy est explicitement déconseillée en production par la documentation officielle Cassandra 5.0 : « Production clusters should never use SimpleStrategy ». Elle est citée ici uniquement pour exhaustivité et pour documenter la raison de son exclusion.

Le problème principal de SimpleStrategy est qu'elle ignore les racks. Sur un cluster de 5 nœuds répartis sur 2 ou 3 racks, SimpleStrategy peut placer 2 ou 3 répliques sur le même rack, annulant la protection contre la perte d'un rack entier. De plus, SimpleStrategy ne permet pas l'évolution vers un multi-datacenter sans recréation complète des keyspaces — une opération destructive en production.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 2/5 | Pas de conscience des racks — répliques potentiellement co-localisées. Non conforme aux recommandations de production. |
| Exploitation | 2/5 | Non recommandée — documentation et support communautaire centrés sur NTS en production. |
| Performance | 4/5 | Identique à NTS en termes de performance pure (même RF). |
| Coût | 4/5 | Identique à NTS avec même RF. |
| Scalabilité | 1/5 | Pas de notion de datacenter — migration vers NTS nécessite recréation des keyspaces. Bloquant pour toute évolution multi-DC. |
| Résilience | 2/5 | Répliques potentiellement sur le même rack — perte d'un rack peut entraîner une perte de données. |
| Maintenabilité | 1/5 | Migration vers NTS est une opération lourde et risquée en production. Dette technique immédiate. |

### 3.5 Recommandation préliminaire

**Option recommandée : Option A — NetworkTopologyStrategy avec RF=3**

`decision_status: proposé`

**Justification :**
1. Recommandation officielle Apache Cassandra 5.0 — source : [Production recommendations](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html)
2. Ratio coût/résilience optimal pour un cluster de 5 nœuds avec 1-10 To
3. Compatible avec l'évolution future vers un multi-datacenter
4. RF=3 est le standard de l'industrie, largement testé et documenté
5. Exploitation et repair gérables avec 3 répliques

**Conditions de validation :** confirmer la topologie de racks (H-007, Q-015) pour valider la distribution des répliques.

**Réversibilité :** le passage de RF=3 à RF=5 est possible via `ALTER KEYSPACE` suivi d'un repair complet. L'opération inverse (RF=5 → RF=3) est également réalisable mais nécessite un cleanup pour libérer l'espace.

---

## 4. Choix structurant 2 : Niveau de consistance

### 4.1 Contexte

Le niveau de consistance (Consistency Level, CL) définit le nombre de répliques qui doivent répondre positivement pour qu'une opération de lecture ou d'écriture soit considérée comme réussie. Ce choix impacte directement le compromis entre cohérence des données, performance (latence) et disponibilité. Avec RF=3 (recommandation du choix 1), les niveaux de consistance pertinents sont ONE (1 réplique), QUORUM (2 répliques), LOCAL_QUORUM (quorum dans le datacenter local) et ALL (3 répliques).

Ce choix est particulièrement sensible dans un contexte RGPD/PCI-DSS : les données de paiement et les données personnelles exigent une cohérence forte pour éviter les lectures de données obsolètes ou les pertes silencieuses.

### 4.2 Option A : QUORUM (lectures et écritures)

**Description :** QUORUM exige la réponse de la majorité des répliques (⌊RF/2⌋+1). Avec RF=3, QUORUM = 2 répliques. En combinant QUORUM en lecture et en écriture, on obtient la **cohérence forte (strong consistency)** car R + W > RF (2 + 2 > 3), ce qui garantit qu'une lecture retourne toujours la dernière écriture.

La cohérence forte QUORUM/QUORUM est le standard recommandé pour les workloads qui exigent l'intégrité des données, ce qui est le cas pour les données de paiement (PCI-DSS) et les données personnelles (RGPD). Chaque lecture contacte 2 des 3 répliques, et la réponse la plus récente (par timestamp) est retournée. En écriture, 2 des 3 répliques doivent confirmer la persistance avant le retour au client.

Cette configuration tolère la perte d'un nœud : avec 1 nœud indisponible sur 3, les 2 restants satisfont encore le QUORUM. Cependant, la perte de 2 nœuds rend les données indisponibles (1 < QUORUM).

La latence d'une opération QUORUM est déterminée par le 2ème nœud le plus rapide (P50 du couple de répliques). En réseau local on-premise, cette latence est typiquement de l'ordre de 1-5 ms pour les lectures simples par clé de partition, ce qui est acceptable pour la plupart des applications transactionnelles.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/5 | Cohérence forte — conforme RGPD/PCI-DSS. Pas de lecture de données obsolètes. |
| Exploitation | 4/5 | Standard, bien documenté. Monitoring de la latence QUORUM via métriques Cassandra. |
| Performance | 3/5 | Latence déterminée par le 2ème nœud le plus rapide. ~1-5 ms en LAN. Plus lent que CL=ONE. |
| Coût | 4/5 | Pas de surcoût par rapport à CL=ONE en infrastructure. |
| Scalabilité | 4/5 | QUORUM scale avec le nombre de nœuds. Performance stable en ajoutant des nœuds. |
| Résilience | 4/5 | Tolère 1 nœud indisponible sur 3. Service maintenu avec 2 nœuds actifs. |
| Maintenabilité | 4/5 | Repair standard. Read repair automatique renforce la cohérence. |

### 4.3 Option B : LOCAL_QUORUM (lectures et écritures)

**Description :** LOCAL_QUORUM est le quorum restreint au datacenter local. Dans un déploiement single-datacenter (H-007), LOCAL_QUORUM est fonctionnellement identique à QUORUM.

La distinction entre QUORUM et LOCAL_QUORUM devient significative uniquement en multi-datacenter : QUORUM attend la majorité globale (incluant les répliques des autres DC), tandis que LOCAL_QUORUM n'attend que la majorité dans le DC local. Pour un déploiement single-DC, les deux sont équivalents en termes de comportement, de latence et de tolérance aux pannes.

L'intérêt de configurer LOCAL_QUORUM dès le départ est l'anticipation d'une éventuelle extension multi-DC. Si le cluster évolue vers un second datacenter pour le DR ou la géo-distribution, LOCAL_QUORUM continuera à fonctionner correctement sans modification applicative, tandis que QUORUM devra être réévalué car il inclurait les répliques du DC distant, augmentant la latence.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/5 | Identique à QUORUM en single-DC. Cohérence forte locale. |
| Exploitation | 5/5 | Identique à QUORUM en single-DC. Prépare l'évolution multi-DC. |
| Performance | 3/5 | Identique à QUORUM en single-DC (~1-5 ms LAN). |
| Coût | 4/5 | Identique à QUORUM. Pas de surcoût. |
| Scalabilité | 5/5 | Meilleure préparation au multi-DC que QUORUM global. |
| Résilience | 4/5 | Identique à QUORUM en single-DC. En multi-DC, isolation des pannes inter-DC. |
| Maintenabilité | 5/5 | Pas de changement applicatif lors de l'ajout d'un DC. |

### 4.4 Option C : ONE (lectures) / QUORUM (écritures)

**Description :** Lectures en CL=ONE (1 réplique suffit) et écritures en CL=QUORUM (2 répliques). Cette configuration est **éventuellement cohérente** : R + W = 1 + 2 = 3 = RF, ce qui ne garantit pas la cohérence forte car la lecture peut toucher un nœud n'ayant pas encore reçu la dernière écriture.

Cette configuration offre les meilleures performances en lecture (latence minimale, débit maximal) au prix d'une cohérence plus faible. Elle est adaptée aux workloads read-heavy où la lecture de données légèrement obsolètes est tolérable (cache, analytics, contenu non transactionnel). Le read repair asynchrone finit par propager les mises à jour, mais la fenêtre d'incohérence est non déterministe.

Pour les données de paiement (PCI-DSS) ou les données personnelles soumises au droit à l'oubli (RGPD), CL=ONE en lecture présente un risque : une donnée supprimée pourrait encore être lue sur un nœud n'ayant pas encore reçu le tombstone de suppression.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 2/5 | Cohérence éventuelle — risque de lecture de données obsolètes ou supprimées. Non conforme pour données RGPD/PCI-DSS sensibles. |
| Exploitation | 3/5 | Simple à configurer. Monitoring du read repair nécessaire. |
| Performance | 5/5 | Latence de lecture minimale — 1 seul nœud contacté. Débit maximal. |
| Coût | 4/5 | Pas de surcoût infrastructure. |
| Scalabilité | 5/5 | Meilleure performance de lecture avec ajout de nœuds. |
| Résilience | 5/5 | Tolère la perte de 2 nœuds en lecture (1 seul requis). Disponibilité maximale. |
| Maintenabilité | 3/5 | Read repair asynchrone à monitorer. Fenêtre d'incohérence à documenter pour les équipes. |

### 4.5 Option D : ALL (lectures et écritures)

**Description :** Toutes les répliques doivent répondre. Avec RF=3, les 3 nœuds doivent confirmer chaque opération.

CL=ALL offre la cohérence la plus forte possible : chaque lecture et chaque écriture impliquent toutes les répliques. Cependant, cette configuration réduit la disponibilité à zéro tolérance aux pannes : la perte d'un seul nœud rend toutes les données indisponibles. C'est le contraire de la philosophie Cassandra (disponibilité > cohérence). CL=ALL est incompatible avec l'exigence de haute disponibilité (C-004).

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/5 | Cohérence la plus forte possible. |
| Exploitation | 1/5 | Toute indisponibilité d'un nœud bloque le service. Opérations de maintenance impossibles sans interruption. |
| Performance | 1/5 | Latence = nœud le plus lent. Débit limité par le nœud le plus chargé. |
| Coût | 4/5 | Pas de surcoût infrastructure. |
| Scalabilité | 1/5 | Chaque nœud ajouté augmente la probabilité d'indisponibilité et la latence. |
| Résilience | 1/5 | Aucune tolérance aux pannes. **Incompatible avec C-004 (HA obligatoire).** |
| Maintenabilité | 1/5 | Rolling restart impossible — chaque nœud arrêté bloque le cluster. |

### 4.6 Recommandation préliminaire

**Option recommandée : Option B — LOCAL_QUORUM (lectures et écritures)**

`decision_status: proposé`

**Justification :**
1. Cohérence forte garantie (R + W > RF) — conforme RGPD et PCI-DSS
2. Fonctionnellement identique à QUORUM en single-DC, mais prépare l'évolution multi-DC sans changement applicatif
3. Tolère la perte d'un nœud — conforme HA (C-004)
4. Latence acceptable en LAN on-premise (~1-5 ms)
5. Option C (CL=ONE en lecture) recommandée **uniquement** pour les keyspaces contenant des données non sensibles et non soumises à RGPD/PCI-DSS, à condition de documenter la fenêtre d'incohérence

**Condition de validation :** confirmer la classification des données par keyspace pour déterminer si un CL différencié est justifié (Q-018).

**Réversibilité :** le niveau de consistance est configurable par requête côté client (driver CQL). Le changement est immédiat et sans impact sur les données stockées. Réversibilité totale.

---

## 5. Choix structurant 3 : Stratégie de compaction

### 5.1 Contexte

La compaction est le processus par lequel Cassandra fusionne les SSTables (fichiers de données immuables sur disque) pour éliminer les données obsolètes, les tombstones et les versions dupliquées. Le choix de la stratégie de compaction impacte directement les performances de lecture et d'écriture, l'utilisation du disque, la latence et les I/O. Cassandra 5.0 introduit la Unified Compaction Strategy (UCS, CEP-26) qui vise à remplacer les stratégies historiques.

La documentation officielle Cassandra 5.0 liste quatre stratégies : UCS (nouvelle), STCS, LCS et TWCS. Chaque stratégie est optimisée pour un type de workload différent. Le choix dépend du ratio lecture/écriture, de la taille des données, de la fréquence des mises à jour et des contraintes d'espace disque.

### 5.2 Option A : Unified Compaction Strategy (UCS) — Nouvelle 5.0

**Description :** UCS (CEP-26) est la nouvelle stratégie de compaction introduite dans Cassandra 5.0. Elle unifie les comportements de STCS, LCS et TWCS dans une seule stratégie configurable par un paramètre de « densité cible » (target density). UCS ajuste automatiquement son comportement entre tiering (comme STCS) et leveling (comme LCS) en fonction de la charge de travail.

L'avantage principal d'UCS est sa capacité à s'adapter dynamiquement au workload sans nécessiter de changement de stratégie. Le paramètre `scaling_parameters` contrôle le comportement : des valeurs positives favorisent le tiering (optimisé pour l'écriture), des valeurs négatives favorisent le leveling (optimisé pour la lecture), et la valeur par défaut `T4` offre un comportement intermédiaire. UCS gère également les données time-series via un paramètre `base_shard_count` qui remplace TWCS pour ces cas d'usage.

UCS est conçue pour réduire l'amplification d'écriture par rapport à LCS et réduire l'amplification d'espace par rapport à STCS, en offrant un point de compromis configurable. Cependant, UCS est une fonctionnalité nouvelle dans Cassandra 5.0, avec un historique de production limité comparé aux stratégies classiques. Les retours d'expérience à grande échelle sont encore en cours d'accumulation dans la communauté.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Pas d'impact spécifique sur la sécurité. Compaction standard des tombstones (purge des données supprimées). |
| Exploitation | 3/5 | Nouvelle stratégie — retours d'expérience limités. Monitoring de la densité cible à mettre en place. Documentation encore en maturation. |
| Performance | 5/5 | Adaptative : optimise automatiquement le ratio lecture/écriture. Réduit l'amplification d'écriture par rapport à LCS. |
| Coût | 4/5 | Réduit l'espace disque temporaire nécessaire par rapport à STCS. Overhead disque contrôlable via `scaling_parameters`. |
| Scalabilité | 5/5 | Conçue pour les clusters à grande échelle. Adaptative à la croissance des données. |
| Résilience | 4/5 | Compaction plus prévisible. Moins de risque de compaction storms (surcharge I/O). |
| Maintenabilité | 3/5 | Paramétrage unifié mais nouveau — courbe d'apprentissage. Moins de communauté et de guides de tuning que STCS/LCS. |

### 5.3 Option B : Size-Tiered Compaction Strategy (STCS)

**Description :** STCS est la stratégie par défaut historique de Cassandra. Elle regroupe les SSTables de taille similaire et les fusionne lorsque le nombre de SSTables dans un même « tier » atteint un seuil (par défaut 4). STCS est optimisée pour les workloads write-heavy.

STCS est la stratégie la plus ancienne, la mieux documentée et la plus éprouvée en production. Elle offre le débit d'écriture le plus élevé car elle minimise l'amplification d'écriture (chaque donnée est réécrite peu de fois). Cependant, STCS a un inconvénient majeur : elle nécessite temporairement jusqu'à 50 % d'espace disque supplémentaire lors des compactions (car l'ancienne et la nouvelle SSTable coexistent brièvement). Sur un cluster de 10 To avec RF=3, cela peut nécessiter jusqu'à 15 To d'espace temporaire par nœud.

En lecture, STCS peut être lente car une même partition peut être répartie sur de nombreuses SSTables, nécessitant des merge reads. Pour des volumes de 1-10 To, cet impact est modéré mais perceptible sur les lectures à faible latence.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Pas d'impact spécifique. Tombstones purgées lors des compactions. |
| Exploitation | 5/5 | Stratégie la mieux documentée. Runbooks abondants. Comportement prévisible et bien compris. |
| Performance | 4/5 (écriture) / 3/5 (lecture) | Excellent débit d'écriture. Lectures plus lentes sur partitions réparties sur plusieurs SSTables. |
| Coût | 3/5 | Nécessite ~50 % d'espace disque supplémentaire temporaire. Coûteux en stockage on-premise. |
| Scalabilité | 4/5 | Scale bien en écriture. Compaction proportionnelle à la taille des données. |
| Résilience | 3/5 | Risque de compaction storms si le cluster est sous-dimensionné en I/O. |
| Maintenabilité | 5/5 | Comportement très bien compris. Tuning documenté (`min_threshold`, `max_threshold`). |

### 5.4 Option C : Leveled Compaction Strategy (LCS)

**Description :** LCS organise les SSTables en niveaux (levels), chaque niveau contenant des SSTables de taille fixe (~160 MB par défaut). Chaque niveau contient 10× plus de données que le précédent. LCS garantit qu'une clé est présente dans au plus 1 SSTable par niveau, offrant des lectures rapides et prévisibles.

LCS est optimisée pour les workloads read-heavy car elle minimise le nombre de SSTables à lire pour une partition. La latence de lecture est prévisible et faible. Cependant, LCS a une amplification d'écriture élevée : chaque donnée est réécrite de nombreuses fois en traversant les niveaux. Sur un cluster write-heavy, LCS peut surcharger les I/O disque et le CPU.

L'avantage de LCS en termes d'espace disque est qu'elle ne nécessite que ~10 % d'espace supplémentaire temporaire (vs 50 % pour STCS), ce qui est favorable pour les déploiements on-premise avec stockage limité.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Pas d'impact spécifique. Tombstones purgées plus agressivement (chaque compaction élimine les obsolètes). |
| Exploitation | 4/5 | Bien documentée. Monitoring des niveaux via nodetool. Compaction continue en arrière-plan. |
| Performance | 5/5 (lecture) / 2/5 (écriture) | Latence de lecture excellente et prévisible. Amplification d'écriture élevée — débit d'écriture réduit. |
| Coût | 4/5 | Overhead disque ~10 % seulement. Mais I/O CPU plus élevées. |
| Scalabilité | 3/5 | Amplification d'écriture augmente avec le volume. Peut devenir un goulot d'étranglement sur gros volumes. |
| Résilience | 4/5 | Compaction prévisible, moins de storms. Tombstones éliminées rapidement. |
| Maintenabilité | 4/5 | Comportement bien compris. Paramètre principal : `sstable_size_in_mb`. |

### 5.5 Option D : Time Window Compaction Strategy (TWCS)

**Description :** TWCS organise les SSTables par fenêtres temporelles. Elle est conçue pour les données time-series où les écritures sont ordonnées chronologiquement et les données anciennes expirent par TTL. TWCS ne compacte pas les SSTables de fenêtres temporelles différentes, ce qui élimine l'amplification d'écriture pour les données historiques.

TWCS est très efficace pour les keyspaces de logs, métriques ou événements horodatés qui expirent après une durée définie. Elle est inadaptée pour les données transactionnelles classiques avec mises à jour fréquentes hors fenêtre temporelle ou suppressions arbitraires.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 3/5 | Suppression par expiration TTL — le droit à l'oubli RGPD par DELETE arbitraire est problématique (tombstones cross-window). |
| Exploitation | 3/5 | Simple pour time-series. Complexe si mélange de données time-series et transactionnelles. |
| Performance | 5/5 (time-series) / 2/5 (transactionnel) | Excellente pour l'écriture et la lecture séquentielle chronologique. Inadaptée pour les accès aléatoires. |
| Coût | 5/5 | Overhead disque minimal. Pas de réécriture des données historiques. |
| Scalabilité | 4/5 | Scale très bien pour les données à croissance linéaire temporelle. |
| Résilience | 3/5 | Les tombstones inter-fenêtres ne sont pas compactées — risque de tombstone accumulation si suppressions fréquentes. |
| Maintenabilité | 3/5 | Paramètre `compaction_window_size` à ajuster soigneusement. Comportement inattendu si suppressions ou mises à jour cross-window. |

### 5.6 Recommandation préliminaire

**Option recommandée : Option A — Unified Compaction Strategy (UCS) avec fallback sur Option B (STCS) si instabilité constatée**

`decision_status: proposé`

**Justification :**
1. UCS est la stratégie native de Cassandra 5.0, conçue pour être le successeur universel — source : [CEP-26](https://cwiki.apache.org/confluence/display/CASSANDRA/CEP-26%3A+Unified+Compaction+Strategy)
2. Adaptative au workload — pas de lock-in sur une stratégie write-heavy ou read-heavy
3. Réduction de l'amplification d'écriture et de l'overhead disque par rapport aux stratégies classiques
4. Pour un nouveau projet (pas de données existantes), UCS peut être adoptée dès le jour 1
5. STCS reste le fallback éprouvé si UCS présente des instabilités

**Réserve :** UCS est une fonctionnalité nouvelle avec un historique de production plus limité que STCS/LCS. Prévoir des tests de charge (cassandra-stress) avant la mise en production pour valider le comportement UCS avec le profil de données réel.

**Recommandation complémentaire :** TWCS (Option D) recommandée pour les keyspaces dédiés aux données time-series (logs, métriques) avec TTL, en complément d'UCS pour les données transactionnelles.

**Réversibilité :** le changement de stratégie de compaction est réalisable via `ALTER TABLE … WITH compaction = {…}`. L'ancienne stratégie reste active jusqu'à ce que les SSTables soient recompactées. Réversibilité totale mais avec une période de transition I/O-intensive.

---

## 6. Choix structurant 4 : Indexation

### 6.1 Contexte

L'indexation dans Cassandra permet de requêter des données sur des colonnes autres que la clé de partition. Cassandra 5.0 introduit les Storage Attached Indexes (SAI, CEP-7) qui remplacent les index secondaires classiques (2i) comme méthode d'indexation recommandée. Les vues matérialisées sont une alternative mais restent marquées comme expérimentales.

Le modèle Cassandra est query-driven : idéalement, chaque requête utilise la clé de partition comme filtre principal. Les index sont un compromis : ils permettent des requêtes flexibles au prix de performances dégradées sur les grands datasets par rapport aux requêtes par clé de partition. Le choix d'indexation dépend des patterns d'accès applicatifs, qui ne sont pas encore définis (nouvelles applications à développer).

### 6.2 Option A : Storage Attached Index (SAI) — Nouveau 5.0

**Description :** SAI (CEP-7) est le nouveau système d'indexation de Cassandra 5.0. Il s'intègre directement au moteur de stockage : les index sont attachés aux SSTables et streamés avec elles lors des opérations de bootstrap et de décommissionnement (zero-copy streaming). SAI supporte les requêtes AND/OR, les ranges numériques, l'égalité sur les types texte, les collections et les embeddings vectoriels.

SAI offre des avantages significatifs par rapport aux index secondaires classiques (2i) : utilisation disque nettement réduite, pas d'amplification d'écriture excessive, pas de penalties sur les suppressions fréquentes, compatibilité avec le zero-copy streaming (ZCS), et performance de lecture au moins égale aux autres méthodes d'indexation. SAI partage les composants d'index entre plusieurs index sur la même table, ce qui réduit l'overhead.

SAI est recommandé par la documentation officielle comme le mécanisme d'indexation principal pour Cassandra 5.0. Il ne remplace cependant pas la modélisation query-driven : les requêtes par clé de partition restent les plus performantes. SAI est un complément pour les requêtes secondaires (filtrage, recherche, analytics léger).

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Index respectent le RBAC Cassandra. Pas de fuite de données via les index. Compatible DDM. |
| Exploitation | 4/5 | Intégré au moteur de stockage — pas de rebuild séparé. Métriques de monitoring dédiées. ZCS simplifie le streaming. |
| Performance | 4/5 | Performance supérieure aux 2i. Optimisé pour les ranges numériques et l'égalité texte. Toutefois, toujours plus lent qu'une requête par clé de partition. |
| Coût | 5/5 | Utilisation disque significativement réduite par rapport aux 2i. Pas de SSTable d'index séparée. |
| Scalabilité | 5/5 | ZCS natif — scale avec le cluster sans overhead de rebuild. Multiple index par table efficaces. |
| Résilience | 4/5 | Index attachés aux SSTables — pas de perte d'index indépendante des données. Rebuild automatique si nécessaire. |
| Maintenabilité | 4/5 | Nouvelle fonctionnalité mais intégrée nativement. Syntax CQL standard `CREATE CUSTOM INDEX … USING 'StorageAttachedIndex'`. |

### 6.3 Option B : Index secondaire classique (2i)

**Description :** Les index secondaires classiques (2i) sont le mécanisme d'indexation historique de Cassandra. Ils créent une table d'index cachée sur chaque nœud, mappant les valeurs indexées vers les clés de partition. Les 2i sont locaux à chaque nœud (pas de partition de l'index), ce qui signifie que chaque nœud doit être interrogé pour résoudre une requête indexée (scatter-gather).

Les 2i sont bien documentés et compris, mais souffrent de limitations connues : performance dégradée sur les colonnes à haute cardinalité, overhead d'écriture (table d'index séparée), et scatter-gather sur tous les nœuds pour chaque requête indexée. De plus, les 2i ne sont pas compatibles avec le zero-copy streaming : les index doivent être reconstruits après un bootstrap ou un décommissionnement.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | RBAC appliqué. Table d'index cachée mais accessible internement. |
| Exploitation | 3/5 | Rebuild nécessaire après bootstrap/streaming. Monitoring de la taille des tables d'index. |
| Performance | 2/5 | Scatter-gather sur tous les nœuds. Dégradation linéaire avec la taille du cluster. Haute cardinalité problématique. |
| Coût | 2/5 | Table d'index séparée par nœud — stockage doublé pour les colonnes indexées. |
| Scalabilité | 2/5 | Scatter-gather sur tous les nœuds — latence augmente avec le nombre de nœuds. |
| Résilience | 3/5 | Rebuild nécessaire après incident de streaming. Risque d'incohérence index/données. |
| Maintenabilité | 3/5 | Bien documenté mais considéré comme legacy depuis Cassandra 5.0. `CREATE INDEX` standard. |

### 6.4 Option C : Vues matérialisées

**Description :** Les vues matérialisées créent automatiquement une table dénormalisée maintenue par Cassandra lorsque la table source est mise à jour. Elles permettent de requêter les données avec une clé de partition différente de la table source.

Les vues matérialisées sont marquées **expérimentales** dans Cassandra 5.0. Elles présentent des problèmes connus de cohérence entre la table source et la vue, et des problèmes de performance lors des mises à jour lourdes. Leur utilisation en production est déconseillée par la communauté Cassandra pour les workloads critiques.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 3/5 | Données dupliquées dans la vue — surface d'exposition augmentée. RBAC applicable. |
| Exploitation | 1/5 | Expérimental — bugs de cohérence documentés. Repair des vues complexe. |
| Performance | 3/5 | Lectures rapides (table dédiée). Écritures doublées (source + vue). |
| Coût | 2/5 | Stockage doublé (données + vue matérialisée). |
| Scalabilité | 2/5 | Overhead d'écriture croissant. Repair de la vue non trivial à grande échelle. |
| Résilience | 1/5 | Risque d'incohérence source/vue documenté et non résolu. **Expérimental.** |
| Maintenabilité | 1/5 | Statut expérimental — pas de garantie de stabilité entre versions. |

### 6.5 Option D : Pas d'index (modélisation query-driven pure)

**Description :** Approche de modélisation Cassandra native : chaque requête est servie par une table dédiée dont la clé de partition correspond au filtre principal. Pas d'index secondaire, pas de vue matérialisée. La dénormalisation est gérée au niveau applicatif.

Cette approche offre les meilleures performances car chaque requête touche une seule partition. Elle impose cependant une modélisation rigoureuse et une gestion applicative de la dénormalisation (écriture multiple dans plusieurs tables pour chaque mutation). Pour de nouvelles applications à développer, cette approche est parfaitement viable si les patterns d'accès sont connus à l'avance.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/5 | Pas de structure additionnelle. RBAC par table. |
| Exploitation | 5/5 | Pas d'index à gérer, pas de rebuild. Monitoring standard des tables. |
| Performance | 5/5 | Performance maximale — chaque requête touche une seule partition. |
| Coût | 3/5 | Dénormalisation = duplication de données. Mais pas d'overhead d'index. |
| Scalabilité | 5/5 | Scale linéairement — pas d'overhead d'index. |
| Résilience | 5/5 | Pas de dépendance à un mécanisme d'index. |
| Maintenabilité | 3/5 | Modélisation complexe — nécessite discipline de dénormalisation. Évolution du schéma plus rigide. |

### 6.6 Recommandation préliminaire

**Option recommandée : Option D (modélisation query-driven) en principal, avec Option A (SAI) pour les requêtes secondaires non couvertes par la clé de partition**

`decision_status: proposé`

**Justification :**
1. La modélisation query-driven est la best practice Cassandra fondamentale — source : [Data Modeling documentation](https://cassandra.apache.org/doc/5.0/cassandra/developing/data-modeling/index.html)
2. SAI est le mécanisme d'indexation recommandé par Cassandra 5.0 pour les requêtes secondaires — source : [SAI concepts](https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/indexing/sai/sai-concepts.html)
3. Les vues matérialisées (Option C) sont exclues en raison de leur statut expérimental
4. Les 2i (Option B) sont considérés legacy depuis l'introduction de SAI
5. L'approche hybride (D + A) offre le meilleur compromis performance/flexibilité

**Condition de validation :** les patterns d'accès applicatifs doivent être définis avant de choisir les colonnes à indexer via SAI (Q-019).

**Réversibilité :** les index SAI peuvent être créés et supprimés à chaud via CQL (`CREATE`/`DROP INDEX`). La modélisation query-driven ne nécessite pas de réversibilité (c'est l'approche par défaut).

---

## 7. Choix structurant 5 : Partitionnement

### 7.1 Contexte

Le partitioner détermine comment Cassandra distribue les données sur les nœuds du cluster en calculant un hash de la clé de partition. Ce choix est fondamental et **irréversible** : changer de partitioner après le déploiement initial nécessite une migration complète des données (rewrite de toutes les SSTables).

### 7.2 Option A : Murmur3Partitioner (défaut)

**Description :** Murmur3Partitioner est le partitioner par défaut de Cassandra depuis la version 1.2. Il utilise la fonction de hachage MurmurHash3 pour distribuer uniformément les données sur l'anneau de tokens. MurmurHash3 produit un hash 64-bit sur la plage [-2^63, 2^63-1].

Murmur3Partitioner offre une distribution uniforme des données prouvée par des analyses statistiques. Il est utilisé par la quasi-totalité des déploiements Cassandra en production. Tous les outils, drivers, et la documentation sont conçus pour fonctionner avec Murmur3. SAI est explicitement conçu pour Murmur3Partitioner (la documentation SAI mentionne : « SAI supports the Murmur3Partitioner »).

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Hash non cryptographique mais distribution uniforme — pas de hot spots prévisibles. |
| Exploitation | 5/5 | Défaut — tous les outils, docs et runbooks sont conçus pour Murmur3. |
| Performance | 5/5 | Distribution uniforme optimale. Hash rapide (non cryptographique). |
| Coût | 5/5 | Pas de surcoût. Distribution équilibrée = utilisation uniforme du stockage. |
| Scalabilité | 5/5 | Distribution uniforme avec vnodes. Ajout de nœuds équilibré. |
| Résilience | 5/5 | Pas de hot spots — charge répartie uniformément. Pas de nœud surchargé. |
| Maintenabilité | 5/5 | Standard. Pas de configuration spécifique. Compatible SAI. |

### 7.3 Option B : RandomPartitioner

**Description :** RandomPartitioner utilise MD5 pour calculer le hash de la clé de partition. Il produit un hash 128-bit sur la plage [0, 2^127-1]. RandomPartitioner était le partitioner par défaut avant Cassandra 1.2 et est considéré legacy.

RandomPartitioner offre également une distribution uniforme mais avec un hash plus lent (MD5 vs MurmurHash3). MD5 est cryptographiquement plus coûteux sans apporter d'avantage fonctionnel pour le partitionnement. RandomPartitioner est maintenu pour la compatibilité ascendante mais n'est pas recommandé pour les nouveaux déploiements.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | MD5 — hash cryptographique mais obsolète pour la cryptographie. Pas de bénéfice sécurité pour le partitionnement. |
| Exploitation | 2/5 | Legacy — documentation et outils optimisés pour Murmur3. Moins de support communautaire. |
| Performance | 3/5 | MD5 plus lent que MurmurHash3 (~30% de CPU en plus par hash). Impact sur les écritures à haut débit. |
| Coût | 4/5 | Distribution uniforme. Léger surcoût CPU. |
| Scalabilité | 4/5 | Distribution uniforme mais plage de tokens 128-bit moins intuitive pour l'allocation manuelle. |
| Résilience | 4/5 | Distribution uniforme. Pas de hot spots. |
| Maintenabilité | 2/5 | Legacy — risque de dépréciation future. Documentation centrée sur Murmur3. Incompatible SAI. |

### 7.4 Recommandation préliminaire

**Option recommandée : Option A — Murmur3Partitioner**

`decision_status: proposé`

**Justification :**
1. Partitioner par défaut depuis Cassandra 1.2, standard de l'industrie
2. Explicitement supporté par SAI (pré-requis pour l'indexation SAI)
3. Hash plus rapide que MD5 (RandomPartitioner)
4. Tous les outils, drivers et documentation sont conçus pour Murmur3
5. RandomPartitioner est legacy et risque la dépréciation

**Réversibilité :** **AUCUNE**. Le changement de partitioner nécessite une migration complète des données (dump + rechargement). Ce choix est irréversible une fois les données écrites. Pour un nouveau projet, ce n'est pas un problème car il n'y a pas de données existantes.

---

## 8. Choix structurant 6 : Snitch

### 8.1 Contexte

Le snitch informe Cassandra de la topologie réseau (datacenters et racks) pour deux objectifs : router les requêtes vers les nœuds les plus proches (performance) et distribuer les répliques sur différents racks pour éviter les pannes corrélées (résilience). La documentation officielle Cassandra 5.0 recommande : « GossipingPropertyFileSnitch should be your go-to snitch for production use » et « Correctly configuring or changing racks after a cluster has been provisioned is an unsupported process. »

Ce choix est semi-irréversible : le changement de snitch est possible mais le changement de topologie de racks ne l'est pas.

### 8.2 Option A : GossipingPropertyFileSnitch

**Description :** GossipingPropertyFileSnitch (GPFS) définit le datacenter et le rack du nœud local dans le fichier `cassandra-rackdc.properties`, puis propage cette information aux autres nœuds via le protocole Gossip. C'est le snitch recommandé en production pour les déploiements on-premise.

GPFS est flexible : chaque nœud connaît uniquement sa propre topologie et la propage automatiquement. Aucun fichier centralisé à maintenir. En cas d'ajout de nœud, il suffit de configurer son `cassandra-rackdc.properties` et de démarrer — les autres nœuds découvrent automatiquement sa topologie via Gossip.

GPFS est compatible avec `cassandra-topology.properties` en fallback, ce qui facilite la migration depuis PropertyFileSnitch. Le dynamic snitch intégré à Cassandra (qui monitore les latences en temps réel) s'applique en complément de GPFS pour optimiser le routage des lectures.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Topologie propagée via Gossip (protocole interne, non exposé aux clients). |
| Exploitation | 5/5 | Recommandation officielle. Configuration simple par fichier local. Pas de fichier centralisé à maintenir. |
| Performance | 5/5 | Dynamic snitch intégré optimise le routage vers les nœuds les plus rapides. |
| Coût | 5/5 | Pas de surcoût. Configuration fichier simple. |
| Scalabilité | 5/5 | Gossip scale avec le cluster. Ajout de nœuds transparent. |
| Résilience | 5/5 | Conscience des racks — répliques distribuées sur différents racks. |
| Maintenabilité | 5/5 | Fichier local par nœud — pas de SPOF de configuration. |

### 8.3 Option B : PropertyFileSnitch

**Description :** PropertyFileSnitch utilise un fichier `cassandra-topology.properties` centralisé qui liste la topologie (rack et datacenter) de tous les nœuds du cluster par adresse IP. Ce fichier doit être identique sur tous les nœuds et mis à jour manuellement à chaque changement de topologie.

Le problème principal de PropertyFileSnitch est la maintenance du fichier centralisé : chaque ajout, retrait ou changement d'IP d'un nœud nécessite la mise à jour du fichier sur tous les nœuds du cluster. Cette opération est source d'erreurs et de drift de configuration.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 3/5 | Topologie en fichier texte sur tous les nœuds — exposée si accès au fichier. |
| Exploitation | 2/5 | Fichier centralisé à maintenir manuellement sur tous les nœuds. Risque de drift. |
| Performance | 4/5 | Topologie statique — pas de latence Gossip pour la découverte. Mais pas de dynamic snitch natif. |
| Coût | 3/5 | Coût de maintenance du fichier centralisé. Automatisation nécessaire (Ansible, etc.). |
| Scalabilité | 2/5 | Le fichier doit être mis à jour sur tous les nœuds à chaque changement topologique. |
| Résilience | 4/5 | Conscience des racks. Mais drift de configuration = risque de routage incorrect. |
| Maintenabilité | 2/5 | Maintenance manuelle du fichier — source d'erreurs en production. |

### 8.4 Option C : SimpleSnitch

**Description :** SimpleSnitch ne tient pas compte de la topologie réseau. Tous les nœuds sont considérés comme étant dans le même datacenter et le même rack. Il est conçu uniquement pour les déploiements single-datacenter de développement ou de test.

SimpleSnitch est explicitement incompatible avec NetworkTopologyStrategy (recommandation du choix 1) car il ne fournit pas d'information de datacenter/rack. Il est cité ici uniquement pour exhaustivité.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 1/5 | Pas de conscience des racks — répliques potentiellement co-localisées. |
| Exploitation | 1/5 | Incompatible avec NTS. Uniquement pour développement/test. |
| Performance | 3/5 | Pas de routing topologique — requêtes envoyées sans optimisation de proximité. |
| Coût | 5/5 | Aucune configuration. |
| Scalabilité | 1/5 | Pas de conscience multi-rack/DC. Bloquant pour toute évolution. |
| Résilience | 1/5 | Pas de distribution cross-rack. **Incompatible avec C-004 (HA) et le choix NTS.** |
| Maintenabilité | 1/5 | Aucune valeur en production. Migration nécessaire vers GPFS. |

### 8.5 Recommandation préliminaire

**Option recommandée : Option A — GossipingPropertyFileSnitch**

`decision_status: proposé`

**Justification :**
1. Recommandation explicite de la documentation officielle Cassandra 5.0 pour les déploiements on-premise — source : [Production recommendations](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html)
2. Recommandation officielle snitch docs : « This should be your go-to snitch for production use » — source : [Snitches](https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/snitch.html)
3. Pré-requis pour NetworkTopologyStrategy (choix 1)
4. Configuration simple par fichier local, propagation automatique par Gossip
5. Compatible avec l'évolution future (ajout de racks, multi-DC)

**Alerte critique :** les racks doivent être configurés correctement **dès le déploiement initial**. La documentation officielle avertit : « Correctly configuring or changing racks after a cluster has been provisioned is an unsupported process. Migrating from a single rack to multiple racks is also unsupported and can result in data loss. » La topologie de racks doit être définie avant le premier démarrage du cluster (Q-015).

**Réversibilité :** le changement de snitch est possible (GPFS → PropertyFileSnitch) via rolling restart, mais le changement de topologie de racks est **irréversible**.

---

## 9. Choix structurant 7 : Stratégie de purge et TTL

### 9.1 Contexte

La gestion de la durée de vie des données est un choix critique pour la conformité RGPD (droit à l'oubli, minimisation des données) et PCI-DSS (rétention limitée des données de paiement). Cassandra offre plusieurs mécanismes : TTL natif (Time-To-Live), suppression explicite via CQL DELETE, et le paramètre `gc_grace_seconds` qui contrôle la durée de rétention des tombstones avant purge définitive.

Le `gc_grace_seconds` est un paramètre de sécurité : il définit la durée pendant laquelle un tombstone (marqueur de suppression) est conservé pour garantir que toutes les répliques reçoivent l'information de suppression. Par défaut, `gc_grace_seconds` = 10 jours (864000 secondes). Si un nœud est indisponible plus longtemps que `gc_grace_seconds` et ne reçoit pas le tombstone, il pourrait « ressusciter » des données supprimées lors d'un repair — c'est le phénomène de zombie data.

### 9.2 Option A : TTL natif par table/colonne

**Description :** Le TTL (Time-To-Live) est un mécanisme natif de Cassandra qui associe une durée de vie en secondes à chaque donnée insérée. À l'expiration du TTL, la donnée est automatiquement tombstoned puis purgée lors de la compaction suivante (après `gc_grace_seconds`).

Le TTL est applicable au niveau de chaque INSERT ou UPDATE (`INSERT INTO table ... USING TTL 86400`), ou par défaut au niveau de la table via `default_time_to_live`. Il offre une purge automatique sans intervention applicative. Le TTL est particulièrement adapté pour les données à durée de vie prédéfinie : sessions, tokens d'authentification, caches, logs, métriques.

Pour la conformité RGPD, le TTL peut couvrir la rétention maximale des données si la durée de conservation est définie et connue à l'avance. Cependant, le TTL ne couvre pas le droit à l'oubli (suppression sur demande individuelle) car il opère au niveau de la donnée entière, pas par individu. De même, PCI-DSS exige une rétention limitée des données de paiement (typiquement 12-18 mois), ce qui est implémentable via TTL si le modèle de données le permet.

L'expiration par TTL est compatible avec TWCS (choix 3, Option D) : les données expirent naturellement dans leur fenêtre temporelle.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 4/5 | Purge automatique — réduit la surface d'exposition des données anciennes. Conforme à la minimisation RGPD. |
| Exploitation | 5/5 | Automatique — pas d'intervention manuelle. Pas de job de purge à planifier. |
| Performance | 4/5 | Tombstones générées à l'expiration — compactées normalement. Pas d'impact sur les écritures. |
| Coût | 5/5 | Pas de coût additionnel. Libération automatique de l'espace après compaction. |
| Scalabilité | 5/5 | Natif — scale avec le cluster. |
| Résilience | 4/5 | Tombstones respectent `gc_grace_seconds`. Attention : nœuds indisponibles > gc_grace risquent la résurrection. |
| Maintenabilité | 4/5 | Simple à configurer. Attention au choix de la valeur TTL — pas de modification rétroactive sur les données existantes. |

### 9.3 Option B : Suppression applicative (CQL DELETE)

**Description :** Les données sont supprimées explicitement par l'application via des commandes CQL DELETE. L'application gère la logique de rétention et décide quand supprimer chaque donnée.

La suppression applicative est le seul mécanisme qui couvre le droit à l'oubli RGPD (suppression sur demande individuelle) et la suppression ciblée de données spécifiques. Contrairement au TTL qui opère à l'échelle de la donnée entière, DELETE permet de supprimer une ligne, une partition, ou même une colonne spécifique.

Cependant, la suppression dans Cassandra génère des tombstones qui impactent les performances de lecture (les tombstones doivent être lues et filtrées). Des suppressions massives peuvent entraîner un « tombstone storm » qui dégrade significativement les performances. De plus, la logique de rétention applicative est un développement additionnel qui doit être testé et maintenu.

**Évaluation sur les 7 axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Sécurité | 5/5 | Suppression ciblée — seul mécanisme pour le droit à l'oubli RGPD. Traçabilité applicative possible. |
| Exploitation | 3/5 | Nécessite un job applicatif de purge. Monitoring des tombstones obligatoire. |
| Performance | 2/5 | Tombstones impactent les lectures. Risque de tombstone storm sur suppressions massives. |
| Coût | 3/5 | Développement et maintenance du job de purge. Coût applicatif. |
| Scalabilité | 3/5 | Les tombstones s'accumulent proportionnellement aux suppressions. Compaction doit suivre le rythme. |
| Résilience | 3/5 | Tombstones doivent être propagées avant `gc_grace_seconds`. Risque de résurrection si nœud down trop longtemps. |
| Maintenabilité | 3/5 | Logique de rétention applicative à maintenir. Tests de non-régression nécessaires. |

### 9.4 Configuration gc_grace_seconds

Indépendamment du choix TTL ou DELETE, le paramètre `gc_grace_seconds` doit être configuré avec soin :

- **Valeur par défaut (10 jours)** : recommandée pour les clusters avec repair régulier (< 10 jours de cycle). Garantit que tous les nœuds reçoivent les tombstones avant purge.
- **Valeur réduite (ex : 1-3 jours)** : possible si le repair est exécuté quotidiennement. Réduit l'accumulation de tombstones et libère l'espace plus vite. Risque de résurrection si un nœud est down > gc_grace.
- **Valeur 0** : purge immédiate des tombstones lors de la prochaine compaction. **Dangereux** — risque de résurrection de données si un nœud est temporairement indisponible.

**Recommandation gc_grace_seconds :** conserver la valeur par défaut (10 jours) et planifier un repair complet toutes les semaines. Ajuster uniquement après validation de la fiabilité du cycle de repair.

### 9.5 Recommandation préliminaire

**Option recommandée : Combinaison Option A (TTL) + Option B (DELETE) selon le type de données**

`decision_status: proposé`

| Type de données | Mécanisme recommandé | Justification |
|----------------|---------------------|---------------|
| Données à durée de vie fixe (sessions, tokens, cache) | TTL natif | Purge automatique, pas d'intervention applicative |
| Données de paiement (PCI-DSS, rétention 12-18 mois) | TTL avec `default_time_to_live` sur la table | Rétention automatique conforme PCI-DSS |
| Données personnelles (RGPD, droit à l'oubli) | DELETE applicatif | Seul mécanisme pour la suppression sur demande individuelle |
| Données opérationnelles (logs, métriques) | TTL + TWCS | Expiration temporelle naturelle |

**Condition de validation :** la classification des données par keyspace doit être définie pour associer le bon mécanisme de purge (Q-018).

**Réversibilité :** TTL et DELETE sont utilisables en parallèle. Le changement de `gc_grace_seconds` est applicable via `ALTER TABLE` sans redémarrage. Réversibilité totale.

---

## 10. Synthèse des recommandations

| # | Choix structurant | Recommandation | Statut | Confiance |
|---|------------------|---------------|--------|-----------|
| 1 | Stratégie de réplication | NetworkTopologyStrategy, RF=3 | `proposé` | Élevée |
| 2 | Niveau de consistance | LOCAL_QUORUM (R+W) | `proposé` | Élevée |
| 3 | Stratégie de compaction | UCS (fallback STCS) | `proposé` | Moyenne |
| 4 | Indexation | Query-driven + SAI | `proposé` | Élevée |
| 5 | Partitionnement | Murmur3Partitioner | `proposé` | Élevée |
| 6 | Snitch | GossipingPropertyFileSnitch | `proposé` | Élevée |
| 7 | Purge/TTL | TTL + DELETE selon classification | `proposé` | Moyenne |

### 10.1 Interdépendances entre choix

Les choix structurants sont interdépendants et forment un ensemble cohérent :

```
NTS (choix 1) ← nécessite → GPFS (choix 6)
NTS RF=3 (choix 1) ← dimensionne → LOCAL_QUORUM (choix 2) : 2/3 répliques
Murmur3 (choix 5) ← pré-requis → SAI (choix 4)
UCS (choix 3) ← compatible → TTL + TWCS pour time-series (choix 7)
RGPD/PCI-DSS (C-005/C-006) ← impose → LOCAL_QUORUM + DELETE + classification (choix 2, 7)
```

### 10.2 Alertes

1. **Topologie de racks (Q-015)** : la configuration des racks doit être définie et validée **avant** le premier démarrage du cluster. Un changement ultérieur n'est pas supporté et peut entraîner une perte de données. Cette information est bloquante pour le déploiement.

2. **Classification des données (Q-018)** : les mécanismes de purge (TTL vs DELETE), le niveau de consistance différencié et les contrôles d'accès RBAC dépendent de la classification des données par keyspace. Cette classification doit être produite par le responsable métier et validée par le RSSI.

3. **UCS — maturité** : UCS est une fonctionnalité nouvelle de Cassandra 5.0 avec un historique de production limité. Des tests de charge (cassandra-stress) doivent valider le comportement UCS avec le profil de données réel avant la mise en production. STCS est le fallback éprouvé.

4. **gc_grace_seconds et repair** : le cycle de repair doit être inférieur à `gc_grace_seconds` (10 jours par défaut) pour éviter la résurrection de données supprimées. Un repair hebdomadaire est recommandé. L'absence de repair régulier est un risque de sécurité RGPD (données supprimées réapparaissant).

5. **Patterns d'accès applicatifs (Q-019)** : les choix d'indexation (SAI vs query-driven pur) et de modélisation des tables dépendent des patterns d'accès des applications clientes, qui ne sont pas encore définis.

---

## 11. Risques données

| ID | Risque | Probabilité | Impact | Criticité | Statut | Mitigation |
|----|--------|-------------|--------|-----------|--------|------------|
| RD-001 | Résurrection de données après suppression (gc_grace violation) | Moyenne | Élevé | Élevée | ouvert | Repair hebdomadaire obligatoire. Monitoring du dernier repair par nœud. Alerter si nœud down > gc_grace. |
| RD-002 | Classification des données non définie — mécanismes de purge inadaptés | Élevée | Élevé | Élevée | ouvert | Obtenir la classification données avant G2 (Q-018). |
| RD-003 | Topologie de racks non définie avant déploiement | Moyenne | Élevé | Élevée | ouvert | Confirmer la topologie de racks avec l'équipe infrastructure (Q-015). |
| RD-004 | UCS instable en production — compaction dégradée | Faible | Moyen | Moyenne | ouvert | Tests de charge cassandra-stress avec UCS. Fallback STCS documenté. |
| RD-005 | Tombstone storm sur suppressions massives (droit à l'oubli) | Moyenne | Moyen | Moyenne | ouvert | Modélisation par partition pour isoler les suppressions. Monitoring tombstone_threshold_warning. |
| RD-006 | Patterns d'accès non définis — modèle de données inadapté | Élevée | Élevé | Élevée | ouvert | Définir les patterns d'accès applicatifs avant la modélisation physique (Q-019). |

---

## 12. Hypothèses données

| ID | Hypothèse | Fondement | Impact si fausse | Propriétaire | Statut |
|----|-----------|-----------|-----------------|-------------|--------|
| HD-001 | Le cluster sera déployé dans un seul datacenter logique | H-007 mission.md | Si multi-DC : QUORUM vs LOCAL_QUORUM, NTS multi-DC, latence inter-DC à évaluer | Demandeur | À confirmer |
| HD-002 | Les SSD sont dédiés au stockage Cassandra (commitlog et data sur partitions séparées) | H-006 mission.md | Si SSD partagés : contention I/O, performance dégradée, compaction ralentie | Équipe infra | À confirmer |
| HD-003 | Le repair sera planifié et exécuté régulièrement (cycle < gc_grace_seconds) | Best practice Cassandra | Si pas de repair : résurrection de données, incohérence entre répliques, non-conformité RGPD | Équipe exploitation | À confirmer |
| HD-004 | Les applications clientes utiliseront des drivers CQL modernes avec load-balancing token-aware | Best practice Cassandra | Si driver non token-aware : latence augmentée, charge réseau supplémentaire, coordinateur surchargé | Équipes applicatives | À confirmer |

---

## 13. Informations manquantes (données)

| ID | Question | Impact | Criticité | Bloquant | Responsable | Échéance |
|----|----------|--------|-----------|----------|------------|----------|
| Q-015 | Infrastructure réseau on-premise : VLAN, racks physiques, bande passante inter-nœuds ? | Topologie de racks GPFS, distribution NTS, latence inter-nœuds | Élevée | Oui — racks non modifiables après déploiement | Équipe infrastructure | Avant déploiement |
| Q-018 | Classification des données par keyspace (données personnelles, données de paiement, données techniques) ? | Mécanismes de purge, CL différencié, RBAC, chiffrement | Élevée | Oui — choix 2 et 7 dépendent de la classification | Responsable métier + RSSI | Avant G2 |
| Q-019 | Patterns d'accès applicatifs (requêtes principales, ratio lecture/écriture, taille des partitions) ? | Modélisation des tables, choix d'indexation SAI, stratégie de compaction fine | Élevée | Oui — modèle de données physique non productible sans ces informations | Équipes applicatives | Avant LLD |
| Q-020 | RTO/RPO cibles pour les données Cassandra ? | Stratégie de sauvegarde, fréquence des snapshots, dimensionnement du stockage backup | Moyenne | Non — recommandations par défaut possibles | Demandeur / RSSI | Avant LLD |
| Q-021 | Politique de rétention des données de paiement (durée PCI-DSS spécifique au contexte) ? | Configuration TTL par keyspace, gc_grace_seconds | Moyenne | Non — valeur par défaut 12-18 mois applicable | RSSI / DPO | Avant LLD |

---

## 14. Points ouverts

| ID | Point | Impact | Priorité |
|----|-------|--------|----------|
| POD-001 | Topologie de racks non définie (Q-015) | Bloquant pour le déploiement — GPFS et NTS nécessitent la connaissance des racks | Critique |
| POD-002 | Classification des données non produite (Q-018) | Bloquant pour G2 — les choix de purge et de CL dépendent de la classification | Élevée |
| POD-003 | Patterns d'accès applicatifs non définis (Q-019) | Bloquant pour le LLD — modèle de données physique non productible | Élevée |
| POD-004 | Maturité UCS à valider par tests de charge | Risque opérationnel — fallback STCS à planifier | Moyenne |
| POD-005 | Repair non planifié — risque de résurrection de données | Risque RGPD/PCI-DSS — conformité non démontrable | Élevée |

---

## 15. Niveau de confiance

**Confiance : moyen**

**Justification :**
- Les recommandations sur les choix 1 (NTS RF=3), 5 (Murmur3) et 6 (GPFS) sont à haute confiance car elles correspondent aux recommandations explicites de la documentation officielle Cassandra 5.0.
- Le choix 2 (LOCAL_QUORUM) est à haute confiance pour la cohérence forte, mais la possibilité d'un CL différencié par keyspace dépend de la classification des données (Q-018).
- Le choix 3 (UCS) est à confiance moyenne en raison de la nouveauté de UCS et du manque de retours d'expérience à grande échelle.
- Les choix 4 (SAI) et 7 (TTL + DELETE) sont à confiance moyenne car ils dépendent des patterns d'accès applicatifs (Q-019) et de la classification des données (Q-018).
- Les faits techniques sont vérifiés et sourcés (documentation officielle Cassandra 5.0 consultée le 11/06/2026).
- Trois informations bloquantes non résolues (Q-015, Q-018, Q-019) empêchent de finaliser certains choix.

---

## 16. Protocole de retour

```yaml
status: partiel
deliverable: "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-donnees.md"
summary: >
  Analyse d'architecture données pour Apache Cassandra 5.0 sur cluster 5+ nœuds RHEL 9
  on-premise. Sept choix structurants analysés avec 2 à 4 options chacun, évalués sur les
  sept axes obligatoires (sécurité, exploitation, performance, coût, scalabilité, résilience,
  maintenabilité). Recommandations préliminaires : NetworkTopologyStrategy RF=3, LOCAL_QUORUM,
  UCS (fallback STCS), SAI + query-driven, Murmur3Partitioner, GossipingPropertyFileSnitch,
  TTL + DELETE différencié. Toutes les recommandations sont en decision_status proposé.
  Trois informations bloquantes identifiées (Q-015 topologie racks, Q-018 classification
  données, Q-019 patterns d'accès). Six risques données identifiés dont trois de criticité
  élevée avec statut ouvert.
facts:
  - id: FD-001
    statement: "La documentation officielle Cassandra 5.0 interdit SimpleStrategy en production."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: FD-002
    statement: "GossipingPropertyFileSnitch est recommandé pour les déploiements on-premise."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/snitch.html"
  - id: FD-003
    statement: "Le changement de racks après provisionnement est un processus non supporté et peut entraîner une perte de données."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
  - id: FD-004
    statement: "SAI est intégré au moteur de stockage et supporte le zero-copy streaming, contrairement aux index secondaires classiques."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/indexing/sai/sai-concepts.html"
  - id: FD-005
    statement: "SAI supporte explicitement Murmur3Partitioner."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/indexing/sai/sai-concepts.html"
  - id: FD-006
    statement: "Cassandra 5.0 propose quatre stratégies de compaction : UCS (nouvelle), STCS, LCS et TWCS."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/compaction/index.html"
  - id: FD-007
    statement: "Les vues matérialisées sont marquées expérimentales dans Cassandra 5.0."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/mvs.html"
  - id: FD-008
    statement: "gc_grace_seconds par défaut est 10 jours (864000 secondes)."
    source: "Documentation Cassandra — paramètres de table"
  - id: FD-009
    statement: "Cassandra 5.0 introduit Dynamic Data Masking (DDM) pour le masquage dynamique des données sensibles."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/new/index.html"
assumptions:
  - id: HD-001
    statement: "Cluster déployé dans un seul datacenter logique."
    impact_if_false: "QUORUM vs LOCAL_QUORUM à réévaluer. NTS multi-DC, latence inter-DC."
  - id: HD-002
    statement: "SSD dédiés pour commitlog et data sur partitions séparées."
    impact_if_false: "Contention I/O, performance de compaction dégradée."
  - id: HD-003
    statement: "Repair planifié et exécuté régulièrement (cycle < gc_grace_seconds)."
    impact_if_false: "Résurrection de données supprimées, non-conformité RGPD."
  - id: HD-004
    statement: "Applications clientes avec drivers CQL token-aware."
    impact_if_false: "Latence augmentée, coordinateur surchargé."
recommendations:
  - "Adopter NetworkTopologyStrategy avec RF=3 — recommandation officielle Cassandra 5.0."
  - "Configurer LOCAL_QUORUM en lecture et écriture pour la cohérence forte — conforme RGPD/PCI-DSS."
  - "Déployer UCS pour les nouvelles tables avec tests de charge préalables. Prévoir STCS comme fallback."
  - "Privilégier la modélisation query-driven. Utiliser SAI pour les requêtes secondaires non couvertes par la clé de partition."
  - "Utiliser Murmur3Partitioner (défaut) — pré-requis SAI et standard de l'industrie."
  - "Configurer GossipingPropertyFileSnitch dès le déploiement initial avec racks définis."
  - "Appliquer TTL natif pour les données à durée de vie fixe. Implémenter DELETE applicatif pour le droit à l'oubli RGPD."
  - "Maintenir gc_grace_seconds à 10 jours avec repair hebdomadaire obligatoire."
  - "Obtenir Q-015 (topologie racks), Q-018 (classification données) et Q-019 (patterns d'accès) avant G2."
validation:
  gates_checked: [G1, G3]
  verdict: non-conforme
  blockers:
    - "Q-015 : Topologie de racks non définie — bloquant pour le déploiement (changement non supporté après provisionnement)"
    - "Q-018 : Classification des données non produite — bloquant pour les choix de CL différencié et de purge"
    - "Q-019 : Patterns d'accès applicatifs non définis — bloquant pour le modèle de données physique et l'indexation SAI"
    - "RD-001 : Risque résurrection données (criticité Élevée, statut ouvert)"
    - "RD-002 : Classification données non définie (criticité Élevée, statut ouvert)"
    - "RD-003 : Topologie racks non définie (criticité Élevée, statut ouvert)"
    - "RD-006 : Patterns d'accès non définis (criticité Élevée, statut ouvert)"
evidence:
  - type: documentation_officielle
    description: "Documentation Apache Cassandra 5.0 consultée le 11/06/2026"
    urls:
      - "https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/snitch.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/compaction/index.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/indexing/sai/sai-concepts.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/architecture/overview.html"
  - type: mission
    description: "Fichier mission.md et contexte-metier.md"
    paths:
      - "missions/mission-cassandra-redhat-2026-06-11/mission.md"
      - "missions/mission-cassandra-redhat-2026-06-11/analyses/contexte-metier.md"
missing_information:
  - id: Q-015
    question: "Topologie de racks physiques et VLAN réseau on-premise ?"
    impact: "Bloquant — racks non modifiables après déploiement"
    blocking: true
  - id: Q-018
    question: "Classification des données par keyspace ?"
    impact: "Bloquant — CL différencié et mécanismes de purge"
    blocking: true
  - id: Q-019
    question: "Patterns d'accès applicatifs ?"
    impact: "Bloquant — modèle de données physique et indexation SAI"
    blocking: true
  - id: Q-020
    question: "RTO/RPO cibles pour les données Cassandra ?"
    impact: "Stratégie de sauvegarde et dimensionnement"
    blocking: false
  - id: Q-021
    question: "Politique de rétention PCI-DSS spécifique ?"
    impact: "Configuration TTL par keyspace"
    blocking: false
open_points:
  - "POD-001 : Topologie de racks non définie — bloquant déploiement"
  - "POD-002 : Classification des données non produite — bloquant G2"
  - "POD-003 : Patterns d'accès applicatifs non définis — bloquant LLD"
  - "POD-004 : Maturité UCS à valider par tests de charge"
  - "POD-005 : Repair non planifié — risque RGPD"
confidence: moyen
alerts:
  - "CRITIQUE — Q-015 : les racks doivent être définis AVANT le premier démarrage du cluster. Changement non supporté après provisionnement (perte de données possible)."
  - "ÉLEVÉ — Q-018 : classification données non produite. Les choix de CL (QUORUM vs ONE) et de purge (TTL vs DELETE) ne sont pas validables sans cette classification."
  - "ÉLEVÉ — Q-019 : les patterns d'accès applicatifs conditionnent la modélisation query-driven et l'utilisation de SAI."
  - "MOYEN — UCS est une fonctionnalité nouvelle de Cassandra 5.0 avec un historique de production limité. Tests de charge recommandés avant mise en production."
  - "ÉLEVÉ — le repair Cassandra doit être planifié et exécuté régulièrement (cycle < gc_grace_seconds). Sans repair, risque de résurrection de données supprimées, non-conformité RGPD."
  - "4 risques de criticité Élevée avec statut ouvert (RD-001, RD-002, RD-003, RD-006) — verdict G3 non conforme."
```
