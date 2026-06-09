---
title: "Backlog technique — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-backlog-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Backlog technique — Apache Superset sur RHEL 9

> **Architecture cible** : 13 VMs RHEL 9 — Gunicorn, Celery, Redis Sentinel, PostgreSQL Patroni, Nginx+Keepalived, Ansible — environnement air-gapped, LDAP, TLS mutuel, SELinux enforcing, LUKS2.

---

## Epic 1 : Préparation infrastructure

Mise en place des fondations : provisioning des 13 VMs, réseau, DNS, stockage chiffré.

- [ ] [US-001] En tant qu'ingénieur infra, je veux provisionner les 13 VMs RHEL 9 selon le sizing défini (CPU, RAM, disques) afin de disposer des ressources compute nécessaires — Estimation : 5 — Priorité : P1
- [ ] [US-002] En tant qu'ingénieur infra, je veux configurer le réseau (VLANs, sous-réseaux, routes) entre les VMs afin d'isoler les flux applicatifs, données et administration — Estimation : 5 — Priorité : P1
- [ ] [US-003] En tant qu'ingénieur infra, je veux configurer les entrées DNS internes (forward et reverse) pour chaque VM afin de garantir la résolution de noms fiable — Estimation : 3 — Priorité : P1
- [ ] [US-004] En tant qu'ingénieur infra, je veux chiffrer les volumes de données avec LUKS2 afin de protéger les données au repos conformément aux exigences bancaires — Estimation : 5 — Priorité : P1
- [ ] [US-005] En tant qu'ingénieur infra, je veux configurer le stockage LVM sur chaque VM (partitions /data, /var/log, /opt) afin de séparer les points de montage selon les bonnes pratiques CIS — Estimation : 3 — Priorité : P1
- [ ] [US-006] En tant qu'ingénieur infra, je veux configurer NTP/chrony sur toutes les VMs afin de synchroniser les horloges pour la corrélation des logs et le bon fonctionnement de Patroni — Estimation : 2 — Priorité : P1
- [ ] [US-007] En tant qu'ingénieur infra, je veux créer les comptes de service applicatifs (superset, postgres, redis) avec les UID/GID standardisés afin d'uniformiser les permissions — Estimation : 2 — Priorité : P2
- [ ] [US-008] En tant qu'ingénieur infra, je veux valider la connectivité réseau entre toutes les VMs (ports requis) afin de confirmer que les flux nécessaires sont ouverts — Estimation : 2 — Priorité : P1

---

## Epic 2 : Pipeline air-gapped

Construction du pipeline de distribution logicielle en environnement déconnecté.

- [ ] [US-009] En tant qu'ingénieur build, je veux créer un miroir RPM local (BaseOS, AppStream, EPEL) afin de fournir les paquets système sans accès Internet — Estimation : 5 — Priorité : P1
- [ ] [US-010] En tant qu'ingénieur build, je veux mettre en place un dépôt PyPI local (devpi ou bandersnatch) contenant les wheels Superset et dépendances afin de permettre l'installation pip offline — Estimation : 5 — Priorité : P1
- [ ] [US-011] En tant qu'ingénieur build, je veux définir et documenter la procédure de transfert via sas sécurisé (diode réseau) afin de transférer les artefacts de la zone connectée vers la zone air-gapped — Estimation : 3 — Priorité : P1
- [ ] [US-012] En tant qu'ingénieur build, je veux générer les fichiers requirements.txt verrouillés (pip freeze) et les hashs SHA256 de chaque package afin de garantir l'intégrité et la reproductibilité — Estimation : 3 — Priorité : P1
- [ ] [US-013] En tant qu'ingénieur build, je veux créer un script de vérification d'intégrité post-transfert (checksums GPG) afin de détecter toute altération des artefacts — Estimation : 3 — Priorité : P1
- [ ] [US-014] En tant qu'ingénieur build, je veux configurer les repos yum/dnf sur chaque VM pour pointer vers le miroir local afin de rendre l'installation transparente — Estimation : 2 — Priorité : P1
- [ ] [US-015] En tant qu'ingénieur build, je veux versionner et archiver chaque lot de paquets transférés afin de permettre un rollback vers un état connu — Estimation : 2 — Priorité : P2

---

## Epic 3 : Installation composants socle

Déploiement de PostgreSQL Patroni, Redis Sentinel et etcd.

