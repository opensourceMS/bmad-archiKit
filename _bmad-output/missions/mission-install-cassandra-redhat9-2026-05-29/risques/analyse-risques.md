---
title: "Analyse des risques"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-risk-analyst"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Analyse des risques — Cassandra 5.0 sur RHEL 9 (air-gapped, IoT/SCADA)

## Conventions

- **Probabilite** : Faible (1), Moyenne (2), Elevee (3), Tres elevee (4)
- **Impact** : Mineur (1), Modere (2), Majeur (3), Critique (4)
- **Criticite** = Probabilite x Impact : Faible (1-3), Moyenne (4-6), Elevee (8-9), Critique (12-16)
- **Responsable** : role en charge de la mitigation

---

## 1. Risques techniques

### RT-01 — Panne d'un noeud Cassandra

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Modere (2) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA / Infrastructure |

**Description** : Panne materielle ou logicielle d'un des 6 noeuds du cluster. Avec RF=3 et LOCAL_QUORUM, le cluster tolere la perte d'un noeud par rack sans interruption de service.

**Mitigations** :
- Architecture 6 noeuds / 3 racks (2+2+2) : perte d'un noeud = 5 noeuds restants, quorum maintenu
- Monitoring Prometheus avec alertes sur `DownEndpoints` et `FailureDetector`
- Procedure de remplacement de noeud documentee et testee en preprod
- Spare materiel disponible sur site (delai air-gapped incompatible avec commande urgente)
- Ansible playbook de provisionnement d'un noeud de remplacement

**Risque residuel** : Faible. L'architecture 6 noeuds RF=3 est concue pour absorber cette defaillance.

---

### RT-02 — Panne de deux noeuds simultanee (meme rack)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Majeur (3) |
| **Criticite** | **Faible (3)** |
| **Responsable** | Equipe Infrastructure |

**Description** : Perte des 2 noeuds d'un meme rack (panne alimentation electrique, switch rack). Avec RF=3 et NetworkTopologyStrategy, les replicas sont distribues sur les 3 racks. La perte d'un rack entier (2 noeuds) maintient le quorum si les 4 noeuds restants detiennent au moins 2 replicas de chaque partition.

**Mitigations** :
- Alimentation electrique redundante par rack (double alimentation, onduleur)
- Switches reseau redondants par rack
- Verification de la distribution des tokens sur les 3 racks
- Test de panne de rack complet en preprod

**Risque residuel** : Faible. Architecture concue pour cette tolerance.

---

### RT-03 — Corruption de donnees (SSTables)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Majeur (3) |
| **Criticite** | **Faible (3)** |
| **Responsable** | Equipe DBA |

**Description** : Corruption de fichiers SSTable suite a une defaillance disque, un arret brutal du noeud ou un bug logiciel. Cassandra dispose de checksums CRC32 sur chaque SSTable pour la detection.

**Mitigations** :
- `nodetool verify` periodique (cron hebdomadaire) pour detection proactive
- RF=3 : les donnees corrompues sur un noeud sont recuperables depuis les replicas
- `nodetool repair` regulier (hebdomadaire) pour reconcilier les donnees entre replicas
- Backups Medusa quotidiens avec verification d'integrite (`medusa verify`)
- Volumes LUKS sur SSD avec detection d'erreurs ECC

**Risque residuel** : Faible. La replication RF=3 et les checksums natifs offrent une protection solide.

---

### RT-04 — Derive de synchronisation horaire (NTP)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Critique (4) |
| **Criticite** | **Elevee (8)** |
| **Responsable** | Equipe Infrastructure |

**Description** : Cassandra utilise les timestamps pour la resolution de conflits (last-write-wins). Un decalage horaire > 10 ms entre noeuds provoque des pertes de donnees silencieuses : des ecritures recentes peuvent etre ecrasees par des ecritures plus anciennes portant un timestamp superieur.

**Mitigations** :
- Serveur NTP interne dedie (chrony sur RHEL 9), synchronise sur horloge de reference
- Monitoring du skew NTP via node_exporter + alerte Prometheus si skew > 5 ms
- Configuration chrony avec `makestep` pour correction initiale et `maxdistance` pour rejet des sources instables
- Test de skew NTP avant mise en production du cluster

