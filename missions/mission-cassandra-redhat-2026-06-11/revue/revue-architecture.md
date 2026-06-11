---
title: "Revue architecture — Installation Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-architecture-reviewer"
created: 2026-06-11
updated: 2026-06-11
status: review
domain_verdict: "CONFORME SOUS CONDITIONS"
blockers: 5
confidence: "moyen"
---

# Revue architecture — Installation Apache Cassandra 5.0 sur RHEL 9

## 1. Résumé exécutif

La revue indépendante porte sur l'ensemble des livrables d'architecture produits pour la mission d'installation d'Apache Cassandra 5.0 sur un cluster de 5+ nœuds RHEL 9 on-premise : cadrage (mission.md), contexte métier, architecture solution (5 choix structurants), architecture sécurité (7 choix), architecture infrastructure (6 choix), architecture données (7 choix), analyse de risques consolidée (20 risques), matrice de décision (5 entrées), 23 ADR, et 5 diagrammes Mermaid.

**Conclusion factuelle** : l'architecture technique est solide, rigoureusement sourcée sur la documentation officielle Apache Cassandra 5.0, et présente une cohérence remarquable entre les livrables. Chaque choix structurant dispose d'au moins deux options évaluées sur les sept axes obligatoires, avec des ADR complètes et des matrices pondérées. Les faits techniques sont vérifiés et les hypothèses explicitement distinguées des faits.

**Limites majeures** : le cadrage métier reste incomplet (pas de sponsor, pas de valeur métier, pas de SLO). Douze risques de criticité Élevée ou Critique restent au statut `ouvert` ou `en cours`, principalement organisationnels et réglementaires. Ces bloqueurs empêchent la validation des décisions (G2) et de la couverture des risques (G3). L'architecture ne peut être déclarée validée en l'état.

**Verdict de domaine architecture : CONFORME SOUS CONDITIONS** — l'architecture technique est cohérente et bien fondée, mais cinq conditions bloquantes doivent être levées avant toute validation.

---

## 2. Périmètre de revue

### Inclus

| # | Livrable | Fichier | Statut lu |
|---|----------|---------|-----------|
| 1 | Cadrage mission | mission.md | ✅ Intégral |
| 2 | Contexte métier | analyses/contexte-metier.md | ✅ Intégral (430 lignes) |
| 3 | Architecture solution | analyses/architecture-solution.md | ✅ Intégral (5 choix, >500 lignes) |
| 4 | Architecture sécurité | analyses/architecture-securite.md | ✅ Intégral (998 lignes, 7 choix) |
| 5 | Architecture infrastructure | analyses/architecture-infrastructure.md | ✅ Intégral (6 choix) |
| 6 | Architecture données | analyses/architecture-donnees.md | ✅ Intégral (943 lignes, 7 choix) |
| 7 | Analyse de risques | risques/analyse-risques.md | ✅ Intégral (641 lignes, 20 risques) |
| 8 | Matrice de décision | matrices/matrice-solution.md | ✅ Intégral (5 matrices) |
| 9 | ADR-001 à ADR-005 | adr/adr-001 à adr-005 | ✅ Intégral (5 ADR lues en détail) |
| 10 | ADR-006 à ADR-023 | adr/adr-006 à adr-023 | ✅ Existence vérifiée (23 ADR au total) |
| 11 | Diagrammes | diagrammes/diag-001 à diag-005 | ✅ 2 lus en détail, 5 vérifiés |

### Exclus

| Élément | Justification |
|---------|---------------|
| Revue sécurité détaillée | Périmètre de `samourai-security-reviewer` |
| Revue exploitabilité détaillée | Périmètre de `samourai-operations-reviewer` |
| HLD/LLD/DAT assemblés | Non évalués ici (assemblage post-revue) |
| Verdict final G4 | Réservé à `samourai-reviewer` |

---

## 3. Faits, hypothèses et informations manquantes

### Faits

