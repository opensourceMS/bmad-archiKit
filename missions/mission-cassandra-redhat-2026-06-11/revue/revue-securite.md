---
title: "Revue sécurité — Installation Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-security-reviewer"
created: 2026-06-11
updated: 2026-06-11
status: review
domain_verdict: "NON CONFORME"
blockers: 9
confidence: "moyen"
---

# Revue sécurité — Installation Apache Cassandra 5.0 sur RHEL 9

## 1. Résumé exécutif

La revue sécurité indépendante de l'architecture proposée pour le déploiement d'Apache Cassandra 5.0 sur RHEL 9 (5+ nœuds, on-premise) révèle une **conception technique de qualité** mais des **lacunes organisationnelles et réglementaires bloquantes** qui empêchent la conformité RGPD, PCI-DSS v4.0 et ISO 27001:2022.

**Points forts :**
- Modèle de menaces explicite avec 8 menaces documentées et surfaces d'attaque identifiées
- Défense en profondeur à 7 couches (réseau → transport → authentification → autorisation → repos → OS → audit)
- Exploitation pertinente des nouvelles fonctionnalités Cassandra 5.0 (CIDRAuthorizer, DDM, MutualTlsAuthenticator, ACCP)
- Chiffrement complet en transit (TLS all) et au repos (LUKS + NBDE)
- ADR sécurité structurés avec hypothèses, contraintes et réversibilité documentées

**Bloqueurs identifiés — 9 findings :**
- Classification des données absente → contrôles non calibrables (SEC-F-001)
- RSSI non identifié → aucune validation formelle possible (SEC-F-002)
- Absence de MFA natif → non-conformité PCI-DSS Req. 8.3.1 (SEC-F-003)
- Droit à l'effacement RGPD non garanti → non-conformité Art. 17 (SEC-F-004)
- Secrets en clair dans cassandra.yaml → risque PCI-DSS Req. 3.5 (SEC-F-005)
- PSSI non fournie → conformité non démontrable en audit (SEC-F-006)
- SELinux Permissive au déploiement → confinement absent J0 (SEC-F-007)
- SIEM non confirmé → archivage audit PCI-DSS Req. 10.5 incomplet (SEC-F-008)
- Tests d'intrusion et scans non planifiés → PCI-DSS Req. 11 non couvert (SEC-F-009)

**Verdict domaine : NON CONFORME** — 9 findings dont 4 critiques/majeurs avec des risques Élevés/Critiques au statut `ouvert` empêchent la conformité. L'architecture technique est saine mais les préconditions organisationnelles et réglementaires ne sont pas réunies.

---

## 2. Périmètre de revue

### Inclus

| Document | Fichier | Examiné |
|----------|---------|---------|
| Cadrage mission | `mission.md` | Intégralement |
| Architecture sécurité | `analyses/architecture-securite.md` (998 lignes) | Intégralement |
| Analyse des risques | `risques/analyse-risques.md` (641 lignes) | Intégralement |
| ADR-006 Authentification | `adr/adr-006-authentification.md` | Intégralement |
| ADR-007 Chiffrement inter-nœuds | `adr/adr-007-chiffrement-internoeuds.md` | Intégralement |
| ADR-008 Chiffrement client | `adr/adr-008-chiffrement-client.md` | Intégralement |
| ADR-009 Autorisation RBAC | `adr/adr-009-autorisation-rbac.md` | Intégralement |
| ADR-010 Durcissement RHEL 9 | `adr/adr-010-durcissement-rhel9.md` | Intégralement |
| ADR-011 Chiffrement au repos | `adr/adr-011-chiffrement-repos.md` | Intégralement |
| ADR-012 Gestion des secrets | `adr/adr-012-gestion-secrets.md` | Intégralement |
| Diagramme sécurité | `diagrammes/diag-004-securite.md` | Intégralement |

### Exclus

| Élément | Justification |
|---------|---------------|
| Homologation réglementaire officielle | Hors périmètre reviewer (audit PCI QSA, certification ISO 27001) |
| Tests d'intrusion et scans de vulnérabilités | Phase ultérieure — constat d'absence formulé (SEC-F-009) |
| Sécurité applicative des applications clientes | Hors périmètre cluster Cassandra |
| Verdict final consolidé | Réservé à `samourai-reviewer` |

---

## 3. Faits, hypothèses et informations manquantes

### Faits

