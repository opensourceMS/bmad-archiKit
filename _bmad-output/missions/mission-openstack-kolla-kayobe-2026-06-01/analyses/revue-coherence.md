# Revue de Cohérence — Mission OpenStack Kolla-Ansible / Kayobe

> **Date** : 2026-06-01
> **Périmètre** : ensemble des livrables de la mission
> **Méthode** : relecture croisée systématique de tous les documents produits

---

## 1. Synthèse exécutive

La revue croisée de l'ensemble des livrables révèle **une architecture globalement cohérente et bien structurée**, mais identifie **12 incohérences significatives** dont 4 critiques nécessitant une correction avant validation des documents en statut "draft". Les incohérences portent principalement sur les spécifications réseau (sous-réseaux, VIP), les dimensionnements CPU, les durées de phases et les budgets OPEX.

| Sévérité | Nombre | Action requise |
|----------|--------|----------------|
| 🔴 Critique | 4 | Correction immédiate avant validation |
| 🟠 Majeure | 5 | Correction avant passage en production |
| 🟡 Mineure | 3 | Correction recommandée |

---

## 2. Incohérences critiques

### IC-01 — Conflit sous-réseau VLAN 120 (API externe)

| Document | Sous-réseau | VIP |
|----------|------------|-----|
| HLD §4.2 | 172.16.0.0/24 | 172.16.0.10 |
| DAT §6.1 | 172.16.0.0/24 | 172.16.0.10 |
| LLD §3.1 | 172.16.120.0/24 | 172.16.120.100 |
| DAT globals.yml | — | `kolla_external_vip_address: "172.16.120.100"` |

**Impact** : Le LLD et la configuration Kolla contredisent le HLD/DAT narratif. Un déploiement basé sur le LLD produira une infrastructure incohérente avec le HLD.

**Recommandation** : Trancher sur 172.16.120.0/24 (convention VLAN=sous-réseau, plus lisible) et aligner HLD, DAT narratif, LLD et globals.yml.

---

### IC-02 — Conflit dimensionnement CPU des nœuds compute

| Document | Spécification |
|----------|--------------|
| HLD §5.1 | 64 cores |
| LLD §2.2 | 2× Intel Xeon 56C/112T (= 112 cores / 224 threads) |
| DAT §5.3 | 128C / 256T |

**Impact** : Ratio de surallocation CPU (1:4 dans le HLD) faux si la base CPU est différente. Capacité VM calculée incorrectement.

**Recommandation** : Aligner sur la spécification LLD (2× Xeon Sapphire Rapids 56C) → 112 cores / 224 threads, et recalculer le ratio de surallocation.

---

### IC-03 — Conflit durée projet et certification HDS

| Document | Durée totale | Certification HDS |
|----------|-------------|-------------------|
| Note de cadrage §2 (objectif O2) | — | M+12 |
| DAT §12 | 14 mois | M+14 |
| Plan de transformation | 14 mois (P0-P7) | M+14 |

**Impact** : La note de cadrage (document validé) promet la certification HDS à M+12, alors que le planning détaillé (draft) montre M+14. Écart de 2 mois non justifié.

**Recommandation** : Soit réviser la note de cadrage pour M+14, soit comprimer les phases P5-P7 pour tenir M+12. Documenter la décision dans un ADR ou un avenant à la note de cadrage.

---

### IC-04 — Conflit budget OPEX dans la note de cadrage

| Section | OPEX annuel |
|---------|-------------|
| Note de cadrage §6.3 | 30 000 – 60 000 €/an |
| Note de cadrage §9.2 | 40 000 – 85 000 €/an |

**Impact** : Incohérence interne dans un document validé. Le COPIL peut s'appuyer sur des chiffres contradictoires.

**Recommandation** : Harmoniser sur la fourchette §9.2 (40K-85K€) qui inclut probablement le support et la maintenance, et clarifier la décomposition.

---

## 3. Incohérences majeures

### IC-05 — Pool de backups Ceph : EC vs réplication

| Document | Politique |
|----------|----------|
| HLD §5.3 | Erasure Coding 4+2 |
| LLD §4.2 | Réplication size=3 |

**Impact** : EC 4+2 consomme ~1.5× l'espace brut, réplication ×3 consomme 3× → différence majeure de capacité utile et performance.

**Recommandation** : Trancher selon le profil de charge (EC pour backups volumineux séquentiels, réplication pour accès aléatoires). Documenter dans l'ADR-002.

---

### IC-06 — Ceph RGW désactivé malgré le périmètre