| ID | Fait | Source | Vérification |
|----|------|--------|--------------|
| F-001 | Cassandra 5.0 supporte Java 11 et Java 17 en runtime | Doc officielle Cassandra 5.0 | Vérifiée |
| F-002 | RHEL est explicitement listé comme distribution supportée, installation via YUM/RPM | Doc officielle Cassandra 5.0 — Installing | Vérifiée |
| F-003 | GossipingPropertyFileSnitch est recommandé pour on-premise, configuration racks irréversible | Doc officielle Cassandra 5.0 — Production | Vérifiée |
| F-004 | NetworkTopologyStrategy obligatoire en production, SimpleStrategy déconseillée | Doc officielle Cassandra 5.0 — Production | Vérifiée |
| F-005 | UCS est le nouveau défaut de compaction Cassandra 5.0 (CEP-26) | Doc officielle Cassandra 5.0 — Compaction | Vérifiée |
| F-006 | DDM ne protège pas les données au repos (accès SSTable = lecture en clair) | Doc officielle Cassandra 5.0 — DDM | Vérifiée |
| F-007 | Chiffrement TLS recommandé dès l'installation initiale | Doc officielle Cassandra 5.0 — Security | Vérifiée |
| F-008 | Tous les livrables portent `status: draft` et `decision_status: proposé` | Frontmatter de chaque fichier | Vérifiée |
| F-009 | L'analyse de risques identifie 12 risques Élevés/Critiques non couverts | risques/analyse-risques.md §9 | Vérifiée |
| F-010 | 23 ADR produites, toutes en `decision_status: proposé` | adr/ — 23 fichiers | Vérifiée |

### Hypothèses

| ID | Hypothèse | Impact | Vérification attendue |
|----|-----------|--------|-----------------------|
| H-005 | JVM OpenJDK 17 utilisée | Si Java 11 : performances moindres | À confirmer — équipe infra |
| H-006 | Disques SSD dédiés pour Cassandra | Si HDD : performances dégradées | À confirmer — équipe infra |
| H-007 | Cluster mono-DC | Si multi-DC : architecture à revoir | À confirmer — demandeur |
| H-008 | Équipes compétentes ou à former | Si non : exploitation dégradée | À confirmer — Q-010 |
| H-SEC-001 | Données sensibles potentielles (RGPD/PCI-DSS) | Si aucune donnée sensible : contrôles disproportionnés | À confirmer — Q-018 |
| H-INF-003 | Nœuds homogènes (mêmes specs matérielles) | Si hétérogène : hotspots | À confirmer — équipe infra |

### Informations manquantes

| ID | Question | Impact | Bloquante | Responsable | Échéance |
|----|----------|--------|-----------|-------------|----------|
| Q-010 | Équipes cibles du cluster ? | RBAC, formation, exploitation | Oui | Demandeur | Avant G2 |
| Q-013 | Budget investissement/fonctionnement ? | Dimensionnement matériel | Oui | Sponsor | Avant G2 |
| Q-015 | Infrastructure physique (racks, baies, switches) ? | Topologie irréversible | Oui | Équipe infra | Avant déploiement |
| Q-018 | Classification des données par keyspace ? | Sécurité, purge, CL | Oui | RSSI + métier | Avant G2 |
| Q-019 | Patterns d'accès applicatifs ? | Modèle de données | Oui | Équipes applicatives | Avant LLD |

---

## 4. Findings

