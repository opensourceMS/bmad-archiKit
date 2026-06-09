---
title: "Rapport de revue de cohérence"
mission: "mission-install-cassandra-redhat9-2026-05-29"
agent: "samourai-reviewer"
created: 2026-05-29
updated: 2026-05-29
status: draft
---

# Rapport de revue de cohérence

## Verdict : VALIDÉ AVEC RÉSERVES

L'ensemble des livrables présente un niveau de cohérence élevé et une qualité rédactionnelle remarquable. Les décisions d'architecture sont tracées de bout en bout — des analyses aux ADR, du DAT au LLD. Les réserves identifiées ci-dessous sont mineures et corrigeables sans remise en cause de l'architecture.

---

## 1. Cohérence des décisions

### 1.1 Traçabilité ADR → DAT/HLD/LLD

| ADR | options-* | DAT | HLD | LLD | Verdict |
|---|:---:|:---:|:---:|:---:|---|
| ADR-001 — 6 nœuds RF=3 3 racks | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-002 — RPM dépôt miroir | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-003 — TWCS | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-004 — OpenJDK 17 RHEL | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-005 — Ansible offline | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-006 — PasswordAuthenticator | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-007 — mTLS complet | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-008 — LUKS2 | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-009 — CIS Level 1 | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-010 — PKI manuelle | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-011 — Prometheus/Grafana | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-012 — Medusa + NAS | ✅ | ✅ | ✅ | ✅ | Cohérent |
| ADR-013 — Modèle données | ✅ | ✅ | ✅ | — | Cohérent (LLD renvoie au DAT) |
| ADR-014 — LOCAL_QUORUM | ✅ | ✅ | ✅ | ✅ | Cohérent |

**Observation** : L'index ADR ne contient que 13 ADR (ADR-001 à ADR-013) alors que le DAT en référence 14 (ADR-014 pour LOCAL_QUORUM). L'ADR-014 est manquant dans l'index `adr/index.md`.

### 1.2 Verdict cohérence des décisions

