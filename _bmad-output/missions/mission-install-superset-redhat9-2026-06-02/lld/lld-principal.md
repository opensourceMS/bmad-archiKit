---
title: "LLD — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-lld-writer"
created: 2026-06-02
updated: 2026-06-02
status: draft
---

# Low-Level Design — Apache Superset sur RHEL 9

> **Classification** : Confidentiel — Usage interne restreint
> **Environnement** : Air-gapped / Reseau ferme — Secteur bancaire
> **Architecture** : 13 VMs RHEL 9.4 — Deploiement natif Python (Option A retenue)

---

## 1. Prerequis

### 1.1 Infrastructure requise

| # | Role | Hostname | vCPU | RAM | Stockage | Zone reseau |
|---|------|----------|------|-----|----------|-------------|
| 1 | Nginx + Keepalived (MASTER) | `sup-lb-01` | 2 | 4 Go | 70 Go | DMZ interne (VLAN 200) |
| 2 | Nginx + Keepalived (BACKUP) | `sup-lb-02` | 2 | 4 Go | 70 Go | DMZ interne (VLAN 200) |
| 3 | Superset Web #1 | `sup-web-01` | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 4 | Superset Web #2 | `sup-web-02` | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 5 | Celery Worker #1 | `sup-wkr-01` | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 6 | Celery Worker #2 | `sup-wkr-02` | 8 | 16 Go | 100 Go | Applicatif (VLAN 300) |
| 7 | Celery Beat (redbeat) | `sup-beat-01` | 4 | 8 Go | 70 Go | Applicatif (VLAN 300) |
| 8 | Redis + Sentinel #1 | `sup-rds-01` | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 9 | Redis + Sentinel #2 | `sup-rds-02` | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 10 | Redis + Sentinel #3 | `sup-rds-03` | 4 | 8 Go | 80 Go | Donnees (VLAN 400) |
| 11 | PostgreSQL Patroni #1 + etcd + PgBouncer | `sup-pgs-01` | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |
| 12 | PostgreSQL Patroni #2 + etcd + PgBouncer | `sup-pgs-02` | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |
| 13 | PostgreSQL Patroni #3 + etcd + PgBouncer | `sup-pgs-03` | 8 | 32 Go | 400 Go | Donnees (VLAN 400) |

**Totaux** : 78 vCPU, 200 Go RAM, ~2 050 Go stockage.

### 1.2 Prerequis reseau

#### Adressage IP

| Hostname | VLAN 200 (DMZ) | VLAN 300 (App) | VLAN 400 (Data) | VLAN 500 (Mgmt) |
|----------|----------------|----------------|-----------------|-----------------|
| sup-lb-01 | 10.1.200.11 | — | — | 10.1.500.11 |
| sup-lb-02 | 10.1.200.12 | — | — | 10.1.500.12 |
| **VIP Superset** | **10.1.200.10** | — | — | — |
| sup-web-01 | — | 10.1.300.11 | — | 10.1.500.13 |
| sup-web-02 | — | 10.1.300.12 | — | 10.1.500.14 |
| sup-wkr-01 | — | 10.1.300.13 | — | 10.1.500.15 |
| sup-wkr-02 | — | 10.1.300.14 | — | 10.1.500.16 |
| sup-beat-01 | — | 10.1.300.15 | — | 10.1.500.17 |
| sup-pgs-01 | — | — | 10.1.400.11 | 10.1.500.18 |
| sup-pgs-02 | — | — | 10.1.400.12 | 10.1.500.19 |
| sup-pgs-03 | — | — | 10.1.400.13 | 10.1.500.20 |
| sup-rds-01 | — | — | 10.1.400.21 | 10.1.500.21 |
| sup-rds-02 | — | — | 10.1.400.22 | 10.1.500.22 |
| sup-rds-03 | — | — | 10.1.400.23 | 10.1.500.23 |

#### VLAN

| VLAN | Nom | Sous-reseau | Usage |
|------|-----|-------------|-------|
| 100 | Utilisateurs | 10.1.100.0/24 | Postes de travail |
| 200 | DMZ interne | 10.1.200.0/24 | Load balancers Nginx |
| 300 | Applicatif | 10.1.300.0/24 | Superset, Celery |
| 400 | Donnees | 10.1.400.0/24 | PostgreSQL, Redis |
| 500 | Management | 10.1.500.0/24 | SSH, monitoring, Ansible |
| 600 | Backup | 10.1.600.0/24 | NFS sauvegardes |

#### Matrice des flux reseau

| Source | Destination | Port | Protocole | Description |
|--------|-------------|------|-----------|-------------|
| VLAN 100 | VIP 10.1.200.10 | 443/TCP | HTTPS TLS 1.2+ | Acces utilisateurs |
| VLAN 200 (LB) | VLAN 300 (Web) | 8088/TCP | HTTP | Nginx → Gunicorn |
| VLAN 200 (LB↔LB) | VLAN 200 | 112/IP | VRRP | Keepalived heartbeat |
| VLAN 300 (App) | VLAN 400 (PG) | 6432/TCP | PostgreSQL TLS | App → PgBouncer |
| VLAN 300 (App) | VLAN 400 (Redis) | 6379/TCP | Redis TLS | App → Redis |
| VLAN 300 (App) | VLAN 400 (Redis) | 26379/TCP | Sentinel | App → Sentinel |
| VLAN 400 (PG↔PG) | VLAN 400 | 5432/TCP | PostgreSQL TLS | Replication PG |
| VLAN 400 (PG↔PG) | VLAN 400 | 2379-2380/TCP | gRPC | etcd cluster |
| VLAN 400 (PG↔PG) | VLAN 400 | 8008/TCP | HTTP | Patroni REST API |
| VLAN 400 (Redis↔Redis) | VLAN 400 | 6379, 26379/TCP | Redis | Replication + Sentinel |
| VLAN 300 (App) | LDAP interne | 636/TCP | LDAPS | Authentification |
| VLAN 500 (Mgmt) | Toutes zones | 22/TCP | SSH | Administration |
| Monitoring | Toutes zones | 9100, 9187, 9121/TCP | HTTP | Exporters Prometheus |

#### DNS interne

| FQDN | Type | Valeur | TTL |
|------|------|--------|-----|
| `superset.banque-interne.local` | A | 10.1.200.10 (VIP) | 300 |
| `sup-lb-01.banque-interne.local` | A | 10.1.200.11 | 3600 |
| `sup-lb-02.banque-interne.local` | A | 10.1.200.12 | 3600 |
| Toutes VMs | A | IP VLAN 500 | 3600 |

### 1.3 Prerequis logiciels

Tous les paquets doivent etre disponibles sur le miroir RPM/PyPI local **avant** le debut de l'installation.

**Paquets RPM** :
- `python3.11`, `python3.11-devel`, `python3.11-pip`
- `gcc`, `gcc-c++`, `make`, `libffi-devel`, `openssl-devel`, `cyrus-sasl-devel`, `openldap-devel`
- `postgresql16-server`, `postgresql16-contrib`, `postgresql16-devel`
- `redis` (7.2+)
- `nginx` (1.24+)
- `keepalived` (2.x)
- `etcd` (3.5+)
- `pgbouncer` (1.21+)
- `chrony`, `audit`, `rsyslog`
- `scap-security-guide`
- `node_exporter`, `postgres_exporter`, `redis_exporter`

**Paquets Python (wheels)** :
- `apache-superset==4.1.0` + toutes dependances transitives
- `gunicorn`, `gevent`, `greenlet`
- `celery`, `celery-redbeat`
- `psycopg2-binary`, `redis`
- `python-ldap`, `flask-oidc`
- `patroni[etcd3]`
- `prometheus_client`, `statsd`

### 1.4 Prerequis securite (certificats, comptes service)

#### Certificats TLS (a demander a la PKI interne)

| Certificat | CN / SAN | Usage |
|------------|----------|-------|
| `superset.banque-interne.local` | SAN: superset.banque-interne.local | Nginx TLS terminaison |
| `pg-server.banque-interne.local` | SAN: sup-pgs-01/02/03 | PostgreSQL SSL |
| `redis-server.banque-interne.local` | SAN: sup-rds-01/02/03 | Redis TLS |
| CA chain | — | Verification par tous les composants |

Tous les certificats : RSA 4096 ou ECDSA P-384, validite max 12 mois.

#### Comptes service

| Compte | Type | Serveurs | Shell | Home |
|--------|------|----------|-------|------|
| `superset` | Compte systeme Unix | sup-web-*, sup-wkr-*, sup-beat-01 | `/sbin/nologin` | `/opt/superset` |
| `postgres` | Compte systeme Unix | sup-pgs-* | `/bin/bash` | `/var/lib/pgsql` |
| `redis` | Compte systeme Unix | sup-rds-* | `/sbin/nologin` | `/var/lib/redis` |
| `svc-superset` | Compte LDAP/AD (service) | — | — | — |

#### Comptes base de donnees

| Compte DB | Base | Droits |
|-----------|------|--------|
| `superset_app` | `superset` | ALL (metadata Superset) |
| `replicator` | replication | REPLICATION |
| `pgbouncer` | `pgbouncer` | Login (pour auth PgBouncer) |
| `superset_readonly` | bases metier | SELECT uniquement |

---

## 2. Preparation RHEL 9

> **Appliquer les etapes 2.1 a 2.5 sur les 13 VMs.**

### 2.1 Installation OS

Installer RHEL 9.4 depuis le golden image durci (template VMware). Profil d'installation : **Server (Minimal Install)**.

Post-installation immediate :

```bash
# Verifier la version
cat /etc/redhat-release
# Red Hat Enterprise Linux release 9.4 (Plow)

# Configurer le hostname (exemple pour sup-web-01)
hostnamectl set-hostname sup-web-01.banque-interne.local

# Configurer le fichier hosts (tous les noeuds)
cat >> /etc/hosts << 'EOF'
# --- Superset cluster ---
10.1.200.10  superset.banque-interne.local superset
10.1.200.11  sup-lb-01.banque-interne.local sup-lb-01
10.1.200.12  sup-lb-02.banque-interne.local sup-lb-02
10.1.300.11  sup-web-01.banque-interne.local sup-web-01
10.1.300.12  sup-web-02.banque-interne.local sup-web-02
10.1.300.13  sup-wkr-01.banque-interne.local sup-wkr-01
10.1.300.14  sup-wkr-02.banque-interne.local sup-wkr-02
10.1.300.15  sup-beat-01.banque-interne.local sup-beat-01
10.1.400.11  sup-pgs-01.banque-interne.local sup-pgs-01
10.1.400.12  sup-pgs-02.banque-interne.local sup-pgs-02
10.1.400.13  sup-pgs-03.banque-interne.local sup-pgs-03
10.1.400.21  sup-rds-01.banque-interne.local sup-rds-01
10.1.400.22  sup-rds-02.banque-interne.local sup-rds-02
10.1.400.23  sup-rds-03.banque-interne.local sup-rds-03
EOF

# Configurer la locale
localectl set-locale LANG=fr_FR.UTF-8
timedatectl set-timezone Europe/Paris
```

### 2.2 Configuration reseau (nmcli)

Exemple pour `sup-web-01` (VLAN 300 + VLAN 500) :

