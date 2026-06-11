---
title: "Rapport de validation — Installation Apache Cassandra 5.0 sur RHEL 9"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-reviewer"
created: 2026-06-11
updated: 2026-06-11
status: review
verdict: "REFUSE"
blockers: 21
major_uncovered_risks: 12
---

# Rapport de validation — Installation Apache Cassandra 5.0 sur RHEL 9

## 1. Verdict

**REFUSE**

L'architecture proposée pour le déploiement d'Apache Cassandra 5.0 sur un cluster de 5+ nœuds RHEL 9 on-premise est **techniquement solide et méthodologiquement rigoureuse**, mais elle ne peut pas être validée en l'état. Le verdict REFUSE est imposé par l'application stricte du contrat de gouvernance Samourai ArchiKit pour les raisons suivantes :

1. **G3 — 12 risques de criticité Élevée ou Critique au statut `ouvert` ou `en cours`** : le contrat de gouvernance stipule qu'un risque Élevé/Critique non couvert (ni `couvert` avec preuve, ni `accepté` avec responsable nommé, justification et date d'expiration) impose le verdict REFUSE. Les 12 risques concernés sont : R-001 (Critique, ouvert), R-002 à R-010 (Élevée, ouvert), R-011 (Élevée, en cours), R-012 (Élevée, ouvert).

2. **G0 — Cadrage incomplet** : 6 informations bloquantes restent ouvertes (Q-010, Q-013, Q-015, Q-018, Q-019, Q-INF-006). Les utilisateurs cibles, la valeur métier, le budget, la classification des données, les patterns d'accès et les RTO/RPO sont inconnus.

3. **G4 — Deux revues de domaine NON CONFORMES** : la revue sécurité (9 findings, dont 2 critiques et 4 majeurs) et la revue exploitation (9 bloqueurs, dont 4 critiques et 5 majeurs) rendent un verdict NON CONFORME. La revue architecture rend CONFORME SOUS CONDITIONS avec 5 conditions bloquantes non levées.

4. **Livrables opérationnels absents** : les répertoires HLD, LLD et DAT sont vides — aucun runbook, aucune procédure, aucun document d'exploitation n'a été produit.

**Conséquences du verdict REFUSE :**
- Les livrables restent en `status: draft` — ils ne peuvent pas passer à `final`.
- Les 23 ADR restent en `decision_status: proposé` — aucune ne peut passer à `accepté`.
- L'architecture ne peut pas être présentée comme validée.
- Aucun export final ne doit être produit sans mention explicite de « brouillon non validé ».

**Point positif à souligner** : la qualité technique de l'architecture est élevée. Les choix sont solides, sourcés sur la documentation officielle Cassandra 5.0, et la méthodologie (7 axes, matrices pondérées, ADR complètes, 25 choix structurants) est rigoureusement appliquée. Les bloqueurs sont majoritairement organisationnels et réglementaires, pas techniques.

---

## 2. Synthèse des portes

| Porte | Statut | Preuves examinées | Bloqueurs |
|-------|--------|-------------------|-----------|
| G0 — Cadrage | **KO** | mission.md, analyses/contexte-metier.md | Q-010 (utilisateurs), Q-011 (valeur/objectifs), Q-013 (budget), Q-018 (classification données), Q-019 (patterns accès), Q-INF-006 (RTO/RPO) — 6 informations bloquantes ouvertes |
| G1 — Options | **OK** | 5 analyses (solution, sécurité, infra, données, contexte), 4 matrices, 25 choix structurants avec ≥2 options sur 7 axes | AR-F-001 (écart arithmétique mineur CH-001), AR-F-006 (échelles /5 vs /10 — forme) |
| G2 — Décision | **KO** | 23 ADR (adr-001 à adr-023), toutes en `decision_status: proposé` | AR-F-003 : les 5 informations bloquantes (Q-010, Q-013, Q-015, Q-018, Q-019) empêchent la validation de toute décision. Aucune ADR ne satisfait ses conditions de validation. |
| G3 — Risques | **KO** | risques/analyse-risques.md — 20 risques, matrice de criticité, plan d'actions | R-001 (Critique, ouvert) + R-002 à R-010 (Élevée, ouvert) + R-011 (Élevée, en cours) + R-012 (Élevée, ouvert) = **12 risques Élevés/Critiques non couverts** |
| G4 — Cohérence | **KO** | 3 revues indépendantes, validateur structurel, vérification des livrables | Revue sécurité NON CONFORME, revue exploitation NON CONFORME, HLD/LLD/DAT vides, 21 bloqueurs consolidés |