Le périmètre note de cadrage inclut explicitement Swift/RGW comme service Object Storage. Or le LLD (globals.yml) configure `enable_ceph_rgw: "no"`.

**Recommandation** : Soit activer RGW dans le LLD et ajouter la configuration associée, soit retirer le service du périmètre dans la note de cadrage avec justification.

---

### IC-07 — Nombre de nœuds réseau/monitoring

| Document | Nœuds réseau |
|----------|-------------|
| Tous (HLD, LLD, DAT, note de cadrage) | 2 |
| Plan de transformation P3.1 | 3 (réseau/monitoring) |

**Recommandation** : Corriger P3.1 → 2 nœuds réseau, ou clarifier si le 3e est un nœud monitoring dédié (auquel cas le total passe à 22 nœuds).

---

### IC-08 — Durées de phases divergentes

| Phase | Note de cadrage | Plan de transformation |
|-------|----------------|----------------------|
| P1 (Fondations) | 6 semaines | 4 semaines |
| P3 (Réseau & stockage) | 6 semaines | 8 semaines |

**Impact** : Le plan de transformation (plus détaillé) semble plus réaliste, mais contredit le document validé.

**Recommandation** : Mettre à jour la note de cadrage pour refléter les durées du plan détaillé.

---

### IC-09 — Références ADR incomplètes

| Document | ADR référencés | ADR manquants |
|----------|---------------|---------------|
| LLD | 6/8 | adr-003 (Rocky Linux 9), adr-007 (PRA pilot-light) |
| Backlog | 5/8 | adr-003, adr-005 (observabilité), adr-007 |

**Recommandation** : Ajouter les références croisées manquantes. L'ADR-007 (PRA) devrait au minimum être référencé dans le LLD (configuration multi-site) et le backlog (stories PRA).

---

## 4. Incohérences mineures

### IC-10 — Terminologie réseau interne

- HLD/DAT utilisent "réseau de management" et "réseau d'administration" de façon interchangeable
- LLD utilise exclusivement "management network"

**Recommandation** : Normaliser sur "réseau de management" (fr) ou "management network" (en) dans le glossaire et appliquer partout.

### IC-11 — Format des identifiants VLAN

- HLD : VLAN 100, VLAN 110, VLAN 120…
- LLD : vlan100, vlan110, vlan120…
- DAT : VLAN-100, VLAN-110…

**Recommandation** : Adopter la convention "VLAN xxx" et l'appliquer uniformément.

### IC-12 — Références croisées entre diagrammes et documents

Certains diagrammes dans `diagrammes/` ne sont pas référencés depuis les documents narratifs (HLD, DAT). Inversement, certains documents font référence à des figures par numéro sans lien vers le fichier Mermaid source.

**Recommandation** : Ajouter des liens relatifs `![caption](../diagrammes/fichier.mmd)` dans chaque document.

---

## 5. Vérifications de complétude

### 5.1 Couverture des 8 ADR

| ADR | Sujet | HLD | LLD | DAT | Backlog | Risques |
|-----|-------|-----|-----|-----|---------|---------|
| 001 — OVN | Réseau SDN | ✅ | ✅ | ✅ | ✅ | ✅ |
| 002 — Ceph all-flash | Stockage | ✅ | ✅ | ✅ | ✅ | ✅ |
| 003 — Rocky Linux 9 | OS | ✅ | ❌ | ✅ | ❌ | ✅ |
| 004 — Barbican+Vault | Secrets | ✅ | ✅ | ✅ | ✅ | ✅ |
| 005 — Prometheus+OpenSearch | Observabilité | ✅ | ✅ | ✅ | ❌ | ✅ |
| 006 — Leaf-spine | Réseau physique | ✅ | ✅ | ✅ | ✅ | ✅ |
| 007 — PRA pilot-light | Continuité | ✅ | ❌ | ✅ | ❌ | ✅ |
| 008 — Multi-env | Déploiement | ✅ | ✅ | ✅ | ✅ | ✅ |

### 5.2 Couverture HDS / RGPD

| Exigence | Couvert dans | Statut |
|----------|-------------|--------|
| Hébergeur de données de santé (HDS) | securite.md §3, note-cadrage §2 | ✅ Couvert |
| Certification HDS hébergeur | plan-transformation P6-P7 | ✅ Planifié |
| RGPD — registre traitements | donnees.md §2 | ✅ Couvert |
| RGPD — PIA | securite.md §4 | ✅ Mentionné |
| RGPD — DPO | securite.md | ✅ Référencé |
| Chiffrement au repos | securite.md, LLD (LUKS+dm-crypt) | ✅ Couvert |
| Chiffrement en transit | securite.md (TLS 1.3), LLD | ✅ Couvert |
| Traçabilité / audit | securite.md, LLD (audit middleware) | ✅ Couvert |