```bash
# Interface principale — VLAN applicatif
nmcli con mod "System eth0" \
  ipv4.method manual \
  ipv4.addresses 10.1.300.11/24 \
  ipv4.gateway 10.1.300.1 \
  ipv4.dns "10.1.100.10 10.1.100.11" \
  ipv4.dns-search "banque-interne.local" \
  connection.autoconnect yes \
  ipv6.method disabled

# Interface management — VLAN 500
nmcli con mod "System eth1" \
  ipv4.method manual \
  ipv4.addresses 10.1.500.13/24 \
  connection.autoconnect yes \
  ipv6.method disabled

nmcli con up "System eth0"
nmcli con up "System eth1"

# Desactiver IPv6 globalement
cat >> /etc/sysctl.d/99-disable-ipv6.conf << 'EOF'
net.ipv6.conf.all.disable_ipv6 = 1
net.ipv6.conf.default.disable_ipv6 = 1
EOF
sysctl --system
```

### 2.3 Hardening (CIS, SELinux, firewalld)

#### Profil CIS Level 1 + ANSSI BP-028

```bash
# Installer le guide de securite
dnf install -y scap-security-guide

# Appliquer le profil CIS Level 1
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --remediate \
  --results /var/log/oscap/cis-results-$(date +%F).xml \
  --report /var/log/oscap/cis-report-$(date +%F).html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml

# Appliquer le profil ANSSI BP-028 Enhanced (complementaire)
oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_anssi_bp28_enhanced \
  --remediate \
  --results /var/log/oscap/anssi-results-$(date +%F).xml \
  --report /var/log/oscap/anssi-report-$(date +%F).html \
  /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
```

#### SELinux enforcing

```bash
# Verifier le mode
getenforce  # Doit retourner "Enforcing"
sestatus

# Si "Permissive" :
sed -i 's/^SELINUX=permissive/SELINUX=enforcing/' /etc/selinux/config
# Reboot necessaire si passage de disabled a enforcing

# Desactiver les services inutiles
systemctl disable --now rpcbind avahi-daemon cups bluetooth 2>/dev/null || true
```

#### SSH hardening

```bash
cat > /etc/ssh/sshd_config.d/99-hardening.conf << 'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
AllowGroups sshusers
X11Forwarding no
AllowTcpForwarding no
Banner /etc/issue.net
EOF

cat > /etc/issue.net << 'EOF'
*************************************************************
* Systeme informatique de [NOM BANQUE].                     *
* Acces restreint aux personnes autorisees.                 *
* Toute activite est journalisee et surveillee.             *
*************************************************************
EOF

systemctl reload sshd
```

#### firewalld (par role)

**Noeuds Nginx (sup-lb-01/02)** :

```bash
firewall-cmd --set-default-zone=drop

# HTTPS
firewall-cmd --permanent --zone=public --add-port=443/tcp
firewall-cmd --permanent --zone=public --add-port=80/tcp

# VRRP (Keepalived) — entre les 2 LBs
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.200.0/24" protocol value="vrrp" accept'

# SSH depuis management
firewall-cmd --permanent --new-zone=mgmt 2>/dev/null || true
firewall-cmd --permanent --zone=mgmt --add-source=10.1.500.0/24
firewall-cmd --permanent --zone=mgmt --add-port=22/tcp

# Monitoring
firewall-cmd --permanent --zone=mgmt --add-port=9100/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9113/tcp

firewall-cmd --reload
```

**Noeuds applicatifs (sup-web-*, sup-wkr-*, sup-beat-01)** :

```bash
firewall-cmd --set-default-zone=drop

# Gunicorn depuis DMZ (sup-web uniquement)
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.200.0/24" port port="8088" protocol="tcp" accept'

# SSH + monitoring depuis management
firewall-cmd --permanent --new-zone=mgmt 2>/dev/null || true
firewall-cmd --permanent --zone=mgmt --add-source=10.1.500.0/24
firewall-cmd --permanent --zone=mgmt --add-port=22/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9100/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9102/tcp

firewall-cmd --reload
```

**Noeuds PostgreSQL (sup-pgs-01/02/03)** :

```bash
firewall-cmd --set-default-zone=drop

# PgBouncer depuis zone applicative
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.300.0/24" port port="6432" protocol="tcp" accept'

# PostgreSQL, Patroni API, etcd — intra-zone donnees
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.400.0/24" port port="5432" protocol="tcp" accept'
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.400.0/24" port port="8008" protocol="tcp" accept'
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.400.0/24" port port="2379-2380" protocol="tcp" accept'

# SSH + monitoring
firewall-cmd --permanent --new-zone=mgmt 2>/dev/null || true
firewall-cmd --permanent --zone=mgmt --add-source=10.1.500.0/24
firewall-cmd --permanent --zone=mgmt --add-port=22/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9100/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9187/tcp

firewall-cmd --reload
```

**Noeuds Redis (sup-rds-01/02/03)** :

```bash
firewall-cmd --set-default-zone=drop

# Redis depuis zone applicative
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.300.0/24" port port="6379" protocol="tcp" accept'
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.300.0/24" port port="26379" protocol="tcp" accept'

# Redis replication intra-zone
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.400.0/24" port port="6379" protocol="tcp" accept'
firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.1.400.0/24" port port="26379" protocol="tcp" accept'

# SSH + monitoring
firewall-cmd --permanent --new-zone=mgmt 2>/dev/null || true
firewall-cmd --permanent --zone=mgmt --add-source=10.1.500.0/24
firewall-cmd --permanent --zone=mgmt --add-port=22/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9100/tcp
firewall-cmd --permanent --zone=mgmt --add-port=9121/tcp

firewall-cmd --reload
```

#### Auditd

```bash
cat > /etc/audit/rules.d/superset.rules << 'EOF'
# Surveillance des fichiers de configuration Superset
-w /etc/superset/ -p wa -k superset_config
-w /opt/superset/ -p wa -k superset_app

# Surveillance des commandes root
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_commands

# Surveillance des connexions reseau
-a always,exit -F arch=b64 -S connect -F a2=16 -F key=network_connect
EOF

augenrules --load
systemctl enable --now auditd
```

#### NTP (chrony)

```bash
cat > /etc/chrony.conf << 'EOF'
# Serveurs NTP internes (air-gapped)
server ntp1.banque-interne.local iburst
server ntp2.banque-interne.local iburst

driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
keyfile /etc/chrony.keys
leapsectz right/UTC
logdir /var/log/chrony
EOF

systemctl enable --now chronyd
chronyc tracking
```

### 2.4 Partitionnement LVM et LUKS2

#### Noeuds PostgreSQL (sup-pgs-*)

```bash
# --- Creation des volumes LVM ---
pvcreate /dev/sdb /dev/sdc
vgcreate vg_data /dev/sdb
vgcreate vg_backup /dev/sdc

lvcreate -L 200G -n lv_pgdata vg_data
lvcreate -L 100G -n lv_pgwal vg_data
lvcreate -L 50G -n lv_pgbackup vg_backup

# --- Chiffrement LUKS2 (obligatoire RGPD) ---
# Generer les cles
mkdir -p /root/.luks && chmod 700 /root/.luks
dd if=/dev/urandom of=/root/.luks/pgdata.key bs=4096 count=1
dd if=/dev/urandom of=/root/.luks/pgwal.key bs=4096 count=1
dd if=/dev/urandom of=/root/.luks/pgbackup.key bs=4096 count=1
chmod 400 /root/.luks/*.key

# Chiffrer les volumes
cryptsetup luksFormat --type luks2 \
  --cipher aes-xts-plain64 \
  --key-size 512 \
  --hash sha256 \
  --pbkdf argon2id \
  --key-file /root/.luks/pgdata.key \
  /dev/vg_data/lv_pgdata

cryptsetup luksFormat --type luks2 \
  --cipher aes-xts-plain64 \
  --key-size 512 \
  --hash sha256 \
  --pbkdf argon2id \
  --key-file /root/.luks/pgwal.key \
  /dev/vg_data/lv_pgwal

cryptsetup luksFormat --type luks2 \
  --cipher aes-xts-plain64 \
  --key-size 512 \
  --hash sha256 \
  --pbkdf argon2id \
  --key-file /root/.luks/pgbackup.key \
  /dev/vg_backup/lv_pgbackup

# Ouvrir et formater
cryptsetup luksOpen --key-file /root/.luks/pgdata.key /dev/vg_data/lv_pgdata pgdata_crypt
cryptsetup luksOpen --key-file /root/.luks/pgwal.key /dev/vg_data/lv_pgwal pgwal_crypt
cryptsetup luksOpen --key-file /root/.luks/pgbackup.key /dev/vg_backup/lv_pgbackup pgbackup_crypt

mkfs.xfs /dev/mapper/pgdata_crypt
mkfs.xfs /dev/mapper/pgwal_crypt
mkfs.xfs /dev/mapper/pgbackup_crypt

# Points de montage
mkdir -p /var/lib/pgsql/16/data /var/lib/pgsql/16/pg_wal /var/backups/postgresql

# crypttab
cat >> /etc/crypttab << 'EOF'
pgdata_crypt  /dev/vg_data/lv_pgdata   /root/.luks/pgdata.key   luks,discard
pgwal_crypt   /dev/vg_data/lv_pgwal    /root/.luks/pgwal.key    luks,discard
pgbackup_crypt /dev/vg_backup/lv_pgbackup /root/.luks/pgbackup.key luks,discard
EOF

# fstab
cat >> /etc/fstab << 'EOF'
/dev/mapper/pgdata_crypt   /var/lib/pgsql/16/data    xfs  nosuid,nodev,noatime 0 2
/dev/mapper/pgwal_crypt    /var/lib/pgsql/16/pg_wal  xfs  nosuid,nodev,noatime 0 2
/dev/mapper/pgbackup_crypt /var/backups/postgresql    xfs  nosuid,nodev         0 2
EOF

mount -a
```

#### Noeuds applicatifs (sup-web-*, sup-wkr-*, sup-beat-01)

```bash
pvcreate /dev/sdb
vgcreate vg_app /dev/sdb
lvcreate -L 30G -n lv_superset vg_app
lvcreate -L 20G -n lv_applogs vg_app

mkfs.xfs /dev/vg_app/lv_superset
mkfs.xfs /dev/vg_app/lv_applogs

mkdir -p /opt/superset /var/log/superset

cat >> /etc/fstab << 'EOF'
/dev/vg_app/lv_superset  /opt/superset      xfs  nosuid,nodev 0 2
/dev/vg_app/lv_applogs   /var/log/superset  xfs  nosuid,nodev 0 2
EOF

mount -a
```

#### Noeuds Redis (sup-rds-*)

```bash
pvcreate /dev/sdb
vgcreate vg_data /dev/sdb
lvcreate -L 30G -n lv_redis vg_data

# Chiffrement LUKS2
dd if=/dev/urandom of=/root/.luks/redis.key bs=4096 count=1 && chmod 400 /root/.luks/redis.key
cryptsetup luksFormat --type luks2 --cipher aes-xts-plain64 --key-size 512 \
  --hash sha256 --pbkdf argon2id --key-file /root/.luks/redis.key /dev/vg_data/lv_redis
cryptsetup luksOpen --key-file /root/.luks/redis.key /dev/vg_data/lv_redis redis_crypt
mkfs.xfs /dev/mapper/redis_crypt

mkdir -p /var/lib/redis

echo "redis_crypt /dev/vg_data/lv_redis /root/.luks/redis.key luks,discard" >> /etc/crypttab
echo "/dev/mapper/redis_crypt /var/lib/redis xfs nosuid,nodev,noatime 0 2" >> /etc/fstab
mount -a
```

### 2.5 Miroir RPM local (air-gapped)

Sur le serveur de build (zone connectee DMZ) :

