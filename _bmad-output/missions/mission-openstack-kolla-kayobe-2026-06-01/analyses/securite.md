---
title: "Architecture sécurité"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-security-architect"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/options-solution.md
  - analyses/options-cloud-infra.md
decisions_prises:
  - OVN (backend SDN)
  - Ceph all-flash NVMe (backend stockage)
  - Rocky Linux 9 (OS hôte)
  - Barbican + HashiCorp Vault (secrets/PKI)
  - Prometheus + Grafana + OpenSearch (monitoring)
  - 21 nœuds production (dimensionnement)
  - Leaf-spine fabric (topologie réseau)
---

# Architecture sécurité — OpenStack Kolla-Ansible / Kayobe

Ce document formalise l'architecture de sécurité pour le déploiement greenfield OpenStack Kolla-Ansible / Kayobe en contexte enterprise avec exigences HA, RGPD et HDS. Il couvre la défense en profondeur, la conformité réglementaire et les recommandations de durcissement.

---

## 1. Modèle de sécurité en couches (Defense-in-Depth)

L'architecture de sécurité repose sur un modèle de défense en profondeur à 6 couches. Chaque couche implémente des contrôles indépendants : la compromission d'une couche ne doit pas entraîner la compromission des couches adjacentes.

### 1.1 Couche physique

| Contrôle | Mesure | Priorité |
|---|---|---|
| **Accès datacenter** | Contrôle d'accès biométrique/badge, sas de sécurité, vidéosurveillance 24/7, registre des accès | Critique |
| **Rack** | Baies verrouillées, accès limité aux opérateurs habilités, traçabilité des interventions | Critique |
| **IPMI/BMC** | Réseau IPMI (VLAN 10) physiquement isolé, non routable vers les réseaux de production. Changement des mots de passe par défaut iLO/iDRAC. Firmware BMC à jour. Désactivation des protocoles non chiffrés (HTTP, Telnet, SNMP v1/v2). | Critique |
| **Ports physiques** | Désactivation des ports console et USB non utilisés. Port security (802.1X) sur les ports switch d'accès. | Élevée |
| **Destruction des supports** | Procédure de destruction certifiée des disques NVMe en fin de vie (effacement cryptographique ATA Secure Erase + destruction physique pour HDS). | Élevée |

**Exigence HDS** : Le datacenter hébergeant l'infrastructure doit être certifié pour les activités 1-2 HDS (hébergeur d'infrastructure physique). Les accès physiques doivent être journalisés et conservés 12 mois minimum.

### 1.2 Couche réseau

Détaillée en section 2 (Segmentation réseau). Principes directeurs :

- **Segmentation stricte** par VLANs dédiés (9 réseaux logiques identifiés)
- **Micro-segmentation** via les Security Groups OVN et les ACL
- **Chiffrement en transit** TLS sur tous les flux inter-services
- **Filtrage** par firewall périmétrique entre zones de confiance
- **Isolation IPMI** physique (out-of-band)

### 1.3 Couche hôte (OS)

| Contrôle | Mesure | Priorité |
|---|---|---|
| **SELinux** | Mode `enforcing` sur tous les nœuds Rocky Linux 9. Politique `targeted` par défaut. Aucune exception `permissive` en production. | Critique |
| **CIS Benchmark** | Application du CIS Benchmark Rocky Linux 9 Level 2 (voir section 7). | Critique |
| **Accès SSH** | Authentification par clé uniquement (`PasswordAuthentication no`). Clés Ed25519. Bastion SSH unique. Timeout de session (`ClientAliveInterval 300`). | Critique |
| **Comptes système** | Désactivation des comptes inutiles. Pas de connexion root directe (`PermitRootLogin no`). Utilisation de `sudo` avec journalisation. | Critique |
| **Mises à jour** | Patch management via `dnf-automatic` ou processus Kayobe custom playbooks. CVE critiques appliqués sous 72h (HDS). | Critique |
| **Intégrité fichiers** | AIDE (Advanced Intrusion Detection Environment) pour la détection de modification de fichiers système. Vérification quotidienne. | Élevée |
| **Audit système** | `auditd` actif avec règles CIS. Journaux exportés vers OpenSearch. | Critique |

### 1.4 Couche conteneurs (Kolla)

| Contrôle | Mesure | Priorité |
|---|---|---|
| **Images signées** | Registry Docker privé sur le seed. Vérification de l'intégrité des images Kolla (checksums SHA256). Interdiction de pull depuis des registries publics en production. | Critique |
| **Moindre privilège** | Conteneurs Kolla exécutés en non-root lorsque possible. Capabilities Linux réduites (`--cap-drop ALL`, ajout explicite des caps nécessaires). | Élevée |
| **Isolation** | Namespaces Linux (PID, network, mount). Pas de mode `--privileged` sauf nécessité documentée (ex : `nova-compute`, `ovn-controller`). | Élevée |
| **Read-only filesystem** | Montage des fichiers de configuration en lecture seule. Volumes éphémères pour les données temporaires. | Moyenne |
| **Scan de vulnérabilités** | Scan Trivy ou Grype sur les images Kolla avant déploiement. Intégration dans le pipeline CI/CD Kayobe. | Élevée |
| **Secrets** | Aucun secret en clair dans les images Docker. Tous les secrets injectés via Ansible Vault (chiffré) ou HashiCorp Vault (API). `kolla-ansible genconfig` gère l'injection des mots de passe. | Critique |
| **Réseau conteneur** | Pas d'exposition de ports non nécessaires. HAProxy comme unique point d'entrée pour les API. | Critique |

### 1.5 Couche application (services OpenStack)

| Contrôle | Mesure | Priorité |
|---|---|---|
| **Authentification** | Keystone comme IdP central. Tokens Fernet (pas de tokens UUID/PKI dépréciés). Expiration des tokens : 1h (configurable). | Critique |
| **Autorisation** | RBAC strict par projet/domaine Keystone. Scoped tokens. Politique de moindre privilège. | Critique |
| **TLS** | TLS 1.3 sur tous les endpoints API (interne et externe). Détaillé en section 4. | Critique |
| **Rate limiting** | HAProxy rate limiting sur les endpoints API publics (protection contre le brute-force et le DDoS applicatif). | Élevée |
| **CORS/CSP** | Horizon : Content Security Policy strict, X-Frame-Options DENY, HSTS. | Moyenne |
| **API versioning** | Utilisation des versions API les plus récentes (microversions Nova, Cinder). Désactivation des anciennes versions (API deprecation policy). | Moyenne |
| **Logging** | Tous les appels API Keystone journalisés (CADF — Cloud Auditing Data Federation). Export vers OpenSearch. | Critique |

### 1.6 Couche données