- [ ] [US-016] En tant que DBA, je veux installer PostgreSQL 15 sur les 3 nœuds dédiés afin de disposer du SGBD pour Superset — Estimation : 3 — Priorité : P1
- [ ] [US-017] En tant que DBA, je veux configurer le cluster Patroni (3 nœuds, etcd comme DCS) afin d'assurer le failover automatique de PostgreSQL — Estimation : 8 — Priorité : P1
- [ ] [US-018] En tant que DBA, je veux déployer etcd en cluster 3 nœuds afin de fournir le consensus store pour Patroni — Estimation : 5 — Priorité : P1
- [ ] [US-019] En tant que DBA, je veux créer la base de données Superset, le rôle applicatif et appliquer les grants minimaux afin de respecter le principe de moindre privilège — Estimation : 3 — Priorité : P1
- [ ] [US-020] En tant qu'ingénieur middleware, je veux installer Redis Sentinel (3 nœuds : 1 master + 2 replicas + 3 sentinels) afin de fournir le cache et le broker Celery en haute disponibilité — Estimation : 5 — Priorité : P1
- [ ] [US-021] En tant qu'ingénieur middleware, je veux configurer l'authentification Redis par mot de passe (requirepass + masterauth) afin de sécuriser les accès — Estimation : 2 — Priorité : P1
- [ ] [US-022] En tant que DBA, je veux activer les connexions TLS sur PostgreSQL (ssl = on, certificats CA interne) afin de chiffrer les flux en transit — Estimation : 3 — Priorité : P1
- [ ] [US-023] En tant qu'ingénieur middleware, je veux activer le chiffrement TLS sur Redis afin de protéger les données en transit entre Superset et le cache/broker — Estimation : 3 — Priorité : P1

---

## Epic 4 : Installation Apache Superset

Déploiement de l'application Superset avec Gunicorn et Celery.

- [ ] [US-024] En tant qu'ingénieur applicatif, je veux créer un virtualenv Python 3.11 dédié sur les nœuds Superset afin d'isoler les dépendances applicatives — Estimation : 2 — Priorité : P1
- [ ] [US-025] En tant qu'ingénieur applicatif, je veux installer Apache Superset et ses dépendances via pip depuis le dépôt PyPI local afin de déployer l'application en mode offline — Estimation : 5 — Priorité : P1
- [ ] [US-026] En tant qu'ingénieur applicatif, je veux rédiger le fichier superset_config.py (SECRET_KEY, SQLALCHEMY_DATABASE_URI, cache, feature flags) afin de configurer Superset pour l'environnement cible — Estimation : 5 — Priorité : P1
- [ ] [US-027] En tant qu'ingénieur applicatif, je veux exécuter `superset db upgrade` et `superset init` afin d'initialiser le schéma et les rôles par défaut — Estimation : 2 — Priorité : P1
- [ ] [US-028] En tant qu'ingénieur applicatif, je veux configurer Gunicorn (workers, bind, timeout, access log) comme serveur WSGI afin de servir Superset en production — Estimation : 3 — Priorité : P1
- [ ] [US-029] En tant qu'ingénieur applicatif, je veux configurer les workers Celery (concurrency, queues, broker Sentinel) afin d'exécuter les tâches asynchrones (rapports, alertes, cache warmup) — Estimation : 5 — Priorité : P1
- [ ] [US-030] En tant qu'ingénieur applicatif, je veux créer les unités systemd pour Gunicorn, Celery worker et Celery beat afin de gérer le cycle de vie des processus — Estimation : 3 — Priorité : P1
- [ ] [US-031] En tant qu'ingénieur applicatif, je veux créer le compte admin initial Superset et vérifier l'accès à l'interface web afin de valider le déploiement de base — Estimation : 1 — Priorité : P1

---

## Epic 5 : Sécurité et hardening

Durcissement CIS, SELinux, TLS, firewall et audit.

- [ ] [US-032] En tant qu'ingénieur sécurité, je veux appliquer le profil CIS RHEL 9 Level 2 (via oscap/ansible-lockdown) afin de durcir chaque VM selon le référentiel bancaire — Estimation : 8 — Priorité : P1
- [ ] [US-033] En tant qu'ingénieur sécurité, je veux configurer SELinux en mode enforcing avec les politiques personnalisées pour Superset, PostgreSQL et Redis afin de confiner chaque service — Estimation : 8 — Priorité : P1
- [ ] [US-034] En tant qu'ingénieur sécurité, je veux déployer les certificats TLS (CA interne) sur tous les composants (Nginx, PostgreSQL, Redis, etcd) afin de chiffrer toutes les communications — Estimation : 5 — Priorité : P1
- [ ] [US-035] En tant qu'ingénieur sécurité, je veux configurer firewalld sur chaque VM (zones, services, ports) afin de n'autoriser que les flux strictement nécessaires — Estimation : 5 — Priorité : P1
- [ ] [US-036] En tant qu'ingénieur sécurité, je veux configurer auditd (règles STIG, surveillance fichiers sensibles) afin de tracer les accès et modifications critiques — Estimation : 3 — Priorité : P1
- [ ] [US-037] En tant qu'ingénieur sécurité, je veux configurer la rotation des logs (logrotate) et la centralisation (rsyslog vers SIEM) afin de conserver et analyser les journaux — Estimation : 3 — Priorité : P2
- [ ] [US-038] En tant qu'ingénieur sécurité, je veux désactiver les services inutiles et restreindre les accès SSH (clés uniquement, AllowGroups) afin de réduire la surface d'attaque — Estimation : 3 — Priorité : P1
- [ ] [US-039] En tant qu'ingénieur sécurité, je veux exécuter un scan de vulnérabilité (OpenSCAP + Nessus) post-hardening afin de vérifier la conformité et détecter les écarts — Estimation : 3 — Priorité : P1

