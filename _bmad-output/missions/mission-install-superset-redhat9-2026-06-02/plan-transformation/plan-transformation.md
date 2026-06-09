---
title: "Plan de transformation — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-transformation-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Plan de transformation — Déploiement Apache Superset sur RHEL 9

## 1. Synthèse exécutive

Le présent plan décrit la transformation visant à déployer **Apache Superset** en haute disponibilité sur une infrastructure de **13 machines virtuelles RHEL 9**, dans un environnement **air-gapped** conforme aux exigences du secteur bancaire.

**Objectifs stratégiques :**

- Doter l'organisation d'une plateforme de Business Intelligence moderne, open source et souveraine
- Garantir la haute disponibilité (SLA ≥ 99,9 %) et la résilience des services analytiques
- Respecter les contraintes réglementaires (RGPD, DORA, politiques internes de sécurité SI)
- Maîtriser les coûts de licence en s'appuyant sur l'écosystème open source

**Périmètre :** Déploiement greenfield — aucune migration de données ou d'existant BI.

**Durée estimée :** 10 semaines (S1 à S10), découpées en 6 phases.

**Budget infrastructure :** 13 VMs provisionnées sur l'infrastructure virtualisée existante.

| Indicateur | Valeur cible |
|---|---|
| Disponibilité plateforme | ≥ 99,9 % |
| RPO (Recovery Point Objective) | ≤ 1 heure |
| RTO (Recovery Time Objective) | ≤ 30 minutes |
| Temps de réponse dashboards | < 5 secondes (P95) |
| Nombre d'utilisateurs concurrents | 200+ |

---

## 2. État actuel (AS-IS)

### 2.1 Situation existante

| Dimension | État actuel |
|---|---|
| Plateforme BI | Aucune plateforme centralisée — reporting via exports manuels (Excel, CSV) |
| Infrastructure | VMware / RHEL 9 disponible, réseau segmenté en zones (DMZ, applicatif, données) |
| Connectivité | Environnement air-gapped — aucun accès Internet direct depuis les serveurs de production |
| Authentification | Annuaire LDAP/Active Directory centralisé |
| Supervision | Stack de monitoring existante (Prometheus/Grafana ou équivalent) |
| Sauvegarde | Politique de backup existante (quotidien, rétention 30 jours) |

### 2.2 Douleurs identifiées

- Absence de self-service analytique pour les métiers
- Délais importants pour produire des rapports ad hoc
- Dépendance aux équipes IT pour toute extraction de données
- Absence de gouvernance centralisée des indicateurs

---

## 3. État cible (TO-BE)

### 3.1 Architecture cible — 13 VMs