**Risque residuel** : Moyen. La dependance a un serveur NTP interne unique constitue un SPOF pour la synchronisation. Prevoir un serveur NTP secondaire.

---

### RT-05 — Degradation de performance progressive (compaction TWCS)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Modere (2) |
| **Criticite** | **Moyenne (4)** |
| **Responsable** | Equipe DBA |

**Description** : Mauvaise configuration de la fenetre TWCS (`compaction_window_size/unit`), melange de TTL dans une meme table, ou ecriture hors fenetre temporelle (backfill) provoquant une accumulation de SSTables non compactees et une degradation des performances de lecture.

**Mitigations** :
- TTL au niveau table uniquement (pas de TTL par insertion)
- Alignement fenetre TWCS avec le pattern d'insertion (cf. recommandations options-donnees)
- Monitoring `PendingCompactions` avec alerte si > 50
- Interdiction de backfill sur les tables TWCS de production (processus separe si necessaire)
- Monitoring de l'espace disque avec alerte a 50% d'utilisation par volume

**Risque residuel** : Faible, si les recommandations du modele de donnees sont respectees.

---

### RT-06 — Tombstones excessives degradant les lectures

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA / Equipe Applicative |

**Description** : L'utilisation de `DELETE` explicites sur les tables time-series genere des tombstones qui persistent pendant `gc_grace_seconds`. Un volume excessif de tombstones (> 1000 par lecture) provoque des timeouts et des erreurs `TombstoneOverwhelmingException`.

**Mitigations** :
- Interdiction des DELETE explicites sur les tables TWCS (utiliser le TTL exclusivement)
- Monitoring `TombstoneScannedHistogram` via Prometheus
- Configurer `gc_grace_seconds = 86400` (1 jour) avec reparations quotidiennes
- Revue de code applicatif pour valider l'absence de DELETE sur les tables time-series
- Alertes Cassandra sur `tombstone_warn_threshold` et `tombstone_failure_threshold`

**Risque residuel** : Faible, si la discipline applicative est maintenue.

---

### RT-07 — Saturation du disque commitlog

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Critique (4) |
| **Criticite** | **Moyenne (4)** |
| **Responsable** | Equipe DBA |

**Description** : Le disque dedie au commitlog se remplit si les memtables ne sont pas flushees a temps (memtable_flush_writers insuffisants, pression GC, compaction intensive). Un commitlog plein bloque toutes les ecritures.

**Mitigations** :
- Disque commitlog dedie et separe des donnees (200-400 Go NVMe)
- Monitoring de l'espace disque commitlog avec alerte a 70%
- Configuration `commitlog_total_space` avec plafond explicite
- Tuning `memtable_flush_writers` en fonction du nombre de disques de donnees

**Risque residuel** : Faible avec un disque dedie correctement dimensionne.

---

### RT-08 — Heap JVM oversizee provoquant des pauses GC longues

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA |

**Description** : Configurer la heap JVM au-dela de 16 Go provoque des pauses GC (Garbage Collection) longues (> 500 ms), percues comme des micro-coupures par les clients et pouvant declencher de faux positifs dans le failure detector gossip.

**Mitigations** :
- Heap JVM fixee entre 8 et 16 Go (Xmx = Xms), independamment de la RAM totale
- Monitoring des pauses GC via JMX Exporter (`GCPauseMillis`)
- Alerte si pause GC > 500 ms
- Utilisation de ZGC ou G1GC (defaut Cassandra 5.0) avec tuning adapte

**Risque residuel** : Faible si la heap reste dans la plage recommandee.

---

## 2. Risques securite

### RS-01 — Compromission d'un noeud Cassandra

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Critique (4) |
| **Criticite** | **Moyenne (4)** |
| **Responsable** | Equipe Securite (RSSI) |

**Description** : Prise de controle d'un noeud par un attaquant interne ou via une vulnerabilite non patchee. En environnement air-gapped, le vecteur d'attaque principal est un acteur interne malveillant ou une cle USB compromise.

