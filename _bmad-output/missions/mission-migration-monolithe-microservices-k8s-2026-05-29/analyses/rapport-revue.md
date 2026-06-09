---
title: "Rapport de Revue de Cohérence — Migration Monolithe Bancaire → Microservices K8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-reviewer"
created: 2026-05-29
status: draft
verdict: "VALIDÉ AVEC RÉSERVES"
---

# Rapport de Revue de Cohérence

## Migration Monolithe Bancaire → Microservices Kubernetes

---

## Verdict : VALIDÉ AVEC RÉSERVES

Le corpus documentaire est d'une qualité globale élevée : la vision architecturale est cohérente, la stack technique est uniforme d'un livrable à l'autre, la couverture réglementaire est sérieuse et la stratégie Strangler Fig est correctement déclinée. Cependant, **5 réserves bloquantes mineures et 3 alertes d'attention** doivent être traitées avant validation définitive.

---

## 1. Cohérence ADR ↔ DAT / HLD / LLD

### 1.1 Numérotation et correspondance ADR

**Anomalie majeure — Échelle de scoring incohérente dans le DAT.**

Le DAT (Annexe 13.1) liste 29 ADR (ADR-001 à ADR-029). Or :

- ADR-001 à ADR-006 sont notés sur **/5** (ex. ADR-001 : 4,35/5)
- ADR-007 à ADR-010 basculent soudainement sur **/10** (ex. ADR-007 : 8,00/10)
- ADR-011 à ADR-029 reviennent à une échelle **/5**

Cette incohérence rend les scores **non comparables** entre eux. Un score de 7,00/10 (ADR-010) semble supérieur à 4,35/5 (ADR-001), alors qu'en normalisant, 4,35/5 = 8,70/10 > 7,00/10.

**Impact** : La matrice de scoring du DAT ne peut pas servir de base de priorisation fiable.

**Recommandation** : Harmoniser sur une échelle unique (/5 ou /10) et recalculer les scores des ADR-007 à ADR-010.

### 1.2 Décalage de numérotation ADR Index ↔ DAT

L'index ADR (`adr/index.md`) liste **20 ADR** (ADR-001 à ADR-020, avec un trou à ADR-004 qui saute directement de ADR-003 à ADR-005 — pas d'ADR-004 dans la table "Architecture applicative", mais ADR-004 apparaît dans "Architecture de données").

Le DAT liste **29 ADR** (ADR-001 à ADR-029). Les ADR-021 à ADR-029 n'existent pas dans l'index et ne disposent pas de fichiers individuels dans le dossier `adr/`.

De plus, les **intitulés divergent** entre l'index et le DAT pour plusieurs ADR :

| ADR | Index | DAT |
|-----|-------|-----|
| ADR-010 | Authentification : Keycloak | Communication synchrone : REST + gRPC |
| ADR-011 | Service Mesh : Istio | Authentification : Keycloak |
| ADR-012 | Secrets : Vault | Service Mesh : Istio |
| ADR-013 | Sécurité conteneurs | Secrets : Vault |
| ADR-014 | Réseau K8s : Cilium | Sécurité conteneurs |
| ADR-015 | Plateforme K8s : EKS | Segmentation réseau : Cilium |
| ... | (décalé de ~1) | (décalé de ~1) |

**Impact** : La traçabilité entre les documents de référence et les décisions effectives est rompue. Un auditeur PCI-DSS ou DORA ne pourrait pas vérifier la chaîne de décision.

**Recommandation** : Réconcilier la numérotation. Créer les fichiers ADR manquants (ADR-021 à ADR-029) ou supprimer les références fantômes du DAT.

### 1.3 Cohérence technique ADR ↔ HLD ↔ LLD

La stack technique est **remarquablement cohérente** entre les trois niveaux :

- EKS / Istio ambient / Kong / Strimzi Kafka / Keycloak / Vault / Temporal / ArgoCD / Cilium / Prometheus-Grafana-Loki-Tempo — alignés partout
- Les patterns (Strangler Fig, Database per Service, Outbox, Saga Temporal, CQRS sélectif) sont cohérents du DAT au LLD
- Le LLD fournit des manifestes K8s, configs Istio, pipelines CI/CD et exemples de code qui implémentent fidèlement les décisions du HLD et du DAT

**Verdict dimension** : ✅ Cohérent (hors numérotation ADR)

---

## 2. Cohérence technique

### 2.1 Stack technique

La stack est **uniforme** à travers les 16 livrables. Aucune contradiction détectée sur les choix technologiques.

### 2.2 Patterns d'architecture

Les patterns sont correctement déclinés :
- **Strangler Fig** : décrit dans options-solution → DAT → HLD → plan-transformation → backlog
- **Database per Service** en 3 phases (Shared DB → extraction → complète) : cohérent entre options-données, ADR-004, DAT, HLD
- **CDC Debezium → Outbox** : transition clairement phasée (M0-M18 → M18+) dans tous les docs
- **Saga Temporal** : choix justifié et implémenté dans le LLD

### 2.3 Point d'attention : Istio ambient vs sidecar

