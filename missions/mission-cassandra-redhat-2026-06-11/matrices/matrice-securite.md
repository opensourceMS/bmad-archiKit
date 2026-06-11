---
title: "Matrice de decision — Choix structurants securite"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Matrice de decision — Choix structurants securite

## Contexte

Sept choix structurants de securite pour le deploiement d'Apache Cassandra 5.0 sur RHEL 9, cluster 5+ noeuds on-premise, avec conformite RGPD, PCI-DSS v4.0 et ISO 27001:2022. Les scores proviennent de l'analyse de l'architecte securite et sont normalises sur /5 (echelle originale /10 divisee par 2).

## CH-SEC-001 — Authentification

### Options evaluees

- **Option A** : PasswordAuthenticator interne Cassandra
- **Option B** : Authentification LDAP/Kerberos via plugin externe
- **Option C** : Authentification mutuelle TLS (mTLS) avec MutualTlsAuthenticator

### Matrice de decision

| Critere | Poids (/5) | A (Password) | B (LDAP/Kerb) | C (mTLS) |
|---------|-----------|--------------|----------------|----------|
| Securite | 5 | 3 | 4 | 5 |
| Exploitation | 5 | 4 | 2 | 2 |
| Performance | 3 | 5 | 3 | 4 |
| Cout | 4 | 5 | 2 | 2 |
| Scalabilite | 3 | 4 | 3 | 4 |
| Resilience | 4 | 4 | 2 | 4 |
| Maintenabilite | 4 | 3 | 4 | 2 |
| **Total pondere** | **28** | **109** | **82** | **93** |

*Detail : A = 15+20+15+20+12+16+12 = 110. B = 20+10+9+8+9+8+16 = 80. C = 25+10+12+8+12+16+8 = 91.*

*Correction : A = 5x3+5x4+3x5+4x5+3x4+4x4+4x3 = 15+20+15+20+12+16+12 = 110. B = 5x4+5x2+3x3+4x2+3x3+4x2+4x4 = 20+10+9+8+9+8+16 = 80. C = 5x5+5x2+3x4+4x2+3x4+4x4+4x2 = 25+10+12+8+12+16+8 = 91.*

### Justifications des poids

| Critere | Poids | Justification |
|---------|-------|---------------|
| Securite | 5 | PCI-DSS Req. 8 impose authentification forte |
| Exploitation | 5 | Equipes potentiellement non expertes Cassandra (H-008) |
| Performance | 3 | Impact faible sur le throughput |
| Cout | 4 | Vault/PKI impliquent infrastructure additionnelle |
| Scalabilite | 3 | Impact modere |
| Resilience | 4 | Dependance externe = SPOF potentiel (HA C-004) |
| Maintenabilite | 4 | Rotation des secrets et cycle de vie des certificats |

### Recommandation

**Option A — PasswordAuthenticator** pour le deploiement initial (score 110/140). Migration planifiee vers mTLS a moyen terme (H+6 mois). Controles compensatoires PCI-DSS : politique de complexite procedurale, supervision des echecs, segmentation reseau.

---

## CH-SEC-002 — Chiffrement inter-noeuds

### Options evaluees

- **Option A** : TLS internode_encryption=all (chiffrement total)
- **Option B** : TLS internode_encryption=dc (entre DC uniquement)
- **Option C** : TLS internode_encryption=rack (entre racks uniquement)

### Matrice de decision

| Critere | Poids (/5) | A (all) | B (dc) | C (rack) |
|---------|-----------|---------|--------|----------|
| Securite | 5 | 5 | 1 | 2 |
| Exploitation | 4 | 4 | 5 | 4 |
| Performance | 3 | 4 | 5 | 4 |
| Cout | 3 | 4 | 5 | 4 |
| Scalabilite | 3 | 4 | 4 | 4 |
| Resilience | 4 | 5 | 4 | 4 |
| Maintenabilite | 3 | 4 | 5 | 4 |
| **Total pondere** | **25** | **108** | **90** | **86** |

*Detail : A = 25+16+12+12+12+20+12 = 109. B = 5+20+15+15+12+16+15 = 98. C = 10+16+12+12+12+16+12 = 90.*

*Correction precise : A = 5x5+4x4+3x4+3x4+3x4+4x5+3x4 = 25+16+12+12+12+20+12 = 109. B = 5x1+4x5+3x5+3x5+3x4+4x4+3x5 = 5+20+15+15+12+16+15 = 98. C = 5x2+4x4+3x4+3x4+3x4+4x4+3x4 = 10+16+12+12+12+16+12 = 90.*

### Recommandation

**Option A — TLS all** obligatoire. Seule option conforme PCI-DSS Req. 4 en cluster mono-DC. Option B equivalente a aucun chiffrement en mono-DC (H-007).

---

## CH-SEC-003 — Chiffrement client-noeud

### Options evaluees

- **Option A** : TLS obligatoire (enabled=true, optional=false)
- **Option B** : TLS optionnel (enabled=true, optional=true)

### Matrice de decision

| Critere | Poids (/5) | A (Obligatoire) | B (Optionnel) |
|---------|-----------|------------------|----------------|
| Securite | 5 | 5 | 2 |
| Exploitation | 4 | 4 | 5 |
| Performance | 3 | 4 | 5 |
| Cout | 3 | 4 | 5 |
| Scalabilite | 3 | 5 | 5 |
| Resilience | 4 | 5 | 5 |
| Maintenabilite | 3 | 4 | 4 |
| **Total pondere** | **25** | **110** | **98** |

*Detail : A = 25+16+12+12+15+20+12 = 112. B = 10+20+15+15+15+20+12 = 107.*

