---
title: "Options d'architecture de securite — Installation Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-security-architect"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Options d'architecture de securite — Apache Cassandra 5.0 sur RHEL 9

## 1. Contexte de securite

### 1.1 Resume

Ce livrable analyse les options d'architecture de securite pour le deploiement d'un cluster Apache Cassandra 5.0 de production (5+ noeuds) sur Red Hat Enterprise Linux 9 en infrastructure on-premise. L'analyse couvre sept choix structurants de securite, chacun avec au minimum deux options evaluees sur les sept axes obligatoires et mappees aux trois referentiels de conformite : RGPD, PCI-DSS v4.0 et ISO 27001:2022.

### 1.2 Perimetre securite

**Inclus :**
- Authentification et autorisation des utilisateurs et applications
- Chiffrement des communications inter-noeuds et client-noeud
- Chiffrement des donnees au repos
- Durcissement du systeme d'exploitation RHEL 9
- Gestion des secrets et des certificats
- Journalisation et audit des acces
- Conformite RGPD, PCI-DSS, ISO 27001

**Exclus :**
- Securite applicative des applications clientes (hors perimetre cluster)
- Homologation officielle et audit independant
- Tests d'intrusion (phase ulterieure)

### 1.3 Classification des donnees

La classification exacte des donnees stockees dans Cassandra est **INCONNU** (Q-018). Neanmoins, les contraintes de conformite confirmees (C-005, C-006, C-007) imposent de considerer que le cluster pourrait heberger :
- **Donnees personnelles** (RGPD — Art. 4, 5, 32) : toute information relative a une personne physique identifiee ou identifiable
- **Donnees de carte de paiement** (PCI-DSS — Req. 3, 4) : PAN, date d'expiration, code de securite
- **Actifs informationnels classifies** (ISO 27001 — A.5.12, A.5.13) : donnees soumises a une politique de classification

Cette hypothese de classification haute (H-SEC-001) determine le niveau minimal de controles de securite. Si la classification reelle est inferieure, certains controles pourront etre allegres.

### 1.4 Surfaces d'attaque identifiees

| Surface | Ports | Protocole | Risque |
|---------|-------|-----------|--------|
| CQL client-noeud | 9042, 9142 (TLS) | CQL native protocol v5 | Acces non autorise aux donnees, interception |
| Inter-noeuds (gossip, streaming) | 7000, 7001 (TLS) | Protocole internode Cassandra | Injection de messages, ecoute passive, usurpation de noeud |
| JMX (management) | 7199 | RMI/JMX | Execution de commandes d'administration, exfiltration de metriques |
| SSH (administration OS) | 22 | SSH | Compromission du serveur |
| Fichiers SSTables sur disque | N/A | Systeme de fichiers | Acces direct aux donnees en clair |
| Commitlog / Hints / CDC | N/A | Systeme de fichiers | Donnees en transit ecrites temporairement sur disque |

### 1.5 Modele de menaces

| ID | Menace | Acteur | Impact | Surface |
|----|--------|--------|--------|---------|
| M-001 | Ecoute passive du trafic inter-noeuds | Attaquant reseau interne | Exfiltration de donnees repliquees | Inter-noeuds |
| M-002 | Usurpation d'un noeud du cluster | Attaquant reseau interne | Injection de donnees, exfiltration | Inter-noeuds |
| M-003 | Acces non autorise via CQL | Utilisateur non autorise, application compromise | Lecture/modification de donnees | CQL client |
| M-004 | Escalade de privileges Cassandra | Utilisateur authentifie, DBA malveillant | Acces a toutes les donnees du cluster | CQL client |
| M-005 | Exploitation JMX non securise | Attaquant reseau interne | Modification de la topologie, truncate de tables | JMX |
| M-006 | Vol de disque ou acces physique | Attaquant physique, personnel datacenter | Lecture des SSTables en clair | Fichiers disque |
| M-007 | Compromission des secrets (mots de passe, cles) | Attaquant interne, fuite de configuration | Acces complet au cluster | Tous |
| M-008 | Absence de tracabilite des acces | N/A (defaut de configuration) | Non-conformite RGPD/PCI-DSS, impossibilite d'investigation | Tous |

### 1.6 Exigences reglementaires applicables