| Contrôle | Mesure | Priorité |
|---|---|---|
| **Chiffrement au repos** | Volumes Cinder chiffrés LUKS via Barbican. Pools Ceph avec dm-crypt/LUKS au niveau OSD. | Critique |
| **Chiffrement en transit** | TLS entre clients et API, entre services, et entre les composants Ceph (messenger v2 avec chiffrement). | Critique |
| **Classification** | Politique de classification des données (public, interne, confidentiel, données de santé). Tags Keystone sur les projets. | Élevée |
| **Rétention** | Politique de rétention définie par type de donnée (voir section 5 RGPD). Purge automatisée. | Critique |
| **Sauvegarde** | Sauvegardes chiffrées (AES-256). Transport chiffré vers le site DR. Clés de chiffrement stockées dans Vault. | Critique |
| **Isolation multi-tenant** | Projets Keystone isolés. Quotas par projet. Security groups par défaut restrictifs (deny all ingress). | Critique |

---

## 2. Segmentation réseau

### 2.1 Architecture des VLANs et zones de confiance

L'architecture réseau est découpée en **4 zones de confiance** avec des niveaux d'isolation croissants :

```
┌─────────────────────────────────────────────────────────────────────┐
│                    ZONE 0 — OUT-OF-BAND (OOB)                       │
│  VLAN 10 : IPMI/BMC — Physiquement isolé, non routable             │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    ZONE 1 — MANAGEMENT (confiance élevée)           │
│  VLAN 100 : Management — SSH, Ansible, Kayobe provisioning         │
│  VLAN 110 : API interne — kolla_internal_vip_address               │
│  VLAN 141 : Ceph cluster — Réplication inter-OSD uniquement        │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    ZONE 2 — DONNÉES (confiance moyenne)             │
│  VLAN 130 : Tunnel Geneve/VXLAN — Trafic overlay OVN               │
│  VLAN 140 : Ceph public — Trafic client-OSD (librbd)               │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    ZONE 3 — EXPOSITION (confiance faible)           │
│  VLAN 120 : API externe — Horizon, endpoints publics               │
│  VLAN 200-299 : Provider networks — Réseaux tenant                 │
│  VLAN 300 : Floating IP — Pool d'IP routables                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Règles de filtrage inter-zones

| Source → Destination | Autorisé | Protocole/Ports | Justification |
|---|---|---|---|
| Zone 0 → Zone 1 | Non | — | IPMI isolé, accès uniquement via bastion dédié |
| Zone 1 → Zone 2 | Oui (restreint) | TCP 6789, 3300 (Ceph MON), TCP 6800-7300 (Ceph OSD) | Contrôleurs → Ceph |
| Zone 1 → Zone 3 | Oui (restreint) | TCP 443 (HAProxy VIP externe) | API interne → endpoint externe via HAProxy |
| Zone 2 → Zone 1 | Non | — | Les données ne remontent pas vers le management |
| Zone 2 → Zone 3 | Oui (restreint) | Geneve UDP 6081, trafic overlay OVN | Trafic VM encapsulé |
| Zone 3 → Zone 1 | Non | — | Aucun accès des tenants au management |
| Zone 3 → Zone 2 | Non | — | Pas d'accès direct aux réseaux de données internes |
| Internet → Zone 3 | Oui (restreint) | TCP 443 (Horizon, API), ICMP | Via firewall périmétrique, WAF optionnel |
| Tout → Zone 0 | Non | — | IPMI jamais accessible depuis les autres zones |

### 2.3 Security Groups OVN (par défaut)

Le security group par défaut pour les tenants applique une politique **deny all ingress, allow all egress** :

```
# Security Group "default" — appliqué à toutes les VMs par défaut
Ingress:
  - DENY ALL (aucune règle d'entrée = deny implicite)

Egress:
  - ALLOW ALL IPv4 (0.0.0.0/0)
  - ALLOW ALL IPv6 (::/0)
```

**Recommandation** : Créer des security groups restrictifs par rôle applicatif :

| Security Group | Ingress autorisé | Usage |
|---|---|---|
| `sg-web` | TCP 80, 443 depuis 0.0.0.0/0 | Serveurs web |
| `sg-app` | TCP 8080 depuis `sg-web` uniquement | Serveurs applicatifs |
| `sg-db` | TCP 3306/5432 depuis `sg-app` uniquement | Bases de données |
| `sg-ssh-bastion` | TCP 22 depuis bastion IP uniquement | Accès SSH restreint |
| `sg-monitoring` | TCP 9090, 9100 depuis réseau monitoring | Exporters Prometheus |

### 2.4 Micro-segmentation OVN

OVN offre des capacités de micro-segmentation avancées via les **ACL (Access Control Lists)** appliquées au niveau des ports logiques :

- **ACL par port** : Chaque port de VM a ses propres ACL, indépendantes des security groups Neutron. Utilisable pour des politiques de sécurité fines entre VMs du même sous-réseau.
- **Address Sets** : Groupement logique d'adresses IP pour simplifier les règles (équivalent des groupes de sécurité imbriqués).
- **Port Groups** : Application de règles à un ensemble de ports logiques (implémentation OVN des security groups Neutron).
- **Logging ACL** : OVN supporte le logging des ACL (`ovn-nbctl acl-log`) pour l'audit de conformité.

**Configuration Kolla-Ansible** :
```yaml
# globals.yml
neutron_plugin_agent: "ovn"
neutron_ovn_distributed_fip: "yes"

# Activer le logging des security groups (audit HDS)
neutron_ovn_logging_enabled: "yes"
```

### 2.5 Firewall périmétrique

Un firewall stateful dédié (ou une paire HA) est positionné entre le réseau d'entreprise et la Zone 3 (API externe, provider networks) :

```
Internet/Corporate ──→ [Firewall HA] ──→ VLAN 120 (API externe)
                                    ──→ VLAN 200-299 (Provider)
                                    ──→ VLAN 300 (Floating IP)
```

**Règles minimales** :
- TCP 443 → VIP externe HAProxy (Horizon + API OpenStack)
- ICMP → VIP externe (monitoring)
- Deny all par défaut
- IPS activé (Suricata ou module IPS du firewall)
- Journalisation de tous les flux acceptés et rejetés → OpenSearch

---

## 3. Gestion des identités et accès (IAM)

### 3.1 Architecture Keystone

Keystone est le service central d'authentification et d'autorisation pour l'ensemble de la plateforme OpenStack. L'architecture IAM repose sur les composants suivants :

```
                    ┌─────────────────────────┐
                    │   IdP externe           │
                    │   (LDAP/AD, OIDC, SAML) │
                    └──────────┬──────────────┘
                               │ Federation
                    ┌──────────▼──────────────┐
                    │      KEYSTONE           │
                    │  ┌─────────────────┐    │
                    │  │ Domaines        │    │
                    │  │  ├─ Default     │    │
                    │  │  ├─ Corporate   │    │
                    │  │  └─ HDS         │    │
                    │  ├─────────────────┤    │
                    │  │ Projets         │    │
                    │  │ Rôles (RBAC)    │    │
                    │  │ Tokens Fernet   │    │
                    │  └─────────────────┘    │
                    └──────────┬──────────────┘
                               │
                    ┌──────────▼──────────────┐
                    │   Services OpenStack     │
                    │   (Nova, Neutron, ...)   │
                    └─────────────────────────┘
```

### 3.2 Intégration LDAP/Active Directory

**Configuration recommandée** : Keystone en mode **federation** avec un IdP LDAP/AD. Le backend Keystone SQL reste la source de vérité pour les projets, rôles et assignments. Les utilisateurs sont authentifiés via l'IdP externe.

```yaml
# Kolla-Ansible — keystone configuration
keystone_identity_providers:
  - name: "corporate-ad"
    protocol: "mapped"
    remote_ids:
      - "https://adfs.corporate.example.com"

# Mapping LDAP → Keystone domains
keystone_ldap_domains:
  corporate:
    url: "ldaps://ad.corporate.example.com:636"
    user_tree_dn: "ou=Users,dc=corporate,dc=example,dc=com"
    user_filter: "(memberOf=cn=openstack-users,ou=Groups,...)"
    tls_cacertfile: "/etc/keystone/ssl/ca-ldap.pem"
    user_allow_create: false  # Read-only LDAP
    user_allow_update: false
    user_allow_delete: false
```

**Points de sécurité** :
- Connexion LDAPS (TLS) obligatoire — jamais de LDAP en clair
- Compte de service LDAP en lecture seule avec périmètre minimal
- Filtrage des utilisateurs autorisés via `user_filter` (groupe AD dédié)
- Synchronisation périodique, pas de cache local des mots de passe

### 3.3 RBAC (Role-Based Access Control)

**Structure de rôles recommandée** :

| Rôle Keystone | Périmètre | Droits | Attribué à |
|---|---|---|---|
| `admin` | Domaine `Default` | Administration complète de la plateforme | Équipe Cloud/DevOps (2-3 personnes max) |
| `manager` | Domaine `Corporate` / `HDS` | Gestion des projets et utilisateurs du domaine | Responsables d'équipe |
| `member` | Projet | Création/gestion de VMs, volumes, réseaux dans le projet | Utilisateurs applicatifs |
| `reader` | Projet | Lecture seule (consultation des ressources) | Auditeurs, consultants |
| `service` | Domaine `Default` | Comptes de service OpenStack (nova, neutron, etc.) | Services OpenStack uniquement |

**Politique de moindre privilège** :
- Aucun utilisateur humain ne doit avoir le rôle `admin` sur le domaine `Default` en permanence. Utiliser des comptes d'élévation de privilèges (break-glass) avec journalisation.
- Les comptes de service (`service`) ont des mots de passe générés aléatoirement (64 caractères), stockés dans Vault, et rotés tous les 90 jours.
- Activation du **enforce_scope** et **enforce_new_defaults** dans les `policy.yaml` de chaque service pour utiliser le nouveau modèle RBAC scoped (system/domain/project scope).

```yaml
# globals.yml — Kolla-Ansible
keystone_enforce_scope: true
keystone_enforce_new_defaults: true
nova_enforce_scope: true
neutron_enforce_scope: true
cinder_enforce_scope: true
```

### 3.4 Authentification multi-facteur (MFA)

**Exigence HDS** : L'authentification forte (MFA) est obligatoire pour les accès administratifs à la plateforme.

**Stratégie recommandée** :

| Cible | Méthode MFA | Implémentation |
|---|---|---|
| **Horizon (UI)** | TOTP (Time-based One-Time Password) | Keystone MFA rules + application authenticator (FreeOTP, Google Authenticator) |
| **API OpenStack (CLI)** | TOTP ou certificat client TLS | Keystone MFA rules + `openstackcli` avec `--os-auth-type v3totp` |
| **SSH bastion** | Clé SSH + TOTP | PAM module `pam_google_authenticator` ou `pam_duo` sur le bastion |
| **Vault UI/API** | LDAP + TOTP | Vault auth method `userpass` + MFA enforcement policy |
| **Horizon admin** | SAML/OIDC + MFA IdP | Délégation MFA à l'IdP entreprise (ADFS, Keycloak) |

**Configuration Keystone MFA** :
```yaml
# keystone.conf
[auth]
methods = password,token,totp,mapped

[mfa]
# Exiger TOTP pour le domaine admin
enabled = true

# MFA rules par utilisateur via l'API Keystone :
# openstack user set --multi-factor-auth-rule password,totp <user>
```

**Recommandation** : Déléguer le MFA à l'IdP externe (ADFS/Keycloak) via SAML/OIDC. L'IdP gère le cycle de vie MFA (enrôlement, révocation, recovery) de manière centralisée. Le MFA Keystone natif (TOTP) est utilisé en fallback pour les comptes locaux (admin break-glass).

### 3.5 Fédération OIDC / SAML

**OIDC (recommandé)** : OpenID Connect est le protocole de fédération recommandé pour sa simplicité d'intégration et son support natif dans les IdP modernes (Keycloak, Azure AD, Okta, ADFS).

```yaml
# Kolla-Ansible — apache-wsgi keystone
keystone_federation_oidc_enabled: true
keystone_federation_oidc_idp_name: "corporate-idp"
keystone_federation_oidc_client_id: "openstack-keystone"
keystone_federation_oidc_client_secret: "{{ vault_keystone_oidc_secret }}"  # Depuis Vault
keystone_federation_oidc_provider_metadata_url: "https://idp.corporate.example.com/.well-known/openid-configuration"
keystone_federation_oidc_crypto_passphrase: "{{ vault_keystone_oidc_passphrase }}"
```

**SAML 2.0** : Utilisé si l'IdP est ADFS (Active Directory Federation Services) sans support OIDC natif. Nécessite le module `mod_auth_mellon` pour Apache (conteneur Keystone).

**Mapping IdP → Keystone** :
```json
[
  {
    "local": [
      {
        "user": { "name": "{0}", "domain": { "name": "Corporate" } },
        "group": { "name": "cloud-users", "domain": { "name": "Corporate" } }
      }
    ],
    "remote": [
      { "type": "OIDC-preferred_username" },
      { "type": "OIDC-groups", "any_one_of": ["openstack-users"] }
    ]
  }
]
```

---

## 4. PKI et chiffrement

### 4.1 Architecture PKI

L'architecture PKI repose sur une hiérarchie à deux niveaux gérée par HashiCorp Vault :

```
┌───────────────────────────────────────┐
│           Root CA (offline)           │
│  Vault PKI secret engine "pki"       │
│  Durée : 10 ans                      │
│  Algorithme : ECDSA P-384            │
│  Stockage : clé privée dans Vault    │
│  (idéalement sur HSM pour HDS)       │
└──────────────┬────────────────────────┘
               │ signe
┌──────────────▼────────────────────────┐
│       Intermediate CA (online)        │
│  Vault PKI secret engine "pki_int"   │
│  Durée : 3 ans                       │
│  Algorithme : ECDSA P-384            │
│  Rôles : openstack-internal,         │
│          openstack-external,          │
│          ceph-internal                │
└──────────────┬────────────────────────┘
               │ émet
┌──────────────▼────────────────────────┐
│       Certificats leaf (services)     │
│  Durée : 90 jours (rotation auto)    │
│  Algorithme : ECDSA P-256            │
│  SAN : hostname, VIP, IP             │
└───────────────────────────────────────┘
```

### 4.2 TLS interne et externe

**Principe** : Tout le trafic est chiffré, interne comme externe. Pas de trafic en clair entre les composants.

| Flux | Terminaison TLS | Certificat | Remarques |
|---|---|---|---|
| Client → HAProxy (API externe) | HAProxy (frontend) | Cert externe (Let's Encrypt ou PKI corporate) | TLS 1.3, HSTS |
| HAProxy → Service API (interne) | Service OpenStack (backend) | Cert interne (Vault PKI) | Re-chiffrement, pas de passthrough |
| Service → MariaDB | MariaDB | Cert interne | `ssl_ca`, `ssl_cert`, `ssl_key` dans Galera |
| Service → RabbitMQ | RabbitMQ | Cert interne | TLS sur AMQP (port 5671) |
| Service → Memcached | N/A | — | Memcached ne supporte pas TLS nativement. Mitigation : réseau dédié + firewall |
| OVN NB/SB DB | OVN DB | Cert interne | TLS sur OVSDB (6641/6642 → 6641s/6642s) |
| Ceph client → MON/OSD | Ceph messenger v2 | Cert interne | `ms_cluster_mode = secure`, `ms_service_mode = secure`, `ms_client_mode = secure` |
| Ceph OSD → OSD (réplication) | Ceph messenger v2 | Cert interne | Chiffrement on-wire obligatoire |

**Configuration Kolla-Ansible TLS** :
```yaml
# globals.yml
kolla_enable_tls_internal: "yes"
kolla_enable_tls_external: "yes"
kolla_external_fqdn: "cloud.corporate.example.com"
kolla_internal_fqdn: "cloud-int.corporate.example.com"
kolla_external_fqdn_cert: "/etc/kolla/certificates/haproxy.pem"
kolla_internal_fqdn_cert: "/etc/kolla/certificates/haproxy-internal.pem"

# TLS pour les backends
rabbitmq_enable_tls: "yes"
galera_enable_tls: "yes"
```

### 4.3 Vault PKI Backend — Rotation automatique

**Automatisation** : Un playbook Ansible custom (hook Kayobe `post-deploy`) interroge l'API Vault pour renouveler les certificats avant expiration :

```bash
# Émission d'un certificat via Vault CLI
vault write pki_int/issue/openstack-internal \
  common_name="nova-api.cloud-int.corporate.example.com" \
  alt_names="controller-01,controller-02,controller-03" \
  ip_sans="10.0.110.10,10.0.110.11,10.0.110.12,10.0.110.100" \
  ttl="2160h"  # 90 jours
```

**Politique de rotation** :

| Type de certificat | Durée de vie | Rotation | Mécanisme |
|---|---|---|---|
| Root CA | 10 ans | Manuelle (cérémonie de clé) | Vault offline |
| Intermediate CA | 3 ans | Semi-automatique | Playbook Kayobe |
| Certificats service | 90 jours | Automatique | Cron + Vault API + `kolla-ansible certificates` |
| Certificats client (MFA) | 1 an | Automatique via IdP | IdP/Vault |

**Monitoring** : Alerte Prometheus si un certificat expire dans < 30 jours :
```yaml
# Prometheus alert rule
- alert: CertificateExpiringSoon
  expr: probe_ssl_earliest_cert_expiry - time() < 30 * 24 * 3600
  for: 1h
  labels:
    severity: warning
  annotations:
    summary: "Certificat TLS expire dans moins de 30 jours"
```

### 4.4 Chiffrement au repos

#### 4.4.1 Volumes Cinder (LUKS via Barbican)

Le chiffrement des volumes Cinder utilise dm-crypt/LUKS avec les clés stockées dans Barbican (backend Vault) :

```yaml
# Création d'un type de volume chiffré
openstack volume type create --encryption-provider luks \
  --encryption-cipher aes-xts-plain64 \
  --encryption-key-size 256 \
  --encryption-control-location front-end \
  encrypted

# Configuration Kolla-Ansible
enable_barbican: "yes"
enable_cinder_encryption: "yes"
```

**Flux de chiffrement** :
1. L'utilisateur crée un volume de type `encrypted`
2. Cinder demande à Barbican de générer une clé AES-256
3. Barbican stocke la clé dans Vault (backend)
4. L'hyperviseur récupère la clé via Barbican API pour le dm-crypt
5. Le volume est chiffré/déchiffré transparentement côté compute (front-end)
6. Les données sur Ceph sont chiffrées

#### 4.4.2 Ceph OSD encryption

Chiffrement au niveau OSD via dm-crypt (géré par `ceph-ansible`) :

```yaml
# ceph-ansible — group_vars/osds.yml
dmcrypt: true
```

Chaque OSD NVMe est encapsulé dans un volume LUKS. Les clés sont stockées dans le MON Ceph (clé de chiffrement par OSD). **Limitation** : Les clés OSD Ceph sont stockées dans le MON, pas dans Vault. Pour un chiffrement de niveau supérieur, le chiffrement Cinder/Barbican (couche applicative) est préféré.

#### 4.4.3 Chiffrement des sauvegardes

Toutes les sauvegardes exportées hors du cluster sont chiffrées :
- MariaDB backups : chiffrement GPG ou `openssl enc -aes-256-cbc` avant transfert
- Vault snapshots : chiffrés nativement par Vault (Raft snapshot)
- Cinder backups : stockés dans un pool Ceph (déjà chiffré si dmcrypt activé)
- Transport vers le site DR : tunnel IPsec ou WireGuard

---

## 5. Conformité RGPD

### 5.1 Registre des traitements (Art. 30)

Le cloud privé OpenStack constitue un **moyen de traitement** et non un traitement en soi. Le registre des traitements doit documenter les données personnelles transitant par la plateforme :

| Traitement | Données personnelles | Base légale | Durée de conservation | Responsable |
|---|---|---|---|---|
| **Gestion des identités (Keystone)** | Noms, emails, identifiants utilisateurs | Intérêt légitime (exploitation du SI) | Durée du compte + 12 mois après suppression | DSI |
| **Journalisation des accès** | Adresses IP, identifiants, timestamps, actions | Obligation légale (HDS, ISO 27001) | 12 mois (logs opérationnels), 5 ans (audit trail HDS) | RSSI |
| **Monitoring (Prometheus/OpenSearch)** | Adresses IP, hostnames, identifiants techniques | Intérêt légitime (sécurité, performance) | 90 jours (métriques), 12 mois (logs) | Équipe Cloud |
| **Données hébergées (VMs tenant)** | Variables selon le tenant | Variable (consentement, contrat, etc.) | Définie par le tenant (responsable de traitement) | Tenant (responsable de traitement) |

### 5.2 Rôle du DPO

- Le DPO doit être **informé** de la mise en service du cloud privé
- Le DPO valide le registre des traitements et l'AIPD
- Le DPO est le point de contact pour les demandes d'exercice des droits
- Le DPO participe à la définition de la politique de rétention des logs

### 5.3 Durée de conservation des logs

| Type de log | Durée de conservation | Justification | Purge |
|---|---|---|---|
| Logs applicatifs OpenStack | 12 mois | Exploitation et debug | Automatique (OpenSearch ILM) |
| Logs d'audit Keystone (CADF) | 5 ans | Conformité HDS, audit trail | Archivage puis purge |
| Logs système (auditd, syslog) | 12 mois | Sécurité, forensic | Automatique (OpenSearch ILM) |
| Métriques Prometheus | 90 jours (court terme) + 2 ans (Thanos long terme) | Capacity planning, SLA | Automatique (retention policy) |
| Logs firewall | 12 mois | Sécurité, conformité | Automatique |
| Logs accès physique datacenter | 12 mois minimum | HDS activités 1-2 | Archivage |

**Configuration OpenSearch ILM (Index Lifecycle Management)** :
```json
{
  "policy": {
    "phases": {
      "hot":    { "min_age": "0ms",   "actions": { "rollover": { "max_size": "50gb", "max_age": "7d" } } },
      "warm":   { "min_age": "30d",   "actions": { "shrink": { "number_of_shards": 1 }, "forcemerge": { "max_num_segments": 1 } } },
      "cold":   { "min_age": "90d",   "actions": { "readonly": {} } },
      "delete": { "min_age": "365d",  "actions": { "delete": {} } }
    }
  }
}
```

### 5.4 Droit à l'oubli et droits des personnes

**Droit à l'effacement (Art. 17)** :

Les données personnelles stockées dans la plateforme OpenStack concernent principalement :
- **Comptes Keystone** : Suppression via `openstack user delete`. Les données associées (projets, quotas) doivent être purgées. Un script d'anonymisation doit être développé pour les logs (remplacement du username par un hash).
- **Logs contenant des identifiants** : La purge nominative est techniquement complexe dans OpenSearch (suppression de documents individuels dans des index time-based). Solution recommandée : pseudonymisation des identifiants utilisateurs dans les logs à l'ingestion (pipeline OpenSearch Ingest) et politique de rétention stricte.
- **Données des VMs tenant** : Le responsable de traitement est le tenant. L'opérateur du cloud fournit les outils (API de suppression des VMs, volumes, snapshots) mais la responsabilité de l'effacement incombe au tenant.

**Pseudonymisation des logs** :
```yaml
# OpenSearch Ingest Pipeline — pseudonymisation
processors:
  - script:
      lang: painless
      source: |
        if (ctx.user_name != null) {
          ctx.user_name_hash = ctx.user_name.sha256();
          ctx.remove('user_name');
        }
```

### 5.5 Analyse d'Impact relative à la Protection des Données (AIPD)

Une AIPD est **obligatoire** si le cloud héberge des traitements répondant aux critères de l'Art. 35 :
- Traitement à grande échelle de données sensibles (données de santé — applicable en contexte HDS)
- Surveillance systématique (journalisation complète des accès)
- Évaluation systématique et approfondie d'aspects personnels (profilage)

**Contenu de l'AIPD** :
1. Description du traitement et de ses finalités
2. Nécessité et proportionnalité
3. Risques pour les droits et libertés des personnes
4. Mesures de mitigation (chiffrement, pseudonymisation, contrôle d'accès, etc.)

L'AIPD doit être réalisée **avant la mise en production** du cloud et soumise à la CNIL si le risque résiduel est élevé.

---

## 6. Conformité HDS

### 6.1 Périmètre de certification HDS

La certification HDS couvre **6 activités**. L'entreprise exploitant le cloud privé OpenStack doit être certifiée pour les activités correspondant à son rôle :

| Activité | Description | Applicable ? | Responsable |
|---|---|---|---|
| **1. Mise à disposition et maintien en condition opérationnelle des sites physiques** | Datacenter, énergie, refroidissement, sécurité physique | Oui (si datacenter propre) | Exploitant DC |
| **2. Mise à disposition et maintien en condition opérationnelle de l'infrastructure matérielle** | Serveurs, stockage, réseau physique | Oui | Équipe infrastructure |
| **3. Mise à disposition et maintien en condition opérationnelle de la plateforme d'hébergement** | Virtualisation, OS, conteneurs, orchestration | Oui | Équipe Cloud |
| **4. Mise à disposition et maintien en condition opérationnelle de l'infrastructure virtuelle** | Réseaux virtuels, stockage virtuel, compute virtuel | Oui | Équipe Cloud |
| **5. Administration et exploitation du SI** | Supervision, sauvegarde, gestion des incidents | Oui | Équipe Cloud/Ops |
| **6. Sauvegarde externalisée** | Sauvegardes hors-site, PRA/PCA | Oui | Équipe Cloud/Ops |

### 6.2 SMSI ISO 27001

La certification HDS s'appuie sur un **Système de Management de la Sécurité de l'Information** (SMSI) conforme à ISO 27001:2022. Les exigences impactant directement l'architecture :

| Clause ISO 27001 | Exigence | Implémentation OpenStack |
|---|---|---|
| **A.5.1** Politiques de sécurité | Politique de sécurité formalisée et approuvée | Document PSSI couvrant le périmètre cloud |
| **A.5.15** Contrôle d'accès | Politique d'accès basée sur le besoin | RBAC Keystone, moindre privilège, revue trimestrielle |
| **A.5.23** Sécurité cloud | Mesures spécifiques cloud (multi-tenancy, isolation) | Security groups, isolation réseau, quotas |
| **A.5.28** Collecte de preuves | Journalisation inaltérable | CADF audit trail, OpenSearch immutable index |
| **A.8.1** Terminaux utilisateurs | Sécurité des postes d'administration | Bastion SSH, MFA, poste durci |
| **A.8.5** Authentification | Authentification forte | MFA (TOTP, certificats), Keystone federation |
| **A.8.9** Gestion de la configuration | Configuration versionnée et contrôlée | Kayobe Git-ops, revue de code obligatoire |
| **A.8.20** Sécurité réseau | Segmentation, filtrage, chiffrement | VLANs, firewall, TLS, OVN ACL |
| **A.8.24** Utilisation de la cryptographie | Chiffrement des données sensibles | TLS (transit), LUKS/Barbican (repos), Vault (clés) |
| **A.8.25** Développement sécurisé | Sécurité dans le cycle de développement | Scan d'images conteneurs, revue des playbooks |
| **A.8.15-16** Journalisation et surveillance | Logs centralisés, monitoring continu | OpenSearch, Prometheus, Alertmanager |

### 6.3 Exigences HDS spécifiques

Au-delà d'ISO 27001, le référentiel HDS impose des exigences complémentaires :

| Exigence HDS | Mesure technique | Implémentation |
|---|---|---|
| **Localisation des données** | Données de santé hébergées exclusivement en France métropolitaine | Cloud privé on-premise, pas de réplication hors France |
| **Chiffrement** | Chiffrement au repos et en transit des données de santé | LUKS volumes, Ceph dmcrypt, TLS everywhere, Vault PKI |
| **Traçabilité** | Journal complet des accès aux données de santé | CADF Keystone, audit OVN, logs Cinder/Nova → OpenSearch |
| **Cloisonnement** | Isolation stricte entre les tenants hébergeant des données de santé | Projets Keystone dédiés, security groups restrictifs, VLANs provider séparés |
| **Continuité** | PCA/PRA documenté et testé | Pilot Light avec RBD mirroring (RPO minutes, RTO heures) |
| **Gestion des incidents** | Procédure d'alerte et d'escalade, notification ANSSI/CNIL | Alertmanager + procédure manuelle documentée, délai < 72h |
| **Réversibilité** | Capacité à restituer les données au client en fin de contrat | Export via API OpenStack (Cinder backup, Glance image export), format standard |
| **Sous-traitance** | Maîtrise de la chaîne de sous-traitance | Inventaire des sous-traitants, contrats Art. 28 RGPD, audit annuel |

### 6.4 Audit trail

L'audit trail complet est assuré par la convergence de plusieurs sources :

```
┌─────────────────┐    ┌─────────────────┐    ┌──────────────────┐
│ Keystone CADF   │    │ auditd (OS)     │    │ OVN ACL logs     │
│ (API calls)     │    │ (syscalls)      │    │ (network flows)  │
└────────┬────────┘    └────────┬────────┘    └────────┬─────────┘
         │                      │                      │
         └──────────────────────┼──────────────────────┘
                                │
                    ┌───────────▼───────────┐
                    │      OpenSearch       │
                    │  (centralisation,     │
                    │   rétention,          │
                    │   recherche)          │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │   Dashboards / SIEM   │
                    │   (visualisation,     │
                    │    corrélation,       │
                    │    alerting)          │
                    └───────────────────────┘
```

**Intégrité des logs** : Les index OpenSearch doivent être configurés en mode **append-only** (pas de suppression de documents individuels en dehors de l'ILM). Un hash SHA-256 de chaque index quotidien est calculé et stocké dans Vault pour garantir l'intégrité (anti-falsification).

---

## 7. Hardening

### 7.1 CIS Benchmark Rocky Linux 9

Le CIS Benchmark Rocky Linux 9 Level 2 — Server est appliqué sur tous les nœuds via un playbook Ansible intégré au workflow Kayobe (`kayobe overcloud host configure` — custom hook).

**Contrôles critiques** (extrait) :

| # CIS | Contrôle | Valeur | Impact |
|---|---|---|---|
| 1.1.1 | Partitions séparées (/tmp, /var, /var/log, /var/log/audit, /home) | Activé | Isolation des données, protection contre le remplissage |
| 1.4.1 | Bootloader protégé par mot de passe GRUB | Activé | Protection contre le boot non autorisé |
| 1.5.1 | SELinux mode enforcing | `SELINUX=enforcing` | Confinement des processus |
| 3.4.1 | Firewalld actif | Activé (zone `public` restrictive) | Filtrage hôte |
| 4.1.1 | auditd actif et configuré | Règles CIS complètes | Journalisation syscalls |
| 5.2.1 | SSH : Protocol 2, PermitRootLogin no | Configuré | Accès SSH sécurisé |
| 5.2.4 | SSH : MaxAuthTries 4 | Configuré | Anti-brute-force |
| 5.2.13 | SSH : AllowUsers/AllowGroups | Groupe `ssh-users` uniquement | Restriction des accès |
| 5.3.1 | Politique de mots de passe (pam_pwquality) | minlen=14, dcredit=-1, ucredit=-1, lcredit=-1, ocredit=-1 | Mots de passe forts |
| 5.4.1 | Expiration des mots de passe | PASS_MAX_DAYS=90, PASS_MIN_DAYS=1 | Rotation |
| 6.1.1 | Permissions fichiers système vérifiées | rpm -Va | Détection de modifications |

**Dérogations documentées** : Certains contrôles CIS peuvent entrer en conflit avec le fonctionnement de Kolla-Ansible (ex : Docker nécessite des capabilities spécifiques, les conteneurs nécessitent un accès réseau). Chaque dérogation doit être :
1. Documentée avec justification technique
2. Validée par le RSSI
3. Compensée par un contrôle alternatif
4. Revue annuellement

### 7.2 Hardening des conteneurs Kolla

| Mesure | Implémentation | Statut Kolla-Ansible |
|---|---|---|
| **Images de base minimales** | Images Kolla basées sur Rocky Linux 9 minimal | Natif |
| **Non-root** | `user` directive dans les Dockerfiles Kolla | Partiel (certains services nécessitent root) |
| **Read-only rootfs** | `--read-only` flag | Configurable via Kolla overrides |
| **No new privileges** | `--security-opt no-new-privileges` | Configurable |
| **Capabilities réduites** | `--cap-drop ALL --cap-add <nécessaire>` | Configurable via `docker_default_security_opts` |
| **Limites de ressources** | CPU/RAM limits par conteneur | Configurable via `kolla_*_dimensions` |
| **Health checks** | Docker HEALTHCHECK dans les images Kolla | Natif pour la plupart des services |
| **Scan de vulnérabilités** | Trivy/Grype avant déploiement | À intégrer dans le pipeline CI |

```yaml
# globals.yml — Exemples de hardening conteneur
docker_default_security_opts:
  - "no-new-privileges:true"
  - "apparmor=docker-default"  # ou SELinux label

# Limites de ressources (exemple Nova API)
nova_api_dimensions:
  ulimits:
    nofile:
      soft: 65536
      hard: 65536
  mem_limit: "4g"
  cpus: "2.0"
```

### 7.3 SELinux

SELinux en mode `enforcing` avec la politique `targeted` sur tous les nœuds :

- **Contextes Docker** : Les conteneurs Kolla héritent du contexte SELinux `container_t`. Les volumes montés doivent avoir le bon label (`:z` ou `:Z` dans les bind mounts).
- **Politiques personnalisées** : Si un service nécessite un accès non couvert par la politique standard, un module SELinux custom est créé (via `audit2allow`) et versionné dans Git.
- **Monitoring** : Les violations SELinux (`AVC denials`) sont collectées via `auditd` et remontées dans OpenSearch. Alerte si >0 AVC denial en production.

```yaml
# Kayobe — host configure
selinux_state: enforcing
selinux_policy: targeted
```

### 7.4 Fail2ban

Fail2ban est déployé sur tous les nœuds exposés (bastion SSH, nœuds avec API externe) :

| Jail | Service | Seuil | Ban time | Remarques |
|---|---|---|---|---|
| `sshd` | SSH | 5 tentatives / 10 min | 1 heure (récidive : 24h) | Tous les nœuds |
| `horizon` | Horizon (Apache) | 10 tentatives / 5 min | 30 minutes | Contrôleurs |
| `keystone-api` | Keystone (via HAProxy logs) | 20 tentatives / 5 min | 30 minutes | Contrôleurs |

```yaml
# fail2ban jail.local
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/secure
maxretry = 5
findtime = 600
bantime = 3600
banaction = firewallcmd-ipset

[recidive]
enabled = true
filter = recidive
logpath = /var/log/fail2ban.log
maxretry = 3
findtime = 86400
bantime = 86400
```

---

## 8. Détection et réponse aux incidents

### 8.1 Intégration SIEM

OpenSearch sert de **SIEM interne** pour la corrélation et l'analyse des événements de sécurité. Pour les organisations disposant déjà d'un SIEM (Splunk, QRadar, Sentinel), les logs OpenSearch sont exportés via :

- **Logstash output** vers le SIEM (syslog CEF/LEEF ou TCP/JSON)
- **OpenSearch Alerting** pour les alertes temps réel
- **Webhook** vers le système de ticketing (ITSM) pour la gestion des incidents

**Sources de données SIEM** :

| Source | Format | Volume estimé | Rétention SIEM |
|---|---|---|---|
| Keystone CADF (audit API) | JSON | 1-5 Go/jour | 5 ans |
| auditd (syscalls) | JSON (via auditbeat) | 5-20 Go/jour | 12 mois |
| OVN ACL logs | Syslog | 2-10 Go/jour | 12 mois |
| HAProxy access logs | JSON | 1-5 Go/jour | 12 mois |
| Firewall (accept/deny) | Syslog CEF | 1-5 Go/jour | 12 mois |
| Fail2ban | Syslog | < 100 Mo/jour | 12 mois |
| Vault audit log | JSON | < 500 Mo/jour | 5 ans |
| Ceph audit log | JSON | < 1 Go/jour | 12 mois |

### 8.2 IDS/IPS

**IDS réseau (NIDS)** : Suricata déployé en mode IDS sur les nœuds réseau (OVN Gateway Chassis) pour inspecter le trafic Nord-Sud :

- **Mode** : Inline (IPS) sur le trafic provider/external, ou mode passif (IDS) via port mirroring
- **Règles** : Emerging Threats (ET Open) + règles custom pour les signatures OpenStack
- **Intégration** : Alertes Suricata exportées vers OpenSearch (format EVE JSON)
- **Performance** : Suricata sur les nœuds network dédiés (16 cores) gère 10-25 Gbps de trafic inspecté

**IDS hôte (HIDS)** : AIDE (Advanced Intrusion Detection Environment) + auditd :

- **AIDE** : Vérification quotidienne de l'intégrité des fichiers système (binaires, configurations, bibliothèques)
- **auditd** : Surveillance des appels système sensibles (execve, open sur /etc/shadow, modifications de fichiers critiques)
- **Alertes** : Toute modification non autorisée déclenche une alerte critique vers Alertmanager

### 8.3 Alerting

Architecture d'alerting à 3 niveaux :

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Prometheus     │    │   OpenSearch     │    │   Suricata      │
│   Alertmanager   │    │   Alerting       │    │   EVE alerts    │
└────────┬────────┘    └────────┬────────┘    └────────┬────────┘
         │                      │                      │
         └──────────────────────┼──────────────────────┘
                                │
                    ┌───────────▼───────────┐
                    │   Canal de notification│
                    │   ┌─ Email (SMTP)     │
                    │   ├─ Slack/Teams      │
                    │   ├─ PagerDuty        │
                    │   └─ Webhook → ITSM   │
                    └───────────────────────┘
```

**Règles d'alerte sécurité critiques** :

| Alerte | Source | Seuil | Sévérité |
|---|---|---|---|
| Tentative de brute-force SSH | Fail2ban / auditd | >5 échecs en 10 min | Critique |
| Accès API avec token expiré | Keystone CADF | >20 par minute | Warning |
| Modification fichier système | AIDE | Toute modification hors maintenance | Critique |
| AVC denial SELinux | auditd | >0 en production | Warning |
| Certificat TLS expirant | Prometheus blackbox | <30 jours avant expiration | Warning |
| Vault sealed | Prometheus vault_exporter | Vault seal status = sealed | Critique |
| Signature IDS haute sévérité | Suricata | Severity 1 | Critique |
| Accès admin hors heures | Keystone CADF | Connexion admin 22h-6h | Warning |
| Scan de ports détecté | Suricata / firewall | >100 ports scannés en 1 min | Élevée |
| Échec de sauvegarde | Prometheus | Job backup échoué | Critique |

### 8.4 Plan de réponse aux incidents (IRP)

Le plan de réponse aux incidents suit le cadre NIST SP 800-61 adapté au contexte HDS :

#### Phase 1 — Préparation
- Équipe de réponse identifiée (astreinte 24/7)
- Playbooks d'incident documentés (runbooks)
- Outils forensiques pré-installés (volatility, tcpdump, strace)
- Sauvegardes vérifiées et restaurables

#### Phase 2 — Détection et analyse
- Triage via OpenSearch / SIEM (corrélation multi-sources)
- Classification de l'incident (niveau 1 à 4)
- Évaluation de l'impact sur les données de santé (si HDS)

| Niveau | Description | Délai de réponse | Escalade |
|---|---|---|---|
| N1 | Incident mineur (faux positif, alerte informative) | 4h | Équipe Cloud |
| N2 | Incident confirmé sans compromission de données | 2h | RSSI + Équipe Cloud |
| N3 | Compromission potentielle de données | 1h | RSSI + DSI + DPO |
| N4 | Compromission confirmée de données de santé | 30 min | RSSI + DSI + DPO + Direction + ANSSI + CNIL |

#### Phase 3 — Confinement, éradication, récupération
- **Confinement** : Isolation du nœud compromis (désactivation des ports réseau via OVN ACL ou shutdown physique). Snapshot forensique avant toute modification.
- **Éradication** : Identification et suppression de la menace. Re-provisionning du nœud via Kayobe (infrastructure-as-code = reconstruction complète).
- **Récupération** : Restauration des services, vérification de l'intégrité des données, rotation des secrets (Vault).

#### Phase 4 — Post-incident
- Analyse post-mortem (root cause analysis)
- Rapport d'incident formalisé
- Mise à jour des règles SIEM / IDS
- Communication réglementaire :
  - **CNIL** : Notification sous 72h si violation de données personnelles (Art. 33 RGPD)
  - **ANSSI** : Notification si l'entité est un opérateur d'importance vitale (OIV) ou entité essentielle (NIS2)
  - **Personnes concernées** : Notification si risque élevé pour les droits et libertés (Art. 34 RGPD)

---

## 9. Recommandations — Matrice des mesures de sécurité

### 9.1 Matrice par couche et priorité

| # | Couche | Mesure | Priorité | Complexité | Phase |
|---|---|---|---|---|---|
| S01 | Réseau | Segmentation VLAN stricte (9 réseaux) | **Critique** | Moyenne | J0 |
| S02 | Réseau | Firewall périmétrique HA entre zones | **Critique** | Moyenne | J0 |
| S03 | Réseau | TLS interne + externe (Vault PKI) | **Critique** | Élevée | J0 |
| S04 | Hôte | SELinux enforcing sur tous les nœuds | **Critique** | Faible | J0 |
| S05 | Hôte | CIS Benchmark Rocky Linux 9 Level 2 | **Critique** | Élevée | J0 |
| S06 | IAM | Keystone RBAC + enforce_scope | **Critique** | Moyenne | J0 |
| S07 | IAM | MFA pour les accès administratifs | **Critique** | Moyenne | J0 |
| S08 | Données | Chiffrement volumes Cinder (LUKS/Barbican) | **Critique** | Moyenne | J0 |
| S09 | Données | Ceph dmcrypt sur les OSD | **Critique** | Faible | J0 |
| S10 | Application | Keystone CADF audit logging | **Critique** | Faible | J0 |
| S11 | Conteneur | Registry Docker privé, images vérifiées | **Critique** | Faible | J0 |
| S12 | Hôte | auditd avec règles CIS | **Critique** | Faible | J0 |
| S13 | Réseau | Security groups OVN restrictifs par défaut | **Élevée** | Faible | J0 |
| S14 | Hôte | Bastion SSH unique, clés Ed25519 | **Élevée** | Faible | J0 |
| S15 | IAM | Intégration LDAP/AD via Keystone federation | **Élevée** | Moyenne | M+1 |
| S16 | IAM | Fédération OIDC/SAML avec IdP corporate | **Élevée** | Élevée | M+1 |
| S17 | PKI | Rotation automatique des certificats (90j) | **Élevée** | Élevée | M+1 |
| S18 | Détection | OpenSearch SIEM + alerting sécurité | **Élevée** | Élevée | M+1 |
| S19 | Détection | Fail2ban sur bastion + contrôleurs | **Élevée** | Faible | M+1 |
| S20 | Conteneur | Scan de vulnérabilités images Kolla (Trivy) | **Élevée** | Moyenne | M+1 |
| S21 | Hôte | AIDE (intégrité fichiers) | **Élevée** | Faible | M+1 |
| S22 | Réseau | Micro-segmentation OVN (ACL par port) | **Moyenne** | Moyenne | M+3 |
| S23 | Détection | Suricata IDS sur nœuds réseau | **Moyenne** | Élevée | M+3 |
| S24 | Réseau | OVN ACL logging (audit flux réseau) | **Moyenne** | Faible | M+3 |
| S25 | Hôte | Patch management automatisé (dnf-automatic) | **Moyenne** | Faible | M+3 |
| S26 | Conformité | AIPD rédigée et soumise | **Critique** | Moyenne | Avant mise en prod |
| S27 | Conformité | Registre des traitements mis à jour | **Critique** | Faible | Avant mise en prod |
| S28 | Conformité | PRA testé (exercice de bascule) | **Critique** | Élevée | M+6 |
| S29 | Conformité | Audit ISO 27001 / HDS blanc | **Critique** | Élevée | M+9 |
| S30 | Réponse | Plan de réponse aux incidents formalisé | **Critique** | Moyenne | Avant mise en prod |

### 9.2 Dépendances critiques

```
Vault opérationnel (HA)
  ├──→ S03 TLS everywhere (PKI Vault)
  ├──→ S08 Chiffrement volumes (Barbican → Vault)
  ├──→ S17 Rotation certificats
  └──→ S30 Rotation secrets post-incident

SELinux enforcing (S04)
  └──→ S05 CIS Benchmark (dépend de SELinux)

OpenSearch opérationnel
  ├──→ S10 CADF audit logging
  ├──→ S12 auditd centralisation
  ├──→ S18 SIEM alerting
  └──→ S23 Suricata integration

Keystone RBAC (S06)
  ├──→ S07 MFA
  ├──→ S15 LDAP integration
  └──→ S16 OIDC/SAML federation
```

### 9.3 Points d'attention et risques résiduels

| # | Risque résiduel | Mesure compensatoire | Sévérité |
|---|---|---|---|
| R1 | Memcached ne supporte pas TLS | Réseau dédié, firewall hôte, accès restreint aux contrôleurs | Moyenne |
| R2 | Conteneurs Kolla nécessitant des privilèges élevés (nova-compute, ovn-controller) | SELinux confinement, monitoring des capabilities, review des privilèges | Moyenne |
| R3 | Clés OSD Ceph stockées dans le MON (pas dans Vault) | Chiffrement applicatif via Barbican pour les données sensibles, accès MON restreint | Moyenne |
| R4 | Vault auto-unseal sans HSM | ShamirShares distribuées aux administrateurs, rotation annuelle. Migration vers HSM recommandée pour la certification HDS | Élevée |
| R5 | Single-site avant déploiement Pilot Light PRA | Sauvegardes off-site chiffrées, exercice de restauration trimestriel | Élevée |
| R6 | Dépendance à la compétence de l'équipe pour le forensic | Formation incident response, playbooks détaillés, support contractuel avec un prestataire spécialisé | Moyenne |

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/analyses/securite.md"
summary: "Architecture sécurité complète en 9 sections couvrant defense-in-depth (6 couches), segmentation réseau (4 zones de confiance, 9 VLANs), IAM (Keystone federation, RBAC, MFA, OIDC/SAML), PKI (Vault CA hiérarchique, TLS everywhere, rotation 90j), conformité RGPD (registre, AIPD, pseudonymisation logs, rétention), conformité HDS (SMSI ISO 27001, activités 1-6, audit trail), hardening (CIS Benchmark L2, SELinux, conteneurs Kolla, fail2ban), détection/réponse (SIEM OpenSearch, Suricata IDS, IRP NIST). 30 mesures de sécurité priorisées avec matrice d'implémentation par phase."
alerts:
  - severity: critique
    message: "Vault doit être opérationnel en HA AVANT tout déploiement TLS/PKI et chiffrement — c'est le composant fondation de la sécurité"
  - severity: critique
    message: "L'AIPD (Analyse d'Impact) est obligatoire et doit être réalisée AVANT la mise en production si des données de santé sont traitées"
  - severity: critique
    message: "L'auto-unseal Vault sans HSM est un risque résiduel pour la certification HDS — prévoir un HSM matériel ou cloud KMS"
  - severity: élevée
    message: "Memcached ne supporte pas TLS — risque résiduel accepté avec contrôles compensatoires (réseau isolé, firewall)"
  - severity: élevée
    message: "Le plan de réponse aux incidents doit être formalisé et testé (exercice de crise) AVANT la mise en production HDS"
  - severity: moyenne
    message: "La pseudonymisation des identifiants utilisateurs dans les logs OpenSearch doit être implémentée pour la conformité RGPD droit à l'oubli"
```
