---
title: "Analyse du contexte métier"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-business-context"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Analyse du contexte métier

## 1. Objectifs business

### 1.1 Objectifs stratégiques

| # | Objectif stratégique | Description | Indicateur de succès |
|---|---------------------|-------------|---------------------|
| OS-1 | **Autonomie décisionnelle data-driven** | Fournir aux métiers bancaires (risque, conformité, finance, marketing) un outil self-service de data visualization pour réduire la dépendance aux équipes IT pour la production de rapports. | Réduction de 60% des demandes ad hoc de rapports sous 12 mois. |
| OS-2 | **Réduction des coûts de licences BI** | Remplacer ou compléter des solutions BI propriétaires (Tableau, Power BI, MicroStrategy) par une solution open-source sans coûts de licence récurrents. | Économie de licence chiffrée vs. solution actuelle sur 3 ans (TCO). |
| OS-3 | **Conformité réglementaire continue** | Garantir que la plateforme de reporting respecte les exigences RGPD, PCI-DSS, DORA et les recommandations ACPR/BCE. | Zéro non-conformité lors des audits internes et externes. |
| OS-4 | **Souveraineté des données** | Maintenir 100% des données et traitements on-premise dans un environnement air-gapped, sans exfiltration vers des services cloud tiers. | Aucun flux sortant vers Internet depuis la plateforme. |
| OS-5 | **Accélération du time-to-insight** | Réduire le temps entre la disponibilité d'une donnée et sa visualisation par les métiers. | Délai moyen de création d'un dashboard < 2 jours ouvrés. |

### 1.2 Objectifs opérationnels

| # | Objectif opérationnel | Description |
|---|----------------------|-------------|
| OO-1 | **Haute disponibilité 99,9%** | La plateforme Superset doit être accessible en permanence pour les reportings réglementaires et le pilotage d'activité. Pas de SPOF. |
| OO-2 | **Intégration SSO/LDAP** | Authentification unifiée via l'annuaire d'entreprise existant (Active Directory / LDAP) avec support du SSO (SAML 2.0 ou OAuth2/OIDC). |
| OO-3 | **Performances acceptables** | Temps de rendu des dashboards < 5 secondes pour les datasets de moins de 10 millions de lignes. |
| OO-4 | **Auditabilité complète** | Traçabilité de toutes les actions utilisateur (connexions, requêtes exécutées, exports, modifications de dashboards) avec rétention des logs conforme. |
| OO-5 | **Déploiement reproductible** | Infrastructure as Code, procédures documentées, déploiement automatisable en environnement air-gapped sans accès Internet. |

---

## 2. Parties prenantes

| Partie prenante | Rôle | Intérêt principal | Niveau d'influence | Niveau d'impact |
|----------------|------|-------------------|-------------------|-----------------|
| **DSI / CTO** | Sponsor exécutif | Alignement stratégique SI, maîtrise des coûts, souveraineté | Très élevé | Élevé |
| **RSSI / CISO** | Responsable sécurité | Conformité sécurité, habilitations, chiffrement, audit trails | Très élevé | Très élevé |
| **DPO** | Délégué à la protection des données | Conformité RGPD, minimisation données, droits des personnes | Élevé | Élevé |
| **Direction des risques** | Utilisateur métier clé | Dashboards de suivi des risques (crédit, marché, opérationnel, liquidité) | Élevé | Élevé |
| **Direction conformité** | Utilisateur métier | Reporting réglementaire (COREP, FINREP, LCR, NSFR), surveillance LAB/FT | Élevé | Élevé |
| **Direction financière / Contrôle de gestion** | Utilisateur métier | P&L, suivi budgétaire, KPI financiers | Moyen | Élevé |
| **Équipe Data / Data Engineering** | Fournisseur de données | Alimentation des datasets, qualité des données, pipelines ETL | Moyen | Très élevé |
| **Équipe infrastructure / Ops** | Opérateur technique | Déploiement, supervision, MCO, gestion capacitaire | Moyen | Très élevé |
| **Équipe réseau / sécurité réseau** | Support technique | Règles firewall, segmentation réseau, flux autorisés | Moyen | Élevé |
| **Architectes d'entreprise** | Gouvernance technique | Cohérence avec le SI existant, cartographie applicative | Moyen | Moyen |
| **Utilisateurs finaux (analystes métier)** | Consommateurs de dashboards | Ergonomie, rapidité, fiabilité des visualisations | Faible | Élevé |
| **Audit interne** | Contrôleur | Traçabilité, séparation des droits, conformité des contrôles | Moyen | Moyen |
| **Régulateurs (ACPR, BCE, CNIL)** | Autorités externes | Conformité réglementaire, disponibilité des données en cas d'inspection | Faible (externe) | Très élevé |

