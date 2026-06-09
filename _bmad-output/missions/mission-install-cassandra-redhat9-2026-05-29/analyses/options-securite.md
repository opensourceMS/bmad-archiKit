---
title: "Options d'architecture de sécurité"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-security-architect"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Options d'architecture de sécurité

## Conventions

**Notation des matrices de décision** : chaque critère est pondéré (poids de 1 à 5). Chaque option est notée de 1 (faible) à 5 (excellent). Le score pondéré = poids × note. L'option recommandée est celle avec le score total le plus élevé.

**Contexte réglementaire applicable** : IEC 62443 (SL2/SL3), RGPD, NIS2. Environnement air-gapped, industrie IoT/SCADA.

---

## 1. Authentification Cassandra

### 1.1 Options

#### Option A — PasswordAuthenticator (natif Cassandra)

- **Description** : Authentification interne Cassandra par identifiant/mot de passe. Les credentials sont stockés dans le keyspace `system_auth` (table `roles`), hashés en bcrypt. Configuration via `authenticator: PasswordAuthenticator` dans `cassandra.yaml`.
- **Avantages** :
  - Zéro dépendance externe — fonctionne nativement en air-gapped
  - Configuration simple et bien documentée
  - Pas d'infrastructure supplémentaire à maintenir
  - Suffisant pour un cluster dédié avec un nombre limité de comptes applicatifs
  - Hot-reloading des credentials sans redémarrage
- **Inconvénients** :
  - Gestion décentralisée des comptes (pas de SSO, pas de centralisation des identités)
  - Politique de rotation des mots de passe à implémenter manuellement (scripts, Ansible)
  - Pas de MFA possible
  - Hashage bcrypt par défaut — latence de première connexion notable (tunable via `bcrypt_rounds`)
  - Scalabilité limitée si multiplication des comptes utilisateurs humains
- **Risques** : Dérive des comptes si la gouvernance n'est pas formalisée (comptes orphelins, mots de passe non rotés).

#### Option B — LDAP Authenticator (plugin communautaire ou commercial)

- **Description** : Délégation de l'authentification à un annuaire LDAP/Active Directory interne via un plugin (ex. DataStax Enterprise LDAP Authenticator, ou plugins communautaires open source). Les credentials sont vérifiés auprès de l'annuaire, les autorisations restent gérées par `CassandraAuthorizer`.
- **Avantages** :
  - Centralisation des identités sur l'annuaire d'entreprise
  - Politique de mots de passe unifiée (complexité, expiration, verrouillage)
  - Désactivation d'un compte immédiatement effective sur tous les systèmes
  - Audit centralisé des accès
- **Inconvénients** :
  - **Dépendance réseau** : l'annuaire LDAP doit être accessible depuis les nœuds Cassandra — point de défaillance unique pour l'authentification
  - Pas de plugin LDAP officiel dans Apache Cassandra open source (nécessite DataStax Enterprise ou plugin tiers)
  - Latence d'authentification accrue (appel réseau vers l'annuaire)
  - Complexité de configuration et de maintenance du plugin
  - En air-gapped : l'annuaire LDAP doit être dans le même réseau isolé
  - Risque de verrouillage total si l'annuaire est indisponible (prévoir un fallback local)
- **Risques** : Indisponibilité de l'annuaire LDAP = impossibilité de se connecter au cluster. Nécessite un mécanisme de fallback sur un superutilisateur local.

#### Option C — Kerberos (GSSAPI) via plugin