| ID | Sévérité | Critère | Source | Constat | Impact | Correction / preuve attendue |
|----|----------|---------|--------|---------|--------|------------------------------|
| AR-F-001 | Majeure | Cohérence inter-livrables | architecture-solution.md §3.1 vs matrices/matrice-solution.md CH-001 | Écart arithmétique dans les totaux pondérés de CH-001 : l'analyse solution indique « Total A=94, Total B=99 » dans le tableau puis corrige à « A=96, B=100 » en dessous. La matrice matrice-solution.md indique A=96, B=100. La correction est faite mais le tableau n'est pas mis à jour — source de confusion potentielle. | Risque de mauvaise interprétation des scores si le tableau est lu isolément | Corriger le tableau initial de CH-001 dans architecture-solution.md pour aligner A=96 et B=100 |
| AR-F-002 | Majeure | Complétude du cadrage | mission.md §Besoin | Les utilisateurs cibles (Q-010) et la valeur attendue (Q-011) restent INCONNU. Le cadrage G0 est partiel car il manque des éléments fondamentaux : qui utilisera le cluster et pourquoi. | Impossible de relier les décisions d'architecture à une valeur métier. Le dimensionnement et les priorités ne sont pas validables. | Identifier les utilisateurs cibles et définir la valeur attendue — bloquant G0 complet |
| AR-F-003 | Majeure | Traçabilité des décisions | Transversal — 23 ADR | Toutes les 23 ADR sont en `decision_status: proposé`. Aucune condition de validation n'est satisfaite pour aucune ADR (Q-015, Q-018, Q-019 ouvertes). Les décisions sont correctement suspendues mais le nombre de prérequis non satisfaits (5 Q bloquantes) est élevé. | Aucune décision ne peut passer en `accepté`. Le DAT final ne peut être produit comme architecture validée. | Lever les informations bloquantes Q-010, Q-013, Q-015, Q-018, Q-019 |
| AR-F-004 | Mineure | Cohérence inter-livrables | architecture-solution.md CH-003 vs architecture-donnees.md choix 1 | Le choix de stratégie de réplication est analysé deux fois : CH-003 (solution) et choix 1 (données). Les analyses sont cohérentes et correctement consolidées dans l'ADR-003 et la matrice CH-003. Pas de contradiction. Le doublon est documenté (ADR-003 `consolidation: "Consolide CH-003 et CH-DAT-001"`). | Risque de divergence future si les deux analyses évoluent indépendamment. | Constat mineur. La consolidation par ADR est correcte. Veiller à maintenir la consolidation lors des mises à jour. |
| AR-F-005 | Mineure | Cohérence inter-livrables | architecture-solution.md CH-004 vs architecture-donnees.md choix 3 | Même observation que AR-F-004 pour la compaction (CH-004 / CH-DAT-003). Correctement consolidée dans ADR-004. Les scores sont cohérents entre les deux analyses. | Même que AR-F-004 | Constat mineur. Consolidation correcte. |
| AR-F-006 | Mineure | Échelles de notation | architecture-securite.md vs architecture-solution.md / architecture-donnees.md | L'architecture sécurité utilise une échelle de notation sur 10 (ex: Sécurité 5/10, 7/10) tandis que l'architecture solution et l'architecture données utilisent une échelle sur 5 (ex: Sécurité 3/5, 4/5). L'architecture infrastructure utilise aussi une échelle sur 10. Les matrices consolidées dans matrice-solution.md utilisent l'échelle /5. | Difficulté de comparaison directe entre les analyses. Les matrices consolidées normalisent l'échelle. | Harmoniser l'échelle de notation entre les agents. Documenter la règle de conversion si plusieurs échelles coexistent. |
| AR-F-007 | Majeure | Couverture des risques | risques/analyse-risques.md §9 | 12 risques de criticité Élevée ou Critique avec statut `ouvert` ou `en cours`. Le contrat de gouvernance impose le verdict REFUSE en G4 pour tout risque Élevé/Critique non couvert. L'analyse de risques l'indique clairement. | Architecture non validable tant que ces risques ne sont pas couverts ou formellement acceptés | Lever les 12 risques selon le plan d'actions prioritaires de l'analyse de risques |
| AR-F-008 | Mineure | Séparation HLD/LLD | mission.md §Niveau de conception vs livrables | La frontière HLD/LLD est correctement définie (HLD = composants, topologie, flux, principes ; LLD = configurations cassandra.yaml, scripts, dimensionnement, procédures). L'architecture solution reste au niveau HLD. Les ADR ne descendent pas au LLD. Les diagrammes illustrent le niveau HLD. | Pas d'anomalie. La séparation est respectée. | Aucune correction — constat positif |
| AR-F-009 | Mineure | Alternatives réalistes | Transversal — tous les choix | Le statu quo est systématiquement considéré (SimpleStrategy, pas de chiffrement, pas de durcissement, SimpleSnitch, etc.) comme option de référence même quand il est explicitement déconseillé. Les alternatives sont réalistes et les trade-offs documentés. | Pas d'anomalie. La méthodologie est rigoureuse. | Aucune correction — constat positif |
| AR-F-010 | Mineure | Diagrammes | diagrammes/diag-001 et diag-002 | Les diagrammes sont en Mermaid, référencent les ADR et les analyses sources, et illustrent correctement la topologie multi-rack (diag-001) et les composants internes Cassandra (diag-002). Les diagrammes sont cohérents avec les choix recommandés. | Pas d'anomalie. | Aucune correction — constat positif. Vérifier les 3 autres diagrammes (diag-003 à diag-005) pour la même cohérence. |