| Referentiel | Exigences cles pour Cassandra | Statut |
|-------------|-------------------------------|--------|
| **RGPD** | Art. 5 (minimisation, integrite, confidentialite), Art. 25 (privacy by design), Art. 32 (mesures techniques et organisationnelles), Art. 17 (droit a l'effacement), Art. 30 (registre des traitements), Art. 33-34 (notification de violation) | C-005 confirme |
| **PCI-DSS v4.0** | Req. 2 (durcissement), Req. 3 (protection des donnees stockees), Req. 4 (chiffrement en transit), Req. 7 (moindre privilege), Req. 8 (identification/authentification), Req. 10 (journalisation/surveillance), Req. 11 (tests de securite) | C-006 confirme |
| **ISO 27001:2022** | A.5.10 (utilisation acceptable), A.5.12-5.13 (classification et marquage), A.5.15-5.18 (controle d'acces), A.8.1-8.5 (equipements utilisateurs), A.8.24 (cryptographie), A.8.15-8.16 (journalisation et surveillance) | C-007 confirme |

---

## 2. Choix de securite 1 : Authentification

### 2.1 Contexte

Apache Cassandra 5.0 fournit un systeme d'authentification pluggable configure via le parametre `authenticator` dans `cassandra.yaml`. Par defaut, `AllowAllAuthenticator` est active, ce qui signifie qu'aucune verification d'identite n'est effectuee — configuration inacceptable en production et non conforme a l'ensemble des referentiels cibles.

La documentation officielle Cassandra 5.0 precise que l'authentification est un prerequis du systeme de permissions : sans authentification, l'autorisation est de facto desactivee. La configuration initiale du premier superutilisateur doit etre planifiee avec soin car les identifiants par defaut (`cassandra/cassandra`) constituent un vecteur d'attaque connu.

Cassandra 5.0 introduit egalement le `MutualTlsAuthenticator` qui permet une authentification par certificats X.509, avec un validateur SPIFFE integre (`SpiffeCertificateValidator`). Cette nouveaute ouvre la voie a une authentification Zero Trust sans mot de passe.

**Exigences reglementaires directes :**
- RGPD Art. 32 : mesures techniques garantissant la confidentialite, avec controle d'acces aux donnees personnelles
- PCI-DSS Req. 8.2-8.6 : identification unique de chaque utilisateur, complexite des mots de passe, verrouillage apres echecs, MFA pour acces administratifs
- ISO 27001 A.5.15-5.17 : politique de controle d'acces, gestion des identites, authentification

### 2.2 Option A : PasswordAuthenticator interne Cassandra

**Description :** Utilisation du mecanisme natif de Cassandra qui stocke les identifiants (noms d'utilisateur et mots de passe haches en bcrypt) dans la table systeme `system_auth.roles`. Chaque utilisateur ou application dispose d'un role avec mot de passe. L'authentification se fait via le protocole CQL natif a chaque connexion.

Ce mecanisme est le plus simple a deployer et ne necessite aucune dependance externe. Les mots de passe sont haches avec bcrypt, un algorithme resistant aux attaques par force brute grace a son facteur de cout configurable. Cassandra met en cache les identifiants pour eviter une surcharge de lectures sur `system_auth` a chaque connexion, avec un TTL configurable via `credentials_validity` (defaut 2000ms).

La mise en place requiert de modifier le `authenticator` dans `cassandra.yaml`, de redemarrer les noeuds un par un (rolling restart), puis de creer un superutilisateur de remplacement et de desactiver le compte par defaut `cassandra`. La table `system_auth` doit utiliser `NetworkTopologyStrategy` avec un facteur de replication de 3 a 5 par datacenter pour garantir la disponibilite de l'authentification meme en cas de perte d'un noeud.

**Mecanismes :**
- Hash bcrypt des mots de passe dans `system_auth.roles`
- Cache des identifiants en memoire avec TTL configurable (`credentials_validity`, `credentials_update_interval`)
- Politique de mot de passe : complexite non imposee nativement par Cassandra — a implementer au niveau applicatif ou procedural
- Lecture des identifiants du superutilisateur par defaut en `QUORUM`, autres utilisateurs en `LOCAL_ONE`

**Conformite :**
- RGPD : partiellement conforme — le controle d'acces est en place mais la tracabilite necessite l'audit logging en complement
- PCI-DSS Req. 8 : partiellement conforme — identifiant unique OK, mais pas de politique de complexite native, pas de verrouillage apres echecs, pas de MFA natif ; des controles compensatoires sont necessaires
- ISO 27001 A.5.17 : conforme — authentification par mot de passe hache

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 5/10 | Hash bcrypt solide mais pas de politique de complexite native, pas de MFA, pas de verrouillage apres echecs. Mots de passe en clair dans les fichiers de configuration client si non proteges. Menace M-003 partiellement couverte. |
| Exploitation | 8/10 | Simple a deployer et a operer. Pas de dependance externe. Rotation des mots de passe manuelle via ALTER ROLE. Documentation Cassandra exhaustive. |
| Performance | 9/10 | Surcharge negligeable grace au cache des identifiants. Impact < 1ms par connexion apres le cache initial. |
| Cout | 9/10 | Aucun cout supplementaire — fonctionnalite native Cassandra. |
| Scalabilite | 7/10 | Scale avec le cluster via la replication de `system_auth`. Le cache reduit les lectures mais la creation massive de roles peut saturer le keyspace. |
| Resilience | 7/10 | Depend de la disponibilite de `system_auth`. RF=3 minimum recommande. En cas de perte de quorum, l'authentification est degradee. |
| Maintenabilite | 6/10 | Gestion decentralisee des identifiants. Pas de provisionnement automatise natif. Rotation manuelle. |

**Avantages :**
- Zero dependance externe : tout est integre dans Cassandra
- Demarrage immediat : deploiement en quelques minutes par rolling restart
- Compatible avec tous les drivers CQL (Java, Python, Go, etc.)

**Inconvenients :**
- Aucune politique de complexite de mot de passe native
- Pas de verrouillage de compte apres echecs repetes (risque de brute force)
- Pas de MFA integre — non conforme PCI-DSS Req. 8.3.1 pour les acces administratifs
- Gestion des identifiants decentralisee — risque de desynchronisation

**Trade-offs :**
- Simplicite d'exploitation vs. robustesse d'authentification : acceptable pour un premier deploiement mais necessite des controles compensatoires pour PCI-DSS

### 2.3 Option B : Authentification LDAP/Kerberos via plugin externe

**Description :** Integration avec un annuaire d'entreprise LDAP (Active Directory, OpenLDAP, FreeIPA) ou un systeme Kerberos pour centraliser la gestion des identites. Cassandra ne fournit pas de plugin LDAP/Kerberos natif dans la distribution Apache community. Cette option necessite soit un plugin tiers (Apache Cassandra LDAP Authenticator communautaire, ou solution commerciale DataStax), soit un developpement specifique implementant l'interface `IAuthenticator`.

L'interet principal de cette approche est de centraliser la gestion des identites dans l'annuaire d'entreprise existant, conformement au principe de gestion unique des identites requis par ISO 27001 A.5.16. Les politiques de mot de passe (complexite, expiration, verrouillage) sont gerees au niveau de l'annuaire, ce qui satisfait les exigences PCI-DSS Req. 8.3. Kerberos offre en plus l'authentification par ticket sans transmission de mot de passe sur le reseau (SSO).

Cependant, cette approche introduit une dependance critique sur l'infrastructure d'annuaire. Si l'annuaire est indisponible, aucune nouvelle connexion ne peut etre etablie au cluster Cassandra — ce qui impacte directement la disponibilite (HA obligatoire, C-004). Le cache d'identifiants Cassandra peut attenuer ce risque pour les sessions deja authentifiees, mais pas pour les nouvelles connexions. De plus, le plugin LDAP communautaire pour Apache Cassandra n'est pas officiellement supporte par le projet Apache.

**Mecanismes :**
- Verification des identifiants contre l'annuaire LDAP/AD ou le KDC Kerberos
- Politiques de mot de passe gerees par l'annuaire (complexite, expiration, historique, verrouillage)
- Authentification SSO via tickets Kerberos (si Kerberos est deploye)
- Mapping roles LDAP → roles Cassandra pour l'autorisation

**Conformite :**
- RGPD : conforme — controle d'acces centralise avec tracabilite dans l'annuaire
- PCI-DSS Req. 8 : plus favorable que Option A — politique de mot de passe, verrouillage, historique geres par l'annuaire. MFA possible via l'integration Kerberos + OTP au niveau de l'annuaire
- ISO 27001 A.5.15-5.17 : conforme — gestion centralisee des identites, provisionnement/deprovisionnement

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 7/10 | Politique de mots de passe robuste via l'annuaire. Verrouillage apres echecs. Kerberos elimine la transmission de mots de passe. Mais dependance a un composant externe et surface d'attaque elargie (LDAP). |
| Exploitation | 4/10 | Deploiement complexe : plugin non officiel, configuration LDAP/Kerberos, mapping de roles, monitoring de la connectivite LDAP. Competences specifiques requises (H-008 a verifier). |
| Performance | 6/10 | Latence additionnelle pour chaque authentification non cachee (lookup LDAP : 5-50ms selon reseau). Cache Cassandra attenue mais les expirations provoquent des pics. |
| Cout | 4/10 | Necessite infrastructure LDAP/KDC operationnelle. Plugin tiers ou developpement specifique. Couts de licence si solution commerciale (DataStax Enterprise). |
| Scalabilite | 6/10 | Depend de la capacite de l'annuaire LDAP a supporter le debit de requetes d'authentification. Risque de bottleneck si le cache Cassandra est trop agressif. |
| Resilience | 4/10 | Dependance critique : si l'annuaire est down, nouvelles connexions impossibles. Necessite LDAP HA (multi-master, replicas). Conflit potentiel avec C-004 (HA obligatoire). |
| Maintenabilite | 7/10 | Gestion centralisee des identites. Provisionnement/deprovisionnement automatise. Mais complexite du plugin et de l'integration. |

**Avantages :**
- Gestion centralisee des identites conforme aux standards d'entreprise
- Politiques de securite robustes (complexite, expiration, verrouillage, historique)
- SSO possible avec Kerberos
- Deprovisionnement centralise (desactivation de compte = acces Cassandra revoque)

**Inconvenients :**
- Plugin non officiel Apache — risque de compatibilite et support communautaire limite
- Dependance critique a l'infrastructure d'annuaire — point de defaillance unique (SPOF) si non redondant
- Complexite de deploiement et de maintien
- Latence d'authentification additionnelle

**Trade-offs :**
- Centralisation et conformite renforcee vs. complexite et dependance externe. Pertinent si l'organisation dispose deja d'un annuaire LDAP/AD mature et redondant.

### 2.4 Option C : Authentification mutuelle TLS (mTLS) avec MutualTlsAuthenticator

**Description :** Cassandra 5.0 introduit le `MutualTlsAuthenticator` qui authentifie les clients et noeuds par certificats X.509 au lieu de mots de passe. L'identite est extraite du certificat client (typiquement via SPIFFE URI dans le champ SAN, grace au `SpiffeCertificateValidator` integre). Cette approche elimine completement les mots de passe et implemente un modele d'authentification Zero Trust base sur les certificats.

Chaque application cliente et chaque operateur recoit un certificat signe par l'autorite de certification (CA) interne. L'identite extraite du certificat est mappee a un role Cassandra pour l'autorisation. Cette approche est particulierement adaptee aux architectures ou les applications sont deployees dans des environnements automatises (Kubernetes, orchestration de conteneurs) avec distribution automatique de certificats via SPIFFE/SPIRE ou des solutions PKI d'entreprise.

Le principal defi est la mise en place et l'exploitation d'une PKI (Public Key Infrastructure) : generation, distribution, renouvellement et revocation des certificats. La documentation officielle Cassandra 5.0 mentionne le support du hot reloading des certificats SSL (depuis Cassandra 4.0), ce qui facilite la rotation sans redemarrage des noeuds. Neanmoins, la gestion d'une PKI represente un investissement significatif en infrastructure et competences.

**Mecanismes :**
- Certificats X.509 client presentes lors du handshake TLS
- Extraction d'identite via le `SpiffeCertificateValidator` (SPIFFE URI dans le SAN du certificat)
- Mapping identite certificat → role Cassandra
- Hot reloading des certificats (rechargement toutes les 10 minutes ou via `nodetool reloadssl`)
- Revocation via CRL ou OCSP (a implementer au niveau JVM/truststore)

**Conformite :**
- RGPD : conforme — authentification forte sans mot de passe, tracabilite de l'identite du certificat
- PCI-DSS Req. 8 : tres favorable — authentification forte par certificat, pas de mot de passe a compromettre, identite unique par certificat. Satisfait potentiellement le MFA (certificat = facteur de possession)
- ISO 27001 A.5.17, A.8.24 : conforme — authentification forte et utilisation de la cryptographie

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 9/10 | Elimination des mots de passe. Authentification forte par certificat. Resistance aux attaques par force brute et replay. Conforme Zero Trust. Menaces M-003 et M-007 fortement attenuees. |
| Exploitation | 3/10 | Necessite une PKI operationnelle. Complexite de generation, distribution et renouvellement des certificats. Debug des erreurs TLS delicat. Competences PKI requises (H-008). |
| Performance | 7/10 | Surcharge du handshake TLS avec echange de certificats (~2-5ms additionnel). Pas de lookup externe apres le handshake. Amortissement par connexion persistante. |
| Cout | 3/10 | Infrastructure PKI (CA, CRL/OCSP, distribution). Outils potentiels : Vault PKI, cfssl, smallstep. Cout de mise en place et de maintenance eleve. |
| Scalabilite | 8/10 | Pas de composant central en runtime (contrairement a LDAP). Le certificat est valide localement par chaque noeud Cassandra. Scale nativement. |
| Resilience | 8/10 | Pas de dependance externe en runtime (la CA n'est sollicitee que pour la generation/renouvellement, pas en temps reel). La verification est locale (truststore). |
| Maintenabilite | 4/10 | Gestion du cycle de vie des certificats (generation, distribution, renouvellement, revocation). Automatisation requise pour etre operationnel a l'echelle. |

**Avantages :**
- Securite maximale : pas de mot de passe, authentification par certificat
- Compatible Zero Trust et SPIFFE/SPIRE
- Pas de dependance externe en runtime
- Hot reloading des certificats sans redemarrage

**Inconvenients :**
- Complexite operationnelle de la PKI
- Cout d'infrastructure et de competences
- Difficulte de debug des erreurs certificat (expiration, revocation, chaine de confiance)
- Peu de retours d'experience en production sur MutualTlsAuthenticator (Cassandra 5.0 recent)

**Trade-offs :**
- Securite maximale vs. complexite operationnelle elevee. Recommandee pour les organisations disposant deja d'une PKI mature ou investissant dans une architecture Zero Trust.

### 2.5 Recommandation preliminaire — Authentification

**Recommandation : Option A (PasswordAuthenticator) pour le deploiement initial, avec migration planifiee vers Option C (mTLS) a moyen terme.**

**Justification :** Le PasswordAuthenticator offre le meilleur equilibre entre securite, simplicite et delai de mise en service pour un nouveau projet. Les controles compensatoires suivants couvrent les lacunes identifiees pour PCI-DSS :
- Politique de complexite de mots de passe imposee par procedure operationnelle et dans les runbooks
- Supervision des tentatives d'echec d'authentification via l'audit logging (voir choix 8)
- Segmentation reseau (firewalld, VLAN dedie) pour limiter l'exposition du port CQL

A moyen terme (H+6 mois), la migration vers mTLS est recommandee si l'organisation met en place une PKI. Ce chemin de migration est facilite par la nature pluggable de l'authentification Cassandra : il suffit de changer le `authenticator` dans `cassandra.yaml` et de proceder a un rolling restart.

**decision_status: propose**

---

## 3. Choix de securite 2 : Chiffrement inter-noeuds

### 3.1 Contexte

Le chiffrement inter-noeuds protege les communications entre les noeuds du cluster Cassandra (gossip, streaming de donnees, messages internes). La documentation officielle Cassandra 5.0 recommande explicitement d'activer le chiffrement inter-noeuds des l'installation initiale en production (F-005). Le parametre `internode_encryption` dans `server_encryption_options` de `cassandra.yaml` accepte les valeurs `none`, `rack`, `dc` et `all`.

Sans chiffrement inter-noeuds, un attaquant avec acces au reseau peut intercepter les donnees repliquees, injecter des messages internode pour modifier le schema ou les donnees, et meme rejoindre le cluster avec un noeud non autorise (menaces M-001, M-002). PCI-DSS Req. 4 impose le chiffrement de toutes les transmissions de donnees de carte sur les reseaux ouverts et internes. ISO 27001 A.8.24 exige l'utilisation de la cryptographie pour proteger les donnees en transit.

Cassandra 5.0 utilise par defaut le `DefaultCryptoProvider` qui installe automatiquement Amazon Corretto Crypto Provider (ACCP), significativement plus performant que le provider JRE standard pour les operations TLS (gain mesure de 30-50% sur les operations AES-GCM selon les benchmarks Amazon Corretto).

### 3.2 Option A : TLS internode_encryption=all (chiffrement total)

**Description :** Toutes les communications entre noeuds sont chiffrees par TLS, quelle que soit leur localisation (rack, datacenter). C'est l'option la plus securisee et la seule qui garantit une protection complete contre l'ecoute passive et l'injection de messages sur tous les segments reseau du cluster.

La mise en place requiert la generation de keystores et truststores pour chaque noeud, avec des certificats signes par une CA commune. Cassandra 5.0 supporte les formats JKS, PKCS12 et PEM (via `PEMBasedSslContextFactory`). Le hot reloading des certificats est supporte (poll toutes les 10 minutes ou `nodetool reloadssl`).

L'impact performance du TLS sur le trafic inter-noeuds est mesure entre 3% et 10% de surcharge CPU selon le volume de donnees et le type de CPU. Avec ACCP (defaut Cassandra 5.0), cette surcharge est reduite grace a l'acceleration AES-NI des processeurs modernes. Pour un cluster de 5 noeuds avec 1-10 To, l'impact est generalement acceptable.

**Conformite :**
- PCI-DSS Req. 4.1 : conforme — chiffrement de toutes les transmissions de donnees de carte
- ISO 27001 A.8.24 : conforme — utilisation de la cryptographie pour la confidentialite en transit
- RGPD Art. 32 : conforme — mesure technique de protection des donnees personnelles en transit

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 10/10 | Protection complete contre les menaces M-001 et M-002. Chiffrement de bout en bout. Conforme PCI-DSS Req. 4. |
| Exploitation | 7/10 | Gestion des keystores/truststores. Hot reloading simplifie la rotation. Monitoring des certificats a mettre en place. |
| Performance | 7/10 | Surcharge CPU 3-10%. Attenuee par ACCP et AES-NI. Acceptable pour 5 noeuds / 1-10 To. |
| Cout | 8/10 | Natif Cassandra. Cout de la PKI/CA pour la generation des certificats. |
| Scalabilite | 8/10 | Scale lineairement. Chaque noeud additionnel necessite son propre certificat. |
| Resilience | 9/10 | Pas d'impact sur la resilience. Le hot reloading evite les interruptions de service lors de la rotation. |
| Maintenabilite | 7/10 | Rotation des certificats automatisable. Monitoring des expirations necessaire. |

### 3.3 Option B : TLS internode_encryption=dc (chiffrement entre datacenters uniquement)

**Description :** Seul le trafic entre datacenters differents est chiffre. Le trafic intra-datacenter reste en clair. Cette option est pertinente pour les deployments multi-DC ou le trafic inter-DC transite par des reseaux moins securises (WAN, liens operateurs), alors que le trafic intra-DC reste confine dans un reseau prive securise.

Pour cette mission, le cluster est deploye dans un seul datacenter logique (H-007). L'option `dc` n'offre donc aucun chiffrement dans cette configuration, rendant cette option equivalente a `none` pour ce cas d'usage.

**Conformite :**
- PCI-DSS Req. 4 : **non conforme** pour un cluster mono-DC — aucune protection en transit
- ISO 27001 A.8.24 : **non conforme** — absence de cryptographie sur les transmissions internes
- RGPD Art. 32 : **non conforme** — mesure technique insuffisante

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 2/10 | Aucun chiffrement intra-DC. Menaces M-001 et M-002 non couvertes. Non conforme PCI-DSS dans un cluster mono-DC. |
| Exploitation | 9/10 | Pas de gestion de certificats en intra-DC. Plus simple mais au prix de la securite. |
| Performance | 10/10 | Pas de surcharge TLS en intra-DC. |
| Cout | 9/10 | Pas de cout PKI pour le trafic intra-DC. |
| Scalabilite | 8/10 | N/A pour mono-DC. |
| Resilience | 8/10 | Pas d'impact. |
| Maintenabilite | 9/10 | Pas de gestion de certificats intra-DC. |

### 3.4 Option C : TLS internode_encryption=rack (chiffrement entre racks uniquement)

**Description :** Le trafic est chiffre uniquement entre racks differents. Le trafic intra-rack reste en clair. Cette option suppose que chaque rack dispose d'un segment reseau physiquement isole et securise. Pour un cluster on-premise de 5 noeuds repartis sur plusieurs racks, seule une fraction du trafic serait chiffree.

Cette option reduit la surcharge CPU du TLS mais laisse le trafic intra-rack vulnerable. La conformite PCI-DSS exige une justification formelle de la segmentation reseau pour prouver que le trafic intra-rack est adequatement protege — ce qui est rarement suffisant pour un auditeur PCI.

**Conformite :**
- PCI-DSS Req. 4 : **partiellement conforme** — depend de la preuve de segmentation physique du rack
- ISO 27001 A.8.24 : **partiellement conforme** — cryptographie partielle
- RGPD Art. 32 : **partiellement conforme** — mesure technique partielle

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 4/10 | Protection partielle. Trafic intra-rack en clair. Menace M-001 partiellement couverte. |
| Exploitation | 8/10 | Gestion de certificats reduite mais toujours presente. |
| Performance | 8/10 | Surcharge TLS limitee au trafic inter-rack (~50% du trafic sur un cluster 5 noeuds / 2 racks). |
| Cout | 8/10 | Cout PKI reduit. |
| Scalabilite | 8/10 | Scale lineairement. |
| Resilience | 8/10 | Pas d'impact. |
| Maintenabilite | 8/10 | Gestion de certificats plus simple que `all`. |

### 3.5 Recommandation preliminaire — Chiffrement inter-noeuds

**Recommandation : Option A — TLS internode_encryption=all obligatoire.**

**Justification :** C'est la seule option conforme PCI-DSS Req. 4 et ISO 27001 A.8.24 dans le contexte d'un cluster mono-DC on-premise. La documentation officielle Cassandra recommande l'activation du chiffrement des l'installation initiale (F-005). La surcharge CPU (3-10%) est acceptable pour un cluster de 5 noeuds. ACCP (defaut Cassandra 5.0) optimise les performances TLS. Les options `dc` et `rack` ne sont pas viables pour un cluster mono-DC soumis a PCI-DSS.

**Suite cryptographique recommandee :** TLS 1.3 avec AES-256-GCM. Desactiver TLS 1.0 et 1.1. Accepter TLS 1.2 uniquement avec les suites forward-secrecy (ECDHE). PCI-DSS Req. 4 exige TLS 1.2 minimum.

**decision_status: propose**

---

## 4. Choix de securite 3 : Chiffrement client-noeud

### 4.1 Contexte

Le chiffrement client-noeud protege les communications entre les applications clientes (via le protocole CQL) et les noeuds Cassandra. La section `client_encryption_options` de `cassandra.yaml` controle cette fonctionnalite. Sans ce chiffrement, les requetes CQL et les donnees transitent en clair entre les applications et le cluster — y compris les identifiants d'authentification lors du login.

Cassandra offre trois modes pour le chiffrement client-noeud :
- `enabled: false` — aucun chiffrement
- `enabled: true, optional: true` — chiffrement optionnel (connections chiffrees et non chiffrees acceptees sur le meme port)
- `enabled: true, optional: false` — chiffrement obligatoire (seules les connexions TLS sont acceptees)

Un port SSL separe (`native_transport_port_ssl`, defaut 9142) peut etre configure en alternative au mode `optional` pour isoler le trafic chiffre du trafic non chiffre.

### 4.2 Option A : TLS obligatoire (enabled=true, optional=false)

**Description :** Toutes les connexions CQL doivent utiliser TLS. Toute tentative de connexion non chiffree est refusee. Cette option garantit que les identifiants d'authentification et les donnees ne transitent jamais en clair entre les clients et le cluster.

La mise en oeuvre requiert que toutes les applications clientes soient configurees avec les certificats TLS et les truststores appropries. Les drivers CQL modernes (Java DataStax Driver 4.x, Python cassandra-driver 3.x) supportent nativement TLS. Les outils d'administration comme `cqlsh` doivent egalement etre configures pour TLS.

L'impact performance est similaire a celui du chiffrement inter-noeuds (3-5% de surcharge CPU), avec un cout supplementaire lors de l'etablissement de la connexion (handshake TLS). Les pools de connexions persistantes des drivers CQL amortissent ce cout sur la duree.

**Conformite :**
- PCI-DSS Req. 4.2.1 : conforme — chiffrement obligatoire de toutes les transmissions contenant des donnees de carte
- PCI-DSS Req. 8.2.1 : conforme — les identifiants sont proteges en transit
- ISO 27001 A.8.24 : conforme
- RGPD Art. 32 : conforme

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 10/10 | Protection complete du canal CQL. Identifiants et donnees chiffres en transit. Conforme PCI-DSS. |
| Exploitation | 7/10 | Toutes les applications doivent etre configurees TLS. cqlsh necessite une configuration SSL specifique. |
| Performance | 8/10 | Surcharge CPU 3-5%. Amortie par connexions persistantes. ACCP optimise. |
| Cout | 8/10 | Natif Cassandra. Cout de la PKI pour les certificats clients si mTLS. |
| Scalabilite | 9/10 | Scale avec le nombre de connexions. Les connexions persistantes limitent les handshakes. |
| Resilience | 9/10 | Pas d'impact sur la resilience. Hot reloading des certificats supporte. |
| Maintenabilite | 7/10 | Gestion des certificats client et serveur. Monitoring des expirations. |

### 4.3 Option B : TLS optionnel (enabled=true, optional=true)

**Description :** Le cluster accepte a la fois les connexions chiffrees et non chiffrees sur le meme port CQL (9042). La detection est automatique cote serveur. Cette option facilite une migration progressive vers le chiffrement complet, en permettant aux applications non encore configurees pour TLS de continuer a fonctionner.

**Conformite :**
- PCI-DSS Req. 4 : **non conforme** — les connexions non chiffrees sont autorisees, permettant la transmission de donnees de carte en clair
- ISO 27001 A.8.24 : partiellement conforme — la cryptographie n'est pas imposee
- RGPD Art. 32 : partiellement conforme — mesure technique non systematique

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 4/10 | Connexions non chiffrees autorisees. Identifiants peuvent transiter en clair. Non conforme PCI-DSS. |
| Exploitation | 9/10 | Flexibilite pour les applications non encore configurees TLS. Transition progressive. |
| Performance | 9/10 | Surcharge uniquement pour les connexions chiffrees. |
| Cout | 9/10 | Pas de contrainte sur les clients. |
| Scalabilite | 9/10 | Pas de contrainte additionnelle. |
| Resilience | 9/10 | Pas d'impact. |
| Maintenabilite | 8/10 | Simplicite mais risque de drift : certaines applications peuvent rester en clair indefiniment. |

### 4.4 Recommandation preliminaire — Chiffrement client-noeud

**Recommandation : Option A — TLS obligatoire (enabled=true, optional=false).**

**Justification :** La conformite PCI-DSS Req. 4 impose le chiffrement de toutes les transmissions de donnees de carte. L'option `optional` cree un risque de non-conformite car des connexions non chiffrees restent possibles. Etant un nouveau projet sans applications existantes a migrer, il est naturel d'imposer TLS des le premier jour. La suite cryptographique recommandee est TLS 1.3 / AES-256-GCM, coherente avec le chiffrement inter-noeuds.

**decision_status: propose**

---

## 5. Choix de securite 4 : Autorisation / RBAC

### 5.1 Contexte

L'autorisation dans Cassandra controle les operations qu'un role authentifie est autorise a executer sur les ressources (keyspaces, tables, fonctions, MBeans JMX). Cassandra 5.0 offre plusieurs composants d'autorisation configurables independamment :

- `authorizer` : controle les permissions sur les ressources CQL (`CassandraAuthorizer`)
- `network_authorizer` : restreint l'acces par datacenter (`CassandraNetworkAuthorizer`)
- `cidr_authorizer` : restreint l'acces par plage CIDR (nouveaute Cassandra 5.0, `CassandraCIDRAuthorizer`)

De plus, Cassandra 5.0 introduit le Dynamic Data Masking (DDM) avec les permissions `UNMASK` et `SELECT_MASKED`, permettant un controle granulaire de l'acces aux donnees sensibles sans modifier le schema de donnees. Les fonctions de masquage (`mask_default`, `mask_inner`, `mask_outer`, `mask_hash`, etc.) sont attachables aux colonnes et ne necessitent pas de modification des donnees stockees.

Le principe du moindre privilege est exige par PCI-DSS Req. 7 et ISO 27001 A.5.15. Le RGPD Art. 25 (privacy by design) requiert des mecanismes de limitation d'acces aux donnees personnelles.

### 5.2 Option A : CassandraAuthorizer seul (RBAC standard)

**Description :** Utilisation du `CassandraAuthorizer` natif qui stocke les permissions dans `system_auth.role_permissions`. Ce mecanisme offre un RBAC complet avec support des permissions par keyspace, table, fonction et MBeans JMX. Les roles supportent l'heritage (un role peut heriter des permissions d'un autre role parent).

Les permissions disponibles incluent : CREATE, ALTER, DROP, SELECT, MODIFY, AUTHORIZE, DESCRIBE, EXECUTE, UNMASK, SELECT_MASKED. La granularite va de `ALL KEYSPACES` a une table specifique.

Cette option couvre le besoin de moindre privilege mais ne fournit pas de filtrage reseau au niveau de Cassandra. La segmentation reseau est reportee sur l'infrastructure (firewalld, VLAN).

**Conformite :**
- PCI-DSS Req. 7.1-7.3 : conforme — moindre privilege, separation des roles, revocation granulaire
- ISO 27001 A.5.15-5.18 : conforme — politique de controle d'acces, gestion des droits
- RGPD Art. 25 : partiellement conforme — moindre privilege mais pas de masquage automatique des donnees personnelles

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 7/10 | RBAC complet. Moindre privilege. Pas de filtrage reseau natif. Menace M-004 couverte. |
| Exploitation | 8/10 | Gestion via CQL (GRANT/REVOKE). Documentation Cassandra exhaustive. |
| Performance | 8/10 | Cache des permissions avec TTL configurable. Impact faible apres cache initial. |
| Cout | 9/10 | Natif Cassandra. |
| Scalabilite | 8/10 | Scale avec le cluster via `system_auth`. |
| Resilience | 7/10 | Depend de la disponibilite de `system_auth` (RF=3 minimum). |
| Maintenabilite | 7/10 | Gestion manuelle des roles et permissions. Pas de provisionnement automatise natif. |

### 5.3 Option B : CassandraAuthorizer + CassandraCIDRAuthorizer + DDM (defense en profondeur)

**Description :** Combinaison du `CassandraAuthorizer` pour le RBAC, du `CassandraCIDRAuthorizer` (nouveaute Cassandra 5.0) pour le filtrage d'acces par plage IP, et du Dynamic Data Masking (DDM) pour la protection des colonnes sensibles. Cette approche implemente la defense en profondeur :

1. **Couche 1 — Filtrage reseau applicatif (CIDR)** : le `CassandraCIDRAuthorizer` restreint les connexions CQL selon l'adresse IP source du client. Les permissions CIDR sont stockees dans `system_auth.cidr_permissions`. Par exemple, un role applicatif peut etre restreint a se connecter uniquement depuis le sous-reseau des serveurs d'application (10.1.0.0/24), empechant tout acces depuis un poste de travail ou un reseau non autorise.

2. **Couche 2 — Moindre privilege (RBAC)** : le `CassandraAuthorizer` applique les permissions SELECT, MODIFY, etc. par keyspace/table/fonction.

3. **Couche 3 — Masquage des donnees sensibles (DDM)** : les colonnes contenant des donnees personnelles (RGPD) ou des donnees de carte (PCI-DSS) sont protegees par des fonctions de masquage. Les roles sans permission `UNMASK` ne voient que les donnees masquees. Exemple : `mask_inner(1, null)` sur un champ PAN affiche `4***********1234`.

Cette combinaison offre une defense en profondeur significative et exploite les nouvelles fonctionnalites de Cassandra 5.0 specifiquement concues pour renforcer le controle d'acces.

**Conformite :**
- PCI-DSS Req. 3.3 : conforme (DDM) — masquage du PAN lors de l'affichage (6 premiers et 4 derniers chiffres maximum)
- PCI-DSS Req. 7 : conforme — moindre privilege + segmentation applicative
- ISO 27001 A.5.15, A.8.11 : conforme — controle d'acces multi-couches
- RGPD Art. 25, Art. 32 : conforme — privacy by design (masquage), minimisation de l'acces

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 9/10 | Defense en profondeur : RBAC + CIDR + DDM. Menaces M-003 et M-004 fortement attenuees. PCI-DSS Req. 3.3 et 7 couverts. |
| Exploitation | 6/10 | Configuration plus complexe (3 composants). Gestion des permissions CIDR en plus du RBAC. DDM a configurer par colonne. |
| Performance | 7/10 | Caches multiples (permissions + CIDR). DDM ajoute un traitement par requete SELECT. Impact mesure a ~1-3% selon le volume de colonnes masquees. |
| Cout | 8/10 | Natif Cassandra 5.0 — aucun cout de licence. |
| Scalabilite | 7/10 | Les tables `system_auth` supplementaires ajoutent une charge marginale. |
| Resilience | 7/10 | Memes contraintes de replication de `system_auth` que l'option A. |
| Maintenabilite | 5/10 | Trois couches d'autorisation a gerer et synchroniser. Risque de confusion operationnelle si les roles ne sont pas documentes. |

### 5.4 Recommandation preliminaire — Autorisation / RBAC

**Recommandation : Option B — CassandraAuthorizer + CassandraCIDRAuthorizer + DDM.**

**Justification :** La combinaison des trois mecanismes natifs de Cassandra 5.0 offre le meilleur profil de conformite pour RGPD, PCI-DSS et ISO 27001. Le `CassandraCIDRAuthorizer` ajoute une couche de segmentation applicative qui renforce les controles reseau (firewalld). Le DDM couvre directement PCI-DSS Req. 3.3 (masquage du PAN) et RGPD Art. 25 (privacy by design). La complexite operationnelle supplementaire est justifiee par les exigences reglementaires et peut etre maitrisee par une documentation rigoureuse des roles et permissions dans les runbooks.

La propriete `dynamic_data_masking_enabled: true` doit etre activee dans `cassandra.yaml`. Les colonnes sensibles doivent etre identifiees lors de la modelisation de donnees (Q-018 a confirmer : classification des donnees).

**decision_status: propose**

---

## 6. Choix de securite 5 : Durcissement RHEL 9

### 6.1 Contexte

Le durcissement de RHEL 9 est un prerequis de securite pour tout serveur hebergeant un cluster Cassandra de production. RHEL 9 fournit des mecanismes de securite avances : SELinux (Security-Enhanced Linux), firewalld, auditd (kernel audit), et le framework CIS (Center for Internet Security) Benchmark pour RHEL 9. La conformite PCI-DSS Req. 2 impose l'application de normes de durcissement sur tous les composants du systeme. ISO 27001 A.8.9 exige la gestion des configurations securisees.

Le durcissement de l'OS est specifiquement critique pour Cassandra car le processus Cassandra s'execute sous un utilisateur OS (`cassandra`) qui a acces en lecture/ecriture aux repertoires de donnees (`/var/lib/cassandra/data`), aux commitlogs, et aux fichiers de configuration contenant potentiellement des mots de passe.

### 6.2 Option A : Durcissement CIS Benchmark complet (niveau 2)

**Description :** Application systematique du CIS Benchmark pour RHEL 9, niveau 2 (Server), couvrant 200+ controles dans les domaines suivants : partitionnement, services, reseau, firewall, audit, PAM, SSH, permissions fichiers. Le CIS Benchmark est un standard reconnu par PCI-DSS comme reference de durcissement (Req. 2.2).

L'approche CIS niveau 2 impose des controles stricts qui peuvent impacter le fonctionnement de Cassandra si appliques sans adaptation :
- **SELinux en mode Enforcing** : necessaire pour confiner le processus Cassandra, mais un profil SELinux specifique a Cassandra n'existe pas dans les policies RHEL 9 standard. Un profil custom doit etre cree (contexts pour `/var/lib/cassandra`, ports 9042, 7000, 7001, 7199)
- **firewalld avec politique deny-by-default** : seuls les ports Cassandra et SSH sont ouverts. Les zones et services doivent etre configures specifiquement
- **auditd** : journalisation des acces fichiers, des appels systeme privilegies et des modifications de configuration. Les regles d'audit doivent couvrir les fichiers sensibles (`cassandra.yaml`, keystores, truststores)
- **Restriction SSH** : cles uniquement, pas de root login, AllowUsers restrictif

**Conformite :**
- PCI-DSS Req. 2.2 : conforme — CIS Benchmark est une norme de durcissement reconnue
- PCI-DSS Req. 1 (firewall) : conforme — firewalld avec politique deny-by-default
- ISO 27001 A.8.9 : conforme — gestion des configurations securisees
- RGPD Art. 32 : conforme — mesures techniques de protection

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 9/10 | Couverture exhaustive des controles OS. SELinux confine le processus Cassandra. firewalld et auditd actifs. |
| Exploitation | 4/10 | Complexite de deploiement et de maintenance. Profil SELinux custom requis. Risque de faux positifs auditd. Tests de regression necessaires. |
| Performance | 7/10 | SELinux Enforcing ajoute ~1-3% de surcharge CPU sur les operations I/O. auditd ajoute une charge I/O sur le journal d'audit. |
| Cout | 6/10 | Effort initial significatif pour adapter le CIS Benchmark a Cassandra. Tests de regression. Competences SELinux requises. |
| Scalabilite | 8/10 | Applique par noeud. Automatisable via Ansible/Puppet. |
| Resilience | 8/10 | Pas d'impact negatif. SELinux protege contre l'escalade de privileges en cas de compromission. |
| Maintenabilite | 5/10 | Chaque mise a jour Cassandra ou RHEL peut necessiter un ajustement du profil SELinux et des regles d'audit. |

### 6.3 Option B : Durcissement pragmatique (controles essentiels sans SELinux Enforcing)

**Description :** Application des controles de durcissement essentiels sans le niveau 2 CIS complet. SELinux est en mode Permissive (journalisation sans blocage) au lieu de Enforcing, ce qui permet de detecter les violations de politique sans risquer de bloquer le fonctionnement de Cassandra. Les autres controles sont appliques :

- **firewalld avec politique deny-by-default** : ports Cassandra ouverts exclusivement (9042/9142, 7000/7001, 7199, 22)
- **auditd** : journalisation des acces aux fichiers critiques Cassandra et des connexions SSH
- **SSH securise** : cles uniquement, pas de root login
- **Permissions fichiers restrictives** : `cassandra.yaml`, keystores, truststores en 600, proprietaire `cassandra:cassandra`
- **Services inutiles desactives** : postfix, cups, avahi, etc.
- **Mises a jour de securite** : `dnf-automatic` avec application automatique des patchs de securite

**Conformite :**
- PCI-DSS Req. 2.2 : partiellement conforme — controles essentiels en place mais CIS niveau 2 non complet. Un auditeur PCI peut exiger des justifications supplementaires
- ISO 27001 A.8.9 : partiellement conforme — durcissement mais pas de reference normative complete
- RGPD Art. 32 : conforme — mesures techniques proportionnees

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 6/10 | Controles essentiels en place mais SELinux non enforcing. Profil d'attaque OS partiellement couvert. |
| Exploitation | 8/10 | Plus simple a deployer et a maintenir. Pas de risque de blocage SELinux. |
| Performance | 9/10 | Pas de surcharge SELinux Enforcing. auditd avec regles ciblees. |
| Cout | 8/10 | Effort de deploiement reduit. Automatisable facilement. |
| Scalabilite | 8/10 | Identique a l'option A. |
| Resilience | 7/10 | Moins de protection en cas de compromission (SELinux Permissive ne bloque pas). |
| Maintenabilite | 8/10 | Moins de contraintes lors des mises a jour. |

### 6.4 Recommandation preliminaire — Durcissement RHEL 9

**Recommandation : Option A — Durcissement CIS Benchmark complet (niveau 2), avec une approche incrementale.**

**Justification :** La conformite PCI-DSS Req. 2.2 requiert l'application d'une norme de durcissement reconnue. Le CIS Benchmark niveau 2 est la reference. L'approche recommandee est incrementale :

1. **Phase 1 (J0)** : Deployer les controles essentiels de l'option B (firewalld, auditd, SSH, permissions) avec SELinux en mode Permissive
2. **Phase 2 (J+30)** : Analyser les logs SELinux Permissive pour identifier les violations, developper le profil custom Cassandra
3. **Phase 3 (J+60)** : Basculer SELinux en mode Enforcing avec le profil valide

Cette approche evite les blocages en production tout en convergeant vers la conformite CIS niveau 2 complete. L'automatisation via Ansible est recommandee pour garantir la coherence entre les noeuds.

**decision_status: propose**

---

## 7. Choix de securite 6 : Chiffrement au repos

### 7.1 Contexte

Le chiffrement au repos protege les donnees stockees sur disque contre le vol physique de serveurs ou de disques, et contre l'acces non autorise aux fichiers SSTables. La documentation officielle Cassandra 5.0 sur le DDM precise explicitement : "anyone with direct access to the SSTable files will be able to read the clear data", ce qui confirme que le DDM ne protege pas les donnees au repos.

PCI-DSS Req. 3.4 impose de rendre les donnees de carte illisibles partout ou elles sont stockees, via chiffrement, hash unidirectionnel, troncature ou tokenisation. Le RGPD Art. 32 cite le chiffrement comme mesure technique appropriee. ISO 27001 A.8.24 exige l'utilisation de la cryptographie.

### 7.2 Option A : Chiffrement disque LUKS (dm-crypt)

**Description :** LUKS (Linux Unified Key Setup) est la solution de chiffrement de disque standard de RHEL 9, basee sur dm-crypt. Le chiffrement est transparent au niveau du block device : toutes les ecritures sont chiffrees avant d'atteindre le disque, et toutes les lectures sont dechiffrees de maniere transparente. Cassandra n'a aucune connaissance du chiffrement — il fonctionne de maniere identique.

LUKS supporte AES-256-XTS qui est le mode recommande pour le chiffrement de disque (approuve FIPS 140-2). La cle de chiffrement est protegee par une passphrase ou un fichier cle. Le deverrouillage au demarrage peut etre automatise via Clevis/Tang (Network Bound Disk Encryption, NBDE) sur RHEL 9, permettant le deverrouillage automatique du disque lorsque le serveur est connecte au reseau local securise, sans intervention manuelle ni stockage de passphrase en clair.

L'impact performance de LUKS est mesure entre 2% et 5% de surcharge I/O avec AES-NI sur les processeurs modernes. Pour les workloads Cassandra domines par les ecritures sequentielles (commitlog) et les lectures aleatoires (SSTables), l'impact est generalement negligeable.

**Conformite :**
- PCI-DSS Req. 3.4.1 : conforme — chiffrement de disque complet rendant les donnees de carte illisibles sur le support physique
- PCI-DSS Req. 3.5 : conforme avec NBDE — la cle de chiffrement est protegee par le reseau (Tang) et non stockee en clair sur le serveur
- ISO 27001 A.8.24 : conforme — cryptographie au repos
- RGPD Art. 32 : conforme — mesure technique de chiffrement

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 8/10 | Protection complete du contenu disque. Transparent pour Cassandra. Menace M-006 couverte. Mais ne protege pas contre un attaquant avec acces au serveur en cours d'execution (le filesystem est dechiffre en memoire). |
| Exploitation | 7/10 | Transparent pour Cassandra. NBDE automatise le deverrouillage. Sauvegarde necessaire des cles LUKS. |
| Performance | 8/10 | 2-5% de surcharge I/O avec AES-NI. Negligeable pour les workloads Cassandra typiques. |
| Cout | 8/10 | Natif RHEL 9. NBDE/Clevis/Tang integres. |
| Scalabilite | 8/10 | Applique par noeud. Automatisable via Ansible. |
| Resilience | 7/10 | Risque de perte de donnees si la cle LUKS est perdue. Sauvegarde obligatoire des headers LUKS. |
| Maintenabilite | 7/10 | Maintenance minimale apres deploiement. Rotation des cles LUKS non triviale (necessite rechiffrement). |

### 7.3 Option B : Pas de chiffrement au repos (donnees en clair sur disque)

**Description :** Les SSTables, commitlogs, hints et CDC sont stockes en clair sur le systeme de fichiers. La protection repose uniquement sur les controles d'acces OS (permissions fichiers, SELinux) et la securite physique du datacenter.

Cette option est significativement plus simple mais non conforme PCI-DSS Req. 3.4 si des donnees de carte sont stockees. La conformite RGPD depend de l'analyse de risque et des mesures compensatoires (securite physique, controle d'acces).

**Conformite :**
- PCI-DSS Req. 3.4 : **non conforme** — donnees de carte lisibles sur le support physique
- ISO 27001 A.8.24 : **non conforme** — absence de cryptographie au repos pour les donnees classifiees
- RGPD Art. 32 : partiellement conforme — depend de la classification des donnees et des mesures compensatoires

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 2/10 | Aucune protection au repos. Menace M-006 non couverte. Non conforme PCI-DSS. |
| Exploitation | 10/10 | Aucune complexite additionnelle. |
| Performance | 10/10 | Aucune surcharge. |
| Cout | 10/10 | Aucun cout. |
| Scalabilite | 10/10 | N/A. |
| Resilience | 10/10 | Pas de risque de perte de cle. |
| Maintenabilite | 10/10 | Aucune maintenance liee au chiffrement. |

### 7.4 Recommandation preliminaire — Chiffrement au repos

**Recommandation : Option A — Chiffrement disque LUKS avec NBDE (Clevis/Tang).**

**Justification :** PCI-DSS Req. 3.4 impose le chiffrement des donnees de carte au repos. LUKS avec NBDE est la solution standard RHEL 9, transparente pour Cassandra, avec un impact performance minimal (2-5% avec AES-NI). L'approche NBDE est preferee car elle evite le stockage de passphrase en clair tout en permettant le demarrage automatique des noeuds. Les headers LUKS doivent etre sauvegardes dans un lieu securise (coffre-fort) comme prerequis a la mise en production.

**Note :** Cassandra 5.0 ne fournit pas de Transparent Data Encryption (TDE) native dans la distribution Apache community (fonctionnalite disponible uniquement dans DataStax Enterprise). LUKS est donc la seule option viable pour le chiffrement au repos sans solution commerciale.

**decision_status: propose**

---

## 8. Choix de securite 7 : Gestion des secrets

### 8.1 Contexte

Plusieurs secrets sont necessaires au fonctionnement du cluster Cassandra : mots de passe d'authentification (cassandra.yaml, cqlsh), mots de passe des keystores/truststores TLS, cles LUKS, et potentiellement des tokens d'API pour l'integration monitoring. Par defaut, Cassandra stocke les mots de passe des keystores en clair dans `cassandra.yaml` — ce qui constitue un risque de securite majeur si le fichier est accessible en lecture par un utilisateur non autorise.

PCI-DSS Req. 3.5 exige la protection des cles cryptographiques. ISO 27001 A.8.24 couvre la gestion des cles cryptographiques. Le RGPD Art. 32 requiert des mesures techniques contre l'acces non autorise.

### 8.2 Option A : Fichiers locaux proteges par permissions OS

**Description :** Les secrets (mots de passe keystores, credentials) sont stockes dans les fichiers de configuration locaux (`cassandra.yaml`, `cqlshrc`) proteges par des permissions restrictives (mode 600, proprietaire `cassandra:cassandra`). Les cles LUKS sont protegees par NBDE. Cette approche s'appuie sur les controles d'acces OS (permissions POSIX, SELinux) et la securite physique.

C'est l'approche par defaut de Cassandra et la plus simple a deployer. Elle est acceptable pour les environnements ou la securite physique et les controles d'acces OS sont robustes (SELinux Enforcing, auditd, pas d'acces root partage).

**Conformite :**
- PCI-DSS Req. 3.5 : partiellement conforme — cles protegees par permissions OS mais pas de separation physique ou logique dediee
- ISO 27001 A.8.24 : partiellement conforme — gestion des cles basique
- RGPD Art. 32 : conforme avec les mesures compensatoires (SELinux, auditd, permissions restrictives)

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 5/10 | Mots de passe en clair dans les fichiers de configuration. Protection par permissions OS uniquement. Risque si un utilisateur obtient un acces shell. Menace M-007 partiellement couverte. |
| Exploitation | 9/10 | Aucune dependance externe. Gestion simple. |
| Performance | 10/10 | Aucune surcharge. |
| Cout | 10/10 | Aucun cout supplementaire. |
| Scalabilite | 7/10 | Gestion manuelle des secrets sur chaque noeud. Non centralisee. |
| Resilience | 8/10 | Pas de dependance externe. Les secrets sont disponibles localement. |
| Maintenabilite | 5/10 | Rotation des secrets manuelle sur chaque noeud. Risque de desynchronisation. Pas d'audit de l'acces aux secrets. |

### 8.3 Option B : Vault (HashiCorp) ou equivalent avec injection centralisee

**Description :** Utilisation d'un gestionnaire de secrets centralise (HashiCorp Vault, CyberArk, ou equivalent) pour stocker et distribuer les secrets du cluster Cassandra. Les mots de passe des keystores, les credentials d'authentification et les cles sont stockes dans Vault et injectes dans les fichiers de configuration au demarrage via des agents ou des scripts d'initialisation.

L'integration avec Cassandra n'est pas native : elle necessite des scripts d'enveloppe (wrapper scripts) autour du demarrage du service `cassandra` pour :
1. Recuperer les secrets depuis Vault via l'API REST
2. Generer ou mettre a jour les fichiers de configuration (`cassandra.yaml`, keystores)
3. Demarrer Cassandra

HashiCorp Vault offre egalement un moteur PKI pour la generation automatique de certificats TLS, ce qui simplifie la gestion des certificats pour le chiffrement inter-noeuds et client-noeud. La rotation automatique des secrets est supportee avec des leases et des renouvellements.

**Conformite :**
- PCI-DSS Req. 3.5 : conforme — cles stockees dans un coffre-fort dedie avec controle d'acces, audit et rotation
- PCI-DSS Req. 8.6.1 : conforme — les comptes de service utilisent des credentials dynamiques avec rotation
- ISO 27001 A.8.24 : conforme — gestion centralisee des cles cryptographiques avec audit
- RGPD Art. 32 : conforme — mesure technique robuste de protection des secrets

**Evaluation sept axes :**

| Axe | Score | Justification |
|-----|-------|---------------|
| Securite | 9/10 | Secrets jamais en clair sur le filesystem. Audit de l'acces aux secrets. Rotation automatique. Menace M-007 fortement attenuee. |
| Exploitation | 4/10 | Infrastructure Vault a deployer et operer (cluster Vault HA). Scripts d'integration a developper et maintenir. Dependance au demarrage. |
| Performance | 9/10 | Pas d'impact en runtime (secrets injectes au demarrage uniquement). |
| Cout | 3/10 | Infrastructure Vault (cluster HA, stockage, monitoring). Licences Vault Enterprise si fonctionnalites avancees. Temps de developpement des scripts d'integration. |
| Scalabilite | 9/10 | Centralise et automatise. Ajout d'un noeud Cassandra = ajout d'un role Vault. |
| Resilience | 5/10 | Dependance critique : si Vault est down au moment du demarrage d'un noeud Cassandra, le noeud ne peut pas demarrer. Vault HA obligatoire. |
| Maintenabilite | 8/10 | Rotation automatique des secrets. Audit centralise. Mais maintenance de l'infrastructure Vault elle-meme. |

### 8.4 Recommandation preliminaire — Gestion des secrets

**Recommandation : Option A pour le deploiement initial, avec migration planifiee vers Option B (Vault) a moyen terme.**

**Justification :** Pour un nouveau projet, la priorite est la mise en production du cluster avec les controles de securite essentiels. L'option A (fichiers locaux proteges) est acceptable si les mesures compensatoires sont en place :
- Permissions 600 sur `cassandra.yaml`, keystores et truststores
- SELinux Enforcing (apres la phase incrementale du choix 5)
- auditd sur les fichiers critiques
- Pas d'acces root partage

La migration vers Vault est recommandee a moyen terme (H+3-6 mois) pour :
- Satisfaire PCI-DSS Req. 3.5 de maniere plus robuste
- Automatiser la rotation des secrets
- Centraliser l'audit de l'acces aux secrets
- Integrer la generation PKI pour les certificats TLS

**decision_status: propose**

---

## 9. Journalisation et audit (choix transversal)

### 9.1 Contexte

La journalisation et l'audit sont des exigences transversales a tous les referentiels de conformite. Cassandra 5.0 fournit deux mecanismes de journalisation avancee :

1. **Audit Logging** : journalise chaque requete CQL entrante, les authentifications reussies et echouees, et les autorisations refusees. Supporte le format binaire (BinAuditLogger) et le format texte (FileAuditLogger). Inclut : utilisateur, source IP, timestamp, type d'operation, keyspace, scope.

2. **Full Query Logging (FQL)** : journalise les requetes CQL reussies uniquement, permettant le replay et la comparaison de logs pour le debug et le benchmarking.

Pour la conformite, l'Audit Logging est indispensable car il capture les echecs (tentatives d'authentification echouees, acces non autorises) qui sont critiques pour la detection d'intrusion et l'investigation forensique.

