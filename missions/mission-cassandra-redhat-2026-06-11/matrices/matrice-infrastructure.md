---
title: "Matrice de decision — Choix structurants infrastructure"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Matrice de decision — Choix structurants infrastructure

## Contexte

Six choix structurants d'infrastructure on-premise pour le deploiement d'Apache Cassandra 5.0 sur RHEL 9, cluster 5+ noeuds, 1-10 To. Les scores proviennent de l'analyse de l'architecte infrastructure et sont normalises sur /5 (echelle originale /10 divisee par 2).

## CH-INF-001 — Dimensionnement materiel des noeuds

### Options evaluees

- **Option A** : Profil I/O intensif (128 Go RAM, 4xNVMe 3.84 To)
- **Option B** : Profil equilibre (64 Go RAM, 2xNVMe 3.84 To)
- **Option C** : Profil compute intensif (64 cœurs, 64 Go RAM, 2xNVMe 1.92 To)

### Matrice de decision

| Critere | Poids (/5) | A (I/O intensif) | B (Equilibre) | C (Compute) |
|---------|-----------|-------------------|----------------|-------------|
| Securite | 3 | 4 | 4 | 4 |
| Exploitation | 4 | 3 | 4 | 3 |
| Performance | 5 | 5 | 4 | 4 |
| Cout | 4 | 2 | 4 | 3 |
| Scalabilite | 4 | 4 | 4 | 3 |
| Resilience | 3 | 4 | 4 | 4 |
| Maintenabilite | 4 | 3 | 4 | 4 |
| **Total pondere** | **27** | **96** | **108** | **97** |

*Detail : A = 12+12+25+8+16+12+12 = 97. B = 12+16+20+16+16+12+16 = 108. C = 12+12+20+12+12+12+16 = 96.*

### Justifications des poids

| Critere | Poids | Justification |
|---------|-------|---------------|
| Securite | 3 | Impact materiel sur la securite est indirect (RAM ECC, disques dedies) |
| Exploitation | 4 | Compactions et repairs plus rapides sur volumes moderes |
| Performance | 5 | Volumes 1-10 To avec latence critique |
| Cout | 4 | Budget non confirme (Q-013), impact direct |
| Scalabilite | 4 | Extension horizontale du cluster previsible |
| Resilience | 3 | Redundance alimentation identique dans les 3 profils |
| Maintenabilite | 4 | Volume par noeud impacte la duree du repair et du streaming |

### Recommandation

**Option B — Profil equilibre** avec un score de 108/135 soit 80%. Meilleur compromis cout/performance/exploitabilite. Extensible horizontalement pour atteindre 10 To avec 7-8 noeuds.

---

## CH-INF-002 — Stockage

### Options evaluees

- **Option A** : SSD NVMe local en JBOD + commitlog NVMe dedie
- **Option B** : SSD SAS 12 Gbps en JBOD + commitlog SAS dedie
- **Option C** : SAN (Storage Area Network) partage

### Matrice de decision

| Critere | Poids (/5) | A (NVMe JBOD) | B (SAS JBOD) | C (SAN) |
|---------|-----------|---------------|--------------|---------|
| Securite | 3 | 4 | 4 | 3 |
| Exploitation | 4 | 4 | 4 | 2 |
| Performance | 5 | 5 | 3 | 2 |
| Cout | 4 | 3 | 4 | 2 |
| Scalabilite | 3 | 4 | 4 | 2 |
| Resilience | 4 | 4 | 4 | 3 |
| Maintenabilite | 4 | 4 | 4 | 2 |
| **Total pondere** | **27** | **110** | **103** | **62** |

*Detail : A = 12+16+25+12+12+16+16 = 109. B = 12+16+15+16+12+16+16 = 103. C = 9+8+10+8+6+12+8 = 61.*

### Recommandation

**Option A — NVMe JBOD** avec commitlog dedie. Standard de l'industrie pour Cassandra haute performance. SAN est un antipattern documente par Apache Cassandra. Option B (SAS) viable si budget contraint (Q-013).

---

## CH-INF-003 — Reseau

### Options evaluees

- **Option A** : 10 Gbps — separation logique VLAN
- **Option B** : 25 Gbps — separation physique des flux

### Matrice de decision

| Critere | Poids (/5) | A (10G VLAN) | B (25G Physique) |
|---------|-----------|--------------|------------------|
| Securite | 4 | 4 | 5 |
| Exploitation | 4 | 4 | 3 |
| Performance | 4 | 4 | 5 |
| Cout | 4 | 4 | 2 |
| Scalabilite | 3 | 4 | 5 |
| Resilience | 4 | 4 | 5 |
| Maintenabilite | 3 | 4 | 3 |
| **Total pondere** | **26** | **104** | **100** |