---

## 3. Couverture des attributs qualité

| Axe | Exigence | Solution | Preuve/test | Statut |
|-----|----------|----------|-------------|--------|
| Sécurité | RGPD + PCI-DSS v4.0 + ISO 27001:2022, chiffrement, RBAC, durcissement | Défense en profondeur 7 couches, TLS all, LUKS, RBAC, CIS L2, DDM | Modèle de menaces (8 menaces), 7 ADR sécurité, diag-004. Mais : classification absente, RSSI absent, PSSI absente, MFA absent, procédure purge RGPD absente | **KO** — SEC-F-001 à SEC-F-006 |
| Exploitation | Monitoring, sauvegarde, runbooks, support | Prometheus+Grafana+jmx_exporter, Medusa/SFTP | ADR-017, ADR-018. Mais : SLO absents, RTO/RPO absents, équipes inconnues, runbooks absents, Prometheus SPOF, test restauration absent | **KO** — OPS-F-001 à OPS-F-009 |
| Performance | Latence adaptée 1-10 To, SLO à confirmer | Dimensionnement 5-8 nœuds bare metal, NVMe, 64 Go RAM, UCS | Calculs dimensionnement (architecture-infrastructure.md). Mais : SLO non définis, benchmarks non planifiés, seuils d'alerte absents | **KO** — OPS-F-001 |
| Coût | Dimensionnement matériel à optimiser | Profil équilibré (32 cœurs, 64 Go RAM, 2x NVMe 3.84 To) × 5 nœuds | Calculs documentés. Mais : budget non communiqué (Q-013), TCO non estimé | **KO** — OPS-F-007 |
| Scalabilité | Extension sans interruption, 1-10 To | Cassandra natif (vnodes, ajout nœuds), limites 5→8 nœuds identifiées | Analyse conforme. Conditions : procédure ajout nœud et triggers capacity planning à documenter | **OK sous conditions** — OPS-F-011 |
| Résilience | HA obligatoire, tolérance perte ≥1 nœud | RF=3, NTS, multi-rack, QUORUM, Medusa | Conception théorique conforme. Mais : RTO/RPO absents, test restauration absent, PCA local absent, Prometheus SPOF | **KO** — OPS-F-002, OPS-F-003, OPS-F-009 |
| Maintenabilité | Rolling upgrade, monitoring santé, compactions | UCS (stratégie unique), repair recommandé, rolling update via YUM | Choix pertinents. Mais : aucune procédure documentée (repair, compaction, rolling upgrade, remplacement nœud, purge RGPD) | **KO** — OPS-F-005, OPS-F-008 |

---

## 4. Findings

### 4.1 Findings critiques (imposent REFUSE)