---

## 3. Contraintes client

### 3.1 Contraintes techniques

| Contrainte | Description | Impact sur l'architecture |
|-----------|-------------|--------------------------|
| **Réseau air-gapped** | Aucun accès Internet depuis les serveurs de production. Toutes les dépendances (packages RPM, modules Python, images) doivent être pré-approvisionnées. | Nécessite un miroir local de packages, un dépôt PyPI interne (Nexus/Artifactory), et un processus de transfert sécurisé (sas de livraison). |
| **RHEL 9 uniquement** | OS imposé par la politique d'entreprise. Pas de conteneurisation Docker en production (sauf validation explicite). | Installation native Python via virtualenv. Compatibilité RHEL 9 à valider pour chaque dépendance. SELinux en mode enforcing. |
| **Haute disponibilité** | Pas de SPOF — continuité de service exigée. | Architecture multi-noeud : Superset workers répartis, PostgreSQL en cluster (Patroni/repmgr), Redis Sentinel ou cluster, load balancer Nginx. |
| **LDAP/SSO obligatoire** | Pas de comptes locaux Superset en production (sauf compte de secours bris-de-glace). | Configuration Flask-AppBuilder AUTH_TYPE = AUTH_LDAP ou AUTH_OAUTH, intégration SAML2/OIDC. Mapping des groupes LDAP vers les rôles Superset. |
| **Chiffrement TLS obligatoire** | Toutes les communications doivent être chiffrées (TLS 1.2 minimum, TLS 1.3 recommandé). | Certificats PKI interne pour Nginx, PostgreSQL ssl_mode=verify-full, Redis TLS, communication inter-composants chiffrée. |
| **SELinux enforcing** | Politique de sécurité RHEL imposée. | Contextes SELinux personnalisés pour Superset, règles de port, fcontext pour les répertoires applicatifs. |

### 3.2 Contraintes organisationnelles

| Contrainte | Description |
|-----------|-------------|
| **Budget** | Budget CAPEX limité (open-source choisi pour éviter les licences). Budget OPEX pour le MCO et le support interne à dimensionner. Pas de support commercial Preset (SaaS interdit). |
| **Délais** | Mise en production attendue sous 3-4 mois. Phase pilote avec 1-2 directions métier avant généralisation. |
| **Compétences** | Équipe Ops familière avec RHEL mais pas nécessairement avec l'écosystème Python/Superset. Formation et documentation essentielles. |
| **Change management** | Processus de changement ITIL — toute mise en production passe par un CAB (Change Advisory Board). |
| **Legacy** | Coexistence probable avec des outils BI existants (Tableau, Business Objects) pendant une période de transition. |

### 3.3 Contraintes de données

| Contrainte | Description |
|-----------|-------------|
| **Sources de données hétérogènes** | Superset devra se connecter à des bases Oracle, PostgreSQL, SQL Server, éventuellement des data lakes (Hive/Trino). Chaque connecteur (SQLAlchemy driver) doit être validé et installé offline. |
| **Cloisonnement des données** | Row-Level Security (RLS) indispensable pour que chaque direction ne voie que ses propres données. |
| **Volumétrie** | Datasets potentiellement volumineux (> 100M lignes sur certaines tables de transactions). Nécessite une stratégie de pré-agrégation ou de requêtage via un moteur OLAP (Trino, ClickHouse). |
| **Données personnelles** | Certains datasets contiennent des PII (données clients). Pseudonymisation ou masquage requis au niveau des sources, pas dans Superset. |

---

## 4. Contexte réglementaire