- **Description** : Authentification forte via tickets Kerberos (GSSAPI/SPNEGO). Nécessite un KDC (Key Distribution Center) interne et un plugin Cassandra compatible.
- **Avantages** :
  - Authentification mutuelle (client et serveur s'authentifient réciproquement)
  - Pas de transmission de mot de passe sur le réseau
  - Standard industriel éprouvé pour les environnements sécurisés
  - Intégration possible avec Active Directory (KDC intégré)
- **Inconvénients** :
  - **Complexité très élevée** : KDC, keytabs, synchronisation horaire stricte, configuration JAAS
  - Pas de support natif dans Apache Cassandra open source (plugin DataStax Enterprise ou développement custom)
  - Infrastructure KDC à provisionner et maintenir en air-gapped
  - Dépendance à la synchronisation NTP (déjà critique pour Cassandra, doublement critique avec Kerberos)
  - Debugging des problèmes d'authentification Kerberos notoirement complexe
  - Surcoût opérationnel disproportionné pour un cluster de 6 nœuds avec des comptes essentiellement applicatifs
- **Risques** : Complexité opérationnelle excessive par rapport au bénéfice dans un contexte industriel air-gapped avec des comptes principalement machine-to-machine.

### 1.2 Matrice de décision

| Critère | Poids | PasswordAuth | LDAP | Kerberos |
|---|:---:|:---:|:---:|:---:|
| Indépendance / résilience air-gapped | 5 | 5 (25) | 2 (10) | 2 (10) |
| Simplicité opérationnelle | 4 | 5 (20) | 3 (12) | 1 (4) |
| Centralisation des identités | 3 | 1 (3) | 5 (15) | 5 (15) |
| Conformité IEC 62443 / NIS2 | 4 | 3 (12) | 4 (16) | 5 (20) |
| Disponibilité sans infrastructure tierce | 5 | 5 (25) | 2 (10) | 1 (5) |
| Maturité / support Apache Cassandra OSS | 4 | 5 (20) | 2 (8) | 1 (4) |
| Sécurité intrinsèque du mécanisme | 3 | 3 (9) | 4 (12) | 5 (15) |
| **Score total** | | **114** | **83** | **73** |

### 1.3 Recommandation

**Option A — PasswordAuthenticator** est recommandée pour ce contexte. Justifications :

- En environnement air-gapped industriel, les comptes Cassandra sont essentiellement des comptes applicatifs (machine-to-machine entre les applications SCADA/IoT et le cluster). Le nombre de comptes est limité et prévisible.
- L'absence de dépendance externe maximise la résilience du cluster.
- La conformité IEC 62443 est satisfaite par : mots de passe forts, rotation périodique (automatisée via Ansible), principe du moindre privilège (`CassandraAuthorizer`), audit logging.

**Mesures compensatoires obligatoires** :
- Politique de mots de passe : minimum 16 caractères, complexité imposée, rotation trimestrielle
- Création d'un superutilisateur dédié, désactivation du compte `cassandra` par défaut
- Réplication `system_auth` en RF=3
- Automatisation de la rotation des credentials via Ansible Vault
- Documentation et audit des comptes actifs à chaque revue de sécurité

---

## 2. Chiffrement en transit (TLS)

### 2.1 Options

#### Option A — TLS inter-nœud et client-nœud avec PKI interne (certificats auto-signés par CA interne)

- **Description** : Activation de `server_encryption_options` (internode) et `client_encryption_options` dans `cassandra.yaml`. Les certificats sont émis par une autorité de certification (CA) interne. Keystores PKCS12 (ou JKS) contenant le certificat serveur + clé privée, truststores contenant le certificat CA.
- **Avantages** :
  - Chiffrement complet de toutes les communications (gossip inter-nœud, CQL client-nœud)
  - Contrôle total sur la chaîne de confiance (CA interne)
  - Parfaitement adapté à l'environnement air-gapped (pas de dépendance à une CA publique)
  - Cassandra 5.0 supporte le hot-reload des certificats (rotation sans redémarrage)
  - Possibilité d'authentification mutuelle TLS (mTLS) pour les clients
- **Inconvénients** :
  - Gestion manuelle du cycle de vie des certificats (émission, distribution, renouvellement)
  - Processus de distribution des keystores/truststores à sécuriser
- **Protocoles recommandés** : TLSv1.2 minimum, TLSv1.3 préféré. Cipher suites : `TLS_AES_256_GCM_SHA384`, `TLS_AES_128_GCM_SHA256`.

#### Option B — TLS client-nœud uniquement (inter-nœud en clair)

- **Description** : Chiffrement uniquement des connexions CQL client-nœud. Les communications inter-nœuds (gossip, streaming) restent en clair.
- **Avantages** :
  - Configuration plus simple (un seul jeu de certificats)
  - Performances inter-nœuds non impactées par le chiffrement TLS
  - Suffisant si le réseau inter-nœud est physiquement isolé et de confiance
- **Inconvénients** :
  - **Non conforme IEC 62443 SL2+** : les communications inter-nœuds non chiffrées exposent les données en transit sur le réseau interne
  - Non conforme NIS2 (exigence de chiffrement des données en transit)
  - Vulnérable au sniffing réseau et aux attaques man-in-the-middle sur le segment inter-nœud
  - La documentation Cassandra recommande explicitement le chiffrement inter-nœud en production
- **Risques** : Non-conformité réglementaire. Exposition des données en cas de compromission du réseau interne.

#### Option C — mTLS complet (authentification mutuelle client et inter-nœud)

- **Description** : TLS avec authentification mutuelle sur les deux canaux. Chaque client doit présenter un certificat émis par la CA interne. Chaque nœud vérifie l'identité du client via son certificat. Configuration : `require_client_auth: true` dans `client_encryption_options`.
- **Avantages** :
  - Niveau de sécurité maximal : authentification forte par certificat en plus du chiffrement
  - Double authentification : certificat TLS + credentials CQL (defense in depth)
  - Empêche toute connexion d'un client non autorisé (même avec des credentials valides, sans certificat = rejet)
  - Conforme aux exigences IEC 62443 SL3+
- **Inconvénients** :
  - Complexité opérationnelle accrue : chaque application cliente doit disposer de son propre keystore avec un certificat signé par la CA interne
  - Processus de provisionnement des certificats client à formaliser
  - Renouvellement des certificats client à planifier (risque de coupure si un certificat expire)
  - Debugging des problèmes de connexion plus complexe (cause TLS vs cause applicative)

### 2.2 Matrice de décision

| Critère | Poids | TLS complet (CA interne) | TLS client seul | mTLS complet |
|---|:---:|:---:|:---:|:---:|
| Conformité IEC 62443 / NIS2 | 5 | 4 (20) | 1 (5) | 5 (25) |
| Protection données en transit | 5 | 4 (20) | 2 (10) | 5 (25) |
| Simplicité opérationnelle | 4 | 4 (16) | 5 (20) | 2 (8) |
| Defense in depth | 4 | 3 (12) | 1 (4) | 5 (20) |
| Impact performance | 2 | 4 (8) | 5 (10) | 3 (6) |
| Compatibilité applications SCADA/IoT | 3 | 5 (15) | 5 (15) | 3 (9) |
| **Score total** | | **91** | **64** | **93** |

### 2.3 Recommandation

**Option C — mTLS complet** est recommandée pour la conformité IEC 62443 SL3 et NIS2, avec les nuances suivantes :

- **Inter-nœud** : TLS obligatoire avec `internode_encryption: all`, authentification mutuelle entre nœuds.
- **Client-nœud** : TLS obligatoire avec `require_client_auth: true`. Chaque application SCADA/IoT reçoit un certificat client dédié.
- **Protocole** : TLSv1.3 préféré, TLSv1.2 minimum. Désactiver TLSv1.0 et TLSv1.1.
- **Cipher suites** : restreindre aux suites AES-GCM 256 bits.

**Si le mTLS client est jugé trop contraignant** pour les applications IoT existantes (clients légers, capteurs avec drivers CQL limités), l'Option A (TLS complet sans mTLS client) reste conforme SL2 et constitue un compromis acceptable. Le mTLS peut être ajouté ultérieurement grâce au hot-reload des certificats.

> **[SEC-ALERTE-01] Chiffrement dès le jour 1**
> Le chiffrement TLS inter-nœud et client-nœud DOIT être configuré avant le premier démarrage du cluster en production. L'activation post-déploiement nécessite un rolling restart et un risque d'interruption.

---

## 3. Chiffrement au repos

### 3.1 Options

#### Option A — LUKS (Linux Unified Key Setup) sur les volumes de données

- **Description** : Chiffrement au niveau du block device via LUKS sur les partitions/LVM contenant les répertoires de données Cassandra (`data_file_directories`, `commitlog_directory`, `saved_caches_directory`). RHEL 9 supporte nativement LUKS2 avec `cryptsetup`.
- **Avantages** :
  - **Transparent pour Cassandra** : aucune modification de configuration Cassandra requise
  - Chiffrement de l'intégralité du volume (données, commit logs, caches, fichiers temporaires)
  - Protection contre le vol physique de disque ou de serveur
  - Intégré nativement à RHEL 9, supporté par Red Hat
  - Compatible FIPS 140-2 (mode FIPS de RHEL 9)
  - Performances acceptables avec AES-NI (accélération matérielle CPU)
  - Gestion des clés via `clevis` + Tang server (déverrouillage réseau automatique) ou passphrase stockée en TPM
- **Inconvénients** :
  - Overhead de performance I/O (5-15% selon le matériel et la charge)
  - Complexité du déverrouillage au boot en air-gapped (passphrase manuelle, TPM, ou Clevis/Tang)
  - Ne protège PAS contre un attaquant ayant un accès logique au système (une fois le volume déverrouillé, les données sont en clair pour tout processus)
  - Gestion du recovery en cas de perte de la clé LUKS
- **Risques** : Perte de la clé LUKS = perte irréversible des données. Un processus de sauvegarde des clés (escrow) est impératif.

#### Option B — Chiffrement applicatif Cassandra (Transparent Data Encryption — TDE)

- **Description** : Cassandra supporte le chiffrement au niveau SSTable via la configuration de `transparent_data_encryption_options` dans `cassandra.yaml`. Les SSTables sont chiffrées à l'écriture et déchiffrées à la lecture. Les clés de chiffrement sont stockées dans un keystore Java.
- **Avantages** :
  - Chiffrement sélectif possible (par table)
  - Protection des données même si un attaquant accède au filesystem
  - Indépendant du système d'exploitation
- **Inconvénients** :
  - **Fonctionnalité expérimentale** dans Apache Cassandra open source — non recommandée en production par la communauté
  - Ne chiffre pas les commit logs, hints, ni les caches (uniquement les SSTables)
  - Impact de performance significatif sur les opérations de lecture et compaction
  - Gestion des clés dans un keystore Java local (rotation complexe)
  - Documentation et retour d'expérience limités
  - Risque de perte de données en cas de corruption du keystore
- **Risques** : Maturité insuffisante pour un environnement industriel critique. Couverture incomplète (commit logs non chiffrés).

#### Option C — Sans chiffrement au repos

- **Description** : Aucun chiffrement des données stockées. La protection repose sur les contrôles d'accès OS (permissions fichiers, SELinux) et la sécurité physique.
- **Avantages** :
  - Aucun overhead de performance
  - Aucune complexité de gestion de clés
  - Simplicité opérationnelle maximale
- **Inconvénients** :
  - **Non conforme RGPD** si des données personnelles sont stockées (art. 32 : mesures techniques de protection)
  - Non conforme IEC 62443 SL3 (exigence de confidentialité des données au repos)
  - Vulnérable au vol physique de disque
  - Risque de non-conformité lors d'audits NIS2
- **Risques** : Non-conformité réglementaire potentielle. Acceptable uniquement si aucune donnée personnelle n'est stockée ET si la sécurité physique est garantie ET si le niveau de sécurité cible est SL1.

### 3.2 Matrice de décision

| Critère | Poids | LUKS | TDE Cassandra | Sans chiffrement |
|---|:---:|:---:|:---:|:---:|
| Conformité RGPD / IEC 62443 | 5 | 5 (25) | 4 (20) | 1 (5) |
| Maturité / support production | 5 | 5 (25) | 1 (5) | 5 (25) |
| Couverture du chiffrement | 4 | 5 (20) | 2 (8) | 1 (4) |
| Impact performance | 3 | 3 (9) | 2 (6) | 5 (15) |
| Simplicité opérationnelle | 3 | 3 (9) | 2 (6) | 5 (15) |
| Transparence pour Cassandra | 4 | 5 (20) | 3 (12) | 5 (20) |
| **Score total** | | **108** | **57** | **84** |

### 3.3 Recommandation

**Option A — LUKS** est recommandée. Justifications :

- Chiffrement transparent, mature, supporté par Red Hat, compatible FIPS.
- Couverture complète (données, commit logs, caches, swap).
- Le TDE Cassandra (Option B) est **exclu** en raison de son statut expérimental et de sa couverture incomplète.
- L'option sans chiffrement (Option C) est acceptable uniquement en l'absence de données personnelles et avec une sécurité physique forte, mais expose à des risques de non-conformité NIS2.

**Configuration recommandée** :
- LUKS2 avec `aes-xts-plain64`, clé 512 bits
- Déverrouillage automatique via Clevis + Tang server interne (ou TPM 2.0 si disponible)
- Sauvegarde des clés LUKS dans un coffre-fort physique (escrow hors-ligne)
- Chiffrement des volumes : `data_file_directories`, `commitlog_directory`, `saved_caches_directory`, swap

> **[SEC-ALERTE-02] Escrow des clés LUKS**
> La perte des clés LUKS entraîne une perte irréversible des données. Un processus d'escrow sécurisé (stockage hors-ligne des clés de récupération) est un prérequis absolu.

---

## 4. Durcissement OS RHEL 9

### 4.1 Options

#### Option A — CIS Benchmark RHEL 9 (Level 1 Server)

- **Description** : Application du profil CIS (Center for Internet Security) Benchmark pour RHEL 9, niveau 1 (Server). Le profil est disponible nativement dans RHEL 9 via `oscap` (OpenSCAP) et les profils SCAP fournis par Red Hat.
- **Avantages** :
  - Standard reconnu internationalement, largement adopté en environnement industriel
  - Profil disponible nativement dans RHEL 9 (`scap-security-guide`)
  - Automatisable via `oscap` pour l'audit et la remédiation
  - Level 1 : équilibre entre sécurité et opérabilité (pas de restrictions excessives)
  - Compatible avec les workloads Cassandra/Java après ajustements ciblés
  - Rapports d'audit générables automatiquement (conformité continue)
- **Inconvénients** :
  - Certaines règles peuvent impacter Cassandra (limites de processus, configuration réseau, audit logging verbeux)
  - Nécessite des exceptions documentées pour les besoins spécifiques de Cassandra
  - Level 1 peut être jugé insuffisant pour IEC 62443 SL3

#### Option B — DISA STIG RHEL 9

- **Description** : Application du profil DISA STIG (Security Technical Implementation Guide) pour RHEL 9. Profil d'origine militaire américaine, plus restrictif que CIS Level 1.
- **Avantages** :
  - Niveau de durcissement très élevé, conforme aux exigences gouvernementales et militaires
  - Profil disponible dans `scap-security-guide` RHEL 9
  - Fournit des CAT I/II/III (gravité) pour prioriser les remédiations
  - Reconnu par les auditeurs de sécurité comme référence de durcissement maximal
- **Inconvénients** :
  - **Très restrictif** : de nombreuses règles risquent de bloquer le fonctionnement de Cassandra (restrictions réseau, politique de mots de passe OS, auditd verbeux, restrictions de montage)
  - Nombre d'exceptions à documenter significativement plus élevé
  - Overhead de performance lié à l'audit système intensif (`auditd`)
  - Conçu pour des systèmes DoD américains — peut contenir des exigences non pertinentes pour un contexte industriel européen
  - Risque de faux positifs dans les scans de conformité (règles non applicables à un serveur BDD)
- **Risques** : Durcissement excessif provoquant des dysfonctionnements de Cassandra si les exceptions ne sont pas correctement identifiées et testées.

#### Option C — Profil custom basé sur CIS Level 1 + compléments IEC 62443

- **Description** : Profil personnalisé utilisant CIS Level 1 comme base, complété par des contrôles spécifiques IEC 62443 et des ajustements pour Cassandra. Le profil est documenté comme un tailoring SCAP ou un playbook Ansible de durcissement.
- **Avantages** :
  - **Adapté au contexte** : combinaison du durcissement CIS avec les exigences spécifiques IEC 62443
  - Exceptions Cassandra intégrées nativement au profil (pas de remédiation puis dé-remédiation)
  - Réutilisable et auditable (profil SCAP tailoring ou playbook Ansible)
  - Ajout de contrôles IEC 62443 non couverts par CIS (zones et conduits, contrôle d'accès OT)
- **Inconvénients** :
  - Effort initial de conception et de validation du profil custom
  - Nécessite une expertise croisée sécurité OS / Cassandra / IEC 62443
  - Maintenance du profil à chaque mise à jour RHEL ou Cassandra
  - Moins immédiatement reconnu par les auditeurs externes qu'un profil CIS ou STIG standard

### 4.2 Matrice de décision

| Critère | Poids | CIS Level 1 | DISA STIG | Custom CIS + IEC 62443 |
|---|:---:|:---:|:---:|:---:|
| Conformité IEC 62443 | 5 | 3 (15) | 4 (20) | 5 (25) |
| Compatibilité Cassandra | 5 | 4 (20) | 2 (10) | 5 (25) |
| Facilité d'implémentation | 4 | 5 (20) | 3 (12) | 3 (12) |
| Reconnaissance auditeurs | 3 | 5 (15) | 5 (15) | 3 (9) |
| Maintenabilité | 3 | 4 (12) | 3 (9) | 3 (9) |
| Automatisation (OpenSCAP) | 3 | 5 (15) | 5 (15) | 4 (12) |
| **Score total** | | **97** | **81** | **92** |

### 4.3 Recommandation

**Option A — CIS Benchmark Level 1** est recommandée comme point de départ, avec les compléments suivants :

- Appliquer le profil CIS Level 1 Server via `oscap` avec les exceptions Cassandra documentées
- Compléter par les contrôles IEC 62443 manquants (approche progressive vers l'Option C)
- Documenter chaque exception dans un registre de dérogations signé par le RSSI

**Exceptions Cassandra à prévoir** :
- `nofile` / `nproc` / `memlock` : limites élevées requises par Cassandra
- THP (Transparent Huge Pages) : doit être désactivé (contraire à certaines recommandations CIS)
- Ports ouverts : 7000/7001 (internode), 9042 (CQL), 7199 (JMX)
- SELinux : politique custom pour les répertoires de données Cassandra

**Contrôles complémentaires** :
- `auditd` : règles d'audit sur les fichiers de configuration Cassandra et les keystores
- Bannière de connexion SSH conforme IEC 62443
- Désactivation des services inutiles (`postfix`, `cups`, etc.)

> **[SEC-ALERTE-03] Test du profil de durcissement**
> Le profil de durcissement DOIT être testé en pré-production avec Cassandra en charge avant application en production. Un durcissement mal calibré peut provoquer des dysfonctionnements silencieux.

---

## 5. Gestion des certificats (PKI)

### 5.1 Options

#### Option A — PKI interne manuelle (OpenSSL)

- **Description** : Création d'une CA racine et d'une CA intermédiaire via OpenSSL. Émission manuelle des certificats serveur et client. Keystores PKCS12 générés via `keytool` ou `openssl pkcs12`. Distribution via Ansible.
- **Avantages** :
  - Zéro infrastructure supplémentaire
  - Contrôle total sur la chaîne de confiance
  - Parfaitement adapté à l'air-gapped (aucune dépendance réseau)
  - Processus simple pour un périmètre limité (6 nœuds + quelques clients)
  - Scripts automatisables (Ansible, bash)
- **Inconvénients** :
  - Processus manuel sujet aux erreurs (format des certificats, extensions, SANs)
  - Pas d'interface de gestion (CLI uniquement)
  - Pas de CRL/OCSP natif (révocation manuelle par redistribution du truststore)
  - Pas de traçabilité centralisée des certificats émis
  - Rotation des certificats nécessite un processus rigoureux et documenté
- **Risques** : Erreur humaine lors de l'émission ou du renouvellement. Oubli de renouvellement d'un certificat expiré.

#### Option B — HashiCorp Vault (mode offline / air-gapped)

- **Description** : Déploiement de HashiCorp Vault en mode standalone sur un serveur interne, avec le backend PKI (Secrets Engine PKI) pour l'émission et le renouvellement automatique des certificats. Vault fonctionne en air-gapped avec un backend de stockage local (fichier ou Raft intégré).
- **Avantages** :
  - **Automatisation du cycle de vie** : émission, renouvellement et révocation automatiques via API
  - Rotation des certificats automatisable (intégration avec Ansible ou agents Vault)
  - Audit trail complet de chaque opération sur les certificats
  - CRL intégrée pour la révocation
  - Gestion des secrets au-delà des certificats (credentials Cassandra, clés LUKS)
  - Backend Raft intégré (pas de dépendance à un stockage externe)
- **Inconvénients** :
  - Infrastructure supplémentaire à provisionner et maintenir (serveur Vault, unsealing, backup)
  - Complexité d'installation et d'opération de Vault en air-gapped (unsealing manuel ou auto-unseal via KMS/TPM)
  - Surcoût opérationnel pour un périmètre limité (6 nœuds + clients)
  - Point de défaillance potentiel : si Vault est indisponible, pas d'émission de nouveaux certificats (mais les existants restent valides)
  - Compétences Vault requises dans l'équipe
- **Risques** : Complexité disproportionnée pour le périmètre initial. Vault lui-même devient une infrastructure critique à sécuriser et à maintenir.

#### Option C — EJBCA (Enterprise Java Beans Certificate Authority)

- **Description** : Déploiement d'EJBCA Community (open source) comme CA complète avec interface web d'administration, profils de certificats, CRL/OCSP, audit.
- **Avantages** :
  - CA complète avec interface d'administration web
  - Profils de certificats configurables (serveur, client, code signing)
  - CRL et OCSP natifs
  - Conformité aux standards PKI (RFC 5280, ETSI)
  - Open source (Community Edition)
- **Inconvénients** :
  - **Infrastructure lourde** : serveur d'application Java (WildFly), base de données (MariaDB/PostgreSQL), interface web
  - Complexité d'installation et de maintenance disproportionnée pour le périmètre
  - Nécessite un serveur dédié avec des ressources significatives
  - Courbe d'apprentissage élevée
  - Surdimensionné pour 6 nœuds Cassandra + quelques clients
  - Maintenance des mises à jour EJBCA en air-gapped
- **Risques** : Surdimensionnement majeur. L'infrastructure PKI devient plus complexe que l'infrastructure cible.

### 5.2 Matrice de décision

| Critère | Poids | PKI manuelle | Vault offline | EJBCA |
|---|:---:|:---:|:---:|:---:|
| Simplicité / adaptation au périmètre | 5 | 5 (25) | 3 (15) | 1 (5) |
| Automatisation du cycle de vie | 4 | 2 (8) | 5 (20) | 4 (16) |
| Coût d'infrastructure | 4 | 5 (20) | 3 (12) | 1 (4) |
| Audit / traçabilité | 3 | 2 (6) | 5 (15) | 5 (15) |
| Compatibilité air-gapped | 5 | 5 (25) | 4 (20) | 3 (15) |
| Extensibilité future | 2 | 2 (4) | 5 (10) | 5 (10) |
| **Score total** | | **88** | **92** | **65** |

### 5.3 Recommandation

**Option A — PKI interne manuelle** est recommandée pour le déploiement initial, avec les conditions suivantes :

Les scores sont proches entre l'Option A et l'Option B. Le choix dépend du contexte client :

- **Si le périmètre reste limité à Cassandra (6 nœuds + quelques clients)** : Option A. La PKI manuelle avec des scripts Ansible est suffisante et proportionnée.
- **Si le client a ou prévoit d'autres infrastructures nécessitant une PKI (Kafka, Elasticsearch, microservices…)** : Option B (Vault) devient pertinente car l'investissement est amorti sur un périmètre plus large.

**Configuration recommandée (Option A)** :
- CA racine (clé RSA 4096 bits ou EC P-384, validité 10 ans), stockée hors-ligne
- CA intermédiaire (clé RSA 4096 bits ou EC P-384, validité 5 ans), utilisée pour l'émission
- Certificats serveur/client (clé RSA 2048 bits minimum ou EC P-256, validité 1 an)
- Scripts Ansible pour la génération et le déploiement des keystores/truststores
- Registre des certificats émis (fichier CSV ou tableur) avec dates d'expiration
- Alertes de renouvellement 30 jours avant expiration (cron + notification)

> **[SEC-ALERTE-04] Renouvellement des certificats**
> Les certificats TLS expirent silencieusement. Un processus de monitoring des dates d'expiration et de renouvellement anticipé est obligatoire. Cassandra 5.0 supporte le hot-reload (`nodetool reloadssl`), ce qui permet le renouvellement sans interruption.

---

## 6. Audit et monitoring sécurité

### 6.1 Options

#### Option A — Audit logging natif Cassandra + auditd RHEL + collecte centralisée (sans SIEM)

- **Description** : Activation de l'audit logging Cassandra (`audit_logging_options` dans `cassandra.yaml`) pour tracer les opérations CQL. Combiné avec `auditd` RHEL pour les événements OS. Les logs sont collectés et centralisés via `rsyslog` vers un serveur de logs interne.
- **Avantages** :
  - Zéro infrastructure supplémentaire (outils natifs OS et Cassandra)
  - Audit logging Cassandra : traçabilité des `LOGIN`, `QUERY`, `DCL` (GRANT/REVOKE), `DDL` (CREATE/ALTER/DROP)
  - `auditd` RHEL : traçabilité des accès fichiers, commandes privilégiées, connexions SSH
  - Centralisation via `rsyslog` pour archivage et consultation
  - Suffisant pour la conformité de base IEC 62443 et RGPD
- **Inconvénients** :
  - Pas de corrélation automatique entre les événements
  - Pas d'alerting en temps réel (analyse manuelle des logs)
  - Recherche dans les logs via `grep`/`awk` — pas d'interface de requête avancée
  - Volume de logs potentiellement très élevé (audit Cassandra verbeux en `ALL`)
  - Pas de dashboards ni de visualisation

#### Option B — Audit Cassandra + ELK Stack offline (Elasticsearch + Logstash + Kibana)

- **Description** : Collecte des logs d'audit Cassandra et `auditd` via Filebeat, ingestion dans Elasticsearch via Logstash, visualisation et alerting via Kibana. Déployé en air-gapped.
- **Avantages** :
  - Recherche et corrélation avancées des événements de sécurité
  - Dashboards de sécurité personnalisables (tentatives de login échouées, requêtes DDL, accès hors heures)
  - Alerting configurable (Kibana Alerting ou ElastAlert)
  - Rétention et archivage structurés
  - Interface web pour les équipes sécurité
- **Inconvénients** :
  - **Infrastructure significative** : cluster Elasticsearch (3 nœuds minimum pour la HA), Logstash, Kibana
  - Complexité de déploiement et de maintenance en air-gapped
  - Consommation de ressources importante (mémoire, stockage)
  - Compétences ELK requises dans l'équipe
  - Elasticsearch lui-même nécessite un durcissement sécurité
  - Coût en licences si utilisation de fonctionnalités Elastic Security (alternative : OpenSearch)
- **Risques** : L'infrastructure de monitoring peut devenir plus complexe que l'infrastructure surveillée.

#### Option C — Audit Cassandra + SIEM existant (intégration via syslog/Filebeat)

- **Description** : Si le client dispose déjà d'un SIEM (Splunk, QRadar, Wazuh, etc.), intégration des logs Cassandra et auditd via les agents de collecte existants (syslog, Filebeat, agents SIEM natifs).
- **Avantages** :
  - Corrélation avec les événements de sécurité de l'ensemble du SI
  - Alerting et règles de détection centralisées
  - Pas d'infrastructure supplémentaire à déployer (utilisation du SIEM existant)
  - Conforme aux exigences SOC et NIS2
  - Dashboards et reporting de sécurité existants
- **Inconvénients** :
  - Dépend de l'existence d'un SIEM chez le client
  - Nécessite la création de parsers/connectors spécifiques au format d'audit Cassandra
  - Charge supplémentaire sur le SIEM existant (volume de logs Cassandra)
  - Connectivité réseau requise entre les nœuds Cassandra et le SIEM (règles firewall)

### 6.2 Matrice de décision

| Critère | Poids | Natif (rsyslog) | ELK offline | SIEM existant |
|---|:---:|:---:|:---:|:---:|
| Conformité IEC 62443 / NIS2 | 5 | 3 (15) | 4 (20) | 5 (25) |
| Simplicité de déploiement | 4 | 5 (20) | 2 (8) | 4 (16) |
| Capacité de détection / alerting | 4 | 1 (4) | 4 (16) | 5 (20) |
| Coût d'infrastructure | 3 | 5 (15) | 2 (6) | 5 (15) |
| Corrélation inter-systèmes | 3 | 1 (3) | 3 (9) | 5 (15) |
| Autonomie air-gapped | 4 | 5 (20) | 4 (16) | 3 (12) |
| **Score total** | | **77** | **75** | **103** |

### 6.3 Recommandation

**Recommandation conditionnelle** :

- **Si le client dispose d'un SIEM** : Option C — intégration au SIEM existant. C'est la solution la plus efficace pour la conformité NIS2 et la détection d'incidents.
- **Si aucun SIEM n'est en place** : Option A — audit natif Cassandra + auditd + rsyslog. Solution proportionnée au périmètre, avec la possibilité d'évoluer vers un SIEM ultérieurement.

L'Option B (ELK offline) est **déconseillée** pour ce périmètre spécifique : le ratio coût/bénéfice est défavorable pour un cluster de 6 nœuds. Elle devient pertinente si le client a un besoin transverse de plateforme de logs.

**Configuration audit Cassandra recommandée** :
```yaml
audit_logging_options:
  enabled: true
  logger:
    - class_name: FileAuditLogger
  included_categories: AUTH, DCL, DDL, DML, QUERY
  excluded_categories:
  included_keyspaces:
  excluded_keyspaces: system, system_schema, system_distributed, system_virtual_schema
```

**Événements critiques à surveiller** :
- Tentatives de login échouées (brute force)
- Opérations DDL (CREATE, ALTER, DROP) — changements de schéma
- Opérations DCL (GRANT, REVOKE) — changements de permissions
- Connexions depuis des IP non attendues
- Accès hors horaires de travail

> **[SEC-ALERTE-05] Volume des logs d'audit**
> L'audit Cassandra en catégorie `ALL` ou `QUERY` sur un cluster IoT à haute volumétrie peut générer un volume de logs considérable. Prévoir un dimensionnement adapté et une politique de rétention/rotation des logs d'audit.

---

## 7. Synthèse des recommandations de sécurité

| Choix sécurité | Recommandation | Niveau de confiance | Justification clé |
|---|---|:---:|---|
| **Authentification** | PasswordAuthenticator (natif) | Élevé | Autonomie air-gapped, comptes applicatifs M2M, zéro dépendance |
| **Chiffrement en transit** | mTLS complet (inter-nœud + client-nœud) | Élevé | Conformité IEC 62443 SL3, NIS2, defense in depth |
| **Chiffrement au repos** | LUKS sur volumes de données | Élevé | Mature, transparent, couverture complète, compatible FIPS |
| **Durcissement OS** | CIS Benchmark Level 1 + compléments IEC 62443 | Élevé | Équilibre sécurité/opérabilité, profil natif RHEL 9 |
| **Gestion certificats** | PKI interne manuelle (OpenSSL + Ansible) | Moyen | Proportionné au périmètre ; réévaluer si périmètre PKI s'élargit |
| **Audit / monitoring** | Conditionnel : SIEM existant ou audit natif | Moyen | Dépend de l'infrastructure de sécurité existante du client |

## 8. Alertes consolidées

> **[SEC-ALERTE-01] Chiffrement dès le jour 1**
> Le chiffrement TLS inter-nœud et client-nœud DOIT être configuré avant le premier démarrage du cluster en production. L'activation post-déploiement nécessite un rolling restart et un risque d'interruption.

> **[SEC-ALERTE-02] Escrow des clés LUKS**
> La perte des clés LUKS entraîne une perte irréversible des données. Un processus d'escrow sécurisé (stockage hors-ligne des clés de récupération) est un prérequis absolu.

> **[SEC-ALERTE-03] Test du profil de durcissement**
> Le profil de durcissement DOIT être testé en pré-production avec Cassandra en charge avant application en production. Un durcissement mal calibré peut provoquer des dysfonctionnements silencieux.

> **[SEC-ALERTE-04] Renouvellement des certificats**
> Les certificats TLS expirent silencieusement. Un processus de monitoring des dates d'expiration et de renouvellement anticipé est obligatoire. Cassandra 5.0 supporte le hot-reload (`nodetool reloadssl`).

> **[SEC-ALERTE-05] Volume des logs d'audit**
> L'audit Cassandra en catégorie `ALL` ou `QUERY` sur un cluster IoT à haute volumétrie peut générer un volume de logs considérable. Prévoir un dimensionnement adapté et une politique de rétention/rotation.

> **[SEC-ALERTE-06] Compte cassandra par défaut**
> Le compte `cassandra/cassandra` par défaut DOIT être désactivé après création d'un superutilisateur dédié. Ce compte est le premier vecteur d'attaque testé par les scanners de vulnérabilité.

> **[SEC-ALERTE-07] JMX — surface d'attaque critique**
> JMX (port 7199) donne un accès administratif complet au cluster. Restreindre à `LOCAL_JMX=yes` ou, si accès distant requis, activer l'authentification JMX + SSL. Ne jamais exposer JMX sans authentification.