| ID | Fait | Source | Vérification |
|----|------|--------|--------------|
| F-SEC-001 | Cassandra 5.0 par défaut utilise AllowAllAuthenticator — aucune authentification | architecture-securite.md §2.1 | Vérifiée — doc officielle Cassandra 5.0 |
| F-SEC-002 | PasswordAuthenticator utilise bcrypt pour le hachage des mots de passe | architecture-securite.md §2.2 | Vérifiée |
| F-SEC-003 | MutualTlsAuthenticator est une nouveauté Cassandra 5.0 avec SpiffeCertificateValidator | architecture-securite.md §2.4 | Vérifiée |
| F-SEC-004 | internode_encryption=dc n'offre aucun chiffrement en cluster mono-DC (H-007) | architecture-securite.md §3.3 | Vérifiée — cohérent avec H-007 |
| F-SEC-005 | ACCP (Amazon Corretto Crypto Provider) est le défaut de Cassandra 5.0 | architecture-securite.md §3.1 | Vérifiée |
| F-SEC-006 | Hot reloading des certificats SSL supporté (poll 10 min ou nodetool reloadssl) | architecture-securite.md §3.2 | Vérifiée |
| F-SEC-007 | CassandraCIDRAuthorizer est une nouveauté Cassandra 5.0 | architecture-securite.md §5.3 | Vérifiée |
| F-SEC-008 | DDM ne protège pas les fichiers SSTable — accès direct = lecture en clair | architecture-securite.md §7.1 | Vérifiée — doc officielle DDM |
| F-SEC-009 | Audit logging ne réplique pas les logs entre nœuds — stockage local coordinateur uniquement | architecture-securite.md §9.2 | Vérifiée |
| F-SEC-010 | Cassandra 5.0 Apache ne fournit pas de TDE native (DSE uniquement) | architecture-securite.md §7.1, ADR-011 | Vérifiée |
| F-SEC-011 | RGPD, PCI-DSS v4.0 et ISO 27001:2022 sont confirmés obligatoires | mission.md C-005, C-006, C-007 | Vérifiée — confirmé Q-012 |
| F-SEC-012 | Classification des données stockées dans Cassandra est INCONNU | architecture-securite.md §1.3, Q-018 | Vérifiée — aucune classification fournie |
| F-SEC-013 | RSSI non identifié pour cette mission | analyse-risques.md R-002 | Vérifiée — aucune nomination communiquée |
| F-SEC-014 | Tous les ADR sécurité sont en `decision_status: proposé` | ADR-006 à ADR-012 frontmatter | Vérifiée |
| F-SEC-015 | Les 12 risques Élevés/Critiques ont un statut `ouvert` ou `en cours` (aucun `couvert`) | analyse-risques.md §9 Avis G3 | Vérifiée |
| F-SEC-016 | L'architecture sécurité repose sur l'hypothèse H-SEC-001 (données sensibles possibles) | architecture-securite.md §1.3 | Vérifiée — hypothèse non confirmée |

### Hypothèses

| ID | Hypothèse | Impact | Vérification attendue |
|----|-----------|--------|-----------------------|
| H-SEC-001 | Le cluster peut héberger des données personnelles et/ou de carte de paiement | Si fausse : contrôles disproportionnés | Classification des données (Q-018) par RSSI + DPO |
| H-SEC-002 | Les processeurs supportent AES-NI | Si fausse : surcharge TLS et LUKS x5-x10 | Spécifications CPU des serveurs |
| H-SEC-003 | VLAN dédié pour le cluster Cassandra | Si fausse : surface d'attaque élargie, PCI-DSS Req. 1 compromis | Audit réseau (Q-015) |
| H-SEC-004 | Sécurité physique du datacenter adéquate | Si fausse : PCI-DSS Req. 9 compromis | Attestation sécurité physique |
| H-REV-001 | Les contrôles compensatoires PCI-DSS pour l'absence de MFA seront acceptés par un QSA | Si fausse : non-conformité PCI-DSS Req. 8.3.1 formelle | Avis du QSA avant déploiement |

### Informations manquantes

| ID | Question | Impact | Bloquante | Responsable | Échéance |
|----|----------|--------|-----------|-------------|----------|
| Q-018 | Classification des données par keyspace/table (personnelles, carte, confidentielles) | Impossible de calibrer DDM, audit, purge, chiffrement | **Oui** | RSSI + DPO | Avant G2 |
| Q-010 | Utilisateurs/équipes cibles du cluster | Impossible de définir les rôles RBAC et les permissions CIDR | **Oui** | Demandeur | Avant G2 |
| Q-SEC-001 | La PSSI (Politique de Sécurité du SI) de l'organisation est-elle documentée ? | Conformité PCI-DSS/ISO 27001 non démontrable en audit | **Oui** | RSSI + Demandeur | Avant G2 |
| Q-SEC-002 | Un SIEM est-il déployé dans l'infrastructure ? Lequel ? | Architecture d'archivage des logs d'audit Cassandra | Non | Exploitation | Avant LLD |
| Q-SEC-003 | Une PKI/CA interne existe-t-elle ? | Stratégie de génération des certificats TLS et migration mTLS | Non | Infrastructure | Avant LLD |
| Q-SEC-004 | Un gestionnaire de secrets (Vault, CyberArk) est-il déployé ? | Calendrier de migration gestion des secrets | Non | Infrastructure | Avant LLD |
| Q-SEC-005 | Sécurité physique du datacenter : contrôle d'accès, vidéosurveillance ? | PCI-DSS Req. 9 | Non | Responsable datacenter | Avant audit PCI |
| Q-SEC-006 | Un DPO (Délégué à la Protection des Données) est-il désigné ? | Validation de la procédure de purge RGPD et acceptation des délais | **Oui** | Demandeur | Avant G2 |
| Q-INF-006 | RTO/RPO attendus ? | Validation de la stratégie de sauvegarde/restauration | **Oui** | Métier | Avant LLD |

---

## 4. Findings

### Findings critiques et majeurs