### 4.1 RGPD (Règlement Général sur la Protection des Données)

Le RGPD s'applique dès que Superset affiche ou permet l'accès à des données personnelles de clients ou collaborateurs.

| Exigence RGPD | Application à Superset | Mesures à implémenter |
|---------------|----------------------|----------------------|
| **Art. 5 — Minimisation des données** | Les dashboards ne doivent afficher que les données strictement nécessaires à la finalité du traitement. | Filtres par défaut, colonnes masquées, datasets pré-filtrés. Pas de datasets "fourre-tout". |
| **Art. 5 — Limitation de la conservation** | Les données affichées dans Superset sont soumises aux durées de conservation définies dans le registre des traitements. | Purge automatisée des datasets temporaires. Politique de rétention des logs Superset (connexions, requêtes). |
| **Art. 25 — Privacy by design** | L'architecture doit intégrer la protection des données dès la conception. | RLS activé systématiquement, pseudonymisation des PII dans les sources avant ingestion, pas de cache de données personnelles en clair dans Redis. |
| **Art. 30 — Registre des traitements** | Le déploiement de Superset constitue un nouveau traitement à enregistrer. | Fiche de traitement à créer : finalité (BI/reporting), base légale (intérêt légitime/obligation légale), catégories de données, durées de conservation. |
| **Art. 32 — Sécurité du traitement** | Mesures techniques et organisationnelles appropriées. | Chiffrement TLS, contrôle d'accès RBAC + RLS, logs d'audit, sauvegardes chiffrées, cloisonnement réseau. |
| **Art. 33-34 — Notification de violation** | En cas de brèche, notification CNIL sous 72h. | Procédure d'incident intégrée au SIEM/SOC. Logs Superset corrélés au SIEM pour détection d'accès anormaux. |
| **Art. 35 — AIPD (DPIA)** | Analyse d'impact sur la protection des données potentiellement requise si traitement à grande échelle de données bancaires. | Réaliser une AIPD avant la mise en production. |

### 4.2 PCI-DSS (Payment Card Industry Data Security Standard)

PCI-DSS s'applique si Superset accède à des données de cartes de paiement (PAN, CVV, dates d'expiration).

| Exigence PCI-DSS | Application à Superset | Mesures |
|-------------------|----------------------|---------|
| **Req. 1 — Firewall / segmentation** | Superset doit être dans un segment réseau contrôlé, isolé du CDE (Cardholder Data Environment) si possible. | Segmentation VLAN, règles firewall strictes, Superset accède aux données via des vues agrégées (jamais les PAN en clair). |
| **Req. 2 — Configuration sécurisée** | Pas de mots de passe par défaut, services inutiles désactivés. | Hardening RHEL 9 (CIS Benchmark), suppression des comptes Superset par défaut, `SECRET_KEY` robuste. |
| **Req. 3 — Protection des données stockées** | Si des données carte transitent par Superset (à éviter). | **Recommandation forte : ne jamais exposer de PAN dans Superset.** Utiliser des vues masquées côté base source. |
| **Req. 7 — Restriction d'accès (need-to-know)** | Seuls les utilisateurs autorisés accèdent aux données. | RBAC Superset (rôles Admin, Alpha, Gamma, custom), RLS, mapping LDAP → rôles. |
| **Req. 8 — Identification et authentification** | Authentification forte, pas de comptes partagés. | LDAP/SSO obligatoire, MFA si accès à des données sensibles, comptes nominatifs. |
| **Req. 10 — Journalisation et surveillance** | Tous les accès aux données carte doivent être tracés. | Logs Superset (accès, requêtes SQL, exports) envoyés au SIEM, rétention 12 mois minimum. |
| **Req. 12 — Politique de sécurité** | Politique documentée et appliquée. | Intégration dans la PSSI existante, procédures d'exploitation documentées. |

### 4.3 DORA (Digital Operational Resilience Act)

DORA (applicable depuis janvier 2025) impose aux entités financières de l'UE des exigences en matière de résilience opérationnelle numérique.

