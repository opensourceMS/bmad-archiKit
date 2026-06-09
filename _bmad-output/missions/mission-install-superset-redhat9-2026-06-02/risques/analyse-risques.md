---
title: "Analyse des risques — Apache Superset"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-risk-analyst"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Analyse des risques — Apache Superset sur RHEL 9

## 1. Methodologie

### 1.1 Cadre d'evaluation

Chaque risque est evalue selon deux axes sur une echelle de 1 a 5 :

| Niveau | Probabilite              | Impact                        |
|--------|--------------------------|-------------------------------|
| 1      | Tres improbable (<5%)    | Negligeable — degradation mineure |
| 2      | Improbable (5-20%)       | Mineur — contournement possible   |
| 3      | Possible (20-50%)        | Modere — service degrade          |
| 4      | Probable (50-80%)        | Majeur — indisponibilite partielle |
| 5      | Quasi-certain (>80%)     | Critique — perte de service / fuite de donnees |

### 1.2 Criticite

**Criticite = Probabilite x Impact**

| Plage   | Niveau       | Action requise                            |
|---------|--------------|-------------------------------------------|
| 1-4     | Faible       | Accepter ou surveiller                    |
| 5-9     | Modere       | Plan de mitigation planifie               |
| 10-15   | Eleve        | Mitigation avant mise en production       |
| 16-25   | Critique     | Bloquant — resolution immediate obligatoire |

### 1.3 Classification

Chaque risque est classe dans une des categories : **Securite (SEC)**, **Disponibilite (DIS)**, **Operationnel (OPS)**, **Reglementaire (REG)**, **Projet (PRJ)**.

---

## 2. Risques techniques

### 2.1 Securite

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| SEC-01  | **SECRET_KEY par defaut (CVE-2023-27524)** — Permet la forge de sessions admin, execution de code arbitraire via deserialization pickle. | 5 | 5 | **25** | Generer une cle cryptographique unique (>42 car.) stockee dans Vault ou fichier 0600 hors depot. Verifier au demarrage que la cle n'est pas dans la liste des cles connues. | SecOps | OUVERT |
| SEC-02  | **LDAP bind password en clair** — Le mot de passe de service LDAP est stocke en clair dans `superset_config.py`, exposant le compte de service AD. | 4 | 5 | **20** | Integrer HashiCorp Vault ou Ansible Vault. Injecter via variable d'environnement avec permissions restrictives. Rotation trimestrielle. | SecOps | OUVERT |
| SEC-03  | **RLS logique OR — sur-exposition de donnees** — Les regles Row-Level Security utilisent une logique OR entre filtres, ce qui peut elargir l'acces au lieu de le restreindre. | 4 | 5 | **20** | Wrapper SQL personnalise qui force la logique AND. Tests de non-regression sur chaque role. Audit trimestriel des regles RLS. | Data Owner + SecOps | OUVERT |
| SEC-04  | **Absence de Column-Level Security natif** — Superset n'offre pas de masquage de colonnes robuste ; des colonnes sensibles (PII, PAN) peuvent etre exposees dans SQL Lab ou via explore. | 4 | 5 | **20** | Creer des vues SQL sans colonnes sensibles sur le SGBD source. Interdire l'acces aux tables brutes. Desactiver SQL Lab pour les roles non-techniques. | DBA + Data Owner | OUVERT |
| SEC-05  | **SQL Lab injection si DB user non read-only** — Un utilisateur SQL Lab avec un compte DB en ecriture peut modifier ou detruire des donnees. | 3 | 5 | **15** | Imposer un compte PostgreSQL/Oracle `READ ONLY` dedie a Superset. Activer `PREVENT_UNSAFE_DB_CONNECTIONS`. Restreindre les schemas visibles. | DBA | OUVERT |
| SEC-06  | **Exposition du metadata store PostgreSQL** — La base metadata contient les credentials chiffrees des connexions aux sources. Un acces non autorise expose toutes les sources. | 3 | 5 | **15** | Chiffrement TDE ou LUKS sur le volume PG. Acces reseau restreint aux seuls noeuds Superset. pg_hba.conf strict (cert client ou scram-sha-256). | DBA | OUVERT |
| SEC-07  | **Redis sans authentification ni TLS** — Redis Sentinel transporte les resultats de cache et les taches Celery en clair. | 3 | 4 | **12** | Activer `requirepass` + TLS mutual sur Redis Sentinel. Reseau dedie VLAN isole. | Infra | OUVERT |
| SEC-08  | **Cookies de session sans attributs securises** — Absence de `Secure`, `HttpOnly`, `SameSite=Lax` sur les cookies de session Flask. | 2 | 4 | **8** | Configurer `SESSION_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE='Lax'` dans superset_config. Forcer HTTPS via Nginx. | Dev | OUVERT |