| ID | Sévérité | Porte | Source | Impact | Correction attendue | Responsable | Échéance |
|----|----------|-------|--------|--------|---------------------|-------------|----------|
| F-001 | Critique | G3 | risques/analyse-risques.md R-001 | Classification des données absente — contrôles sécurité non calibrables, non-conformité ISO 27001 A.5.12, RGPD Art. 5, PCI-DSS Req. 3 | Atelier classification données par keyspace/table avec RSSI + DPO + métier | RSSI + DPO + Métier | Avant G2 |
| F-002 | Critique | G3 | risques/analyse-risques.md R-002 | RSSI non identifié — chaîne de validation sécurité brisée, aucune acceptation de risque recevable, non-conformité PCI-DSS Req. 12.1, ISO 27001 §5.3 | Nomination du RSSI avec périmètre de responsabilité | Demandeur | Immédiat |
| F-003 | Critique | G3 | risques/analyse-risques.md R-003 | SLO de performance non définis — dimensionnement non validable, 5 vs 8 nœuds non arbitrable | Définir SLO : latence P99 lecture/écriture, débit ops/s, disponibilité % | Architecte + Métier | Avant G2 |
| F-004 | Critique | G3 | risques/analyse-risques.md R-004 | Budget non confirmé — viabilité économique non démontrable, choix matériels non finalisables | Soumettre estimation TCO et obtenir validation budgétaire | Sponsor + Finance | Avant G2 |
| F-005 | Critique | G3 | risques/analyse-risques.md R-005 | Compétences Cassandra non confirmées — exploitation dégradée, incidents non résolus, non-conformité | Identifier équipes, évaluer compétences, planifier formation 3-5 jours | Demandeur + RH | Avant G2 |
| F-006 | Critique | G3 | risques/analyse-risques.md R-006 | Topologie de racks non définie — configuration irréversible, erreur = perte de données possible | Audit infrastructure physique : baies, alimentations, switches, domaines de panne | Équipe infrastructure | Avant déploiement |
| F-007 | Critique | G3 | risques/analyse-risques.md R-007 | Droit à l'effacement RGPD non garanti — procédure de purge non définie, DPO non identifié, délai 10 jours non accepté | Définir procédure purge RGPD, identifier DPO, obtenir acceptation délai | Architecte données + DPO | Avant G2 |
| F-008 | Critique | G3 | risques/analyse-risques.md R-008 | Test de restauration non planifié — RTO inconnu, perte de données potentielle, violation PCI-DSS Req. 10.7, ISO 27001 A.8.13 | Planifier et exécuter test restauration Medusa sur env. de recette | Exploitation + Architecte | Avant MEP |
| F-009 | Critique | G3 | risques/analyse-risques.md R-009 | Résurrection de données supprimées — non-conformité RGPD si données personnelles résurrectent | Outiller repair hebdomadaire (Reaper), configurer alertes, documenter procédure remplacement nœud | Exploitation | Avant MEP |
| F-010 | Critique | G3 | risques/analyse-risques.md R-010 | Patterns d'accès applicatifs non définis — modèle de données non validable, risque de hotspots | Définir patterns avec équipes de développement | Équipes applicatives + Architecte données | Avant LLD |
| F-011 | Critique | G3 | risques/analyse-risques.md R-011 | MFA PCI-DSS Req. 8.3.1 absent — contrôles compensatoires non formalisés, migration mTLS sans engagement | Formaliser contrôles compensatoires, soumettre au QSA, contractualiser migration mTLS | Architecte sécurité + RSSI | Avant audit PCI |
| F-012 | Critique | G3 | risques/analyse-risques.md R-012 | PSSI non fournie — conformité PCI-DSS/ISO 27001 non démontrable en audit | Obtenir PSSI + matrice correspondance contrôles ↔ exigences internes | RSSI + Demandeur | Avant G2 |
| F-013 | Critique | G0 | mission.md §Besoin, revue-architecture.md AR-F-002 | Cadrage métier incomplet — utilisateurs cibles (Q-010) et valeur attendue (Q-011) INCONNUS | Identifier utilisateurs cibles, définir objectifs mesurables et valeur attendue | Demandeur | Avant G2 |
| F-014 | Critique | G4 | revue-exploitation.md OPS-F-002 | RTO et RPO non définis — stratégie sauvegarde/restauration non validable | Définir RTO et RPO cibles avec le métier | Métier + Exploitation | Avant G2 |

### 4.2 Findings majeurs