| Exigence DORA | Application à Superset | Mesures |
|---------------|----------------------|---------|
| **Art. 5-16 — Gestion des risques TIC** | Superset fait partie du SI de l'établissement et doit être couvert par le cadre de gestion des risques TIC. | Intégrer Superset dans la cartographie des actifs TIC, évaluer les risques (disponibilité, intégrité, confidentialité). |
| **Art. 17-23 — Gestion des incidents TIC** | Incidents Superset = incidents TIC à gérer selon le processus DORA. | Procédure d'escalade, classification des incidents, reporting au régulateur si incident majeur. |
| **Art. 24-27 — Tests de résilience** | Tests réguliers de la résilience de la plateforme. | PRA/PCA documenté pour Superset, tests de basculement HA, tests de restauration des sauvegardes, TLPT si applicable. |
| **Art. 28-44 — Risque tiers TIC** | Superset est open-source (Apache Foundation) — pas de contrat fournisseur classique. | Documenter la stratégie de support (communauté, expertise interne, éventuel contrat de support tiers). Évaluer le risque de dépendance à un logiciel sans SLA commercial. |
| **Art. 45 — Partage d'informations** | Partage d'intelligence sur les menaces. | Superset exposé uniquement en interne → risque limité mais à documenter. |

### 4.4 Recommandations ACPR / BCE

| Thème | Recommandation | Application |
|-------|---------------|-------------|
| **Externalisation / Cloud** | Pas d'externalisation de fonctions critiques sans contrôle. | Déploiement 100% on-premise — conforme. |
| **Continuité d'activité** | PCA/PRA exigé pour les fonctions essentielles. | Si Superset supporte des reportings réglementaires, il devient une fonction essentielle → PCA obligatoire. |
| **Sous-traitance IT** | Encadrement des prestataires. | Si un intégrateur déploie Superset, contractualisation des clauses de sécurité et d'audit. |

---

## 5. Recherche technique

### 5.1 Best practices — Apache Superset

#### Architecture de référence Superset

Apache Superset suit une architecture web classique composée de :

```
                    ┌──────────────┐
                    │   Utilisateurs│
                    └──────┬───────┘
                           │ HTTPS
                    ┌──────▼───────┐
                    │    Nginx     │  (Reverse proxy, TLS termination,
                    │  Load Balancer│   static files, rate limiting)
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼────┐ ┌────▼─────┐ ┌────▼─────┐
        │ Superset  │ │ Superset │ │ Superset │
        │ Web (Gun.)│ │ Web (Gun.)│ │ Web (Gun.)│
        └─────┬────┘ └────┬─────┘ └────┬─────┘
              │            │            │
              └────────────┼────────────┘
                    ┌──────▼───────┐
                    │   Redis      │  (Cache + Celery broker)
                    │  (Sentinel)  │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼────┐ ┌────▼─────┐ ┌────▼─────┐
        │ Celery   │ │ Celery   │ │ Celery   │
        │ Worker 1 │ │ Worker 2 │ │ Worker N │
        └──────────┘ └──────────┘ └──────────┘
                           │
                    ┌──────▼───────┐
                    │  PostgreSQL  │  (Metadata DB)
                    │  (Patroni)   │
                    └──────────────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼────┐ ┌────▼─────┐ ┌────▼─────┐
        │ Source 1 │ │ Source 2 │ │ Source N │
        │ (Oracle) │ │(Postgres)│ │ (Trino)  │
        └──────────┘ └──────────┘ └──────────┘
```

#### Composants clés

| Composant | Rôle | Technologie | Remarques HA |
|-----------|------|-------------|-------------|
| **Superset Web Server** | Interface web, API REST, rendu des dashboards | Gunicorn + Flask (Python) | Plusieurs instances derrière un load balancer. Stateless (session stockée en Redis). |
| **Celery Workers** | Exécution asynchrone des requêtes SQL longues, alertes, rapports planifiés | Celery (Python) | Scalable horizontalement. Au moins 2 workers. |
| **Celery Beat** | Planificateur de tâches périodiques | Celery Beat | **SPOF potentiel** — un seul Beat actif à la fois. Nécessite un mécanisme de failover (celery-redbeat ou supervision systemd). |
| **Redis** | Cache des résultats de requêtes + broker Celery | Redis 7.x | Redis Sentinel (3 nœuds minimum) ou Redis Cluster pour HA. |
| **PostgreSQL** | Base de métadonnées Superset (dashboards, slices, users, logs) | PostgreSQL 14+ | Cluster Patroni (1 primary + 2 standbys) avec basculement automatique. |
| **Nginx** | Reverse proxy, terminaison TLS, rate limiting, cache static | Nginx 1.24+ | 2 instances Nginx en actif/passif (keepalived + VIP) ou actif/actif derrière un F5/HAProxy. |