```
┌─────────────────────────────────────────────────────────────────────┐
│                        ZONE FRONTAL (DMZ)                          │
│                                                                     │
│   ┌──────────────┐     ┌──────────────┐                            │
│   │  VM-01       │     │  VM-02       │     VIP: superset.bank.lan │
│   │  Nginx + KA  │◄───►│  Nginx + KA  │     (Keepalived VRRP)     │
│   │  (master)    │     │  (backup)    │                            │
│   └──────┬───────┘     └──────┬───────┘                            │
└──────────┼─────────────────────┼────────────────────────────────────┘
           │                     │
┌──────────┼─────────────────────┼────────────────────────────────────┐
│          ▼                     ▼          ZONE APPLICATIVE          │
│   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐      │
│   │  VM-03       │     │  VM-04       │     │  VM-05       │      │
│   │  Superset    │     │  Superset    │     │  Superset    │      │
│   │  Web (Guni.) │     │  Web (Guni.) │     │  Web (Guni.) │      │
│   └──────────────┘     └──────────────┘     └──────────────┘      │
│                                                                     │
│   ┌──────────────┐     ┌──────────────┐                            │
│   │  VM-06       │     │  VM-07       │                            │
│   │  Celery      │     │  Celery      │                            │
│   │  Worker      │     │  Worker      │                            │
│   └──────────────┘     └──────────────┘                            │
└─────────────────────────────────────────────────────────────────────┘
           │                     │
┌──────────┼─────────────────────┼────────────────────────────────────┐
│          ▼                     ▼          ZONE DONNÉES             │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│   │  VM-08       │  │  VM-09       │  │  VM-10       │            │
│   │  PostgreSQL  │  │  PostgreSQL  │  │  PostgreSQL  │            │
│   │  Patroni     │  │  Patroni     │  │  Patroni     │            │
│   │  (leader)    │  │  (replica)   │  │  (replica)   │            │
│   └──────────────┘  └──────────────┘  └──────────────┘            │
│                                                                     │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│   │  VM-11       │  │  VM-12       │  │  VM-13       │            │
│   │  Redis       │  │  Redis       │  │  Redis       │            │
│   │  Sentinel    │  │  Sentinel    │  │  Sentinel    │            │
│   │  (master)    │  │  (replica)   │  │  (sentinel)  │            │
│   └──────────────┘  └──────────────┘  └──────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 Répartition des rôles

| VM | Rôle | vCPU | RAM | Disque | Zone réseau |
|---|---|---|---|---|---|
| VM-01 | Nginx reverse proxy + Keepalived (master) | 2 | 4 Go | 50 Go | DMZ |
| VM-02 | Nginx reverse proxy + Keepalived (backup) | 2 | 4 Go | 50 Go | DMZ |
| VM-03 | Superset Web (Gunicorn) | 4 | 16 Go | 100 Go | Applicative |
| VM-04 | Superset Web (Gunicorn) | 4 | 16 Go | 100 Go | Applicative |
| VM-06 | Celery Worker (async queries) | 4 | 16 Go | 100 Go | Applicative |
| VM-07 | Celery Worker (async queries) | 4 | 16 Go | 100 Go | Applicative |
| VM-08 | PostgreSQL 16 + Patroni (leader) | 4 | 32 Go | 500 Go SSD | Données |
| VM-09 | PostgreSQL 16 + Patroni (replica sync) | 4 | 32 Go | 500 Go SSD | Données |
| VM-10 | PostgreSQL 16 + Patroni (replica async) | 4 | 32 Go | 500 Go SSD | Données |
| VM-11 | Redis 7 Sentinel (master) | 2 | 8 Go | 50 Go | Données |
| VM-12 | Redis 7 Sentinel (replica) | 2 | 8 Go | 50 Go | Données |
| VM-13 | Redis 7 Sentinel (arbitre) | 2 | 4 Go | 50 Go | Données |

### 3.3 Composants logiciels cible

| Composant | Version | Fonction |
|---|---|---|
| RHEL | 9.x | Système d'exploitation |
| Python | 3.11+ | Runtime applicatif |
| Apache Superset | 4.x (latest stable) | Plateforme BI |
| Gunicorn | 22.x | Serveur WSGI |
| Celery | 5.x | Exécution asynchrone des requêtes |
| PostgreSQL | 16.x | Base de métadonnées Superset |
| Patroni | 3.x | HA PostgreSQL |
| etcd | 3.5.x | DCS pour Patroni |
| Redis | 7.x | Cache et broker Celery |
| Redis Sentinel | 7.x | HA Redis |
| Nginx | 1.24+ | Reverse proxy, TLS termination |
| Keepalived | 2.x | VIP failover (VRRP) |

---

## 4. Phases de transformation

### Phase 0 : Préparation (S1–S2)

**Objectif :** Établir les fondations — infrastructure, pipeline air-gapped, gouvernance projet.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 0.1 | Validation de l'architecture par le comité d'architecture | Architecte SI | PV de validation |
| 0.2 | Provisioning des 13 VMs (template RHEL 9 hardened) | Équipe Infra | VMs opérationnelles |
| 0.3 | Configuration réseau : VLANs, règles firewall inter-zones | Équipe Réseau | Matrice de flux validée |
| 0.4 | Mise en place du miroir YUM/DNF local (RHEL packages) | Équipe Infra | Repo miroir fonctionnel |
| 0.5 | Mise en place du miroir PyPI local (pip packages) | Équipe Infra | devpi/Nexus opérationnel |
| 0.6 | Constitution du dépôt d'artefacts air-gapped (RPMs, wheels Python, configs) | Équipe Build | Dépôt versionné |
| 0.7 | Mise en place de l'outillage IaC (Ansible) | Équipe DevOps | Playbooks de base validés |
| 0.8 | Création des comptes de service et certificats TLS (PKI interne) | Équipe Sécurité | Certificats émis |
| 0.9 | Rédaction du DPIA (Data Protection Impact Assessment) | DPO / RSSI | DPIA draft |

**Critère de sortie Phase 0 :** Les 13 VMs sont accessibles via SSH, le pipeline air-gapped est fonctionnel (dnf install et pip install opérationnels sans accès Internet).

---

### Phase 1 : Socle de données (S3–S4)

**Objectif :** Déployer les couches de persistance et de cache en haute disponibilité.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 1.1 | Installation et configuration PostgreSQL 16 sur VM-08/09/10 | DBA | PostgreSQL standalone |
| 1.2 | Déploiement etcd cluster (3 nœuds) pour DCS Patroni | DBA | Cluster etcd sain |
| 1.3 | Configuration Patroni (réplication synchrone leader + 1, async + 1) | DBA | Cluster Patroni opérationnel |
| 1.4 | Tests de failover PostgreSQL (simulation perte leader) | DBA | PV de test failover |
| 1.5 | Création de la base `superset_metadata` et du rôle applicatif | DBA | Base prête |
| 1.6 | Installation Redis 7 sur VM-11/12/13 | Équipe Infra | Redis standalone |
| 1.7 | Configuration Redis Sentinel (quorum = 2) | Équipe Infra | Sentinel opérationnel |
| 1.8 | Tests de failover Redis (simulation perte master) | Équipe Infra | PV de test failover |
| 1.9 | Configuration TLS mutuel PostgreSQL et Redis | Équipe Sécurité | Connexions chiffrées |
| 1.10 | Validation des performances (pgbench, redis-benchmark) | DBA / Perf | Rapport benchmark |

**Critère de sortie Phase 1 :** Le cluster PostgreSQL Patroni et Redis Sentinel sont opérationnels, les failovers automatiques fonctionnent en < 30 secondes, les connexions sont chiffrées.

---

### Phase 2 : Couche applicative (S5–S6)

**Objectif :** Déployer Superset, Celery et le reverse proxy en haute disponibilité.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 2.1 | Création du virtualenv Python 3.11 sur VM-03/04/05/06/07 | Équipe DevOps | Environnement Python |
| 2.2 | Installation Apache Superset via pip (miroir local) | Équipe DevOps | Superset installé |
| 2.3 | Configuration `superset_config.py` (connexion PG, Redis, SECRET_KEY, feature flags) | Équipe DevOps | Configuration validée |
| 2.4 | Initialisation de la base Superset (`superset db upgrade`, `superset init`) | Équipe DevOps | Schéma créé |
| 2.5 | Configuration Gunicorn (workers, timeouts, bind) sur VM-03/04/05 | Équipe DevOps | Service systemd |
| 2.6 | Configuration Celery Workers sur VM-06/07 | Équipe DevOps | Service systemd |
| 2.7 | Configuration Celery Beat (scheduling) sur VM-06 (actif/passif) | Équipe DevOps | Scheduler actif |
| 2.8 | Installation et configuration Nginx sur VM-01/02 | Équipe Infra | Reverse proxy |
| 2.9 | Configuration TLS sur Nginx (certificats PKI interne, TLS 1.3) | Équipe Sécurité | HTTPS opérationnel |
| 2.10 | Configuration Keepalived (VRRP) sur VM-01/02 | Équipe Infra | VIP active |
| 2.11 | Configuration upstream Nginx (load balancing vers VM-03/04/05) | Équipe Infra | LB opérationnel |
| 2.12 | Intégration LDAP/AD (AUTH_TYPE = AUTH_LDAP) | Équipe DevOps / IAM | Authentification LDAP |
| 2.13 | Configuration des rôles RBAC Superset (Admin, Alpha, Gamma, custom) | Équipe DevOps / Métier | Matrice RBAC |
| 2.14 | Tests de bout en bout (login LDAP → dashboard → export) | QA | PV de recette technique |

**Critère de sortie Phase 2 :** Un utilisateur LDAP peut se connecter via `https://superset.bank.lan`, visualiser un dashboard de test, et exécuter une requête asynchrone. Le failover Nginx (Keepalived) est validé.

