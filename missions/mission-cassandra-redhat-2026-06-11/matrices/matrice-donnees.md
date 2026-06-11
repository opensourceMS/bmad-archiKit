---
title: "Matrice de decision — Choix structurants donnees"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-decision-writer"
created: 2026-06-11
updated: 2026-06-11
status: draft
---

# Matrice de decision — Choix structurants donnees

## Contexte

Sept choix structurants de l'architecture donnees. Les choix CH-DAT-001 (replication) et CH-DAT-003 (compaction) sont consolides avec CH-003 et CH-004 du domaine solution — les matrices et ADR sont dans `matrice-solution.md` et les ADR correspondantes ADR-003 et ADR-004. Les cinq choix restants sont specifiques au domaine donnees.

## CH-DAT-001 — Replication → voir ADR-003 (consolide avec CH-003)

## CH-DAT-002 — Niveau de consistance

### Options evaluees

- **Option A** : QUORUM (lectures et ecritures) — coherence forte
- **Option B** : LOCAL_QUORUM (lectures et ecritures) — coherence forte locale
- **Option C** : ONE (lectures) / QUORUM (ecritures) — eventuellement coherent
- **Option D** : ALL (lectures et ecritures) — coherence maximale

### Matrice de decision

| Critere | Poids (/5) | A (QUORUM) | B (LOCAL_QUORUM) | C (ONE/QUORUM) | D (ALL) |
|---------|-----------|------------|-------------------|-----------------|---------|
| Securite | 5 | 5 | 5 | 2 | 5 |
| Exploitation | 4 | 4 | 5 | 3 | 1 |
| Performance | 4 | 3 | 3 | 5 | 1 |
| Cout | 3 | 4 | 4 | 4 | 4 |
| Scalabilite | 4 | 4 | 5 | 5 | 1 |
| Resilience | 5 | 4 | 4 | 5 | 1 |
| Maintenabilite | 3 | 4 | 5 | 3 | 1 |
| **Total pondere** | **28** | **112** | **120** | **103** | **52** |

*Detail : A = 25+16+12+12+16+20+12 = 113. B = 25+20+12+12+20+20+15 = 124. C = 10+12+20+12+20+25+9 = 108. D = 25+4+4+12+4+5+3 = 57.*

### Justifications des poids

| Critere | Poids | Justification |
|---------|-------|---------------|
| Securite | 5 | RGPD/PCI-DSS exigent coherence forte pour donnees sensibles |
| Exploitation | 4 | Impact sur la maintenance (rolling restart) |
| Performance | 4 | Latence CQL directement affectee |
| Cout | 3 | Pas d'impact infrastructure direct |
| Scalabilite | 4 | Preparation multi-DC determinante |
| Resilience | 5 | HA obligatoire (C-004), tolerance aux pannes |
| Maintenabilite | 3 | Impact modere |

### Recommandation

**Option B — LOCAL_QUORUM** avec un score de 124/140 soit 89%. Coherence forte identique a QUORUM en single-DC (H-007), mais prepare l'evolution multi-DC sans changement applicatif. Option D eliminee — incompatible avec HA (C-004).

---

## CH-DAT-003 — Compaction → voir ADR-004 (consolide avec CH-004)

## CH-DAT-004 — Indexation

### Options evaluees

- **Option A** : SAI (Storage Attached Index) — nouveau Cassandra 5.0
- **Option B** : Index secondaire classique (2i)
- **Option C** : Vues materialisees
- **Option D** : Pas d'index (modelisation query-driven pure)

### Matrice de decision

| Critere | Poids (/5) | A (SAI) | B (2i) | C (Vues mat.) | D (Query-driven) |
|---------|-----------|---------|--------|---------------|-------------------|
| Securite | 4 | 4 | 4 | 3 | 5 |
| Exploitation | 4 | 4 | 3 | 1 | 5 |
| Performance | 5 | 4 | 2 | 3 | 5 |
| Cout | 3 | 5 | 2 | 2 | 3 |
| Scalabilite | 4 | 5 | 2 | 2 | 5 |
| Resilience | 4 | 4 | 3 | 1 | 5 |
| Maintenabilite | 4 | 4 | 3 | 1 | 3 |
| **Total pondere** | **28** | **119** | **78** | **56** | **122** |