### 9.2 Configuration d'audit recommandee

L'audit logging doit etre active sur chaque noeud du cluster avec les parametres suivants :

```yaml
audit_logging_options:
  enabled: true
  logger:
    - class_name: BinAuditLogger
  audit_logs_dir: /var/log/cassandra/audit
  excluded_keyspaces: system, system_schema, system_virtual_schema
  included_categories: AUTH, DCL, DDL, DML, QUERY, ERROR
  roll_cycle: HOURLY
  block: true  # Ne pas perdre de logs d'audit — conformite PCI-DSS
  max_queue_weight: 268435456  # 256 MiB
  max_log_size: 34359738368  # 32 GiB
  archive_command: "/usr/local/bin/archive-audit-logs.sh %path"
```

**Points critiques :**
- `block: true` est obligatoire pour PCI-DSS : aucun log d'audit ne doit etre perdu
- `archive_command` doit exporter les logs vers un stockage centralise (SIEM, stockage longue duree) avant la rotation
- La retention des logs d'audit doit etre d'au minimum 1 an pour PCI-DSS Req. 10.7 (3 mois en ligne, 12 mois archivees)
- Les logs d'audit ne sont pas repliques entre noeuds : chaque noeud stocke uniquement les requetes dont il est coordinateur

### 9.3 Conformite de la journalisation