**Mitigations** :
- Durcissement CIS Level 1 sur RHEL 9 avec exceptions Cassandra documentees
- SELinux en mode enforcing avec politique custom Cassandra
- mTLS complet (inter-noeud + client-noeud) : un noeud compromis sans certificat valide ne peut pas rejoindre le cluster
- JMX restreint a LOCAL_JMX=yes (pas d'acces distant sans authentification SSL)
- Audit logging Cassandra active (AUTH, DCL, DDL)
- auditd RHEL sur les fichiers de configuration et keystores
- Segmentation VLAN (inter-noeud, client, management)
- Principe du moindre privilege : utilisateur `cassandra` non-root, pas de shell interactif

**Risque residuel** : Faible. La defense en profondeur (mTLS + CIS + SELinux + VLAN) rend la compromission tres difficile.

---

### RS-02 — Expiration silencieuse des certificats TLS

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Critique (4) |
| **Criticite** | **Critique (12)** |
| **Responsable** | Equipe DBA / Equipe Securite |

**Description** : Les certificats TLS (inter-noeud et client-noeud) expirent sans notification. Resultat : echec des handshakes TLS, impossibilite de communication inter-noeud (cluster casse) ou rejet des connexions client. En PKI manuelle (recommandation retenue), le risque d'oubli de renouvellement est eleve.

**Mitigations** :
- Registre centralise des certificats avec dates d'expiration
- Script cron de verification des dates d'expiration (alerte 30 jours avant)
- Monitoring Prometheus de l'expiration des certificats (metriques custom ou blackbox_exporter TLS)
- Procedure de renouvellement documentee et testee en preprod
- Hot-reload Cassandra 5.0 : `nodetool reloadssl` (pas de redemarrage necessaire)
- Duree de validite des certificats serveur : 1 an (compromis securite/operabilite)
- Test de renouvellement en preprod au moins trimestriel

**Risque residuel** : Moyen. Malgre les alertes, le facteur humain reste present. Envisager HashiCorp Vault si le perimetre PKI s'elargit.

---

### RS-03 — Compte cassandra par defaut non desactive

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Critique (4) |
| **Criticite** | **Elevee (8)** |
| **Responsable** | Equipe DBA |

**Description** : Le compte `cassandra/cassandra` par defaut est le premier vecteur d'attaque teste par les scanners de vulnerabilite. S'il n'est pas desactive apres creation d'un superutilisateur dedie, il constitue une porte d'entree avec privileges maximaux.

**Mitigations** :
- Procedure d'installation incluant obligatoirement :
  1. Creation d'un superutilisateur dedie avec mot de passe fort
  2. Connexion avec le nouveau superutilisateur
  3. `ALTER ROLE cassandra WITH PASSWORD='<random>' AND LOGIN=false`
- Playbook Ansible automatisant cette sequence
- Verification post-deploiement (checklist)
- Audit periodique des roles : `SELECT role, login FROM system_auth.roles`

**Risque residuel** : Faible si la procedure est automatisee via Ansible.

---

### RS-04 — Fuite de donnees via JMX non securise

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA / Equipe Securite |

**Description** : JMX (port 7199) donne un acces administratif complet au cluster : lecture de metriques, declenchement de compactions, flush, drain, desactivation de noeuds. Un JMX expose sans authentification est une surface d'attaque critique.

**Mitigations** :
- `LOCAL_JMX=yes` dans `cassandra-env.sh` (acces local uniquement)
- Si acces distant requis : authentification JMX + SSL obligatoire
- Port 7199 restreint au VLAN management uniquement
- Firewalld : regle deny sur 7199 depuis tout VLAN sauf management
- Monitoring des connexions JMX via auditd

**Risque residuel** : Faible avec LOCAL_JMX=yes.

---

### RS-05 — Perte des cles LUKS (chiffrement au repos)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Critique (4) |
| **Criticite** | **Moyenne (4)** |
| **Responsable** | Equipe Securite / Infrastructure |

**Description** : La perte des cles LUKS rend les donnees definitivement inaccessibles. En air-gapped, la restauration depend entierement des processus d'escrow internes. Aucune recuperation possible sans la cle.

**Mitigations** :
- Processus d'escrow des cles LUKS : copie dans un coffre-fort physique (2 sites distincts)
- Documentation de la procedure de deverrouillage
- Test de restauration LUKS en preprod (trimestriel)
- Sauvegarde des headers LUKS (`cryptsetup luksHeaderBackup`)
- Si TPM 2.0 disponible : auto-unseal via TPM (cle non exportable, liee au materiel)

**Risque residuel** : Faible avec un escrow rigoureux.

---

### RS-06 — Credentials Cassandra stockes en clair dans les playbooks Ansible

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA / Infrastructure |

**Description** : Les playbooks Ansible manipulent des secrets (mots de passe superutilisateur, keystores TLS, cles LUKS). S'ils sont stockes en clair dans les fichiers de variables, tout acces au depot de code expose les credentials de production.

**Mitigations** :
- Utilisation obligatoire d'Ansible Vault pour toutes les variables sensibles
- Cle Ansible Vault stockee separement du depot de code
- Acces au depot Ansible restreint (controle d'acces, pas de depot public)
- Revue de code systematique sur les playbooks avant execution
- gitignore sur les fichiers de credentials non chiffres

**Risque residuel** : Faible avec Ansible Vault et des pratiques de revue.

---

### RS-07 — Vulnerabilites non patchees (delai air-gapped)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Majeur (3) |
| **Criticite** | **Elevee (9)** |
| **Responsable** | Equipe Securite / Infrastructure |

**Description** : En environnement air-gapped, les correctifs de securite (CVE Java, CVE Cassandra, CVE RHEL) ne peuvent pas etre deployes immediatement. Le delai entre la publication d'un correctif et son application en production peut atteindre plusieurs semaines (transfert via depot miroir, validation preprod).

**Mitigations** :
- Veille securite formalisee : abonnement CVE (CERT-FR, Red Hat Security Advisories, Apache Cassandra ML)
- Processus de transfert des patches via depot miroir avec circuit de validation defini (SLA : 72h pour CVE critiques, 2 semaines pour CVE moderees)
- Validation systematique en preprod avant application en production
- Durcissement CIS + mTLS + SELinux comme defense en profondeur pendant la fenetre d'exposition
- Calendrier de mise a jour mensuel du depot miroir

**Risque residuel** : Moyen. Le delai incompressible de transfert et validation est une contrainte structurelle de l'air-gap.

---

## 3. Risques operationnels

### RO-01 — Manque de competences Cassandra dans l'equipe

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Majeur (3) |
| **Criticite** | **Elevee (9)** |
| **Responsable** | DSI / Chef de projet |

**Description** : Cassandra est une base de donnees distribuee avec des paradigmes differents des SGBDR classiques (eventual consistency, modele de donnees query-first, compaction, repair, tokens). Une equipe non formee commettra des erreurs de conception (modele de donnees relationnnel sur Cassandra), de configuration (mauvaise compaction, heap trop grande) ou d'exploitation (repairs non executes, backups non testes).

**Mitigations** :
- Formation Cassandra obligatoire avant le deploiement (3-5 jours, incluant administration et modelisation)
- Transfert de competences formalise par l'integrateur lors du deploiement
- Documentation operationnelle complete (runbooks, procedures de maintenance, troubleshooting)
- Support integrateur disponible pendant 6-12 mois post-deploiement
- Environnement de developpement pour la pratique sans risque
- Designation de 2 referents Cassandra minimum dans l'equipe (pas de single point of knowledge)

**Risque residuel** : Moyen. La montee en competence prend du temps et les erreurs de debutant sont couteuses sur Cassandra.

---

### RO-02 — Processus de mise a jour rolling complexe en air-gapped

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Modere (2) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA / Infrastructure |

**Description** : Les mises a jour Cassandra (patch versions) necessitent un rolling restart du cluster (noeud par noeud). En air-gapped, l'approvisionnement des packages, la validation preprod et l'execution du rolling update constituent un processus lourd impliquant plusieurs equipes.

**Mitigations** :
- Playbook Ansible dedie au rolling update (arret noeud, update package, demarrage, verification sante, noeud suivant)
- Procedure testee en preprod a chaque mise a jour
- Fenetre de maintenance planifiee (communication aux parties prenantes)
- Rollback documente (retour a la version precedente si probleme)
- Monitoring renforce pendant le rolling update (dashboard Grafana dedie)

**Risque residuel** : Faible avec l'automatisation Ansible.

---

### RO-03 — Echec de restauration de backup (Medusa)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Critique (4) |
| **Criticite** | **Elevee (8)** |
| **Responsable** | Equipe DBA |

**Description** : Un backup Medusa non teste peut echouer au moment de la restauration (fichiers corrompus, incompatibilite de version, configuration changee). En air-gapped, il n'y a pas de support en ligne rapide.

**Mitigations** :
- Test de restauration complete en preprod au minimum trimestriel
- `medusa verify` apres chaque backup pour valider l'integrite
- Documentation du RTO (Recovery Time Objective) mesure lors des tests
- Copie secondaire des backups Medusa vers NAS externe (protection contre la perte du noeud)
- Conserver les 2 dernieres versions de backup verifiees

**Risque residuel** : Faible avec des tests de restauration reguliers.

---

### RO-04 — Reparations (nodetool repair) non executees

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Equipe DBA |

**Description** : Les reparations Cassandra reconcilent les donnees entre replicas. Si elles ne sont pas executees pendant une periode superieure a `gc_grace_seconds` (10 jours par defaut), les donnees supprimees (tombstones) peuvent reapparaitre (zombie data). Avec TWCS et `gc_grace_seconds = 86400`, le repair doit etre quotidien.

**Mitigations** :
- Cron job de repair automatise (ou utilisation de Cassandra Reaper si deployable en air-gapped)
- Monitoring de la derniere date de repair par keyspace/table
- Alerte si repair non execute depuis > 20h (avec `gc_grace_seconds = 86400`)
- Documentation de la procedure manuelle de repair en cas d'echec du cron

**Risque residuel** : Faible avec automatisation et monitoring.

---

### RO-05 — SELinux bloquant Cassandra en production

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Majeur (3) |
| **Criticite** | **Elevee (9)** |
| **Responsable** | Equipe Infrastructure / Securite |

**Description** : RHEL 9 active SELinux en mode enforcing par defaut. Cassandra accede a des ports, repertoires et fichiers non couverts par la politique SELinux par defaut. Sans politique SELinux custom testee, Cassandra peut echouer au demarrage ou rencontrer des erreurs d'acces intermittentes.

**Mitigations** :
- Developper et tester une politique SELinux custom pour Cassandra en preprod
- Documenter les contextes SELinux pour tous les repertoires Cassandra (`data_file_directories`, `commitlog`, `saved_caches`, `hints`, logs)
- Ports Cassandra dans les types SELinux (`semanage port`)
- Test de charge complet en preprod avec SELinux enforcing avant deploiement prod
- Procedure de passage temporaire en permissive avec audit (`setenforce 0`) en cas d'urgence, avec remediation rapide

**Risque residuel** : Moyen. La politique custom doit etre maintenue a chaque mise a jour Cassandra ou RHEL.

---

### RO-06 — Perte du serveur de monitoring (Prometheus/Grafana)

| Attribut | Valeur |
|---|---|
| **Probabilite** | Faible (1) |
| **Impact** | Modere (2) |
| **Criticite** | **Faible (2)** |
| **Responsable** | Equipe Infrastructure |

**Description** : La perte du serveur Prometheus/Grafana ne provoque pas d'interruption du cluster Cassandra mais entraine une perte de visibilite sur l'etat du cluster et l'incapacite de detecter des problemes en cours.

**Mitigations** :
- Backup de la configuration Prometheus et des dashboards Grafana (provisioning as code)
- Retention locale des metriques Prometheus avec sauvegarde periodique
- Procedure de reconstruction rapide du serveur monitoring via Ansible
- En cas de perte, les metriques Cassandra restent accessibles via JMX local (`nodetool`)

**Risque residuel** : Faible. Impact operationnel temporaire, pas d'impact sur les donnees.

---

## 4. Risques projet

### RP-01 — Retard de livraison du materiel serveur

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | DSI / Achats |

**Description** : Les delais d'approvisionnement de serveurs physiques (12 serveurs au total : 6 prod, 3 preprod, 1 monitoring, 1 bastion, 1 NAS) peuvent depasser les previsions (4-12 semaines selon les modeles et les fournisseurs).

**Mitigations** :
- Commander le materiel des la validation du budget (chemin critique)
- Identifier le materiel standard disponible rapidement (serveurs rack generiques)
- Prevoir une marge de 4 semaines dans le planning pour l'approvisionnement
- En attendant le materiel, developper les playbooks Ansible et tester en VM

**Risque residuel** : Moyen. Risque externe non entierement maitrisable.

---

### RP-02 — Sous-estimation de l'effort de durcissement securite

| Attribut | Valeur |
|---|---|
| **Probabilite** | Elevee (3) |
| **Impact** | Modere (2) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | Chef de projet / RSSI |

**Description** : Le cumul des exigences securite (CIS Level 1, SELinux custom, mTLS, LUKS, PKI, audit logging, segmentation VLAN) represente un effort significatif de configuration, test et documentation. Les projets sous-estiment systematiquement cet effort.

**Mitigations** :
- Planifier explicitement une phase de durcissement securite dans le planning (2-3 semaines)
- Impliquer l'equipe securite des la phase de conception (pas en fin de projet)
- Automatiser le durcissement via Ansible (OpenSCAP, certificats, firewalld)
- Produire le registre de derogations CIS en parallele du deploiement
- Validation securite en preprod avant la production

**Risque residuel** : Moyen. Le durcissement est un travail iteratif qui revele des problemes au fur et a mesure.

---

### RP-03 — Dependance a l'integrateur pour les competences Cassandra

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | DSI |

**Description** : Si l'equipe interne ne monte pas en competence Cassandra pendant le projet, l'integrateur devient indispensable pour toute operation de maintenance, troubleshooting ou evolution. En air-gapped, l'acces de l'integrateur au cluster est contraignant (acces physique ou bastion renforce).

**Mitigations** :
- Clause de transfert de competences dans le contrat integrateur
- Shadowing obligatoire : l'equipe interne realise chaque operation avec l'integrateur
- Production de runbooks detailles par l'integrateur (procedures operationnelles)
- Formation formelle Cassandra (cf. RO-01)
- Designation de 2 referents internes avant la fin de la prestation integrateur

**Risque residuel** : Moyen. La montee en competence effective depend de l'engagement de l'equipe interne.

---

### RP-04 — Budget insuffisant pour l'environnement de pre-production

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Majeur (3) |
| **Criticite** | **Moyenne (6)** |
| **Responsable** | DSI / Chef de projet |

**Description** : L'environnement de preprod (3 noeuds physiques identiques a la prod) est souvent sacrifie pour des raisons budgetaires. Sans preprod representative, les mises a jour, les tests de restauration et le durcissement securite ne peuvent pas etre valides de maniere fiable.

**Mitigations** :
- Justifier le budget preprod par le cout d'un incident en production non teste
- Dimensionnement identique a la prod (memes playbooks Ansible, seul l'inventaire change)
- La preprod sert aussi pour la formation et la montee en competence (ROI multiple)
- A minima : 3 noeuds physiques identiques (pas de VM pour les tests de performance)

**Risque residuel** : Moyen. Risque de decision budgetaire qui echappe a l'equipe technique.

---

### RP-05 — Coordination multi-equipes insuffisante

| Attribut | Valeur |
|---|---|
| **Probabilite** | Moyenne (2) |
| **Impact** | Modere (2) |
| **Criticite** | **Moyenne (4)** |
| **Responsable** | Chef de projet |

**Description** : Le deploiement implique 6+ equipes (Infrastructure, DBA, Securite, Reseau, Applicative/OT, Integrateur). Le manque de coordination peut provoquer des blocages (regles firewall non ouvertes, certificats non livres, VLAN non configures).

**Mitigations** :
- Matrice RACI formalisee avec toutes les parties prenantes
- Comite de suivi hebdomadaire pendant la phase de deploiement
- Plan de deploiement detaille avec jalons et dependances inter-equipes
- Checklist de pre-requis par equipe avec dates d'engagement

**Risque residuel** : Faible avec une gouvernance projet structuree.

---

## 5. Matrice de synthese des risques

| ID | Risque | Prob. | Impact | Crit. | Mitigation principale |
|---|---|:---:|:---:|:---:|---|
| **RT-04** | Derive NTP | 2 | 4 | **8** | Serveur NTP interne + monitoring skew |
| **RT-05** | Degradation TWCS | 2 | 2 | **4** | TTL table, monitoring PendingCompactions |
| **RT-06** | Tombstones excessives | 2 | 3 | **6** | Interdiction DELETE, TTL exclusif |
| **RT-08** | Pauses GC | 2 | 3 | **6** | Heap 8-16 Go, monitoring GC |
| **RS-02** | Expiration certificats TLS | 3 | 4 | **12** | Registre certificats, alertes 30j |
| **RS-03** | Compte cassandra defaut | 2 | 4 | **8** | Desactivation automatisee Ansible |
| **RS-07** | CVE non patchees (air-gap) | 3 | 3 | **9** | Veille CVE, SLA transfert depot miroir |
| **RO-01** | Manque competences | 3 | 3 | **9** | Formation, transfert, 2 referents |
| **RO-03** | Echec restauration | 2 | 4 | **8** | Test restauration trimestriel |
| **RO-05** | SELinux bloque Cassandra | 3 | 3 | **9** | Politique custom testee en preprod |
| **RP-01** | Retard materiel | 2 | 3 | **6** | Commande anticipee, marge planning |
| **RP-02** | Effort securite sous-estime | 3 | 2 | **6** | Phase securite dediee dans planning |

---

## 6. Risques critiques — Actions prioritaires

Les risques suivants exigent une action immediate :

### Criticite CRITIQUE (score >= 12)

| # | Risque | Action immediate |
|---|---|---|
| 1 | **RS-02** — Expiration certificats TLS (12) | Mettre en place le registre des certificats et les alertes de renouvellement AVANT le deploiement production. Tester le hot-reload (`nodetool reloadssl`) en preprod. |

### Criticite ELEVEE (score 8-9)

| # | Risque | Action prioritaire |
|---|---|---|
| 2 | **RO-01** — Manque de competences (9) | Planifier la formation Cassandra AVANT le debut du deploiement. Bloquer le budget formation. |
| 3 | **RS-07** — CVE non patchees (9) | Formaliser le processus de veille et transfert de patches. Definir le SLA par severite. |
| 4 | **RO-05** — SELinux bloque Cassandra (9) | Developper la politique SELinux custom en phase de preprod. Ne pas deployer en prod sans validation. |
| 5 | **RT-04** — Derive NTP (8) | Deployer et valider le serveur NTP interne AVANT le cluster Cassandra. Prevoir un NTP secondaire. |
| 6 | **RS-03** — Compte cassandra defaut (8) | Integrer la desactivation dans le playbook Ansible d'installation. Verification systematique. |
| 7 | **RO-03** — Echec restauration backup (8) | Planifier le premier test de restauration des la mise en service de la preprod. |

---

## 7. Alertes heritees des analyses precedentes

Les alertes suivantes, identifiees dans les analyses amont, constituent des facteurs aggravants des risques ci-dessus :

| Source | Alerte | Risques lies |
|---|---|---|
| contexte-metier | ALERTE-01 : Chiffrement des le jour 1 | RS-02 |
| contexte-metier | ALERTE-02 : Config racks immutable | RT-01, RT-02 |
| contexte-metier | ALERTE-04 : Synchronisation temporelle | RT-04 |
| contexte-metier | ALERTE-06 : Compaction TWCS | RT-05 |
| options-solution | OPT-ALERTE-01 : Dimensionnement disque TWCS | RT-05 |
| options-solution | OPT-ALERTE-04 : Ansible gestion secrets | RS-06 |
| options-solution | OPT-ALERTE-05 : Competences equipe | RO-01 |
| options-securite | SEC-ALERTE-02 : Escrow cles LUKS | RS-05 |
| options-securite | SEC-ALERTE-04 : Renouvellement certificats | RS-02 |
| options-securite | SEC-ALERTE-07 : JMX surface d'attaque | RS-04 |
| options-infra | INFRA-ALERTE-05 : NTP critique | RT-04 |
| options-infra | INFRA-ALERTE-07 : Backup ≠ replication | RO-03 |
| options-infra | INFRA-ALERTE-08 : Test restauration | RO-03 |
| options-donnees | DATA-ALERTE-01 : TTL homogene TWCS | RT-05, RT-06 |
| options-donnees | DATA-ALERTE-06 : Anti-pattern DELETE | RT-06 |
