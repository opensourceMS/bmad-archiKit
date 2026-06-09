---
title: "Low Level Design — Cassandra RHEL 9"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-lld-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Low Level Design — Apache Cassandra 5.0 sur RHEL 9

## Sommaire

1. [Prérequis systeme](#1-prérequis-système)
2. [Configuration OS RHEL 9](#2-configuration-os-rhel-9)
3. [Installation Cassandra](#3-installation-cassandra-air-gapped)
4. [Configuration cassandra.yaml](#4-configuration-cassandrayaml)
5. [Configuration securite](#5-configuration-sécurité-tls-et-authentification)
6. [Configuration LUKS](#6-configuration-luks)
7. [Configuration reseau](#7-configuration-réseau)
8. [Configuration monitoring](#8-configuration-monitoring)
9. [Configuration backup](#9-configuration-backup-medusa)
10. [Procedures operationnelles](#10-procédures-opérationnelles)
11. [Scripts et fichiers de configuration](#11-scripts-et-fichiers-de-configuration)
12. [Checklist de validation post-installation](#12-checklist-de-validation-post-installation)

---

## Contexte et decisions d'architecture

| Decision | Choix retenu |
|---|---|
| Topologie | 6 noeuds, RF=3, 3 racks (2+2+2), datacenter `dc1` |
| OS | RHEL 9.x (air-gapped) |
| Java | OpenJDK 17 (packages RHEL) |
| Installation | RPM via depot miroir interne |
| Compaction | TWCS (time-series IoT/SCADA) |
| Securite | mTLS, PasswordAuthenticator, CIS L1, LUKS |
| Deploiement | Ansible offline |
| Monitoring | Prometheus + Grafana + JMX Exporter |
| Backup | Cassandra Medusa (backend local) |
| Stockage | DAS SSD JBOD, commitlog sur disque dedie |

### Inventaire des noeuds

| Noeud | FQDN | IP internode | IP client | IP mgmt | Rack |
|---|---|---|---|---|---|
| cass-prod-01 | cass-prod-01.iot.local | 10.10.1.11 | 10.10.2.11 | 10.10.3.11 | rack1 |
| cass-prod-02 | cass-prod-02.iot.local | 10.10.1.12 | 10.10.2.12 | 10.10.3.12 | rack1 |
| cass-prod-03 | cass-prod-03.iot.local | 10.10.1.13 | 10.10.2.13 | 10.10.3.13 | rack2 |
| cass-prod-04 | cass-prod-04.iot.local | 10.10.1.14 | 10.10.2.14 | 10.10.3.14 | rack2 |
| cass-prod-05 | cass-prod-05.iot.local | 10.10.1.15 | 10.10.2.15 | 10.10.3.15 | rack3 |
| cass-prod-06 | cass-prod-06.iot.local | 10.10.1.16 | 10.10.2.16 | 10.10.3.16 | rack3 |

---

## 1. Prerequis systeme

### 1.1 Packages requis

```bash
# Java
java-17-openjdk-17.0.x.x.x-1.el9.x86_64
java-17-openjdk-headless-17.0.x.x.x-1.el9.x86_64

# Outils systeme
cryptsetup-2.6.x-1.el9.x86_64          # LUKS
chrony-4.3-1.el9.x86_64                # NTP
firewalld-1.2.x-1.el9.x86_64           # Firewall
python3-3.9.x-1.el9.x86_64             # Pour Medusa
python3-pip-21.x-1.el9.noarch           # Pour Medusa
openssl-3.0.x-1.el9.x86_64             # PKI / certificats
policycoreutils-python-utils-3.x        # SELinux
scap-security-guide-0.1.x-1.el9.noarch  # CIS benchmark

# Cassandra
cassandra-5.0.x-1.noarch                # Via depot miroir

# Monitoring
jmx_exporter (javaagent JAR)            # JMX Exporter 1.0.x
node_exporter-1.7.x                      # Prometheus node_exporter
```

### 1.2 Dimensionnement par noeud (profil standard)

| Ressource | Specification |
|---|---|
| CPU | 16 coeurs physiques (Xeon Scalable / EPYC) |
| RAM | 64 Go DDR4/DDR5 ECC |
| Heap JVM | 8 Go (Xmx = Xms) |
| Stockage donnees | 4 x 1 To SSD SATA JBOD |
| Stockage commitlog | 1 x 200 Go SSD dedie |
| Stockage OS | 2 x 480 Go SSD RAID 1 |
| Reseau | 2 x 10 GbE (bonding actif/passif) |

### 1.3 Schema de partitionnement disque

```
/dev/sda, /dev/sdb  -> RAID 1 (mdadm ou HW)
  /dev/md0
    ├── /boot         500 Mo   xfs
    ├── /boot/efi     512 Mo   vfat (UEFI)
    ├── /              50 Go   xfs
    ├── /var           20 Go   xfs
    ├── /var/log       10 Go   xfs
    ├── /tmp            5 Go   xfs  (noexec,nosuid,nodev)
    ├── /home           5 Go   xfs
    └── swap            8 Go

/dev/sdc  -> LUKS -> commitlog
  /dev/mapper/luks-commitlog
    └── /var/lib/cassandra/commitlog   200 Go   xfs

/dev/sdd  -> LUKS -> data1
  /dev/mapper/luks-data1
    └── /var/lib/cassandra/data1       1 To     xfs

/dev/sde  -> LUKS -> data2
  /dev/mapper/luks-data2
    └── /var/lib/cassandra/data2       1 To     xfs

/dev/sdf  -> LUKS -> data3
  /dev/mapper/luks-data3
    └── /var/lib/cassandra/data3       1 To     xfs

/dev/sdg  -> LUKS -> data4
  /dev/mapper/luks-data4
    └── /var/lib/cassandra/data4       1 To     xfs
```

---

## 2. Configuration OS RHEL 9

### 2.1 Parametres sysctl

Fichier `/etc/sysctl.d/99-cassandra.conf` :

```ini
# Memoire virtuelle
vm.max_map_count = 1048575
vm.swappiness = 1
vm.dirty_background_ratio = 5
vm.dirty_ratio = 80
vm.zone_reclaim_mode = 0

# Reseau
net.core.rmem_max = 16777216
net.core.wmem_max = 16777216
net.core.rmem_default = 16777216
net.core.wmem_default = 16777216
net.core.optmem_max = 40960
net.ipv4.tcp_rmem = 4096 87380 16777216
net.ipv4.tcp_wmem = 4096 65536 16777216
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 65536
net.ipv4.tcp_max_syn_backlog = 65536
net.ipv4.tcp_keepalive_time = 60
net.ipv4.tcp_keepalive_probes = 3
net.ipv4.tcp_keepalive_intvl = 10

# Descripteurs fichiers
fs.file-max = 1048576
```

Application :

```bash
sysctl --system
```

### 2.2 Limites utilisateur (ulimits)

Fichier `/etc/security/limits.d/cassandra.conf` :

```
cassandra    soft    nofile     1048576
cassandra    hard    nofile     1048576
cassandra    soft    nproc      32768
cassandra    hard    nproc      32768
cassandra    soft    memlock    unlimited
cassandra    hard    memlock    unlimited
cassandra    soft    as         unlimited
cassandra    hard    as         unlimited
```

### 2.3 Desactivation THP (Transparent Huge Pages)

Fichier `/etc/systemd/system/disable-thp.service` :

```ini
[Unit]
Description=Disable Transparent Huge Pages (THP)
DefaultDependencies=no
After=sysinit.target local-fs.target
Before=cassandra.service

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'echo never > /sys/kernel/mm/transparent_hugepage/enabled && echo never > /sys/kernel/mm/transparent_hugepage/defrag'
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now disable-thp.service
```

Verification :

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled
# Attendu : always madvise [never]
```

### 2.4 Configuration swap

```bash
# Swap doit etre minimal (swappiness=1) — ne pas desactiver completement
# Le swap est deja provisionne dans le schema de partitionnement (8 Go)
sysctl vm.swappiness=1
```

### 2.5 SELinux

SELinux reste en mode `enforcing` (exigence CIS L1). Politique custom pour Cassandra :

```bash
# Verifier le mode
getenforce
# Attendu : Enforcing

# Contextes SELinux pour les repertoires Cassandra
semanage fcontext -a -t var_lib_t '/var/lib/cassandra(/.*)?'
semanage fcontext -a -t cassandra_log_t '/var/log/cassandra(/.*)?'
restorecon -Rv /var/lib/cassandra
restorecon -Rv /var/log/cassandra

# Si des ports non-standard sont utilises :
semanage port -a -t cassandra_port_t -p tcp 7000
semanage port -a -t cassandra_port_t -p tcp 9042
semanage port -a -t cassandra_port_t -p tcp 7199
semanage port -a -t cassandra_port_t -p tcp 9103

# Si SELinux bloque Cassandra, generer un module :
# audit2allow -a -M cassandra_custom
# semodule -i cassandra_custom.pp
```

### 2.6 Chrony (NTP)

Fichier `/etc/chrony.conf` :

```
# Serveur NTP interne (air-gapped)
server ntp.iot.local iburst prefer
server ntp2.iot.local iburst

# Permettre un grand pas initial pour la synchronisation
makestep 1.0 3

# Enregistrement des ecarts
driftfile /var/lib/chrony/drift
logdir /var/log/chrony
log measurements statistics tracking

# Restreindre l'acces
allow 10.10.0.0/16
```

```bash
systemctl enable --now chronyd
chronyc tracking
# Verifier : System time offset < 10 ms
```

### 2.7 Durcissement CIS Level 1

```bash
# Installer le guide SCAP
dnf install -y scap-security-guide openscap-scanner

# Audit initial
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis_server_l1 \
  --results /tmp/cis-audit-initial.xml \
  --report /tmp/cis-audit-initial.html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml

# Remediation automatique (a tester en preprod d'abord !)
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis_server_l1 \
  --remediate \
  --results /tmp/cis-remediation.xml \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
```

**Exceptions CIS documentees pour Cassandra** :

| Regle CIS | Exception | Justification |
|---|---|---|
| Limites nofile/nproc | Valeurs elevees | Cassandra requiert > 100 000 descripteurs |
| THP | Desactive | Requis par Cassandra, contraire a certaines reco CIS |
| Ports ouverts | 7000, 9042, 7199, 9103 | Ports applicatifs Cassandra |
| auditd buffer | Buffer augmente | Volume d'evenements Cassandra |

### 2.8 Services a desactiver

```bash
systemctl disable --now postfix cups avahi-daemon bluetooth
systemctl mask ctrl-alt-del.target
```

### 2.9 Banniere SSH

Fichier `/etc/issue.net` :

```
****************************************************************************
*  SYSTEME RESTREINT - ACCES AUTORISE UNIQUEMENT                           *
*  Toute activite est surveillee et enregistree.                            *
*  L'acces non autorise est interdit et passible de poursuites.            *
****************************************************************************
```

Fichier `/etc/ssh/sshd_config.d/99-hardening.conf` :

```
Banner /etc/issue.net
PermitRootLogin no
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
AllowGroups cassandra-admins
```

---

## 3. Installation Cassandra (air-gapped)

### 3.1 Preparation du depot miroir sur le bastion

Sur une machine avec acces internet :

```bash
# Telecharger les RPM Cassandra depuis le depot officiel Apache
mkdir -p /opt/mirror/cassandra/5.0

# Telecharger le RPM Cassandra
wget https://downloads.apache.org/cassandra/5.0.2/apache-cassandra-5.0.2-1.noarch.rpm \
  -O /opt/mirror/cassandra/5.0/apache-cassandra-5.0.2-1.noarch.rpm

# Telecharger les dependances
dnf download --resolve --destdir=/opt/mirror/cassandra/deps \
  java-17-openjdk java-17-openjdk-headless python3 python3-pip

# Creer le depot YUM
dnf install -y createrepo_c
createrepo_c /opt/mirror/cassandra/

# Transferer sur le bastion air-gapped
rsync -avz /opt/mirror/ bastion.iot.local:/opt/mirror/
```

### 3.2 Configuration du depot sur le bastion

Fichier `/opt/mirror/cassandra/cassandra-local.repo` :

```ini
[cassandra-local]
name=Apache Cassandra 5.0 - Local Mirror
baseurl=file:///opt/mirror/cassandra/
enabled=1
gpgcheck=0
module_hotfixes=1
```

### 3.3 Deploiement du depot sur les noeuds (Ansible)

```bash
# Sur le bastion, servir le depot via HTTP
dnf install -y httpd
ln -s /opt/mirror /var/www/html/mirror
systemctl enable --now httpd
# Ouvrir le port 80 dans firewalld du bastion si necessaire
```

Fichier `/etc/yum.repos.d/cassandra-local.repo` sur chaque noeud :

```ini
[cassandra-local]
name=Apache Cassandra 5.0 - Internal Mirror
baseurl=http://bastion.iot.local/mirror/cassandra/
enabled=1
gpgcheck=0
module_hotfixes=1
```

### 3.4 Installation sur chaque noeud

```bash
# Installer Java
dnf install -y java-17-openjdk java-17-openjdk-headless

# Verifier la version
java -version
# openjdk version "17.0.x" ...

# Installer Cassandra
dnf install -y cassandra

# Verifier l'installation
rpm -q cassandra
# cassandra-5.0.2-1.noarch

# Creer l'utilisateur cassandra (si pas cree par le RPM)
id cassandra || useradd -r -s /sbin/nologin -d /var/lib/cassandra cassandra

# Creer les repertoires
mkdir -p /var/lib/cassandra/{data1,data2,data3,data4,commitlog,hints,saved_caches}
mkdir -p /var/log/cassandra
chown -R cassandra:cassandra /var/lib/cassandra /var/log/cassandra
chmod 750 /var/lib/cassandra /var/log/cassandra
```

### 3.5 Variables d'environnement JVM

Fichier `/etc/cassandra/jvm17-server.options` (extraits cles) :

```
# Heap
-Xms8G
-Xmx8G

# GC (ZGC recommande pour Cassandra 5.0 / JDK 17)
-XX:+UseZGC
-XX:+ZGenerational

# JMX Exporter agent
-javaagent:/opt/jmx_exporter/jmx_prometheus_javaagent.jar=9103:/opt/jmx_exporter/cassandra.yml

# GC logging
-Xlog:gc*:file=/var/log/cassandra/gc.log:time,uptime,level,tags:filecount=10,filesize=10M

# Securite
-Dcom.sun.management.jmxremote.authenticate=true
-Dcom.sun.management.jmxremote.password.file=/etc/cassandra/jmxremote.password
-Dcom.sun.management.jmxremote.access.file=/etc/cassandra/jmxremote.access
-Djava.rmi.server.hostname=127.0.0.1
```

---

## 4. Configuration cassandra.yaml

Fichier complet `/etc/cassandra/cassandra.yaml` (parametres cles) :

```yaml
# ============================================================
# CLUSTER
# ============================================================
cluster_name: 'iot-cassandra-prod'
num_tokens: 16
allocate_tokens_for_local_replication_factor: 3

# ============================================================
# RESEAU
# ============================================================
listen_address: 10.10.1.1X          # IP internode (remplacer X par le noeud)
broadcast_address: 10.10.1.1X
rpc_address: 10.10.2.1X             # IP client CQL
broadcast_rpc_address: 10.10.2.1X
storage_port: 7000
native_transport_port: 9042

# ============================================================
# SNITCH & TOPOLOGIE
# ============================================================
endpoint_snitch: GossipingPropertyFileSnitch

# Fichier /etc/cassandra/cassandra-rackdc.properties :
# dc=dc1
# rack=rack1  (ou rack2, rack3 selon le noeud)

# ============================================================
# SEEDS
# ============================================================
seed_provider:
  - class_name: org.apache.cassandra.locator.SimpleSeedProvider
    parameters:
      - seeds: "10.10.1.11,10.10.1.13,10.10.1.15"
      # Un seed par rack (noeud 1 de chaque rack)

# ============================================================
# STOCKAGE
# ============================================================
data_file_directories:
  - /var/lib/cassandra/data1
  - /var/lib/cassandra/data2
  - /var/lib/cassandra/data3
  - /var/lib/cassandra/data4
commitlog_directory: /var/lib/cassandra/commitlog
hints_directory: /var/lib/cassandra/hints
saved_caches_directory: /var/lib/cassandra/saved_caches

commitlog_sync: periodic
commitlog_sync_period: 10000
commitlog_segment_size: 32

# ============================================================
# MEMTABLES & CACHES
# ============================================================
memtable_heap_space: 2048
memtable_offheap_space: 2048
memtable_flush_writers: 4

key_cache_size: 100
row_cache_size: 0
counter_cache_size: 50
file_cache_size: 512

# ============================================================
# COMPACTION
# ============================================================
compaction_throughput: 64
concurrent_compactors: 4
compaction_large_partition_warning_threshold: 100

# ============================================================
# PERFORMANCES
# ============================================================
concurrent_reads: 32
concurrent_writes: 32
concurrent_counter_writes: 32
disk_optimization_strategy: ssd

# ============================================================
# HINTED HANDOFF
# ============================================================
hinted_handoff_enabled: true
max_hint_window: 3h
hinted_handoff_throttle: 1024
max_hints_delivery_threads: 2
hints_flush_period: 10000

# ============================================================
# TIMEOUTS
# ============================================================
read_request_timeout: 5000ms
range_request_timeout: 10000ms
write_request_timeout: 2000ms
counter_write_request_timeout: 5000ms
cas_contention_timeout: 1000ms
request_timeout: 10000ms

# ============================================================
# INTERNODE
# ============================================================
internode_compression: dc
inter_dc_tcp_nodelay: true
streaming_keep_alive_period: 300s

# ============================================================
# AUTHENTIFICATION & AUTORISATION
# ============================================================
authenticator: PasswordAuthenticator
authorizer: CassandraAuthorizer
role_manager: CassandraRoleManager
roles_validity: 120000
permissions_validity: 120000
credentials_validity: 120000

# ============================================================
# AUDIT LOGGING
# ============================================================
audit_logging_options:
  enabled: true
  logger:
    - class_name: FileAuditLogger
  audit_logs_dir: /var/log/cassandra/audit
  included_categories: AUTH,DCL,DDL,DML
  excluded_keyspaces: system,system_schema,system_distributed,system_virtual_schema
  roll_cycle: HOURLY
  max_queue_weight: 268435456
  max_log_size: 17179869184

# ============================================================
# CHIFFREMENT (voir section 5 pour les details)
# ============================================================
server_encryption_options:
  internode_encryption: all
  enable_legacy_ssl_storage_port: false
  keystore: /etc/cassandra/ssl/keystore.p12
  keystore_password: CHANGE_ME_VIA_ANSIBLE_VAULT
  truststore: /etc/cassandra/ssl/truststore.p12
  truststore_password: CHANGE_ME_VIA_ANSIBLE_VAULT
  protocol: TLS
  accepted_protocols:
    - TLSv1.3
    - TLSv1.2
  cipher_suites:
    - TLS_AES_256_GCM_SHA384
    - TLS_AES_128_GCM_SHA256
    - TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384
  require_client_auth: true
  require_endpoint_verification: true
  store_type: PKCS12

client_encryption_options:
  enabled: true
  keystore: /etc/cassandra/ssl/keystore.p12
  keystore_password: CHANGE_ME_VIA_ANSIBLE_VAULT
  truststore: /etc/cassandra/ssl/truststore.p12
  truststore_password: CHANGE_ME_VIA_ANSIBLE_VAULT
  protocol: TLS
  accepted_protocols:
    - TLSv1.3
    - TLSv1.2
  cipher_suites:
    - TLS_AES_256_GCM_SHA384
    - TLS_AES_128_GCM_SHA256
    - TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384
  require_client_auth: true
  store_type: PKCS12
```

### 4.1 Fichier cassandra-rackdc.properties

Fichier `/etc/cassandra/cassandra-rackdc.properties` (par noeud) :

```properties
# cass-prod-01 et cass-prod-02
dc=dc1
rack=rack1

# cass-prod-03 et cass-prod-04
dc=dc1
rack=rack2

# cass-prod-05 et cass-prod-06
dc=dc1
rack=rack3
```

---

## 5. Configuration securite (TLS et authentification)

### 5.1 Creation de la PKI interne

```bash
# Repertoire PKI sur le bastion
mkdir -p /opt/pki/{ca,intermediate,certs,keystores}
chmod 700 /opt/pki

# --- CA Racine ---
openssl genrsa -aes256 -out /opt/pki/ca/ca-root.key 4096
chmod 400 /opt/pki/ca/ca-root.key

openssl req -new -x509 -days 3650 -key /opt/pki/ca/ca-root.key \
  -sha384 -extensions v3_ca \
  -out /opt/pki/ca/ca-root.crt \
  -subj "/C=FR/ST=IDF/O=IOT-Corp/OU=Security/CN=IOT Root CA"

# --- CA Intermediaire ---
openssl genrsa -aes256 -out /opt/pki/intermediate/ca-inter.key 4096
chmod 400 /opt/pki/intermediate/ca-inter.key

openssl req -new -key /opt/pki/intermediate/ca-inter.key \
  -sha384 \
  -out /opt/pki/intermediate/ca-inter.csr \
  -subj "/C=FR/ST=IDF/O=IOT-Corp/OU=Security/CN=IOT Intermediate CA"

openssl x509 -req -days 1825 -in /opt/pki/intermediate/ca-inter.csr \
  -CA /opt/pki/ca/ca-root.crt -CAkey /opt/pki/ca/ca-root.key \
  -CAcreateserial -sha384 \
  -extfile <(printf "basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign") \
  -out /opt/pki/intermediate/ca-inter.crt

# Chaine de confiance
cat /opt/pki/intermediate/ca-inter.crt /opt/pki/ca/ca-root.crt \
  > /opt/pki/intermediate/ca-chain.crt
```

### 5.2 Generation des certificats par noeud

Script `/opt/pki/gen-node-cert.sh` :

```bash
#!/bin/bash
set -euo pipefail
NODE_NAME=$1      # ex: cass-prod-01
NODE_IP_INTER=$2  # ex: 10.10.1.11
NODE_IP_CLIENT=$3 # ex: 10.10.2.11
NODE_FQDN=$4      # ex: cass-prod-01.iot.local

CERT_DIR="/opt/pki/certs/${NODE_NAME}"
mkdir -p "${CERT_DIR}"

# Cle privee du noeud
openssl genrsa -out "${CERT_DIR}/${NODE_NAME}.key" 2048

# CSR avec SAN
openssl req -new -key "${CERT_DIR}/${NODE_NAME}.key" \
  -out "${CERT_DIR}/${NODE_NAME}.csr" \
  -subj "/C=FR/ST=IDF/O=IOT-Corp/OU=Cassandra/CN=${NODE_FQDN}" \
  -addext "subjectAltName=DNS:${NODE_FQDN},DNS:${NODE_NAME},IP:${NODE_IP_INTER},IP:${NODE_IP_CLIENT}"

# Signature par la CA intermediaire
openssl x509 -req -days 365 \
  -in "${CERT_DIR}/${NODE_NAME}.csr" \
  -CA /opt/pki/intermediate/ca-inter.crt \
  -CAkey /opt/pki/intermediate/ca-inter.key \
  -CAcreateserial -sha384 \
  -extfile <(printf "subjectAltName=DNS:${NODE_FQDN},DNS:${NODE_NAME},IP:${NODE_IP_INTER},IP:${NODE_IP_CLIENT}\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth,clientAuth") \
  -out "${CERT_DIR}/${NODE_NAME}.crt"

# Keystore PKCS12 (certificat noeud + chaine)
cat "${CERT_DIR}/${NODE_NAME}.crt" /opt/pki/intermediate/ca-chain.crt \
  > "${CERT_DIR}/${NODE_NAME}-fullchain.crt"

openssl pkcs12 -export \
  -in "${CERT_DIR}/${NODE_NAME}-fullchain.crt" \
  -inkey "${CERT_DIR}/${NODE_NAME}.key" \
  -name "${NODE_NAME}" \
  -out "${CERT_DIR}/keystore.p12" \
  -password pass:CHANGE_ME_VIA_ANSIBLE_VAULT

# Truststore PKCS12 (CA chain)
keytool -importcert -noprompt \
  -alias ca-root \
  -file /opt/pki/ca/ca-root.crt \
  -keystore "${CERT_DIR}/truststore.p12" \
  -storetype PKCS12 \
  -storepass CHANGE_ME_VIA_ANSIBLE_VAULT

keytool -importcert -noprompt \
  -alias ca-inter \
  -file /opt/pki/intermediate/ca-inter.crt \
  -keystore "${CERT_DIR}/truststore.p12" \
  -storetype PKCS12 \
  -storepass CHANGE_ME_VIA_ANSIBLE_VAULT

echo "Certificats generes pour ${NODE_NAME} dans ${CERT_DIR}"
```

Execution pour chaque noeud :

```bash
chmod +x /opt/pki/gen-node-cert.sh
./gen-node-cert.sh cass-prod-01 10.10.1.11 10.10.2.11 cass-prod-01.iot.local
./gen-node-cert.sh cass-prod-02 10.10.1.12 10.10.2.12 cass-prod-02.iot.local
./gen-node-cert.sh cass-prod-03 10.10.1.13 10.10.2.13 cass-prod-03.iot.local
./gen-node-cert.sh cass-prod-04 10.10.1.14 10.10.2.14 cass-prod-04.iot.local
./gen-node-cert.sh cass-prod-05 10.10.1.15 10.10.2.15 cass-prod-05.iot.local
./gen-node-cert.sh cass-prod-06 10.10.1.16 10.10.2.16 cass-prod-06.iot.local
```

### 5.3 Deploiement des keystores sur les noeuds

```bash
# Via Ansible (pour chaque noeud)
mkdir -p /etc/cassandra/ssl
chmod 750 /etc/cassandra/ssl
chown cassandra:cassandra /etc/cassandra/ssl

# Copier les fichiers
scp /opt/pki/certs/cass-prod-01/keystore.p12 cass-prod-01:/etc/cassandra/ssl/
scp /opt/pki/certs/cass-prod-01/truststore.p12 cass-prod-01:/etc/cassandra/ssl/

# Permissions
chmod 400 /etc/cassandra/ssl/keystore.p12
chmod 440 /etc/cassandra/ssl/truststore.p12
chown cassandra:cassandra /etc/cassandra/ssl/*.p12
```

### 5.4 Configuration de l'authentification

Procedure de securisation post-premier demarrage :

```bash
# 1. Premier demarrage avec le compte cassandra par defaut
cqlsh --ssl -u cassandra -p cassandra 10.10.2.11

# 2. Creer un superutilisateur dedie
CREATE ROLE admin_iot WITH PASSWORD = 'P@ssw0rd-Ch4ng3-M3-Imm3d1at3ly!'
  AND SUPERUSER = true AND LOGIN = true;

# 3. Se reconnecter avec le nouveau superutilisateur
cqlsh --ssl -u admin_iot 10.10.2.11

# 4. Desactiver le compte cassandra par defaut
ALTER ROLE cassandra WITH PASSWORD = '$(openssl rand -base64 64)'
  AND SUPERUSER = false AND LOGIN = false;

# 5. Creer les comptes applicatifs (moindre privilege)
CREATE ROLE app_iot_writer WITH PASSWORD = 'Strong-P@ss-Wr1ter-2026!'
  AND LOGIN = true;
CREATE ROLE app_iot_reader WITH PASSWORD = 'Strong-P@ss-R3ader-2026!'
  AND LOGIN = true;
CREATE ROLE app_monitoring WITH PASSWORD = 'Strong-P@ss-Mon1tor-2026!'
  AND LOGIN = true;

# 6. Creer les keyspaces
CREATE KEYSPACE iot_timeseries WITH replication = {
  'class': 'NetworkTopologyStrategy', 'dc1': 3
};
CREATE KEYSPACE iot_alarms WITH replication = {
  'class': 'NetworkTopologyStrategy', 'dc1': 3
};
CREATE KEYSPACE iot_metadata WITH replication = {
  'class': 'NetworkTopologyStrategy', 'dc1': 3
};

# 7. Augmenter le RF de system_auth
ALTER KEYSPACE system_auth WITH replication = {
  'class': 'NetworkTopologyStrategy', 'dc1': 3
};
# Puis executer une reparation
nodetool repair system_auth

# 8. Attribuer les permissions
GRANT MODIFY ON KEYSPACE iot_timeseries TO app_iot_writer;
GRANT SELECT ON KEYSPACE iot_timeseries TO app_iot_writer;
GRANT SELECT ON KEYSPACE iot_timeseries TO app_iot_reader;
GRANT MODIFY ON KEYSPACE iot_alarms TO app_iot_writer;
GRANT SELECT ON KEYSPACE iot_alarms TO app_iot_reader;
GRANT SELECT ON KEYSPACE iot_metadata TO app_iot_reader;
GRANT SELECT ON KEYSPACE iot_metadata TO app_iot_writer;
```

### 5.5 Configuration JMX securise

Fichier `/etc/cassandra/jmxremote.access` :

```
monitorRole readonly
controlRole readwrite
```

Fichier `/etc/cassandra/jmxremote.password` :

```
monitorRole Strong-JMX-M0n1tor-Pass!
controlRole Strong-JMX-C0ntrol-Pass!
```

```bash
chmod 400 /etc/cassandra/jmxremote.password
chown cassandra:cassandra /etc/cassandra/jmxremote.password /etc/cassandra/jmxremote.access
```

Fichier `/etc/cassandra/cassandra-env.sh` (extrait JMX) :

```bash
# JMX local uniquement (securite)
LOCAL_JMX=yes
JMX_PORT=7199
```

---

## 6. Configuration LUKS

### 6.1 Preparation des volumes LUKS

Procedure pour chaque disque de donnees (repeter pour sdc, sdd, sde, sdf, sdg) :

```bash
# Exemple pour /dev/sdd (data1)
DISK="/dev/sdd"
LUKS_NAME="luks-data1"
MOUNT_POINT="/var/lib/cassandra/data1"

# 1. Formater en LUKS2 avec AES-XTS 512 bits
cryptsetup luksFormat --type luks2 \
  --cipher aes-xts-plain64 \
  --key-size 512 \
  --hash sha384 \
  --iter-time 5000 \
  --label "${LUKS_NAME}" \
  --batch-mode \
  "${DISK}"

# 2. Sauvegarder l'en-tete LUKS (CRITICAL — escrow)
cryptsetup luksHeaderBackup "${DISK}" \
  --header-backup-file "/root/luks-headers/${LUKS_NAME}-header.bak"
# Copier ce fichier dans un coffre-fort physique hors-ligne !

# 3. Ajouter un fichier de cle pour le deverrouillage automatique
dd if=/dev/urandom of=/root/luks-keys/${LUKS_NAME}.key bs=4096 count=1
chmod 400 /root/luks-keys/${LUKS_NAME}.key
cryptsetup luksAddKey "${DISK}" /root/luks-keys/${LUKS_NAME}.key

# 4. Ouvrir le volume
cryptsetup luksOpen "${DISK}" "${LUKS_NAME}" \
  --key-file /root/luks-keys/${LUKS_NAME}.key

# 5. Formater en XFS
mkfs.xfs -L "${LUKS_NAME}" /dev/mapper/${LUKS_NAME}

# 6. Monter
mkdir -p "${MOUNT_POINT}"
mount /dev/mapper/${LUKS_NAME} "${MOUNT_POINT}"
chown cassandra:cassandra "${MOUNT_POINT}"
chmod 750 "${MOUNT_POINT}"
```

### 6.2 Automatisation du deverrouillage au boot

Fichier `/etc/crypttab` :

```
luks-commitlog  /dev/sdc  /root/luks-keys/luks-commitlog.key  luks,discard
luks-data1      /dev/sdd  /root/luks-keys/luks-data1.key      luks,discard
luks-data2      /dev/sde  /root/luks-keys/luks-data2.key      luks,discard
luks-data3      /dev/sdf  /root/luks-keys/luks-data3.key      luks,discard
luks-data4      /dev/sdg  /root/luks-keys/luks-data4.key      luks,discard
```

Fichier `/etc/fstab` (ajouter) :

```
/dev/mapper/luks-commitlog  /var/lib/cassandra/commitlog  xfs  defaults,noatime  0 2
/dev/mapper/luks-data1      /var/lib/cassandra/data1      xfs  defaults,noatime  0 2
/dev/mapper/luks-data2      /var/lib/cassandra/data2      xfs  defaults,noatime  0 2
/dev/mapper/luks-data3      /var/lib/cassandra/data3      xfs  defaults,noatime  0 2
/dev/mapper/luks-data4      /var/lib/cassandra/data4      xfs  defaults,noatime  0 2
```

### 6.3 Protection des cles LUKS

```bash
# Permissions restrictives
chmod 700 /root/luks-keys/
chmod 400 /root/luks-keys/*.key

# Regles auditd pour surveiller l'acces aux cles
cat >> /etc/audit/rules.d/cassandra-luks.rules << 'EOF'
-w /root/luks-keys/ -p rwa -k luks-key-access
-w /etc/crypttab -p wa -k crypttab-change
EOF

systemctl restart auditd
```

### 6.4 Escrow des cles

**Procedure obligatoire** :

1. Copier `/root/luks-keys/*.key` et `/root/luks-headers/*.bak` sur une cle USB chiffree
2. Stocker la cle USB dans un coffre-fort physique (2 copies dans 2 coffres distincts)
3. Documenter la procedure de recuperation dans le PRA
4. Tester le deverrouillage avec la cle de backup au moins 1 fois par semestre

---

## 7. Configuration reseau

### 7.1 Architecture VLAN

| VLAN | Sous-reseau | Usage | ID VLAN |
|---|---|---|---|
| Internode | 10.10.1.0/24 | Gossip, streaming, replication | 101 |
| Client CQL | 10.10.2.0/24 | Acces CQL depuis applications | 102 |
| Management | 10.10.3.0/24 | SSH, JMX, monitoring, backup | 103 |

### 7.2 Configuration firewalld

```bash
# Creer les zones firewalld
firewall-cmd --permanent --new-zone=cassandra-internode
firewall-cmd --permanent --new-zone=cassandra-client
firewall-cmd --permanent --new-zone=cassandra-mgmt

# Assigner les interfaces (adapter selon le noeud)
firewall-cmd --permanent --zone=cassandra-internode --change-interface=eth0
firewall-cmd --permanent --zone=cassandra-client --change-interface=eth1
firewall-cmd --permanent --zone=cassandra-mgmt --change-interface=eth2

# --- Zone internode ---
# Autoriser le gossip/streaming uniquement depuis les autres noeuds Cassandra
for IP in 10.10.1.11 10.10.1.12 10.10.1.13 10.10.1.14 10.10.1.15 10.10.1.16; do
  firewall-cmd --permanent --zone=cassandra-internode \
    --add-rich-rule="rule family=ipv4 source address=${IP} port port=7000 protocol=tcp accept"
done

# --- Zone client ---
# Autoriser CQL depuis le sous-reseau applicatif
firewall-cmd --permanent --zone=cassandra-client \
  --add-rich-rule="rule family=ipv4 source address=10.10.2.0/24 port port=9042 protocol=tcp accept"

# --- Zone management ---
# SSH depuis le bastion uniquement
firewall-cmd --permanent --zone=cassandra-mgmt \
  --add-rich-rule="rule family=ipv4 source address=10.10.3.1 port port=22 protocol=tcp accept"

# JMX local (7199) — deja restreint par LOCAL_JMX=yes

# Prometheus scraping depuis le serveur monitoring
firewall-cmd --permanent --zone=cassandra-mgmt \
  --add-rich-rule="rule family=ipv4 source address=10.10.3.20 port port=9103 protocol=tcp accept"
# node_exporter
firewall-cmd --permanent --zone=cassandra-mgmt \
  --add-rich-rule="rule family=ipv4 source address=10.10.3.20 port port=9100 protocol=tcp accept"

# NTP
firewall-cmd --permanent --zone=cassandra-mgmt \
  --add-rich-rule="rule family=ipv4 source address=10.10.3.0/24 port port=123 protocol=udp accept"

# Politique par defaut : DROP
firewall-cmd --permanent --zone=cassandra-internode --set-target=DROP
firewall-cmd --permanent --zone=cassandra-client --set-target=DROP
firewall-cmd --permanent --zone=cassandra-mgmt --set-target=DROP

# Appliquer
firewall-cmd --reload
firewall-cmd --list-all-zones
```

### 7.3 Tableau recapitulatif des flux

| Source | Destination | Port | Protocole | Usage |
|---|---|---|---|---|
| Noeud Cassandra | Noeud Cassandra | 7000/tcp | mTLS | Gossip + streaming |
| Application IoT | Noeud Cassandra | 9042/tcp | mTLS | CQL |
| Bastion | Noeud Cassandra | 22/tcp | SSH | Administration |
| Serveur monitoring | Noeud Cassandra | 9103/tcp | HTTP | JMX Exporter scrape |
| Serveur monitoring | Noeud Cassandra | 9100/tcp | HTTP | node_exporter scrape |
| Noeud Cassandra | NTP interne | 123/udp | NTP | Chrony |
| Noeud Cassandra | Bastion (depot) | 80/tcp | HTTP | dnf (depot miroir) |

---

## 8. Configuration monitoring

### 8.1 JMX Exporter (sur chaque noeud Cassandra)

Deploiement :

```bash
mkdir -p /opt/jmx_exporter
# Copier depuis le bastion (air-gapped)
cp /opt/mirror/monitoring/jmx_prometheus_javaagent-1.0.1.jar /opt/jmx_exporter/
chown cassandra:cassandra /opt/jmx_exporter/jmx_prometheus_javaagent.jar
```

Fichier `/opt/jmx_exporter/cassandra.yml` :

```yaml
---
lowercaseOutputName: true
lowercaseOutputLabelNames: true
whitelistObjectNames:
  - "org.apache.cassandra.metrics:*"
  - "java.lang:type=GarbageCollector,*"
  - "java.lang:type=Memory"
  - "java.lang:type=Threading"
  - "java.lang:type=OperatingSystem"
  - "java.nio:type=BufferPool,*"
rules:
  # Table-level metrics
  - pattern: org.apache.cassandra.metrics<type=Table, keyspace=(\w+), scope=(\w+), name=(\w+)><>(\w+)
    name: cassandra_table_$3_$4
    labels:
      keyspace: "$1"
      table: "$2"
  # Keyspace-level metrics
  - pattern: org.apache.cassandra.metrics<type=Keyspace, keyspace=(\w+), name=(\w+)><>(\w+)
    name: cassandra_keyspace_$2_$3
    labels:
      keyspace: "$1"
  # ThreadPool metrics
  - pattern: org.apache.cassandra.metrics<type=ThreadPools, path=(\w+), scope=(\w+), name=(\w+)><>(\w+)
    name: cassandra_threadpool_$3_$4
    labels:
      pool_type: "$1"
      pool_name: "$2"
  # ClientRequest metrics (latency)
  - pattern: org.apache.cassandra.metrics<type=ClientRequest, scope=(\w+), name=(\w+)><>(\w+)
    name: cassandra_clientrequest_$2_$3
    labels:
      scope: "$1"
  # Compaction metrics
  - pattern: org.apache.cassandra.metrics<type=Compaction, name=(\w+)><>(\w+)
    name: cassandra_compaction_$1_$2
  # Storage metrics
  - pattern: org.apache.cassandra.metrics<type=Storage, name=(\w+)><>(\w+)
    name: cassandra_storage_$1_$2
  # GC metrics
  - pattern: java.lang<type=GarbageCollector, name=(\w+)><>(\w+)
    name: jvm_gc_$2
    labels:
      gc: "$1"
  # Memory
  - pattern: java.lang<type=Memory><HeapMemoryUsage>(\w+)
    name: jvm_memory_heap_$1
  - pattern: java.lang<type=Memory><NonHeapMemoryUsage>(\w+)
    name: jvm_memory_nonheap_$1
```

Le JMX Exporter est charge via l'option JVM dans `jvm17-server.options` (voir section 3.5).

### 8.2 node_exporter (sur chaque noeud)

```bash
# Deployer depuis le bastion
cp /opt/mirror/monitoring/node_exporter-1.7.0.linux-amd64.tar.gz /tmp/
tar xzf /tmp/node_exporter-1.7.0.linux-amd64.tar.gz -C /opt/
ln -s /opt/node_exporter-1.7.0.linux-amd64/node_exporter /usr/local/bin/node_exporter
```

Fichier `/etc/systemd/system/node_exporter.service` :

```ini
[Unit]
Description=Prometheus Node Exporter
After=network-online.target

[Service]
Type=simple
User=node_exporter
Group=node_exporter
ExecStart=/usr/local/bin/node_exporter \
  --web.listen-address=10.10.3.1X:9100 \
  --collector.filesystem.mount-points-exclude="^/(sys|proc|dev|run)($|/)" \
  --collector.ntp \
  --collector.ntp.server=ntp.iot.local
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
useradd -r -s /sbin/nologin node_exporter
systemctl daemon-reload
systemctl enable --now node_exporter
```

### 8.3 Prometheus (serveur monitoring)

Fichier `/etc/prometheus/prometheus.yml` :

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - /etc/prometheus/rules/cassandra-alerts.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['localhost:9093']

scrape_configs:
  - job_name: 'cassandra'
    scrape_interval: 10s
    static_configs:
      - targets:
          - '10.10.3.11:9103'
          - '10.10.3.12:9103'
          - '10.10.3.13:9103'
          - '10.10.3.14:9103'
          - '10.10.3.15:9103'
          - '10.10.3.16:9103'
        labels:
          cluster: 'iot-cassandra-prod'

  - job_name: 'node'
    static_configs:
      - targets:
          - '10.10.3.11:9100'
          - '10.10.3.12:9100'
          - '10.10.3.13:9100'
          - '10.10.3.14:9100'
          - '10.10.3.15:9100'
          - '10.10.3.16:9100'
```

### 8.4 Regles d'alerte Prometheus

Fichier `/etc/prometheus/rules/cassandra-alerts.yml` :

```yaml
groups:
  - name: cassandra_alerts
    rules:
      - alert: CassandraNodeDown
        expr: up{job="cassandra"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Noeud Cassandra indisponible {{ $labels.instance }}"

      - alert: CassandraHighWriteLatency
        expr: cassandra_clientrequest_latency_count{scope="Write"} > 0 and cassandra_clientrequest_latency_value{scope="Write",quantile="0.99"} > 5000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Latence ecriture p99 > 5ms sur {{ $labels.instance }}"

      - alert: CassandraHighReadLatency
        expr: cassandra_clientrequest_latency_value{scope="Read",quantile="0.99"} > 10000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Latence lecture p99 > 10ms sur {{ $labels.instance }}"

      - alert: CassandraPendingCompactions
        expr: cassandra_compaction_pendingtasks_value > 50
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Compactions en attente > 50 sur {{ $labels.instance }}"

      - alert: CassandraHeapUsageHigh
        expr: jvm_memory_heap_used / jvm_memory_heap_max > 0.85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Utilisation heap JVM > 85% sur {{ $labels.instance }}"

      - alert: DiskSpaceUsageHigh
        expr: (1 - node_filesystem_avail_bytes{mountpoint=~"/var/lib/cassandra.*"} / node_filesystem_size_bytes{mountpoint=~"/var/lib/cassandra.*"}) > 0.50
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Disque > 50% sur {{ $labels.instance }} {{ $labels.mountpoint }}"

      - alert: NTPSkewHigh
        expr: abs(node_ntp_offset_seconds) > 0.01
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Decalage NTP > 10ms sur {{ $labels.instance }}"

      - alert: CassandraHintsActive
        expr: cassandra_storage_totalhintsinprogress_count > 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Hints actives sur {{ $labels.instance }} — un noeud est probablement indisponible"
```

### 8.5 Grafana

```bash
# Deployer depuis le bastion
cp /opt/mirror/monitoring/grafana-enterprise-11.x.x-1.x86_64.rpm /tmp/
dnf install -y /tmp/grafana-enterprise-11.x.x-1.x86_64.rpm
systemctl enable --now grafana-server
# Acces : http://10.10.3.20:3000 (admin/admin, changer au premier login)
```

Dashboards recommandes (a importer en JSON depuis le bastion) :

| Dashboard | Source | ID Grafana.com |
|---|---|---|
| Cassandra Overview | Communautaire | 14436 |
| Node Exporter Full | Communautaire | 1860 |
| JVM Overview | Communautaire | 8563 |

Procedure d'import air-gapped :

```bash
# Sur machine avec internet
curl -o cassandra-dashboard.json \
  "https://grafana.com/api/dashboards/14436/revisions/latest/download"
# Transferer sur le bastion puis importer via l'API Grafana
curl -X POST http://admin:admin@localhost:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @cassandra-dashboard.json
```

---

## 9. Configuration backup (Medusa)

### 9.1 Installation de Medusa (air-gapped)

```bash
# Sur le bastion (machine avec internet)
pip3 download cassandra-medusa -d /opt/mirror/medusa-packages/

# Transferer sur chaque noeud et installer
pip3 install --no-index --find-links=/opt/mirror/medusa-packages/ cassandra-medusa
```

### 9.2 Configuration Medusa

Fichier `/etc/medusa/medusa.ini` (sur chaque noeud) :

```ini
[cassandra]
config_file = /etc/cassandra/cassandra.yaml
start_cmd = systemctl start cassandra
stop_cmd = systemctl stop cassandra
is_ccm = 0
resolve_ip_addresses = False
use_sudo = true

[storage]
storage_provider = local
base_path = /var/lib/cassandra-backups
fqdn = cass-prod-01.iot.local
backup_grace_period_in_days = 7

[monitoring]
monitoring_provider = local

[grpc]
enabled = 0

[logging]
level = INFO

[checks]
health_check = true
enable_md5_checks = true

[ssh]
# Pour l'orchestration multi-noeud depuis le bastion
cert_file = /home/cassandra-backup/.ssh/id_ed25519
username = cassandra-backup
```

### 9.3 Preparation du stockage backup

```bash
# Sur chaque noeud
mkdir -p /var/lib/cassandra-backups
chown cassandra:cassandra /var/lib/cassandra-backups
chmod 750 /var/lib/cassandra-backups
```

### 9.4 Cron de backup quotidien

Fichier `/etc/cron.d/cassandra-backup` (sur le bastion uniquement) :

```cron
# Backup quotidien a 02:00
0 2 * * * cassandra-backup /usr/local/bin/medusa backup --backup-name=$(date +\%Y\%m\%d) --mode=differential 2>&1 | logger -t medusa-backup

# Purge des backups > 7 jours a 04:00
0 4 * * * cassandra-backup /usr/local/bin/medusa purge --max-backup-age=7 2>&1 | logger -t medusa-purge

# Verification d'integrite hebdomadaire (dimanche 05:00)
0 5 * * 0 cassandra-backup /usr/local/bin/medusa verify --backup-name=latest 2>&1 | logger -t medusa-verify

# Copie vers NAS a 03:00
0 3 * * * cassandra-backup rsync -avz --delete /var/lib/cassandra-backups/ nas.iot.local:/backup/cassandra/ 2>&1 | logger -t medusa-rsync
```

### 9.5 Procedure de restauration

```bash
# --- Restauration complete du cluster ---

# 1. Identifier le backup a restaurer
medusa list-backups

# 2. Arreter le cluster (tous les noeuds)
# Via Ansible: ansible cassandra -m systemd -a "name=cassandra state=stopped"

# 3. Restaurer
medusa restore-cluster --backup-name=20260529 \
  --seed-target=cass-prod-01.iot.local

# 4. Verifier
nodetool status
nodetool describecluster

# --- Restauration d'un seul noeud ---
medusa restore-node --backup-name=20260529 \
  --fqdn=cass-prod-03.iot.local \
  --in-place
```

---

## 10. Procedures operationnelles

### 10.1 Demarrage du cluster

**Ordre de demarrage** : seeds en premier, puis les autres noeuds.

```bash
# 1. Demarrer les seeds (un par un, attendre que chacun rejoigne le ring)
ssh cass-prod-01 "systemctl start cassandra"
# Attendre : nodetool status montre UN (Up Normal) pour le noeud
ssh cass-prod-01 "nodetool status"

ssh cass-prod-03 "systemctl start cassandra"
# Attendre UN
ssh cass-prod-05 "systemctl start cassandra"
# Attendre UN

# 2. Demarrer les noeuds restants
ssh cass-prod-02 "systemctl start cassandra"
ssh cass-prod-04 "systemctl start cassandra"
ssh cass-prod-06 "systemctl start cassandra"

# 3. Verification finale
nodetool status
# Tous les noeuds en UN (Up Normal)
nodetool describecluster
# Aucun noeud en unreachable
```

### 10.2 Arret du cluster

**Ordre d'arret** : noeuds non-seeds en premier, seeds en dernier.

```bash
# 1. Drainer chaque noeud avant arret
# Repeter pour chaque noeud en commencant par les non-seeds
ssh cass-prod-06 "nodetool drain && systemctl stop cassandra"
ssh cass-prod-04 "nodetool drain && systemctl stop cassandra"
ssh cass-prod-02 "nodetool drain && systemctl stop cassandra"

# 2. Arreter les seeds
ssh cass-prod-05 "nodetool drain && systemctl stop cassandra"
ssh cass-prod-03 "nodetool drain && systemctl stop cassandra"
ssh cass-prod-01 "nodetool drain && systemctl stop cassandra"
```

### 10.3 Rolling restart

```bash
#!/bin/bash
# Script de rolling restart
NODES="cass-prod-01 cass-prod-02 cass-prod-03 cass-prod-04 cass-prod-05 cass-prod-06"

for NODE in ${NODES}; do
  echo "=== Redemarrage de ${NODE} ==="

  # 1. Desactiver le gossip (optionnel, evite les faux positifs)
  ssh ${NODE} "nodetool disablegossip"
  sleep 5

  # 2. Drainer
  ssh ${NODE} "nodetool drain"

  # 3. Arreter
  ssh ${NODE} "systemctl stop cassandra"

  # 4. Demarrer
  ssh ${NODE} "systemctl start cassandra"

  # 5. Attendre que le noeud soit UN
  echo "Attente du noeud ${NODE}..."
  until ssh ${NODE} "nodetool status" 2>/dev/null | grep -q "^UN.*$(ssh ${NODE} hostname -I | awk '{print $1}')"; do
    sleep 10
  done

  echo "${NODE} est UP. Attente de 60s avant le prochain noeud..."
  sleep 60
done

echo "Rolling restart termine."
nodetool status
```

### 10.4 Ajout d'un noeud

```bash
# 1. Provisionner le serveur (OS, LUKS, durcissement CIS, TLS — meme playbook Ansible)

# 2. Configurer cassandra.yaml avec les memes seeds, cluster_name, etc.
#    NE PAS ajouter le nouveau noeud comme seed

# 3. Demarrer Cassandra
systemctl start cassandra
# Le noeud rejoindra le ring automatiquement et commencera le streaming

# 4. Surveiller le streaming
nodetool netstats

# 5. Une fois le streaming termine, executer un cleanup sur les ANCIENS noeuds
# (pour supprimer les donnees qui ne leur appartiennent plus)
for NODE in cass-prod-01 cass-prod-02 cass-prod-03 cass-prod-04 cass-prod-05 cass-prod-06; do
  ssh ${NODE} "nodetool cleanup"
done
```

### 10.5 Reparation planifiee

```bash
# Reparation hebdomadaire (cron sur le bastion)
# Repartir les reparations sur la semaine (1 keyspace par jour)
# /etc/cron.d/cassandra-repair

# Lundi : iot_timeseries
0 1 * * 1 cassandra-backup nodetool repair -pr iot_timeseries 2>&1 | logger -t cassandra-repair

# Mardi : iot_alarms
0 1 * * 2 cassandra-backup nodetool repair -pr iot_alarms 2>&1 | logger -t cassandra-repair

# Mercredi : iot_metadata
0 1 * * 3 cassandra-backup nodetool repair -pr iot_metadata 2>&1 | logger -t cassandra-repair

# Jeudi : system_auth
0 1 * * 4 cassandra-backup nodetool repair -pr system_auth 2>&1 | logger -t cassandra-repair
```

> **Note** : `nodetool repair -pr` repare uniquement les plages de tokens principales du noeud, evitant la duplication du travail.

### 10.6 Commandes nodetool essentielles

| Commande | Usage |
|---|---|
| `nodetool status` | Etat du cluster (UN/DN/UJ/UL) |
| `nodetool info` | Info du noeud local (heap, load, uptime) |
| `nodetool describecluster` | Vue globale du cluster (snitch, partitioner, schema) |
| `nodetool tpstats` | Statistiques des thread pools |
| `nodetool cfstats <ks>.<table>` | Stats d'une table (latence, SSTables, tombstones) |
| `nodetool compactionstats` | Compactions en cours |
| `nodetool netstats` | Streaming en cours |
| `nodetool getlogginglevels` | Niveaux de log actuels |
| `nodetool flush <ks>` | Forcer le flush des memtables |
| `nodetool snapshot <ks>` | Snapshot manuel |
| `nodetool clearsnapshot <ks>` | Purger les snapshots |
| `nodetool reloadssl` | Hot-reload des certificats TLS |
| `nodetool repair -pr <ks>` | Reparation (primary range) |

### 10.7 Renouvellement des certificats TLS

```bash
# 1. Regenerer les certificats (script section 5.2)
./gen-node-cert.sh cass-prod-01 10.10.1.11 10.10.2.11 cass-prod-01.iot.local

# 2. Deployer les nouveaux keystores
scp /opt/pki/certs/cass-prod-01/keystore.p12 cass-prod-01:/etc/cassandra/ssl/
scp /opt/pki/certs/cass-prod-01/truststore.p12 cass-prod-01:/etc/cassandra/ssl/

# 3. Hot-reload (sans redemarrage)
ssh cass-prod-01 "nodetool reloadssl"

# 4. Verifier
openssl s_client -connect 10.10.2.11:9042 -showcerts < /dev/null 2>/dev/null | \
  openssl x509 -noout -dates
```

---

## 11. Scripts et fichiers de configuration

### 11.1 Arborescence des fichiers sur un noeud

```
/etc/cassandra/
├── cassandra.yaml
├── cassandra-rackdc.properties
├── cassandra-env.sh
├── jvm17-server.options
├── logback.xml
├── jmxremote.access
├── jmxremote.password
└── ssl/
    ├── keystore.p12
    └── truststore.p12

/opt/jmx_exporter/
├── jmx_prometheus_javaagent.jar
└── cassandra.yml

/var/lib/cassandra/
├── commitlog/           (LUKS)
├── data1/               (LUKS)
├── data2/               (LUKS)
├── data3/               (LUKS)
├── data4/               (LUKS)
├── hints/
└── saved_caches/

/var/log/cassandra/
├── system.log
├── debug.log
├── gc.log
└── audit/

/root/luks-keys/          (permissions 700)
├── luks-commitlog.key
├── luks-data1.key
├── luks-data2.key
├── luks-data3.key
└── luks-data4.key

/root/luks-headers/       (copie de sauvegarde)
├── luks-commitlog-header.bak
├── luks-data1-header.bak
├── luks-data2-header.bak
├── luks-data3-header.bak
└── luks-data4-header.bak
```

### 11.2 Inventaire Ansible

Fichier `inventory/production/hosts.yml` :

```yaml
all:
  children:
    cassandra:
      children:
        rack1:
          hosts:
            cass-prod-01:
              ansible_host: 10.10.3.11
              cassandra_listen_address: 10.10.1.11
              cassandra_rpc_address: 10.10.2.11
              cassandra_rack: rack1
            cass-prod-02:
              ansible_host: 10.10.3.12
              cassandra_listen_address: 10.10.1.12
              cassandra_rpc_address: 10.10.2.12
              cassandra_rack: rack1
        rack2:
          hosts:
            cass-prod-03:
              ansible_host: 10.10.3.13
              cassandra_listen_address: 10.10.1.13
              cassandra_rpc_address: 10.10.2.13
              cassandra_rack: rack2
            cass-prod-04:
              ansible_host: 10.10.3.14
              cassandra_listen_address: 10.10.1.14
              cassandra_rpc_address: 10.10.2.14
              cassandra_rack: rack2
        rack3:
          hosts:
            cass-prod-05:
              ansible_host: 10.10.3.15
              cassandra_listen_address: 10.10.1.15
              cassandra_rpc_address: 10.10.2.15
              cassandra_rack: rack3
            cass-prod-06:
              ansible_host: 10.10.3.16
              cassandra_listen_address: 10.10.1.16
              cassandra_rpc_address: 10.10.2.16
              cassandra_rack: rack3
      vars:
        cassandra_cluster_name: 'iot-cassandra-prod'
        cassandra_dc: dc1
        cassandra_seeds: '10.10.1.11,10.10.1.13,10.10.1.15'
        cassandra_heap_size: 8G
        cassandra_version: '5.0.2'

    monitoring:
      hosts:
        monitoring-01:
          ansible_host: 10.10.3.20

    bastion:
      hosts:
        bastion-01:
          ansible_host: 10.10.3.1
```

### 11.3 Script de verification de sante du cluster

Fichier `/usr/local/bin/cassandra-health-check.sh` :

```bash
#!/bin/bash
set -euo pipefail

echo "=== Cassandra Health Check ==="
echo "Date: $(date)"
echo ""

# 1. Etat du cluster
echo "--- nodetool status ---"
nodetool status
echo ""

# 2. Thread pools
echo "--- Thread Pools (pending > 0) ---"
nodetool tpstats | grep -v "^$" | awk 'NR==1 || $3 > 0'
echo ""

# 3. Compactions
echo "--- Compactions en cours ---"
nodetool compactionstats
echo ""

# 4. Espace disque
echo "--- Espace disque Cassandra ---"
df -h /var/lib/cassandra/data* /var/lib/cassandra/commitlog
echo ""

# 5. NTP
echo "--- Synchronisation NTP ---"
chronyc tracking | grep -E "System time|Last offset"
echo ""

# 6. Certificats TLS
echo "--- Expiration certificat TLS ---"
EXPIRY=$(keytool -list -v -keystore /etc/cassandra/ssl/keystore.p12 \
  -storetype PKCS12 -storepass CHANGE_ME 2>/dev/null | grep "until:" | head -1)
echo "Certificat expire: ${EXPIRY}"
echo ""

# 7. LUKS
echo "--- Volumes LUKS ---"
for vol in luks-commitlog luks-data1 luks-data2 luks-data3 luks-data4; do
  if [ -b "/dev/mapper/${vol}" ]; then
    echo "${vol}: OK (ouvert)"
  else
    echo "${vol}: ERREUR (ferme ou absent)"
  fi
done

echo ""
echo "=== Fin du Health Check ==="
```

---

## 12. Checklist de validation post-installation

### 12.1 Prerequis OS

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 1 | RHEL 9 installe | `cat /etc/redhat-release` | Red Hat Enterprise Linux release 9.x | [ ] |
| 2 | OpenJDK 17 | `java -version` | openjdk 17.0.x | [ ] |
| 3 | THP desactive | `cat /sys/kernel/mm/transparent_hugepage/enabled` | `[never]` | [ ] |
| 4 | Swappiness | `sysctl vm.swappiness` | 1 | [ ] |
| 5 | vm.max_map_count | `sysctl vm.max_map_count` | 1048575 | [ ] |
| 6 | Limites cassandra | `su - cassandra -s /bin/bash -c 'ulimit -n'` | 1048576 | [ ] |
| 7 | SELinux enforcing | `getenforce` | Enforcing | [ ] |
| 8 | Chrony synchronise | `chronyc tracking` | System time < 0.01s | [ ] |
| 9 | Firewalld actif | `systemctl is-active firewalld` | active | [ ] |
| 10 | CIS L1 scan | `oscap xccdf eval ...` | Score > 90% (avec exceptions documentees) | [ ] |

### 12.2 LUKS et stockage

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 11 | Volumes LUKS ouverts | `lsblk` | luks-data1..4, luks-commitlog visibles | [ ] |
| 12 | Montages XFS | `df -h /var/lib/cassandra/*` | Tous les volumes montes | [ ] |
| 13 | Permissions | `ls -la /var/lib/cassandra/` | cassandra:cassandra, 750 | [ ] |
| 14 | Commitlog separe | `lsblk /dev/sdc` | Disque physique distinct | [ ] |
| 15 | Escrow cles LUKS | Verification manuelle | Headers + cles sauvegardes hors-ligne | [ ] |

### 12.3 Cassandra

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 16 | Cassandra demarre | `systemctl is-active cassandra` | active | [ ] |
| 17 | Tous noeuds UN | `nodetool status` | 6 noeuds UN | [ ] |
| 18 | Cluster name | `nodetool describecluster` | iot-cassandra-prod | [ ] |
| 19 | Snitch correct | `nodetool describecluster` | GossipingPropertyFileSnitch | [ ] |
| 20 | Racks corrects | `nodetool status` | 2 noeuds par rack (rack1/2/3) | [ ] |
| 21 | Schema coherent | `nodetool describecluster` | Schema versions: 1 seule version | [ ] |

### 12.4 Securite

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 22 | mTLS internode | `nodetool info` | `Native Transport active: true` | [ ] |
| 23 | TLS client | `cqlsh --ssl 10.10.2.11 -u admin_iot` | Connexion TLS OK | [ ] |
| 24 | Connexion sans TLS rejetee | `cqlsh 10.10.2.11 -u admin_iot` (sans --ssl) | Connexion refusee | [ ] |
| 25 | Compte cassandra desactive | `SELECT * FROM system_auth.roles WHERE role='cassandra';` | login=false | [ ] |
| 26 | system_auth RF=3 | `DESCRIBE KEYSPACE system_auth;` | 'dc1': 3 | [ ] |
| 27 | Audit logging actif | `ls /var/log/cassandra/audit/` | Fichiers de log presents | [ ] |
| 28 | JMX local | `ss -tlnp | grep 7199` | Ecoute sur 127.0.0.1 uniquement | [ ] |
| 29 | Certificat valide | `openssl s_client -connect 10.10.2.11:9042` | Verify return code: 0 | [ ] |

### 12.5 Monitoring

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 30 | JMX Exporter | `curl http://10.10.3.11:9103/metrics` | Metriques Cassandra | [ ] |
| 31 | node_exporter | `curl http://10.10.3.11:9100/metrics` | Metriques OS | [ ] |
| 32 | Prometheus targets | UI Prometheus > Targets | 12 targets UP (6 cassandra + 6 node) | [ ] |
| 33 | Grafana dashboards | UI Grafana | Dashboards charges et fonctionnels | [ ] |
| 34 | Alertmanager | UI Alertmanager | Recepteur configure | [ ] |

### 12.6 Backup

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 35 | Medusa installe | `medusa --version` | Version affichee | [ ] |
| 36 | Backup test | `medusa backup --backup-name=test` | Backup reussi | [ ] |
| 37 | Verify backup | `medusa verify --backup-name=test` | Verification OK | [ ] |
| 38 | Cron configure | `cat /etc/cron.d/cassandra-backup` | Crons presents | [ ] |
| 39 | Copie NAS | `ls /backup/cassandra/ sur le NAS` | Backup present | [ ] |

### 12.7 Test de charge minimal

| # | Verification | Commande | Attendu | OK |
|---|---|---|---|---|
| 40 | Ecriture CQL | `INSERT INTO iot_timeseries.sensor_readings ...` | Succes | [ ] |
| 41 | Lecture CQL | `SELECT FROM iot_timeseries.sensor_readings ...` | Donnees retournees | [ ] |
| 42 | cassandra-stress | `cassandra-stress write n=100000 cl=LOCAL_QUORUM` | Op/s > 10 000 | [ ] |

---

## Annexe A — Creation des keyspaces et tables

Voir le document d'architecture donnees pour le schema CQL complet. Resume des keyspaces :

```cql
CREATE KEYSPACE IF NOT EXISTS iot_timeseries
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_alarms
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

CREATE KEYSPACE IF NOT EXISTS iot_metadata
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

ALTER KEYSPACE system_auth
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};
```

## Annexe B — Alertes consolidees

| Code | Alerte | Source |
|---|---|---|
| OPT-ALERTE-01 | Ne jamais melanger TTL et non-TTL dans une table TWCS | Architecture solution |
| OPT-ALERTE-02 | Pas de backfill sur tables TWCS | Architecture solution |
| OPT-ALERTE-03 | Processus de synchronisation depot miroir | Architecture solution |
| OPT-ALERTE-04 | Ansible Vault pour les secrets | Architecture solution |
| SEC-ALERTE-01 | TLS configure avant le premier demarrage prod | Architecture securite |
| SEC-ALERTE-02 | Escrow cles LUKS obligatoire | Architecture securite |
| SEC-ALERTE-03 | Tester le durcissement CIS en preprod | Architecture securite |
| SEC-ALERTE-04 | Monitoring expiration certificats | Architecture securite |
| SEC-ALERTE-05 | Dimensionner les logs d'audit | Architecture securite |
| SEC-ALERTE-06 | Desactiver le compte cassandra par defaut | Architecture securite |
| SEC-ALERTE-07 | Securiser JMX (LOCAL_JMX ou auth+SSL) | Architecture securite |
| INFRA-ALERTE-01 | Overhead LUKS sur IOPS (5-15%) | Architecture infra |
| INFRA-ALERTE-02 | Pas de RAID sur les donnees Cassandra | Architecture infra |
| INFRA-ALERTE-03 | Commitlog sur disque physique separe | Architecture infra |
| INFRA-ALERTE-04 | Latence internode < 2ms | Architecture infra |
| INFRA-ALERTE-05 | NTP skew < 10ms | Architecture infra |
| INFRA-ALERTE-06 | JMX Exporter +256 Mo heap | Architecture infra |
| INFRA-ALERTE-07 | Backup != replication | Architecture infra |
| INFRA-ALERTE-08 | Test restauration trimestriel | Architecture infra |
| DATA-ALERTE-01 | TTL homogene par table TWCS | Architecture donnees |
| DATA-ALERTE-02 | Agregats pre-calcules | Architecture donnees |
| DATA-ALERTE-04 | gc_grace_seconds < fenetre TWCS | Architecture donnees |
| DATA-ALERTE-06 | Pas de DELETE sur tables TWCS | Architecture donnees |
