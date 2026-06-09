---
title: "Options d'architecture solution"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-solution-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'architecture solution

## Conventions

**Notation des matrices de décision** : chaque critère est pondéré (poids de 1 à 5). Chaque option est notée de 1 (faible) à 5 (excellent). Le score pondéré = poids × note. L'option recommandée est celle avec le score total le plus élevé.

---

## 1. Topologie du cluster

### 1.1 Options

#### Option A — 3 nœuds (RF=3)

- **Description** : Cluster minimal production. 3 nœuds répartis sur 3 racks. RF=3, consistance LOCAL_QUORUM.
- **Avantages** :
  - Coût matériel minimal
  - Simple à opérer et à comprendre
  - Suffisant pour des workloads modérés
- **Inconvénients** :
  - Tolérance à 1 seule panne nœud (LOCAL_QUORUM exige 2/3 nœuds)
  - Aucune marge de manœuvre pour maintenance rolling (1 nœud down = cluster en mode dégradé)
  - Performances dégradées pendant les réparations et compactions sur un nœud en maintenance
- **Risques** : Un nœud en maintenance + une panne imprévue = perte de quorum et indisponibilité.

#### Option B — 5 nœuds (RF=3)

- **Description** : 5 nœuds répartis sur 3 racks (2+2+1 ou 2+2+1 en round-robin). RF=3, consistance LOCAL_QUORUM.
- **Avantages** :
  - Tolérance à 2 pannes simultanées (quorum toujours atteint tant que les réplicas sont distribués)
  - Maintenance rolling confortable (1 nœud down pour maintenance, tolérance à 1 panne supplémentaire)
  - Meilleure distribution de la charge en lecture/écriture
  - Compactions et réparations moins impactantes (charge répartie sur plus de nœuds)
- **Inconvénients** :
  - Coût matériel +67% vs 3 nœuds
  - Distribution des racks non symétrique (3 racks pour 5 nœuds → 2+2+1)
- **Risques** : Distribution de rack asymétrique nécessitant une attention particulière au placement des tokens.

#### Option C — 6 nœuds (RF=3)

- **Description** : 6 nœuds répartis sur 3 racks (2+2+2). RF=3, consistance LOCAL_QUORUM.
- **Avantages** :
  - Distribution parfaitement symétrique sur 3 racks
  - Excellente tolérance aux pannes et maintenance rolling
  - Capacité de stockage et de débit supérieure
  - Possibilité d'augmenter à RF=3 avec 2 réplicas par rack pour une meilleure localité
- **Inconvénients** :
  - Coût matériel doublé vs 3 nœuds
  - Surdimensionnement possible pour un workload initial modéré
- **Risques** : Coût opérationnel plus élevé (monitoring, maintenance de 6 nœuds).

### 1.2 Matrice de décision

| Critère | Poids | 3 nœuds | 5 nœuds | 6 nœuds |
|---|:---:|:---:|:---:|:---:|
| Haute disponibilité | 5 | 2 (10) | 4 (20) | 5 (25) |
| Tolérance maintenance rolling | 5 | 1 (5) | 4 (20) | 5 (25) |
| Coût matériel | 3 | 5 (15) | 3 (9) | 2 (6) |
| Simplicité opérationnelle | 3 | 5 (15) | 3 (9) | 3 (9) |
| Performance / capacité | 4 | 2 (8) | 4 (16) | 5 (20) |
| Symétrie des racks | 2 | 5 (10) | 2 (4) | 5 (10) |
| **Score total** | | **63** | **78** | **95** |

### 1.3 Recommandation préliminaire

**Option C — 6 nœuds (RF=3, 3 racks de 2 nœuds)** est recommandée pour un environnement industriel critique. La symétrie parfaite des racks simplifie l'opération et le raisonnement sur la tolérance aux pannes. La maintenance rolling est confortable : un nœud arrêté ne met jamais en risque la disponibilité.

**Si le budget est contraint**, l'Option B (5 nœuds) est un compromis acceptable, avec une attention particulière sur la distribution de rack asymétrique.

L'Option A (3 nœuds) est **déconseillée** pour un environnement industriel en raison de l'absence de marge lors des maintenances.

---

## 2. Méthode d'installation

### 2.1 Options

#### Option A — Tarball (archive binaire)