| ID | Sévérité | Porte | Source | Impact | Correction attendue | Responsable | Échéance |
|----|----------|-------|--------|--------|---------------------|-------------|----------|
| F-015 | Majeure | G4 | revue-exploitation.md OPS-F-005 | Aucun runbook produit — répertoires HLD, LLD, DAT vides — opérations Day-2 non documentées | Produire les runbooks : repair, compaction, rolling upgrade, ajout/remplacement nœud, sauvegarde/restauration, purge RGPD, PCA local | Architecte LLD | Avant MEP |
| F-016 | Majeure | G4 | revue-exploitation.md OPS-F-006 | Prometheus en SPOF — perte de visibilité totale si indisponible, violation PCI-DSS Req. 10 | Plan HA Prometheus (2e instance ou Thanos) ou acceptation formelle du risque | Architecte infra | Avant MEP |
| F-017 | Majeure | G4 | revue-exploitation.md OPS-F-007 | TCO non estimé — viabilité économique non démontrable pour le profil recommandé × 5 nœuds | Estimation TCO sur 3 ans (build + run) | Architecte + Finance | Avant G2 |
| F-018 | Majeure | G4 | revue-exploitation.md OPS-F-008 | Repair hebdomadaire non outillé ni procéduré — risque résurrection données (RGPD) | Choisir outil (Reaper recommandé), documenter procédure, configurer monitoring | Architecte solution | Avant MEP |
| F-019 | Majeure | G4 | revue-exploitation.md OPS-F-009 | PCA local absent — résilience locale non documentée au-delà de la HA nœud | Documenter PCA : redémarrage cluster après panne, vérification cohérence, ordre démarrage | Exploitation + Architecte | Avant MEP |
| F-020 | Majeure | G2 | revue-architecture.md AR-F-001 | Écart arithmétique tableau CH-001 — totaux 94/99 vs corrigés 96/100 dans le texte | Corriger le tableau initial pour aligner les totaux | Architecte solution | Avant prochaine revue |
| F-021 | Majeure | G4 | revue-securite.md SEC-F-005 | Secrets TLS en clair dans cassandra.yaml — PCI-DSS Req. 3.5 partiellement couvert | Documenter contrôles compensatoires, contractualiser migration Vault H+3-6 mois | Architecte sécurité | Avant audit PCI |

### 4.3 Findings mineurs

| ID | Sévérité | Porte | Source | Impact | Correction attendue | Responsable | Échéance |
|----|----------|-------|--------|--------|---------------------|-------------|----------|
| F-022 | Mineure | G1 | revue-architecture.md AR-F-006 | Échelles de notation hétérogènes (/5 vs /10) entre agents — incohérence de forme | Harmoniser l'échelle de notation à /5 dans toutes les analyses | Architecte solution | Prochaine itération |
| F-023 | Mineure | G4 | revue-securite.md SEC-F-007 | SELinux Permissive de J0 à J+60 — confinement OS absent 2 mois | Accélérer développement profil SELinux, documenter contrôles compensatoires | Équipe infrastructure | J+60 |
| F-024 | Mineure | G4 | revue-securite.md SEC-F-008 | Archivage centralisé logs non déployé — SIEM non confirmé | Configurer archive_command, identifier SIEM, valider chaîne collecte | Exploitation | Avant MEP |
| F-025 | Mineure | G4 | revue-securite.md SEC-F-009 | Tests d'intrusion et scans non planifiés — PCI-DSS Req. 11 | Planifier scan vulnérabilités avant MEP et pentests annuels | Architecte sécurité | Avant MEP |
| F-026 | Mineure | G4 | revue-exploitation.md OPS-F-010 | Seuils d'alerte Prometheus non définis — alertes non configurables | Définir seuils warning/critical pour chaque métrique clé | Architecte infra | Avant MEP |
| F-027 | Mineure | G4 | revue-exploitation.md OPS-F-011 | Triggers capacity planning et procédure ajout nœud non documentés | Documenter triggers (disque >60%) et procédure ajout nœud | Architecte infra | Avant MEP |
| F-028 | Mineure | G4 | revue-exploitation.md OPS-F-012 | Procédure rolling upgrade non documentée — risque erreur mise à jour | Documenter procédure pas-à-pas avec critères rollback | Architecte LLD | Avant MEP |
| F-029 | Mineure | G1 | revue-architecture.md AR-F-004, AR-F-005 | Doublons réplication (CH-003/CH-DAT-001) et compaction (CH-004/CH-DAT-003) — consolidés par ADR | Maintenir la consolidation lors des mises à jour | Architecte solution | Continue |

---

## 5. Risques majeurs