| ID | Sévérité | Critère | Source | Constat | Impact | Correction / preuve attendue |
|----|----------|---------|--------|---------|--------|------------------------------|
| SEC-F-001 | **Critique** | Classification des données (ISO 27001 A.5.12, RGPD Art. 5, PCI-DSS Req. 3) | architecture-securite.md §1.3, Q-018 | La classification des données (personnelles, carte de paiement, confidentielles) est INCONNU. L'ensemble des contrôles de sécurité est fondé sur une hypothèse de classification haute (H-SEC-001) non confirmée. Sans classification, le DDM, les politiques de purge RGPD, les niveaux de chiffrement et les règles RBAC ne sont pas calibrables. | NON-CONFORMITÉ ISO 27001 A.5.12-5.13, RGPD Art. 5 (minimisation), PCI-DSS Req. 3 (identification des données de carte). Les contrôles peuvent être inadéquats (trop faibles ou disproportionnés). | Atelier de classification avec RSSI + DPO + Responsable métier. Document de classification par keyspace/table. Bloquant G2. |
| SEC-F-002 | **Critique** | Gouvernance sécurité (PCI-DSS Req. 12, ISO 27001 §5.3) | analyse-risques.md R-002 | Aucun RSSI n'est identifié. Les politiques de sécurité, la classification des données, les acceptations de risque et les validations de contrôles compensatoires ne peuvent être formellement approuvées. PCI-DSS Req. 12.1 exige un programme de sécurité avec un responsable désigné. ISO 27001 §5.3 exige l'attribution de rôles et responsabilités pour le SMSI. | BLOCAGE complet de la chaîne de validation sécurité : aucune décision de sécurité n'est validable, aucune acceptation de risque n'est recevable, aucun contrôle compensatoire PCI-DSS ne peut être approuvé. | Nomination du RSSI (ou responsable sécurité délégué) avec périmètre de responsabilité sur cette mission. Bloquant G2. |
| SEC-F-003 | **Majeure** | MFA — PCI-DSS Req. 8.3.1 | architecture-securite.md §2, ADR-006, R-011 | PCI-DSS v4.0 Req. 8.3.1 exige le MFA pour tous les accès administratifs aux composants du système. Le PasswordAuthenticator retenu (ADR-006) ne fournit pas de MFA. Les contrôles compensatoires proposés (segmentation, audit, monitoring) ne sont pas formellement documentés et n'ont pas été soumis à un QSA. La migration vers mTLS est planifiée à H+6 mois mais n'est qu'une recommandation sans engagement formel. Le statut du risque R-011 est `en cours` — aucune preuve de couverture n'est disponible. | Non-conformité PCI-DSS Req. 8.3.1 au déploiement initial. L'absence de MFA est un point d'échec courant en audit PCI-DSS. Les contrôles compensatoires doivent être formellement documentés et validés par un QSA. | 1. Documenter formellement les contrôles compensatoires PCI-DSS. 2. Soumettre au QSA avant déploiement. 3. Formaliser le plan de migration mTLS avec échéance contractuelle. |
| SEC-F-004 | **Majeure** | Droit à l'effacement RGPD — Art. 17 | architecture-securite.md PO-SEC-001, R-007 | Cassandra ne supporte pas la purge physique immédiate des données (F-SEC-008 : DDM ne protège pas les SSTables, tombstones + gc_grace_seconds = délai incompressible de 10 jours). La procédure de purge (DELETE + flush + compact + vérification) n'est pas définie. Le DPO n'est ni identifié ni consulté sur l'acceptabilité du délai. Le risque R-007 est `ouvert` (Élevé). De plus, le risque R-009 (résurrection de données) peut annuler une purge si un nœud est down > gc_grace_seconds. | Non-conformité RGPD Art. 17 potentielle : les données d'une personne exerçant son droit à l'oubli restent physiquement présentes pendant au minimum 10 jours, avec un risque de résurrection. Les sanctions RGPD vont jusqu'à 4% du CA mondial. | 1. Définir la procédure de purge RGPD. 2. Identifier le DPO. 3. Obtenir l'acceptation formelle du délai de purge par le DPO. 4. Documenter la procédure anti-résurrection (repair < gc_grace). Bloquant G2. |

### Findings majeurs (suite)

| ID | Sévérité | Critère | Source | Constat | Impact | Correction / preuve attendue |
|----|----------|---------|--------|---------|--------|------------------------------|
| SEC-F-005 | **Majeure** | Gestion des secrets — PCI-DSS Req. 3.5 | architecture-securite.md §8.2, ADR-012 | Le choix initial (ADR-012 Option A) stocke les mots de passe des keystores TLS **en clair** dans `cassandra.yaml`. Les mesures compensatoires (permissions 600, SELinux, auditd) atténuent le risque mais ne l'éliminent pas : un administrateur avec accès shell peut lire les secrets. PCI-DSS Req. 3.5.1 exige que les clés cryptographiques soient protégées contre la divulgation et le mauvais usage. La migration vers Vault est planifiée à H+3-6 mois mais reste une recommandation sans engagement. | Conformité PCI-DSS Req. 3.5 partielle au déploiement. Un auditeur PCI peut considérer les secrets en clair dans les fichiers de configuration comme une non-conformité. | 1. Documenter les contrôles compensatoires (permissions, SELinux, auditd). 2. Formaliser le plan de migration Vault avec échéance contractuelle. 3. Envisager le chiffrement des valeurs sensibles dans cassandra.yaml (JSSE keystore password obfuscation) comme mesure intermédiaire. |
| SEC-F-006 | **Majeure** | PSSI — PCI-DSS Req. 12, ISO 27001 §5.2 | analyse-risques.md R-012 | La Politique de Sécurité du SI (PSSI) de l'organisation n'est pas communiquée. Les contrôles techniques proposés (TLS, RBAC, LUKS, CIS, audit) sont alignés sur les bonnes pratiques mais ne sont pas mappés aux exigences internes de l'organisation. ISO 27001 §5.2 exige une politique de sécurité documentée. PCI-DSS Req. 12.1 exige un programme de sécurité formalisé. Le risque R-012 est `ouvert` (Élevé). | Conformité non démontrable en audit : un auditeur PCI-DSS ou ISO 27001 évalue la conformité par rapport aux politiques internes, pas uniquement par rapport aux contrôles techniques. | Obtenir la PSSI et produire une matrice de correspondance contrôles proposés ↔ exigences internes. Bloquant G2. |