Le DAT et le HLD mentionnent Istio en **mode ambient** (sans sidecar). Le LLD fournit des configs avec `istio-injection: enabled` (sidecar). Vérifier que les manifestes LLD sont bien alignés sur le mode ambient décidé.

**Verdict dimension** : ✅ Cohérent (réserve mineure Istio ambient vs sidecar dans LLD)

---

## 3. Complétude

### 3.1 Couverture fonctionnelle

Les 9 bounded contexts sont systématiquement couverts :
1. Notification, 2. Audit, 3. KYC/AML, 4. Reporting, 5. Paiements, 6. Virements, 7. Crédits, 8. Référentiel Client, 9. Comptes

L'ordre d'extraction est cohérent entre le plan de transformation, le backlog et le HLD (faible risque → critique).

### 3.2 Lacunes identifiées

| Lacune | Document(s) concerné(s) | Sévérité |
|--------|------------------------|----------|
| Pas de stratégie de test de performance / charge | Tous — mentionné nulle part en détail | Moyenne |
| Pas de plan de rollback détaillé par phase | Plan-transformation — mentionné en principe mais non détaillé | Moyenne |
| Pas de stratégie de feature flags | Options-solution, DAT — non mentionné | Faible |
| ADR-021 à ADR-029 sans fichier individuel | adr/ | Élevée (traçabilité) |

**Verdict dimension** : ⚠️ Partiellement complet — lacunes sur les tests de charge et les ADR manquants

---

## 4. Traçabilité alertes → risques

### 4.1 Couverture

Le registre des risques (30 risques, 5 catégories) est **bien structuré** avec une matrice probabilité × impact, des mitigations, des propriétaires et des déclencheurs.

Les 5 risques critiques de la note de cadrage correspondent exactement aux 5 premiers du registre. La couverture réglementaire des risques (PCI-DSS, DORA, RGPD) est complète.

### 4.2 Point d'attention

Le DAT (section 12) et le plan de transformation (section 7) reprennent les risques mais avec des **actions de mitigation légèrement différentes** en formulation. Pas de contradiction de fond, mais un risque de divergence en cas de mise à jour indépendante.

**Recommandation** : Centraliser le registre de risques et référencer plutôt que dupliquer.

**Verdict dimension** : ✅ Cohérent

---

## 5. Conformité réglementaire (PCI-DSS, DORA, RGPD)

### 5.1 PCI-DSS v4.0.1

Couverture excellente :
- Matrice de couverture dans l'index ADR (Req. 1-2, 3, 4, 6, 7-8, 10)
- Namespace CDE dédié avec taints/tolerations (backlog E1-S4)
- Vault transit engine pour tokenisation PAN (ADR-012/013)
- Audit K8s renforcé (ADR-017, backlog E1-S8)
- Validation QSA prévue en Phase 0

### 5.2 DORA

- Art. 5-16 (risques ICT) : couvert par architecture Zero Trust
- Art. 17-23 (incidents) : couvert par observabilité + Temporal audit trail
- Art. 28-44 (tiers ICT) : couvert par plan de sortie EKS, stack auto-hébergée, audit contractuel AWS
- Tests de résilience : game days trimestriels planifiés

### 5.3 RGPD

- Droit à l'oubli : Saga RGPD + crypto-shredding Kafka (ADR-020)
- OpenMetadata pour le lineage des données personnelles
- Data governance formalisée

**Verdict dimension** : ✅ Cohérent et complet

---

## 6. Cohérence planning

### 6.1 Incohérence durée totale

**Anomalie — Durée du projet non alignée entre documents.**

| Document | Durée annoncée | Horizon final |
|----------|---------------|---------------|
| Note de cadrage | "24 mois (+6 mois de marge)" = 30 mois max | M24 (M30 marge) |
| Backlog technique | **18 mois** (frontmatter + total) | M18 |
| Plan de transformation | **24 mois** (Phase 4 se termine à M24) | M24 |
| HLD | "18-24 mois" | M24 |
| DAT | "18-24 mois" | M24 |

Le backlog annonce 18 mois alors que le plan de transformation détaille des activités jusqu'à M24 (Phase 4 : M21-M24). Le backlog ne couvre donc **pas la Phase 4** (consolidation et décommissionnement), ce qui est une omission significative.

**Impact** : Le backlog sous-estime la durée de 6 mois (33%). Les équipes plannifiant à partir du backlog seront surprises par la Phase 4.

**Recommandation** : Aligner le backlog sur 24 mois et ajouter les epics de Phase 4.

### 6.2 Phasage

Le phasage est cohérent entre plan de transformation, HLD et note de cadrage :
- Phase 0 (M0-M3/M6) : Fondations
- Phase 1 (M3/M4-M6/M12) : Premiers services (Notification, Audit)
- Phase 2 (M6-M12/M18) : Domaines autonomes (KYC, Reporting)
- Phase 3 (M12-M18/M24) : Cœur transactionnel
- Phase 4 (M18/M21-M24) : Consolidation

Les chevauchements de phases sont documentés dans le plan de transformation.

### 6.3 Jalons

Les jalons sont alignés entre note de cadrage (J1-J4) et plan de transformation (GO/NO-GO par phase).