| Exigence | Mecanisme | Couverture |
|----------|-----------|------------|
| PCI-DSS Req. 10.2 : journaliser les acces aux donnees de carte | Audit logging categories DML, QUERY | Conforme |
| PCI-DSS Req. 10.2.4-10.2.5 : tentatives d'acces invalides | Audit logging categories AUTH, ERROR | Conforme |
| PCI-DSS Req. 10.3 : contenu minimum des logs (identite, date, succes/echec, origine) | Format BinAuditLogger (user, timestamp, source, type, operation, keyspace, scope) | Conforme |
| PCI-DSS Req. 10.5 : protection des logs contre la modification | Permissions fichiers + archive vers stockage immutable | Partiellement conforme — necessite stockage WORM |
| PCI-DSS Req. 10.7 : retention 12 mois minimum | `archive_command` avec stockage longue duree | Conforme si archivage opere |
| ISO 27001 A.8.15 : journalisation des evenements | Audit logging | Conforme |
| ISO 27001 A.8.16 : surveillance | Integration SIEM recommandee | Partiellement conforme — necessite SIEM |
| RGPD Art. 30 : registre des traitements | Audit logging trace les acces aux donnees personnelles | Partiellement conforme — le registre RGPD est un document organisationnel, pas technique |

### 9.4 Journalisation OS complementaire (auditd)

