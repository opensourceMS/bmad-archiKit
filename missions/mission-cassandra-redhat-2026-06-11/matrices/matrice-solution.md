---
title: "Matrice de decision — Choix structurants solution"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Matrice de decision — Choix structurants solution

## Contexte

Cinq choix structurants de l'architecture solution pour l'installation d'Apache Cassandra 5.0 sur RHEL 9, cluster 5+ noeuds on-premise. Les choix CH-003 (replication) et CH-004 (compaction) recoupent les choix CH-DAT-001 et CH-DAT-003 de l'architecture donnees ; ils sont consolides ici en une seule matrice et une seule ADR chacun.

## CH-001 — Topologie du cluster

### Options evaluees

- **Option A** : Single-rack (1 DC, 1 rack, 5+ noeuds) — simplicite maximale
- **Option B** : Multi-rack (1 DC, 3 racks, 5+ noeuds) — resilience aux pannes correlees

### Matrice de decision

| Critere | Poids (/5) | A (Single-rack) | B (Multi-rack) |
|---------|-----------|------------------|-----------------|
| Securite | 5 | 3 | 4 |
| Exploitation | 4 | 5 | 3 |
| Performance | 3 | 4 | 3 |
| Cout | 3 | 5 | 3 |
| Scalabilite | 4 | 3 | 4 |
| Resilience | 5 | 2 | 5 |
| Maintenabilite | 3 | 4 | 3 |
| **Total pondere** | **27** | **96** | **100** |

*Detail : A = 5x3+4x5+3x4+3x5+4x3+5x2+3x4 = 15+20+12+15+12+10+12 = 96. B = 5x4+4x3+3x3+3x3+4x4+5x5+3x3 = 20+12+9+9+16+25+9 = 100.*

### Justifications des poids

| Critere | Poids | Justification |
|---------|-------|---------------|
| Securite | 5 | Conformite PCI-DSS (C-006) exige isolation des repliques |
| Exploitation | 4 | Equipes potentiellement non expertes (H-008) |
| Performance | 3 | Volumes 1-10 To, SLO non confirmes (Q-006) |
| Cout | 3 | Budget non confirme (Q-013), impact modere |
| Scalabilite | 4 | Extension future probable du cluster |
| Resilience | 5 | HA obligatoire (C-004) — critere bloquant |
| Maintenabilite | 3 | Impact modere, rolling restart dans les deux cas |

### Recommandation

**Option B — Multi-rack** avec un ecart de +4 points. La resilience aux pannes correlees (poids 5, ecart de score +3) est le facteur determinant. Condition : confirmer Q-015 (3 domaines de panne physiques).

### Sensibilite

Si la resilience est ponderee a 3 au lieu de 5, le total B passe a 94 et A a 100 — l'option A serait preferee. La decision est donc sensible a la realite de l'infrastructure physique (Q-015).

---

## CH-002 — Methode d'installation

### Options evaluees

- **Option A** : Package RPM via depot YUM Apache
- **Option B** : Installation tarball binaire
- **Option C** : Conteneurisation Docker/Podman

### Matrice de decision

| Critere | Poids (/5) | A (RPM/YUM) | B (Tarball) | C (Docker) |
|---------|-----------|-------------|-------------|------------|
| Securite | 5 | 5 | 3 | 3 |
| Exploitation | 5 | 5 | 2 | 3 |
| Performance | 4 | 5 | 5 | 3 |
| Cout | 3 | 5 | 4 | 3 |
| Scalabilite | 3 | 4 | 4 | 4 |
| Resilience | 4 | 4 | 3 | 4 |
| Maintenabilite | 4 | 5 | 2 | 3 |
| **Total pondere** | **28** | **133** | **89** | **91** |

*Detail : A = 25+25+20+15+12+16+20 = 133. B = 15+10+20+12+12+12+8 = 89. C = 15+15+12+9+12+16+12 = 91.*

### Justifications des poids

| Critere | Poids | Justification |
|---------|-------|---------------|
| Securite | 5 | PCI-DSS/ISO 27001 exigent tracabilite et durcissement |
| Exploitation | 5 | Integration RHEL 9 native = priorite haute |
| Performance | 4 | Bare-metal optimal mais conteneur penalisant |
| Cout | 3 | Impact secondaire, budget non confirme (Q-013) |
| Scalabilite | 3 | Toutes les options permettent l'ajout de noeuds |
| Resilience | 4 | systemd et restart automatique critiques pour HA |
| Maintenabilite | 4 | Rolling update et patching essentiels en production |