- **Description** : Téléchargement de l'archive `apache-cassandra-5.0.x-bin.tar.gz` sur le bastion, transfert et extraction manuelle sur chaque nœud.
- **Avantages** :
  - Contrôle total sur l'emplacement d'installation
  - Pas de dépendance à un gestionnaire de paquets
  - Processus simple et compréhensible
- **Inconvénients** :
  - Pas d'intégration systemd native (unit file à créer manuellement)
  - Gestion manuelle des mises à jour
  - Pas de gestion des dépendances automatique
  - Difficulté de traçabilité des versions installées

#### Option B — RPM via dépôt miroir interne

- **Description** : Création d'un dépôt YUM/DNF miroir interne avec les RPM Cassandra et ses dépendances. Installation via `dnf install cassandra`.
- **Avantages** :
  - Installation standard RHEL (intégration systemd, scripts post-install)
  - Gestion centralisée des versions via le dépôt
  - `dnf history` pour la traçabilité
  - Gestion automatique des dépendances
  - Processus de mise à jour reproductible (`dnf update`)
- **Inconvénients** :
  - Mise en place initiale du dépôt miroir (temps de setup)
  - Nécessité de maintenir le dépôt à jour (processus de synchronisation)
  - Dépend de la disponibilité de RPM officiels (le projet Cassandra fournit des RPM)

#### Option C — Conteneurs (Podman rootless)

- **Description** : Construction d'une image OCI Cassandra sur le bastion, transfert via `podman save/load`, exécution en Podman rootless sur chaque nœud.
- **Avantages** :
  - Image immuable, reproductible
  - Isolation du processus
  - Rollback facilité (retour à une image précédente)
- **Inconvénients** :
  - Couche d'abstraction réseau et stockage ajoutant de la complexité (performance I/O, port mapping)
  - Complexité opérationnelle accrue pour un SGBD (volumes persistants, lifecycle)
  - Latence potentielle sur les I/O disque (overlay filesystem)
  - Debugging plus complexe (logs, accès aux fichiers de données)
  - Peu aligné avec les pratiques opérationnelles standard des équipes DBA industrielles
  - Gestion des ressources (cgroups, limites mémoire) à configurer explicitement

### 2.2 Matrice de décision

| Critère | Poids | Tarball | RPM / dépôt miroir | Conteneurs (Podman) |
|---|:---:|:---:|:---:|:---:|
| Intégration RHEL 9 (systemd, SELinux) | 5 | 2 (10) | 5 (25) | 3 (15) |
| Maintenabilité / mises à jour | 5 | 2 (10) | 5 (25) | 4 (20) |
| Simplicité opérationnelle | 4 | 3 (12) | 5 (20) | 2 (8) |
| Performance I/O | 4 | 5 (20) | 5 (20) | 3 (12) |
| Traçabilité / audit | 3 | 2 (6) | 5 (15) | 4 (12) |
| Facilité de mise en place initiale | 2 | 5 (10) | 3 (6) | 2 (4) |
| Compatibilité air-gapped | 4 | 4 (16) | 5 (20) | 3 (12) |
| **Score total** | | **84** | **131** | **83** |

### 2.3 Recommandation préliminaire

**Option B — RPM via dépôt miroir interne** est fortement recommandée. L'intégration native avec RHEL 9 (systemd, dnf, SELinux), la traçabilité des versions et la reproductibilité des mises à jour en font la méthode la plus adaptée à un environnement industriel auditable.

Le surcoût initial de mise en place du dépôt miroir est rapidement amorti par la simplification des opérations jour 2 (mises à jour, patches de sécurité).

---

## 3. Stratégie de compaction

### 3.1 Options

#### Option A — SizeTieredCompactionStrategy (STCS)

- **Description** : Stratégie par défaut de Cassandra. Fusionne les SSTables de taille similaire.
- **Avantages** :
  - Bonnes performances en écriture (write-optimized)
  - Faible overhead de compaction en régime normal
- **Inconvénients** :
  - Amplification d'espace disque (nécessite ~50% d'espace libre temporaire pendant les compactions)
  - Latence de lecture variable (lecture potentielle de nombreuses SSTables)
  - Pas d'optimisation pour les données temporelles (pas de purge efficace par fenêtre)
  - Les tombstones des TTL ne sont purgées efficacement que lorsque les SSTables de même taille sont fusionnées

#### Option B — LeveledCompactionStrategy (LCS)