### Findings mineurs

| ID | Sévérité | Critère | Source | Constat | Impact | Correction / preuve attendue |
|----|----------|---------|--------|---------|--------|------------------------------|
| SEC-F-007 | **Mineure** | SELinux Permissive au déploiement — CIS Benchmark L2 | ADR-010, R-014 | L'approche incrémentale prévoit SELinux Permissive de J0 à J+60. Pendant cette période, le processus Cassandra n'est pas confiné par SELinux. Le profil custom Cassandra est en développement (R-014, statut `en cours`). L'approche est pragmatique et justifiée mais le confinement OS est absent pendant 2 mois. | Risque de compromission OS non confiné pendant 60 jours. CIS Benchmark L2 partiellement satisfait. | Accélérer le développement du profil SELinux si possible. Documenter les contrôles compensatoires pendant la phase Permissive (firewalld, auditd, permissions). Prévoir un jalonnement ferme pour le passage en Enforcing. |
| SEC-F-008 | **Mineure** | Archivage centralisé des logs — PCI-DSS Req. 10.5 | architecture-securite.md §9.2, R-015 | L'`archive_command` pour l'archivage centralisé des logs d'audit Cassandra est recommandé mais non déployé (R-015, statut `en cours`). Sans archivage, les logs sont vulnérables en cas de compromission d'un nœud. PCI-DSS Req. 10.5 exige la protection des logs contre la modification. L'absence de SIEM confirmé (Q-SEC-002) empêche de valider l'architecture complète de journalisation. | Perte de traçabilité si un nœud est compromis. Non-conformité partielle PCI-DSS Req. 10.5. | 1. Configurer archive_command avant mise en production. 2. Identifier le SIEM cible. 3. Valider la chaîne de collecte. 4. Documenter la politique de rétention (12 mois PCI-DSS). |
| SEC-F-009 | **Mineure** | Tests de sécurité — PCI-DSS Req. 11 | architecture-securite.md §10.2 | PCI-DSS Req. 11 exige des scans de vulnérabilités et des tests d'intrusion périodiques. Aucun plan de test de sécurité n'est défini. L'architecture sécurité mentionne "phase ultérieure" sans échéance ni responsable. | Non-conformité PCI-DSS Req. 11 au déploiement. Les vulnérabilités non découvertes restent exploitables. | Planifier un scan de vulnérabilités avant mise en production et des tests d'intrusion annuels. Définir le responsable et le budget. |

---

## 5. Revue par axe de sécurité

### 5.1 Authentification et gestion des identités

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Mécanisme d'authentification activé | **OK** | ADR-006 : PasswordAuthenticator, AllowAllAuthenticator désactivé |
| Compte par défaut désactivé | **OK** | architecture-securite.md §2.2 : désactivation cassandra/cassandra prévue |
| Hachage robuste des mots de passe | **OK** | F-SEC-002 : bcrypt avec facteur de coût configurable |
| Politique de complexité des mots de passe | **KO** | architecture-securite.md §2.2 : pas de politique native Cassandra, contrôle procédural non formalisé |
| Verrouillage après échecs d'authentification | **KO** | architecture-securite.md §2.2 : pas de verrouillage natif Cassandra |
| MFA pour accès administratifs | **KO** | SEC-F-003 : PCI-DSS Req. 8.3.1 non couvert, contrôles compensatoires non validés |
| Identifiant unique par utilisateur | **OK** | ADR-009 : RBAC avec rôles individuels |
| Plan de migration vers authentification forte | **INDÉTERMINÉ** | ADR-006 : migration mTLS mentionnée à H+6 mois, pas d'engagement formel |

**Verdict axe : NON CONFORME** — SEC-F-003 (MFA), politique de complexité et verrouillage absents nativement.

### 5.2 Chiffrement en transit (inter-nœuds et client)

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Chiffrement inter-nœuds activé | **OK** | ADR-007 : internode_encryption=all |
| Chiffrement client-nœud obligatoire | **OK** | ADR-008 : enabled=true, optional=false |
| Suite cryptographique conforme | **OK** | TLS 1.3 / AES-256-GCM recommandé, TLS 1.0/1.1 désactivés |
| TLS 1.2 minimum (PCI-DSS Req. 4) | **OK** | TLS 1.3 par défaut, TLS 1.2 avec forward secrecy accepté |
| Certificats gérés (rotation, expiration) | **OK** | F-SEC-006 : hot reloading supporté, monitoring expirations recommandé |
| ACCP/AES-NI pour les performances | **OK** | F-SEC-005 : ACCP défaut Cassandra 5.0, H-SEC-002 (AES-NI) |

**Verdict axe : CONFORME** — Chiffrement complet en transit avec suites cryptographiques conformes.

### 5.3 Chiffrement au repos

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Données chiffrées sur disque | **OK** | ADR-011 : LUKS AES-256-XTS |
| Gestion des clés de chiffrement | **OK** | NBDE (Clevis/Tang) pour le déverrouillage automatique |
| Sauvegarde des clés/headers | **OK** | ADR-011 : sauvegarde obligatoire des headers LUKS (coffre-fort) |
| Protection contre vol physique de disque | **OK** | LUKS rend les données illisibles hors contexte de démarrage |
| TDE Cassandra native | **N/A** | F-SEC-010 : pas de TDE dans Apache Cassandra 5.0 (DSE uniquement) — LUKS est la seule option viable |