| Risque | Criticité | Statut de couverture | Preuve / acceptation | Verdict |
|--------|-----------|----------------------|----------------------|---------|
| R-001 — Classification données non définie | **Critique** | ouvert | Aucune classification produite, Q-018 sans réponse | **BLOQUANT** |
| R-002 — RSSI non identifié | Élevée | ouvert | Aucune nomination communiquée | **BLOQUANT** |
| R-003 — SLO non définis | Élevée | ouvert | Aucun SLO communiqué | **BLOQUANT** |
| R-004 — Budget non confirmé | Élevée | ouvert | Aucun budget communiqué | **BLOQUANT** |
| R-005 — Compétences insuffisantes | Élevée | ouvert | Aucune équipe identifiée | **BLOQUANT** |
| R-006 — Topologie racks non définie | Élevée | ouvert | Aucun audit physique réalisé | **BLOQUANT** |
| R-007 — Droit effacement RGPD | Élevée | ouvert | Procédure non définie, DPO non identifié | **BLOQUANT** |
| R-008 — Test restauration non planifié | Élevée | ouvert | Aucun test réalisé | **BLOQUANT** |
| R-009 — Résurrection de données | Élevée | ouvert | Repair non planifié ni outillé | **BLOQUANT** |
| R-010 — Patterns d'accès non définis | Élevée | ouvert | Applications non développées | **BLOQUANT** |
| R-011 — Absence MFA PCI-DSS | Élevée | en cours | Contrôles compensatoires proposés non formalisés, mTLS planifié H+6 sans engagement | **BLOQUANT** |
| R-012 — Conformité PCI-DSS/ISO non validable | Élevée | ouvert | PSSI non communiquée | **BLOQUANT** |

**12 risques Élevés/Critiques au statut `ouvert` ou `en cours` → REFUSE obligatoire selon le contrat de gouvernance.**

---

## 6. Informations manquantes

| ID | Information | Impact | Bloquante | Responsable | Échéance |
|----|-------------|--------|-----------|-------------|----------|
| Q-010 | Utilisateurs/équipes cibles du cluster | RBAC, formation, exploitation, cadrage | Oui | Demandeur | Avant G2 |
| Q-011 | Objectifs mesurables et valeur métier | Cadrage G0, justification investissement | Oui | Demandeur | Avant G2 |
| Q-013 | Budget d'investissement et fonctionnement | Dimensionnement matériel, TCO | Oui | Sponsor | Avant G2 |
| Q-015 | Infrastructure physique (racks, baies, switches, réseau) | Topologie irréversible, VLAN, bande passante | Oui | Équipe infra | Avant déploiement |
| Q-018 | Classification des données par keyspace/table | Calibrage DDM, audit, purge, chiffrement, RBAC | Oui | RSSI + DPO + Métier | Avant G2 |
| Q-019 | Patterns d'accès applicatifs | Modèle de données physique, indexation SAI, compaction | Oui | Équipes applicatives | Avant LLD |
| Q-INF-006 | RTO et RPO attendus | Stratégie sauvegarde/restauration, test restauration | Oui | Métier + Exploitation | Avant G2 |
| Q-SEC-001 | PSSI de l'organisation | Conformité PCI-DSS/ISO 27001 non démontrable | Oui | RSSI + Demandeur | Avant G2 |
| Q-SEC-006 | DPO désigné | Validation procédure purge RGPD | Oui | Demandeur | Avant G2 |
| Q-OPS-003 | Compétences équipes exploitation | Formation, ownership, astreinte | Oui | Demandeur | Avant G2 |
| Q-OPS-004 | PCA local existant | Résilience locale documentée | Oui | Exploitation + Métier | Avant G2 |
| Q-OPS-007 | Modèle d'astreinte (24/7, HO, HNO) | Temps de réaction incidents | Oui | Exploitation + Métier | Avant MEP |

---

## 7. Conditions de validation

Le verdict est REFUSE. Pour lever le verdict et atteindre VALIDE SOUS CONDITIONS ou VALIDE, les actions suivantes sont requises :

### Phase 1 — Pré-requis G0/G2 (avant toute validation de décision)

| # | Action | Risques/Findings adressés | Responsable | Échéance |
|---|--------|--------------------------|-------------|----------|
| 1 | **Identifier le sponsor du projet** | R-018, F-013 | Demandeur | Immédiat |
| 2 | **Nommer le RSSI** (ou responsable sécurité délégué) | R-002, F-002, SEC-F-002 | Demandeur | Immédiat |
| 3 | **Désigner le DPO** | R-007, F-007, SEC-F-004 | Demandeur | Immédiat |
| 4 | **Réaliser la classification des données** par keyspace/table | R-001, F-001, SEC-F-001 | RSSI + DPO + Métier | Avant G2 |
| 5 | **Définir les SLO de performance** (latence P99, débit, disponibilité) | R-003, F-003, OPS-F-001 | Architecte + Métier | Avant G2 |
| 6 | **Définir les RTO et RPO** cibles | F-014, OPS-F-002 | Métier + Exploitation | Avant G2 |
| 7 | **Confirmer le budget** d'investissement et fonctionnement + estimation TCO 3 ans | R-004, F-004, F-017, OPS-F-007 | Sponsor + Finance | Avant G2 |
| 8 | **Obtenir la PSSI** de l'organisation | R-012, F-012, SEC-F-006 | RSSI + Demandeur | Avant G2 |
| 9 | **Identifier les équipes d'exploitation** et évaluer les compétences | R-005, F-005, OPS-F-004 | Demandeur + RH | Avant G2 |
| 10 | **Définir les patterns d'accès applicatifs** | R-010, F-010 | Équipes applicatives | Avant LLD |