### 2.2 Disponibilite (HA)

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| DIS-01  | **PostgreSQL metadata = SPOF critique** — La perte du metadata store rend Superset totalement inoperant (dashboards, users, connexions). | 3 | 5 | **15** | Cluster Patroni 3 noeuds (1 leader + 2 replicas synchrones). Tests de failover mensuel. RPO=0, RTO<60s. | DBA | OUVERT |
| DIS-02  | **Celery Beat SPOF** — Une seule instance celery-beat ; si elle tombe, tous les rapports planifies et alertes s'arretent. | 5 | 4 | **20** | Remplacer celery-beat natif par **celery-redbeat** (stockage Redis). Deployer sur 2 noeuds en actif/passif. Alerte Nagios sur heartbeat. | Infra | OUVERT |
| DIS-03  | **PgBouncer ne suit pas le failover Patroni** — Apres un switchover Patroni, PgBouncer continue a pointer sur l'ancien leader. | 4 | 4 | **16** | Utiliser le callback Patroni `on_role_change` pour reconfigurer PgBouncer. Alternative : HAProxy avec health-check Patroni REST API. | DBA + Infra | OUVERT |
| DIS-04  | **LUKS deverrouillage au boot en air-gapped** — Les volumes chiffres necessitent une passphrase au boot ; en air-gapped, pas de Clevis/Tang disponible facilement. | 4 | 4 | **16** | Deployer un serveur Tang interne sur le reseau ferme. Alternative : Clevis TPM2 pour deverrouillage automatique lie au hardware. Documenter la procedure de recovery. | SecOps + Infra | OUVERT |
| DIS-05  | **Keepalived split-brain sur VIP Nginx** — En cas de partition reseau entre les 2 noeuds Nginx, les deux prennent la VIP simultanement. | 2 | 5 | **10** | Configurer un quorum via un troisieme noeud temoin (fence agent). Utiliser `unicast` au lieu de `multicast`. Script de fencing IPMI/iLO. | Infra | OUVERT |

### 2.3 Air-gapped et Infrastructure

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| AIR-01  | **Pipeline air-gapped bloquant** — Si le miroir RPM/PyPI interne n'est pas pret ou incomplet, l'installation est impossible. | 4 | 5 | **20** | Preparer le miroir complet (RPM + wheels PyPI + deps C) sur un poste connecte. Valider par dry-run d'installation sur une VM de test isolee avant J-jour. Maintenir un manifest versionne. | Infra + Dev | OUVERT |
| AIR-02  | **Compilation C extensions en air-gapped** — Les drivers Oracle (cx_Oracle), LDAP (python-ldap), et cryptography necessitent des headers C et des libs systeme absents du miroir. | 4 | 4 | **16** | Pre-compiler les wheels sur une machine RHEL 9 identique connectee. Inclure dans le miroir : `openldap-devel`, `oracle-instantclient`, `libffi-devel`, `openssl-devel`. | Dev + Infra | OUVERT |
| AIR-03  | **Mises a jour de securite retardees** — En air-gapped, les CVE critiques (Superset, Python, OpenSSL) ne sont pas patchees automatiquement. | 4 | 4 | **16** | Processus de veille CVE hebdomadaire. Pipeline de transfert de patchs via media amovible signe. SLA : patch critique < 72h, patch important < 2 semaines. | SecOps | OUVERT |
| AIR-04  | **SELinux enforcing bloque Superset** — Gunicorn, Celery et Redis echouent sous SELinux enforcing sans politique dediee. | 5 | 3 | **15** | Developper un module SELinux dedie (`superset.te`). Tester en mode permissive avec `audit2allow`, puis basculer en enforcing. Ne jamais desactiver SELinux. | Infra + SecOps | OUVERT |