**Verdict axe : CONFORME** — Chiffrement disque complet conforme PCI-DSS Req. 3.4.

### 5.4 Contrôle d'accès et RBAC

| Critère | Résultat | Preuve |
|---------|----------|--------|
| RBAC activé | **OK** | ADR-009 : CassandraAuthorizer |
| Principe du moindre privilège | **OK** | RBAC par keyspace/table/fonction + héritage de rôles |
| Filtrage réseau applicatif | **OK** | ADR-009 : CassandraCIDRAuthorizer (Cassandra 5.0) |
| Masquage des données sensibles | **INDÉTERMINÉ** | ADR-009 : DDM prévu mais impossible de configurer sans classification (Q-018, SEC-F-001) |
| Séparation des rôles (admin, appli, lecture) | **INDÉTERMINÉ** | ADR-009 : principe documenté mais utilisateurs cibles inconnus (Q-010) |
| Réplication system_auth RF=3 | **OK** | F-SEC-012 : NetworkTopologyStrategy RF=3 minimum |

**Verdict axe : CONFORME SOUS CONDITIONS** — RBAC en place, mais DDM non configurable sans classification des données (SEC-F-001).

### 5.5 Durcissement OS (RHEL 9, SELinux, CIS)

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Norme de durcissement appliquée (PCI-DSS Req. 2.2) | **OK** | ADR-010 : CIS Benchmark RHEL 9 niveau 2 |
| firewalld deny-by-default | **OK** | architecture-securite.md §6.2 : ports Cassandra et SSH uniquement |
| SELinux Enforcing | **KO temporaire** | SEC-F-007 : Permissive de J0 à J+60, profil custom en développement (R-014) |
| SSH par clés uniquement | **OK** | architecture-securite.md §6.2 : AllowUsers restrictif, pas de root login |
| Services inutiles désactivés | **OK** | architecture-securite.md §6.3 : postfix, cups, avahi désactivés |
| Mises à jour de sécurité automatiques | **OK** | dnf-automatic avec patchs de sécurité |

**Verdict axe : CONFORME SOUS CONDITIONS** — Approche incrémentale justifiée mais SELinux Enforcing non garanti au déploiement.

### 5.6 Journalisation et audit

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Audit logging Cassandra activé | **OK** | architecture-securite.md §9.2 : BinAuditLogger avec block=true |
| Catégories d'audit complètes | **OK** | AUTH, DCL, DDL, DML, QUERY, ERROR |
| Contenu minimal PCI-DSS Req. 10.3 | **OK** | user, timestamp, source, type, operation, keyspace, scope |
| Archivage centralisé (PCI-DSS Req. 10.5) | **KO** | SEC-F-008 : archive_command recommandé mais non déployé, SIEM non confirmé |
| Rétention 12 mois (PCI-DSS Req. 10.7) | **INDÉTERMINÉ** | Politique de rétention définie (12 mois) mais infrastructure d'archivage non confirmée |
| auditd OS complémentaire | **OK** | architecture-securite.md §9.4 : fichiers critiques, SSH, sudo |
| Protection des logs contre modification | **KO** | PCI-DSS Req. 10.5 : pas de stockage WORM confirmé |

**Verdict axe : NON CONFORME** — Archivage centralisé et protection des logs non en place.

### 5.7 Gestion des secrets et certificats

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Secrets protégés contre la divulgation | **KO** | SEC-F-005 : mots de passe en clair dans cassandra.yaml |
| Rotation des secrets | **KO** | ADR-012 : rotation manuelle sur chaque nœud |
| Audit de l'accès aux secrets | **OK partiel** | auditd sur cassandra.yaml et keystores |
| Gestion des certificats TLS | **OK** | Hot reloading supporté, monitoring expirations prévu |
| Plan de migration vers gestionnaire centralisé | **OK** | ADR-012 : Vault à H+3-6 mois (recommandation) |

**Verdict axe : NON CONFORME** — Secrets en clair, PCI-DSS Req. 3.5 partiellement couvert.

### 5.8 Segmentation réseau

| Critère | Résultat | Preuve |
|---------|----------|--------|
| firewalld deny-by-default | **OK** | ADR-010 |
| VLAN dédié cluster | **INDÉTERMINÉ** | H-SEC-003 : hypothèse non vérifiée, infrastructure réseau non confirmée (Q-015) |
| Séparation zones (client, cluster, management) | **OK** | diag-004-securite.md : 3 zones (VLAN-DATA, VLAN-CLUSTER, VLAN-MGMT) |
| CIDRAuthorizer filtrage IP | **OK** | ADR-009 |

**Verdict axe : INDÉTERMINÉ** — Architecture logique correcte mais infrastructure physique non confirmée.

### 5.9 Conformité RGPD

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Art. 5 — Minimisation, intégrité, confidentialité | **INDÉTERMINÉ** | Classification des données absente (SEC-F-001) — impossible de vérifier la minimisation |
| Art. 17 — Droit à l'effacement | **KO** | SEC-F-004 : procédure de purge non définie, DPO non identifié, délai incompressible 10 jours |
| Art. 25 — Privacy by design | **OK partiel** | DDM prévu, moindre privilège, chiffrement — mais DDM non configurable sans Q-018 |
| Art. 30 — Registre des traitements | **INDÉTERMINÉ** | Document organisationnel hors périmètre technique — non évalué |
| Art. 32 — Mesures techniques | **OK** | Chiffrement transit + repos, authentification, RBAC, audit, durcissement OS |
| Art. 33-34 — Notification de violation | **KO partiel** | Audit logging en place mais archivage SIEM non confirmé pour la détection rapide |