### Phase 2 — Pré-requis déploiement (avant mise en production)

| # | Action | Risques/Findings adressés | Responsable | Échéance |
|---|--------|--------------------------|-------------|----------|
| 11 | **Auditer l'infrastructure physique** (racks, domaines de panne, réseau) | R-006, F-006, R-016 | Équipe infrastructure | Avant déploiement |
| 12 | **Planifier et exécuter un test de restauration** complet | R-008, F-008, OPS-F-003 | Exploitation + Architecte | Avant MEP |
| 13 | **Outiller le repair hebdomadaire** (Reaper recommandé) et configurer les alertes | R-009, F-009, F-018, OPS-F-008 | Exploitation | Avant MEP |
| 14 | **Définir la procédure de purge RGPD** et la faire valider par le DPO | R-007, F-007 | Architecte données + DPO | Avant MEP |
| 15 | **Produire les runbooks d'exploitation** dans le LLD | F-015, OPS-F-005 | Architecte LLD | Avant MEP |
| 16 | **Formaliser les contrôles compensatoires PCI-DSS MFA** et soumettre au QSA | R-011, F-011, SEC-F-003 | Architecte sécurité + RSSI | Avant audit PCI |
| 17 | **Planifier la formation Cassandra** (3-5 jours) pour les équipes | R-005, F-005 | RH + Exploitation | Avant MEP |
| 18 | **Documenter le PCA local** | F-019, OPS-F-009 | Exploitation + Architecte | Avant MEP |
| 19 | **Définir le plan HA Prometheus** | F-016, OPS-F-006 | Architecte infra | Avant MEP |

### Phase 3 — Après les corrections

| # | Action |
|---|--------|
| 20 | Mettre à jour les livrables avec les informations obtenues |
| 21 | Soumettre les livrables corrigés à une **nouvelle revue** des portes G0, G2, G3 et G4 |
| 22 | Le reviewer (samourai-reviewer) rendra un **nouveau verdict** sur la base des corrections |

---

## 8. Revues indépendantes

| Domaine | Verdict | Bloqueurs | Confiance | Rapport |
|---------|---------|-----------|-----------|---------|
| Architecture | CONFORME SOUS CONDITIONS | AR-F-001 (écart arithmétique), AR-F-002 (cadrage incomplet), AR-F-003 (5 Q bloquantes), AR-F-006 (échelles notation), AR-F-007 (12 risques non couverts) | Moyen | `revue/revue-architecture.md` |
| Sécurité | NON CONFORME | SEC-F-001 (classification), SEC-F-002 (RSSI), SEC-F-003 (MFA), SEC-F-004 (RGPD Art. 17), SEC-F-005 (secrets clair), SEC-F-006 (PSSI) — 2 critiques + 4 majeurs | Moyen | `revue/revue-securite.md` |
| Exploitation | NON CONFORME | OPS-F-001 (SLO), OPS-F-002 (RTO/RPO), OPS-F-003 (test restauration), OPS-F-004 (équipes), OPS-F-005 (runbooks), OPS-F-006 (Prometheus SPOF), OPS-F-007 (TCO), OPS-F-008 (repair), OPS-F-009 (PCA) — 4 critiques + 5 majeurs | Moyen | `revue/revue-exploitation.md` |

**Convergence des trois revues** : les trois reviewers convergent sur le même constat — l'architecture technique est solide mais les pré-requis organisationnels et réglementaires sont absents. Aucun désaccord entre reviewers n'a été identifié. La revue architecture confirme la cohérence technique, la revue sécurité identifie les bloqueurs réglementaires, et la revue exploitation identifie les bloqueurs opérationnels. Les findings se renforcent mutuellement (ex: R-005 identifié par les trois revues).