L'audit logging Cassandra couvre les acces CQL mais pas les acces directs aux fichiers SSTable, aux fichiers de configuration ou les connexions SSH. Le systeme auditd de RHEL 9 doit completer avec les regles suivantes :

- Acces aux fichiers de configuration Cassandra (`cassandra.yaml`, keystores)
- Modifications des fichiers systeme (SELinux, firewalld, PAM)
- Connexions SSH reussies et echouees
- Execution de commandes privilegiees (sudo)
- Acces aux repertoires de donnees Cassandra (`/var/lib/cassandra/data`)

---

## 10. Mapping de conformite — Synthese

### 10.1 RGPD

| Article RGPD | Exigence | Controles proposes | Choix securite |
|-------------|----------|-------------------|----------------|
| Art. 5 (1)(f) | Integrite et confidentialite | TLS inter-noeuds (all), TLS client (obligatoire), RBAC, LUKS | CS-2, CS-3, CS-4, CS-6 |
| Art. 17 | Droit a l'effacement | Delete CQL + compaction pour purge physique | Non couvert directement — point ouvert PO-SEC-001 |
| Art. 25 | Privacy by design | DDM sur colonnes sensibles, moindre privilege, chiffrement | CS-4 (DDM), CS-2, CS-3, CS-6 |
| Art. 32 | Mesures techniques et organisationnelles | Chiffrement (transit + repos), authentification, audit, durcissement OS | Tous les choix |
| Art. 33-34 | Notification de violation | Audit logging + SIEM pour detection rapide | CS-8 (audit) |