### 5.3 Couverture risques ↔ plan de mitigation

Les 47 risques identifiés dans `analyse-risques.md` disposent chacun d'une action de mitigation. Les risques critiques (R01-R05) sont associés à des phases spécifiques du plan de transformation. Aucun risque orphelin identifié.

### 5.4 Couverture backlog ↔ plan de transformation

Le backlog couvre les 8 phases du plan de transformation. Chaque phase dispose d'au moins un epic avec des stories associées. Pas de phase sans couverture backlog.

### 5.5 Absence de TODO / placeholders

Aucun marqueur `TODO`, `TBD`, `FIXME` ou `XXX` détecté dans les livrables.

---

## 6. Cohérences validées

Les éléments suivants sont **cohérents** à travers l'ensemble des livrables :

- ✅ **21 nœuds** : 1 seed + 3 controllers + 10 compute + 5 OSD Ceph + 2 réseau — confirmé dans note-cadrage, HLD, LLD, DAT, backlog
- ✅ **Budget CAPEX** : 725K€ – 1,15M€ — cohérent entre note-cadrage §6 et DAT §11
- ✅ **RPO/RTO** : RPO 1h / RTO 4h — cohérent entre note-cadrage, HLD, analyse-risques, securite.md
- ✅ **Stack technique** : Kolla-Ansible + Kayobe, OpenStack 2025.1, Ceph Squid — cohérent partout
- ✅ **7 VLANs** : management(100), provision(110), API-ext(120), API-int(130), tunnel(140), storage(150), storage-mgmt(160) — cohérent HLD/LLD/DAT (sous réserve IC-01 pour les sous-réseaux)
- ✅ **Modèle leaf-spine** : 2 spines + 4 leafs — cohérent HLD/LLD/DAT/ADR-006
- ✅ **Environnements** : dev → staging → production — cohérent plan/backlog/ADR-008

---

## 7. Recommandations prioritaires

| # | Action | Documents impactés | Priorité |
|---|--------|--------------------|----------|
| 1 | Aligner sous-réseau VLAN 120 sur 172.16.120.0/24 | HLD, DAT | Critique |
| 2 | Aligner CPU compute sur 2×56C (112 cores) | HLD, DAT | Critique |
| 3 | Résoudre écart M+12 vs M+14 pour HDS | Note de cadrage ou plan | Critique |
| 4 | Harmoniser OPEX 40K-85K€/an | Note de cadrage | Critique |
| 5 | Trancher EC vs réplication pour pool backups | HLD ou LLD + ADR-002 | Majeure |
| 6 | Activer RGW ou retirer du périmètre | LLD ou note de cadrage | Majeure |
| 7 | Corriger P3.1 (2 nœuds réseau, pas 3) | Plan de transformation | Majeure |
| 8 | Aligner durées P1/P3 | Note de cadrage | Majeure |
| 9 | Compléter références ADR dans LLD et backlog | LLD, backlog | Majeure |
| 10 | Normaliser terminologie et format VLAN | Tous | Mineure |

---

## 8. Conclusion

L'ensemble des livrables forme un corpus **dense et structuré** qui couvre l'intégralité du périmètre de la mission. Les incohérences identifiées sont typiques d'un travail de conception en parallèle sur plusieurs niveaux d'abstraction (HLD→LLD→configuration) et sont toutes résolvables sans remise en cause architecturale.

**Verdict : les documents sont aptes à passer en revue formelle** après correction des 4 incohérences critiques.

---

```yaml
status: terminé
deliverable: analyses/revue-coherence.md
summary: >
  Revue de cohérence croisée de 14 livrables. 12 incohérences identifiées
  (4 critiques, 5 majeures, 3 mineures). Principales alertes : conflit
  sous-réseau VLAN 120, dimensionnement CPU compute, écart M+12/M+14 HDS,
  OPEX contradictoire. Documents aptes à revue formelle après correction
  des 4 points critiques.
alerts:
  - "IC-01 CRITIQUE : sous-réseau VLAN 120 — HLD/DAT vs LLD/globals.yml"
  - "IC-02 CRITIQUE : CPU compute — 64C vs 112C vs 128C selon le document"
  - "IC-03 CRITIQUE : certification HDS — M+12 (note de cadrage) vs M+14 (plan)"
  - "IC-04 CRITIQUE : OPEX — 30-60K€ vs 40-85K€ dans la même note de cadrage"
```