---

## 9. Points ouverts et niveau de confiance

### Points ouverts

1. **12 risques Élevés/Critiques non couverts** (R-001 à R-012) — bloquants G3/G4
2. **12 informations bloquantes ouvertes** (Q-010, Q-011, Q-013, Q-015, Q-018, Q-019, Q-INF-006, Q-SEC-001, Q-SEC-006, Q-OPS-003, Q-OPS-004, Q-OPS-007)
3. **Livrables opérationnels absents** — HLD, LLD, DAT vides
4. **Aucune procédure d'exploitation** documentée — repair, compaction, rolling upgrade, sauvegarde/restauration, purge RGPD, PCA
5. **Conformité RGPD/PCI-DSS/ISO 27001** non démontrable — classification absente, RSSI absent, PSSI absente, DPO absent
6. **Sponsor non identifié** — arbitrages budgétaires et acceptations de risque impossibles
7. **23 ADR en `decision_status: proposé`** — aucune décision formellement validée

### Niveau de confiance global : **élevé**

**Justification :**
- **Confiance élevée sur le verdict** : le verdict REFUSE est sans ambiguïté. Les 12 risques Élevés/Critiques non couverts sont factuellement documentés dans l'analyse de risques (risques/analyse-risques.md §9) avec des identifiants, des statuts et des preuves vérifiables. Les trois revues de domaine convergent. Le contrat de gouvernance est clair et ne laisse aucune marge d'interprétation.
- **Confiance élevée sur la qualité technique** : la méthodologie (25 choix structurants, 7 axes, matrices pondérées, 23 ADR complètes, faits sourcés) est rigoureusement appliquée. Aucune contradiction technique n'a été identifiée entre les livrables.
- **Confiance élevée sur les actions correctives** : le plan d'action en 3 phases est structuré avec des responsables et des échéances. Les bloqueurs sont identifiés et adressables — ils nécessitent des informations organisationnelles, pas une refonte technique.
- **La confiance est élevée car le verdict est solide, pas parce que l'architecture est validable.** L'architecture est techniquement prête ; ce sont les pré-conditions organisationnelles qui manquent.

---

## 10. Validateur structurel

Le validateur structurel (`validate_architecture.py`) a retourné `STRUCTURE_KO` avec 3 findings :
- `cadrage-mission.md` absent (le cadrage est dans `mission.md` — écart de nommage)
- Analyses d'options non détectées (présentes dans `analyses/` sous un nommage différent)
- `risques/risques.md` absent (le fichier est `risques/analyse-risques.md` — écart de nommage)

**Avis du reviewer** : ces erreurs structurelles sont des écarts de convention de nommage entre le validateur et les livrables produits. Les fichiers existent et sont complets. Ces écarts ne constituent pas des bloqueurs architecturaux mais doivent être corrigés pour la conformité outillée. Classement : **mineurs**.

---

## 11. Synthèse finale

| Dimension | Évaluation |
|-----------|------------|
| Qualité technique de l'architecture | **Élevée** — choix solides, sourcés, méthodologie rigoureuse |
| Cohérence inter-livrables | **Élevée** — aucune contradiction technique, consolidations tracées |
| Complétude du cadrage (G0) | **Insuffisante** — 6 informations bloquantes ouvertes |
| Comparaison des options (G1) | **Conforme** — 25 choix structurants, ≥2 options, 7 axes |
| Décisions (G2) | **Suspendues** — 23 ADR en proposé, conditions non satisfaites |
| Couverture des risques (G3) | **Non conforme** — 12 risques Élevés/Critiques non couverts |
| Cohérence des revues (G4) | **Non conforme** — 2 revues NON CONFORMES, 1 CONFORME SOUS CONDITIONS |
| Exploitabilité | **Non démontrable** — HLD/LLD/DAT vides, aucun runbook |
| Conformité réglementaire | **Non démontrable** — RSSI, DPO, classification, PSSI absents |
| **Verdict** | **REFUSE** |

L'architecture est un excellent travail d'ingénierie qui ne peut pas être validé faute de pré-conditions organisationnelles. Le passage à VALIDE ou VALIDE SOUS CONDITIONS nécessite la résolution des 19 actions du plan et une nouvelle revue complète.