#### Configuration critique (superset_config.py)

```python
# --- Sécurité ---
SECRET_KEY = '<clé-256-bits-aléatoire>'  # OBLIGATOIRE en production
WTF_CSRF_ENABLED = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True  # HTTPS uniquement
SESSION_COOKIE_SAMESITE = 'Lax'
TALISMAN_ENABLED = True  # CSP headers
TALISMAN_CONFIG = {
    'content_security_policy': { ... },
    'force_https': True,
}

# --- Base de métadonnées ---
SQLALCHEMY_DATABASE_URI = 'postgresql+psycopg2://superset:<pwd>@pgbouncer:6432/superset'

# --- Cache ---
CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': 'redis://redis-sentinel:26379/0',
}

# --- Celery ---
class CeleryConfig:
    broker_url = 'redis+sentinel://sentinel1:26379,sentinel2:26379,sentinel3:26379/0'
    result_backend = 'redis+sentinel://sentinel1:26379,sentinel2:26379,sentinel3:26379/1'

CELERY_CONFIG = CeleryConfig

# --- Authentification LDAP ---
AUTH_TYPE = AUTH_LDAP  # ou AUTH_OAUTH pour SSO OIDC
AUTH_LDAP_SERVER = 'ldaps://ldap.banque.internal'
AUTH_LDAP_USE_TLS = True
AUTH_LDAP_SEARCH = 'ou=users,dc=banque,dc=internal'
AUTH_LDAP_BIND_USER = 'cn=superset-svc,ou=services,dc=banque,dc=internal'
AUTH_LDAP_BIND_PASSWORD = '<from-vault>'  # Idéalement depuis un vault

# --- Row Level Security ---
# Activé par défaut dans Superset. Configuration via l'UI admin.

# --- Logs d'audit ---
LOG_LEVEL = 'INFO'
ENABLE_PROXY_FIX = True  # Derrière un reverse proxy
```

### 5.2 Contraintes et incompatibilités

| Contrainte | Détail | Sévérité | Mitigation |
|-----------|--------|----------|-----------|
| **Python 3.9+ requis** | RHEL 9 fournit Python 3.9 nativement. Superset 4.x nécessite Python 3.9-3.11. | Faible | Utiliser le Python système ou un Python 3.11 compilé localement. |
| **Node.js pour le build frontend** | Si reconstruction du frontend nécessaire (plugins custom), Node.js 18+ est requis. | Moyen | Pré-builder les assets frontend dans un environnement connecté et transférer les artefacts. |
| **Dépendances compilées (C/C++)** | Certaines dépendances Python nécessitent une compilation (cryptography, pandas, numpy). | Élevé | Compiler les wheels dans un environnement RHEL 9 miroir connecté, puis transférer. Prévoir gcc, python3-devel, openssl-devel. |
| **Drivers de bases de données** | Chaque source nécessite un driver SQLAlchemy spécifique (cx_Oracle, psycopg2, pymssql, pyhive). | Moyen | Lister exhaustivement les sources, valider chaque driver en environnement air-gapped, packager les dépendances natives (Oracle Instant Client). |
| **Celery Beat SPOF** | Un seul processus Celery Beat actif. Si le nœud tombe, plus de tâches planifiées. | Élevé | Utiliser `celery-redbeat` (stocke le schedule dans Redis, failover automatique) ou supervision systemd avec restart automatique sur 2 nœuds (un seul actif). |
| **SECRET_KEY immuable** | Changer la `SECRET_KEY` invalide toutes les sessions et les connexions chiffrées aux bases. | Élevé | Générer une clé forte avant la première mise en service, la stocker dans un vault (HashiCorp Vault, CyberArk), ne jamais la changer sans procédure documentée. |
| **Mise à jour Superset en air-gapped** | Les mises à jour de Superset nécessitent de re-packager toutes les dépendances Python. | Moyen | Prévoir un pipeline de build dans un environnement DMZ connecté + transfert via sas sécurisé. Tester les montées de version en pré-production. |
| **SELinux** | SELinux enforcing peut bloquer les ports non-standard, les accès fichiers, les connexions réseau de Superset. | Élevé | Créer un module SELinux dédié (`superset.te`), ou ajuster les contextes avec `semanage fcontext` et `semanage port`. Ne jamais passer en permissive. |

