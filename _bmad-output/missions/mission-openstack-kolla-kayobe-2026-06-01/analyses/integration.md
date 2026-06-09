---
title: "Architecture intégration"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-integration-architect"
created: 2026-06-01
updated: 2026-06-01
status: draft
references:
  - analyses/contexte-metier.md
  - analyses/options-solution.md
  - analyses/options-cloud-infra.md
decisions_prises:
  - OVN (backend SDN)
  - Ceph (backend stockage, all-flash NVMe)
  - Rocky Linux 9 (OS hôte)
  - Barbican + HashiCorp Vault (secrets/PKI)
  - Prometheus + Grafana + OpenSearch (monitoring)
  - 21 nœuds production, leaf-spine fabric
  - Multi-environment Kayobe (staging+prod)
---

# Architecture d'intégration SI — OpenStack Kolla-Ansible / Kayobe

Ce document détaille l'**intégration du cloud privé OpenStack avec les briques existantes du Système d'Information** (annuaire, réseau, DNS, monitoring, CI/CD, backup, API). L'objectif est de garantir que le cloud privé s'insère de manière transparente dans l'écosystème SI de l'entreprise, sans créer d'îlot technologique isolé.

---

## 1. Intégration annuaire d'entreprise (Keystone + LDAP/AD)

### 1.1 Contexte et enjeux