---

## Epic 6 : Intégration LDAP/SSO

Connexion de Superset à l'annuaire d'entreprise.

- [ ] [US-040] En tant qu'ingénieur applicatif, je veux configurer Flask-AppBuilder pour l'authentification LDAP (AUTH_TYPE = AUTH_LDAP) afin de permettre aux utilisateurs de se connecter avec leurs identifiants d'entreprise — Estimation : 5 — Priorité : P1
- [ ] [US-041] En tant qu'ingénieur applicatif, je veux configurer le bind DN, le search filter et le base DN LDAP afin de cibler correctement l'annuaire Active Directory — Estimation : 3 — Priorité : P1
- [ ] [US-042] En tant qu'ingénieur applicatif, je veux mapper les groupes LDAP aux rôles Superset (Admin, Alpha, Gamma, sql_lab) afin d'automatiser l'attribution des droits — Estimation : 5 — Priorité : P1
- [ ] [US-043] En tant qu'ingénieur applicatif, je veux configurer la connexion LDAPS (port 636, certificat CA) afin de chiffrer les échanges d'authentification — Estimation : 3 — Priorité : P1
- [ ] [US-044] En tant qu'ingénieur applicatif, je veux implémenter un fallback d'authentification locale (compte break-glass) afin de conserver un accès admin en cas d'indisponibilité LDAP — Estimation : 2 — Priorité : P1
- [ ] [US-045] En tant que testeur, je veux valider l'authentification LDAP avec différents profils (admin, analyste, lecteur) afin de confirmer le bon fonctionnement du mapping de rôles — Estimation : 3 — Priorité : P1

---

## Epic 7 : Haute disponibilité

Mise en place du load balancing et des mécanismes de failover.