**Verdict axe : NON CONFORME** — Droit à l'effacement non garanti (SEC-F-004), classification absente (SEC-F-001).

### 5.10 Conformité PCI-DSS v4.0

| Requirement | Résultat | Preuve |
|-------------|----------|--------|
| Req. 1 — Segmentation réseau | **INDÉTERMINÉ** | firewalld + CIDR OK, mais VLAN non confirmé (H-SEC-003) |
| Req. 2 — Durcissement | **OK** | CIS Benchmark RHEL 9 L2 (ADR-010) |
| Req. 3 — Protection données stockées | **OK** | LUKS + DDM (sous réserve Q-018 pour DDM) |
| Req. 4 — Chiffrement en transit | **OK** | TLS all inter-nœuds + TLS obligatoire client (ADR-007, ADR-008) |
| Req. 7 — Moindre privilège | **OK** | RBAC + CIDRAuthorizer (ADR-009) |
| Req. 8 — Identification/authentification | **KO** | SEC-F-003 : pas de MFA natif |
| Req. 9 — Sécurité physique | **INDÉTERMINÉ** | H-SEC-004 non vérifiée |
| Req. 10 — Journalisation | **KO partiel** | Audit logging OK, archivage/WORM KO (SEC-F-008) |
| Req. 11 — Tests de sécurité | **KO** | SEC-F-009 : aucun plan de scan/pentest |
| Req. 12 — Programme de sécurité | **KO** | SEC-F-002 : RSSI non identifié, SEC-F-006 : PSSI absente |

**Verdict axe : NON CONFORME** — 4 requirements KO (Req. 8, 10 partiel, 11, 12) et 2 indéterminés (Req. 1, 9).

### 5.11 Conformité ISO 27001:2022

| Contrôle | Résultat | Preuve |
|----------|----------|--------|
| §5.2 — Politique de sécurité | **KO** | SEC-F-006 : PSSI non fournie |
| §5.3 — Rôles et responsabilités | **KO** | SEC-F-002 : RSSI non identifié |
| A.5.12-5.13 — Classification et marquage | **KO** | SEC-F-001 : classification absente |
| A.5.15-5.18 — Contrôle d'accès | **OK** | RBAC + CIDR + authentification |
| A.8.9 — Gestion des configurations | **OK** | CIS Benchmark + durcissement automatisé |
| A.8.15-8.16 — Journalisation et surveillance | **OK partiel** | Audit logging OK, SIEM non confirmé |
| A.8.24 — Cryptographie | **OK** | TLS transit + LUKS repos + gestion clés |

**Verdict axe : NON CONFORME** — 3 contrôles KO (§5.2, §5.3, A.5.12-5.13).

---

## 6. Couverture des risques sécurité

| Risque | Criticité | Statut | Preuve | Avis reviewer |
|--------|-----------|--------|--------|---------------|
| R-001 — Classification données | Critique | ouvert | Aucune — Q-018 sans réponse | **BLOQUANT** — SEC-F-001 |
| R-002 — RSSI non identifié | Élevée | ouvert | Aucune — aucune nomination | **BLOQUANT** — SEC-F-002 |
| R-007 — Droit effacement RGPD | Élevée | ouvert | Aucune — procédure non définie, DPO non identifié | **BLOQUANT** — SEC-F-004 |
| R-009 — Résurrection données | Élevée | ouvert | Aucune — repair hebdomadaire recommandé mais non planifié | **BLOQUANT** — lié SEC-F-004 |
| R-011 — Absence MFA PCI-DSS | Élevée | en cours | Contrôles compensatoires proposés, non formalisés ni validés par QSA | **BLOQUANT** — SEC-F-003 |
| R-012 — Conformité PCI/ISO non validable | Élevée | ouvert | Aucune — PSSI non communiquée | **BLOQUANT** — SEC-F-006 |
| R-014 — Profil SELinux custom | Moyenne | en cours | Approche incrémentale documentée, profil en développement | OK SOUS CONDITIONS — jalonnement J+60 |
| R-015 — Logs audit non répliqués | Moyenne | en cours | archive_command recommandé | OK SOUS CONDITIONS — déploiement avant MEP |
| RS-006 — Dépendance Vault au démarrage | Moyenne | ouvert | N/A — concerne la phase future Vault | OK — risque futur, pas actuel |

**Risques Élevés/Critiques au statut `ouvert` ou `en cours` : 6 (R-001, R-002, R-007, R-009, R-011, R-012)**
→ Tous bloquants selon le contrat de gouvernance.

---

## 7. Cohérence inter-livrables

| Vérification | Résultat | Détail |
|-------------|----------|--------|
| ADR ↔ Architecture sécurité | **OK** | Les 7 ADR sécurité (006-012) correspondent aux 7 choix structurants (CS-1 à CS-7) de l'architecture sécurité |
| ADR ↔ Analyse des risques | **OK** | Les risques R-001, R-007, R-011, R-012, R-014 sont tracés dans les ADR correspondants |
| Diagramme ↔ Architecture sécurité | **OK** | Le diag-004 matérialise les 7 couches de défense et les zones de confiance documentées |
| ADR decision_status | **OK** | Tous les ADR sont en `proposé` — cohérent avec les risques Élevés/Critiques ouverts |
| Risques ↔ Conformité | **OK** | Le mapping de conformité (architecture-securite.md §10) est cohérent avec les constats de la revue |
| Contradiction détectée | **MINEURE** | architecture-securite.md §2 indique score sécurité PasswordAuthenticator 5/10, mais la recommandation le retient sans les contrôles compensatoires formalisés. L'ADR-006 mentionne les contrôles compensatoires mais sans document de formalisation PCI-DSS. |
| Contradiction détectée | **MINEURE** | architecture-securite.md protocole `verdict: conforme` pour G1/G3, mais l'analyse des risques rend `G3: non conforme`. L'architecte sécurité a considéré G1 (options présentées) et pas le statut de couverture des risques pour G3 — ce qui relève du risk-analyst. Incohérence de périmètre, pas de fond. |