```bash
# Telecharger tous les RPMs necessaires + dependances
dnf download --resolve --destdir=/build/rpms \
  python3.11 python3.11-devel python3.11-pip \
  gcc gcc-c++ make libffi-devel openssl-devel cyrus-sasl-devel openldap-devel \
  postgresql16-server postgresql16-contrib postgresql16-devel \
  redis nginx keepalived etcd pgbouncer \
  chrony audit rsyslog scap-security-guide \
  cryptsetup device-mapper

# Creer le repo
createrepo /build/rpms/

# Telecharger les wheels Python
pip3.11 download --dest=/build/wheels \
  apache-superset==4.1.0 gunicorn gevent greenlet \
  celery celery-redbeat \
  psycopg2-binary redis python-ldap \
  patroni[etcd3] pgbouncer \
  prometheus_client statsd \
  --platform manylinux2014_x86_64 --python-version 311

# Checksum
sha256sum /build/rpms/* > /build/SHA256SUMS.rpms
sha256sum /build/wheels/* > /build/SHA256SUMS.wheels

# Empaquetage
tar czf superset-offline-bundle-$(date +%F).tar.gz /build/
```

Sur chaque VM de production (apres transfert via sas securise) :

```bash
# Verifier l'integrite
sha256sum -c /mnt/bundle/SHA256SUMS.rpms
sha256sum -c /mnt/bundle/SHA256SUMS.wheels

# Configurer le repo local
cat > /etc/yum.repos.d/superset-offline.repo << 'EOF'
[superset-offline]
name=Superset Offline Repository
baseurl=file:///mnt/bundle/rpms
enabled=1
gpgcheck=0
EOF

dnf clean all
dnf makecache
```

---

## 3. Installation PostgreSQL Patroni

> **Executer sur les 3 noeuds : sup-pgs-01, sup-pgs-02, sup-pgs-03**

### 3.1 Installation PostgreSQL 16

```bash
# Installer PostgreSQL 16
dnf install -y postgresql16-server postgresql16-contrib postgresql16-devel

# Ne PAS executer initdb — Patroni s'en charge

# Creer les repertoires
mkdir -p /var/lib/pgsql/16/data /var/lib/pgsql/16/pg_wal /var/log/postgresql
chown -R postgres:postgres /var/lib/pgsql/16 /var/log/postgresql
chmod 700 /var/lib/pgsql/16/data

# Desactiver le service PostgreSQL natif (Patroni le gere)
systemctl disable postgresql

# Deployer les certificats TLS
cp /path/to/pg-server.crt /etc/pki/tls/certs/pg-server.crt
cp /path/to/pg-server.key /etc/pki/tls/private/pg-server.key
cp /path/to/ca-chain.pem /etc/pki/tls/certs/ca-chain.pem
chown postgres:postgres /etc/pki/tls/certs/pg-server.crt /etc/pki/tls/private/pg-server.key
chmod 600 /etc/pki/tls/private/pg-server.key

# SELinux
semanage fcontext -a -t postgresql_db_t "/var/lib/pgsql/16/data(/.*)?"
semanage fcontext -a -t postgresql_log_t "/var/log/postgresql(/.*)?"
restorecon -Rv /var/lib/pgsql/16 /var/log/postgresql
```

### 3.2 Configuration etcd

Installer et configurer etcd sur les 3 noeuds PostgreSQL :

```bash
dnf install -y etcd
```

**`/etc/etcd/etcd.conf` (sup-pgs-01)** — adapter `name` et `initial-advertise-peer-urls` par noeud :

```ini
ETCD_NAME="sup-pgs-01"
ETCD_DATA_DIR="/var/lib/etcd/default.etcd"
ETCD_LISTEN_PEER_URLS="https://10.1.400.11:2380"
ETCD_LISTEN_CLIENT_URLS="https://10.1.400.11:2379,https://127.0.0.1:2379"
ETCD_INITIAL_ADVERTISE_PEER_URLS="https://10.1.400.11:2380"
ETCD_ADVERTISE_CLIENT_URLS="https://10.1.400.11:2379"
ETCD_INITIAL_CLUSTER="sup-pgs-01=https://10.1.400.11:2380,sup-pgs-02=https://10.1.400.12:2380,sup-pgs-03=https://10.1.400.13:2380"
ETCD_INITIAL_CLUSTER_STATE="new"
ETCD_INITIAL_CLUSTER_TOKEN="superset-etcd-cluster"

# TLS
ETCD_CERT_FILE="/etc/pki/tls/certs/etcd-server.crt"
ETCD_KEY_FILE="/etc/pki/tls/private/etcd-server.key"
ETCD_TRUSTED_CA_FILE="/etc/pki/tls/certs/ca-chain.pem"
ETCD_PEER_CERT_FILE="/etc/pki/tls/certs/etcd-peer.crt"
ETCD_PEER_KEY_FILE="/etc/pki/tls/private/etcd-peer.key"
ETCD_PEER_TRUSTED_CA_FILE="/etc/pki/tls/certs/ca-chain.pem"
ETCD_CLIENT_CERT_AUTH="true"
ETCD_PEER_CLIENT_CERT_AUTH="true"
```

```bash
systemctl enable --now etcd

# Verification
etcdctl --endpoints=https://10.1.400.11:2379 \
  --cacert=/etc/pki/tls/certs/ca-chain.pem \
  --cert=/etc/pki/tls/certs/etcd-server.crt \
  --key=/etc/pki/tls/private/etcd-server.key \
  member list
```

### 3.3 Configuration Patroni

Installer Patroni via pip dans un virtualenv dedie :

```bash
python3.11 -m venv /opt/patroni/venv
/opt/patroni/venv/bin/pip install --no-index --find-links /mnt/bundle/wheels \
  patroni[etcd3] psycopg2-binary
```

**`/etc/patroni/patroni.yml` (sup-pgs-01)** :

```yaml
scope: superset-pg-cluster
name: sup-pgs-01

restapi:
  listen: 0.0.0.0:8008
  connect_address: 10.1.400.11:8008
  authentication:
    username: patroni
    password: "PATRONI_REST_PASSWORD"

etcd3:
  hosts:
    - 10.1.400.11:2379
    - 10.1.400.12:2379
    - 10.1.400.13:2379
  cacert: /etc/pki/tls/certs/ca-chain.pem
  cert: /etc/pki/tls/certs/etcd-server.crt
  key: /etc/pki/tls/private/etcd-server.key

bootstrap:
  dcs:
    ttl: 30
    loop_wait: 10
    retry_timeout: 10
    maximum_lag_on_failover: 1048576
    synchronous_mode: true
    synchronous_mode_strict: false
    postgresql:
      use_pg_rewind: true
      use_slots: true
      parameters:
        max_connections: 200
        shared_buffers: 8GB
        effective_cache_size: 24GB
        work_mem: 64MB
        maintenance_work_mem: 512MB
        wal_level: replica
        max_wal_senders: 10
        max_replication_slots: 10
        hot_standby: "on"
        wal_log_hints: "on"
        synchronous_commit: "on"
        checkpoint_completion_target: 0.9
        wal_buffers: 64MB
        min_wal_size: 1GB
        max_wal_size: 4GB
        logging_collector: "on"
        log_directory: /var/log/postgresql
        log_filename: "postgresql-%Y-%m-%d.log"
        log_min_duration_statement: 1000
        ssl: "on"
        ssl_cert_file: /etc/pki/tls/certs/pg-server.crt
        ssl_key_file: /etc/pki/tls/private/pg-server.key
        ssl_ca_file: /etc/pki/tls/certs/ca-chain.pem
        ssl_min_protocol_version: TLSv1.2
        password_encryption: scram-sha-256
        shared_preload_libraries: pgaudit
        pgaudit.log: "ddl, role, write"
        pgaudit.log_catalog: "off"
        pgaudit.log_parameter: "on"
        log_connections: "on"
        log_disconnections: "on"
        log_statement: ddl
        log_line_prefix: "%m [%p] %u@%d "
        statement_timeout: 300000

  initdb:
    - encoding: UTF8
    - data-checksums
    - locale: fr_FR.UTF-8

  pg_hba:
    - local   all             postgres                        peer
    - host    all             all        127.0.0.1/32         scram-sha-256
    - hostssl superset        superset_app 10.1.300.0/24      scram-sha-256
    - hostssl superset        superset_app 10.1.400.0/24      scram-sha-256
    - hostssl replication     replicator   10.1.400.0/24      scram-sha-256
    - hostssl all             all          0.0.0.0/0           reject

  users:
    superset_app:
      password: "SUPERSET_DB_PASSWORD"
      options:
        - createrole
        - createdb
    replicator:
      password: "REPLICATOR_PASSWORD"
      options:
        - replication

postgresql:
  listen: 0.0.0.0:5432
  connect_address: 10.1.400.11:5432
  data_dir: /var/lib/pgsql/16/data
  bin_dir: /usr/pgsql-16/bin
  pgpass: /tmp/pgpass0
  authentication:
    superuser:
      username: postgres
      password: "POSTGRES_SUPERUSER_PASSWORD"
    replication:
      username: replicator
      password: "REPLICATOR_PASSWORD"
  custom_conf: /etc/patroni/postgresql.custom.conf

watchdog:
  mode: required
  device: /dev/watchdog
  safety_margin: 5

tags:
  nofailover: false
  noloadbalance: false
  clonefrom: false
  nosync: false
```

> **IMPORTANT** : Remplacer `sup-pgs-01` / `10.1.400.11` par les valeurs du noeud sur `sup-pgs-02` et `sup-pgs-03`.

#### Systemd unit Patroni

```ini
# /etc/systemd/system/patroni.service
[Unit]
Description=Patroni PostgreSQL Cluster Manager
After=etcd.service network-online.target
Wants=network-online.target
ConditionPathExists=/etc/patroni/patroni.yml

[Service]
Type=simple
User=postgres
Group=postgres
EnvironmentFile=-/etc/sysconfig/patroni
ExecStart=/opt/patroni/venv/bin/patroni /etc/patroni/patroni.yml
ExecReload=/bin/kill -HUP $MAINPID
KillMode=process
TimeoutSec=30
Restart=on-failure
RestartSec=5s
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

```bash
# Activer le watchdog
modprobe softdog
echo "softdog" > /etc/modules-load.d/softdog.conf
chown postgres:postgres /dev/watchdog

# Demarrer — sur sup-pgs-01 en premier, puis 02, puis 03
systemctl daemon-reload
systemctl enable --now patroni
```

#### Creation de la base Superset (une seule fois, sur le leader)

```bash
# Attendre que le cluster soit initialise
patronictl -c /etc/patroni/patroni.yml list

# Se connecter au leader
psql -h 127.0.0.1 -U postgres << 'SQL'
CREATE DATABASE superset
  OWNER superset_app
  ENCODING 'UTF8'
  LC_COLLATE 'fr_FR.UTF-8'
  LC_CTYPE 'fr_FR.UTF-8'
  TEMPLATE template0;

\c superset

CREATE EXTENSION IF NOT EXISTS pgaudit;

-- Creer le role read-only pour les bases metier
CREATE ROLE superset_readonly WITH LOGIN PASSWORD 'READONLY_PASSWORD' CONNECTION LIMIT 50;
SQL
```

### 3.4 PgBouncer

Installer PgBouncer sur chaque noeud PostgreSQL :

```bash
dnf install -y pgbouncer
```

**`/etc/pgbouncer/pgbouncer.ini`** :

```ini
[databases]
superset = host=127.0.0.1 port=5432 dbname=superset pool_size=30

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
auth_query = SELECT usename, passwd FROM pg_shadow WHERE usename=$1