- [ ] [US-046] En tant qu'ingénieur infra, je veux installer et configurer Nginx en reverse proxy sur 2 nœuds afin de distribuer le trafic vers les instances Gunicorn — Estimation : 5 — Priorité : P1
- [ ] [US-047] En tant qu'ingénieur infra, je veux configurer les upstream Nginx avec health checks afin de retirer automatiquement les backends défaillants — Estimation : 3 — Priorité : P1
- [ ] [US-048] En tant qu'ingénieur infra, je veux déployer Keepalived (VRRP) sur les 2 nœuds Nginx afin de fournir une VIP flottante pour la haute disponibilité du point d'entrée — Estimation : 5 — Priorité : P1
- [ ] [US-049] En tant qu'ingénieur infra, je veux configurer la terminaison TLS sur Nginx (certificat wildcard ou SAN, HSTS, OCSP stapling) afin de sécuriser l'accès utilisateur — Estimation : 3 — Priorité : P1
- [ ] [US-050] En tant que testeur, je veux exécuter un test de failover Patroni (arrêt du primary) afin de valider la promotion automatique du standby — Estimation : 3 — Priorité : P1
- [ ] [US-051] En tant que testeur, je veux exécuter un test de failover Redis Sentinel (arrêt du master) afin de valider la promotion automatique d'un replica — Estimation : 3 — Priorité : P1
- [ ] [US-052] En tant que testeur, je veux exécuter un test de failover Keepalived (arrêt du nœud Nginx actif) afin de valider la bascule de la VIP — Estimation : 2 — Priorité : P1
- [ ] [US-053] En tant que testeur, je veux exécuter un test de failover applicatif (arrêt d'un nœud Superset) afin de valider la continuité de service via le load balancer — Estimation : 2 — Priorité : P1

---

## Epic 8 : Supervision et monitoring

Déploiement de la stack d'observabilité.

- [ ] [US-054] En tant qu'ingénieur monitoring, je veux installer Prometheus sur le nœud de supervision afin de collecter les métriques de l'ensemble de la plateforme — Estimation : 3 — Priorité : P2
- [ ] [US-055] En tant qu'ingénieur monitoring, je veux déployer node_exporter sur chaque VM afin de collecter les métriques système (CPU, mémoire, disque, réseau) — Estimation : 2 — Priorité : P2
- [ ] [US-056] En tant qu'ingénieur monitoring, je veux déployer postgres_exporter sur les nœuds PostgreSQL afin de surveiller les métriques de la base (connexions, transactions, réplication) — Estimation : 3 — Priorité : P2
- [ ] [US-057] En tant qu'ingénieur monitoring, je veux déployer redis_exporter sur les nœuds Redis afin de surveiller les métriques du cache/broker (mémoire, hit ratio, réplication) — Estimation : 2 — Priorité : P2
- [ ] [US-058] En tant qu'ingénieur monitoring, je veux configurer les métriques StatsD/Prometheus de Superset afin de surveiller les performances applicatives (requêtes, latence, erreurs) — Estimation : 3 — Priorité : P2
- [ ] [US-059] En tant qu'ingénieur monitoring, je veux créer les dashboards Grafana (système, PostgreSQL, Redis, Superset) afin de visualiser l'état de santé de la plateforme — Estimation : 5 — Priorité : P2
- [ ] [US-060] En tant qu'ingénieur monitoring, je veux configurer les règles d'alerte Prometheus (AlertManager) avec notification par e-mail afin d'être prévenu en cas d'incident — Estimation : 3 — Priorité : P2

---

## Epic 9 : Sauvegarde et restauration

Stratégie de sauvegarde et validation de la restauration.

- [ ] [US-061] En tant que DBA, je veux mettre en place pgBackRest pour les sauvegardes PostgreSQL (full + incrémentales) afin de protéger les données applicatives — Estimation : 5 — Priorité : P1
- [ ] [US-062] En tant que DBA, je veux configurer la rétention des sauvegardes (7 jours daily, 4 semaines weekly) afin de respecter la politique de conservation — Estimation : 2 — Priorité : P1
- [ ] [US-063] En tant qu'ingénieur applicatif, je veux créer un script de sauvegarde des fichiers de configuration (superset_config.py, nginx, Patroni, Redis) afin de pouvoir reconstruire l'environnement — Estimation : 3 — Priorité : P1
- [ ] [US-064] En tant qu'ingénieur infra, je veux planifier les sauvegardes via cron/systemd timers afin d'automatiser l'exécution quotidienne — Estimation : 2 — Priorité : P1
- [ ] [US-065] En tant que DBA, je veux exécuter un test de restauration PostgreSQL complet sur un environnement isolé afin de valider le RPO et le RTO — Estimation : 5 — Priorité : P1
- [ ] [US-066] En tant qu'ingénieur infra, je veux chiffrer les sauvegardes (GPG ou pgBackRest cipher) afin de protéger les données sauvegardées — Estimation : 3 — Priorité : P1
- [ ] [US-067] En tant qu'ingénieur infra, je veux exporter les sauvegardes vers un stockage externe (NFS/SAN) afin de disposer d'une copie hors-nœud — Estimation : 3 — Priorité : P2

---

## Epic 10 : Automatisation Ansible

Infrastructure as Code pour le déploiement et la maintenance.

- [ ] [US-068] En tant qu'ingénieur DevOps, je veux créer l'inventaire Ansible (groupes : superset, postgres, redis, nginx, monitoring) afin de cibler les déploiements par rôle — Estimation : 2 — Priorité : P1
- [ ] [US-069] En tant qu'ingénieur DevOps, je veux développer le rôle Ansible `common` (NTP, DNS, users, firewalld, hardening de base) afin de standardiser la configuration de base — Estimation : 5 — Priorité : P1
- [ ] [US-070] En tant qu'ingénieur DevOps, je veux développer le rôle Ansible `postgresql-patroni` (install, config, bootstrap cluster) afin d'automatiser le déploiement du cluster PostgreSQL — Estimation : 8 — Priorité : P1
- [ ] [US-071] En tant qu'ingénieur DevOps, je veux développer le rôle Ansible `redis-sentinel` (install, config master/replica/sentinel) afin d'automatiser le déploiement du cluster Redis — Estimation : 5 — Priorité : P1
- [ ] [US-072] En tant qu'ingénieur DevOps, je veux développer le rôle Ansible `superset` (virtualenv, pip install, config, systemd) afin d'automatiser le déploiement applicatif — Estimation : 8 — Priorité : P1
- [ ] [US-073] En tant qu'ingénieur DevOps, je veux développer le rôle Ansible `nginx-keepalived` (install, reverse proxy, VRRP) afin d'automatiser le déploiement du load balancer — Estimation : 5 — Priorité : P1
- [ ] [US-074] En tant qu'ingénieur DevOps, je veux créer le playbook principal orchestrant tous les rôles dans l'ordre afin de permettre un déploiement end-to-end en une commande — Estimation : 3 — Priorité : P1
- [ ] [US-075] En tant qu'ingénieur DevOps, je veux intégrer Ansible Vault pour les secrets (mots de passe, clés privées) afin de ne jamais stocker de secrets en clair dans le code — Estimation : 3 — Priorité : P1

---

## Epic 11 : Validation et recette

Tests de bout en bout, performance, sécurité et PRA.

- [ ] [US-076] En tant que testeur, je veux exécuter les tests fonctionnels Superset (connexion, création dataset, création dashboard, exploration) afin de valider les cas d'usage métier — Estimation : 5 — Priorité : P1
- [ ] [US-077] En tant que testeur, je veux exécuter un test de charge (50 utilisateurs concurrents, JMeter/Locust) afin de valider les performances sous charge nominale — Estimation : 5 — Priorité : P1
- [ ] [US-078] En tant que testeur, je veux exécuter un test de stress (montée progressive jusqu'à dégradation) afin d'identifier les limites de la plateforme — Estimation : 5 — Priorité : P2
- [ ] [US-079] En tant qu'ingénieur sécurité, je veux exécuter un scan de sécurité applicatif (OWASP ZAP) sur l'interface Superset afin de détecter les vulnérabilités web — Estimation : 3 — Priorité : P1
- [ ] [US-080] En tant que testeur, je veux exécuter le plan PRA complet (perte d'un nœud de chaque type) afin de valider la résilience de l'architecture — Estimation : 8 — Priorité : P1
- [ ] [US-081] En tant que testeur, je veux rédiger le procès-verbal de recette avec les résultats de tous les tests afin de formaliser l'acceptation de la plateforme — Estimation : 3 — Priorité : P1

---

## Epic 12 : Documentation et formation

Livrables documentaires et transfert de compétences.

- [ ] [US-082] En tant que tech writer, je veux rédiger le guide d'installation (runbook) pas-à-pas afin de permettre la reproduction du déploiement — Estimation : 5 — Priorité : P1
- [ ] [US-083] En tant que tech writer, je veux rédiger le guide d'exploitation (démarrage, arrêt, scaling, rotation certificats) afin de permettre aux ops de gérer la plateforme au quotidien — Estimation : 5 — Priorité : P1
- [ ] [US-084] En tant que tech writer, je veux rédiger le guide de dépannage (FAQ, arbres de décision, commandes diagnostic) afin de réduire le temps de résolution des incidents — Estimation : 3 — Priorité : P1
- [ ] [US-085] En tant que tech writer, je veux rédiger le dossier d'architecture technique (DAT) afin de documenter les choix techniques et les flux — Estimation : 5 — Priorité : P1
- [ ] [US-086] En tant que tech writer, je veux rédiger le plan de reprise d'activité (PRA) afin de formaliser les procédures de recovery — Estimation : 5 — Priorité : P1
- [ ] [US-087] En tant que formateur, je veux préparer et animer une session de formation ops (4h) afin de transférer les compétences d'exploitation — Estimation : 5 — Priorité : P2
- [ ] [US-088] En tant que formateur, je veux préparer et animer une session de formation utilisateurs Superset (2h) afin de permettre aux analystes d'être autonomes — Estimation : 3 — Priorité : P2

---

## Résumé

| Epic | Stories | Points | Priorité dominante |
|------|---------|--------|---------------------|
| 1 — Préparation infrastructure | 8 | 27 | P1 |
| 2 — Pipeline air-gapped | 7 | 23 | P1 |
| 3 — Installation composants socle | 8 | 32 | P1 |
| 4 — Installation Apache Superset | 8 | 26 | P1 |
| 5 — Sécurité et hardening | 8 | 38 | P1 |
| 6 — Intégration LDAP/SSO | 6 | 21 | P1 |
| 7 — Haute disponibilité | 8 | 26 | P1 |
| 8 — Supervision et monitoring | 7 | 21 | P2 |
| 9 — Sauvegarde et restauration | 7 | 23 | P1 |
| 10 — Automatisation Ansible | 8 | 39 | P1 |
| 11 — Validation et recette | 6 | 29 | P1 |
| 12 — Documentation et formation | 7 | 31 | P1 |
| **Total** | **88** | **336** | — |
