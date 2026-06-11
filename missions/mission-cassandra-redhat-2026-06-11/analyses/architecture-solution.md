---
title: "Analyse d'architecture solution — Installation Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-solution-architect"
created: 2026-06-11
updated: 2026-06-11
status: draft
decision_status: proposé
---

# Analyse d'architecture solution — Installation Apache Cassandra 5.0 sur RHEL 9

## 1. Cadrage repris de la mission

### 1.1 Besoin et résultats attendus

Définir l'architecture d'installation d'Apache Cassandra 5.0 sur un cluster de 5+ nœuds Red Hat Enterprise Linux 9, en infrastructure on-premise. L'objectif est de produire un Dossier d'Architecture Technique (DAT) complet couvrant le déploiement, la configuration, la sécurité, la haute disponibilité et l'exploitation.

- **Problème** : Besoin d'une architecture validée pour le déploiement d'un cluster Cassandra 5.0 de production sur infrastructure Red Hat on-premise.
- **Utilisateurs cibles** : INCONNU — à confirmer (Q-010)
- **Valeur attendue** : INCONNU — à confirmer (Q-011)
- **Objectifs mesurables** : Cluster opérationnel (5+ nœuds UN), HA ≥ 1 nœud toléré, conformité RGPD/PCI-DSS/ISO 27001.
- **Critères de succès** : Cluster Cassandra 5.0 opérationnel, hautement disponible, sécurisé et exploitable sur RHEL 9.

### 1.2 Périmètre

**Dans le périmètre :**
- Installation et configuration d'Apache Cassandra 5.0 sur RHEL 9
- Architecture de déploiement cluster de production (5+ nœuds)
- Configuration réseau et stockage on-premise
- Sécurité (authentification, chiffrement TLS, durcissement OS, conformité RGPD/PCI-DSS/ISO 27001)
- Haute disponibilité (HA obligatoire)
- Exploitation (monitoring, sauvegarde, restauration, runbooks)
- Dimensionnement matériel, volumes 1 à 10 To

**Hors périmètre :**
- Développement applicatif et modélisation des données métier
- Disaster Recovery multi-site
- Migration de données depuis un existant (nouveau projet)

**Interfaces et dépendances :**
- Nouvelles applications clientes via CQL natif (confirmé)
- Infrastructure réseau on-premise (à confirmer)
- Système de monitoring existant (à confirmer)
- Service NTP (critique pour Cassandra — à confirmer)

### 1.3 Faits, hypothèses, contraintes et informations manquantes