- **Description** : Organise les SSTables en niveaux (L0, L1, L2…) avec des tailles croissantes.
- **Avantages** :
  - Excellentes performances en lecture (read-optimized, peu de SSTables à consulter)
  - Utilisation d'espace disque prévisible (overhead ~10%)
- **Inconvénients** :
  - Forte amplification d'écriture (write amplification) — chaque donnée est réécrite plusieurs fois
  - Inadapté aux workloads write-heavy / append-only (cas typique IoT/time-series)
  - Overhead CPU significatif pour les compactions

#### Option C — TimeWindowCompactionStrategy (TWCS)

- **Description** : Conçue pour les données time-series. Crée une SSTable par fenêtre temporelle, puis applique STCS au sein de chaque fenêtre. Les fenêtres expirées (TTL) sont simplement supprimées.
- **Avantages** :
  - **Optimisée pour les séries temporelles** — alignement parfait avec le workload cible
  - Purge extrêmement efficace des données expirées (suppression de SSTables entières, pas de réécriture)
  - Bonnes performances en écriture (pas de compaction inter-fenêtres)
  - Lectures de fenêtres récentes très performantes
  - Utilisation d'espace disque prévisible
- **Inconvénients** :
  - Requiert que les données soient insérées en ordre chronologique approximatif (pas de remplissage massif de fenêtres anciennes)
  - Pas de support pour les mutations/updates sur des données de fenêtres passées (les deletes/updates sur d'anciennes fenêtres ne seront pas compactés efficacement)
  - Configuration de `compaction_window_size` et `compaction_window_unit` nécessitant une connaissance du pattern d'insertion

#### Option D — UnifiedCompactionStrategy (UCS) — Cassandra 5.0

- **Description** : Nouvelle stratégie introduite dans Cassandra 5.0. Unifie les approches STCS/LCS/TWCS avec des paramètres adaptatifs.
- **Avantages** :
  - Approche unifiée, configurable via des paramètres de « scaling » (W pour write, T pour tiered/leveled)
  - Adaptative — peut être ajustée sans changer de stratégie
  - Future-proof : stratégie recommandée par le projet Cassandra à terme
- **Inconvénients** :
  - Nouvelle fonctionnalité Cassandra 5.0 — moins de retour d'expérience en production
  - Documentation et best practices encore en cours de maturation
  - Comportement en situation de charge extrême moins documenté
  - Risque d'être considérée comme « expérimentale » par certaines équipes

### 3.2 Matrice de décision

| Critère | Poids | STCS | LCS | TWCS | UCS |
|---|:---:|:---:|:---:|:---:|:---:|
| Adéquation workload time-series | 5 | 2 (10) | 1 (5) | 5 (25) | 4 (20) |
| Performances écriture (IoT ingestion) | 5 | 4 (20) | 2 (10) | 5 (25) | 4 (20) |
| Performances lecture | 3 | 2 (6) | 5 (15) | 4 (12) | 4 (12) |
| Gestion des TTL / purge | 5 | 2 (10) | 2 (10) | 5 (25) | 4 (20) |
| Utilisation espace disque | 4 | 2 (8) | 4 (16) | 5 (20) | 4 (16) |
| Maturité / retour d'expérience | 4 | 5 (20) | 5 (20) | 5 (20) | 2 (8) |
| Simplicité de configuration | 2 | 5 (10) | 4 (8) | 3 (6) | 3 (6) |
| **Score total** | | **84** | **84** | **133** | **102** |

### 3.3 Recommandation préliminaire

**Option C — TWCS** est la recommandation claire pour un workload time-series IoT/SCADA. L'alignement avec le pattern d'insertion (append chronologique), la purge native des fenêtres expirées via TTL, et les performances en écriture en font la stratégie idéale.

**Paramétrage recommandé** :
- `compaction_window_unit` : `HOURS` ou `DAYS` selon la granularité de rétention
- `compaction_window_size` : aligner sur la fréquence naturelle des données (ex. 1 heure si les requêtes portent typiquement sur des plages horaires)
- TTL au niveau de la table, aligné sur la politique de rétention métier

**Note** : UCS (Option D) est à surveiller pour les futures évolutions mais manque de maturité pour un déploiement industriel critique en 2026.

---

## 4. Distribution Java

### 4.1 Options

#### Option A — OpenJDK 17 (packages RHEL 9)

- **Description** : `java-17-openjdk` fourni par Red Hat dans les dépôts RHEL 9. Maintenu et supporté par Red Hat.
- **Avantages** :
  - Intégré au système de packages RHEL (dnf, mises à jour de sécurité)
  - Couvert par le support Red Hat
  - Patches de sécurité alignés sur les cycles Red Hat
  - Déjà disponible dans le dépôt miroir RHEL (pas d'artefact supplémentaire)
  - Testé et validé avec RHEL 9 (SELinux, FIPS)
- **Inconvénients** :
  - Cycle de patches parfois décalé par rapport aux releases OpenJDK upstream
  - Version potentiellement légèrement en retard sur les dernières optimisations JVM upstream

#### Option B — Eclipse Temurin (Adoptium) 17

- **Description** : Build OpenJDK de la fondation Eclipse Adoptium. Binaires précompilés disponibles en tarball ou RPM.
- **Avantages** :
  - Builds de référence de la communauté OpenJDK
  - Cycle de release plus rapide (aligné sur les releases upstream)
  - Binaires TCK-certified
- **Inconvénients** :
  - Artefact supplémentaire à gérer en air-gapped (dépôt ou tarball additionnel)
  - Pas couvert par le support Red Hat
  - Pas intégré nativement aux dépôts RHEL (gestion manuelle des mises à jour)
  - Nécessite de valider la compatibilité avec les profils FIPS/SELinux de RHEL 9

### 4.2 Matrice de décision

| Critère | Poids | OpenJDK 17 RHEL | Eclipse Temurin 17 |
|---|:---:|:---:|:---:|
| Intégration RHEL 9 (dnf, SELinux, FIPS) | 5 | 5 (25) | 2 (10) |
| Support éditeur (Red Hat) | 4 | 5 (20) | 1 (4) |
| Facilité d'approvisionnement air-gapped | 5 | 5 (25) | 3 (15) |
| Fraîcheur des patches de sécurité | 3 | 3 (9) | 5 (15) |
| Performances JVM | 2 | 4 (8) | 5 (10) |
| Simplicité opérationnelle | 4 | 5 (20) | 3 (12) |
| **Score total** | | **107** | **66** |

### 4.3 Recommandation préliminaire

**Option A — OpenJDK 17 RHEL** est recommandée sans ambiguïté. L'intégration native avec RHEL 9, la couverture par le support Red Hat, et l'absence d'artefact supplémentaire en air-gapped en font le choix évident. La différence de performances avec Temurin est négligeable pour ce cas d'usage.

---

## 5. Outil de déploiement

### 5.1 Options

#### Option A — Déploiement manuel (procédure documentée)

- **Description** : Procédure d'installation pas-à-pas documentée, exécutée manuellement par l'équipe infrastructure sur chaque nœud.
- **Avantages** :
  - Aucun outil supplémentaire à provisionner
  - Compréhension complète de chaque étape par les opérateurs
  - Adapté pour un déploiement initial unique sur un petit cluster
- **Inconvénients** :
  - Non reproductible (risque de dérive entre nœuds)
  - Lent et sujet aux erreurs humaines
  - Difficile à auditer (pas de trace d'exécution formelle)
  - Inapplicable pour les mises à jour rolling futures

#### Option B — Ansible offline (playbooks + artefacts embarqués)

- **Description** : Playbooks Ansible exécutés depuis un nœud de contrôle interne. Tous les artefacts (RPM, certificats, fichiers de configuration) sont embarqués dans le répertoire du playbook ou servis par le dépôt miroir interne.
- **Avantages** :
  - **Reproductibilité** : même résultat garanti sur chaque nœud
  - **Idempotence** : réexécution sans risque
  - **Auditabilité** : les playbooks constituent la documentation exécutable du déploiement
  - Gestion centralisée de la configuration (templates Jinja2 pour `cassandra.yaml`)
  - Support natif des rolling updates et rolling restarts
  - Ansible est disponible dans les dépôts RHEL 9 (EPEL ou AppStream)
- **Inconvénients** :
  - Nécessite un investissement initial pour écrire les playbooks
  - Compétence Ansible requise dans l'équipe
  - Nœud de contrôle Ansible à provisionner (peut être un bastion existant)

#### Option C — Red Hat Satellite

- **Description** : Utilisation de Red Hat Satellite pour la gestion centralisée des packages, patches et configurations sur les nœuds RHEL 9.
- **Avantages** :
  - Solution Red Hat native pour les environnements air-gapped
  - Gestion centralisée des dépôts, patches, et conformité
  - Intégration avec la souscription Red Hat
  - Dashboards et rapports d'audit
- **Inconvénients** :
  - Infrastructure lourde (Satellite Server + Capsule, 20+ Go de RAM, PostgreSQL)
  - Coût de licence additionnel (inclus dans certaines souscriptions Red Hat)
  - Complexité de mise en place si pas déjà présent dans l'environnement
  - Surdimensionné si le périmètre se limite à un cluster Cassandra de 6 nœuds
  - Ne remplace pas Ansible pour l'orchestration applicative (configuration `cassandra.yaml`, rolling restart)

### 5.2 Matrice de décision

| Critère | Poids | Manuel | Ansible offline | Satellite |
|---|:---:|:---:|:---:|:---:|
| Reproductibilité | 5 | 1 (5) | 5 (25) | 4 (20) |
| Auditabilité / traçabilité | 4 | 2 (8) | 5 (20) | 5 (20) |
| Rapidité de déploiement | 3 | 2 (6) | 5 (15) | 4 (12) |
| Coût d'infrastructure additionnel | 3 | 5 (15) | 4 (12) | 1 (3) |
| Gestion des mises à jour rolling | 5 | 1 (5) | 5 (25) | 2 (10) |
| Compétences requises | 2 | 5 (10) | 3 (6) | 2 (4) |
| Compatibilité air-gapped | 4 | 4 (16) | 5 (20) | 5 (20) |
| **Score total** | | **65** | **123** | **89** |

### 5.3 Recommandation préliminaire

**Option B — Ansible offline** est recommandée. La reproductibilité, l'idempotence et la capacité d'orchestration des rolling updates sont essentielles pour un cluster Cassandra en production industrielle.

**Note** : Si Red Hat Satellite est déjà déployé dans l'environnement client, il est recommandé de l'utiliser **en complément** d'Ansible — Satellite pour la gestion des packages/patches, Ansible pour l'orchestration applicative Cassandra (configuration, rolling restart, réparations).

---

## 6. Synthèse des recommandations

| Choix structurant | Recommandation | Justification clé |
|---|---|---|
| **Topologie du cluster** | 6 nœuds, RF=3, 3 racks (2+2+2) | Symétrie parfaite, maintenance rolling confortable, tolérance aux pannes industrielle |
| **Méthode d'installation** | RPM via dépôt miroir interne | Intégration RHEL native, traçabilité, mises à jour reproductibles |
| **Stratégie de compaction** | TWCS | Alignement parfait avec le workload time-series, purge TTL efficace |
| **Distribution Java** | OpenJDK 17 RHEL | Support Red Hat, intégration native, zéro artefact supplémentaire |
| **Outil de déploiement** | Ansible offline | Reproductibilité, idempotence, rolling updates |

## 7. Alertes spécifiques aux choix d'architecture

> **[OPT-ALERTE-01] Dimensionnement disque TWCS**
> TWCS ne supprime que les SSTables dont 100% des données sont expirées. Si une table contient un mix de données avec TTL et sans TTL, les SSTables ne seront jamais purgées automatiquement. **Ne jamais mélanger des données avec et sans TTL dans une même table TWCS.**

> **[OPT-ALERTE-02] Écriture hors fenêtre TWCS**
> Les écritures de données avec un timestamp significativement dans le passé (backfill) créent des SSTables dans des fenêtres anciennes qui ne seront plus compactées. Prévoir un processus séparé pour le chargement de données historiques.

> **[OPT-ALERTE-03] Dépôt miroir — processus de synchronisation**
> Le dépôt miroir interne doit faire l'objet d'un processus formalisé de synchronisation avec veille sécurité (CVE Java, CVE Cassandra). Définir une fréquence de mise à jour (mensuelle minimum) et un circuit de validation pré-production.

> **[OPT-ALERTE-04] Ansible — gestion des secrets**
> Les playbooks Ansible manipuleront des secrets (mots de passe Cassandra, keystores TLS). Utiliser Ansible Vault pour le chiffrement des variables sensibles. Ne jamais stocker de secrets en clair dans les playbooks.

> **[OPT-ALERTE-05] Compétences équipe**
> Le choix Ansible + RPM + TWCS présuppose des compétences en administration Linux avancée, Ansible et Cassandra au sein de l'équipe. Un plan de transfert de compétences ou de formation doit être intégré au projet.