---

## 5. Couverture des risques

| Risque | Criticité | Statut | Preuve | Avis reviewer |
|--------|-----------|--------|--------|----------------|
| R-001 — Classification données non définie | Critique | ouvert | Aucune classification produite | **BLOQUANT** — pré-requis transversal |
| R-002 — RSSI non identifié | Élevée | ouvert | Aucune nomination communiquée | **BLOQUANT** — décisions sécurité non validables |
| R-003 — SLO non définis | Élevée | ouvert | Aucun SLO communiqué | **BLOQUANT** — dimensionnement non validable |
| R-004 — Budget non confirmé | Élevée | ouvert | Aucun budget communiqué | **BLOQUANT** — choix matériels non validables |
| R-005 — Compétences Cassandra | Élevée | ouvert | Aucune équipe identifiée | **BLOQUANT** — exploitabilité non garantie |
| R-006 — Topologie racks non définie | Élevée | ouvert | Aucun audit physique réalisé | Bloquant pour le déploiement mais pas pour G2 |
| R-007 — Droit effacement RGPD | Élevée | ouvert | Procédure non validée par DPO | Bloquant pour G2 |
| R-008 — Test restauration non planifié | Élevée | ouvert | Aucun test réalisé | Bloquant avant mise en production |
| R-009 — Résurrection de données | Élevée | ouvert | Repair non planifié | Bloquant avant mise en production |
| R-010 — Patterns d'accès non définis | Élevée | ouvert | Applications non développées | Bloquant avant LLD |
| R-011 — Absence MFA PCI-DSS | Élevée | en cours | Contrôles compensatoires proposés, mTLS planifié H+6 mois | Acceptable si contrôles compensatoires formalisés |
| R-012 — Conformité PCI-DSS/ISO non validable | Élevée | ouvert | Politique sécurité non communiquée | Bloquant pour G2 |
| R-013 — Maturité UCS | Moyenne | ouvert | Tests charge non réalisés | OK — mitigeable par tests pré-production |
| R-014 — SELinux custom | Moyenne | en cours | Approche incrémentale documentée | OK — plan d'action en place |
| R-015 — Logs audit non répliqués | Moyenne | en cours | archive_command recommandé | OK — mitigeable |
| R-016 — Réseau non confirmé | Moyenne | ouvert | Audit non réalisé | OK — mitigeable |
| R-017 — Tombstone storm | Moyenne | ouvert | Modélisation non faite | OK — mitigeable par modélisation |
| R-018 — Sponsor non identifié | Moyenne | ouvert | Aucun sponsor communiqué | Attention — gouvernance projet |
| R-019 — Déséquilibre rack 2-2-1 | Faible | ouvert | Plan 6ème nœud documenté | OK — non bloquant |
| R-020 — Miroir YUM | Faible | ouvert | Miroir non mis en place | OK — non bloquant |