Dans un SI d'entreprise, la gestion des identités est centralisée dans un annuaire — le plus souvent **Active Directory (AD)** ou un annuaire **LDAP** (OpenLDAP, 389 Directory Server). L'intégration avec Keystone (service d'identité OpenStack) est indispensable pour :

- **Authentification unique (SSO)** : Les utilisateurs se connectent à OpenStack avec leurs identifiants d'entreprise.
- **Gouvernance des accès** : Les groupes AD/LDAP pilotent les autorisations dans les projets OpenStack.
- **Conformité HDS/RGPD** : Un référentiel d'identité unique évite la prolifération de comptes locaux non traçables.
- **Cycle de vie automatisé** : La désactivation d'un compte AD entraîne automatiquement la révocation de l'accès OpenStack.

### 1.2 Options d'intégration

#### Option A : Keystone Federation (SAML2 / OIDC) — Recommandée

La fédération d'identité permet à Keystone de déléguer l'authentification à un **Identity Provider (IdP)** externe (ADFS, Keycloak, Azure AD, Okta) via les protocoles SAML2 ou OpenID Connect (OIDC). Keystone reste le **Service Provider (SP)** et ne stocke que les mappings d'autorisation.

**Architecture** :

```
┌─────────────┐      SAML2/OIDC       ┌──────────────┐
│ Utilisateur │ ───────────────────→   │ IdP corporate│
│ (navigateur │                        │ (ADFS,       │
│  ou CLI)    │ ←── assertion/token ── │  Keycloak,   │
│             │                        │  Azure AD)   │
└──────┬──────┘                        └──────┬───────┘
       │                                      │
       │  Token Keystone                      │ LDAP/AD
       │                                      │ (backend)
       ▼                                      ▼
┌──────────────┐                       ┌──────────────┐
│ Keystone     │                       │ Active       │
│ (SP)         │                       │ Directory    │
│ HAProxy VIP  │                       │              │
└──────────────┘                       └──────────────┘
```

**Configuration Kolla-Ansible** :

```yaml
# globals.yml
keystone_identity_providers:
  - name: "corporate-idp"
    protocol: "openid"  # ou "saml2"
    remote_id: "https://adfs.corp.example.com/adfs/services/trust"

# keystone.conf (via kolla config override)
[auth]
methods = password,token,openid,saml2

[federation]
trusted_dashboard = https://horizon.cloud.corp.example.com/auth/websso/

[openid]
remote_id_attribute = HTTP_OIDC_ISS
```

**Mapping groupes AD → projets OpenStack** :

Le mapping est défini dans Keystone via des règles JSON qui associent les attributs de l'assertion SAML/OIDC (groupes AD, UO, rôles) aux projets et rôles OpenStack :

```json
[
  {
    "local": [
      {
        "user": { "name": "{0}" },
        "group": { "name": "cloud-admins", "domain": { "name": "Default" } },
        "projects": [
          {
            "name": "infra-{1}",
            "roles": [{ "name": "admin" }]
          }
        ]
      }
    ],
    "remote": [
      { "type": "HTTP_OIDC_PREFERRED_USERNAME" },
      { "type": "HTTP_OIDC_GROUPS", "any_one_of": ["GG_Cloud_Admins"] }
    ]
  },
  {
    "local": [
      {
        "user": { "name": "{0}" },
        "group": { "name": "cloud-users", "domain": { "name": "Default" } }
      }
    ],
    "remote": [
      { "type": "HTTP_OIDC_PREFERRED_USERNAME" },
      { "type": "HTTP_OIDC_GROUPS", "any_one_of": ["GG_Cloud_Users"] }
    ]
  }
]
```

**Avantages** :
- Pas de requêtes LDAP directes depuis Keystone (sécurité renforcée)
- Support du MFA natif via l'IdP (exigence HDS)
- SSO avec Horizon et les outils cloud (Terraform, CLI OpenStack)
- L'IdP gère le cycle de vie des identités — Keystone ne fait que consommer les assertions

**Inconvénients** :
- Nécessite un IdP intermédiaire (ADFS, Keycloak) si l'annuaire est un AD brut
- Configuration initiale des mappings plus complexe
- Les comptes de service OpenStack (nova, neutron, etc.) restent en local dans Keystone

#### Option B : Keystone LDAP Backend (lecture seule)

Keystone interroge directement l'annuaire LDAP/AD pour la résolution des utilisateurs et des groupes. L'authentification est effectuée par un LDAP bind. Keystone est configuré avec un backend LDAP en lecture seule (les écritures — création de projets, rôles — restent dans la base SQL locale).

**Configuration Kolla-Ansible** :

```yaml
# globals.yml
keystone_identity_backend: "ldap"

# keystone.conf override
[identity]
driver = ldap

[ldap]
url = ldaps://dc01.corp.example.com:636,ldaps://dc02.corp.example.com:636
user = CN=svc-keystone,OU=ServiceAccounts,DC=corp,DC=example,DC=com
password = {{ vault_keystone_ldap_password }}
suffix = DC=corp,DC=example,DC=com
user_tree_dn = OU=Users,DC=corp,DC=example,DC=com
user_objectclass = person
user_id_attribute = sAMAccountName
user_name_attribute = sAMAccountName
user_mail_attribute = mail
user_enabled_attribute = userAccountControl
user_enabled_mask = 2
user_enabled_default = 512
group_tree_dn = OU=Groups,DC=corp,DC=example,DC=com
group_objectclass = group
group_name_attribute = cn
group_member_attribute = member
use_tls = true
tls_cacertfile = /etc/pki/tls/certs/corp-ca.pem
query_scope = sub
page_size = 1000
```

**Avantages** :
- Intégration directe sans IdP intermédiaire
- Plus simple si l'entreprise n'a pas d'IdP SAML/OIDC existant
- Les utilisateurs et groupes AD apparaissent directement dans Keystone

**Inconvénients** :
- Keystone doit avoir un accès réseau direct au contrôleur de domaine (surface d'attaque)
- Pas de MFA natif (LDAP bind = login/mot de passe uniquement)
- Performances dégradées si l'annuaire est volumineux (>50K utilisateurs) — requêtes LDAP paginées
- Le compte de service Keystone (svc-keystone) nécessite des permissions LDAP — vecteur de compromission
- Ne supporte pas le SSO inter-applications (pas de fédération)

### 1.3 Recommandation

**La fédération OIDC via un IdP corporate (Keycloak ou ADFS) est recommandée.** Elle découple Keystone de l'annuaire, supporte le MFA (exigence HDS), et s'intègre dans la stratégie SSO d'entreprise. Si l'entreprise ne dispose pas d'IdP, **Keycloak** peut être déployé sur les VMs d'infrastructure Kayobe (conteneurisé) et fédéré avec AD via LDAP.

**Matrice de mapping recommandée** :

| Groupe AD | Domaine Keystone | Projet(s) | Rôle(s) |
|---|---|---|---|
| `GG_Cloud_Platform_Admins` | Default | tous | `admin` |
| `GG_Cloud_Projet_<X>_Admin` | Default | `projet-<X>` | `admin` |
| `GG_Cloud_Projet_<X>_Member` | Default | `projet-<X>` | `member` |
| `GG_Cloud_Projet_<X>_Reader` | Default | `projet-<X>` | `reader` |
| `GG_Cloud_Network_Admins` | Default | `shared-network` | `admin` |
| `GG_Cloud_Billing_Viewers` | Default | tous | `reader` (CloudKitty) |

### 1.4 Synchronisation et cycle de vie

La synchronisation des identités doit couvrir les cas suivants :

| Événement AD | Action Keystone | Mécanisme |
|---|---|---|
| Création d'utilisateur dans un groupe cloud | Accès automatique au projet mappé | Mapping OIDC dynamique (à la connexion) |
| Suppression du groupe cloud | Perte d'accès immédiate | Token expiry (1h par défaut) + re-auth |
| Désactivation du compte AD | Échec d'authentification IdP → pas de token Keystone | Natif via l'IdP |
| Mutation inter-équipe | Changement de groupe AD → nouveau mapping | Dynamique à chaque reconnexion |
| Départ de l'entreprise | Suppression AD → aucune assertion possible | Automatique |

**Point d'attention** : Les tokens Keystone en cours de validité restent actifs jusqu'à expiration (par défaut 1h). Pour une révocation immédiate en cas de départ, configurer `[token] expiration = 3600` et implémenter un webhook IdP → Keystone pour la révocation de tokens (`POST /v3/auth/tokens` avec le header `X-Subject-Token`).

---

## 2. Intégration réseau SI

### 2.1 Contexte

Le cloud privé OpenStack doit s'interconnecter avec le réseau d'entreprise existant pour permettre :

- L'accès des utilisateurs aux APIs et à Horizon
- La communication des VMs cloud avec les systèmes legacy (BDD, ERP, middleware)
- L'accès Internet des VMs via le proxy d'entreprise
- La conformité avec la politique de sécurité réseau (segmentation, firewall, IDS/IPS)

### 2.2 Architecture réseau d'interconnexion

```
                          ┌──────────────────────────────────────┐
                          │         Réseau corporate             │
                          │   (10.0.0.0/8, OSPF/EIGRP interne)  │
                          └──────────┬───────────────────────────┘
                                     │
                              ┌──────┴──────┐
                              │  Firewall   │
                              │  corporate  │
                              │ (Palo Alto, │
                              │  Fortinet)  │
                              └──────┬──────┘
                                     │
                           Zone DMZ Cloud (VLAN 120)
                              ┌──────┴──────┐
                              │  API GW /   │
                              │  HAProxy    │
                              │  externe    │
                              │ (VIP ext.)  │
                              └──────┬──────┘
                                     │
                     ┌───────────────┼───────────────┐
                     │               │               │
              ┌──────┴──────┐ ┌──────┴──────┐ ┌──────┴──────┐
              │ Controller  │ │ Controller  │ │ Controller  │
              │ 01          │ │ 02          │ │ 03          │
              └─────────────┘ └─────────────┘ └─────────────┘
                     │               │               │
              ┌──────┴───────────────┴───────────────┴──────┐
              │              Fabric leaf-spine               │
              │         (réseaux internes cloud)             │
              └─────────────────────────────────────────────┘
                     │               │               │
              ┌──────┴──────┐ ┌──────┴──────┐ ┌──────┴──────┐
              │ Compute     │ │ Compute     │ │ Ceph OSD    │
              │ nodes       │ │ nodes       │ │ nodes       │
              └─────────────┘ └─────────────┘ └─────────────┘
```

### 2.3 BGP Peering avec le réseau corporate

L'utilisation de **BGP** entre le fabric leaf-spine OpenStack et le routeur/firewall corporate permet l'annonce dynamique des réseaux de floating IP et des provider networks vers le SI.

**Configuration type (spine switches)** :

```
# Spine-01 (Cumulus Linux / SONiC / Arista EOS)
router bgp 65100
  bgp router-id 10.255.0.1
  neighbor 10.255.0.254 remote-as 65000      # AS du réseau corporate
  neighbor 10.255.0.254 description CORE-ROUTER-CORP
  neighbor 10.255.0.254 password {{ vault_bgp_password }}
  !
  address-family ipv4 unicast
    network 172.16.100.0/24    # Pool floating IP
    network 172.16.200.0/22    # Provider networks tenants
    neighbor 10.255.0.254 route-map EXPORT-TO-CORP out
    neighbor 10.255.0.254 route-map IMPORT-FROM-CORP in
  exit-address-family

route-map EXPORT-TO-CORP permit 10
  match ip address prefix-list CLOUD-PREFIXES
  set community 65000:100

route-map IMPORT-FROM-CORP permit 10
  match ip address prefix-list CORP-PREFIXES
  set local-preference 200

ip prefix-list CLOUD-PREFIXES seq 10 permit 172.16.100.0/24
ip prefix-list CLOUD-PREFIXES seq 20 permit 172.16.200.0/22
ip prefix-list CORP-PREFIXES seq 10 permit 10.0.0.0/8
```

**Points d'attention** :
- Utiliser des **AS privés** (64512-65534) pour le fabric cloud et peerer avec l'AS corporate
- Filtrage strict des préfixes annoncés (prefix-list) pour éviter les fuites de routes internes cloud
- Authentification MD5 sur les sessions BGP
- BFD (Bidirectional Forwarding Detection) pour la détection rapide de panne des peerings (<1s)

### 2.4 VPN et accès distant

Pour les cas d'usage nécessitant un accès chiffré au cloud privé depuis l'extérieur (télétravail, sites distants, PRA inter-sites) :

| Cas d'usage | Solution | Configuration |
|---|---|---|
| **Admin distant** | VPN IPsec site-to-site corporate (existant) | Accès via le VPN corporate → réseau API externe |
| **PRA inter-sites** | WireGuard / IPsec entre les 2 sites | Tunnel dédié sur le lien inter-sites pour la réplication Ceph RBD mirror |
| **Tenant VPN** | Neutron VPNaaS (limité avec OVN) ou appliance VPN dans une VM tenant | VM pfSense/OPNsense dans le projet tenant |
| **API externe** | Pas de VPN — HTTPS via API Gateway avec mTLS | Cf. section 7 (API Gateway) |

**Note OVN** : OVN ne supporte pas nativement VPNaaS. Si des VPN tenant-to-site sont requis, déployer une appliance virtuelle (VM pfSense, StrongSwan) dans le réseau du tenant, ou utiliser un concentrateur VPN matériel en amont.

### 2.5 Proxy d'entreprise

Les VMs des tenants doivent accéder à Internet via le proxy HTTP/HTTPS de l'entreprise (obligation de traçabilité et filtrage URL). Configuration par injection dans les VMs via :

- **Cloud-init** (metadata service) : injection des variables `http_proxy`, `https_proxy`, `no_proxy` dans `/etc/environment` de chaque VM via un template cloud-init au niveau du projet.
- **Proxy transparent** : Le firewall corporate intercepte le trafic HTTP/HTTPS sortant — aucune configuration VM nécessaire mais impose un certificat CA proxy dans les VMs (interception TLS).
- **PAC file** : Distribution d'un fichier PAC (Proxy Auto-Configuration) via DHCP option 252 ou DNS WPAD.

**Configuration cloud-init type** :

```yaml
#cloud-config
write_files:
  - path: /etc/environment
    append: true
    content: |
      http_proxy=http://proxy.corp.example.com:8080
      https_proxy=http://proxy.corp.example.com:8080
      no_proxy=localhost,127.0.0.1,10.0.0.0/8,172.16.0.0/12,.corp.example.com
```

### 2.6 Segmentation et zones de sécurité

L'intégration réseau doit respecter le modèle de zones de sécurité de l'entreprise :

| Zone | Réseaux | Accès autorisé | Firewall rules |
|---|---|---|---|
| **Cloud Management** | VLAN 100, 110 (mgmt, API interne) | Admins cloud uniquement | Drop tout sauf SSH, API internes depuis bastion |
| **Cloud DMZ** | VLAN 120 (API externe, Horizon) | Réseau corporate | HTTPS (443) uniquement, WAF en frontal |
| **Cloud Tenant** | VLAN 200-299 (provider networks) | Inter-tenant via security groups OVN | Isolation par défaut, deny-all |
| **Cloud Storage** | VLAN 140, 141 (Ceph) | Nœuds cloud uniquement | Aucun accès externe, trafic intra-cluster |
| **Cloud Backup/PRA** | Tunnel inter-sites | Réplication Ceph uniquement | IPsec/WireGuard, ports Ceph (6789, 3300, 6800-7300) |

---

## 3. Intégration DNS / DHCP

### 3.1 DNS corporate et split-horizon

Le cloud privé doit s'intégrer avec l'infrastructure DNS de l'entreprise pour :

- Résoudre les noms des services OpenStack (APIs, Horizon) depuis le réseau corporate
- Permettre aux VMs cloud de résoudre les noms corporate (intranet, BDD, services internes)
- Fournir un DNS interne pour les VMs tenant (via Neutron/OVN)

**Architecture DNS split-horizon** :

```
┌──────────────────────────────────────────────────────────────┐
│                    DNS Corporate                              │
│              (Windows DNS / BIND)                              │
│         Zone: corp.example.com                                │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ Delegation:                                              │  │
│  │   cloud.corp.example.com  → NS cloud-dns01/02/03        │  │
│  │   100.16.172.in-addr.arpa → NS cloud-dns01/02/03        │  │
│  └─────────────────────────────────────────────────────────┘  │
└──────────────────────────────┬────────────────────────────────┘
                               │ delegation
                               ▼
┌──────────────────────────────────────────────────────────────┐
│                    DNS Cloud interne                           │
│            (Designate ou BIND sur infra VMs)                  │
│         Zone: cloud.corp.example.com                          │
│                                                               │
│  Enregistrements :                                            │
│    api.cloud.corp.example.com      → 172.16.0.10 (VIP ext.)  │
│    horizon.cloud.corp.example.com  → 172.16.0.10 (VIP ext.)  │
│    identity.cloud.corp.example.com → 172.16.0.10 (VIP ext.)  │
│    *.tenant1.cloud.corp.example.com → Designate managed       │
│                                                               │
│  Forwarders (résolution corp) :                               │
│    corp.example.com → 10.0.0.53, 10.0.0.54 (DNS corporate)   │
└──────────────────────────────────────────────────────────────┘
```

### 3.2 Designate (DNS-as-a-Service)

**Designate** est le service OpenStack de DNS-as-a-Service. Il permet aux tenants de gérer leurs propres zones DNS via l'API OpenStack. L'intégration avec le DNS corporate se fait par délégation de zone.

**Configuration Kolla-Ansible** :

```yaml
# globals.yml
enable_designate: "yes"
designate_backend: "bind9"           # ou "pdns4" (PowerDNS)
designate_ns_records:
  - "cloud-dns01.cloud.corp.example.com"
  - "cloud-dns02.cloud.corp.example.com"

# designate.conf override
[service:central]
managed_resource_tenant_id = <service-project-id>

[service:sink]
# Auto-création d'enregistrements DNS lors du provisioning de VMs
enabled_notification_handlers = nova_fixed, neutron_floatingip

[handler:nova_fixed]
zone_id = <zone-id-cloud.corp.example.com>
formatv4 = '%(hostname)s.%(project)s.cloud.corp.example.com'

[handler:neutron_floatingip]
zone_id = <zone-id-cloud.corp.example.com>
formatv4 = '%(octet0)s-%(octet1)s-%(octet2)s-%(octet3)s.cloud.corp.example.com'
```

**Cas d'usage Designate** :

| Fonctionnalité | Description | Bénéfice SI |
|---|---|---|
| **Auto-DNS VMs** | Création automatique d'enregistrements A/PTR lors du boot d'une VM | Les VMs sont immédiatement résolvables par nom depuis le réseau corporate |
| **Zones tenant** | Chaque projet peut créer des sous-zones DNS (ex : `app1.projet-x.cloud.corp.example.com`) | Self-service DNS pour les équipes applicatives |
| **Record sets** | Gestion de CNAME, MX, SRV, TXT via l'API | Intégration avec les outils applicatifs (service discovery, Let's Encrypt DNS challenge) |
| **Reverse DNS** | Zones PTR gérées automatiquement | Conformité pour les services mail et la traçabilité |

### 3.3 DHCP

Le DHCP pour les VMs est géré nativement par OVN (le DHCP responder est intégré dans ovn-controller sur chaque hyperviseur). Il n'y a **pas d'intégration avec le DHCP corporate** pour les réseaux overlay — ceux-ci sont entièrement gérés par OpenStack/OVN.

Pour les **provider networks** (réseaux plats/VLAN connectés directement au réseau corporate), deux options :

| Option | Description | Recommandation |
|---|---|---|
| DHCP OVN (par défaut) | OVN fournit le DHCP sur les ports Neutron, même en provider network | Recommandé — évite les conflits avec le DHCP corporate |
| DHCP corporate | Désactiver le DHCP OVN sur le subnet provider et laisser le DHCP corporate répondre | Possible si la coexistence est maîtrisée — risque de conflit |

**Recommandation** : Laisser OVN gérer le DHCP pour tous les réseaux Neutron (overlay et provider). Pour les provider networks, définir les plages d'allocation dans Neutron pour éviter les chevauchements avec le DHCP corporate.

---

## 4. Intégration monitoring SI

### 4.1 Architecture d'export des métriques

La stack de monitoring interne (Prometheus + Grafana + OpenSearch, native Kayobe) doit s'intégrer avec les outils de supervision existants du SI : SIEM, Zabbix, Nagios, SNMP.

```
┌─────────────────────────────────────────────────────────────┐
│                     Cloud OpenStack                          │
│                                                              │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │Prometheus│  │ OpenSearch   │  │ node_exporter /       │   │
│  │          │  │ (logs)       │  │ ceph_exporter /       │   │
│  │          │  │              │  │ openstack-exporter    │   │
│  └────┬─────┘  └──────┬───────┘  └──────────────────────┘   │
│       │               │                                      │
│       │ remote_write   │ Logstash/Fluent output              │
│       │               │                                      │
└───────┼───────────────┼──────────────────────────────────────┘
        │               │
        ▼               ▼
┌───────────────────────────────────────────────────────────────┐
│                     SI existant                               │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ SIEM         │  │ Zabbix /     │  │ Nagios /         │    │
│  │ (Splunk,     │  │ Centreon     │  │ Centreon         │    │
│  │  QRadar,     │  │              │  │                  │    │
│  │  Elastic     │  │              │  │                  │    │
│  │  Security)   │  │              │  │                  │    │
│  └──────────────┘  └──────────────┘  └──────────────────┘    │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐                          │
│  │ SNMP Manager │  │ ServiceNow / │                          │
│  │ (NMS)        │  │ ITSM         │                          │
│  └──────────────┘  └──────────────┘                          │
└───────────────────────────────────────────────────────────────┘
```

### 4.2 Export vers le SIEM

L'export des logs et événements de sécurité vers le SIEM d'entreprise est une **exigence HDS/ISO 27001**. Les événements suivants doivent être routés :

| Source | Type d'événement | Format | Transport |
|---|---|---|---|
| Keystone | Authentification (succès/échec), création/suppression de projets/utilisateurs | JSON (audit middleware) | Syslog (RFC 5424) ou Kafka → SIEM |
| Nova | Création/suppression/migration de VMs, actions admin | Notifications AMQP → OpenSearch → SIEM | Syslog ou API SIEM |
| Neutron/OVN | Modification de security groups, création de réseaux/ports | Notifications AMQP | Syslog |
| Ceph | Alertes cluster (OSD down, PG degraded, nearfull) | Prometheus alertes → webhook | Webhook → SIEM API |
| OS hôtes | Auditd (accès root, sudo), SELinux denials | Auditd logs → OpenSearch → SIEM | Syslog |
| Vault | Accès aux secrets, émission de certificats | Audit log Vault | Syslog socket ou fichier → Fluent |

**Configuration d'export (OpenSearch → SIEM)** :

```yaml
# Pipeline OpenSearch Logstash / Data Prepper
output:
  - type: syslog
    host: siem.corp.example.com
    port: 514
    protocol: tcp
    tls: true
    ca_cert: /etc/pki/tls/certs/corp-ca.pem
    facility: local6
    severity: informational
    filter:
      - index: "keystone-*"
      - index: "nova-*"
      - index: "auditd-*"
      - index: "vault-*"
```

### 4.3 Intégration Zabbix / Centreon

Si le SI utilise **Zabbix** ou **Centreon** pour la supervision d'infrastructure, l'intégration se fait par :

| Méthode | Description | Configuration |
|---|---|---|
| **Zabbix Agent 2** | Agent installé sur chaque nœud OpenStack (via Kayobe custom playbook) | Template Zabbix pour Linux, Docker, OpenStack. Remontée CPU, RAM, disque, services Docker. |
| **Zabbix Prometheus integration** | Zabbix interroge le endpoint `/metrics` de Prometheus ou les exporters directement | `zabbix_export_prometheus: true`, item type HTTP Agent ciblant `http://prometheus:9090/api/v1/query` |
| **Zabbix SNMP** | Export SNMP v3 depuis les switches leaf-spine vers Zabbix | SNMP trap receiver Zabbix pour les événements réseau (link down, fan failure) |
| **Centreon Plugin Pack** | Plugins Centreon pour OpenStack (Nova, Cinder, Neutron) via l'API | Plugin Pack `cloud-openstack` — requiert un compte de service Keystone |

**Playbook Kayobe custom pour Zabbix Agent 2** :

```yaml
# etc/kayobe/ansible/custom-playbooks/zabbix-agent.yml
- name: Install Zabbix Agent 2 on all overcloud hosts
  hosts: overcloud
  become: true
  tasks:
    - name: Install Zabbix repository
      yum:
        name: "https://repo.zabbix.com/zabbix/7.0/rocky/9/x86_64/zabbix-release-latest-7.0.el9.noarch.rpm"
        state: present
        disable_gpg_check: true

    - name: Install Zabbix Agent 2
      yum:
        name: zabbix-agent2
        state: present

    - name: Configure Zabbix Agent 2
      template:
        src: zabbix_agent2.conf.j2
        dest: /etc/zabbix/zabbix_agent2.conf
      notify: Restart Zabbix Agent 2

    - name: Enable and start Zabbix Agent 2
      systemd:
        name: zabbix-agent2
        enabled: true
        state: started

  handlers:
    - name: Restart Zabbix Agent 2
      systemd:
        name: zabbix-agent2
        state: restarted
```

### 4.4 SNMP

L'export SNMP est pertinent pour deux composants :

1. **Switches réseau (leaf-spine)** : SNMP v3 natif, traps vers le NMS corporate pour les alertes matérielles (interface down, alimentation, température).
2. **Serveurs physiques (IPMI/iLO/iDRAC)** : Alertes matérielles (disque, ventilateur, température) via SNMP traps ou Redfish API.

**SNMP pour les services OpenStack** : Non recommandé. Les APIs REST et les exporters Prometheus sont plus riches et plus maintenables que les MIBs SNMP OpenStack (peu maintenus). Utiliser Prometheus comme hub de métriques et exporter vers Zabbix/Centreon via l'intégration Prometheus décrite ci-dessus.

### 4.5 Alerting et escalade

L'intégration avec l'ITSM (ServiceNow, iTop, GLPI) pour la création automatique d'incidents :

```yaml
# Alertmanager configuration
route:
  receiver: 'corp-itsm'
  group_by: ['alertname', 'severity']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - match:
        severity: critical
      receiver: 'corp-itsm-p1'
    - match:
        severity: warning
      receiver: 'corp-itsm-p3'

receivers:
  - name: 'corp-itsm-p1'
    webhook_configs:
      - url: 'https://itsm.corp.example.com/api/now/table/incident'
        http_config:
          basic_auth:
            username: 'svc-openstack-alerting'
            password_file: /etc/alertmanager/secrets/itsm-password
        send_resolved: true
  - name: 'corp-itsm-p3'
    email_configs:
      - to: 'cloud-ops@corp.example.com'
        smarthost: 'smtp.corp.example.com:587'
```

---

## 5. Intégration CI/CD

### 5.1 Pipeline de déploiement applicatif sur OpenStack

L'intégration CI/CD permet aux équipes applicatives de déployer leurs applications sur le cloud privé via des pipelines automatisés.

**Architecture CI/CD cible** :

```
┌──────────┐     ┌──────────────┐     ┌──────────────────┐     ┌──────────────┐
│ Développ.│     │  GitLab /    │     │  Pipeline CI/CD  │     │  OpenStack   │
│ (git push│────→│  GitHub      │────→│  (GitLab Runner, │────→│  (Terraform  │
│  )       │     │  Enterprise  │     │   Jenkins, Argo) │     │   provider)  │
└──────────┘     └──────────────┘     └────────┬─────────┘     └──────────────┘
                                               │
                                      ┌────────┴─────────┐
                                      │  Artefacts        │
                                      │  (images Glance,  │
                                      │   Heat stacks,    │
                                      │   Terraform state)│
                                      └──────────────────┘
```

### 5.2 Terraform Provider OpenStack

**Terraform** est l'outil d'IaC de référence pour le provisioning de ressources OpenStack. Le provider `openstack` (maintenu par la communauté) couvre l'intégralité des APIs.

**Configuration du provider** :

```hcl
# providers.tf
terraform {
  required_providers {
    openstack = {
      source  = "terraform-provider-openstack/openstack"
      version = "~> 3.0"
    }
  }

  backend "http" {
    address        = "https://gitlab.corp.example.com/api/v4/projects/42/terraform/state/infra-cloud"
    lock_address   = "https://gitlab.corp.example.com/api/v4/projects/42/terraform/state/infra-cloud/lock"
    unlock_address = "https://gitlab.corp.example.com/api/v4/projects/42/terraform/state/infra-cloud/lock"
  }
}

provider "openstack" {
  auth_url            = "https://api.cloud.corp.example.com:5000/v3"
  application_credential_id     = var.os_app_cred_id
  application_credential_secret = var.os_app_cred_secret
  region              = "RegionOne"
}
```

**Bonnes pratiques** :

| Pratique | Description |
|---|---|
| **Application Credentials** | Utiliser les application credentials Keystone (pas de login/mot de passe utilisateur) pour les pipelines CI/CD. Rotation trimestrielle. |
| **State management** | Stocker le state Terraform dans le backend GitLab (ou un bucket S3 Ceph RGW) — jamais en local |
| **Modules réutilisables** | Créer des modules Terraform internes pour les patterns récurrents (VM + volume + security group + floating IP) |
| **Policy-as-Code** | Utiliser Open Policy Agent (OPA) ou Sentinel pour valider les plans Terraform avant apply (quotas, naming conventions, security groups obligatoires) |

### 5.3 GitOps avec Flux / ArgoCD (optionnel)

Pour les équipes pratiquant le GitOps, le déploiement d'applications sur les VMs OpenStack peut être piloté par un opérateur GitOps :

- **Flux CD** ou **ArgoCD** pour les workloads Kubernetes (si un cluster K8s tourne sur les VMs OpenStack)
- **Ansible + AWX/AAP** pour le configuration management des VMs (application des playbooks Ansible depuis un dépôt Git)
- **Atlantis** pour le GitOps Terraform (exécution automatique de `terraform plan` sur les MR, `apply` après approbation)

### 5.4 Intégration avec le pipeline CI existant

| Outil CI existant | Méthode d'intégration | Configuration |
|---|---|---|
| **GitLab CI** | Stage `deploy` avec runner Docker + CLI OpenStack + Terraform | Variables CI/CD pour les credentials (application credentials) stockées dans GitLab Variables (masked, protected) |
| **Jenkins** | Plugin OpenStack Cloud + Pipeline Terraform | Credentials stockées dans Jenkins Credentials Store (type Secret Text) |
| **Azure DevOps** | Task `TerraformCLI@0` + Service Connection OpenStack | Service Connection custom via application credentials |
| **GitHub Actions** | Action `hashicorp/setup-terraform` + env vars | Secrets GitHub pour les credentials |

**Pipeline type (GitLab CI)** :

```yaml
# .gitlab-ci.yml
stages:
  - validate
  - plan
  - apply

variables:
  TF_ROOT: ${CI_PROJECT_DIR}/infra

.terraform-base:
  image: hashicorp/terraform:1.9
  before_script:
    - cd ${TF_ROOT}
    - terraform init

validate:
  extends: .terraform-base
  stage: validate
  script:
    - terraform validate
    - terraform fmt -check

plan:
  extends: .terraform-base
  stage: plan
  script:
    - terraform plan -out=tfplan
  artifacts:
    paths:
      - ${TF_ROOT}/tfplan

apply:
  extends: .terraform-base
  stage: apply
  script:
    - terraform apply -auto-approve tfplan
  dependencies:
    - plan
  when: manual  # Approbation manuelle avant apply en production
  only:
    - main
```

### 5.5 Images machine (Packer)

**Packer** (HashiCorp) permet de construire des images OS (Glance) standardisées et hardened dans le pipeline CI :

```hcl
# rocky9-base.pkr.hcl
source "openstack" "rocky9" {
  identity_endpoint   = "https://api.cloud.corp.example.com:5000/v3"
  application_credential_id     = var.os_app_cred_id
  application_credential_secret = var.os_app_cred_secret
  region       = "RegionOne"
  image_name   = "rocky9-hardened-${formatdate("YYYYMMDD", timestamp())}"
  source_image = "rocky9-minimal"
  flavor       = "m1.medium"
  networks     = ["build-network"]
  ssh_username = "rocky"
}

build {
  sources = ["source.openstack.rocky9"]

  provisioner "ansible" {
    playbook_file = "ansible/hardening.yml"
  }

  post-processor "manifest" {
    output = "manifest.json"
  }
}
```

---

## 6. Intégration backup SI

### 6.1 Stratégie de backup multi-couches

L'intégration avec les outils de backup d'entreprise complète la protection native Ceph (réplication ×3) et les sauvegardes Kolla-Ansible (mariabackup).

```
┌───────────────────────────────────────────────────────────────┐
│                    Couche 1 — Protection Ceph native           │
│  Réplication ×3, auto-healing, RBD mirroring (PRA)            │
└───────────────────────────────────────────────────────────────┘
                              │
┌───────────────────────────────────────────────────────────────┐
│                    Couche 2 — Backup OpenStack natif           │
│  Cinder backup → pool backups Ceph                            │
│  MariaDB mariabackup (cron quotidien)                         │
│  Vault snapshot (Raft) quotidien                              │
│  Git (configuration Kayobe)                                   │
└───────────────────────────────────────────────────────────────┘
                              │
┌───────────────────────────────────────────────────────────────┐
│                    Couche 3 — Backup enterprise (externalisation)│
│  Veeam / Commvault / Rubrik → externalisation off-site        │
│  Rétention longue durée (conformité HDS : 1-10 ans)           │
└───────────────────────────────────────────────────────────────┘
```

### 6.2 Intégration Veeam

**Veeam Backup & Replication** supporte OpenStack via le **Veeam Backup for OpenStack** (module dédié). Il s'intègre nativement avec les APIs Cinder et Keystone.

**Architecture** :

```
┌──────────────────┐      API Keystone/Cinder     ┌──────────────┐
│ Veeam Backup     │ ─────────────────────────→    │ OpenStack    │
│ for OpenStack    │      RBD snapshot             │ (Cinder,     │
│ (VM dédiée dans  │ ←─────────────────────────    │  Glance)     │
│  le cloud)       │                               │              │
└───────┬──────────┘                               └──────────────┘
        │
        │ Backup copy job
        ▼
┌──────────────────┐
│ Veeam Backup     │
│ & Replication    │
│ Server           │
│ (infrastructure  │
│  corporate)      │
└───────┬──────────┘
        │
        ▼
┌──────────────────┐
│ Repository       │
│ (NAS, tape,      │
│  object storage) │
└──────────────────┘
```

**Fonctionnalités** :

| Fonctionnalité | Description |
|---|---|
| **Snapshot-based backup** | Snapshots RBD Ceph (quasi-instantanés, no I/O impact) |
| **Incremental backup** | Seulement les blocs modifiés depuis le dernier snapshot (CBT - Changed Block Tracking via RBD diff) |
| **Application-aware** | Quiescing des applications dans la VM (VSS Windows, fsfreeze Linux) via QEMU guest agent |
| **Restore granulaire** | Restauration de fichiers individuels, disques, ou VM complète |
| **Backup copy** | Copie des backups vers le repository Veeam corporate (externalisation off-site) |
| **Rétention** | Politiques GFS (Grandfather-Father-Son) pour la rétention longue durée |

### 6.3 Intégration Commvault

**Commvault** supporte OpenStack via le **Commvault IntelliSnap** pour les snapshots Cinder/Ceph et le **Commvault Virtual Server Agent** pour la protection des VMs.

**Configuration** :

- Déployer un **MediaAgent Commvault** en tant que VM dans le cloud OpenStack
- Configurer un **hypervisor client** de type OpenStack dans la console Commvault (API endpoint Keystone + credentials)
- Activer **IntelliSnap** pour les backups basés sur les snapshots Ceph RBD (nécessite le driver Cinder RBD)
- Configurer les **storage policies** pour l'externalisation vers le repository Commvault corporate

### 6.4 Politiques de snapshot

Indépendamment de l'outil de backup enterprise, des **snapshot policies** Ceph/Cinder doivent être définies :

| Type de donnée | Fréquence snapshot | Rétention | Outil |
|---|---|---|---|
| Volumes Cinder (production) | Toutes les 4h | 7 jours (42 snapshots) | Cinder scheduled snapshots (via cron + API) ou Mistral workflow |
| Volumes Cinder (critique/BDD) | Toutes les heures | 3 jours (72 snapshots) | Cron + `openstack volume snapshot create` |
| Images Glance (golden images) | À chaque build Packer | 5 versions | Pipeline CI/CD (tag + cleanup) |
| MariaDB (control plane) | Toutes les 6h | 14 jours | `kolla-ansible mariadb_backup` (cron) |
| Vault (secrets) | Quotidien | 30 jours | `vault operator raft snapshot save` (cron) |
| Configuration Kayobe | Chaque commit | Illimité (Git) | Git push → GitLab/GitHub |

**Script cron de snapshot automatisé** :

```bash
#!/bin/bash
# /etc/cron.d/cinder-snapshot.sh
# Exécuté par le service OpenStack (application credential)
export OS_AUTH_TYPE=v3applicationcredential
export OS_AUTH_URL=https://api.cloud.corp.example.com:5000/v3
export OS_APPLICATION_CREDENTIAL_ID="..."
export OS_APPLICATION_CREDENTIAL_SECRET="..."

DATE=$(date +%Y%m%d-%H%M)

# Snapshot de tous les volumes avec le tag "backup=enabled"
for VOL_ID in $(openstack volume list --status in-use -f value -c ID --tag backup=enabled); do
  openstack volume snapshot create \
    --volume "$VOL_ID" \
    --description "auto-snapshot-${DATE}" \
    "snap-${VOL_ID:0:8}-${DATE}"
done

# Cleanup des snapshots > 7 jours
CUTOFF=$(date -d "-7 days" +%Y-%m-%dT%H:%M:%S)
for SNAP_ID in $(openstack volume snapshot list --status available -f value -c ID \
  | xargs -I{} openstack volume snapshot show {} -f value -c created_at -c id \
  | awk -v cutoff="$CUTOFF" '$1 < cutoff {print $2}'); do
  openstack volume snapshot delete "$SNAP_ID"
done
```

---

## 7. API Gateway

### 7.1 Exposition des APIs OpenStack

Les APIs OpenStack doivent être exposées au réseau corporate de manière sécurisée. HAProxy (déjà déployé par Kolla-Ansible) assure le load balancing interne, mais un **API Gateway** en frontal ajoute des fonctionnalités enterprise :

```
┌────────────┐      HTTPS       ┌──────────────┐      HTTPS      ┌───────────────┐
│ Clients    │ ───────────────→ │  API Gateway │ ──────────────→  │  HAProxy      │
│ (Terraform,│                  │  (Kong,      │                  │  interne      │
│  CLI, SDK, │                  │   APISIX,    │                  │  (VIP ext.)   │
│  Horizon)  │                  │   Nginx+)    │                  │               │
└────────────┘                  └──────┬───────┘                  └───────────────┘
                                       │
                                       │ Fonctions :
                                       │ • Rate limiting
                                       │ • Authentication proxy (mTLS, OAuth2)
                                       │ • Request logging (audit HDS)
                                       │ • WAF (OWASP CRS)
                                       │ • API versioning / routing
                                       │ • IP whitelisting
```

### 7.2 Fonctionnalités de l'API Gateway

| Fonctionnalité | Description | Configuration type |
|---|---|---|
| **Rate limiting** | Limitation du nombre de requêtes par client/projet/IP pour protéger le control plane | 100 req/s par projet, 1000 req/s global. Burst de 200 req autorisé. |
| **mTLS (mutual TLS)** | Authentification par certificat client pour les appels API machine-to-machine (Terraform, pipelines) | CA interne Vault émet les certificats clients. Vérification par l'API GW. |
| **WAF** | Protection contre les attaques OWASP Top 10 (injection SQL dans les paramètres API, XSS dans les noms de ressources) | ModSecurity avec OWASP Core Rule Set (CRS) |
| **Audit logging** | Log de chaque appel API (source IP, méthode, URI, code retour, durée) pour la conformité HDS | Format JSON structuré → OpenSearch → SIEM |
| **IP whitelisting** | Restriction des IPs sources autorisées à appeler les APIs (plages corporate uniquement) | ACL par subnet corporate (10.0.0.0/8) |
| **CORS** | Configuration Cross-Origin Resource Sharing pour Horizon et les interfaces web custom | `Access-Control-Allow-Origin: https://horizon.cloud.corp.example.com` |

### 7.3 Options d'implémentation

| Option | Description | Recommandation |
|---|---|---|
| **HAProxy externe Kolla (natif)** | Utiliser le HAProxy externe déjà déployé par Kolla-Ansible avec ajout de rate-limiting (stick-tables) et logging | Suffisant pour un premier déploiement. Pas de WAF. |
| **Nginx reverse proxy** | Nginx en frontal avec les modules `ngx_http_limit_req`, `ngx_http_auth_request`, et ModSecurity | Bon compromis fonctionnalités/complexité. Déployable en VM infra Kayobe. |
| **Kong Gateway** | API Gateway full-featured (rate limiting, OAuth2, mTLS, logging, analytics). Version OSS ou Enterprise. | Si l'entreprise standardise sur Kong pour toutes ses APIs. |
| **Apache APISIX** | Alternative open source à Kong, performante (basée sur OpenResty/Nginx). | Si l'entreprise n'a pas de standard API GW existant. |

**Recommandation** : Pour un premier déploiement, utiliser le **HAProxy externe Kolla-Ansible** avec configuration de stick-tables pour le rate-limiting et activation du logging détaillé. Évoluer vers Nginx + ModSecurity ou Kong si les exigences WAF et mTLS se précisent.

**Configuration HAProxy rate-limiting** :

```
# haproxy.cfg override (via kolla config)
frontend openstack_api_external
    bind 172.16.0.10:5000 ssl crt /etc/haproxy/certs/api.pem
    # Rate limiting : 100 req/10s par source IP
    stick-table type ip size 100k expire 10s store http_req_rate(10s)
    http-request track-sc0 src
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 100 }
    # Logging
    http-request capture req.hdr(X-Auth-Token) len 32
    log-format "%ci:%cp [%t] %ft %b/%s %Tq/%Tw/%Tc/%Tr/%Tt %ST %B %CC %CS %tsc %ac/%fc/%bc/%sc/%rc %sq/%bq %hr %hs %{+Q}r"
    default_backend keystone_api
```

---

## 8. Flux inter-systèmes

### 8.1 Diagramme de flux global

Le diagramme suivant représente l'ensemble des flux entre le cloud OpenStack et les briques SI existantes :

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│                          CLOUD PRIVÉ OPENSTACK                          │
│                                                                         │
│   ┌───────────┐  ┌───────────┐  ┌──────────┐  ┌──────────┐            │
│   │ Keystone  │  │ Nova /    │  │ Cinder / │  │ Neutron /│            │
│   │           │  │ Compute   │  │ Ceph     │  │ OVN     │            │
│   └─────┬─────┘  └─────┬─────┘  └─────┬────┘  └────┬─────┘            │
│         │              │              │             │                   │
│   ┌─────┴─────┐  ┌─────┴─────┐  ┌─────┴────┐  ┌────┴─────┐           │
│   │ Designate │  │ Barbican/ │  │ Prometheus│  │ OpenSearch│           │
│   │ (DNS)     │  │ Vault     │  │ /Grafana  │  │ (logs)   │           │
│   └─────┬─────┘  └─────┬─────┘  └─────┬────┘  └────┬─────┘           │
│         │              │              │             │                   │
└─────────┼──────────────┼──────────────┼─────────────┼───────────────────┘
          │              │              │             │
          │              │              │             │
    ┌─────┴─────┐  ┌─────┴─────┐  ┌─────┴────┐  ┌────┴──────┐
    │           │  │           │  │          │  │           │
    ▼           ▼  ▼           ▼  ▼          ▼  ▼           ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│  DNS   │ │ Active │ │  PKI   │ │ Zabbix/│ │  SIEM  │ │  ITSM  │
│ Corp.  │ │ Direct.│ │ Corp.  │ │Centreon│ │(Splunk,│ │(Service│
│(BIND/  │ │ / IdP  │ │(subCA) │ │        │ │QRadar) │ │ Now)   │
│Windows)│ │(ADFS/  │ │        │ │        │ │        │ │        │
│        │ │Keycloak│ │        │ │        │ │        │ │        │
└────────┘ └────────┘ └────────┘ └────────┘ └────────┘ └────────┘
    ▲           ▲                     ▲           ▲
    │           │                     │           │
    │      ┌────┴─────┐         ┌────┴────┐      │
    │      │ CI/CD    │         │ Backup  │      │
    │      │ (GitLab, │         │ (Veeam, │      │
    │      │ Jenkins) │         │Commvault│      │
    │      └──────────┘         └─────────┘      │
    │                                             │
    └──────────── Réseau corporate ───────────────┘
                (BGP peering, firewall)
```

### 8.2 Matrice des flux détaillée

| # | Source | Destination | Protocole | Port(s) | Direction | Description | Criticité |
|---|---|---|---|---|---|---|---|
| F01 | Keystone | IdP corporate (ADFS/Keycloak) | HTTPS (OIDC/SAML) | 443 | Sortant | Fédération d'identité, redirection SSO | Critique |
| F02 | IdP corporate | Keystone (SP callback) | HTTPS | 5000 | Entrant | Retour assertion SAML/OIDC token | Critique |
| F03 | IdP corporate | Active Directory | LDAPS | 636 | Interne corp | Résolution utilisateurs/groupes | Critique |
| F04 | Designate | DNS corporate | DNS (AXFR/IXFR, notify) | 53, 953 | Sortant | Délégation de zone, transfert | Élevée |
| F05 | VMs tenant | DNS corporate (via forwarder) | DNS | 53 | Sortant | Résolution noms corporate | Élevée |
| F06 | Spine switches | Routeur corporate | BGP | 179 | Bidirectionnel | Annonce des préfixes cloud, import routes corporate | Critique |
| F07 | OpenSearch | SIEM corporate | Syslog TLS / Kafka | 6514 / 9093 | Sortant | Export logs sécurité et audit | Critique (HDS) |
| F08 | Alertmanager | ITSM (ServiceNow) | HTTPS (webhook) | 443 | Sortant | Création automatique d'incidents | Élevée |
| F09 | Prometheus | Zabbix Server | HTTP (Prometheus API) | 9090 | Entrant | Interrogation des métriques | Moyenne |
| F10 | Zabbix Agent | Zabbix Server corporate | TCP | 10051 | Sortant | Envoi des métriques serveurs | Moyenne |
| F11 | Nœuds cloud | NTP corporate | NTP | 123 | Sortant | Synchronisation horaire | Critique |
| F12 | Vault | PKI corporate (subCA) | HTTPS | 443 | Sortant | Chaînage de la CA Vault à la CA corporate | Élevée |
| F13 | CI/CD (GitLab Runner) | API OpenStack (VIP ext.) | HTTPS | 5000, 8774, 8776, 9696 | Entrant | Terraform provisioning, Packer build | Élevée |
| F14 | Veeam for OpenStack | API Cinder / RBD Ceph | HTTPS / Ceph (librados) | 8776 / 6789 | Interne cloud | Backup de volumes | Élevée |
| F15 | Veeam for OpenStack | Veeam B&R corporate | TCP (Veeam transport) | 2500-3300 | Sortant | Copie des backups vers le repository corporate | Élevée |
| F16 | VMs tenant | Proxy HTTP corporate | HTTP/HTTPS | 8080 | Sortant | Accès Internet filtré | Moyenne |
| F17 | Ceph primaire | Ceph secondaire (PRA) | Ceph RBD mirror | 6789, 3300, 6800-7300 | Sortant (IPsec) | Réplication PRA inter-sites | Critique |
| F18 | Utilisateurs corporate | Horizon / API externe | HTTPS | 443 | Entrant | Accès console cloud, API | Élevée |
| F19 | IPMI/iLO/iDRAC | NMS corporate | SNMP v3 (trap) | 162 | Sortant | Alertes matérielles serveurs | Moyenne |
| F20 | Switches leaf/spine | NMS corporate | SNMP v3 (trap) | 162 | Sortant | Alertes réseau physique | Moyenne |

### 8.3 Prérequis firewall

Les règles firewall corporate doivent autoriser les flux listés ci-dessus. Voici un récapitulatif par zone :

| Zone source | Zone destination | Flux autorisés | Justification |
|---|---|---|---|
| Cloud Management → Corporate Services | DNS, NTP, LDAPS, SIEM, ITSM, NMS, Proxy | F04, F05, F07, F08, F10, F11, F12, F16 | Services d'intégration SI |
| Corporate Users → Cloud DMZ | HTTPS (Horizon, APIs) | F18 | Accès utilisateurs |
| CI/CD → Cloud DMZ | HTTPS (APIs OpenStack) | F13 | Pipelines de déploiement |
| Cloud DMZ → Corporate IdP | HTTPS (OIDC/SAML) | F01, F02 | Fédération d'identité |
| Cloud Spine → Corporate Core | BGP | F06 | Routage dynamique |
| Cloud Backup → Corporate Backup | TCP (Veeam transport) | F15 | Externalisation des sauvegardes |
| Cloud PRA → Site DR | Ceph + IPsec | F17 | Réplication PRA |

---

## Synthèse des recommandations d'intégration

| # | Domaine d'intégration | Recommandation | Prérequis SI |
|---|---|---|---|
| 1 | Annuaire | **Fédération OIDC via Keycloak/ADFS** | IdP déployé et fédéré avec AD |
| 2 | Réseau | **BGP peering leaf-spine ↔ core corporate**, segmentation par zones | Configuration BGP sur le routeur corporate, règles firewall |
| 3 | DNS/DHCP | **Designate + délégation de zone** `cloud.corp.example.com` | Délégation NS dans le DNS corporate |
| 4 | Monitoring | **Export SIEM (syslog TLS)** + Zabbix Agent 2 + Alertmanager → ITSM | Endpoint SIEM, Zabbix Server accessible, webhook ITSM |
| 5 | CI/CD | **Terraform provider OpenStack** + Packer + GitLab CI | Application credentials Keystone, GitLab Runner avec accès API |
| 6 | Backup | **Veeam for OpenStack** + snapshot policies Cinder | Licence Veeam, repository corporate accessible |
| 7 | API Gateway | **HAProxy externe (natif Kolla)** avec rate-limiting, évolution vers Nginx+WAF | Configuration HAProxy override via Kolla |
| 8 | Flux inter-systèmes | **20 flux identifiés**, règles firewall à provisionner | Validation par l'équipe réseau/sécurité corporate |

### Ordre de mise en œuvre recommandé

```
Phase 1 — Prérequis (avant déploiement OpenStack)
  ├── BGP peering (réseau)
  ├── Délégation DNS
  ├── Règles firewall pour les 20 flux
  └── Déploiement Keycloak/IdP (si inexistant)

Phase 2 — Intégration day-1 (déploiement OpenStack)
  ├── Keystone federation OIDC
  ├── Designate + auto-DNS
  ├── Export syslog → SIEM
  ├── Zabbix Agent 2 sur tous les nœuds
  └── HAProxy rate-limiting

Phase 3 — Intégration day-2 (mise en production)
  ├── Terraform provider + pipelines CI/CD
  ├── Packer golden images
  ├── Veeam for OpenStack
  ├── Snapshot policies automatisées
  ├── Alertmanager → ITSM
  └── Formation équipes applicatives
```

### Alertes d'intégration

| # | Alerte | Sévérité | Impact |
|---|---|---|---|
| I1 | **IdP corporate** : Si aucun IdP SAML/OIDC n'existe, le déploiement de Keycloak est un pré-requis. Prévoir 2-4 semaines de mise en place et de fédération avec AD. | **Élevée** | Bloquant pour la mise en production (MFA HDS) |
| I2 | **BGP peering** : La configuration BGP sur les équipements réseau corporate nécessite l'implication de l'équipe réseau SI. Anticiper les délais d'approbation (CAB). | **Élevée** | Bloquant pour la connectivité cloud ↔ corporate |
| I3 | **Firewall** : 20 flux à ouvrir entre le cloud et le SI. Les délais d'ouverture de flux dans un SI enterprise peuvent atteindre 2-6 semaines. | **Élevée** | Bloquant si non anticipé |
| I4 | **SIEM** : L'export des logs vers le SIEM nécessite un dimensionnement de la capacité d'ingestion SIEM (volume estimé : 10-50 Go/jour selon le nombre de VMs). | **Moyenne** | Risque de saturation SIEM |
| I5 | **Veeam** : La licence Veeam Backup for OpenStack est distincte de la licence Veeam standard. Budget à valider. | **Moyenne** | Impact budget |
| I6 | **DNS** : La délégation de zone nécessite la validation de l'équipe DNS corporate. Tester le split-horizon avant la production. | **Moyenne** | Risque de résolution DNS incohérente |

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/analyses/integration.md"
summary: "Analyse complète de l'architecture d'intégration SI couvrant 8 domaines : annuaire (fédération OIDC recommandée), réseau (BGP peering, segmentation par zones), DNS (Designate + délégation), monitoring (export SIEM + Zabbix + Alertmanager→ITSM), CI/CD (Terraform + Packer + GitLab CI), backup (Veeam for OpenStack + snapshot policies), API Gateway (HAProxy natif avec rate-limiting), et flux inter-systèmes (20 flux identifiés et documentés). Plan de mise en œuvre en 3 phases."
alerts:
  - "L'absence d'IdP SAML/OIDC est bloquante pour la conformité HDS (MFA obligatoire) — déployer Keycloak si inexistant, prévoir 2-4 semaines"
  - "20 flux firewall à ouvrir entre le cloud et le SI corporate — anticiper les délais d'approbation CAB (2-6 semaines typiques)"
  - "Le BGP peering entre le fabric leaf-spine et le réseau corporate nécessite l'implication de l'équipe réseau dès la phase de conception"
  - "L'export des logs vers le SIEM (10-50 Go/jour) peut nécessiter une augmentation de capacité du SIEM existant"
  - "La licence Veeam Backup for OpenStack est un poste budgétaire distinct à valider"
```