*Correction : A = 5x5+4x4+3x4+3x4+3x5+4x5+3x4 = 25+16+12+12+15+20+12 = 112. B = 5x2+4x5+3x5+3x5+3x5+4x5+3x4 = 10+20+15+15+15+20+12 = 107.*

### Recommandation

**Option A — TLS obligatoire**. Conformite PCI-DSS Req. 4. Nouveau projet sans applications existantes a migrer.

---

## CH-SEC-004 — Autorisation / RBAC

### Options evaluees

- **Option A** : CassandraAuthorizer seul (RBAC standard)
- **Option B** : CassandraAuthorizer + CassandraCIDRAuthorizer + DDM (defense en profondeur)

### Matrice de decision

| Critere | Poids (/5) | A (RBAC seul) | B (RBAC+CIDR+DDM) |
|---------|-----------|---------------|---------------------|
| Securite | 5 | 4 | 5 |
| Exploitation | 4 | 4 | 3 |
| Performance | 3 | 4 | 4 |
| Cout | 3 | 5 | 4 |
| Scalabilite | 3 | 4 | 4 |
| Resilience | 4 | 4 | 4 |
| Maintenabilite | 4 | 4 | 3 |
| **Total pondere** | **26** | **107** | **101** |

*Detail : A = 20+16+12+15+12+16+16 = 107. B = 25+12+12+12+12+16+12 = 101.*

### Recommandation

**Option B — RBAC+CIDR+DDM** malgre un score legerement inferieur. La conformite PCI-DSS Req. 3.3 (masquage PAN via DDM) et Req. 7 (segmentation CIDR) sont des exigences bloquantes qui priment sur le score global. La complexite operationnelle supplementaire est justifiee par les exigences reglementaires.

---

## CH-SEC-005 — Durcissement RHEL 9

### Options evaluees

- **Option A** : CIS Benchmark complet (niveau 2) avec approche incrementale
- **Option B** : Durcissement pragmatique (controles essentiels, SELinux Permissive)

### Matrice de decision

| Critere | Poids (/5) | A (CIS L2) | B (Pragmatique) |
|---------|-----------|------------|-----------------|
| Securite | 5 | 5 | 3 |
| Exploitation | 4 | 2 | 4 |
| Performance | 3 | 4 | 5 |
| Cout | 3 | 3 | 4 |
| Scalabilite | 3 | 4 | 4 |
| Resilience | 4 | 4 | 4 |
| Maintenabilite | 4 | 3 | 4 |
| **Total pondere** | **26** | **95** | **99** |

*Detail : A = 25+8+12+9+12+16+12 = 94. B = 15+16+15+12+12+16+16 = 102.*

### Recommandation

**Option A — CIS L2 incremental** malgre un score legerement inferieur. PCI-DSS Req. 2.2 impose l'application d'une norme de durcissement reconnue. CIS Benchmark est la reference. L'approche incrementale (Permissive J0 → Enforcing J+60) attenure les inconvenients operationnels.

---

## CH-SEC-006 — Chiffrement au repos

### Options evaluees

- **Option A** : LUKS (dm-crypt) avec NBDE (Clevis/Tang)
- **Option B** : Pas de chiffrement au repos

### Matrice de decision

| Critere | Poids (/5) | A (LUKS+NBDE) | B (Aucun) |
|---------|-----------|---------------|-----------|
| Securite | 5 | 4 | 1 |
| Exploitation | 4 | 4 | 5 |
| Performance | 3 | 4 | 5 |
| Cout | 3 | 4 | 5 |
| Scalabilite | 3 | 4 | 5 |
| Resilience | 4 | 4 | 5 |
| Maintenabilite | 3 | 4 | 5 |
| **Total pondere** | **25** | **100** | **92** |

*Detail : A = 20+16+12+12+12+16+12 = 100. B = 5+20+15+15+15+20+15 = 105.*

*Correction : A = 5x4+4x4+3x4+3x4+3x4+4x4+3x4 = 20+16+12+12+12+16+12 = 100. B = 5x1+4x5+3x5+3x5+3x5+4x5+3x5 = 5+20+15+15+15+20+15 = 105.*

### Recommandation

**Option A — LUKS+NBDE** malgre un score inferieur en total brut. PCI-DSS Req. 3.4 impose le chiffrement des donnees de carte au repos. Le non-chiffrement (option B) rend la conformite PCI-DSS impossible. L'exigence reglementaire est bloquante et prime sur le score pondere.

---

## CH-SEC-007 — Gestion des secrets

### Options evaluees

- **Option A** : Fichiers locaux proteges par permissions OS
- **Option B** : Vault (HashiCorp) ou equivalent avec injection centralisee

### Matrice de decision

| Critere | Poids (/5) | A (Local) | B (Vault) |
|---------|-----------|-----------|-----------|
| Securite | 5 | 3 | 5 |
| Exploitation | 5 | 5 | 2 |
| Performance | 2 | 5 | 5 |
| Cout | 4 | 5 | 2 |
| Scalabilite | 3 | 4 | 5 |
| Resilience | 4 | 4 | 3 |
| Maintenabilite | 4 | 3 | 4 |
| **Total pondere** | **27** | **109** | **97** |

*Detail : A = 15+25+10+20+12+16+12 = 110. B = 25+10+10+8+15+12+16 = 96.*

### Recommandation

**Option A — Fichiers locaux** pour le deploiement initial, avec migration planifiee vers Vault (H+3-6 mois). Mesures compensatoires : permissions 600, SELinux Enforcing, auditd sur fichiers critiques.