---

### Phase 3 : Sécurité et conformité (S7)

**Objectif :** Durcir la plateforme selon les standards bancaires et réglementaires.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 3.1 | Application du profil CIS Benchmark RHEL 9 (oscap) | Équipe Sécurité | Rapport de conformité |
| 3.2 | Hardening PostgreSQL (pg_hba.conf strict, SSL only, audit logging) | DBA / Sécurité | Configuration durcie |
| 3.3 | Hardening Redis (requirepass, rename-command, bind, TLS) | Infra / Sécurité | Configuration durcie |
| 3.4 | Hardening Superset (CSP headers, CSRF, cookie secure/httponly/samesite) | DevOps / Sécurité | Headers validés |
| 3.5 | Configuration SELinux (enforcing) — politiques custom si nécessaire | Équipe Sécurité | SELinux enforcing |
| 3.6 | Mise en place de l'audit trail (auditd, pgAudit, Superset audit log) | Équipe Sécurité | Logs d'audit centralisés |
| 3.7 | Scan de vulnérabilités (OpenSCAP, Trivy sur wheels Python) | Équipe Sécurité | Rapport de vulnérabilités |
| 3.8 | Test d'intrusion interne (pentest léger) | Équipe Sécurité / Prestataire | Rapport de pentest |
| 3.9 | Revue RGPD / DORA : anonymisation, droit d'accès, journalisation | DPO / Juridique | DPIA finalisé |
| 3.10 | Validation par le RSSI | RSSI | PV de validation sécurité |