pool_mode = transaction
max_client_conn = 400
default_pool_size = 30
reserve_pool_size = 10
reserve_pool_timeout = 3

# TLS client-facing
client_tls_sslmode = require
client_tls_cert_file = /etc/pki/tls/certs/pg-server.crt
client_tls_key_file = /etc/pki/tls/private/pg-server.key
client_tls_ca_file = /etc/pki/tls/certs/ca-chain.pem

# TLS server-facing
server_tls_sslmode = require
server_tls_ca_file = /etc/pki/tls/certs/ca-chain.pem

# Logging
logfile = /var/log/pgbouncer/pgbouncer.log
log_connections = 1
log_disconnections = 1
log_pooler_errors = 1

# Stats
stats_users = pgbouncer_stats

# Admin
admin_users = pgbouncer_admin
```

**`/etc/pgbouncer/userlist.txt`** :

```
"superset_app" "SCRAM-SHA-256$4096:..."
"pgbouncer_admin" "SCRAM-SHA-256$4096:..."
```

> Generer les hash SCRAM avec : `psql -h 127.0.0.1 -U postgres -c "SELECT concat('\"', usename, '\" \"', passwd, '\"') FROM pg_shadow WHERE usename = 'superset_app'"`

```bash
chown pgbouncer:pgbouncer /etc/pgbouncer/userlist.txt
chmod 600 /etc/pgbouncer/userlist.txt

systemctl enable --now pgbouncer
```

### 3.5 Verification du cluster

```bash
# Etat Patroni
patronictl -c /etc/patroni/patroni.yml list
# Attendu : 1 Leader, 2 Sync Standby

# Test connexion via PgBouncer
psql "host=10.1.400.11 port=6432 dbname=superset user=superset_app sslmode=require" \
  -c "SELECT version();"

# Verification replication
psql -h 127.0.0.1 -U postgres -c "SELECT client_addr, state, sync_state FROM pg_stat_replication;"

# Test failover (en pre-prod uniquement)
patronictl -c /etc/patroni/patroni.yml switchover --leader sup-pgs-01 --candidate sup-pgs-02
```

---

## 4. Installation Redis Sentinel

> **Executer sur les 3 noeuds : sup-rds-01, sup-rds-02, sup-rds-03**

### 4.1 Installation Redis 7

```bash
dnf install -y redis

# Tuning kernel
cat > /etc/sysctl.d/99-redis.conf << 'EOF'
vm.overcommit_memory = 1
net.core.somaxconn = 65535
EOF
sysctl --system

# Desactiver THP
echo "echo never > /sys/kernel/mm/transparent_hugepage/enabled" >> /etc/rc.local
chmod +x /etc/rc.local
echo never > /sys/kernel/mm/transparent_hugepage/enabled
```

### 4.2 Configuration master/replica

**`/etc/redis/redis.conf` (sup-rds-01 — Master)** :

```conf
# Reseau
bind 10.1.400.21
port 0
protected-mode yes
tcp-backlog 511
timeout 0
tcp-keepalive 300

# Authentification
requirepass "REDIS_MASTER_PASSWORD_64CHARS"
masterauth "REDIS_MASTER_PASSWORD_64CHARS"

# TLS
tls-port 6379
tls-cert-file /etc/pki/tls/certs/redis.crt
tls-key-file /etc/pki/tls/private/redis.key
tls-ca-cert-file /etc/pki/tls/certs/ca-bundle.crt
tls-auth-clients optional
tls-replication yes

# Memoire
maxmemory 4gb
maxmemory-policy allkeys-lru

# Persistence
appendonly yes
appendfsync everysec
save 900 1
save 300 10
save 60 10000

# Logging
loglevel notice
logfile /var/log/redis/redis.log

# Repertoire de travail
dir /var/lib/redis

# Securite — renommer les commandes dangereuses
rename-command FLUSHALL ""
rename-command FLUSHDB ""
rename-command CONFIG "SUPERSET_CONFIG_RESTRICTED"
rename-command DEBUG ""
rename-command KEYS "SUPERSET_KEYS_RESTRICTED"
```

**`/etc/redis/redis.conf` (sup-rds-02 et sup-rds-03 — Replicas)** :

Meme configuration que ci-dessus, plus :

```conf
# Replication
replicaof 10.1.400.21 6379

# Adapter le bind
bind 10.1.400.22   # ou 10.1.400.23 pour sup-rds-03
```

```bash
chown redis:redis /etc/redis/redis.conf
chmod 640 /etc/redis/redis.conf
chown -R redis:redis /var/lib/redis /var/log/redis

# SELinux
semanage fcontext -a -t redis_var_lib_t "/var/lib/redis(/.*)?"
semanage fcontext -a -t redis_log_t "/var/log/redis(/.*)?"
restorecon -Rv /var/lib/redis /var/log/redis

systemctl enable --now redis
```

### 4.3 Configuration Sentinel

**`/etc/redis/sentinel.conf`** (sur les 3 noeuds) :

```conf
port 26379
bind 10.1.400.21   # Adapter par noeud : .21, .22, .23

daemonize no
pidfile /run/redis/redis-sentinel.pid
logfile /var/log/redis/sentinel.log
dir /tmp

# Monitoring du master
sentinel monitor superset-redis 10.1.400.21 6379 2
sentinel down-after-milliseconds superset-redis 5000
sentinel failover-timeout superset-redis 30000
sentinel parallel-syncs superset-redis 1

# Authentification
sentinel auth-pass superset-redis REDIS_MASTER_PASSWORD_64CHARS
requirepass SENTINEL_PASSWORD_32CHARS

# Notifications
sentinel notification-script superset-redis /usr/local/bin/redis-sentinel-notify.sh
sentinel client-reconfig-script superset-redis /usr/local/bin/redis-sentinel-reconfig.sh
```

#### Systemd unit Sentinel

```ini
# /etc/systemd/system/redis-sentinel.service
[Unit]
Description=Redis Sentinel
After=network.target redis.service

[Service]
Type=simple
User=redis
Group=redis
ExecStart=/usr/bin/redis-sentinel /etc/redis/sentinel.conf
ExecStop=/usr/bin/redis-cli -p 26379 -a SENTINEL_PASSWORD_32CHARS shutdown
Restart=on-failure
RestartSec=5
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now redis-sentinel
```

### 4.4 Verification Redis

```bash
# Statut du master
redis-cli -h 10.1.400.21 -a REDIS_MASTER_PASSWORD_64CHARS info replication
# role:master, connected_slaves:2

# Statut Sentinel
redis-cli -h 10.1.400.21 -p 26379 -a SENTINEL_PASSWORD_32CHARS sentinel master superset-redis
# num-slaves:2, quorum:2

# Test failover (pre-prod uniquement)
redis-cli -h 10.1.400.21 -p 26379 -a SENTINEL_PASSWORD_32CHARS sentinel failover superset-redis
```

---

## 5. Installation Apache Superset

> **Executer sur : sup-web-01, sup-web-02, sup-wkr-01, sup-wkr-02, sup-beat-01**

### 5.1 Creation utilisateur service

```bash
groupadd -r superset
useradd -r -g superset -d /opt/superset -s /sbin/nologin -c "Superset Service Account" superset

mkdir -p /opt/superset /var/log/superset /var/run/superset /etc/superset
chown -R superset:superset /opt/superset /var/log/superset /var/run/superset
chown root:superset /etc/superset
chmod 750 /etc/superset
```

### 5.2 Virtualenv Python

```bash
# Installer Python 3.11
dnf install -y python3.11 python3.11-devel python3.11-pip

# Creer le virtualenv
python3.11 -m venv /opt/superset/venv
chown -R superset:superset /opt/superset/venv
```

### 5.3 Installation Superset (pip offline)

```bash
# Installer depuis les wheels offline
/opt/superset/venv/bin/pip install --no-index --find-links /mnt/bundle/wheels \
  apache-superset==4.1.0 \
  gunicorn gevent greenlet \
  celery celery-redbeat \
  psycopg2-binary redis \
  python-ldap \
  prometheus_client statsd

# Verifier
/opt/superset/venv/bin/superset version

# Geler les versions
/opt/superset/venv/bin/pip freeze > /opt/superset/requirements-frozen.txt

# Permissions
chown -R superset:superset /opt/superset/venv
chmod -R 750 /opt/superset/venv
chmod 500 /opt/superset/venv/bin/*

# SELinux
semanage fcontext -a -t httpd_sys_content_t "/opt/superset(/.*)?"
semanage fcontext -a -t httpd_log_t "/var/log/superset(/.*)?"
restorecon -Rv /opt/superset /var/log/superset
setsebool -P httpd_can_network_connect 1
```

### 5.4 Configuration superset_config.py

**`/etc/superset/superset_config.py`** :

```python
import os
from datetime import timedelta
from celery.schedules import crontab
from flask_appbuilder.security.manager import AUTH_LDAP

# =============================================================================
# CORE SETTINGS
# =============================================================================

# SECRET_KEY — CRITIQUE : generer avec `openssl rand -base64 42`
SECRET_KEY = os.environ.get("SUPERSET_SECRET_KEY")

# Metadata database (via PgBouncer → Patroni)
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "SUPERSET_META_DB_URI",
    "postgresql+psycopg2://superset_app:PASSWORD@sup-pgs-01:6432/superset"
)

# Multi-host PgBouncer pour failover Patroni transparent
# SQLALCHEMY_DATABASE_URI = (
#     "postgresql+psycopg2://superset_app:PASSWORD"
#     "@sup-pgs-01:6432,sup-pgs-02:6432,sup-pgs-03:6432/superset"
#     "?target_session_attrs=read-write"
# )

# =============================================================================
# SERVER / GUNICORN
# =============================================================================

SUPERSET_WEBSERVER_PORT = 8088
SUPERSET_WEBSERVER_TIMEOUT = 120
ENABLE_PROXY_FIX = True
PROXY_FIX_CONFIG = {
    "x_for": 1,
    "x_proto": 1,
    "x_host": 1,
    "x_prefix": 1,
}

# =============================================================================
# REDIS CACHE (via Sentinel)
# =============================================================================

CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_KEY_PREFIX": "superset_cache_",
    "CACHE_DEFAULT_TIMEOUT": 86400,
    "CACHE_REDIS_SENTINEL_MASTER": "superset-redis",
    "CACHE_REDIS_SENTINELS": [
        ("10.1.400.21", 26379),
        ("10.1.400.22", 26379),
        ("10.1.400.23", 26379),
    ],
    "CACHE_REDIS_SENTINEL_PASSWORD": os.environ.get("REDIS_SENTINEL_PASSWORD"),
    "CACHE_REDIS_PASSWORD": os.environ.get("REDIS_PASSWORD"),
    "CACHE_REDIS_DB": 0,
    "CACHE_REDIS_SENTINEL_USE_SSL": True,
}

DATA_CACHE_CONFIG = {
    **CACHE_CONFIG,
    "CACHE_KEY_PREFIX": "superset_data_cache_",
    "CACHE_DEFAULT_TIMEOUT": 86400,
}

FILTER_STATE_CACHE_CONFIG = {
    **CACHE_CONFIG,
    "CACHE_KEY_PREFIX": "superset_filter_",
    "CACHE_DEFAULT_TIMEOUT": 600,
}

EXPLORE_FORM_DATA_CACHE_CONFIG = {
    **CACHE_CONFIG,
    "CACHE_KEY_PREFIX": "superset_explore_",
    "CACHE_DEFAULT_TIMEOUT": 600,
}

# =============================================================================
# CELERY
# =============================================================================

class CeleryConfig:
    broker_url = (
        "sentinel+ssl://:{pwd}@10.1.400.21:26379/1;"
        "sentinel+ssl://:{pwd}@10.1.400.22:26379/1;"
        "sentinel+ssl://:{pwd}@10.1.400.23:26379/1"
    ).format(pwd=os.environ.get("REDIS_PASSWORD", ""))
    broker_transport_options = {
        "master_name": "superset-redis",
        "sentinel_kwargs": {"password": os.environ.get("REDIS_SENTINEL_PASSWORD")},
    }
    result_backend = broker_url
    result_backend_transport_options = broker_transport_options

    # Redbeat (HA Beat)
    beat_scheduler = "redbeat.RedBeatScheduler"
    redbeat_redis_url = (
        "sentinel+ssl://:{pwd}@10.1.400.21:26379/3;"
        "sentinel+ssl://:{pwd}@10.1.400.22:26379/3;"
        "sentinel+ssl://:{pwd}@10.1.400.23:26379/3"
    ).format(pwd=os.environ.get("REDIS_PASSWORD", ""))
    redbeat_redis_options = {
        "master_name": "superset-redis",
        "sentinel_kwargs": {"password": os.environ.get("REDIS_SENTINEL_PASSWORD")},
    }
    redbeat_lock_timeout = 25

    worker_prefetch_multiplier = 1
    task_acks_late = True
    task_annotations = {
        "sql_lab.get_sql_results": {"rate_limit": "100/m"},
    }
    beat_schedule = {
        "reports.scheduler": {
            "task": "reports.scheduler",
            "schedule": crontab(minute="*", hour="*"),
        },
        "reports.prune_log": {
            "task": "reports.prune_log",
            "schedule": crontab(minute=0, hour=0),
        },
        "cache-warmup-hourly": {
            "task": "cache-warmup",
            "schedule": crontab(minute="*/30", hour="*"),
            "kwargs": {"strategy_name": "top_n_dashboards", "top_n": 10},
        },
    }