### 5.3 Patterns de déploiement recommandés (adapté air-gapped RHEL 9)

#### Pattern 1 : Déploiement natif Python (recommandé pour banque)

```
[Recommandé pour environnement air-gapped bancaire]

Méthode :
  - virtualenv Python sur RHEL 9
  - Installation via pip depuis un dépôt PyPI interne (Nexus/Artifactory)
  - Services gérés par systemd (superset-web, superset-worker, superset-beat)
  - Configuration dans /etc/superset/superset_config.py
  - Logs dans /var/log/superset/ → rotation logrotate → envoi syslog/SIEM

Avantages :
  - Contrôle total sur chaque composant
  - Pas de dépendance à Docker/Podman
  - Compatible avec les politiques de durcissement RHEL (CIS, STIG)
  - SELinux enforcing plus simple à gérer qu'avec des conteneurs

Inconvénients :
  - Plus complexe à installer initialement
  - Gestion manuelle des dépendances
  - Mise à jour plus lourde
```

#### Pattern 2 : Déploiement conteneurisé Podman (alternative)

```
[Alternative si Podman est validé par la DSI]

Méthode :
  - Images OCI pré-construites dans un registre interne (Harbor/Nexus)
  - Podman rootless + podman-compose ou quadlet (systemd)
  - Images scannées (Trivy/Clair) avant admission

Avantages :
  - Reproductibilité, isolation
  - Mise à jour simplifiée (remplacement d'image)

Inconvénients :
  - Podman doit être validé par la sécurité
  - Gestion des volumes persistants
  - SELinux + conteneurs = complexité accrue
  - Overhead de gestion du registre d'images interne
```

#### Recommandation : Pattern 1 (natif Python)

Pour un client bancaire avec réseau air-gapped et RHEL 9 imposé, le déploiement natif Python offre le meilleur compromis entre contrôle, conformité et simplicité opérationnelle. Le pattern conteneurisé peut être envisagé si l'organisation a déjà une maturité Podman/OCI.

#### Architecture physique recommandée (HA)

| Serveur | Rôle | Specs minimales | Quantité |
|---------|------|----------------|----------|
| `superset-web-01/02` | Superset Gunicorn (web) + Celery Worker | 4 vCPU, 16 Go RAM, 50 Go SSD | 2 |
| `superset-beat-01` | Celery Beat (planificateur) | 2 vCPU, 4 Go RAM, 20 Go SSD | 1 (avec failover) |
| `redis-01/02/03` | Redis Sentinel (cache + broker) | 2 vCPU, 8 Go RAM, 20 Go SSD | 3 |
| `pg-01/02/03` | PostgreSQL Patroni (metadata DB) | 4 vCPU, 16 Go RAM, 100 Go SSD | 3 |
| `nginx-01/02` | Reverse proxy + TLS + VIP keepalived | 2 vCPU, 4 Go RAM, 20 Go SSD | 2 |

**Total : 13 serveurs (VMs)** pour une architecture production HA complète.

#### Répartition réseau

| Zone réseau | Composants | Flux autorisés |
|-------------|-----------|----------------|
| **DMZ interne / zone présentation** | Nginx (VIP) | Utilisateurs → Nginx (443/TCP) |
| **Zone applicative** | Superset Web, Celery Workers, Celery Beat | Nginx → Superset (8088/TCP), Superset → Redis, Superset → PostgreSQL |
| **Zone données internes** | Redis, PostgreSQL metadata | Superset → Redis (6379/TCP), Superset → PostgreSQL (5432/TCP) |
| **Zone sources de données** | Oracle, PostgreSQL sources, Trino | Superset → Sources (ports spécifiques, flux filtrés) |
| **Zone annuaire** | Active Directory / LDAP | Superset → LDAP (636/TCP LDAPS) |
| **Zone supervision** | SIEM, monitoring (Prometheus/Grafana) | Composants → SIEM (syslog 514/TCP-TLS), Prometheus scrape |