### 2.4 Performance et Scalabilite

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| PERF-01 | **Logs et resultats de requetes en croissance illimitee** — La table `query` et les logs d'audit grandissent indefiniment, degradant les performances PG. | 4 | 3 | **12** | Partitionnement par date sur la table `query`. Politique de retention : 90 jours online, archivage cold storage. Job cron de purge hebdomadaire. | DBA | OUVERT |
| PERF-02 | **Cache Redis saturation memoire** — En l'absence de politique d'eviction, Redis consomme toute la RAM et crashe. | 3 | 4 | **12** | Configurer `maxmemory` + politique `allkeys-lru`. Alerter a 80% d'utilisation. Dimensionner a 2x la charge estimee. | Infra | OUVERT |
| PERF-03 | **Requetes lourdes non limitees dans SQL Lab** — Un utilisateur peut lancer un `SELECT *` sur une table de 500M lignes, saturant le worker Celery et le SGBD source. | 3 | 4 | **12** | Configurer `ROW_LIMIT=10000`, `SQLLAB_TIMEOUT=300`, `SQL_MAX_ROW=50000`. Configurer `statement_timeout` sur le role PG dedie. | Dev + DBA | OUVERT |

---

## 3. Risques operationnels

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| OPS-01  | **Manque de competences internes Superset** — Superset est un outil Python/Flask complexe ; l'equipe ops n'a pas d'experience prealable. | 4 | 3 | **12** | Formation de 2 administrateurs (3 jours). Runbooks detailles pour les 10 operations courantes. Contrat de support L3 avec un integrateur. | Chef de projet | OUVERT |
| OPS-02  | **Complexite de l'architecture 13 VMs** — 13 VMs avec Patroni, Sentinel, Celery, Nginx, Keepalived generent une charge operationnelle elevee. | 3 | 3 | **9** | Automatiser avec Ansible (playbooks idempotents). Monitoring centralise (Prometheus + Grafana ou Nagios). Documenter la topologie et les flux reseau. | Infra | OUVERT |
| OPS-03  | **Absence de monitoring unifie** — Sans monitoring, les pannes silencieuses (Celery worker mort, Redis plein, PG lag) ne sont detectees qu'au signalement utilisateur. | 3 | 4 | **12** | Deployer Prometheus + exporters (redis, postgres, celery, node). Dashboards Grafana. Alertes PagerDuty/email sur les KRI. | Infra | OUVERT |
| OPS-04  | **Procedure de disaster recovery non testee** — Backup existe mais le restore n'a jamais ete teste en conditions reelles. | 3 | 5 | **15** | Test de DR trimestriel : restauration complete sur environnement de staging. Documenter RTO/RPO mesures. Rapport de test archive. | DBA + Infra | OUVERT |
| OPS-05  | **Rotation des secrets non automatisee** — Sans rotation, les credentials (DB, LDAP, SECRET_KEY) deviennent des cibles fixes. | 3 | 4 | **12** | Integrer Vault avec rotation automatique. Alerter si un secret n'a pas ete tourne depuis > 90 jours. | SecOps | OUVERT |

---