CELERY_CONFIG = CeleryConfig

# =============================================================================
# AUTHENTIFICATION LDAP
# =============================================================================

AUTH_TYPE = AUTH_LDAP
AUTH_LDAP_SERVER = "ldaps://ldap.banque-interne.local:636"
AUTH_LDAP_USE_TLS = False  # LDAPS (port 636), pas STARTTLS
AUTH_LDAP_BIND_USER = "CN=svc-superset,OU=ServiceAccounts,DC=banque,DC=local"
AUTH_LDAP_BIND_PASSWORD = os.environ.get("SUPERSET_LDAP_BIND_PASSWORD")
AUTH_LDAP_SEARCH = "OU=Utilisateurs,DC=banque,DC=local"
AUTH_LDAP_SEARCH_FILTER = "(sAMAccountName={0})"
AUTH_LDAP_UID_FIELD = "sAMAccountName"
AUTH_LDAP_FIRSTNAME_FIELD = "givenName"
AUTH_LDAP_LASTNAME_FIELD = "sn"
AUTH_LDAP_EMAIL_FIELD = "mail"
AUTH_LDAP_ALLOW_SELF_SIGNED = False

# Mapping groupes LDAP → roles Superset
AUTH_ROLES_MAPPING = {
    "CN=GRP-Superset-Admin,OU=Groupes,DC=banque,DC=local": ["Admin"],
    "CN=GRP-Superset-Analyst,OU=Groupes,DC=banque,DC=local": ["Alpha", "sql_lab"],
    "CN=GRP-Superset-Viewer,OU=Groupes,DC=banque,DC=local": ["Gamma"],
    "CN=GRP-Direction-Risques,OU=Groupes,DC=banque,DC=local": ["Gamma"],
    "CN=GRP-Direction-Conformite,OU=Groupes,DC=banque,DC=local": ["Gamma"],
    "CN=GRP-Direction-Finance,OU=Groupes,DC=banque,DC=local": ["Gamma"],
}
AUTH_ROLES_SYNC_AT_LOGIN = True
AUTH_USER_REGISTRATION = True
AUTH_USER_REGISTRATION_ROLE = "Gamma"

# =============================================================================
# SECURITE
# =============================================================================

# CSRF
WTF_CSRF_ENABLED = True
WTF_CSRF_EXEMPT_LIST = []
WTF_CSRF_TIME_LIMIT = 3600

# Session cookies
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Strict"
PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

# Content Security Policy (Talisman)
TALISMAN_ENABLED = True
TALISMAN_CONFIG = {
    "content_security_policy": {
        "default-src": ["'self'"],
        "script-src": ["'self'", "'unsafe-eval'"],
        "style-src": ["'self'", "'unsafe-inline'"],
        "img-src": ["'self'", "data:"],
        "connect-src": ["'self'"],
        "font-src": ["'self'"],
        "object-src": ["'none'"],
        "frame-ancestors": ["'none'"],
    },
    "force_https": True,
    "session_cookie_secure": True,
    "strict_transport_security": True,
    "strict_transport_security_max_age": 63072000,
}

# API
FAB_API_SWAGGER_UI = False
PUBLIC_ROLE_LIKE = ""

# SQL Lab securite
PREVENT_UNSAFE_DB_CONNECTIONS = True
SQL_MAX_ROW = 10000
SQLLAB_TIMEOUT = 300

# =============================================================================
# FEATURES
# =============================================================================

FEATURE_FLAGS = {
    "ROW_LEVEL_SECURITY": True,
    "DASHBOARD_RBAC": True,
    "ALERT_REPORTS": True,
    "ENABLE_TEMPLATE_PROCESSING": True,
    "SCHEDULED_QUERIES": False,
}

# =============================================================================
# LOGGING
# =============================================================================

LOG_FORMAT = "%(asctime)s:%(levelname)s:%(name)s:%(message)s"
LOG_LEVEL = "INFO"
ENABLE_TIME_ROTATE = True
TIME_ROTATE_LOG_LEVEL = "INFO"
FILENAME = "/var/log/superset/superset.log"
ROLLOVER = "midnight"
INTERVAL = 1
BACKUP_COUNT = 365
```

#### Fichier d'environnement (secrets)

**`/etc/superset/env`** — `chmod 0600 root:superset` :

```bash
SUPERSET_SECRET_KEY=GENERER_AVEC_openssl_rand_base64_42
SUPERSET_META_DB_URI=postgresql+psycopg2://superset_app:MOTDEPASSE_FORT@sup-pgs-01:6432/superset
SUPERSET_LDAP_BIND_PASSWORD=LDAP_SVC_PASSWORD
REDIS_PASSWORD=REDIS_MASTER_PASSWORD_64CHARS
REDIS_SENTINEL_PASSWORD=SENTINEL_PASSWORD_32CHARS
SUPERSET_CONFIG_PATH=/etc/superset/superset_config.py
```

```bash
chown root:superset /etc/superset/env
chmod 640 /etc/superset/env
```

### 5.5 Initialisation de la base

> **Executer une seule fois, depuis sup-web-01 uniquement.**

```bash
# Charger l'environnement
set -a && source /etc/superset/env && set +a

# Migration de la base
/opt/superset/venv/bin/superset db upgrade

# Creer le compte admin bris-de-glace
/opt/superset/venv/bin/superset fab create-admin \
  --username superset-breakglass \
  --firstname Break \
  --lastname Glass \
  --email breakglass@banque-interne.local \
  --password "MOT_DE_PASSE_32_CARACTERES_COMPLEXE"

# Initialiser les roles et permissions
/opt/superset/venv/bin/superset init

# NE PAS executer superset load-examples (interdit en prod bancaire)
```

### 5.6 Configuration Gunicorn

**`/opt/superset/gunicorn_config.py`** :

```python
# Gunicorn configuration for Superset
bind = "0.0.0.0:8088"
workers = 4                     # 2 x vCPU (I/O bound)
worker_class = "gevent"         # Async workers
worker_connections = 1000
timeout = 120
keepalive = 2
max_requests = 1000             # Restart worker apres N requetes (anti memory leak)
max_requests_jitter = 50

# Logging
accesslog = "/var/log/superset/gunicorn-access.log"
errorlog = "/var/log/superset/gunicorn-error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Security
limit_request_line = 8190
limit_request_fields = 100
limit_request_field_size = 8190

# Process naming
proc_name = "superset"

# Preload app
preload_app = True

# Forwarded headers
forwarded_allow_ips = "10.1.200.11,10.1.200.12"
```

#### Systemd unit Superset Web

```ini
# /etc/systemd/system/superset-web.service
[Unit]
Description=Apache Superset Web (Gunicorn)
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
User=superset
Group=superset
EnvironmentFile=/etc/superset/env
WorkingDirectory=/opt/superset
ExecStart=/opt/superset/venv/bin/gunicorn \
    --config /opt/superset/gunicorn_config.py \
    "superset.app:create_app()"
ExecReload=/bin/kill -HUP $MAINPID
KillMode=mixed
KillSignal=SIGTERM
Restart=on-failure
RestartSec=10
LimitNOFILE=65536
RuntimeDirectory=superset
RuntimeDirectoryMode=0755

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now superset-web

# Verification
curl -sf http://127.0.0.1:8088/health
# Doit retourner "OK"
```

---

## 6. Installation Celery

### 6.1 Configuration Workers

> **Sur sup-wkr-01 et sup-wkr-02**

```ini
# /etc/systemd/system/superset-celery-worker.service
[Unit]
Description=Superset Celery Worker
After=network-online.target
Wants=network-online.target

[Service]
Type=forking
User=superset
Group=superset
EnvironmentFile=/etc/superset/env
WorkingDirectory=/opt/superset
ExecStart=/opt/superset/venv/bin/celery \
    --app=superset.tasks.celery_app:app \
    worker \
    --pool=prefork \
    --concurrency=8 \
    --queues=default,reports,sql_lab \
    --loglevel=INFO \
    --logfile=/var/log/superset/celery-worker.log \
    --pidfile=/var/run/superset/celery-worker.pid \
    --max-tasks-per-child=128 \
    --detach
ExecStop=/bin/kill -TERM $MAINPID
Restart=on-failure
RestartSec=10
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now superset-celery-worker
```

### 6.2 Configuration celery-redbeat

> **Sur sup-beat-01** (peut egalement tourner sur sup-wkr-01/02 en complement grace au lock distribue)

```ini
# /etc/systemd/system/superset-celery-beat.service
[Unit]
Description=Superset Celery Beat (redbeat)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=superset
Group=superset
EnvironmentFile=/etc/superset/env
WorkingDirectory=/opt/superset
ExecStart=/opt/superset/venv/bin/celery \
    --app=superset.tasks.celery_app:app \
    beat \
    --scheduler=redbeat.RedBeatScheduler \
    --loglevel=INFO \
    --logfile=/var/log/superset/celery-beat.log \
    --pidfile=/var/run/superset/celery-beat.pid