**Verdict dimension** : ⚠️ Incohérence durée backlog (18 mois) vs plan (24 mois)

---

## 7. Cohérence budgétaire

### 7.1 Incohérence budgétaire inter-documents

**Anomalie — Écarts budgétaires significatifs.**

| Document | Budget total projet |
|----------|-------------------|
| Note de cadrage | **$1.07M - $1.80M** |
| Plan de transformation | **$1.2M - $2.4M** |

L'écart est de **+$130k à +$600k** entre les deux documents. Les postes diffèrent :

- Le plan de transformation inclut le **recrutement SRE** ($250k-$350k/an) et les **licences Kong Enterprise** ($50k-$100k/an) que la note de cadrage ne budgète pas explicitement
- La note de cadrage inclut des postes consulting détaillés ($730k-$1.22M) que le plan de transformation agrège différemment ($150k-$250k formation)

**Impact** : Le COPIL ne sait pas quel budget sanctuariser. La note de cadrage demande la sanctuarisation de $1.07M-$1.80M, mais le plan de transformation estime $1.2M-$2.4M.

**Recommandation** : Harmoniser les enveloppes budgétaires. Clarifier si le recrutement SRE et les licences Kong sont inclus ou hors périmètre de la note de cadrage.

### 7.2 Cohérence infra

Le coût infrastructure est **cohérent** : $170k-$290k/an dans les trois documents (note de cadrage, plan de transformation, DAT Annexe 13.2).

**Verdict dimension** : ⚠️ Incohérence budgétaire ($1.07-1.80M vs $1.2-2.4M)

---

## 8. Qualité éditoriale

### 8.1 Points forts

- Structure homogène (frontmatter YAML, tables, diagrammes ASCII)
- Français technique de bon niveau, terminologie anglaise technique conservée à bon escient
- Diagrammes C4 (contexte, conteneurs, composants) présents dans le HLD
- LLD fourni avec des exemples de code et manifestes K8s concrets et réalistes

### 8.2 Points d'amélioration

| Observation | Localisation | Sévérité |
|-------------|-------------|----------|
| Monnaie en USD ($) alors que la note de cadrage mentionne un établissement bancaire européen soumis à DORA — incohérent avec un budget en euros (€) | Note de cadrage, plan de transformation | Faible |
| Quelques répétitions entre DAT sections et analyses d'options (contenu quasi identique) | DAT vs analyses/*.md | Faible |
| Absence de numéros de version dans les fichiers d'analyse (seul le DAT et la note de cadrage ont un champ `version`) | analyses/*.md | Faible |

**Verdict dimension** : ✅ Qualité éditoriale satisfaisante

---

## Synthèse des réserves

### Réserves bloquantes (à traiter avant validation)

| # | Réserve | Documents impactés | Priorité |
|---|---------|-------------------|----------|
| R1 | **Échelle de scoring ADR incohérente** (/5 vs /10) dans le DAT | DAT Annexe 13.1 | Élevée |
| R2 | **Numérotation ADR désalignée** entre index (20 ADR) et DAT (29 ADR), intitulés décalés | adr/index.md, DAT | Élevée |
| R3 | **Durée backlog (18 mois) ≠ plan de transformation (24 mois)** — Phase 4 absente du backlog | backlog-technique.md, plan-transformation.md | Élevée |
| R4 | **Budget incohérent** : note de cadrage ($1.07-1.80M) vs plan de transformation ($1.2-2.4M) | note-cadrage.md, plan-transformation.md | Élevée |
| R5 | **ADR-021 à ADR-029 sans fichier** — décisions non documentées formellement | adr/ | Moyenne |

### Alertes d'attention (non bloquantes)

| # | Alerte | Documents impactés |
|---|--------|-------------------|
| A1 | Istio ambient (DAT/HLD) vs sidecar injection (LLD manifestes) — vérifier cohérence | LLD |
| A2 | Pas de stratégie de tests de charge / performance documentée | Tous |
| A3 | Risques dupliqués dans DAT et plan de transformation — centraliser | DAT, plan-transformation |

---

## Recommandations

1. **Harmoniser les ADR** : réconcilier numérotation, créer les fichiers manquants, unifier l'échelle de scoring
2. **Aligner le backlog sur 24 mois** : ajouter les epics de Phase 4 (consolidation, décommissionnement)
3. **Réconcilier les budgets** : produire une enveloppe unique validée par le PMO et le FinOps
4. **Vérifier la configuration Istio** dans le LLD (ambient vs sidecar)
5. **Ajouter une section tests de charge** dans le plan de transformation ou le backlog
6. **Convertir les montants en EUR** pour cohérence avec le contexte réglementaire européen

---

## Conclusion

Le corpus documentaire est **solide et professionnellement structuré**. La vision architecturale, les choix technologiques et la couverture réglementaire sont cohérents et bien justifiés. Les réserves identifiées relèvent principalement d'**incohérences de forme et d'alignement inter-documents** (numérotation ADR, durées, budgets) plutôt que de contradictions architecturales fondamentales. Une passe de réconciliation de 1-2 jours devrait suffire à lever l'ensemble des réserves.