**Critère de sortie Phase 3 :** Score CIS ≥ 85 %, aucune vulnérabilité critique ouverte, SELinux en enforcing, validation RSSI obtenue.

---

### Phase 4 : Supervision et exploitation (S8)

**Objectif :** Rendre la plateforme exploitable en conditions de production.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 4.1 | Déploiement node_exporter sur les 13 VMs | Équipe Monitoring | Métriques système |
| 4.2 | Déploiement postgres_exporter sur VM-08/09/10 | Équipe Monitoring | Métriques PostgreSQL |
| 4.3 | Déploiement redis_exporter sur VM-11/12/13 | Équipe Monitoring | Métriques Redis |
| 4.4 | Exposition des métriques Superset (StatsD → Prometheus) | Équipe DevOps | Métriques applicatives |
| 4.5 | Création des dashboards Grafana (infra, BDD, applicatif) | Équipe Monitoring | Dashboards ops |
| 4.6 | Configuration des alertes (PagerDuty/OpsGenie ou équivalent) | Équipe Monitoring | Règles d'alerte |
| 4.7 | Centralisation des logs (rsyslog → SIEM ou ELK) | Équipe Monitoring | Pipeline de logs |
| 4.8 | Mise en place des sauvegardes PostgreSQL (pg_basebackup + WAL archiving) | DBA | Backup automatisé |
| 4.9 | Test de restauration PostgreSQL (PITR) | DBA | PV de restauration |
| 4.10 | Rédaction des runbooks d'exploitation (incidents, maintenance, scaling) | Équipe DevOps | Runbooks |
| 4.11 | Rédaction de la procédure de mise à jour Superset (upgrade path air-gapped) | Équipe DevOps | Procédure de MAJ |
| 4.12 | Mise en place de la rotation des certificats TLS | Équipe Sécurité | Cron/Ansible automatisé |

**Critère de sortie Phase 4 :** Toutes les métriques sont collectées, les alertes sont opérationnelles, un test de restauration PITR est réussi avec un RPO < 1 h, les runbooks sont validés par l'équipe N2.

---

### Phase 5 : Recette et mise en production (S9–S10)

**Objectif :** Valider la plateforme de bout en bout et basculer en production.

| # | Activité | Responsable | Livrable |
|---|---|---|---|
| 5.1 | Recette fonctionnelle avec les utilisateurs métier (dashboards, filtres, exports) | QA / Métier | PV de recette fonctionnelle |
| 5.2 | Tests de performance / charge (Locust ou k6 — 200 utilisateurs concurrents) | Équipe Perf | Rapport de charge |
| 5.3 | Tests de résilience (chaos : coupure VM, split-brain, saturation disque) | Équipe Infra / DevOps | Rapport de résilience |
| 5.4 | Dry-run de rollback complet | Équipe DevOps | PV de rollback |
| 5.5 | Formation administrateurs (N2) — 2 jours | Formateur interne | Supports de formation |
| 5.6 | Formation utilisateurs finaux (métiers) — 1 jour | Formateur interne | Guide utilisateur |
| 5.7 | Comité go/no-go | Directeur projet + sponsors | Décision go/no-go |
| 5.8 | Mise en production (bascule DNS, ouverture VIP) | Équipe Infra | Plateforme live |
| 5.9 | Hypercare (S10) — support renforcé post-MEP | Toute l'équipe | Rapport de stabilité |
| 5.10 | Clôture de projet | Chef de projet | Bilan de projet |