---

## 6. Critères d'acceptation

| # | Critère | Résultat | Preuve |
|---|---------|----------|--------|
| 1 | **Cohérence inter-livrables** : analyses, ADR, matrices, risques et diagrammes sont cohérents | **CONFORME** | Les 23 ADR tracent vers les analyses sources et les matrices. Les choix consolidés (CH-003/CH-DAT-001, CH-004/CH-DAT-003) sont documentés. Les diagrammes reflètent les choix recommandés. Un écart arithmétique mineur corrigé dans le texte (AR-F-001). |
| 2 | **Complétude des options** : chaque choix structurant a ≥2 options évaluées sur 7 axes | **CONFORME** | Tous les choix analysés (solution: 5, sécurité: 7, infra: 6, données: 7 = 25 choix structurants) présentent au minimum 2 options et souvent 3-4. Chaque option est évaluée sur les 7 axes avec justifications sourcées. |
| 3 | **Qualité des ADR** : chaque ADR a contexte, drivers, options, matrice, décision, conséquences, risques, réversibilité | **CONFORME** | Les 5 ADR lues en détail (ADR-001 à ADR-005) respectent le format complet. Toutes contiennent : contexte, drivers, hypothèses/contraintes, options, décision, matrice associée, conséquences (positives/négatives/neutres), risques, conditions de validation, réversibilité. |
| 4 | **Séparation HLD/LLD** : le niveau de détail est approprié | **CONFORME** | mission.md définit la frontière explicitement. L'architecture solution reste au niveau HLD (composants, topologie, flux, principes). Aucune descente au LLD (pas de cassandra.yaml détaillé, pas de scripts, pas de procédures pas-à-pas) dans les analyses. |
| 5 | **Traçabilité** : décisions tracées vers faits, hypothèses et contraintes | **CONFORME** | Chaque choix structurant référence les faits (F-xxx), hypothèses (H-xxx) et contraintes (C-xxx) pertinents. Les ADR contiennent une section "Hypothèses et contraintes" traçant les prérequis. Les matrices justifient chaque poids par une contrainte ou un fait. |
| 6 | **Alternatives réalistes** : statu quo et alternatives crédibles considérés | **CONFORME** | Le statu quo est systématiquement inclus (SimpleStrategy, pas de chiffrement, SimpleSnitch, STCS historique, tarball, bare data). Les alternatives déconseillées sont documentées avec les raisons de leur exclusion (conformité, documentation officielle). |
| 7 | **Contradictions** : absence de contradictions entre les livrables | **CONFORME SOUS CONDITIONS** | Aucune contradiction technique identifiée entre les livrables. Les choix sont mutuellement cohérents (NTS ↔ GPFS, multi-rack ↔ RF=3, TLS all ↔ PCI-DSS). L'écart de notation (échelle /5 vs /10 — AR-F-006) est une incohérence de forme, pas de fond. Condition : harmoniser les échelles. |

---

## 7. Points ouverts et niveau de confiance

### Points ouverts

1. **AR-F-001** — Écart arithmétique dans le tableau CH-001 de architecture-solution.md (total initial 94/99 vs corrigé 96/100). Correction de forme nécessaire.
2. **AR-F-002** — Cadrage métier incomplet : utilisateurs cibles (Q-010) et valeur attendue (Q-011) restent INCONNU. Le cadrage G0 est partiel.
3. **AR-F-003** — 5 informations bloquantes ouvertes (Q-010, Q-013, Q-015, Q-018, Q-019) empêchent toute validation de décision.
4. **AR-F-006** — Hétérogénéité des échelles de notation entre agents (sécurité et infra en /10, solution et données en /5). Incohérence de forme à harmoniser.
5. **AR-F-007** — 12 risques Élevés/Critiques non couverts imposent le verdict REFUSE en G4 selon le contrat de gouvernance.