### Recommandation

**Option A — RPM/YUM** avec un ecart de +42 points. Choix fortement dominant. Score 133/140 soit 95%.

### Sensibilite

Aucune variation raisonnable des poids ne change le classement. L'ecart est trop important.

---

## CH-003 — Strategie de replication (consolide avec CH-DAT-001)

### Options evaluees

- **Option A** : SimpleStrategy RF=3 — statu quo de reference
- **Option B** : NetworkTopologyStrategy (NTS) RF=3 — recommandation officielle
- **Option C** : NetworkTopologyStrategy (NTS) RF=5 — resilience maximale

### Matrice de decision

| Critere | Poids (/5) | A (Simple/RF3) | B (NTS/RF3) | C (NTS/RF5) |
|---------|-----------|----------------|-------------|-------------|
| Securite | 5 | 1 | 5 | 5 |
| Exploitation | 4 | 4 | 4 | 3 |
| Performance | 4 | 4 | 4 | 3 |
| Cout | 4 | 4 | 4 | 2 |
| Scalabilite | 4 | 3 | 5 | 3 |
| Resilience | 5 | 2 | 4 | 5 |
| Maintenabilite | 3 | 3 | 5 | 3 |
| **Total pondere** | **29** | **84** | **128** | **103** |

*Detail : A = 5+16+16+16+12+10+9 = 84. B = 25+16+16+16+20+20+15 = 128. C = 25+12+12+8+12+25+9 = 103.*

### Recommandation

**Option B — NTS RF=3** avec un score de 128/145 soit 88%. Recommandation officielle Apache Cassandra 5.0, rack-aware, standard industrie.

---

## CH-004 — Strategie de compaction (consolide avec CH-DAT-003)

### Options evaluees

- **Option A** : STCS (Size-Tiered) — historique, write-optimized
- **Option B** : LCS (Leveled) — read-optimized
- **Option C** : UCS (Unified) — nouveau defaut Cassandra 5.0
- **Option D** : TWCS (Time Window) — time-series specialiste

### Matrice de decision

| Critere | Poids (/5) | A (STCS) | B (LCS) | C (UCS) | D (TWCS) |
|---------|-----------|----------|---------|---------|----------|
| Securite | 3 | 4 | 4 | 4 | 4 |
| Exploitation | 5 | 4 | 3 | 4 | 3 |
| Performance | 5 | 3 | 4 | 4 | 4 |
| Cout | 4 | 3 | 4 | 4 | 3 |
| Scalabilite | 3 | 4 | 3 | 4 | 3 |
| Resilience | 3 | 3 | 3 | 3 | 3 |
| Maintenabilite | 4 | 4 | 3 | 5 | 3 |
| **Total pondere** | **27** | **96** | **93** | **109** | **89** |

*Detail : A = 12+20+15+12+12+9+16 = 96. B = 12+15+20+16+9+9+12 = 93. C = 12+20+20+16+12+9+20 = 109. D = 12+15+20+12+9+9+12 = 89.*

### Recommandation

**Option C — UCS** avec un score de 109/135 soit 81%. Nouveau defaut Cassandra 5.0, flexibilite lecture/ecriture, strategie unique simplifiant l'exploitation. Condition : tests de charge (cassandra-stress) avant production. Fallback STCS si instabilite.

---

## CH-005 — Gestion Java (JVM)

### Options evaluees

- **Option A** : OpenJDK 17 Red Hat (paquet RHEL)
- **Option B** : Eclipse Temurin (Adoptium) JDK 17

### Matrice de decision

| Critere | Poids (/5) | A (OpenJDK RHEL) | B (Temurin) |
|---------|-----------|-------------------|-------------|
| Securite | 5 | 5 | 3 |
| Exploitation | 5 | 5 | 3 |
| Performance | 4 | 4 | 4 |
| Cout | 3 | 5 | 4 |
| Scalabilite | 2 | 4 | 4 |
| Resilience | 3 | 4 | 4 |
| Maintenabilite | 5 | 5 | 3 |
| **Total pondere** | **27** | **126** | **93** |

*Detail : A = 25+25+16+15+8+12+25 = 126. B = 15+15+16+12+8+12+15 = 93.*

### Recommandation

**Option A — OpenJDK 17 RHEL** avec un ecart de +33 points. Integration native RHEL 9, support Red Hat, cycle patching unifie.