**Critère de sortie Phase 5 :** La plateforme est en production, les métriques de stabilité sont conformes au SLA pendant 5 jours ouvrés (hypercare).

---

## 5. Planning détaillé

### 5.1 Diagramme de Gantt

```
Semaine        S1    S2    S3    S4    S5    S6    S7    S8    S9    S10
              ─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────
Phase 0       ████████████│     │     │     │     │     │     │     │
Préparation   ▲J1        ▲J2   │     │     │     │     │     │     │
              │           │     │     │     │     │     │     │     │
Phase 1       │     │     ████████████│     │     │     │     │     │
Socle         │     │     │          ▲J3   │     │     │     │     │
              │     │     │           │     │     │     │     │     │
Phase 2       │     │     │     │     ████████████│     │     │     │
Application   │     │     │     │     │          ▲J4   │     │     │
              │     │     │     │     │           │     │     │     │
Phase 3       │     │     │     │     │     │     ███████     │     │
Sécurité      │     │     │     │     │     │     │    ▲J5   │     │
              │     │     │     │     │     │     │     │     │     │
Phase 4       │     │     │     │     │     │     │     ███████     │
Supervision   │     │     │     │     │     │     │     │    ▲J6   │
              │     │     │     │     │     │     │     │     │     │
Phase 5       │     │     │     │     │     │     │     │     ████████████
Recette+MEP   │     │     │     │     │     │     │     │     │    ▲J7  ▲J8
              ─────┴─────┴─────┴─────┴─────┴─────┴─────┴─────┴─────┴─────
```

### 5.2 Jalons

| Jalon | Description | Date cible | Critère |
|---|---|---|---|
| J1 | Kick-off projet | Début S1 | Réunion de lancement tenue |
| J2 | Pipeline air-gapped opérationnel | Fin S2 | `dnf install` et `pip install` OK sans Internet |
| J3 | Socle de données HA validé | Fin S4 | Failover PG + Redis validés |
| J4 | Superset accessible en HTTPS via LDAP | Fin S6 | Connexion utilisateur bout en bout |
| J5 | Validation sécurité RSSI | Fin S7 | PV signé par le RSSI |
| J6 | Exploitation opérationnelle | Fin S8 | Monitoring + backup + runbooks OK |
| J7 | Go/No-Go | Fin S9 | Décision du comité |
| J8 | Fin d'hypercare | Fin S10 | Stabilité confirmée sur 5 jours ouvrés |

### 5.3 Dépendances critiques

```
Phase 0 ──► Phase 1 ──► Phase 2 ──► Phase 3
                                        │
                                        ├──► Phase 4
                                        │
                                        └──► Phase 5 (après Phase 3 ET Phase 4)
```

- **Phase 1 bloque Phase 2** : Superset nécessite PostgreSQL et Redis pour démarrer
- **Phase 3 peut démarrer dès la fin de Phase 2** : le hardening s'applique sur l'existant
- **Phase 4 peut démarrer en parallèle de Phase 3** (semaines S7-S8 en overlap partiel)
- **Phase 5 nécessite Phase 3 ET Phase 4** terminées

---

## 6. Gestion des risques de transformation

| # | Risque | Probabilité | Impact | Mitigation | Propriétaire |
|---|---|---|---|---|---|
| R1 | Incompatibilité de packages Python dans le miroir air-gapped | Moyenne | Élevé | Valider toutes les dépendances en environnement de test (pré-prod) avant déploiement ; maintenir un fichier `requirements.txt` figé et testé | Équipe DevOps |
| R2 | Latence réseau inter-zones impactant Patroni / Sentinel | Faible | Élevé | Valider la latence réseau < 2 ms entre les zones avant Phase 1 ; configurer les timeouts Patroni en conséquence | Équipe Réseau |
| R3 | Conflit SELinux avec Superset / Gunicorn | Moyenne | Moyen | Préparer les modules SELinux custom en Phase 0 ; tester en permissive avant passage en enforcing | Équipe Sécurité |
| R4 | Indisponibilité des équipes DBA / Sécurité (ressources partagées) | Moyenne | Élevé | Réserver les créneaux dès le kick-off ; prévoir des fenêtres de contingence (+1 semaine par phase critique) | Chef de projet |
| R5 | Rejet au comité go/no-go pour non-conformité sécurité | Faible | Critique | Impliquer le RSSI dès Phase 0 ; revues de sécurité continues (shift-left) | RSSI |
| R6 | Performance insuffisante sous charge (200 utilisateurs) | Faible | Élevé | Dimensionner les VMs avec marge (+20 %) ; test de charge en Phase 5 avec possibilité de scale-up | Équipe Perf |
| R7 | Perte de données PostgreSQL lors du failover Patroni | Très faible | Critique | Réplication synchrone sur au moins 1 replica ; tests de failover systématiques en Phase 1 | DBA |
| R8 | Rotation des équipes projet (turnover) | Moyenne | Moyen | Documentation exhaustive (runbooks, ADR) ; sessions de knowledge transfer planifiées | Chef de projet |