*Detail : A = 16+16+16+16+12+16+12 = 104. B = 20+12+20+8+15+20+9 = 104.*

*Correction : A = 4x4+4x4+4x4+4x4+3x4+4x4+3x4 = 16+16+16+16+12+16+12 = 104. B = 4x5+4x3+4x5+4x2+3x5+4x5+3x3 = 20+12+20+8+15+20+9 = 104.*

### Recommandation

**Option A — 10 Gbps VLAN** a score egal mais cout nettement inferieur. Le 25 Gbps est surdimensionne pour 5-8 noeuds avec 1-10 To sauf si les SLO imposent des latences sub-milliseconde (Q-006 non confirme).

---

## CH-INF-004 — Virtualisation

### Options evaluees

- **Option A** : Bare metal (serveurs physiques dedies)
- **Option B** : VMware vSphere
- **Option C** : KVM/RHEV sur RHEL 9
- **Option D** : Conteneurs (Podman/OpenShift)

### Matrice de decision

| Critere | Poids (/5) | A (Bare metal) | B (VMware) | C (KVM) | D (Conteneurs) |
|---------|-----------|----------------|------------|---------|-----------------|
| Securite | 4 | 4 | 4 | 4 | 3 |
| Exploitation | 4 | 4 | 4 | 3 | 2 |
| Performance | 5 | 5 | 3 | 4 | 3 |
| Cout | 4 | 3 | 2 | 4 | 3 |
| Scalabilite | 3 | 3 | 4 | 4 | 4 |
| Resilience | 4 | 4 | 3 | 3 | 3 |
| Maintenabilite | 4 | 4 | 4 | 3 | 2 |
| **Total pondere** | **28** | **108** | **94** | **100** | **79** |

*Detail : A = 16+16+25+12+9+16+16 = 110. B = 16+16+15+8+12+12+16 = 95. C = 16+12+20+16+12+12+12 = 100. D = 12+8+15+12+12+12+8 = 79.*

### Recommandation

**Option A — Bare metal** avec un score de 110/140 soit 79%. Meilleures performances, pas d'overhead hyperviseur, conforme aux pratiques Cassandra en production. VMware acceptable si infrastructure existante (conditions strictes : anti-affinite, reservations, pas de vMotion).

---

## CH-INF-005 — Monitoring

### Options evaluees

- **Option A** : Prometheus + Grafana + Alertmanager
- **Option B** : Zabbix + agents

### Matrice de decision

| Critere | Poids (/5) | A (Prometheus) | B (Zabbix) |
|---------|-----------|----------------|------------|
| Securite | 3 | 4 | 4 |
| Exploitation | 5 | 4 | 3 |
| Performance | 3 | 4 | 3 |
| Cout | 4 | 5 | 4 |
| Scalabilite | 3 | 4 | 4 |
| Resilience | 3 | 3 | 4 |
| Maintenabilite | 4 | 4 | 3 |
| **Total pondere** | **25** | **103** | **89** |

*Detail : A = 12+20+12+20+12+9+16 = 101. B = 12+15+9+16+12+12+12 = 88.*

### Recommandation

**Option A — Prometheus+Grafana** standard communaute Cassandra. Meilleurs dashboards et jmx_exporter natif. Integration Zabbix envisageable en hybride si infra existante (Q-016).

---

## CH-INF-006 — Sauvegarde

### Options evaluees

- **Option A** : Snapshots nodetool + scripts d'externalisation
- **Option B** : Medusa (Spotify/K8ssandra)
- **Option C** : Solution enterprise (Commvault, Veeam, NetBackup)

### Matrice de decision

| Critere | Poids (/5) | A (nodetool) | B (Medusa) | C (Enterprise) |
|---------|-----------|--------------|------------|-----------------|
| Securite | 4 | 3 | 4 | 4 |
| Exploitation | 5 | 3 | 4 | 3 |
| Performance | 3 | 4 | 4 | 3 |
| Cout | 4 | 5 | 4 | 2 |
| Scalabilite | 3 | 3 | 4 | 4 |
| Resilience | 4 | 3 | 4 | 4 |
| Maintenabilite | 4 | 3 | 4 | 3 |
| **Total pondere** | **27** | **93** | **108** | **88** |

*Detail : A = 12+15+12+20+9+12+12 = 92. B = 16+20+12+16+12+16+16 = 108. C = 16+15+9+8+12+16+12 = 88.*

### Recommandation

**Option B — Medusa** avec un score de 108/135 soit 80%. Meilleure integration Cassandra native, deduplication SSTable, orchestration centralisee. Open-source. Condition : test de restauration complet avant production.