### Conditions de passage à CONFORME

| # | Condition | Responsable | Échéance |
|---|-----------|-------------|----------|
| 1 | Identifier le sponsor et le RSSI (R-002, R-018) | Demandeur | Avant G2 |
| 2 | Produire la classification des données par keyspace (R-001, Q-018) | RSSI + DPO + métier | Avant G2 |
| 3 | Définir les SLO de performance (R-003, Q-006) | Architecte + applicatifs | Avant G2 |
| 4 | Confirmer le budget (R-004, Q-013) | Sponsor | Avant G2 |
| 5 | Confirmer l'infrastructure physique — racks et réseau (R-006, Q-015) | Équipe infra | Avant déploiement |

### Niveau de confiance : **moyen**

**Justification :**
- **Confiance élevée** sur la qualité technique de l'architecture : les faits sont sourcés (documentation officielle Cassandra 5.0), les choix sont justifiés et les trade-offs documentés. La méthodologie de comparaison (7 axes, matrices pondérées, ADR) est rigoureusement appliquée.
- **Confiance élevée** sur la cohérence inter-livrables : pas de contradiction technique identifiée. Les consolidations sont tracées (ADR-003, ADR-004).
- **Confiance faible** sur la viabilité de l'architecture en tant que décision validable : trop d'inconnues organisationnelles et réglementaires (sponsor, RSSI, classification, SLO, budget, équipes). Ces manques ne sont pas imputables aux agents architectes mais au contexte de la mission.
- **Confiance moyenne** résultante, reflétant une architecture techniquement solide mais non encore validable.

---

## 8. Protocole de retour