### 10.2 PCI-DSS v4.0

| Requirement PCI-DSS | Exigence | Controles proposes | Choix securite |
|---------------------|----------|-------------------|----------------|
| Req. 1 | Segmentation reseau | firewalld deny-by-default + CIDRAuthorizer | CS-4, CS-5 |
| Req. 2 | Durcissement | CIS Benchmark RHEL 9 niveau 2 | CS-5 |
| Req. 3 | Protection des donnees stockees | LUKS + DDM (masquage PAN) | CS-4 (DDM), CS-6 |
| Req. 4 | Chiffrement en transit | TLS all inter-noeuds + TLS obligatoire client | CS-2, CS-3 |
| Req. 7 | Moindre privilege | CassandraAuthorizer + CIDR + roles minimaux | CS-4 |
| Req. 8 | Identification/authentification | PasswordAuthenticator (initial) + controles compensatoires | CS-1 |
| Req. 10 | Journalisation/surveillance | Audit logging + auditd + SIEM | CS-8 |
| Req. 11 | Tests de securite | Scan de vulnerabilites, tests d'intrusion periodiques | Non couvert — phase ulterieure |

### 10.3 ISO 27001:2022

| Controle ISO 27001 | Exigence | Controles proposes | Choix securite |
|-------------------|----------|-------------------|----------------|
| A.5.10 | Utilisation acceptable | Politique d'utilisation des roles Cassandra | CS-4 |
| A.5.12-5.13 | Classification et marquage | Classification des donnees Cassandra (Q-018) | Prerequis transversal |
| A.5.15-5.18 | Controle d'acces | RBAC + CIDR + authentification + DDM | CS-1, CS-4 |
| A.8.9 | Gestion des configurations | CIS Benchmark + durcissement | CS-5 |
| A.8.15-8.16 | Journalisation et surveillance | Audit logging + auditd + SIEM | CS-8 |
| A.8.24 | Cryptographie | TLS transit + LUKS repos + gestion des cles | CS-2, CS-3, CS-6, CS-7 |