---

## 7. Critères de go/no-go

Le comité go/no-go se réunit en **fin de semaine S9**. La décision est prise sur la base des critères suivants :

### Critères obligatoires (tous doivent être verts)

| # | Critère | Vérification | Statut |
|---|---|---|---|
| G1 | Recette fonctionnelle validée par les métiers | PV de recette signé | ☐ |
| G2 | Aucune vulnérabilité critique ou haute ouverte | Rapport de scan | ☐ |
| G3 | Validation sécurité RSSI obtenue | PV RSSI signé | ☐ |
| G4 | Tests de failover réussis (PG, Redis, Nginx) | PV de test | ☐ |
| G5 | Test de charge réussi (200 utilisateurs, P95 < 5 s) | Rapport de charge | ☐ |
| G6 | Backup et restauration PITR validés | PV de restauration | ☐ |
| G7 | Monitoring et alertes opérationnels | Dashboard Grafana | ☐ |
| G8 | Runbooks d'exploitation disponibles et validés N2 | Document signé | ☐ |
| G9 | Procédure de rollback testée (dry-run) | PV de rollback | ☐ |
| G10 | DPIA finalisé et validé DPO | Document signé | ☐ |

### Critères souhaitables (au moins 2 sur 3)

| # | Critère | Vérification | Statut |
|---|---|---|---|
| S1 | Formation administrateurs réalisée | Feuille d'émargement | ☐ |
| S2 | Formation utilisateurs réalisée | Feuille d'émargement | ☐ |
| S3 | Score CIS Benchmark ≥ 90 % | Rapport OpenSCAP | ☐ |

---

## 8. Plan de communication

| Phase | Audience | Canal | Fréquence | Contenu |
|---|---|---|---|---|
| Toutes | Équipe projet | Stand-up (Teams/Slack) | Quotidien | Avancement, blocages |
| Toutes | Comité de pilotage | Comité de suivi | Hebdomadaire | Tableau de bord projet, risques, jalons |
| Phase 0 | DSI, RSSI, DPO | Réunion de cadrage | Une fois | Périmètre, architecture, planning |
| Phase 2 | Utilisateurs métier | Communication interne | Une fois | Annonce du projet, calendrier de formation |
| Phase 3 | RSSI, Audit interne | Réunion de revue sécurité | Une fois | Résultats de hardening, scans, pentest |
| Phase 5 | Tous les utilisateurs | Email + intranet | Une fois | Annonce de mise en service, guide d'accès |
| Phase 5 | Support N1/N2 | Transfert de compétences | Une fois | Runbooks, procédures d'escalade |
| Post-MEP | Comité de pilotage | Bilan de projet | Une fois | Retour d'expérience, indicateurs de succès |

---

## 9. Plan de formation

### 9.1 Formation administrateurs (N2) — 2 jours

| Module | Durée | Contenu |
|---|---|---|
| Architecture et composants | 2 h | Topologie, flux réseau, rôles des VMs |
| Administration Superset | 4 h | Configuration, gestion des datasources, cache, rôles RBAC |
| Administration PostgreSQL Patroni | 3 h | Monitoring, failover manuel, maintenance, PITR |
| Administration Redis Sentinel | 2 h | Monitoring, failover, purge cache |
| Exploitation courante | 3 h | Runbooks, procédures de redémarrage, logs, alertes |
| Procédure de mise à jour | 2 h | Upgrade Superset air-gapped, rollback |