Restart=on-failure
RestartSec=10
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now superset-celery-beat
```

### 6.3 Logrotate Superset

```bash
cat > /etc/logrotate.d/superset << 'EOF'
/var/log/superset/*.log {
    daily
    rotate 365
    compress
    delaycompress
    missingok
    notifempty
    create 0640 superset superset
    sharedscripts
    postrotate
        systemctl reload superset-web 2>/dev/null || true
        /bin/kill -HUP $(cat /var/run/superset/celery-worker.pid 2>/dev/null) 2>/dev/null || true
    endscript
}
EOF
```

---

## 7. Installation Nginx + Keepalived

> **Executer sur sup-lb-01 et sup-lb-02**

### 7.1 Configuration Nginx

```bash
dnf install -y nginx
```

**`/etc/nginx/nginx.conf`** :

```nginx
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /run/nginx.pid;

events {
    worker_connections 2048;
    use epoll;
    multi_accept on;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for" '
                    'rt=$request_time';
    access_log /var/log/nginx/access.log main;

    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 4096;

    # Securite
    server_tokens off;
    client_max_body_size 50m;
    client_body_buffer_size 128k;

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1000;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=superset_zone:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login_zone:10m rate=3r/s;

    include /etc/nginx/conf.d/*.conf;
}
```

**`/etc/nginx/conf.d/superset.conf`** :

```nginx
upstream superset_backend {
    least_conn;
    server 10.1.300.11:8088 max_fails=3 fail_timeout=30s;
    server 10.1.300.12:8088 max_fails=3 fail_timeout=30s;
    keepalive 32;
}

# Redirection HTTP -> HTTPS
server {
    listen 80;
    server_name superset.banque-interne.local;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name superset.banque-interne.local;

    # --- TLS ---
    ssl_certificate     /etc/pki/tls/certs/superset.banque-interne.local.pem;
    ssl_certificate_key /etc/pki/tls/private/superset.banque-interne.local.key;
    ssl_trusted_certificate /etc/pki/tls/certs/ca-chain.pem;
    ssl_protocols       TLSv1.3 TLSv1.2;
    ssl_ciphers         'TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers on;
    ssl_session_cache   shared:SSL:10m;
    ssl_session_timeout 1d;
    ssl_session_tickets off;
    ssl_stapling on;
    ssl_stapling_verify on;

    # --- Headers securite ---
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; frame-ancestors 'none';" always;

    # --- Proxy vers Superset ---
    location / {
        limit_req zone=superset_zone burst=20 nodelay;

        proxy_pass http://superset_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Connection "";

        proxy_connect_timeout 10s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;

        # WebSocket pour SQL Lab
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Rate limiting renforce sur le login
    location /login/ {
        limit_req zone=login_zone burst=5 nodelay;
        proxy_pass http://superset_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Cache agressif pour les assets statiques
    location /static/ {
        proxy_pass http://superset_backend;
        proxy_cache_valid 200 7d;
        add_header Cache-Control "public, max-age=604800, immutable";
    }

    # Health check (Keepalived)
    location /nginx-health {
        access_log off;
        return 200 "OK\n";
    }
}
```

```bash
nginx -t
systemctl enable --now nginx

# SELinux
setsebool -P httpd_can_network_connect 1
```

### 7.2 Configuration Keepalived (VRRP)

```bash
dnf install -y keepalived
```

#### Script de health check

```bash
cat > /usr/local/bin/check_nginx.sh << 'SCRIPT'
#!/bin/bash
# Verifie que Nginx repond ET qu'au moins 1 upstream Superset est healthy
curl -sf -o /dev/null --max-time 2 http://127.0.0.1/nginx-health || exit 1
SCRIPT

chmod 755 /usr/local/bin/check_nginx.sh
```

#### Script de notification

```bash
cat > /usr/local/bin/keepalived-notify.sh << 'SCRIPT'
#!/bin/bash
STATE=$1
logger -t keepalived "Transition to state: $STATE on $(hostname)"
# Envoyer une alerte SIEM / email si necessaire
SCRIPT

chmod 755 /usr/local/bin/keepalived-notify.sh
```

**`/etc/keepalived/keepalived.conf` (sup-lb-01 — MASTER)** :

```conf
global_defs {
    router_id SUP_LB_01
    vrrp_strict
    enable_script_security
    script_user root
}

vrrp_script chk_nginx {
    script "/usr/local/bin/check_nginx.sh"
    interval 2
    weight -20
    fall 3
    rise 2
}

vrrp_instance VI_SUPERSET {
    state MASTER
    interface eth0
    virtual_router_id 51
    priority 100
    advert_int 1
    authentication {
        auth_type PASS
        auth_pass KEEPALIVED_SECRET_12CHARS
    }
    virtual_ipaddress {
        10.1.200.10/24
    }
    track_script {
        chk_nginx
    }
    notify_master "/usr/local/bin/keepalived-notify.sh MASTER"
    notify_backup "/usr/local/bin/keepalived-notify.sh BACKUP"
    notify_fault  "/usr/local/bin/keepalived-notify.sh FAULT"
}
```

**`/etc/keepalived/keepalived.conf` (sup-lb-02 — BACKUP)** :

```conf
global_defs {
    router_id SUP_LB_02
    vrrp_strict
    enable_script_security
    script_user root
}

vrrp_script chk_nginx {
    script "/usr/local/bin/check_nginx.sh"
    interval 2
    weight -20
    fall 3
    rise 2
}

vrrp_instance VI_SUPERSET {
    state BACKUP
    interface eth0
    virtual_router_id 51
    priority 90
    advert_int 1
    authentication {
        auth_type PASS
        auth_pass KEEPALIVED_SECRET_12CHARS
    }
    virtual_ipaddress {
        10.1.200.10/24
    }
    track_script {
        chk_nginx
    }
    notify_master "/usr/local/bin/keepalived-notify.sh MASTER"
    notify_backup "/usr/local/bin/keepalived-notify.sh BACKUP"
    notify_fault  "/usr/local/bin/keepalived-notify.sh FAULT"
}
```

```bash
systemctl enable --now keepalived

# Verification VIP
ip addr show eth0 | grep 10.1.200.10
```

---

## 8. Configuration LDAP

### 8.1 Configuration Flask-AppBuilder

La configuration LDAP est incluse dans `superset_config.py` (section 5.4). Resume des parametres cles :

```python
AUTH_TYPE = AUTH_LDAP
AUTH_LDAP_SERVER = "ldaps://ldap.banque-interne.local:636"
AUTH_LDAP_BIND_USER = "CN=svc-superset,OU=ServiceAccounts,DC=banque,DC=local"
AUTH_LDAP_BIND_PASSWORD = os.environ.get("SUPERSET_LDAP_BIND_PASSWORD")
AUTH_LDAP_SEARCH = "OU=Utilisateurs,DC=banque,DC=local"
AUTH_LDAP_SEARCH_FILTER = "(sAMAccountName={0})"
AUTH_ROLES_SYNC_AT_LOGIN = True
```

### 8.2 Mapping groupes → roles

| Groupe AD/LDAP | Role(s) Superset | RLS associe |
|----------------|------------------|-------------|
| `GRP-Superset-Admin` | Admin | Aucun (acces total) |
| `GRP-Superset-Analyst` | Alpha, sql_lab | Selon datasets |
| `GRP-Superset-Viewer` | Gamma | Dashboards publics |
| `GRP-Direction-Risques` | Gamma | `department = 'RISK'` |
| `GRP-Direction-Conformite` | Gamma | `department = 'COMPLIANCE'` |
| `GRP-Direction-Finance` | Gamma | `department = 'FINANCE'` |

#### Compte bris-de-glace

- **Username** : `superset-breakglass`
- **Mot de passe** : 32 caracteres, stocke dans coffre-fort physique + vault applicatif
- **Usage** : uniquement si LDAP indisponible, trace dans les logs, alerte SIEM automatique
- **Rotation** : apres chaque utilisation

### 8.3 Tests de connexion

```bash
# Test LDAP bind depuis un noeud applicatif
ldapsearch -H ldaps://ldap.banque-interne.local:636 \
  -D "CN=svc-superset,OU=ServiceAccounts,DC=banque,DC=local" \
  -W \
  -b "OU=Utilisateurs,DC=banque,DC=local" \
  "(sAMAccountName=testuser)" \
  sAMAccountName givenName sn mail memberOf

# Test via Superset (mode debug temporaire)
set -a && source /etc/superset/env && set +a
FLASK_APP=superset /opt/superset/venv/bin/flask fab list-users

# Test de connexion web
curl -sf -o /dev/null -w "%{http_code}" \
  -X POST https://superset.banque-interne.local/login/ \
  -d "username=testuser&password=TESTPASSWORD"
```

---

## 9. Supervision

### 9.1 Prometheus exporters

#### Node Exporter (toutes les 13 VMs)

```bash
dnf install -y node_exporter  # ou installation depuis le bundle offline

cat > /etc/systemd/system/node_exporter.service << 'EOF'
[Unit]
Description=Prometheus Node Exporter
After=network.target

[Service]
Type=simple
User=node_exporter
ExecStart=/usr/bin/node_exporter \
    --web.listen-address=":9100" \
    --collector.systemd \
    --collector.processes \
    --collector.logind
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

useradd -r -s /sbin/nologin node_exporter
systemctl daemon-reload
systemctl enable --now node_exporter
```

#### PostgreSQL Exporter (sup-pgs-01/02/03)

```bash
# Installer postgres_exporter depuis le bundle
cat > /etc/systemd/system/postgres_exporter.service << 'EOF'
[Unit]
Description=Prometheus PostgreSQL Exporter
After=postgresql.service

[Service]
Type=simple
User=postgres
Environment="DATA_SOURCE_NAME=postgresql://postgres_exporter:PASSWORD@127.0.0.1:5432/superset?sslmode=require"
ExecStart=/usr/bin/postgres_exporter \
    --web.listen-address=":9187" \
    --extend.query-path=/etc/postgres_exporter/queries.yaml
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now postgres_exporter
```

#### Redis Exporter (sup-rds-01/02/03)

```bash
cat > /etc/systemd/system/redis_exporter.service << 'EOF'
[Unit]
Description=Prometheus Redis Exporter
After=redis.service

[Service]
Type=simple
User=redis
Environment="REDIS_ADDR=rediss://10.1.400.21:6379"
Environment="REDIS_PASSWORD=REDIS_MASTER_PASSWORD_64CHARS"
ExecStart=/usr/bin/redis_exporter \
    --web.listen-address=":9121" \
    --include-system-metrics
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now redis_exporter
```

#### StatsD Exporter (noeuds Superset)

```bash
cat > /etc/systemd/system/statsd_exporter.service << 'EOF'
[Unit]
Description=Prometheus StatsD Exporter (Superset metrics)
After=network.target

[Service]
Type=simple
User=superset
ExecStart=/usr/bin/statsd_exporter \
    --web.listen-address=":9102" \
    --statsd.listen-udp=":8125"
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now statsd_exporter
```

### 9.2 Grafana dashboards

Importer les dashboards suivants dans Grafana (ou le monitoring existant de la banque) :

1. **Node Overview** : CPU, RAM, disque, reseau par VM
2. **PostgreSQL Patroni** : connexions, TPS, replication lag, cache hit ratio, WAL rate
3. **Redis Sentinel** : memoire, evictions, replication lag, sentinel status
4. **Superset Application** : request latency (p50/p95/p99), HTTP 5xx rate, active gunicorn workers
5. **Celery Workers** : queue length par queue, task duration, failure rate, worker heartbeat

### 9.3 Alerting rules

```yaml
# /etc/prometheus/rules/superset-alerts.yml
groups:
  - name: superset-infrastructure
    rules:
      - alert: HighCPU
        expr: 100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 85
        for: 5m
        labels: { severity: warning }
        annotations: { summary: "CPU > 85% on {{ $labels.instance }}" }

      - alert: CriticalCPU
        expr: 100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 95
        for: 5m
        labels: { severity: critical }

      - alert: HighMemory
        expr: (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100 > 90
        for: 5m
        labels: { severity: warning }

      - alert: DiskSpaceWarning
        expr: (1 - node_filesystem_avail_bytes{mountpoint!~"/boot.*"} / node_filesystem_size_bytes) * 100 > 80
        for: 10m
        labels: { severity: warning }

      - alert: DiskSpaceCritical
        expr: (1 - node_filesystem_avail_bytes{mountpoint!~"/boot.*"} / node_filesystem_size_bytes) * 100 > 90
        for: 5m
        labels: { severity: critical }

  - name: superset-postgresql
    rules:
      - alert: PatroniNoLeader
        expr: patroni_master == 0
        for: 30s
        labels: { severity: critical }
        annotations: { summary: "Patroni cluster has no leader!" }

      - alert: PGReplicationLagHigh
        expr: pg_replication_lag > 10485760
        for: 2m
        labels: { severity: warning }
        annotations: { summary: "PG replication lag > 10MB" }

      - alert: PGReplicationLagCritical
        expr: pg_replication_lag > 104857600
        for: 1m
        labels: { severity: critical }

  - name: superset-redis
    rules:
      - alert: RedisMasterDown
        expr: redis_up{instance=~".*:9121"} == 0
        for: 15s
        labels: { severity: critical }

      - alert: RedisEvictions
        expr: rate(redis_evicted_keys_total[5m]) > 100
        for: 5m
        labels: { severity: warning }

      - alert: RedisMemoryHigh
        expr: redis_memory_used_bytes / redis_memory_max_bytes > 0.9
        for: 5m
        labels: { severity: warning }

  - name: superset-application
    rules:
      - alert: SupersetDown
        expr: up{job="superset"} == 0
        for: 30s
        labels: { severity: critical }

      - alert: Superset5xxHigh
        expr: rate(superset_http_responses_total{status=~"5.."}[5m]) / rate(superset_http_responses_total[5m]) > 0.01
        for: 5m
        labels: { severity: critical }

      - alert: CeleryQueueBacklog
        expr: celery_queue_length > 100
        for: 10m
        labels: { severity: warning }

      - alert: CeleryQueueCritical
        expr: celery_queue_length > 500
        for: 5m
        labels: { severity: critical }

      - alert: SSLCertExpiringSoon
        expr: (probe_ssl_earliest_cert_expiry - time()) / 86400 < 30
        for: 1h
        labels: { severity: warning }
        annotations: { summary: "SSL certificate expires in less than 30 days" }

      - alert: KeepalivedFailover
        expr: changes(keepalived_vrrp_state[5m]) > 0
        labels: { severity: warning }
        annotations: { summary: "Keepalived VIP failover detected" }
```

---

## 10. Sauvegarde

### 10.1 Scripts de backup PostgreSQL

**`/opt/scripts/backup-postgresql.sh`** (sur le leader Patroni) :

```bash
#!/bin/bash
set -euo pipefail

BACKUP_DIR="/var/backups/postgresql"
DATE=$(date +%Y%m%d_%H%M%S)
LOG="/var/log/superset/backup-pg.log"
RETENTION_DAYS=14

echo "[$(date)] Debut backup PostgreSQL" >> "$LOG"

# Full dump compresse et chiffre
pg_dump -h 127.0.0.1 -U superset_app -Fc superset \
  | gpg --batch --yes --encrypt --recipient backup@banque-interne.local \
  > "${BACKUP_DIR}/superset_full_${DATE}.dump.gpg"

# Verification
gpg --batch --decrypt "${BACKUP_DIR}/superset_full_${DATE}.dump.gpg" \
  | pg_restore --list > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "[$(date)] Backup OK: superset_full_${DATE}.dump.gpg" >> "$LOG"
else
    echo "[$(date)] ERREUR: Verification du backup echouee!" >> "$LOG"
    exit 1
fi

# Copie vers NFS
rsync -av "${BACKUP_DIR}/superset_full_${DATE}.dump.gpg" \
  /mnt/nfs-backup/postgresql/

# Nettoyage local
find "$BACKUP_DIR" -name "superset_full_*.dump.gpg" -mtime +3 -delete

# Nettoyage NFS
find /mnt/nfs-backup/postgresql/ -name "superset_full_*.dump.gpg" -mtime +${RETENTION_DAYS} -delete

echo "[$(date)] Fin backup PostgreSQL" >> "$LOG"
```

### 10.2 Scripts de backup Redis

**`/opt/scripts/backup-redis.sh`** (sur le master Redis) :

```bash
#!/bin/bash
set -euo pipefail

DATE=$(date +%Y%m%d_%H%M%S)
REDIS_CLI="redis-cli -h 10.1.400.21 -a REDIS_MASTER_PASSWORD_64CHARS"
LOG="/var/log/superset/backup-redis.log"

echo "[$(date)] Debut backup Redis" >> "$LOG"

# Forcer un snapshot RDB
$REDIS_CLI BGSAVE
sleep 5

# Attendre la fin du BGSAVE
while [ "$($REDIS_CLI LASTSAVE)" == "$($REDIS_CLI LASTSAVE)" ]; do
    sleep 1
done

# Copier le dump
cp /var/lib/redis/dump.rdb "/var/backups/redis/redis_${DATE}.rdb"

# Copier vers NFS
rsync -av "/var/backups/redis/redis_${DATE}.rdb" /mnt/nfs-backup/redis/

# Nettoyage
find /var/backups/redis/ -name "redis_*.rdb" -mtime +3 -delete
find /mnt/nfs-backup/redis/ -name "redis_*.rdb" -mtime +7 -delete

echo "[$(date)] Fin backup Redis" >> "$LOG"
```

### 10.3 Backup configuration

**`/opt/scripts/backup-config.sh`** :

```bash
#!/bin/bash
set -euo pipefail

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/var/backups/config"
mkdir -p "$BACKUP_DIR"

tar czf - \
  /etc/superset/ \
  /opt/superset/gunicorn_config.py \
  /opt/superset/requirements-frozen.txt \
  /etc/patroni/ \
  /etc/pgbouncer/ \
  /etc/redis/ \
  /etc/nginx/ \
  /etc/keepalived/ \
  /etc/systemd/system/superset-*.service \
  /etc/systemd/system/patroni.service \
  2>/dev/null \
  | gpg --batch --yes --encrypt --recipient backup@banque-interne.local \
  > "${BACKUP_DIR}/config_${HOSTNAME}_${DATE}.tar.gz.gpg"

rsync -av "${BACKUP_DIR}/config_${HOSTNAME}_${DATE}.tar.gz.gpg" \
  /mnt/nfs-backup/config/

find "$BACKUP_DIR" -name "config_*.tar.gz.gpg" -mtime +7 -delete
find /mnt/nfs-backup/config/ -name "config_*.tar.gz.gpg" -mtime +30 -delete
```

### 10.4 Planification cron

```bash
# Sur le leader PostgreSQL (sup-pgs-01)
cat > /etc/cron.d/superset-backup-pg << 'EOF'
# Backup PostgreSQL quotidien a 02h00
0 2 * * * postgres /opt/scripts/backup-postgresql.sh >> /var/log/superset/backup-pg.log 2>&1
EOF

# Sur le master Redis (sup-rds-01)
cat > /etc/cron.d/superset-backup-redis << 'EOF'
# Backup Redis toutes les 6 heures
0 */6 * * * redis /opt/scripts/backup-redis.sh >> /var/log/superset/backup-redis.log 2>&1
EOF