*Detail : A = 16+16+20+15+20+16+16 = 119. B = 16+12+10+6+8+12+12 = 76. C = 12+4+15+6+8+4+4 = 53. D = 20+20+25+9+20+20+12 = 126.*

### Recommandation

**Option D (query-driven) en principal + Option A (SAI) pour les requetes secondaires** — approche hybride. Score D=126 (meilleur) mais SAI necessaire pour la flexibilite des requetes non couvertes par la cle de partition. Vues materialisees (C) exclues — statut experimental. Index 2i (B) consideres legacy depuis SAI.

---

## CH-DAT-005 — Partitionnement

### Options evaluees

- **Option A** : Murmur3Partitioner (defaut)
- **Option B** : RandomPartitioner (legacy)

### Matrice de decision

| Critere | Poids (/5) | A (Murmur3) | B (Random) |
|---------|-----------|-------------|------------|
| Securite | 3 | 4 | 4 |
| Exploitation | 5 | 5 | 2 |
| Performance | 5 | 5 | 3 |
| Cout | 3 | 5 | 4 |
| Scalabilite | 4 | 5 | 4 |
| Resilience | 4 | 5 | 4 |
| Maintenabilite | 4 | 5 | 2 |
| **Total pondere** | **28** | **137** | **88** |

*Detail : A = 12+25+25+15+20+20+20 = 137. B = 12+10+15+12+16+16+8 = 89.*

### Recommandation

**Option A — Murmur3Partitioner** avec un score de 137/140 soit 98%. Choix evident — defaut, pre-requis SAI, standard industrie. Choix **irreversible** apres deploiement.

---

## CH-DAT-006 — Snitch

### Options evaluees

- **Option A** : GossipingPropertyFileSnitch (GPFS)
- **Option B** : PropertyFileSnitch
- **Option C** : SimpleSnitch

### Matrice de decision

| Critere | Poids (/5) | A (GPFS) | B (PropertyFile) | C (Simple) |
|---------|-----------|----------|-------------------|------------|
| Securite | 4 | 4 | 3 | 1 |
| Exploitation | 5 | 5 | 2 | 1 |
| Performance | 4 | 5 | 4 | 3 |
| Cout | 3 | 5 | 3 | 5 |
| Scalabilite | 4 | 5 | 2 | 1 |
| Resilience | 5 | 5 | 4 | 1 |
| Maintenabilite | 4 | 5 | 2 | 1 |
| **Total pondere** | **29** | **140** | **83** | **47** |

*Detail : A = 16+25+20+15+20+25+20 = 141. B = 12+10+16+9+8+20+8 = 83. C = 4+5+12+15+4+5+4 = 49.*

### Recommandation

**Option A — GossipingPropertyFileSnitch** avec un score quasi-maximal. Recommandation officielle explicite de la documentation Cassandra 5.0. Pre-requis pour NTS. Choix semi-irreversible (racks non modifiables apres provisionnement).

---

## CH-DAT-007 — Purge/TTL

### Options evaluees

- **Option A** : TTL natif par table/colonne
- **Option B** : Suppression applicative (CQL DELETE)

### Matrice de decision

| Critere | Poids (/5) | A (TTL) | B (DELETE) |
|---------|-----------|---------|------------|
| Securite | 5 | 4 | 5 |
| Exploitation | 4 | 5 | 3 |
| Performance | 4 | 4 | 2 |
| Cout | 3 | 5 | 3 |
| Scalabilite | 3 | 5 | 3 |
| Resilience | 4 | 4 | 3 |
| Maintenabilite | 4 | 4 | 3 |
| **Total pondere** | **27** | **119** | **90** |

*Detail : A = 20+20+16+15+15+16+16 = 118. B = 25+12+8+9+9+12+12 = 87.*

### Recommandation

**Approche combinee : TTL + DELETE selon le type de donnees.** TTL pour les donnees a duree de vie fixe (sessions, metriques, retention PCI-DSS). DELETE applicatif pour le droit a l'oubli RGPD (Art. 17). Configuration gc_grace_seconds a 10 jours avec repair hebdomadaire obligatoire.