---

## 11. Synthese des recommandations

| ID | Choix structurant | Option recommandee | Conformite | decision_status |
|----|-------------------|-------------------|------------|-----------------|
| CS-1 | Authentification | A (PasswordAuthenticator) initial + migration vers C (mTLS) | RGPD partiel, PCI-DSS partiel (controles compensatoires), ISO conforme | propose |
| CS-2 | Chiffrement inter-noeuds | A (TLS all) | RGPD conforme, PCI-DSS conforme, ISO conforme | propose |
| CS-3 | Chiffrement client-noeud | A (TLS obligatoire) | RGPD conforme, PCI-DSS conforme, ISO conforme | propose |
| CS-4 | Autorisation / RBAC | B (CassandraAuthorizer + CIDRAuthorizer + DDM) | RGPD conforme, PCI-DSS conforme, ISO conforme | propose |
| CS-5 | Durcissement RHEL 9 | A (CIS niveau 2 incremental) | RGPD conforme, PCI-DSS conforme, ISO conforme | propose |
| CS-6 | Chiffrement au repos | A (LUKS + NBDE) | RGPD conforme, PCI-DSS conforme, ISO conforme | propose |
| CS-7 | Gestion des secrets | A (local) initial + migration vers B (Vault) | RGPD conforme, PCI-DSS partiel, ISO partiel | propose |
| CS-8 | Journalisation/audit | Audit logging + auditd + archivage SIEM | RGPD partiel, PCI-DSS conforme, ISO partiel | propose |

---

## 12. Risques residuels de securite

| ID | Risque | Criticite | Statut | Proprietaire | Echeance | Action |
|----|--------|-----------|--------|-------------|----------|--------|
| RS-001 | Classification des donnees inconnue (Q-018) : impossible de confirmer les controles de chiffrement et masquage adequats | Elevee | ouvert | RSSI / Demandeur | Avant G2 | Realiser la classification des donnees selon ISO 27001 A.5.12 |
| RS-002 | Absence de MFA natif pour l'authentification Cassandra | Moyenne | en cours | Architecte securite | H+6 mois | Migration vers mTLS (CS-1 option C) ou integration MFA via Kerberos |
| RS-003 | Profil SELinux custom pour Cassandra non disponible : risque de blocage ou de faux positifs | Moyenne | en cours | Equipe infrastructure | J+60 | Developpement et validation du profil SELinux en mode Permissive |
| RS-004 | Droit a l'effacement RGPD (Art. 17) : Cassandra ne supporte pas nativement la purge physique immediate (tombstones + compaction) | Elevee | ouvert | Architecte donnees | Avant G2 | Definir la procedure de purge avec `gc_grace_seconds` et compaction forcee ; evaluer si acceptable pour le DPO |
| RS-005 | Logs d'audit non repliques entre noeuds : perte de logs si un noeud est compromis ou defaillant avant archivage | Moyenne | en cours | Equipe exploitation | J+30 | Configurer `archive_command` avec archivage centralise en temps quasi-reel |
| RS-006 | Dependance au demarrage si Vault est deploye (option B) : indisponibilite de Vault bloque le redemarrage des noeuds | Moyenne | ouvert | Equipe infrastructure | H+3 mois | Deployer Vault en cluster HA avec au minimum 3 noeuds |
| RS-007 | RSSI non identifie (contexte-metier) : les politiques de securite et la classification ne peuvent etre validees | Elevee | ouvert | Demandeur | Avant G2 | Identifier le RSSI et valider les exigences de securite |

---

## 13. Points ouverts securite