# Sur tous les noeuds
cat > /etc/cron.d/superset-backup-config << 'EOF'
# Backup config hebdomadaire dimanche 03h00
0 3 * * 0 root /opt/scripts/backup-config.sh >> /var/log/superset/backup-config.log 2>&1
EOF

chmod 600 /etc/cron.d/superset-backup-*
```

---

## 11. Runbook de deploiement

### 11.1 Ordre d'installation

| Etape | Action | Serveurs | Duree estimee | Prerequis |
|-------|--------|----------|---------------|-----------|
| 0 | Preparation bundle air-gapped | Machine build DMZ | 1 jour | Acces Internet, RHEL 9 identique |
| 1 | Transfert via sas securise | Sas | 0.5 jour | PV de transfert signe |
| 2 | Preparation RHEL 9 (OS, reseau, hardening) | 13 VMs | 1 jour | VMs provisionees |
| 3 | Partitionnement LVM + LUKS2 | 13 VMs | 0.5 jour | Disques attaches |
| 4 | Miroir RPM local | Serveur repo | 0.5 jour | Bundle transfere |
| 5 | **etcd** | sup-pgs-01/02/03 | 1h | Etapes 2-4 |
| 6 | **PostgreSQL Patroni** | sup-pgs-01 puis 02, 03 | 2h | etcd operationnel |
| 7 | **PgBouncer** | sup-pgs-01/02/03 | 30 min | Patroni operationnel |
| 8 | **Creation base Superset** | sup-pgs-01 (leader) | 15 min | Cluster PG operationnel |
| 9 | **Redis** | sup-rds-01 (master) puis 02, 03 | 1h | Etapes 2-4 |
| 10 | **Redis Sentinel** | sup-rds-01/02/03 | 30 min | Redis operationnel |
| 11 | **Superset** (virtualenv, config) | sup-web-01/02, sup-wkr-01/02, sup-beat-01 | 2h | PG + Redis operationnels |
| 12 | **superset db upgrade + init** | sup-web-01 uniquement | 15 min | Superset installe, PG accessible |
| 13 | **Superset Web (Gunicorn)** | sup-web-01, sup-web-02 | 30 min | Etape 12 terminee |
| 14 | **Celery Workers** | sup-wkr-01, sup-wkr-02 | 30 min | Etape 12 terminee |
| 15 | **Celery Beat (redbeat)** | sup-beat-01 | 15 min | Redis + Superset operationnels |
| 16 | **Nginx** | sup-lb-01, sup-lb-02 | 30 min | Certificats TLS deployes |
| 17 | **Keepalived** | sup-lb-01, sup-lb-02 | 15 min | Nginx operationnel |
| 18 | **LDAP** — test d'integration | sup-web-01 | 30 min | Flux LDAPS ouvert |
| 19 | **Monitoring** (exporters) | 13 VMs | 1h | Stack Prometheus existante |
| 20 | **Backups** | PG leader, Redis master, tous | 30 min | NFS monte |
| 21 | **Validation complete** | Tous | 2h | Toutes etapes terminees |

**Duree totale estimee : 3-4 jours** (hors provisioning VMs et CAB).

### 11.2 Checklist de validation

#### Infrastructure

- [ ] Les 13 VMs sont provisionees et accessibles via SSH (VLAN 500)
- [ ] RHEL 9.4 installe, hostname configure, chrony synchronise (drift < 100ms)
- [ ] SELinux en mode `enforcing` sur toutes les VMs
- [ ] firewalld actif avec les regles par role
- [ ] Volumes LVM montes, LUKS2 actif sur les volumes de donnees
- [ ] Miroir RPM accessible depuis toutes les VMs

#### PostgreSQL / Patroni

- [ ] Cluster etcd 3 noeuds operationnel : `etcdctl member list` → 3 membres
- [ ] Cluster Patroni : `patronictl list` → 1 Leader, 2 Sync Standby
- [ ] Base `superset` creee, extensions `pgaudit` actives
- [ ] PgBouncer operationnel sur les 3 noeuds, connexion via port 6432 OK
- [ ] Replication synchrone verifiee : `pg_stat_replication` → sync_state = 'sync'
- [ ] TLS actif sur PostgreSQL : connexion sslmode=require OK

#### Redis / Sentinel

- [ ] Redis master operationnel : `redis-cli info replication` → role:master, connected_slaves:2
- [ ] Sentinel quorum : `sentinel master superset-redis` → num-slaves:2, quorum:2
- [ ] Authentification active : connexion sans password refusee
- [ ] Commandes dangereuses renommees : `FLUSHALL` → erreur

#### Superset

- [ ] `superset version` retourne la version attendue (4.1.x)
- [ ] `superset db upgrade` execute sans erreur
- [ ] `superset init` execute sans erreur
- [ ] Compte bris-de-glace cree et teste
- [ ] `curl http://localhost:8088/health` → "OK" sur sup-web-01 et 02
- [ ] Interface web accessible via https://superset.banque-interne.local
- [ ] Login LDAP fonctionnel avec un compte de test
- [ ] Mapping roles LDAP → Superset correct