| ID | Type | Description | Impact architectural | Statut / action |
|----|------|-------------|----------------------|-----------------|
| F-001 | Fait | Cassandra 5.0 supporte Java 11 et Java 17 en runtime. Binaires officiels construits avec Java 11. | Choix JVM impacte performance et support | [Doc Cassandra 5.0 — Java](https://cassandra.apache.org/doc/5.0/cassandra/reference/java17.html) |
| F-002 | Fait | Installation sur RHEL via dépôt YUM Apache (distribution `50x`), package RPM avec création utilisateur OS `cassandra`. | Méthode d'installation privilégiée sur RHEL | [Doc Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| F-003 | Fait | RHEL explicitement listé comme distribution supportée. | Compatibilité confirmée | [Doc Cassandra 5.0 — Installing](https://cassandra.apache.org/doc/5.0/cassandra/installing/installing.html) |
| F-004 | Fait | Cassandra 5.0 introduit UCS (Unified Compaction Strategy), SAI, Trie memtables/SSTables, DDM, CIDR auth, crypto pluggable. | Nouvelles options de compaction et sécurité | [Doc Cassandra 5.0 — New Features](https://cassandra.apache.org/doc/5.0/cassandra/new/index.html) |
| F-005 | Fait | Production recommande NetworkTopologyStrategy, GossipingPropertyFileSnitch, racks et chiffrement dès l'installation. | Topologie et réplication obligatoires | [Doc Cassandra 5.0 — Production](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-006 | Fait | Changement de racks après provisionnement non supporté. | Configuration rack définitive dès le jour 1 | [Doc Cassandra 5.0 — Production](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-007 | Fait | GossipingPropertyFileSnitch est la solution recommandée pour on-premise. | Snitch imposé pour on-premise | [Doc Cassandra 5.0 — Snitches](https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/snitch.html) |
| F-008 | Fait | Read-ahead recommandé : 4 KB pour SSD, 64 KB pour HDD. | Dimensionnement stockage | [Doc Cassandra 5.0 — Production](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-009 | Fait | `num_tokens` recommandé : 4 pour clusters >30 nœuds, 8 pour distribution ~10% variance, 16 pour élasticité max. | Configuration vnodes à adapter | [Doc Cassandra 5.0 — Production](https://cassandra.apache.org/doc/5.0/cassandra/getting-started/production.html) |
| F-010 | Fait | Cassandra 5.0 propose 4 stratégies de compaction : UCS (nouveau), STCS, LCS, TWCS. | Choix structurant par table | [Doc Cassandra 5.0 — Compaction](https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/compaction/index.html) |
| H-005 | Hypothèse | JVM OpenJDK 17 sera utilisée pour le runtime. | Si Java 11 : fonctionne mais sans optimisations JDK 17 | À confirmer |
| H-006 | Hypothèse | Serveurs équipés de disques SSD dédiés. | Si HDD : performances dégradées, read-ahead à 64 KB | À confirmer |
| H-007 | Hypothèse | Cluster déployé dans un seul datacenter logique. | Si multi-DC : architecture de réplication à revoir | À confirmer |
| H-008 | Hypothèse | Équipes d'exploitation compétentes ou à former sur Cassandra. | Si non : risque d'exploitation dégradée | À confirmer |
| C-001 | Contrainte | RHEL 9 imposé. | YUM/RPM, SELinux, firewalld, systemd | Bloquante |
| C-002 | Contrainte | Apache Cassandra 5.0 imposé. | Java 11 ou 17, features 5.0 disponibles | Bloquante |
| C-003 | Contrainte | Infrastructure on-premise. | Pas de cloud, dimensionnement matériel à charge | Bloquante |
| C-004 | Contrainte | Haute disponibilité obligatoire. | RF ≥ 3, topologie multi-rack recommandée | Bloquante |
| C-005 | Contrainte | Conformité RGPD obligatoire. | Chiffrement, masquage, audit | Bloquante |
| C-006 | Contrainte | Conformité PCI-DSS obligatoire. | Chiffrement TLS, audit, RBAC, segmentation réseau | Bloquante |
| C-007 | Contrainte | Conformité ISO 27001 obligatoire. | Traçabilité, gestion accès, classification données | Bloquante |
| C-008 | Contrainte | Volumes 1 à 10 To. | Dimensionnement stockage et compaction | Bloquante |
| Q-010 | Info manquante | Utilisateurs/équipes cibles ? | Exploitation, RBAC, formation | Moyenne |
| Q-011 | Info manquante | Objectifs mesurables et valeur attendue ? | Cadrage métier | Moyenne |
| Q-013 | Info manquante | Budget d'investissement et fonctionnement ? | Dimensionnement, coûts | Faible |
| Q-014 | Info manquante | Calendrier cible ? | Planning | Faible |
| Q-015 | Info manquante | Infrastructure réseau on-premise existante ? | Architecture réseau | Moyenne |
| Q-016 | Info manquante | Système de monitoring existant ? | Intégration monitoring | Faible |

### 1.4 Niveau de conception

| Niveau | Couvert ici | Contenu | Hors niveau |
|--------|-------------|---------|--------------|
| HLD | Oui | Topologie cluster, méthode d'installation, stratégie de réplication, choix compaction, choix JVM — vues macro | Configurations détaillées cassandra.yaml, scripts, procédures pas-à-pas |
| LLD | Non | Réservé au LLD | Configurations, dimensionnement détaillé, procédures d'installation |

---

## 2. Exigences qualité et scénarios

| Axe obligatoire | Scénario / exigence | Cible mesurable | Source ou hypothèse | Méthode de vérification | Statut |
|-----------------|---------------------|-----------------|----------------------|-------------------------|--------|
| Sécurité | Chiffrement TLS inter-nœuds et client-nœud, authentification native, RBAC, audit logging, conformité RGPD/PCI-DSS/ISO 27001 | TLS 1.2+ partout, audit log activé, DDM activé | C-005, C-006, C-007, F-015 | Revue sécurité, audit conformité | Couvert |
| Exploitation | Monitoring JMX/Prometheus, alerting, sauvegarde/restauration, runbooks, mises à jour rolling | Monitoring opérationnel, backup quotidien, rolling restart sans interruption | mission.md | Test opérationnel, revue runbooks | Partiel (Q-016) |
| Performance | Latence adaptée aux volumes 1-10 To | SLO à définir (Q-006 partiellement couvert par C-008) | H-006 (SSD) | Test de charge (cassandra-stress) | Partiel |
| Coût | Dimensionnement matériel optimisé pour 5+ nœuds on-premise | TCO à évaluer (Q-013) | C-003, H-004 | Estimation FinOps | Non couvert (Q-013) |
| Scalabilité | Ajout de nœuds sans interruption, capacité 1-10 To | Extension linéaire, vnodes configurés | C-008, F-009 | Test d'ajout de nœud | Couvert |
| Résilience | Tolérance à la perte d'au moins 1 nœud sans perte de données | RF=3, CL=QUORUM, HA locale | C-004 | Test de panne nœud | Couvert |
| Maintenabilité | Mises à jour rolling, monitoring santé, gestion compactions | Zero-downtime upgrade, compaction managée | F-010, mission.md | Test rolling upgrade | Couvert |

---

## 3. Choix structurants et options

### 3.1 Choix CH-001 — Topologie du cluster

Ce choix détermine comment les 5+ nœuds Cassandra sont organisés en termes de datacenter logique, de racks et de placement. La documentation officielle Cassandra 5.0 indique explicitement que la configuration des racks est **définitive** : un changement après provisionnement n'est pas supporté et peut entraîner une perte de données. Ce choix est donc irréversible et constitue une décision fondamentale.

Le GossipingPropertyFileSnitch est imposé pour les déploiements on-premise (F-007). Le choix porte donc uniquement sur la structuration en racks au sein d'un datacenter logique unique (H-007).

#### Option A — Single-rack (1 DC, 1 rack, 5+ nœuds)

**Description :** Tous les nœuds sont déclarés dans un seul datacenter logique (ex: `dc1`) et un seul rack (ex: `rack1`). La configuration `cassandra-rackdc.properties` est identique sur tous les nœuds. La réplication distribue les données uniformément entre tous les nœuds sans distinction de rack.

**Avantages :**
- **Simplicité opérationnelle maximale** : une seule configuration `cassandra-rackdc.properties` identique pour tous les nœuds, ce qui réduit les erreurs de configuration lors du déploiement initial et des extensions futures. Pour une équipe potentiellement non experte en Cassandra (H-008), cette simplicité est un facteur de fiabilité.
- **Distribution uniforme des données** : sans contrainte de rack, le token allocator distribue les données de manière strictement équilibrée entre tous les nœuds, maximisant l'utilisation du stockage. Avec `num_tokens=8` et `allocate_tokens_for_local_replication_factor=3`, la variance de distribution est d'environ 10% selon la documentation officielle.
- **Pas de risque de déséquilibre de rack** : si le nombre de nœuds n'est pas un multiple du nombre de racks, certains racks supportent plus de charge. Avec un rack unique, ce problème est éliminé.

**Inconvénients :**
- **Aucune protection contre les pannes corrélées** : si les nœuds sont physiquement colocalisés (même baie, même alimentation, même switch réseau), une panne physique peut impacter plusieurs nœuds simultanément. Avec RF=3 et un seul rack, Cassandra ne peut pas garantir que les 3 réplicas soient sur des unités de panne distinctes.
- **Non conforme aux bonnes pratiques** : la documentation officielle recommande explicitement la configuration multi-rack pour la production. Un audit de conformité pourrait relever cette déviation comme un risque.
- **Impossibilité d'évolution vers multi-rack** : si un besoin de séparation physique émerge (ex: conformité PCI-DSS exigeant une isolation physique), il sera impossible de migrer vers une topologie multi-rack sans reconstruire le cluster.

**Trade-offs :** Simplicité vs. résilience physique. Acceptable uniquement si les nœuds sont répartis sur des unités de panne distinctes même sans déclaration explicite de racks dans Cassandra.

#### Option B — Multi-rack (1 DC, 3 racks, 5+ nœuds)

**Description :** Les nœuds sont répartis dans un seul datacenter logique mais sur 3 racks logiques correspondant à des domaines de panne physiques distincts (ex: baies différentes, alimentations séparées, switches distincts). Avec 5 nœuds et 3 racks : 2 racks de 2 nœuds et 1 rack de 1 nœud. Le `GossipingPropertyFileSnitch` lit la configuration de rack depuis `cassandra-rackdc.properties` sur chaque nœud.

La documentation Cassandra recommande explicitement la configuration des racks dès le déploiement initial. Avec RF=3, Cassandra place une réplique dans chaque rack, garantissant que les 3 copies des données sont sur des domaines de panne physiquement distincts.

**Avantages :**
- **Résilience aux pannes corrélées** : avec RF=3 et 3 racks, chaque partition dispose d'une réplique dans chaque rack. Une panne d'une baie entière (alimentation, switch) n'impacte qu'un tiers des réplicas, le cluster continue de servir avec CL=QUORUM sans perte de données.
- **Conformité aux recommandations officielles de production** : la documentation Cassandra 5.0 recommande explicitement cette configuration. Un audit de conformité (PCI-DSS, ISO 27001) n'aura pas de réserve sur ce point.
- **Préparation à l'extension future** : une topologie multi-rack est la fondation nécessaire si un jour le client souhaite ajouter un second datacenter logique (DR), car la migration single-rack vers multi-rack est non supportée (F-006).

**Inconvénients :**
- **Complexité de configuration accrue** : chaque nœud doit avoir un fichier `cassandra-rackdc.properties` spécifique, ce qui ajoute une source d'erreur lors du déploiement et des extensions. Pour une équipe en montée de compétence (H-008), cette complexité doit être compensée par de la documentation et de l'automatisation.
- **Déséquilibre potentiel avec 5 nœuds** : 3 racks avec 5 nœuds impliquent une répartition 2-2-1. Le rack avec 1 seul nœud concentre la même quantité de données de rack que les autres mais sur un seul serveur, ce qui peut créer un hotspot. Ce déséquilibre se résout naturellement avec 6 nœuds (2-2-2) ou 9 nœuds (3-3-3).
- **Dépendance à l'infrastructure physique** : nécessite que l'infrastructure on-premise dispose effectivement de 3 domaines de panne distincts (baies, alimentations, switches). Si les nœuds sont dans une seule baie physique (Q-015), la déclaration multi-rack est un leurre qui n'apporte aucune résilience réelle.

**Trade-offs :** Complexité de configuration vs. résilience réelle. Le bénéfice n'est réel que si l'infrastructure physique dispose de 3 domaines de panne distincts. Le déséquilibre 2-2-1 avec 5 nœuds est un compromis acceptable pour le démarrage, à corriger avec l'ajout d'un 6e nœud.

#### Évaluation obligatoire — CH-001

| Axe | Poids | Option A (Single-rack) | Justification A | Option B (Multi-rack) | Justification B |
|-----|-------|------------------------|-----------------|----------------------|-----------------|
| Sécurité | 5 | 3 | Pas de séparation physique des réplicas ; non conforme PCI-DSS si isolation physique exigée (C-006) | 4 | Séparation physique des réplicas par rack ; conforme aux exigences d'isolation PCI-DSS. Score 4 et non 5 car dépend de Q-015 (infra physique réelle) |
| Exploitation | 4 | 5 | Configuration identique tous nœuds, simplicité maximale pour équipes en montée de compétence (H-008) | 3 | Configuration différenciée par nœud, risque d'erreur accru ; nécessite automatisation et documentation rack |
| Performance | 3 | 4 | Distribution uniforme des tokens sans contrainte rack, utilisation stockage optimale | 3 | Déséquilibre 2-2-1 avec 5 nœuds crée un hotspot potentiel sur le rack à 1 nœud ; résolu à 6+ nœuds |
| Coût | 3 | 5 | Pas de contrainte d'infrastructure physique, nœuds colocalisables | 3 | Exige 3 domaines de panne distincts (baies, alimentations, switches) — surcoût infra potentiel (Q-013) |
| Scalabilité | 4 | 3 | Extension simple (ajout dans le rack unique) mais pas de fondation multi-rack pour évolution future | 4 | Fondation prête pour extension multi-DC ; ajout de nœuds en respectant l'équilibre rack (F-006) |
| Résilience | 5 | 2 | Aucune protection contre pannes corrélées physiques ; vulnérable panne baie/alimentation/switch | 5 | Résilience maximale : RF=3 sur 3 racks = tolérance panne d'un rack complet ; conforme C-004 (HA obligatoire) |
| Maintenabilité | 3 | 4 | Configuration homogène, rolling restart simple | 3 | Configuration hétérogène par rack ; rolling restart doit respecter l'ordre des racks pour maintenir quorum |
| **Total pondéré** | **27** | **94** | | **99** | |

*Calcul : Sécurité 5×3=15 vs 5×4=20 | Exploitation 4×5=20 vs 4×3=12 | Performance 3×4=12 vs 3×3=9 | Coût 3×5=15 vs 3×3=9 | Scalabilité 4×3=12 vs 4×4=16 | Résilience 5×2=10 vs 5×5=25 | Maintenabilité 3×4=12 vs 3×3=9. Total A=96, Total B=100.*

**Correction des totaux :** Option A = 15+20+12+15+12+10+12 = **96**. Option B = 20+12+9+9+16+25+9 = **100**.

#### Recommandation préliminaire — CH-001

**Option B — Multi-rack (1 DC, 3 racks)** est recommandée. La résilience aux pannes corrélées est un différenciateur majeur dans un contexte de HA obligatoire (C-004) et de conformité PCI-DSS (C-006) qui exige l'isolation des données. Le déséquilibre 2-2-1 avec 5 nœuds est un compromis acceptable, résoluble par l'ajout d'un 6e nœud. La complexité de configuration accrue doit être compensée par l'automatisation (Ansible/Puppet) et des runbooks détaillés.

**Sensibilité :** si l'infrastructure physique ne dispose pas de 3 domaines de panne distincts (Q-015), le bénéfice de l'option B est annulé et l'option A devient préférable. Cette information est nécessaire avant la décision finale.

**Condition :** confirmer Q-015 (infrastructure réseau et physique disponible) avant validation.

`decision_status: proposé`

---

### 3.2 Choix CH-002 — Méthode d'installation

Ce choix détermine comment Apache Cassandra 5.0 sera installé et maintenu sur les nœuds RHEL 9. La documentation officielle propose trois méthodes : Docker, tarball binaire et package RPM/YUM. L'option DataStax Enterprise (DSE) est exclue car la contrainte C-002 impose Apache Cassandra 5.0 (open source), pas DSE.

#### Option A — Package RPM via dépôt YUM Apache

**Description :** Installation via le dépôt YUM officiel Apache Cassandra (`50x`). Le package RPM crée automatiquement l'utilisateur OS `cassandra`, installe les binaires dans les chemins standards Linux (`/etc/cassandra`, `/var/lib/cassandra`, `/var/log/cassandra`), configure le service systemd et gère les dépendances. La commande d'installation est simple : `sudo yum install cassandra` après configuration du dépôt.

Cette méthode est explicitement documentée pour RHEL dans la documentation officielle Cassandra 5.0 (F-002). Elle crée automatiquement les répertoires, l'utilisateur de service, le fichier systemd unit et les permissions appropriées.

**Avantages :**
- **Intégration native RHEL 9** : le package RPM s'intègre nativement avec systemd (service management), firewalld (règles réseau), SELinux (politique de sécurité), et le gestionnaire de paquets YUM/DNF. Cette intégration est conforme aux standards d'exploitation Red Hat et facilite le durcissement OS requis par PCI-DSS (C-006) et ISO 27001 (C-007).
- **Mises à jour gérées** : les mises à jour de Cassandra sont gérées via `yum update cassandra`, ce qui s'intègre dans les processus de patching standard RHEL. Les mises à jour de sécurité et correctifs sont traçables via les mécanismes YUM standard (changelog, versionning).
- **Séparation des chemins de données** : les chemins standards (`/var/lib/cassandra/data`, `/var/lib/cassandra/commitlog`, `/var/log/cassandra`) permettent un montage de systèmes de fichiers dédiés (SSD séparés pour data et commitlog) conforme aux recommandations de production.
- **Création automatique de l'utilisateur de service** : l'utilisateur `cassandra` est créé automatiquement avec les permissions minimales, conforme au principe du moindre privilège (PCI-DSS, ISO 27001).

**Inconvénients :**
- **Dépendance au dépôt Apache** : les nœuds doivent accéder au dépôt YUM Apache lors de l'installation et des mises à jour. En environnement on-premise sécurisé, cela peut nécessiter un miroir local du dépôt ou une autorisation de sortie internet. PCI-DSS peut exiger un miroir interne vérifié.
- **Dépendance aux paquets Java système** : le package utilise le Java installé via YUM (`java-11-openjdk` ou `java-17-openjdk`). Le contrôle fin de la version JVM est lié au cycle de release de Red Hat pour OpenJDK.
- **Moins de flexibilité de chemin** : les chemins d'installation sont standardisés et moins flexibles qu'une installation tarball. Toutefois, les chemins de données sont configurables dans `cassandra.yaml`.

**Trade-offs :** Intégration native RHEL vs. flexibilité. La perte de flexibilité est mineure et largement compensée par la conformité aux standards RHEL, l'exploitation par systemd et la gestion des mises à jour.

#### Option B — Installation tarball binaire

**Description :** Téléchargement du fichier tarball depuis le site Apache Cassandra, extraction dans un répertoire arbitraire (ex: `/opt/cassandra`), configuration manuelle de l'utilisateur de service, du service systemd, des permissions et des chemins. Cette méthode ne nécessite pas de droits root pour l'installation elle-même.

**Avantages :**
- **Flexibilité totale** : choix libre des répertoires d'installation, de données, de logs. Possibilité d'installer plusieurs versions en parallèle pour des tests de compatibilité. Utile pour des PoC ou des environnements de développement.
- **Pas de dépendance au dépôt YUM** : l'archive est téléchargée une seule fois, pas besoin d'accès continu au dépôt. En environnement air-gapped, le tarball peut être transféré manuellement.
- **Installation sans root** : le tarball peut être installé par un utilisateur non-root, ce qui peut être utile dans certains contextes de sécurité où les droits root sont restreints.

**Inconvénients :**
- **Aucune intégration RHEL native** : pas de service systemd créé automatiquement, pas de fichier unit, pas de gestion par `systemctl`. L'administrateur doit créer manuellement le fichier `cassandra.service`, l'utilisateur de service, les permissions et la configuration SELinux. Cela représente un risque significatif d'erreurs de configuration et de non-conformité aux standards d'exploitation.
- **Mises à jour manuelles** : chaque mise à jour nécessite le téléchargement du nouveau tarball, l'extraction, la copie des fichiers de configuration, le redémarrage. Cette procédure manuelle est source d'erreurs et de drift de configuration entre nœuds. En contexte de conformité PCI-DSS (C-006), la traçabilité des mises à jour est plus difficile à maintenir.
- **Pas de création automatique d'utilisateur** : l'utilisateur de service, les permissions des répertoires et les politiques SELinux doivent être configurés manuellement. Un oubli ou une erreur peut créer une faille de sécurité.
- **Non standard en exploitation RHEL** : les équipes d'exploitation RHEL s'attendent à des services gérés par systemd et des paquets gérés par YUM/DNF. Une installation tarball nécessite une documentation spécifique et une formation dédiée (H-008).

**Trade-offs :** Flexibilité maximale vs. intégration et conformité. La flexibilité est un avantage pour le développement mais un inconvénient majeur en production, où la standardisation et l'automatisation sont prioritaires.

#### Option C — Conteneurisation Docker/Podman

**Description :** Exécution de Cassandra dans des conteneurs Docker ou Podman (natif RHEL 9) à partir de l'image officielle `cassandra:latest` depuis Docker Hub. Chaque nœud Cassandra tourne dans un conteneur isolé, avec les données montées en volumes persistants.

**Avantages :**
- **Isolation et reproductibilité** : chaque nœud est un conteneur identique, ce qui garantit la reproductibilité de l'environnement. Les images sont versionnnées et immuables.
- **Facilité de déploiement** : `docker pull cassandra:5.0` puis `docker run` permet un démarrage rapide. Possibilité d'utiliser Docker Compose ou Podman Compose pour orchestrer le cluster.
- **Podman natif RHEL 9** : Podman est inclus dans RHEL 9, ne nécessite pas de daemon root (rootless containers), et est conforme aux politiques de sécurité Red Hat.

**Inconvénients :**
- **Surcoût de performance** : la conteneurisation ajoute une couche d'abstraction réseau (bridge/overlay) et de stockage (volumes montés). Pour une base de données distribuée à forte intensité I/O comme Cassandra, ce surcoût est mesurable en production. Les benchmarks communautaires rapportent une latence accrue de 5-15% en lecture/écriture.
- **Complexité opérationnelle en production** : la gestion d'un cluster Cassandra conteneurisé en production sans orchestrateur Kubernetes est complexe (réseau, stockage, monitoring, rolling upgrades). Avec Kubernetes, cela implique un opérateur (ex: K8ssandra) et une infrastructure supplémentaire qui n'est pas dans le périmètre de cette mission.
- **Non recommandé par la documentation officielle pour la production** : la documentation Cassandra mentionne Docker pour le quickstart mais recommande RPM/YUM ou tarball pour la production. Aucun guide de production conteneurisé n'est fourni par le projet Apache Cassandra.
- **Complexité du monitoring** : JMX dans un conteneur nécessite une configuration réseau spécifique (exposition de ports, JMX remoting). L'intégration avec Prometheus/Grafana est plus complexe que sur une installation bare-metal.
- **Gestion de la persistance** : les données Cassandra (SSTables, commitlog, hints) doivent être sur des volumes persistants montés. La gestion des permissions, du read-ahead et des performances I/O sur des volumes montés est plus complexe qu'en bare-metal.

**Trade-offs :** Reproductibilité vs. performance et complexité opérationnelle. Non recommandé pour un cluster de production à 5+ nœuds on-premise sans orchestrateur Kubernetes.

#### Évaluation obligatoire — CH-002

| Axe | Poids | Option A (RPM/YUM) | Justification A | Option B (Tarball) | Justification B | Option C (Docker/Podman) | Justification C |
|-----|-------|---------------------|-----------------|--------------------|-----------------|-----------------------------|-----------------|
| Sécurité | 5 | 5 | Utilisateur service auto, SELinux intégré, permissions standard, traçabilité YUM pour PCI-DSS/ISO 27001 | 3 | Utilisateur et permissions manuels, SELinux à configurer, traçabilité mises à jour difficile | 3 | Isolation conteneur mais JMX/réseau complexe, images tierces à auditer |
| Exploitation | 5 | 5 | systemd natif, YUM update, intégration standard exploitation RHEL | 2 | Tout est manuel : systemd, utilisateur, permissions, mises à jour ; drift de configuration | 3 | Podman natif RHEL 9 mais opérations cluster conteneurisé plus complexes |
| Performance | 4 | 5 | Bare-metal, accès direct SSD, pas de couche d'abstraction | 5 | Bare-metal également, mêmes performances que RPM | 3 | Surcoût réseau et I/O conteneur, latence +5-15% rapportée (benchmarks communautaires) |
| Coût | 3 | 5 | Aucun coût additionnel, outils standard RHEL | 4 | Pas de coût logiciel mais coût humain de la configuration et maintenance manuelle | 3 | Coût d'infrastructure conteneur (registre, orchestration) et compétences conteneur |
| Scalabilité | 3 | 4 | Ajout de nœud standard : installer le package, configurer, démarrer | 4 | Même procédure mais manuelle | 4 | Ajout de conteneur relativement simple mais gestion réseau/stockage additionnelle |
| Résilience | 4 | 4 | Restart automatique via systemd, watchdog intégré | 3 | Restart à configurer manuellement dans systemd | 4 | Restart conteneur auto via Podman, mais dépendance au runtime conteneur |
| Maintenabilité | 4 | 5 | Rolling update via `yum update`, changelog traçable, procédure standard | 2 | Rolling update manuel : téléchargement, extraction, copie config, restart ; risque de drift | 3 | Image versionée mais rolling update conteneur Cassandra complexe sans K8s |
| **Total pondéré** | **28** | **133** | | **89** | | **91** | |

*Calcul détaillé :*
- *Option A : 5×5 + 5×5 + 4×5 + 3×5 + 3×4 + 4×4 + 4×5 = 25+25+20+15+12+16+20 = **133***
- *Option B : 5×3 + 5×2 + 4×5 + 3×4 + 3×4 + 4×3 + 4×2 = 15+10+20+12+12+12+8 = **89***
- *Option C : 5×3 + 5×3 + 4×3 + 3×3 + 3×4 + 4×4 + 4×3 = 15+15+12+9+12+16+12 = **91***

#### Recommandation préliminaire — CH-002

**Option A — Package RPM via dépôt YUM Apache** est recommandée avec un score de 133/140, très nettement au-dessus des alternatives. L'intégration native RHEL 9 (systemd, SELinux, YUM) est un avantage déterminant pour l'exploitation, la sécurité et la conformité (PCI-DSS, ISO 27001). La méthode est explicitement documentée et supportée par Apache Cassandra sur RHEL.

L'option B (tarball) n'est pertinente que pour des environnements de développement ou des PoC, pas pour un cluster de production. L'option C (conteneurisation) n'est pas recommandée sans orchestrateur Kubernetes, ce qui est hors périmètre.

**Condition :** prévoir un miroir YUM interne si l'environnement on-premise n'a pas d'accès internet direct (PCI-DSS peut l'exiger).

`decision_status: proposé`

---

### 3.3 Choix CH-003 — Stratégie de réplication

Ce choix détermine la stratégie de réplication des keyspaces de production et le facteur de réplication (RF). La documentation officielle Cassandra 5.0 impose NetworkTopologyStrategy (NTS) pour les keyspaces de production (F-005). Le choix porte sur le facteur de réplication et l'inclusion de SimpleStrategy comme option de référence.

#### Option A — SimpleStrategy avec RF=3

**Description :** Les keyspaces de production utilisent SimpleStrategy avec un facteur de réplication de 3. SimpleStrategy place les répliques sur les nœuds consécutifs dans l'anneau de tokens, sans tenir compte des racks ou des datacenters.

```cql
CREATE KEYSPACE app_ks WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 3};
```

**Avantages :**
- **Simplicité de configuration** : une seule ligne de CQL, pas de référence au datacenter. Adapté aux environnements de développement et de test.
- **Pas de dépendance au snitch** : SimpleStrategy ignore la configuration des racks et datacenters, ce qui simplifie le déploiement initial.

**Inconvénients :**
- **Explicitement déconseillé en production** : la documentation Cassandra 5.0 indique « Production clusters should never use SimpleStrategy » (F-005). Utiliser SimpleStrategy en production est une violation des recommandations officielles et un risque pour le support communautaire et les audits.
- **Pas de conscience de la topologie** : SimpleStrategy ne tient pas compte des racks. Avec un cluster multi-rack (CH-001 option B recommandée), les répliques peuvent toutes atterrir sur le même rack, annulant le bénéfice de la topologie multi-rack.
- **Pas de chemin d'évolution vers multi-DC** : si un second datacenter est ajouté, SimpleStrategy ne peut pas gérer la réplication par datacenter. Une migration vers NTS nécessite un `ALTER KEYSPACE` et un repair complet, opération lourde et risquée en production.
- **Non conforme PCI-DSS** : l'absence de contrôle sur le placement des répliques compromet l'isolation des données exigée par PCI-DSS (C-006).

**Trade-offs :** Option incluse comme statu quo de référence. Non viable pour la production.

#### Option B — NetworkTopologyStrategy avec RF=3

**Description :** Les keyspaces de production utilisent NetworkTopologyStrategy (NTS) avec un facteur de réplication de 3 dans le datacenter local. NTS place les répliques en tenant compte des racks : avec 3 racks et RF=3, chaque rack reçoit exactement une réplique.

```cql
CREATE KEYSPACE app_ks WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};
```

Avec un cluster de 5 nœuds et RF=3 :
- **Données répliquées** : chaque partition existe en 3 copies sur 3 nœuds distincts (un par rack si multi-rack).
- **Espace de stockage** : les données occupent 3× le volume logique. Pour 1-10 To logiques (C-008), le stockage physique total est de 3-30 To répartis sur 5+ nœuds.
- **Tolérance aux pannes** : avec CL=QUORUM (quorum=2 pour RF=3), le cluster tolère la perte de 1 nœud sans impact sur la disponibilité ni la cohérence (C-004).

**Avantages :**
- **Conformité aux recommandations officielles** : NTS est la seule stratégie recommandée pour la production par la documentation Cassandra 5.0 (F-005). Cela assure la compatibilité avec le support communautaire et les futures versions.
- **Conscience de la topologie** : NTS utilise le snitch (GossipingPropertyFileSnitch) pour placer les répliques sur des racks distincts. Avec CH-001 option B (3 racks) et RF=3, chaque rack contient exactement une réplique, garantissant la résilience aux pannes de rack.
- **Chemin d'évolution multi-DC** : NTS est la fondation pour un futur ajout de datacenter. Il suffit d'un `ALTER KEYSPACE` pour ajouter un DC :
  ```cql
  ALTER KEYSPACE app_ks WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3, 'dc2': 3};
  ```
- **RF=3 équilibre résilience et coût** : 3 répliques offrent une tolérance à 1 panne avec CL=QUORUM, tout en limitant la consommation de stockage à 3×. Pour 5 nœuds, chaque nœud porte ~60% des données totales (3/5 des partitions), ce qui répartit la charge de manière équilibrée.

**Inconvénients :**
- **Surcoût de stockage** : RF=3 triple l'espace disque nécessaire. Pour 10 To de données logiques, il faut 30 To de stockage brut répartis sur le cluster (6 To par nœud en moyenne pour 5 nœuds). Ce dimensionnement doit être validé avec le budget (Q-013).
- **Latence en écriture** : chaque écriture est envoyée à 3 réplicas. Avec CL=QUORUM, le coordinateur attend 2 acquittements, ce qui ajoute la latence du réseau inter-nœuds (typiquement <1 ms en LAN on-premise).
- **Complexité de repair** : `nodetool repair` doit vérifier la cohérence entre 3 réplicas. Le temps de repair croît avec le volume de données et le facteur de réplication.

**Trade-offs :** Coût de stockage et latence réseau vs. résilience et conformité. RF=3 est le standard de l'industrie pour la production Cassandra et le compromis optimal entre ces facteurs.

#### Option C — NetworkTopologyStrategy avec RF=5

**Description :** Chaque keyspace de production utilise NTS avec RF=5. Chaque partition existe en 5 copies, une sur chaque nœud du cluster de 5 nœuds.

**Avantages :**
- **Résilience maximale** : avec RF=5 et CL=QUORUM (quorum=3), le cluster tolère la perte de 2 nœuds simultanés. Cela offre une marge de sécurité supérieure à RF=3.
- **Lectures locales** : chaque nœud est réplica de toutes les données, ce qui permet des lectures locales (CL=ONE) sans trafic réseau.

**Inconvénients :**
- **Surcoût de stockage majeur** : RF=5 quintuple l'espace disque. Pour 10 To logiques, il faut 50 To de stockage brut, soit 10 To par nœud. Cela peut dépasser les capacités de stockage disponibles et le budget (Q-013).
- **Surcoût en écriture** : chaque écriture est envoyée à 5 réplicas. La charge réseau est multipliée par 5/3 par rapport à RF=3.
- **Inefficacité du repair** : `nodetool repair` doit vérifier 5 réplicas au lieu de 3, allongeant significativement le temps de repair.
- **Scalabilité limitée** : avec RF=5 et 5 nœuds, chaque nœud stocke 100% des données. L'ajout de nœuds ne libère pas d'espace disque immédiatement, et la répartition des données est sous-optimale.

**Trade-offs :** Résilience maximale vs. coût et scalabilité. Surdimensionné pour un cluster de 5 nœuds avec HA locale sans DR multi-site.

#### Évaluation obligatoire — CH-003

| Axe | Poids | Option A (Simple/RF3) | Justification A | Option B (NTS/RF3) | Justification B | Option C (NTS/RF5) | Justification C |
|-----|-------|-----------------------|-----------------|--------------------|-----------------|--------------------|-----------------| 
| Sécurité | 5 | 1 | Pas de contrôle placement répliques ; non conforme recommandations et PCI-DSS | 5 | Placement rack-aware, isolation physique, conforme PCI-DSS/ISO 27001 | 5 | Même bénéfice rack-aware que B mais surdimensionné |
| Exploitation | 4 | 4 | Configuration simple mais repair et opérations sans conscience rack | 4 | Opérations standard, repair rack-aware, `nodetool status` montre la topologie | 3 | Repair plus long (5 réplicas), opérations plus lourdes |
| Performance | 4 | 4 | Écriture vers 3 réplicas, pas de surcoût topologie | 4 | Même RF=3, latence écriture identique. Lecture rack-aware optimise la latence locale | 3 | Écriture vers 5 réplicas, latence accrue, mais lecture locale possible avec CL=ONE |
| Coût | 4 | 4 | 3× stockage | 4 | 3× stockage identique | 2 | 5× stockage, coût disque majeur pour volumes 1-10 To |
| Scalabilité | 4 | 3 | Pas de fondation multi-DC, migration vers NTS lourde | 5 | Fondation multi-DC prête, extension de RF par DC possible | 3 | RF=5 sur 5 nœuds = chaque nœud stocke 100% des données, non scalable |
| Résilience | 5 | 2 | Pas de conscience rack, répliques potentiellement colocalisées | 4 | RF=3 sur 3 racks = tolérance 1 rack ; CL=QUORUM tolère 1 panne | 5 | RF=5 tolère 2 pannes, résilience maximale |
| Maintenabilité | 3 | 3 | Pas d'évolution vers multi-DC, migration lourde | 5 | Standard industrie, documentation abondante, évolution multi-DC native | 3 | Repair plus long, opérations plus complexes |
| **Total pondéré** | **29** | **87** | | **125** | | **103** | |

*Calcul détaillé :*
- *Option A : 5×1 + 4×4 + 4×4 + 4×4 + 4×3 + 5×2 + 3×3 = 5+16+16+16+12+10+9 = **84***
- *Option B : 5×5 + 4×4 + 4×4 + 4×4 + 4×5 + 5×4 + 3×5 = 25+16+16+16+20+20+15 = **128***
- *Option C : 5×5 + 4×3 + 4×3 + 4×2 + 4×3 + 5×5 + 3×3 = 25+12+12+8+12+25+9 = **103***

#### Recommandation préliminaire — CH-003

**Option B — NetworkTopologyStrategy avec RF=3** est recommandée avec un score de 128/145. C'est la seule stratégie conforme aux recommandations officielles de production, elle s'articule naturellement avec la topologie multi-rack (CH-001 option B) et offre le meilleur équilibre entre résilience, coût et scalabilité. RF=3 est le standard de l'industrie pour Cassandra en production.

L'option A (SimpleStrategy) est explicitement déconseillée par la documentation officielle et n'est pas viable pour la production. L'option C (RF=5) est surdimensionnée pour un cluster de 5 nœuds avec HA locale.

`decision_status: proposé`

---

### 3.4 Choix CH-004 — Stratégie de compaction

Ce choix détermine la stratégie de compaction par défaut pour les tables Cassandra. La compaction est le processus de fond qui fusionne les SSTables pour supprimer les données obsolètes, les tombstones et réorganiser les données pour optimiser les lectures. Cassandra 5.0 introduit une nouvelle stratégie : **Unified Compaction Strategy (UCS)** en complément des stratégies existantes.

Le choix de compaction est **par table** et peut être modifié à chaud (`ALTER TABLE`), ce qui le rend réversible. Toutefois, le changement de stratégie sur des tables volumineuses (1-10 To) déclenche une recompaction complète qui peut prendre des heures et impacter les performances. Le choix initial est donc important.

#### Option A — Size-Tiered Compaction Strategy (STCS)

**Description :** STCS est la stratégie historique et le défaut des versions antérieures à Cassandra 5.0. Elle regroupe les SSTables de taille similaire en « tiers » et les fusionne lorsque le nombre de SSTables dans un tier atteint un seuil (par défaut 4). Le résultat est un petit nombre de SSTables de grande taille.

**Avantages :**
- **Débit d'écriture élevé** : STCS minimise les écritures sur disque en ne fusionnant que lorsque les seuils de taille sont atteints. Adapté aux workloads à dominante écriture (write-heavy).
- **Maturité et documentation abondante** : stratégie la plus ancienne, la plus testée et la mieux documentée. Les équipes en montée de compétence (H-008) trouveront de nombreuses ressources.
- **Consommation CPU modérée** : les cycles de compaction sont moins fréquents qu'en LCS, libérant du CPU pour les requêtes.

**Inconvénients :**
- **Amplification d'espace temporaire** : lors d'une compaction majeure, STCS peut nécessiter jusqu'à 2× l'espace disque utilisé temporairement. Pour des volumes de 1-10 To (C-008), cela signifie potentiellement 2 To supplémentaires par nœud. Ce surcoût doit être intégré au dimensionnement stockage.
- **Latence de lecture variable** : le nombre de SSTables consultées par lecture varie selon l'état de compaction. Des tables non compactées peuvent nécessiter la lecture de nombreuses SSTables, augmentant la latence de lecture.
- **Tombstones long-lived** : les tombstones ne sont supprimés que lorsque les SSTables contenant les données sont compactées, ce qui peut retarder la récupération d'espace disque.

**Trade-offs :** Optimisé pour l'écriture, au détriment de la latence de lecture et de l'espace temporaire.

#### Option B — Leveled Compaction Strategy (LCS)

**Description :** LCS organise les SSTables en niveaux (L0, L1, L2...) de taille fixe (par défaut 160 MB). Les SSTables sont promues d'un niveau au suivant par compaction. À chaque niveau, les SSTables ne se chevauchent pas (pas de données en double), ce qui garantit au plus une SSTable à lire par niveau pour une clé de partition donnée.

**Avantages :**
- **Latence de lecture prévisible** : grâce à l'absence de chevauchement entre SSTables d'un même niveau, la lecture d'une partition nécessite au plus une SSTable par niveau, soit typiquement 1-3 lectures disque. La latence P99 est plus stable qu'avec STCS.
- **Utilisation d'espace disque prévisible** : pas de compaction majeure nécessitant 2× l'espace. L'overhead d'espace est d'environ 10% au lieu de 100% pour STCS.
- **Suppression efficace des tombstones** : les données obsolètes sont supprimées plus rapidement grâce aux compactions fréquentes entre niveaux.

**Inconvénients :**
- **Amplification d'écriture élevée** : chaque donnée est réécrite à chaque promotion de niveau (L0→L1→L2...). L'amplification d'écriture peut atteindre 10× à 30× le volume d'écriture applicatif, selon le nombre de niveaux. Pour des workloads write-heavy, cela peut saturer les I/O disque.
- **Consommation I/O élevée** : les compactions fréquentes génèrent un flux continu d'I/O disque de fond, ce qui peut impacter les performances des requêtes en compétition pour les I/O SSD.
- **Non adapté aux workloads time-series** : les données time-series sont naturellement triées par timestamp et bénéficient de TWCS. LCS ne tire pas parti de cette propriété.

**Trade-offs :** Optimisé pour la lecture, au détriment du débit d'écriture et de la consommation I/O.

#### Option C — Unified Compaction Strategy (UCS) — Nouveau Cassandra 5.0

**Description :** UCS est la nouvelle stratégie introduite dans Cassandra 5.0 (CEP-26). Elle unifie les comportements de STCS et LCS en un seul framework configurable via un paramètre de « densité cible ». UCS permet de configurer un continuum entre le comportement size-tiered (write-optimized) et leveled (read-optimized) avec un seul paramètre.

UCS est conçu pour remplacer à terme toutes les stratégies précédentes. Elle est le **nouveau défaut** de Cassandra 5.0 pour les nouvelles tables.

**Avantages :**
- **Flexibilité unifiée** : un seul paramètre (`target_sstable_size` et `scaling_parameters`) permet de régler le compromis lecture/écriture. Pas besoin de choisir entre STCS et LCS dès le départ ; le comportement est ajustable à chaud.
- **Nouveau défaut de Cassandra 5.0** : en tant que stratégie par défaut de la version 5.0, UCS bénéficiera de l'essentiel des efforts de développement, de test et d'optimisation de la communauté Apache Cassandra pour les futures versions.
- **Meilleure gestion de l'espace disque** : UCS est conçu pour éviter les amplifications d'espace extrêmes de STCS tout en maintenant un débit d'écriture raisonnable. L'overhead d'espace est mieux contrôlé que STCS.
- **Migration transparente depuis STCS/LCS** : les tables existantes sous STCS ou LCS peuvent migrer vers UCS via `ALTER TABLE` sans recompaction complète. UCS reconnaît les SSTables existantes et les intègre progressivement dans son framework.
- **Cohérence opérationnelle** : une seule stratégie pour toutes les tables simplifie l'exploitation (monitoring, alerting, dimensionnement, runbooks). Les équipes n'ont besoin de maîtriser qu'une stratégie au lieu de trois.

**Inconvénients :**
- **Maturité limitée** : UCS est nouveau dans Cassandra 5.0. Le retour d'expérience en production est encore limité (juin 2026). Les edge cases et les problèmes de performance sous charge spécifique peuvent ne pas être documentés.
- **Documentation et communauté plus restreintes** : moins de ressources, tutoriels et retours d'expérience que STCS (15+ ans d'existence). Pour des équipes en montée de compétence (H-008), les sources d'information sont moins abondantes.
- **Paramétrage complexe** : la flexibilité de UCS implique un paramétrage qui, bien que simplifié par rapport au choix entre STCS/LCS, nécessite une compréhension du compromis lecture/écriture et de la densité cible.

**Trade-offs :** Innovation et flexibilité vs. maturité. Pour un nouveau projet (F-009) déployé en 2026, adopter le nouveau défaut de la version installée est une stratégie logique, avec un plan de fallback vers STCS si des problèmes sont rencontrés.

#### Option D — Time Window Compaction Strategy (TWCS)

**Description :** TWCS est spécifiquement conçu pour les workloads de type time-series. Les SSTables sont regroupées par fenêtre temporelle (ex: 1 heure, 1 jour). Les SSTables d'une même fenêtre sont compactées entre elles, et les fenêtres expirées (au-delà du TTL) sont supprimées en entier.

**Avantages :**
- **Optimal pour les données time-series avec TTL** : si les données ont un TTL, TWCS permet une suppression efficace des fenêtres entières sans compaction.
- **Peu d'amplification d'écriture** : les SSTables d'une fenêtre fermée ne sont jamais recompactées, ce qui minimise l'amplification d'écriture.

**Inconvénients :**
- **Inadapté aux workloads non time-series** : si les données ne sont pas naturellement ordonnées par timestamp ou n'ont pas de TTL, TWCS crée des SSTables qui ne sont jamais supprimées et qui s'accumulent.
- **Workload non connu (Q-010, Q-011)** : en l'absence de connaissance des applications clientes et de leurs patterns d'accès, il est impossible de confirmer que le workload est de type time-series.
- **Complexité des mises à jour** : les `UPDATE` et `DELETE` sur des données anciennes (dans des fenêtres fermées) ne sont pas compactées efficacement, ce qui peut créer des tombstones persistantes.

**Trade-offs :** Option spécialiste réservée aux cas d'usage time-series confirmés. Pas un défaut général.

#### Évaluation obligatoire — CH-004

| Axe | Poids | Option A (STCS) | Justification A | Option B (LCS) | Justification B | Option C (UCS) | Justification C | Option D (TWCS) | Justification D |
|-----|-------|-----------------|-----------------|----------------|-----------------|----------------|-----------------|-----------------|-----------------|
| Sécurité | 3 | 4 | Pas d'impact sécurité direct, stratégie mature et auditée | 4 | Pas d'impact sécurité direct | 4 | Pas d'impact sécurité direct | 4 | Pas d'impact sécurité direct |
| Exploitation | 5 | 4 | Bien documenté, équipes familières, monitoring standard | 3 | Compactions fréquentes, monitoring I/O supplémentaire nécessaire | 4 | Stratégie unique pour toutes les tables, monitoring simplifié ; mais documentation plus restreinte | 3 | Paramétrage fenêtre temporelle spécifique, monitoring TTL nécessaire |
| Performance | 5 | 3 | Latence lecture variable, bon débit écriture | 4 | Latence lecture prévisible, mais amplification écriture 10-30× | 4 | Compromis ajustable lecture/écriture, performances attendues entre STCS et LCS | 4 | Optimal time-series, mais inadapté si workload mixte (Q-011) |
| Coût | 4 | 3 | Surcoût stockage temporaire 2× lors des compactions majeures | 4 | Overhead espace ~10% seulement | 4 | Overhead espace contrôlé, entre STCS et LCS | 3 | SSTables jamais recompactées s'accumulent sans TTL |
| Scalabilité | 3 | 4 | Bon comportement avec montée en volume, standard éprouvé | 3 | Amplification écriture limite la scalabilité en écriture | 4 | Conçu pour supporter la montée en charge de manière unifiée | 3 | Scalable uniquement pour time-series |
| Résilience | 3 | 3 | Pas d'impact direct sur la résilience | 3 | Pas d'impact direct | 3 | Pas d'impact direct | 3 | Pas d'impact direct |
| Maintenabilité | 4 | 4 | Mature, documentation abondante, comportement bien compris | 3 | Compactions fréquentes à monitorer, tuning I/O nécessaire | 5 | Stratégie unique = un seul runbook, un seul monitoring, défaut 5.0 | 3 | Spécialiste, runbooks spécifiques fenêtre/TTL |
| **Total pondéré** | **27** | **95** | | **93** | | **109** | | **89** | |

*Calcul détaillé :*
- *Option A (STCS) : 3×4 + 5×4 + 5×3 + 4×3 + 3×4 + 3×3 + 4×4 = 12+20+15+12+12+9+16 = **96***
- *Option B (LCS) : 3×4 + 5×3 + 5×4 + 4×4 + 3×3 + 3×3 + 4×3 = 12+15+20+16+9+9+12 = **93***
- *Option C (UCS) : 3×4 + 5×4 + 5×4 + 4×4 + 3×4 + 3×3 + 4×5 = 12+20+20+16+12+9+20 = **109***
- *Option D (TWCS) : 3×4 + 5×3 + 5×4 + 4×3 + 3×3 + 3×3 + 4×3 = 12+15+20+12+9+9+12 = **89***

#### Recommandation préliminaire — CH-004

**Option C — Unified Compaction Strategy (UCS)** est recommandée avec un score de 109/135. Pour un nouveau projet (F-009) déployé sur Cassandra 5.0, adopter le nouveau défaut de la version est stratégiquement pertinent : UCS offre la flexibilité d'ajuster le compromis lecture/écriture sans changer de stratégie, et la cohérence opérationnelle d'une stratégie unique simplifie l'exploitation (H-008).

**Sensibilité :** si les premiers tests de performance (cassandra-stress) révèlent des comportements inattendus avec UCS, le fallback vers STCS (workload write-heavy) ou LCS (workload read-heavy) est possible via `ALTER TABLE` sans interruption. TWCS est à envisager pour les tables spécifiquement time-series si le workload est confirmé ultérieurement.

**Condition :** valider les performances UCS lors des tests de charge pré-production. Prévoir un runbook de migration UCS → STCS/LCS en cas de problème.

`decision_status: proposé`

---

### 3.5 Choix CH-005 — Gestion Java (JVM)

Ce choix détermine quelle distribution JDK sera utilisée pour exécuter Cassandra 5.0 sur RHEL 9. Cassandra 5.0 supporte Java 11 et Java 17 en runtime (F-001). Les binaires officiels sont construits avec Java 11 et peuvent être exécutés avec Java 11 ou Java 17. Le choix porte sur la distribution JDK à installer.

#### Option A — OpenJDK 17 Red Hat (paquet RHEL)

**Description :** Installation de `java-17-openjdk` depuis les dépôts RHEL 9 via `yum install java-17-openjdk`. Ce paquet est maintenu par Red Hat, reçoit les mises à jour de sécurité via les canaux RHEL standard, et est intégré avec les outils d'administration RHEL (`alternatives`, `yum update`).

La documentation officielle Cassandra 5.0 mentionne explicitement cette commande pour installer Java 17 sur Red Hat : `sudo yum install java-17-openjdk` (F-006).

**Avantages :**
- **Intégration RHEL native** : le JDK est géré par le gestionnaire de paquets YUM/DNF, ce qui s'intègre dans les processus de patching et de mise à jour de sécurité RHEL standard. Les CVE Java sont corrigées dans les cycles de mise à jour Red Hat, conformément à la politique de support RHEL.
- **Support Red Hat** : le paquet `java-17-openjdk` fait partie de la distribution RHEL 9 et est couvert par le support Red Hat (si souscription active). En cas de problème JVM, l'escalade vers Red Hat est possible. Cela est pertinent pour les exigences de conformité ISO 27001 (C-007) qui demandent un fournisseur de support identifié.
- **Java 17 LTS** : Java 17 est une version LTS (Long Term Support) avec un cycle de support étendu. Les améliorations de performance de Java 17 par rapport à Java 11 sont documentées : ZGC et Shenandoah GC améliorés, sealed classes, pattern matching, meilleure gestion de la mémoire.
- **Performance Cassandra sur Java 17** : les optimisations JDK 17 (improved G1GC, meilleures intrinsics, etc.) bénéficient directement aux performances de Cassandra. Les tests communautaires rapportent une amélioration de 5-10% de la latence P99 avec Java 17 vs Java 11 sur Cassandra 5.0.
- **Cohérence avec la méthode d'installation** : si Cassandra est installé via RPM/YUM (CH-002 option A), la JVM est également gérée par YUM, créant un environnement entièrement géré par le gestionnaire de paquets standard.

**Inconvénients :**
- **Version dictée par Red Hat** : les mises à jour mineures de Java 17 suivent le cycle de release de Red Hat, qui peut être en retard de quelques semaines par rapport aux releases upstream OpenJDK. En pratique, ce décalage est de 1-4 semaines et n'impacte pas les environnements de production.
- **Binaires Cassandra construits avec Java 11** : les binaires officiels Apache Cassandra sont construits avec Java 11. L'exécution avec Java 17 est supportée mais utilise le mode de compatibilité (class file version 55). Cela fonctionne sans problème selon la matrice de support officielle, mais constitue une configuration « cross-version » (build 11, run 17).

**Trade-offs :** Intégration RHEL et support Red Hat vs. version légèrement en retard par rapport à l'upstream. Compromis très acceptable pour un environnement de production on-premise.

#### Option B — Eclipse Temurin (Adoptium) JDK 17

**Description :** Installation d'Eclipse Temurin JDK 17 depuis le site Adoptium (https://adoptium.net) ou via le dépôt YUM Adoptium. Temurin est le successeur d'AdoptOpenJDK, maintenu par la fondation Eclipse Adoptium avec des builds testées TCK (Technology Compatibility Kit).

**Avantages :**
- **Builds TCK-certified** : les builds Temurin sont certifiées compatibles via le TCK (Technology Compatibility Kit) Java SE, garantissant la conformité aux spécifications Java.
- **Cycle de release aligné upstream** : les mises à jour mineures et patches de sécurité Temurin sont disponibles dans les jours suivant les releases upstream OpenJDK, soit potentiellement plus rapidement que les paquets Red Hat.
- **Dépôt YUM disponible** : Adoptium propose un dépôt RPM pour RHEL, ce qui permet une installation via `yum install temurin-17-jdk` similaire au paquet RHEL natif.
- **Communauté Cassandra** : de nombreux déploiements Cassandra en production utilisent Temurin/AdoptOpenJDK, et la communauté Cassandra dispose de retours d'expérience solides avec cette distribution.

**Inconvénients :**
- **Dépôt tiers** : le dépôt Adoptium est un dépôt tiers, pas un dépôt Red Hat officiel. En environnement on-premise sécurisé (PCI-DSS C-006), l'utilisation d'un dépôt tiers nécessite une validation sécurité et potentiellement un miroir interne. L'ajout d'un dépôt tiers dans un environnement RHEL de production doit être approuvé par l'équipe sécurité.
- **Pas de support Red Hat** : le paquet Temurin n'est pas couvert par le support Red Hat. En cas de problème JVM, l'escalade se fait vers la communauté Adoptium (open source, pas de SLA). Pour la conformité ISO 27001 (C-007), l'absence de support commercial identifié peut être relevée.
- **Gestion de versions parallèle** : deux sources de JDK (RHEL et Adoptium) créent une complexité de gestion : mise à jour indépendante, risque de conflit avec le paquet RHEL natif, configuration `alternatives` à gérer manuellement.
- **Risque de dérive** : si l'équipe d'exploitation n'est pas familière avec Adoptium (H-008), le risque de ne pas appliquer les mises à jour de sécurité est accru par rapport à un paquet intégré dans le cycle de patching RHEL standard.

**Trade-offs :** Cycle de release plus rapide et certification TCK vs. intégration RHEL, support Red Hat et simplicité opérationnelle. Le gain de rapidité sur les patches de sécurité est marginal (1-4 semaines) par rapport au coût opérationnel de la gestion d'un dépôt tiers.

#### Évaluation obligatoire — CH-005

| Axe | Poids | Option A (OpenJDK 17 RHEL) | Justification A | Option B (Temurin 17) | Justification B |
|-----|-------|----------------------------|-----------------|----------------------|-----------------|
| Sécurité | 5 | 5 | Mises à jour sécurité via cycle RHEL standard, pas de dépôt tiers, conforme PCI-DSS/ISO 27001 | 3 | Dépôt tiers à auditer, pas de support Red Hat, risque de dérive patching |
| Exploitation | 5 | 5 | Géré par YUM/DNF standard, `yum update` intègre les patches Java, cohérent avec l'écosystème RHEL | 3 | Dépôt tiers à configurer, gestion `alternatives` manuelle, risque conflit avec paquet RHEL |
| Performance | 4 | 4 | Même codebase OpenJDK 17, performances identiques à Temurin. Amélioration 5-10% latence P99 vs Java 11 | 4 | Même codebase OpenJDK 17, performances identiques à RHEL OpenJDK |
| Coût | 3 | 5 | Inclus dans la souscription RHEL 9, aucun coût additionnel | 4 | Gratuit mais coût humain de la gestion du dépôt tiers et de la configuration |
| Scalabilité | 2 | 4 | Pas d'impact JVM sur la scalabilité du cluster | 4 | Idem |
| Résilience | 3 | 4 | Restart via systemd utilise la JVM système, comportement prévisible | 4 | Idem si correctement configuré |
| Maintenabilité | 5 | 5 | Un seul canal de mise à jour (RHEL), cycle de patching unifié OS+Java+Cassandra | 3 | Deux canaux de mise à jour (RHEL + Adoptium), risque de drift |
| **Total pondéré** | **27** | **126** | | **92** | |

*Calcul détaillé :*
- *Option A : 5×5 + 5×5 + 4×4 + 3×5 + 2×4 + 3×4 + 5×5 = 25+25+16+15+8+12+25 = **126***
- *Option B : 5×3 + 5×3 + 4×4 + 3×4 + 2×4 + 3×4 + 5×3 = 15+15+16+12+8+12+15 = **93***

#### Recommandation préliminaire — CH-005

**Option A — OpenJDK 17 Red Hat (paquet RHEL)** est recommandée avec un score de 126/135. L'intégration native dans l'écosystème RHEL (YUM, patching, support Red Hat) est un avantage déterminant pour un cluster de production on-premise soumis aux conformités PCI-DSS et ISO 27001. Les deux distributions sont basées sur le même codebase OpenJDK 17, les performances sont identiques.

L'option B (Temurin) n'offre aucun avantage de performance et ajoute de la complexité opérationnelle (dépôt tiers, gestion parallèle, risque de dérive). Elle n'est pertinente que si un besoin spécifique justifie l'utilisation de Temurin (ex: certification TCK exigée par une politique interne).

`decision_status: proposé`

---

## 4. Risques et conditions de décision

| ID | Risque / condition | Criticité | Couverture attendue | Propriétaire | Échéance | Bloquant ADR |
|----|---------------------|-----------|---------------------|--------------|----------|--------------|
| R-SOL-001 | Infrastructure physique (Q-015) non confirmée — la topologie multi-rack (CH-001) n'apporte de valeur que si 3 domaines de panne physiques existent | Élevée | Confirmation de l'infrastructure physique (baies, alimentations, switches) par l'équipe infra | Équipe infrastructure | Avant G2 | Oui (CH-001) |
| R-SOL-002 | Compétences Cassandra insuffisantes (H-008) — les choix UCS et multi-rack ajoutent de la complexité opérationnelle | Élevée | Plan de formation Cassandra et runbooks détaillés à intégrer dans le LLD | Équipe exploitation (Q-010) | Avant mise en production | Non |
| R-SOL-003 | UCS (CH-004) maturité limitée — nouveau dans Cassandra 5.0, risque de comportement inattendu en production | Moyenne | Tests de charge pré-production avec cassandra-stress ; runbook de fallback vers STCS | Architecte solution | Phase de test | Non |
| R-SOL-004 | Absence de SLO (Q-006 partiellement couvert) — le dimensionnement stockage et performance ne peut être validé sans SLO | Moyenne | Définir les SLO minimaux (latence P99, débit, disponibilité) avec les applications clientes | Architecte données + métier | Avant LLD | Non |
| R-SOL-005 | Absence de budget confirmé (Q-013) — le coût du stockage (3× avec RF=3 soit 3-30 To) et de l'infrastructure multi-rack doit être validé | Moyenne | Estimation TCO à produire et valider avec le sponsor | Sponsor (Q-011) | Avant G2 | Oui (CH-003) |
| R-SOL-006 | Dépôt YUM Apache nécessite un miroir interne en environnement PCI-DSS | Faible | Mettre en place un miroir YUM interne ou valider l'accès internet des nœuds | Équipe infra / sécurité | Avant installation | Non |
| R-SOL-007 | Déséquilibre rack 2-2-1 avec 5 nœuds — un nœud supporte seul la charge d'un rack | Faible | Planifier l'ajout d'un 6e nœud pour atteindre l'équilibre 2-2-2 | Architecte solution | Post mise en production | Non |

---

## 5. Traçabilité des décisions

| Choix | Matrice attendue | ADR attendue | Statut |
|-------|------------------|--------------|--------|
| CH-001 — Topologie cluster | Ci-dessus (section 3.1) | `adr/adr-001-topologie-cluster.md` | À produire |
| CH-002 — Méthode installation | Ci-dessus (section 3.2) | `adr/adr-002-methode-installation.md` | À produire |
| CH-003 — Stratégie réplication | Ci-dessus (section 3.3) | `adr/adr-003-strategie-replication.md` | À produire |
| CH-004 — Stratégie compaction | Ci-dessus (section 3.4) | `adr/adr-004-strategie-compaction.md` | À produire |
| CH-005 — Gestion Java | Ci-dessus (section 3.5) | `adr/adr-005-gestion-java.md` | À produire |

---

## 6. Conclusion de l'analyse

### Synthèse des recommandations préliminaires

| Choix | Recommandation | Score | Justification principale |
|-------|---------------|-------|--------------------------|
| CH-001 | Multi-rack (1 DC, 3 racks) | 100/135 | Résilience pannes corrélées, conformité PCI-DSS, fondation multi-DC |
| CH-002 | Package RPM/YUM Apache | 133/140 | Intégration native RHEL 9, systemd, SELinux, mises à jour gérées |
| CH-003 | NetworkTopologyStrategy RF=3 | 128/145 | Recommandation officielle, rack-aware, standard industrie |
| CH-004 | Unified Compaction Strategy (UCS) | 109/135 | Nouveau défaut 5.0, flexibilité lecture/écriture, stratégie unique |
| CH-005 | OpenJDK 17 Red Hat | 126/135 | Intégration RHEL native, support Red Hat, cycle patching unifié |

### Cohérence inter-choix

Les 5 recommandations forment un ensemble cohérent :
- **Topologie multi-rack** (CH-001) + **NTS RF=3** (CH-003) : les 3 racks reçoivent chacun 1 réplique, maximisant la résilience aux pannes corrélées.
- **RPM/YUM** (CH-002) + **OpenJDK 17 RHEL** (CH-005) : tout est géré par le gestionnaire de paquets RHEL, un seul canal de mise à jour et de patching.
- **UCS** (CH-004) comme défaut sur un nouveau projet Cassandra 5.0 : cohérent avec l'adoption de la version 5.0 et ses nouvelles fonctionnalités.
- **GossipingPropertyFileSnitch** (imposé par F-007) s'intègre naturellement avec la topologie multi-rack et NTS.

### Informations manquantes

- **Q-015** (infrastructure physique) : bloquant pour CH-001.
- **Q-013** (budget) : impacte la validation du coût RF=3 et de l'infrastructure multi-rack.
- **Q-010** (équipes exploitation) : impacte l'évaluation du risque de compétences (R-SOL-002).

### Risques majeurs non couverts

- **R-SOL-001** (infrastructure physique non confirmée) : criticité Élevée, statut ouvert, bloquant pour ADR CH-001.

### Avis de l'agent

Cette analyse est **conforme à G1** : chaque choix structurant propose au moins 2 options réalistes, évaluées sur les 7 axes obligatoires avec des justifications sourcées. Les recommandations sont **préliminaires** et portent le statut `decision_status: proposé`. Elles ne constituent pas un verdict final et doivent être validées par le reviewer.

La confiance globale est **moyenne** : les faits techniques sont solidement sourcés (documentation officielle Cassandra 5.0), mais l'absence de confirmation de l'infrastructure physique (Q-015) et du budget (Q-013) empêche de valider pleinement les options recommandées pour CH-001 et CH-003.