## 4. Risques reglementaires

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| REG-01  | **Non-conformite RGPD — acces aux donnees personnelles** — Superset peut exposer des PII (nom, email, IBAN) via dashboards ou SQL Lab sans controle d'acces granulaire. | 3 | 5 | **15** | Vues SQL anonymisees. RLS par role. Audit log des acces aux donnees sensibles. DPIA (Data Protection Impact Assessment) obligatoire avant MEP. | DPO + Data Owner | OUVERT |
| REG-02  | **Non-conformite RGPD — droit a l'effacement** — Les resultats de requetes caches dans Redis ou stockes dans la table `query` peuvent contenir des PII non effacables facilement. | 3 | 4 | **12** | Politique de retention des caches (TTL Redis < 24h pour donnees PII). Procedure d'effacement documentee incluant cache + logs + table query. | DPO + Dev | OUVERT |
| REG-03  | **Audit trail insuffisant pour PCI-DSS / DORA** — Les logs natifs Superset ne couvrent pas tous les acces aux donnees de paiement (PAN, CVV). | 3 | 5 | **15** | Activer le logging etendu (`ENABLE_AUDIT_LOG=True` si disponible). Complementer avec les logs PG (`log_statement=all` sur les bases sensibles). Centraliser dans un SIEM. | SecOps + Compliance | OUVERT |
| REG-04  | **DORA — resilience operationnelle non demontrable** — Le reglement DORA exige des tests de resilience documentee pour les systemes critiques du secteur financier. | 3 | 4 | **12** | Tests de resilience semestriels documentes (failover PG, perte d'un noeud Celery, perte Nginx). Rapport pour le regulateur. | RSSI + Infra | OUVERT |
| REG-05  | **Transfert de donnees hors UE via dependances** — Meme en air-gapped, les metadonnees de telemetrie ou les appels API sortants de Superset pourraient fuiter si le reseau est mal configure. | 2 | 5 | **10** | Desactiver toute telemetrie (`STATS_LOGGER`, `SENTRY_DSN`). Verifier qu'aucune route sortante n'existe via firewall. Audit reseau annuel. | Infra + DPO | OUVERT |

---

## 5. Risques projet

| ID      | Risque | Prob. | Impact | Crit. | Mitigation | Responsable | Statut |
|---------|--------|-------|--------|-------|------------|-------------|--------|
| PRJ-01  | **Retard du a la preparation air-gapped** — La constitution du miroir complet (RPM + PyPI + drivers C) peut prendre 2 a 4 semaines supplementaires. | 4 | 3 | **12** | Demarrer la preparation du miroir des la phase de cadrage (J-30). Validation par dry-run obligatoire avant J-jour. | Infra + Chef de projet | OUVERT |
| PRJ-02  | **Faible adoption utilisateurs** — Interface complexe, habitudes Excel ancrees ; les utilisateurs metier n'adoptent pas Superset. | 3 | 3 | **9** | Programme de formation (2h par profil). Champions metier identifies. Dashboards pre-construits pour les cas d'usage prioritaires. | Chef de projet + UX | OUVERT |
| PRJ-03  | **Dependance a un expert unique (bus factor = 1)** — Un seul ingenieur maitrise la stack complete (Patroni + Celery + SELinux + air-gapped). | 4 | 4 | **16** | Former un binome. Documentation exhaustive des procedures. Sessions de pair-ops obligatoires durant le deploiement. | Chef de projet | OUVERT |
| PRJ-04  | **Depassement budgetaire infrastructure** — 13 VMs + stockage + licences RHEL + support Oracle peuvent depasser l'enveloppe. | 3 | 3 | **9** | Chiffrage detaille valide avant commande. Reserve de contingence 15%. Revue budgetaire mensuelle. | Chef de projet + Finance | OUVERT |

---

## 6. Matrice des risques

```
IMPACT →     1-Neglig.   2-Mineur    3-Modere    4-Majeur    5-Critique
PROB. ↓
─────────────────────────────────────────────────────────────────────────
5-Quasi-cert  .           .          AIR-04       DIS-02      SEC-01
4-Probable    .           .          PRJ-01       AIR-02      SEC-02
                                     OPS-01       AIR-03      SEC-03
                                     PERF-01      DIS-03      SEC-04
                                                  DIS-04      AIR-01
                                                  PRJ-03
3-Possible    .           .          OPS-02       PERF-02     DIS-01
                                     PRJ-04       PERF-03     SEC-05
                                     PRJ-02       OPS-03      SEC-06
                                                  OPS-05      REG-01
                                                  REG-02      REG-03
                                                  REG-04      OPS-04
2-Improbable  .           .          .            SEC-08      DIS-05
                                                              REG-05
1-Tres impr.  .           .          .            .           .
─────────────────────────────────────────────────────────────────────────
```

**Zone critique (>=16)** : SEC-01, SEC-02, SEC-03, SEC-04, DIS-02, DIS-03, DIS-04, AIR-01, AIR-02, AIR-03, PRJ-03
**Zone elevee (10-15)** : SEC-05, SEC-06, DIS-01, DIS-05, AIR-04, PERF-01, PERF-02, PERF-03, OPS-01, OPS-03, OPS-04, OPS-05, REG-01, REG-02, REG-03, REG-04, REG-05, PRJ-01

---

## 7. Plan de mitigation prioritaire

Les 10 actions a traiter en premier, ordonnees par criticite decroissante puis par facilite de mise en oeuvre :

| Priorite | Action | Risques couverts | Effort | Echeance |
|----------|--------|------------------|--------|----------|
| **P1** | Generer et securiser la SECRET_KEY (Vault ou fichier 0600, verification au boot) | SEC-01 | 0.5 j | J-1 avant MEP |
| **P2** | Deployer celery-redbeat en remplacement de celery-beat natif | DIS-02 | 1 j | Sprint infra |
| **P3** | Integrer Vault pour tous les secrets (LDAP bind, DB passwords, SECRET_KEY) | SEC-02, OPS-05 | 3 j | Sprint securite |
| **P4** | Wrapper RLS AND + audit des regles existantes | SEC-03 | 2 j | Sprint securite |
| **P5** | Preparer et valider le miroir air-gapped complet (RPM + PyPI + C headers) avec dry-run | AIR-01, AIR-02 | 5 j | J-30 |
| **P6** | Configurer PgBouncer failover via callback Patroni ou HAProxy | DIS-03 | 2 j | Sprint infra |
| **P7** | Deployer Tang/Clevis pour LUKS automatique en air-gapped | DIS-04 | 2 j | Sprint infra |
| **P8** | Creer des vues SQL sans colonnes PII + desactiver SQL Lab pour roles non-tech | SEC-04, REG-01 | 3 j | Sprint data |
| **P9** | Developper et tester le module SELinux dedie | AIR-04 | 3 j | Sprint infra |
| **P10** | Former un binome operationnel + rediger les runbooks | PRJ-03, OPS-01 | 5 j | Continu |

---

## 8. Indicateurs de suivi (KRI — Key Risk Indicators)

| KRI | Description | Seuil d'alerte | Seuil critique | Frequence |
|-----|-------------|-----------------|----------------|-----------|
| KRI-01 | Nombre de secrets non tournes depuis > 90 jours | >= 1 | >= 3 | Hebdomadaire |
| KRI-02 | Temps de failover PostgreSQL Patroni | > 30s | > 120s | Mensuel (test) |
| KRI-03 | Nombre de CVE non patchees (CVSS >= 7) | >= 1 depuis > 7j | >= 1 depuis > 30j | Hebdomadaire |
| KRI-04 | Taux d'utilisation memoire Redis | > 70% | > 85% | Temps reel |
| KRI-05 | Taille table `query` (metadata PG) | > 5 Go | > 15 Go | Quotidien |
| KRI-06 | Nombre de regles RLS sans revue depuis > 90 jours | >= 5 | >= 10 | Mensuel |
| KRI-07 | Workers Celery actifs vs. attendus | < 80% | < 50% | Temps reel |
| KRI-08 | Ecart entre miroir air-gapped et versions upstream | > 1 version mineure | > 1 version majeure | Bimensuel |
| KRI-09 | Denials SELinux en production | >= 1/jour | >= 10/jour | Quotidien |
| KRI-10 | Delai moyen de restauration DR teste | > 1h | > 4h | Trimestriel |
| KRI-11 | Nombre d'acces SQL Lab a des tables contenant des PII | > 0 non justifie | N/A | Hebdomadaire |
| KRI-12 | Disponibilite Superset (uptime) | < 99.5% | < 99.0% | Mensuel |

---

## Annexe — Synthese chiffree

| Categorie | Nombre | Critiques (>=16) | Eleves (10-15) | Moderes (5-9) |
|-----------|--------|-------------------|----------------|---------------|
| Securite  | 8      | 4                 | 3              | 1             |
| Disponibilite | 5 | 3                 | 2              | 0             |
| Air-gapped | 4     | 3                 | 1              | 0             |
| Performance | 3    | 0                 | 3              | 0             |
| Operationnel | 5   | 0                 | 4              | 1             |
| Reglementaire | 5  | 0                 | 5              | 0             |
| Projet    | 4      | 1                 | 1              | 2             |
| **Total** | **34** | **11**            | **19**         | **4**         |

> **Conclusion** : 11 risques en zone critique necessitent une resolution avant toute mise en production. La SECRET_KEY (SEC-01, criticite 25/25) est le risque le plus urgent. Le profil de risque global est **eleve**, coherent avec un deploiement en environnement bancaire air-gapped. Le plan de mitigation P1-P10 doit etre execute integralement avant le Go-Live.