---

## 8. Points forts de l'architecture sécurité

1. **Modèle de menaces explicite** : 8 menaces identifiées avec acteurs, surfaces et impacts (M-001 à M-008) — niveau de maturité supérieur à la moyenne des DAT.
2. **Défense en profondeur à 7 couches** : réseau → transport → authentification → autorisation → repos → OS → audit — architecture solide et cohérente.
3. **Exploitation des nouvelles fonctionnalités Cassandra 5.0** : CIDRAuthorizer, DDM, MutualTlsAuthenticator, ACCP — démonstration de maîtrise technique.
4. **Documentation factuelle** : 12 faits vérifiés de la documentation officielle Cassandra 5.0, scores des 7 axes justifiés, conformité mappée par référentiel.
5. **Approche incrémentale réaliste** : durcissement SELinux (3 phases), migration mTLS et Vault à moyen terme — pragmatisme assumé avec risques documentés.
6. **Chiffrement complet** : transit TLS 1.3 all + client obligatoire + repos LUKS NBDE — aucun flux ou stockage en clair.
7. **Diagramme de sécurité clair** : zones de confiance, couches de défense et mapping conformité en un seul document.

---

## 9. Critères d'acceptation

| Critère | Résultat | Preuve |
|---------|----------|--------|
| Menaces et actifs tracés | **OK** | 8 menaces, 6 surfaces, 4 hypothèses de classification |
| Contrôles reliés aux risques | **OK** | Chaque ADR référence les risques associés (RS-xxx, R-xxx) |
| Preuves définies pour chaque contrôle | **OK partiel** | Preuves attendues documentées (analyse-risques.md §2), mais aucune preuve disponible (tout est `ouvert` ou `en cours`) |
| Conformité non affirmée sans source | **OK** | Les non-conformités sont explicitement déclarées (PCI-DSS Req. 8 MFA, RGPD Art. 17) |
| Sécurité build et run couvertes | **OK partiel** | Run couvert (audit, monitoring, durcissement). Build partiellement (pas de DevSecOps/CI-CD Cassandra mais hors périmètre — installation on-premise) |
| Classification des données tracée | **KO** | SEC-F-001 : classification absente |
| RSSI identifié pour validation | **KO** | SEC-F-002 : RSSI non identifié |
| Procédure de purge RGPD définie | **KO** | SEC-F-004 : procédure non définie |
| MFA ou contrôles compensatoires formalisés | **KO** | SEC-F-003 : contrôles non formalisés |

---

## 10. Points ouverts et niveau de confiance

- **Points ouverts :**
  1. SEC-F-001 — Classification des données (BLOQUANT G2)
  2. SEC-F-002 — Nomination du RSSI (BLOQUANT G2)
  3. SEC-F-003 — Formalisation contrôles compensatoires MFA PCI-DSS (BLOQUANT audit PCI)
  4. SEC-F-004 — Procédure de purge RGPD + identification DPO (BLOQUANT G2)
  5. SEC-F-005 — Secrets en clair cassandra.yaml (échéance migration Vault)
  6. SEC-F-006 — Obtention PSSI (BLOQUANT G2)
  7. SEC-F-007 — Passage SELinux Enforcing (jalonnement J+60)
  8. SEC-F-008 — Archivage centralisé logs + SIEM (avant MEP)
  9. SEC-F-009 — Plan de tests de sécurité PCI-DSS Req. 11 (avant MEP)
  10. PO-SEC-003 — Choix PKI/CA pour certificats TLS
  11. Infrastructure réseau physique non confirmée (Q-015, H-SEC-003)
  12. Sécurité physique datacenter non confirmée (H-SEC-004)

- **Niveau de confiance : moyen**
- **Justification :** L'architecture technique de sécurité est de bonne qualité, bien documentée et cohérente. Les contrôles proposés sont adaptés aux menaces identifiées et exploitent correctement les capacités de Cassandra 5.0 et RHEL 9. Cependant, l'absence de préconditions organisationnelles (RSSI, classification, PSSI, DPO) empêche de valider la conformité réglementaire. La confiance est « moyen » car les contrôles techniques sont solides (confiance haute) mais les preuves organisationnelles sont totalement absentes (confiance basse).

---

## 11. Protocole de retour