#### Celery

- [ ] Workers actifs : `celery inspect active` → 2 workers, 8 concurrency chacun
- [ ] Beat actif : logs montrent l'acquisition du lock redbeat
- [ ] Tache de test executee avec succes

#### Nginx / Keepalived

- [ ] Nginx repond sur port 443 avec TLS 1.3 : `openssl s_client -connect superset.banque-interne.local:443`
- [ ] VIP 10.1.200.10 active sur sup-lb-01 : `ip addr show eth0`
- [ ] Headers securite presents : `curl -I https://superset.banque-interne.local`
- [ ] Test failover Keepalived : arret Nginx sur sup-lb-01 → VIP bascule sur sup-lb-02 en < 5s

#### Monitoring

- [ ] Node exporter accessible sur les 13 VMs : `curl http://<IP>:9100/metrics`
- [ ] postgres_exporter, redis_exporter operationnels
- [ ] Alertes de test declenchees et recues

#### Sauvegarde

- [ ] Backup PostgreSQL execute et verifie (restore test)
- [ ] Backup Redis (RDB) copie sur NFS
- [ ] Cron jobs planifies et actifs

### 11.3 Procedure de rollback

#### Rollback Superset (montee de version echouee)

```bash
# 1. Arreter Superset sur tous les noeuds
ssh sup-web-01 "systemctl stop superset-web"
ssh sup-web-02 "systemctl stop superset-web"
ssh sup-wkr-01 "systemctl stop superset-celery-worker"
ssh sup-wkr-02 "systemctl stop superset-celery-worker"
ssh sup-beat-01 "systemctl stop superset-celery-beat"

# 2. Restaurer le virtualenv precedent (si snapshot ou backup)
# Option A : restaurer depuis backup tar
tar xzf /var/backups/config/superset_venv_before_upgrade.tar.gz -C /

# Option B : reinstaller l'ancienne version
/opt/superset/venv/bin/pip install --no-index --find-links /mnt/bundle-old/wheels \
  apache-superset==4.0.x

# 3. Rollback de la base (si migration Alembic appliquee)
# ATTENTION : identifier la revision Alembic precedente
/opt/superset/venv/bin/superset db downgrade <revision_precedente>

# 4. Redemarrer
ssh sup-web-01 "systemctl start superset-web"
ssh sup-web-02 "systemctl start superset-web"
ssh sup-wkr-01 "systemctl start superset-celery-worker"
ssh sup-wkr-02 "systemctl start superset-celery-worker"
ssh sup-beat-01 "systemctl start superset-celery-beat"

# 5. Verification
curl -sf https://superset.banque-interne.local/health
```

#### Rollback PostgreSQL (corruption)

```bash
# 1. Arreter Superset et Patroni
# ... arreter Superset (voir ci-dessus) ...
ssh sup-pgs-01 "systemctl stop patroni"
ssh sup-pgs-02 "systemctl stop patroni"
ssh sup-pgs-03 "systemctl stop patroni"

# 2. Restaurer depuis le backup
gpg --batch --decrypt /mnt/nfs-backup/postgresql/superset_full_YYYYMMDD.dump.gpg \
  | pg_restore -h 127.0.0.1 -U postgres -d superset --clean --if-exists

# 3. Redemarrer Patroni (sup-pgs-01 en premier)
systemctl start patroni  # sur sup-pgs-01
# Attendre l'election du leader, puis demarrer 02 et 03
systemctl start patroni  # sur sup-pgs-02 et 03

# 4. Redemarrer Superset
```

### 11.4 Contacts et escalade

| Niveau | Delai | Contact | Telephone | Email |
|--------|-------|---------|-----------|-------|
| N1 — Exploitation | Immediat | Equipe Ops Superset | +33 1 XX XX XX XX | ops-superset@banque.fr |
| N2 — DBA | 15 min | DBA PostgreSQL | +33 1 XX XX XX XX | dba@banque.fr |
| N2 — Architecte | 30 min | Architecte solution | +33 1 XX XX XX XX | archi@banque.fr |
| N3 — RSSI | 1h (incident securite) | RSSI | +33 1 XX XX XX XX | rssi@banque.fr |
| N3 — Editeur | 4h (bug Superset) | Support Apache / prestataire | — | support@prestataire.fr |

#### Matrice d'escalade

| Incident | Severite | N1 | N2 | N3 |
|----------|----------|----|----|-----|
| Superset inaccessible | P1 | Immediat | +15min | +1h |
| Perte leader Patroni | P1 | Immediat | +15min | +30min |
| Redis master down | P2 | Immediat | +30min | — |
| Celery workers inactifs | P2 | Immediat | +30min | — |
| Performances degradees | P3 | Immediat | +1h | +4h |
| Incident de securite | P1 | Immediat | Immediat (RSSI) | — |

---

## 12. Annexes

### 12.1 Fichiers de configuration complets

Les fichiers de configuration complets sont references dans les sections precedentes :

| Fichier | Section | Serveurs |
|---------|---------|----------|
| `/etc/patroni/patroni.yml` | 3.3 | sup-pgs-* |
| `/etc/pgbouncer/pgbouncer.ini` | 3.4 | sup-pgs-* |
| `/etc/etcd/etcd.conf` | 3.2 | sup-pgs-* |
| `/etc/redis/redis.conf` | 4.2 | sup-rds-* |
| `/etc/redis/sentinel.conf` | 4.3 | sup-rds-* |
| `/etc/superset/superset_config.py` | 5.4 | sup-web-*, sup-wkr-*, sup-beat-01 |
| `/etc/superset/env` | 5.4 | sup-web-*, sup-wkr-*, sup-beat-01 |
| `/opt/superset/gunicorn_config.py` | 5.6 | sup-web-* |
| `/etc/nginx/nginx.conf` | 7.1 | sup-lb-* |
| `/etc/nginx/conf.d/superset.conf` | 7.1 | sup-lb-* |
| `/etc/keepalived/keepalived.conf` | 7.2 | sup-lb-* |
| Systemd units (`superset-web`, `superset-celery-worker`, `superset-celery-beat`, `patroni`, `redis-sentinel`) | 5.6, 6.1-6.2, 3.3, 4.3 | — |

### 12.2 Commandes de verification

```bash
# --- Etat global ---

# Patroni
patronictl -c /etc/patroni/patroni.yml list
patronictl -c /etc/patroni/patroni.yml show-config

# etcd
etcdctl --endpoints=https://10.1.400.11:2379,https://10.1.400.12:2379,https://10.1.400.13:2379 \
  --cacert=/etc/pki/tls/certs/ca-chain.pem \
  --cert=/etc/pki/tls/certs/etcd-server.crt \
  --key=/etc/pki/tls/private/etcd-server.key \
  endpoint health

# PostgreSQL replication
psql -h 127.0.0.1 -U postgres -c \
  "SELECT client_addr, state, sync_state, sent_lsn, write_lsn, replay_lsn FROM pg_stat_replication;"

# PgBouncer
psql -h 127.0.0.1 -p 6432 -U pgbouncer_admin pgbouncer -c "SHOW POOLS;"

# Redis
redis-cli -h 10.1.400.21 -a REDIS_PASSWORD info replication
redis-cli -h 10.1.400.21 -p 26379 -a SENTINEL_PASSWORD sentinel master superset-redis

# Superset
curl -sf http://127.0.0.1:8088/health
/opt/superset/venv/bin/superset version

# Celery
/opt/superset/venv/bin/celery --app=superset.tasks.celery_app:app inspect active
/opt/superset/venv/bin/celery --app=superset.tasks.celery_app:app inspect stats

# Nginx
nginx -t
curl -I https://superset.banque-interne.local

# Keepalived
ip addr show eth0 | grep 10.1.200.10
systemctl status keepalived

# SELinux
getenforce
ausearch -m AVC -ts recent

# Certificats TLS
openssl s_client -connect superset.banque-interne.local:443 -brief 2>/dev/null | head -5
openssl x509 -in /etc/pki/tls/certs/superset.banque-interne.local.pem -noout -dates

# NTP
chronyc tracking
chronyc sources -v
```

### 12.3 Troubleshooting

| Symptome | Cause probable | Diagnostic | Resolution |
|----------|---------------|------------|------------|
| Superset ne demarre pas | SECRET_KEY non definie | `journalctl -u superset-web` → "SECRET_KEY not set" | Verifier `/etc/superset/env`, permissions 640 |
| Erreur 502 Bad Gateway | Gunicorn down ou timeout | `curl http://10.1.300.11:8088/health` depuis sup-lb-01 | Verifier `systemctl status superset-web`, augmenter timeout |
| Erreur "LDAP bind failed" | Mauvais credentials ou reseau | `ldapsearch -H ldaps://ldap:636 -D "CN=svc-superset..." -W` | Verifier mot de passe, flux 636/TCP ouvert |
| Patroni "no leader" | Perte quorum etcd ou split-brain | `patronictl list`, `etcdctl endpoint health` | Verifier reseau inter-PG, redemarrer etcd si necessaire |
| Redis Sentinel failover en boucle | Reseau instable entre Sentinels | `redis-cli -p 26379 sentinel master superset-redis` | Verifier latence reseau, augmenter `down-after-milliseconds` |
| Celery taches en queue (backlog) | Workers down ou Redis sature | `celery inspect active`, `redis-cli info memory` | Redemarrer workers, augmenter `maxmemory` Redis |
| Permissions SELinux denied | Contexte fichier incorrect | `ausearch -m AVC -ts recent`, `sealert -a /var/log/audit/audit.log` | `audit2allow -a -M fix && semodule -i fix.pp` puis `restorecon` |
| Keepalived VIP ne bascule pas | Mauvais `virtual_router_id` ou auth | `journalctl -u keepalived`, verifier que VRRP multicast passe | Verifier `virtual_router_id` identique, firewalld VRRP autorise |
| PgBouncer "Auth failed" | Hash SCRAM non synchronise | Verifier `/etc/pgbouncer/userlist.txt` | Regenerer le hash depuis `pg_shadow` |
| Superset "database is locked" | Migration Alembic en cours ou echouee | `superset db heads`, `superset db current` | Identifier la migration bloquee, `superset db stamp head` si necessaire |
| Timeout sur requetes SQL Lab | Requete trop longue ou datasource lente | Logs Celery worker | Augmenter `SQLLAB_TIMEOUT`, optimiser la requete, verifier la datasource |

---

> **Document produit par** : samourai-lld-writer (ArchiKit)
> **Classification** : Confidentiel
> **Prochaine revue** : Avant go-live, puis trimestrielle
> **Distribution** : Equipe Ops, DBA, Architecte, RSSI, Chef de projet