**Excellent.** Toutes les décisions sont propagées de manière cohérente à travers les 4 niveaux de livrables (analyses → ADR → DAT → HLD/LLD). Une seule omission mineure (ADR-014 absent de l'index).

---

## 2. Cohérence technique — Incohérences détectées

### INC-01 — `num_tokens` : contradiction entre documents

| Document | Valeur |
|---|---|
| contexte-metier §3.1 | `num_tokens` à **4 ou 8** (recommandation Cassandra 5.0) |
| options-solution §1 | Non spécifié explicitement |
| DAT §4.4 | `num_tokens` : **4–8** |
| HLD §3.1 | `num_tokens` : **8** |
| LLD §4 (`cassandra.yaml`) | `num_tokens` : **16** |

**Verdict** : **Incohérence.** Le LLD spécifie `num_tokens: 16` alors que tous les autres documents convergent vers 4–8. La recommandation officielle Cassandra 5.0 pour un cluster de cette taille est effectivement 4 à 8 tokens. 16 tokens est l'ancien défaut, adapté aux clusters élastiques (< 50 nœuds) mais non recommandé pour un cluster fixe de 6 nœuds.

**Recommandation** : Aligner le LLD sur `num_tokens: 8` conformément au DAT et au HLD.

**Sévérité** : Moyenne — impacte la distribution des tokens et les performances de réparation.

### INC-02 — GC JVM : G1GC vs ZGC

| Document | Valeur |
|---|---|
| DAT §4.4 | **G1GC** (défaut Cassandra 5.0) |
| LLD §3.5 (`jvm17-server.options`) | **ZGC** (`-XX:+UseZGC -XX:+ZGenerational`) |

**Verdict** : **Incohérence.** Le DAT indique G1GC (qui est le défaut de Cassandra 5.0), tandis que le LLD configure ZGC. Les deux sont supportés par Cassandra 5.0 / JDK 17, mais le choix doit être explicite et justifié dans un ADR ou dans le DAT.

**Recommandation** : Soit aligner le LLD sur G1GC (conformément au DAT), soit documenter le choix de ZGC dans le DAT avec justification (ZGC offre des pauses GC plus courtes mais consomme plus de mémoire off-heap). Créer un ADR si ZGC est retenu.

**Sévérité** : Moyenne — le choix du GC impacte directement les performances et la stabilité.

### INC-03 — Fréquence des réparations : hebdomadaire vs quotidien

| Document | Valeur |
|---|---|
| analyse-risques RO-04 | Repair doit être **quotidien** (avec `gc_grace_seconds = 86400`) |
| DAT §7.4 | Repair **quotidien** (cron job automatisé) |
| HLD §4.3 | `nodetool repair` : **hebdomadaire** |
| LLD §10.5 | Repair **hebdomadaire** (1 keyspace par jour, réparti sur la semaine) |

**Verdict** : **Incohérence partielle.** L'analyse de risques et le DAT préconisent un repair quotidien (aligné avec `gc_grace_seconds = 86400`). Le HLD et le LLD indiquent un repair hebdomadaire. La valeur de `gc_grace_seconds` recommandée dans options-donnees (DATA-ALERTE-04) est 86400 secondes (1 jour), ce qui exige un repair au moins toutes les 24h.

**Cependant**, le LLD répartit les repairs sur la semaine (1 keyspace/jour), ce qui signifie que chaque keyspace est réparé une fois par semaine, pas quotidiennement. Cela est incompatible avec `gc_grace_seconds = 86400`.

**Recommandation** : Aligner la fréquence de repair. Deux options :
1. `gc_grace_seconds = 86400` → repair quotidien de tous les keyspaces (ou utiliser Cassandra Reaper pour le repair continu).
2. `gc_grace_seconds = 864000` (10 jours, défaut) → repair hebdomadaire acceptable.

L'option 1 est préférable pour TWCS. Modifier le cron du LLD pour réparer tous les keyspaces quotidiennement.

**Sévérité** : Élevée — un `gc_grace_seconds` trop court sans repair assez fréquent provoque la résurrection de données supprimées (zombie data).

### INC-04 — Port 9100 (node_exporter) non référencé dans tous les documents réseau

| Document | Port 9100 mentionné |
|---|---|
| options-infra §3.2 | Non (liste des ports Cassandra uniquement) |
| DAT §4.2 (matrice de flux) | Non |
| HLD §2.2 | Oui (interaction Prometheus → node_exporter 9100) |
| LLD §7.3 | Oui |

**Verdict** : **Incohérence mineure.** Le port 9100 (node_exporter) est configuré dans le LLD et référencé dans le HLD, mais absent de la matrice de flux du DAT §4.2.

**Recommandation** : Ajouter le flux `Serveur monitoring → Nœud (9100/TCP, HTTP, node_exporter)` dans la matrice de flux du DAT.

**Sévérité** : Faible — omission documentaire, la configuration technique est correcte dans le LLD.

### INC-05 — `client_encryption_options.optional` : absent du LLD

| Document | Valeur |
|---|---|
| contexte-metier §3.2 | `optional: false` (explicitement mentionné) |
| options-securite §2.1 | `optional: false` |
| DAT §5.1 | Non mentionné dans l'extrait YAML |
| LLD §4 (`cassandra.yaml`) | **Absent** du bloc `client_encryption_options` |

**Verdict** : **Omission dans le LLD.** Le paramètre `optional: false` est crucial : il force toutes les connexions client à utiliser TLS. Son absence dans le `cassandra.yaml` du LLD signifie que Cassandra utilisera la valeur par défaut (`optional: true` dans certaines versions), ce qui permettrait des connexions non chiffrées.

**Recommandation** : Ajouter `optional: false` dans le bloc `client_encryption_options` du LLD.

**Sévérité** : Élevée — faille de sécurité potentielle si omis en production.

### INC-06 — Test de restauration : mensuel vs trimestriel

| Document | Fréquence |
|---|---|
| options-infra §5.3 | **Mensuel** |
| analyse-risques RO-03 | **Trimestriel** |
| DAT §7.2 | **Mensuel** (minimum trimestriel) |
| DAT §7.4 | **Mensuel** (minimum trimestriel) |
| HLD §7.4 | **Trimestriel** |

**Verdict** : **Incohérence mineure.** Les documents oscillent entre mensuel et trimestriel. Le DAT tente de concilier avec « mensuel (minimum trimestriel) ».

**Recommandation** : Uniformiser sur « mensuel » dans tous les documents, avec « trimestriel » comme minimum absolu. La formulation du DAT est la plus claire.

**Sévérité** : Faible — question de rigueur documentaire.

---

## 3. Complétude

### 3.1 Sujets couverts

| Sujet | Analyses | DAT | HLD | LLD |
|---|:---:|:---:|:---:|:---:|
| Topologie cluster | ✅ | ✅ | ✅ | ✅ |
| Installation air-gapped | ✅ | ✅ | ✅ | ✅ |
| Modèle de données | ✅ | ✅ | ✅ | ✅ (renvoi) |
| Sécurité (mTLS, LUKS, CIS, RBAC) | ✅ | ✅ | ✅ | ✅ |
| PKI et certificats | ✅ | ✅ | ✅ | ✅ |
| Monitoring | ✅ | ✅ | ✅ | ✅ |
| Backup / Restore | ✅ | ✅ | ✅ | ✅ |
| PCA / PRA | — | ✅ | ✅ | — |
| Conformité réglementaire | ✅ | ✅ | ✅ | — |
| Risques | ✅ | ✅ | — | — |
| Procédures opérationnelles | — | ✅ | — | ✅ |
| Checklist post-installation | — | — | — | ✅ |
| Diagrammes | — | Réf. | Mermaid inline | — |

### 3.2 Lacunes identifiées

| # | Lacune | Sévérité | Documents concernés |
|---|---|---|---|
| LAC-01 | Pas de procédure de **disaster recovery** (PRA) dans le LLD | Moyenne | LLD |
| LAC-02 | Pas de configuration **Cassandra Reaper** pour le repair continu (mentionné dans risques mais pas développé) | Faible | LLD |
| LAC-03 | Pas de configuration **logback.xml** dans le LLD (rotation des logs Cassandra) | Faible | LLD |
| LAC-04 | Pas de procédure de **rollback** détaillée en cas d'échec d'upgrade | Moyenne | LLD |
| LAC-05 | Les **diagrammes Mermaid** référencés dans le DAT (`diagrammes/*.mmd`) ne sont pas vérifiables (fichiers non fournis dans le scope de la revue) | Faible | DAT |

---

## 4. Traçabilité des alertes

### 4.1 Alertes métier → Risques

| Alerte (contexte-metier) | Reprise dans analyse-risques | Verdict |
|---|---|---|
| ALERTE-01 — Chiffrement jour 1 | ✅ → RS-02, lié | Tracé |
| ALERTE-02 — Racks immutables | ✅ → RT-01, RT-02 | Tracé |
| ALERTE-03 — SELinux RHEL 9 | ✅ → RO-05 | Tracé |
| ALERTE-04 — NTP critique | ✅ → RT-04 | Tracé |
| ALERTE-05 — Mises à jour air-gapped | ✅ → RS-07 | Tracé |
| ALERTE-06 — Compaction TWCS | ✅ → RT-05 | Tracé |
| ALERTE-07 — Capacité stockage | ✅ → RT-05 (partiellement) | Tracé |

### 4.2 Alertes des agents spécialisés → Risques

| Alerte | Reprise dans risques | Verdict |
|---|---|---|
| OPT-ALERTE-01 à 05 | ✅ Section 7 analyse-risques | Tracé |
| SEC-ALERTE-01 à 07 | ✅ Section 7 analyse-risques | Tracé |
| INFRA-ALERTE-01 à 09 | ✅ (partiellement — INFRA-ALERTE-04 et 06 non explicitement liées à un risque formel) | Partiellement tracé |
| DATA-ALERTE-01 à 06 | ✅ Section 7 analyse-risques | Tracé |

### 4.3 Alertes → DAT/HLD/LLD

Les alertes sont consolidées dans :
- DAT §10.4 : ✅ (17 alertes reprises)
- HLD Annexe A : ✅ (14 alertes renumérotées ALERTE-01 à 14)
- LLD Annexe B : ✅ (22 alertes consolidées)

**Observation** : La renumérotation dans le HLD (ALERTE-01 à ALERTE-14) crée une **confusion** avec les ALERTE-01 à 07 du contexte-métier. Les préfixes originaux (SEC-ALERTE, INFRA-ALERTE, etc.) sont perdus dans le HLD.

**Recommandation** : Conserver les préfixes d'origine dans le HLD pour maintenir la traçabilité.

**Sévérité** : Faible.

---

## 5. Conformité réglementaire

### 5.1 IEC 62443

| Exigence | Couverture | Verdict |
|---|---|---|
| Zones et conduits (3-2) | 3 VLANs, firewall inter-VLAN | ✅ Conforme |
| Authentification (3-3 SR 1.1) | PasswordAuthenticator, moindre privilège | ✅ Conforme |
| Contrôle d'accès (3-3 SR 2.1) | CassandraAuthorizer, rôles par app | ✅ Conforme |
| Intégrité communications (3-3 SR 3.1) | mTLS complet, TLSv1.3 | ✅ Conforme |
| Confidentialité données (3-3 SR 4.1) | LUKS + mTLS | ✅ Conforme |
| Journalisation (3-3 SR 6.1) | Audit logging + auditd + rsyslog | ✅ Conforme |
| Durcissement (3-3 SR 7.1) | CIS L1 + SELinux + services désactivés | ✅ Conforme |
| Disponibilité (3-3 SR 7.6) | 6N RF=3, PCA/PRA | ✅ Conforme |
| Gestion patches (2-4 SPE 2) | Dépôt miroir, veille CVE | ⚠️ Partiel (délai structurel air-gap) |

**Niveau cible SL2–SL3** : correctement adressé. Le mTLS et le LUKS couvrent les exigences SL3.

### 5.2 RGPD

| Exigence | Couverture | Verdict |
|---|---|---|
| Art. 32 — Mesures techniques | mTLS + LUKS + RBAC | ✅ Conforme |
| Art. 17 — Droit à l'effacement | TTL + TWCS + documentation gc_grace_seconds | ✅ Conforme |
| Art. 30 — Registre des traitements | Mentionné « à formaliser » | ⚠️ Non réalisé |
| Art. 33 — Notification violation | Dépend du SIEM client | ⚠️ Conditionnel |

**Observation** : L'art. 30 (registre des traitements) est identifié dans le DAT comme « à formaliser » mais aucun livrable ne le produit. Si des données personnelles sont stockées, ce registre est une obligation légale.

### 5.3 NIS2

| Exigence | Couverture | Verdict |
|---|---|---|
| Gestion des risques (Art. 21) | Analyse de risques complète | ✅ Conforme |
| Chaîne d'approvisionnement | Dépôt miroir, vérification SHA256 | ✅ Conforme |
| Chiffrement (Art. 21-2h) | mTLS + LUKS | ✅ Conforme |
| Continuité d'activité | PCA/PRA, backup Medusa | ✅ Conforme |
| Gestion des incidents (Art. 23) | Conditionnel (SIEM client) | ⚠️ Partiel |
| Gestion des vulnérabilités | Veille CVE, SLA patching | ⚠️ Partiel (délai air-gap) |

---

## 6. Qualité rédactionnelle

### 6.1 Structure

| Critère | Évaluation |
|---|---|
| Structure logique des documents | **Excellente** — progression naturelle du contexte aux détails techniques |
| Cohérence des titres et sections | **Très bonne** — conventions respectées entre documents |
| Tables de matières | **Bonne** — présentes dans DAT et LLD |
| Liens inter-documents | **Bonne** — références croisées entre analyses et livrables finaux |

### 6.2 Clarté et exploitabilité

| Critère | Évaluation |
|---|---|
| Justification des choix (matrices de décision) | **Excellente** — chaque option analysée avec pondération, score, recommandation |
| Exploitabilité par un DBA/admin | **Excellente** — le LLD est directement exécutable (commandes, fichiers de config, scripts) |
| Alertes et avertissements | **Très bonne** — codification systématique avec préfixes (ALERTE, SEC-ALERTE, etc.) |
| Checklist post-installation | **Excellente** — 42 points de vérification dans le LLD |

### 6.3 Points d'amélioration rédactionnels

- **LLD** : l'absence d'accents (« Prerequis systeme », « Procedures operationnelles ») est volontaire et cohérente mais crée un décalage avec les autres documents qui utilisent les accents. Uniformiser.
- **HLD** : les diagrammes Mermaid inline sont un point fort mais certaines images sont référencées avec des liens markdown (`![...](diagrammes/...)`) qui ne fonctionneront pas.

---

## 7. Synthèse des incohérences

| # | Incohérence | Sévérité | Documents | Action requise |
|---|---|:---:|---|---|
| INC-01 | `num_tokens` : 16 dans LLD vs 4–8 partout ailleurs | **Moyenne** | LLD | Aligner sur 8 |
| INC-02 | GC : G1GC dans DAT vs ZGC dans LLD | **Moyenne** | DAT, LLD | Documenter le choix, créer ADR si ZGC |
| INC-03 | Fréquence repair : quotidien vs hebdomadaire (incompatible avec `gc_grace_seconds=86400`) | **Élevée** | DAT, HLD, LLD, risques | Aligner repair quotidien OU augmenter gc_grace_seconds |
| INC-04 | Port 9100 absent de la matrice de flux du DAT | **Faible** | DAT | Ajouter le flux |
| INC-05 | `optional: false` manquant dans `client_encryption_options` du LLD | **Élevée** | LLD | Ajouter le paramètre |
| INC-06 | Test de restauration : mensuel vs trimestriel | **Faible** | Tous | Uniformiser |

| # | Omission | Sévérité | Action |
|---|---|:---:|---|
| ADR-014 | Absent de l'index ADR | **Faible** | Ajouter dans `adr/index.md` |
| Renumérotation HLD | Alertes renumérotées sans préfixe original | **Faible** | Conserver les préfixes d'origine |
| RGPD Art. 30 | Registre des traitements « à formaliser » | **Moyenne** | Planifier la production de ce livrable |

---

## 8. Recommandations

### Actions bloquantes (avant mise en production)

1. **Corriger INC-03** : aligner la fréquence de repair avec `gc_grace_seconds`. Si `gc_grace_seconds = 86400`, le repair doit être quotidien sur tous les keyspaces.
2. **Corriger INC-05** : ajouter `optional: false` dans `client_encryption_options` du LLD.
3. **Corriger INC-01** : aligner `num_tokens` sur 8 dans le LLD.

### Actions recommandées (avant validation du DAT)

4. **Corriger INC-02** : trancher entre G1GC et ZGC, documenter le choix dans le DAT.
5. **Ajouter ADR-014** dans l'index des ADR.
6. **Ajouter le port 9100** dans la matrice de flux du DAT (INC-04).
7. **Uniformiser** la fréquence de test de restauration (INC-06).

### Actions souhaitables

8. Conserver les préfixes d'alertes dans le HLD pour la traçabilité.
9. Uniformiser l'usage des accents dans le LLD.
10. Planifier la production du registre des traitements RGPD (Art. 30).

---

## Protocole de retour

```yaml
status: VALIDÉ AVEC RÉSERVES
deliverable: rapport-revue
summary: >
  Cohérence globale excellente sur 11 livrables. 14 ADR correctement
  propagés dans DAT/HLD/LLD. 6 incohérences détectées dont 2 de
  sévérité élevée (fréquence repair vs gc_grace_seconds, paramètre
  TLS optional manquant dans le LLD). Conformité IEC 62443 / RGPD /
  NIS2 correctement adressée avec réserves mineures. Qualité
  rédactionnelle et exploitabilité du LLD remarquables.
alerts:
  - severity: high
    code: INC-03
    message: "Fréquence repair incompatible avec gc_grace_seconds=86400 — risque de zombie data"
  - severity: high
    code: INC-05
    message: "optional: false manquant dans client_encryption_options du LLD — connexions non chiffrées possibles"
  - severity: medium
    code: INC-01
    message: "num_tokens: 16 dans le LLD vs 4-8 dans DAT/HLD — impact distribution tokens"
  - severity: medium
    code: INC-02
    message: "GC JVM non aligné entre DAT (G1GC) et LLD (ZGC) — choix à documenter"
  - severity: medium
    code: RGPD-ART30
    message: "Registre des traitements RGPD identifié mais non produit"
  - severity: low
    code: INC-04
    message: "Port 9100 (node_exporter) absent de la matrice de flux du DAT"
  - severity: low
    code: INC-06
    message: "Fréquence test de restauration non uniforme entre documents"
  - severity: low
    code: ADR-INDEX
    message: "ADR-014 (LOCAL_QUORUM) absent de l'index ADR"
```