---

## 6. Synthèse et alertes

### 6.1 Synthèse

Le déploiement d'Apache Superset en environnement bancaire sur RHEL 9 air-gapped est **faisable** mais nécessite une attention particulière sur plusieurs axes :

1. **L'environnement air-gapped** est la contrainte technique dominante. Il conditionne toute la chaîne de déploiement (packaging des dépendances, mises à jour, drivers de bases). Un pipeline de build externe et un sas de livraison sécurisé sont indispensables.

2. **La haute disponibilité** requiert une infrastructure conséquente (13 VMs minimum). Le dimensionnement doit être validé avec le client en amont.

3. **La conformité réglementaire** (RGPD + PCI-DSS + DORA) impose des mesures structurantes : audit trail complet, RLS, chiffrement de bout en bout, PCA/PRA, gestion des incidents TIC.

4. **L'intégration LDAP/SSO** est critique pour l'adoption et la conformité. Le mapping groupes LDAP → rôles Superset doit être conçu avec la sécurité.

### 6.2 Alertes

| # | Alerte | Sévérité | Action requise |
|---|--------|----------|---------------|
| A-1 | **Celery Beat = SPOF** | HAUTE | Concevoir un mécanisme de failover (celery-redbeat ou supervision active/passive). À documenter dans l'architecture. |
| A-2 | **SELinux enforcing** | HAUTE | Prévoir le développement d'un module SELinux dédié pour Superset. Budget en temps de développement et test (estimé 3-5 jours). |
| A-3 | **Pipeline air-gapped** | HAUTE | Sans pipeline de packaging offline, le projet est bloqué. Doit être conçu et validé en phase 0. |
| A-4 | **Drivers de sources de données** | MOYENNE | Chaque driver (cx_Oracle, pymssql, etc.) a ses propres dépendances natives. Inventaire exhaustif des sources dès la phase de cadrage. |
| A-5 | **AIPD RGPD** | MOYENNE | Si des PII sont affichées dans Superset, une AIPD doit être réalisée avant la mise en production. Le DPO doit être impliqué dès maintenant. |
| A-6 | **Absence de support commercial** | MOYENNE | Superset est 100% communautaire (Apache Foundation). Pas de SLA. Le client doit accepter ce risque ou prévoir un contrat de support avec un intégrateur tiers. Documenter dans l'analyse de risques DORA (Art. 28-44). |
| A-7 | **SECRET_KEY management** | MOYENNE | La SECRET_KEY doit être générée, stockée dans un vault, et ne jamais être changée sans procédure. Risque de perte de toutes les sessions et connexions chiffrées. |
| A-8 | **Volumétrie et performances** | BASSE | Si les datasets dépassent 10M de lignes, Superset peut être lent sans couche d'agrégation (Trino, ClickHouse). À valider avec l'équipe Data. |
| A-9 | **Compétences Python/Superset** | BASSE | L'équipe Ops doit être formée. Prévoir un transfert de compétences et une documentation opérationnelle détaillée. |

### 6.3 Prérequis pour la phase suivante

Avant de passer à la conception de l'architecture solution (samourai-solution-architect), les éléments suivants doivent être confirmés :

- [ ] Liste exhaustive des sources de données à connecter
- [ ] Politique d'authentification retenue (LDAP direct vs. SSO OIDC/SAML)
- [ ] Validation du nombre de VMs disponibles pour l'architecture HA
- [ ] Confirmation de la disponibilité d'un dépôt PyPI interne (Nexus/Artifactory)
- [ ] Position du DPO sur la nécessité d'une AIPD
- [ ] Position de la DSI sur Podman (natif Python vs. conteneurs)
- [ ] Budget et timeline confirmés