### 9.2 Formation utilisateurs finaux — 1 jour

| Module | Durée | Contenu |
|---|---|---|
| Prise en main Superset | 2 h | Navigation, dashboards, filtres, exports |
| Création de charts | 2 h | Types de visualisation, SQL Lab (pour profils Alpha) |
| Bonnes pratiques | 1 h | Nommage, partage, gouvernance des dashboards |
| Support et escalade | 1 h | Qui contacter, comment signaler un incident |

### 9.3 Supports livrés

- Guide administrateur (PDF/Confluence)
- Guide utilisateur (PDF/Confluence)
- Vidéos de démonstration (optionnel)
- FAQ

---

## 10. Stratégie de rollback

### 10.1 Principes

- Chaque phase dispose de son propre point de rollback
- Le rollback est **testé en dry-run** avant la mise en production (Phase 5, activité 5.4)
- Le rollback complet ramène l'infrastructure à l'état pré-déploiement en **< 2 heures**

### 10.2 Procédures par phase

| Phase | Action de rollback | Temps estimé | Données à risque |
|---|---|---|---|
| Phase 0 | Décommissionner les 13 VMs | 30 min | Aucune (greenfield) |
| Phase 1 | Arrêter Patroni + Redis, supprimer les données | 30 min | Aucune |
| Phase 2 | Arrêter les services Superset, Celery, Nginx | 15 min | Métadonnées Superset (dashboards) |
| Phase 3 | Rétablir la configuration pré-hardening (snapshots VM) | 45 min | Aucune |
| Phase 4 | Désactiver les exporters et alertes | 15 min | Aucune |
| Phase 5 (post-MEP) | Couper la VIP, rediriger vers la page de maintenance | 5 min | Dashboards créés par les utilisateurs |

### 10.3 Procédure de rollback post-MEP

```
1. Décision de rollback par le directeur de projet
2. Communication aux utilisateurs (email + bannière intranet)
3. Couper la VIP Keepalived → page de maintenance Nginx
4. Snapshot des bases PostgreSQL (pg_dump) pour conservation
5. Arrêt des services : Celery → Superset → Nginx
6. Arrêt des bases : Redis → PostgreSQL
7. Notification au comité de pilotage
8. Analyse post-mortem et plan de remédiation
```

### 10.4 Point de non-retour

Le **point de non-retour** est atteint lorsque :
- Les utilisateurs métier ont créé des dashboards de production (données métier dans Superset)
- La plateforme est référencée dans les processus métier (reporting réglementaire)

Au-delà de ce point, un rollback nécessite une migration des contenus vers une solution alternative.

---

## Annexes

### A. Matrice RACI synthétique

| Activité | Chef de projet | Architecte | DevOps | DBA | Sécurité | Réseau | Métier |
|---|---|---|---|---|---|---|---|
| Provisioning VMs | A | C | R | I | I | C | I |
| Pipeline air-gapped | A | C | R | I | C | I | I |
| Cluster PostgreSQL | A | C | I | R | C | I | I |
| Cluster Redis | A | C | R | I | C | I | I |
| Déploiement Superset | A | C | R | C | I | I | I |
| Hardening | A | C | C | C | R | C | I |
| Monitoring | A | I | R | C | I | I | I |
| Recette fonctionnelle | A | I | C | I | I | I | R |
| Formation | A | I | C | I | I | I | R |
| Go/No-Go | R | C | C | C | C | C | C |

*R = Responsable, A = Accountable, C = Consulté, I = Informé*

### B. Glossaire

| Terme | Définition |
|---|---|
| Air-gapped | Environnement sans accès Internet direct |
| Patroni | Outil de HA pour PostgreSQL basé sur un consensus distribué |
| Sentinel | Mécanisme de HA natif Redis pour le failover automatique |
| Keepalived | Démon VRRP fournissant une VIP flottante pour le failover réseau |
| PITR | Point-In-Time Recovery — restauration PostgreSQL à un instant précis |
| CIS Benchmark | Référentiel de durcissement publié par le Center for Internet Security |
| DORA | Digital Operational Resilience Act — réglementation européenne pour le secteur financier |
| DPIA | Data Protection Impact Assessment — analyse d'impact RGPD |

---

*Document généré par l'agent samourai-transformation-writer — ArchiKit v1.0*
*Ce document est un draft et doit être validé par le comité de pilotage avant exécution.*