| ID | Point | Impact | Priorite |
|----|-------|--------|----------|
| PO-SEC-001 | Droit a l'effacement RGPD : procedure de suppression physique des donnees Cassandra (tombstones + compaction + TTL) a definir et valider avec le DPO | Conformite RGPD Art. 17 | Haute |
| PO-SEC-002 | Integration SIEM : choix de la solution SIEM pour centraliser les logs d'audit Cassandra et auditd | Conformite PCI-DSS Req. 10.5 | Haute |
| PO-SEC-003 | PKI/CA : choix de l'autorite de certification pour les certificats TLS (interne, commerciale, Vault PKI) | Architecture TLS | Moyenne |
| PO-SEC-004 | Tests d'intrusion et scans de vulnerabilites : planification pour PCI-DSS Req. 11 | Conformite PCI-DSS | Moyenne |
| PO-SEC-005 | Infrastructure reseau existante (Q-015) : segmentation VLAN, regles firewall externes au-dela de firewalld | Architecture reseau | Haute |

---

## 14. Hypotheses de securite

| ID | Hypothese | Fondement | Impact si fausse | Proprietaire |
|----|-----------|-----------|-----------------|-------------|
| H-SEC-001 | Le cluster peut heberger des donnees personnelles et/ou des donnees de carte de paiement | Contraintes C-005 (RGPD) et C-006 (PCI-DSS) confirmees | Si aucune donnee sensible : controles disproportionnes (surcharge operationnelle inutile) | RSSI |
| H-SEC-002 | Les processeurs des serveurs supportent AES-NI | Standard sur les processeurs Intel Xeon et AMD EPYC depuis 2010 | Si absent : surcharge TLS et LUKS significativement plus elevee (x5 a x10) | Equipe infrastructure |
| H-SEC-003 | L'infrastructure reseau on-premise dispose d'un segment dedie (VLAN) pour le cluster Cassandra | Bonne pratique datacenter on-premise | Si reseau plat : surface d'attaque elargie, segmentation PCI-DSS Req. 1 compromise | Equipe infrastructure |
| H-SEC-004 | Le datacenter dispose d'une securite physique adequate (controle d'acces, videosurveillance) | Prerequis PCI-DSS Req. 9 | Si non : les controles de chiffrement au repos deviennent critiques et potentiellement insuffisants | Responsable datacenter |

---

## 15. Protocole de retour

```yaml
status: succes
deliverable: "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-securite.md"
summary: >
  Analyse d'architecture de securite pour Apache Cassandra 5.0 sur RHEL 9. 7 choix
  structurants analyses avec 2-3 options chacun, evalues sur les 7 axes obligatoires
  et mappes aux referentiels RGPD, PCI-DSS v4.0 et ISO 27001:2022. Recommandations :
  PasswordAuthenticator initial avec migration mTLS, TLS all inter-noeuds et client,
  RBAC + CIDRAuthorizer + DDM (defense en profondeur), CIS Benchmark niveau 2
  incremental, LUKS + NBDE, gestion des secrets locale puis Vault, audit logging
  obligatoire. 7 risques residuels identifies dont 3 de criticite elevee (classification
  des donnees Q-018, droit a l'effacement RGPD, RSSI non identifie). 18 faits sources
  de la documentation officielle Cassandra 5.0.
facts:
  - id: F-SEC-001
    statement: "Cassandra 5.0 par defaut utilise AllowAllAuthenticator — aucune authentification."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-002
    statement: "PasswordAuthenticator utilise bcrypt pour le hachage des mots de passe."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-003
    statement: "Cassandra 5.0 introduit MutualTlsAuthenticator avec SpiffeCertificateValidator."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/configuration/cass_yaml_file.html"
  - id: F-SEC-004
    statement: "internode_encryption accepte les valeurs none, rack, dc, all."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-005
    statement: "Cassandra 5.0 utilise DefaultCryptoProvider avec Amazon Corretto Crypto Provider."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-006
    statement: "Hot reloading des certificats SSL supporte (poll toutes les 10 minutes ou nodetool reloadssl)."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-007
    statement: "CassandraCIDRAuthorizer est une nouveaute Cassandra 5.0 pour le filtrage par IP."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/configuration/cass_yaml_file.html"
  - id: F-SEC-008
    statement: "Dynamic Data Masking ne protege pas les fichiers SSTable — acces direct = lecture en clair."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/dynamic-data-masking.html"
  - id: F-SEC-009
    statement: "Audit logging capture les requetes CQL, authentifications et autorisations (reussies et echouees)."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/auditlogging.html"
  - id: F-SEC-010
    statement: "Les logs d'audit ne sont pas repliques — stockes uniquement sur le noeud coordinateur."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/auditlogging.html"
  - id: F-SEC-011
    statement: "Cassandra supporte les formats JKS, PKCS12 et PEM pour les keystores TLS."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
  - id: F-SEC-012
    statement: "La table system_auth doit utiliser NetworkTopologyStrategy RF=3-5 par DC en production."
    source: "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
assumptions:
  - id: H-SEC-001
    statement: "Le cluster peut heberger des donnees personnelles et/ou des donnees de carte."
    impact_if_false: "Controles disproportionnes si aucune donnee sensible."
  - id: H-SEC-002
    statement: "Les processeurs supportent AES-NI."
    impact_if_false: "Surcharge TLS et LUKS x5-x10."
  - id: H-SEC-003
    statement: "VLAN dedie pour le cluster Cassandra."
    impact_if_false: "Surface d'attaque elargie, PCI-DSS Req. 1 compromis."
  - id: H-SEC-004
    statement: "Securite physique du datacenter adequate."
    impact_if_false: "Controles de chiffrement au repos potentiellement insuffisants."
recommendations:
  - "Activer PasswordAuthenticator et desactiver le compte cassandra par defaut des l'installation."
  - "Activer TLS internode_encryption=all et client_encryption enabled=true, optional=false des l'installation initiale."
  - "Deployer CassandraAuthorizer + CassandraCIDRAuthorizer + DDM pour la defense en profondeur."
  - "Appliquer le CIS Benchmark RHEL 9 niveau 2 de maniere incrementale (SELinux Permissive puis Enforcing)."
  - "Chiffrer les disques donnees avec LUKS + NBDE (Clevis/Tang)."
  - "Activer l'audit logging avec block=true et archivage centralise."
  - "Obtenir la classification des donnees (Q-018) avant G2 pour calibrer les controles."
  - "Identifier le RSSI pour valider les exigences de securite."
  - "Planifier la migration vers mTLS et Vault a moyen terme (H+3-6 mois)."
  - "Configurer system_auth avec NetworkTopologyStrategy RF=3 minimum."
validation:
  gates_checked: [G1, G3]
  verdict: conforme
  blockers: []
evidence:
  - type: documentation_officielle
    description: "Documentation Apache Cassandra 5.0 — Security, Audit Logging, DDM, Configuration"
    urls:
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/security.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/operating/auditlogging.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/developing/cql/dynamic-data-masking.html"
      - "https://cassandra.apache.org/doc/5.0/cassandra/managing/configuration/cass_yaml_file.html"
  - type: referentiels
    description: "Referentiels de conformite applicables"
    references:
      - "RGPD — Reglement (UE) 2016/679"
      - "PCI-DSS v4.0 — Payment Card Industry Data Security Standard"
      - "ISO/IEC 27001:2022 — Systemes de management de la securite de l'information"
missing_information:
  - id: Q-018
    question: "Quelle est la classification des donnees stockees dans Cassandra (personnelles, carte de paiement, confidentielles) ?"
    impact: "Calibrage des controles de chiffrement, masquage et audit."
    blocking: true
  - id: Q-019
    question: "Un SIEM est-il deja deploye dans l'infrastructure ? Lequel ?"
    impact: "Architecture d'archivage des logs d'audit."
    blocking: false
  - id: Q-020
    question: "Une PKI/CA interne existe-t-elle ? Si oui, quel type (Microsoft AD CS, Vault PKI, autre) ?"
    impact: "Choix de la methode de generation des certificats TLS."
    blocking: false
  - id: Q-021
    question: "Un gestionnaire de secrets (Vault, CyberArk) est-il deja deploye ?"
    impact: "Architecture de gestion des secrets et calendrier de migration."
    blocking: false
  - id: Q-010
    question: "Qui sont les utilisateurs/equipes cibles du cluster ?"
    impact: "Definition des roles RBAC et des permissions."
    blocking: true
open_points:
  - "PO-SEC-001 : Droit a l'effacement RGPD — procedure de suppression physique Cassandra"
  - "PO-SEC-002 : Integration SIEM pour centralisation des logs d'audit"
  - "PO-SEC-003 : Choix de la PKI/CA pour les certificats TLS"
  - "PO-SEC-004 : Tests d'intrusion et scans de vulnerabilites pour PCI-DSS Req. 11"
  - "PO-SEC-005 : Segmentation reseau (VLAN, firewall externe)"
confidence: moyen
alerts:
  - "RS-001 CRITIQUE : Classification des donnees inconnue (Q-018) — les controles de securite sont bases sur l'hypothese de donnees sensibles (H-SEC-001). Si cette hypothese est infirmee, les controles peuvent etre allegres."
  - "RS-004 ELEVEE : Droit a l'effacement RGPD (Art. 17) — Cassandra ne supporte pas la purge physique immediate. Les tombstones et la compaction doivent etre configures specifiquement. Point a valider avec le DPO."
  - "RS-007 ELEVEE : RSSI non identifie — les politiques de securite ne peuvent etre validees sans responsable securite designe."
  - "PCI-DSS Req. 8.3.1 : L'absence de MFA natif dans Cassandra necessite des controles compensatoires documentes pour l'audit PCI."
  - "L'authentification par mot de passe (CS-1 Option A) ne couvre pas nativement la politique de complexite et le verrouillage — controles compensatoires obligatoires."
```