```yaml
status: succès
deliverable: "missions/mission-cassandra-redhat-2026-06-11/revue/revue-securite.md"
summary: >
  Revue sécurité indépendante de l'architecture Cassandra 5.0 sur RHEL 9.
  Verdict domaine : NON CONFORME. L'architecture technique de sécurité est
  de bonne qualité (défense en profondeur 7 couches, chiffrement complet,
  exploitation des features Cassandra 5.0) mais 9 findings (dont 2 critiques
  et 4 majeurs) bloquent la conformité RGPD/PCI-DSS/ISO 27001. Les bloqueurs
  principaux sont organisationnels : classification données absente, RSSI
  non identifié, PSSI non fournie, DPO non désigné, MFA non couvert, procédure
  de purge RGPD non définie. 6 risques Élevés/Critiques au statut ouvert/en cours
  imposent le verdict REFUSE en G4 selon le contrat de gouvernance.
domain_verdict: NON CONFORME
validation:
  gates_checked: [G3, G4]
  verdict: non-conforme
  blockers:
    - "SEC-F-001 — Classification des données absente (Critique, R-001 ouvert)"
    - "SEC-F-002 — RSSI non identifié (Critique, R-002 ouvert)"
    - "SEC-F-003 — MFA PCI-DSS Req. 8.3.1 non couvert (Majeure, R-011 en cours)"
    - "SEC-F-004 — Droit effacement RGPD Art. 17 non garanti (Majeure, R-007 ouvert)"
    - "SEC-F-005 — Secrets en clair cassandra.yaml, PCI-DSS Req. 3.5 partiel (Majeure)"
    - "SEC-F-006 — PSSI absente, conformité non démontrable (Majeure, R-012 ouvert)"
facts:
  - "F-SEC-001 à F-SEC-016 — 16 faits vérifiés (doc officielle Cassandra 5.0, livrables mission)"
  - "Tous les ADR sécurité (006-012) en decision_status: proposé — cohérent"
  - "12 risques Élevés/Critiques au statut ouvert/en cours — G3 non conforme"
  - "Conformité RGPD/PCI-DSS/ISO 27001 confirmée obligatoire (C-005, C-006, C-007)"
assumptions:
  - "H-SEC-001 — Le cluster peut héberger des données sensibles (non confirmé)"
  - "H-SEC-002 — Processeurs supportent AES-NI"
  - "H-SEC-003 — VLAN dédié pour le cluster (non vérifié)"
  - "H-SEC-004 — Sécurité physique datacenter adéquate (non vérifiée)"
  - "H-REV-001 — Contrôles compensatoires MFA acceptés par QSA (non vérifié)"
recommendations:
  - "P1 URGENT — Identifier le RSSI et le DPO (SEC-F-001, SEC-F-002)"
  - "P1 URGENT — Réaliser la classification des données par keyspace (SEC-F-001)"
  - "P1 URGENT — Obtenir la PSSI de l'organisation (SEC-F-006)"
  - "P1 — Définir la procédure de purge RGPD et la valider avec le DPO (SEC-F-004)"
  - "P1 — Formaliser les contrôles compensatoires PCI-DSS MFA et soumettre au QSA (SEC-F-003)"
  - "P2 — Formaliser le plan de migration Vault avec échéance contractuelle (SEC-F-005)"
  - "P2 — Configurer archive_command et identifier le SIEM avant MEP (SEC-F-008)"
  - "P2 — Planifier scans de vulnérabilités et tests d'intrusion (SEC-F-009)"
  - "P3 — Accélérer le profil SELinux custom et jalonnement Enforcing (SEC-F-007)"
evidence:
  - "Documentation officielle Apache Cassandra 5.0 — Security, Audit Logging, DDM"
  - "Référentiels : RGPD (UE) 2016/679, PCI-DSS v4.0, ISO/IEC 27001:2022"
  - "12 faits sources vérifiés dans l'architecture sécurité"
  - "7 ADR sécurité en decision_status: proposé"
  - "Analyse des risques consolidée — 20 risques dont 12 Élevés/Critiques"
  - "Diagramme de sécurité — zones de confiance et couches de défense en profondeur"
missing_information:
  - id: Q-018
    question: "Classification des données par keyspace/table"
    impact: "Calibrage DDM, audit, purge, chiffrement"
    blocking: true
  - id: Q-010
    question: "Utilisateurs/équipes cibles du cluster"
    impact: "Définition rôles RBAC et permissions CIDR"
    blocking: true
  - id: Q-SEC-001
    question: "PSSI de l'organisation"
    impact: "Conformité PCI-DSS/ISO 27001 non démontrable"
    blocking: true
  - id: Q-SEC-006
    question: "DPO désigné pour validation procédure RGPD"
    impact: "Validation purge et délais RGPD Art. 17"
    blocking: true
  - id: Q-INF-006
    question: "RTO/RPO attendus"
    impact: "Validation stratégie sauvegarde/restauration"
    blocking: true
open_points:
  - "SEC-F-001 à SEC-F-009 — 9 findings non résolus"
  - "PO-SEC-001 à PO-SEC-005 — 5 points ouverts sécurité de l'architecture"
  - "Infrastructure réseau et sécurité physique non confirmées"
  - "Migration mTLS et Vault — échéances non contractuelles"
confidence: moyen
alerts:
  - "CRITIQUE — SEC-F-001 : Classification des données inconnue. Tous les contrôles de sécurité sont basés sur une hypothèse non confirmée (H-SEC-001)."
  - "CRITIQUE — SEC-F-002 : RSSI non identifié. La chaîne de validation sécurité est brisée."
  - "MAJEURE — SEC-F-003 : PCI-DSS Req. 8.3.1 MFA non couvert. Contrôles compensatoires non formalisés."
  - "MAJEURE — SEC-F-004 : RGPD Art. 17 non garanti. Cassandra impose un délai de purge de 10 jours minimum."
  - "G3 NON CONFORME — 6 risques Élevés/Critiques au statut ouvert/en cours (R-001, R-002, R-007, R-009, R-011, R-012) imposent le verdict REFUSE en G4."
  - "Les ADR sécurité NE DOIVENT PAS passer à decision_status: accepté tant que les bloqueurs ne sont pas résolus."
```