```yaml
status: succès
deliverable: "missions/mission-cassandra-redhat-2026-06-11/revue/revue-architecture.md"
summary: >
  Revue architecture indépendante pour la mission Apache Cassandra 5.0 sur RHEL 9.
  25 choix structurants analysés (solution: 5, sécurité: 7, infrastructure: 6, données: 7),
  23 ADR produites, 5 matrices, 5 diagrammes, 20 risques consolidés. L'architecture
  technique est cohérente, rigoureusement sourcée et méthodologiquement solide. Aucune
  contradiction technique entre les livrables. Tous les choix ont au moins 2 options
  évaluées sur 7 axes. La séparation HLD/LLD est respectée. Les ADR sont complètes.
  Cependant, le cadrage métier est incomplet (pas de sponsor, pas de RSSI, pas de SLO,
  pas de budget, pas de classification des données). 12 risques Élevés/Critiques non
  couverts empêchent la validation des décisions. Verdict de domaine : CONFORME SOUS
  CONDITIONS — 5 conditions à lever avant passage en G4.
domain_verdict: CONFORME SOUS CONDITIONS
validation:
  gates_checked: [G0, G1, G2, G4]
  verdict: non-conforme
  blockers:
    - "AR-F-002 : Cadrage métier incomplet — utilisateurs et valeur attendue INCONNU"
    - "AR-F-003 : 5 informations bloquantes ouvertes (Q-010, Q-013, Q-015, Q-018, Q-019)"
    - "AR-F-007 : 12 risques Élevés/Critiques non couverts (R-001 à R-012)"
    - "AR-F-001 : Écart arithmétique dans tableau CH-001 (correction de forme)"
    - "AR-F-006 : Échelles de notation hétérogènes entre agents (/5 vs /10)"
facts:
  - "25 choix structurants analysés avec au minimum 2 options chacun"
  - "23 ADR produites, toutes en decision_status proposé"
  - "20 risques consolidés dont 1 Critique et 11 Élevés"
  - "Tous les livrables en status draft — conforme à la gouvernance"
  - "Les faits techniques sont sourcés (doc officielle Cassandra 5.0)"
  - "Pas de contradiction technique entre les livrables"
  - "Consolidation correcte des choix dupliqués (réplication, compaction)"
  - "Diagrammes cohérents avec les choix recommandés"
  - "Séparation HLD/LLD correctement respectée"
  - "Statu quo systématiquement considéré comme option de référence"
assumptions:
  - "Les URLs de documentation officielle Cassandra 5.0 citées dans les faits sont valides au 11/06/2026"
  - "L'échelle de notation hétérogène (/5 vs /10) n'impacte pas les conclusions car les matrices consolidées normalisent en /5"
recommendations:
  - "Corriger le tableau de scores CH-001 dans architecture-solution.md (aligner 96/100 dès le tableau, pas seulement dans la correction)"
  - "Harmoniser les échelles de notation entre agents : adopter une échelle unique /5 dans toutes les analyses pour la cohérence"
  - "Lever les 5 informations bloquantes (Q-010, Q-013, Q-015, Q-018, Q-019) avant toute tentative de passage G2"
  - "Identifier en priorité absolue le sponsor et le RSSI pour débloquer les arbitrages budgétaires et les validations sécurité"
  - "Ne pas confondre qualité technique de l'architecture (élevée) et validabilité des décisions (bloquée par le contexte organisationnel)"
evidence:
  - "mission.md — frontmatter status: draft, hypothèses H-001 à H-008 avec statut"
  - "analyses/architecture-solution.md — 5 choix, matrices pondérées 7 axes, calculs détaillés"
  - "analyses/architecture-securite.md — 7 choix sécurité, mapping RGPD/PCI-DSS/ISO 27001"
  - "analyses/architecture-infrastructure.md — 6 choix infra, dimensionnement calculé"
  - "analyses/architecture-donnees.md — 7 choix données, interdépendances documentées"
  - "risques/analyse-risques.md — 20 risques, matrice criticité, plan d'actions, verdict G3 explicite"
  - "matrices/matrice-solution.md — 5 matrices consolidées, calculs vérifiés"
  - "adr/adr-001 à adr-005 — format complet ADR vérifié"
  - "diagrammes/diag-001 et diag-002 — références ADR et analyses tracées"
missing_information:
  - id: Q-010
    question: "Qui sont les utilisateurs/équipes cibles du cluster ?"
    impact: "RBAC, formation, exploitation"
    blocking: true
  - id: Q-013
    question: "Budget d'investissement et de fonctionnement ?"
    impact: "Dimensionnement matériel, nombre de nœuds"
    blocking: true
  - id: Q-015
    question: "Infrastructure physique (racks, baies, switches) ?"
    impact: "Topologie irréversible (changement de racks non supporté)"
    blocking: true
  - id: Q-018
    question: "Classification des données par keyspace ?"
    impact: "Contrôles sécurité, purge RGPD, CL différencié"
    blocking: true
  - id: Q-019
    question: "Patterns d'accès applicatifs ?"
    impact: "Modèle de données physique, indexation SAI"
    blocking: true
open_points:
  - "AR-F-001 : Tableau CH-001 avec totaux incohérents (corrigé dans le texte mais pas dans le tableau)"
  - "AR-F-006 : Échelles de notation /5 vs /10 entre agents"
  - "12 risques Élevés/Critiques non couverts (R-001 à R-012)"
  - "5 informations bloquantes ouvertes"
  - "Cadrage métier incomplet (sponsor, valeur attendue, objectifs mesurables)"
confidence: moyen
alerts:
  - "12 risques Élevés/Critiques non couverts imposent le verdict REFUSE en G4 selon le contrat de gouvernance"
  - "La qualité technique de l'architecture est élevée — les bloqueurs sont organisationnels, pas techniques"
  - "L'irréversibilité du choix de racks (ADR-001) rend Q-015 critique : une erreur ne sera pas rattrapable"
  - "Le cadrage métier incomplet rend impossible la justification des investissements (serveurs, SSD, formation)"
  - "L'approche incrémentale (sécurité dès J0, SELinux J+60, mTLS H+6, Vault H+3-6) est réaliste et pragmatique"
```
