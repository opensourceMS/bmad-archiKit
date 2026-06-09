---
title: "Rapport de revue de coherence — Apache Superset sur RHEL 9"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-reviewer"
created: 2026-06-02
status: final
---

# Rapport de revue de coherence

> **Mission** : Deploiement Apache Superset sur RHEL 9 — Environnement bancaire air-gapped
> **Date de revue** : 2026-06-02
> **Reviewer** : samourai-reviewer (ArchiKit)
> **Perimetre** : 15+ livrables, 12 ADR, 8 diagrammes

---

## 1. Synthese

Le corpus documentaire est **substantiel et de bonne qualite globale** : DAT, HLD, LLD, 6 analyses, 12 ADR, registre de risques, matrice de decisions, note de cadrage, plan de transformation, backlog technique. Les choix architecturaux sont coherents entre eux (bare-metal, Patroni, Redis Sentinel, LDAP direct, celery-redbeat, Nginx+Keepalived, CIS L1, LUKS2, Ansible, Prometheus/Grafana, Ansible Vault).

Cependant, **7 incoherences inter-documents** et **3 lacunes de couverture** ont ete identifiees, dont 2 sont de severite **critique** (divergence RTO et divergence nombre de noeuds Superset Web).

**Verdict global : REVISIONS REQUISES avant validation COPIL.**

---

## 2. Coherence inter-documents

### 2.1 Incoherences critiques

| # | Constat | Documents concernes | Severite |
|---|---------|---------------------|----------|
| IC-1 | **RTO divergent** : note-cadrage stipule RTO < 4h, plan-transformation stipule RTO ≤ 30 min | `note-cadrage.md` (section 2) vs `plan-transformation.md` (section 1, tableau indicateurs) | **CRITIQUE** |
| IC-2 | **Nombre de noeuds Superset Web** : plan-transformation prevoit 3 noeuds Web (VM-03/04/05) tandis que le LLD n'en deploie que 2 (sup-web-01/02). L'upstream Nginx du LLD ne reference que 2 backends (10.1.300.11, 10.1.300.12). | `plan-transformation.md` (section 3.2) vs `lld-principal.md` (sections 1.1 et 7.1) | **CRITIQUE** |

### 2.2 Incoherences majeures

| # | Constat | Documents concernes | Severite |
|---|---------|---------------------|----------|
| IC-3 | **SLA divergent** : note-cadrage stipule SLA ≥ 99,5 %, plan-transformation stipule ≥ 99,9 % | `note-cadrage.md` (section 2.3) vs `plan-transformation.md` (section 1) | MAJEURE |
| IC-4 | **Planning divergent** : note-cadrage prevoit 19 semaines (6 phases P0-P6), plan-transformation prevoit 10 semaines (6 phases S1-S10). Les phases ne sont pas alignees. | `note-cadrage.md` (section 7) vs `plan-transformation.md` (section 4-5) | MAJEURE |
| IC-5 | **Stockage LB** : l'analyse infra detaille 50 Go (OS) + 20 Go (logs) = 70 Go pour les LB, le LLD indique 70 Go, mais le plan-transformation indique 50 Go | `architecture-infra.md` (section 1.1) vs `plan-transformation.md` (section 3.2) | MINEURE |
| IC-6 | **Template CIS** : l'analyse infra mentionne un golden image "CIS Level 2", alors que l'ADR-008 retient CIS Level 1 avec application selective de controles L2 | `architecture-infra.md` (section 1.2) vs `adr-008.md` | MAJEURE |
| IC-7 | **Celery Beat vs redbeat** : l'activite 2.7 du plan-transformation mentionne "Celery Beat (scheduling)... actif/passif" sans mentionner redbeat, alors que l'ADR-006 retient celery-redbeat et le LLD l'implemente | `plan-transformation.md` (section Phase 2, activite 2.7) vs `adr-006.md` et `lld-principal.md` (section 6.2) | MINEURE |

### 2.3 Points de coherence valides

- Topologie 13 VMs coherente entre DAT, HLD, LLD, infra (hostnames, roles, zones)
- Choix Patroni + etcd coherent entre ADR-002, ADR-003, DAT, LLD
- Redis Sentinel coherent entre ADR-004, LLD, infra
- LDAP direct coherent entre ADR-005, LLD (superset_config.py), HLD
- LUKS2 coherent entre ADR-009 et LLD (section 2.4)
- Ansible coherent entre ADR-010 et plan-transformation
- Adressage IP, VLANs et matrice de flux coherents entre LLD et analyse infra
- 12 ADR de la matrice de decisions correspondent aux 12 fichiers ADR

---

## 3. Couverture

### 3.1 Couverture des exigences

| Exigence | Couverte par | Statut |
|----------|-------------|--------|
| Haute disponibilite | DAT, HLD, LLD, ADR-003/004/006/007 | OK |
| Air-gapped | LLD (section 2.5), plan-transformation (Phase 0), ADR-001 | OK |
| Authentification | ADR-005, LLD (sections 5.4, 8), HLD | OK |
| Chiffrement at-rest | ADR-009, LLD (section 2.4) | OK |
| Chiffrement in-transit | LLD (TLS PostgreSQL, Nginx TLS 1.3) | **PARTIEL** — voir alerte A-1 |
| Supervision | ADR-011, LLD (section 9) | OK |
| Sauvegarde/PRA | LLD (section 10), plan-transformation (Phase 4) | OK |
| Hardening OS | ADR-008, LLD (section 2.3) | OK |
| Gestion des secrets | ADR-012, LLD (fichier env) | OK |
| Automatisation deploiement | ADR-010, plan-transformation | OK |
| Documentation exploitation | LLD (sections 11-12), backlog (stories N2/N3) | OK |

### 3.2 Lacunes de couverture

| # | Lacune | Impact | Severite |
|---|--------|--------|----------|
| LC-1 | **Redis TLS desactive** : le LLD configure `tls-port 0` et les connexions Redis se font en clair sur le port 6379. La communication inter-noeuds Redis et App→Redis traverse le VLAN 400 sans chiffrement TLS. L'analyse securite mentionne potentiellement "localhost uniquement" mais Sentinel exige une communication inter-noeuds. | Non-conformite potentielle RGPD Art. 32 (chiffrement in-transit) | **CRITIQUE** |
| LC-2 | **Pas de DPIA livrable** : la note-cadrage et le plan-transformation mentionnent un DPIA comme livrable mais aucun document DPIA n'est present dans le corpus | Risque de non-conformite RGPD | MAJEURE |
| LC-3 | **Clevis/Tang non documente** : l'ADR-009 mentionne Clevis/Tang pour le deverrouillage automatique LUKS2 au boot, mais ni le LLD ni l'analyse infra ne documentent l'installation et la configuration de Tang | Risque operationnel : intervention manuelle au reboot | MAJEURE |

---

## 4. Conformite reglementaire

### 4.1 RGPD

| Controle | Couvert | Reference | Observation |
|----------|---------|-----------|-------------|
| Art. 25 — Privacy by design | Partiel | LLD (RBAC, RLS) | OK pour le controle d'acces, pas de pseudonymisation documentee |
| Art. 32 — Mesures techniques | Partiel | ADR-009 (LUKS2), LLD (TLS Nginx/PG) | **Redis TLS desactive** (LC-1) |
| Art. 33 — Notification de violation | Non | — | Pas de procedure de notification de violation documentee |
| Art. 35 — DPIA | Non livre | Note-cadrage le prevoit | LC-2 |
| Registre des traitements | Non | — | Non mentionne dans les livrables |

**Score RGPD : 3/5 — Revisions requises**

### 4.2 DORA (Digital Operational Resilience Act)

| Exigence | Couvert | Reference | Observation |
|----------|---------|-----------|-------------|
| Tests de resilience ICT | Oui | Plan-transformation Phase 5 (tests chaos) | OK |
| Gestion des risques ICT | Oui | analyse-risques.md | OK |
| Reporting incidents | Non | — | Pas de procedure documentee |
| Gestion des tiers ICT | Partiel | Note-cadrage (prestataire externe) | Contrat de reversibilite non mentionne |

**Score DORA : 3/5 — Ameliorations souhaitees**

### 4.3 PCI-DSS

PCI-DSS n'est pas explicitement mentionne dans le corpus. Si les donnees visualisees dans Superset incluent des donnees de cartes de paiement (PAN, CVV), une analyse de conformite PCI-DSS specifique est requise. Ce point est **non couvert**.

### 4.4 Politique de securite (PSSI)

| Controle | Couvert | Observation |
|----------|---------|-------------|
| Hardening CIS | Oui | ADR-008, LLD section 2.3 |
| SELinux enforcing | Oui | LLD section 2.3 |
| Journalisation/audit | Oui | LLD (auditd, pgAudit, Superset logs) |
| Gestion des vulnerabilites | Oui | Plan-transformation Phase 3 (OpenSCAP, Trivy) |
| Gestion des certificats | Partiel | LLD (certificats TLS), mais rotation documentee seulement comme "cron/Ansible automatise" sans detail |

---

## 5. Alertes non resolues

| # | Alerte | Source | Action requise |
|---|--------|--------|----------------|
| A-1 | **Redis TLS desactive en production** | LLD section 4.2 (`tls-port 0`, lignes commentees) | Activer TLS Redis inter-noeuds et App→Redis. Mettre a jour la matrice de flux et firewalld. |
| A-2 | **RTO non arbitre** | note-cadrage vs plan-transformation | Le COPIL doit trancher : 30 min ou 4h ? Ce choix impacte l'architecture (warm standby vs cold). |
| A-3 | **3 vs 2 noeuds Superset Web** | plan-transformation vs LLD | Aligner le nombre de noeuds. Si 3, mettre a jour le LLD (hostname sup-web-03, IP, upstream Nginx). Si 2, corriger le plan-transformation. |
| A-4 | **SLA 99,5% vs 99,9%** | note-cadrage vs plan-transformation | Impacte le budget (99,9% = 8h45 downtime/an vs 99,5% = 43h45). Arbitrage COPIL requis. |
| A-5 | **Secrets en clair dans le LLD** | LLD sections 3.3, 4.2, 5.4 | Les mots de passe (PATRONI_REST_PASSWORD, REDIS_MASTER_PASSWORD, etc.) apparaissent comme placeholders mais le document doit etre marque comme confidentiel et les valeurs reelles jamais commitees. Verifier la classification du document. |

---

## 6. Recommandations

### Priorite 1 — Bloquant (avant validation COPIL)

| # | Recommandation | Responsable | Effort |
|---|----------------|-------------|--------|
| R-1 | **Arbitrer le RTO** (IC-1) : aligner note-cadrage et plan-transformation sur une valeur unique. Recommandation : RTO ≤ 1h (compromis realiste avec Patroni + Sentinel). | Architecte + Sponsor | 1 JH |
| R-2 | **Arbitrer le nombre de noeuds Web** (IC-2) : 2 ou 3 ? Si 3, le LLD doit etre mis a jour (hostname, IP, Nginx upstream, dimensionnement total). Si 2, corriger le plan-transformation. | Architecte | 0.5 JH |
| R-3 | **Activer Redis TLS** (A-1/LC-1) : decommenter et configurer la section TLS de redis.conf, mettre a jour sentinel.conf, Celery broker_url et CACHE_CONFIG. Mettre a jour la matrice de flux. | Architecte + Securite | 2 JH |

### Priorite 2 — Important (avant phase Build)

| # | Recommandation | Responsable | Effort |
|---|----------------|-------------|--------|
| R-4 | **Arbitrer le SLA** (IC-3) : 99,5% ou 99,9%. Documenter les implications budgetaires. | Sponsor + Architecte | 0.5 JH |
| R-5 | **Aligner les plannings** (IC-4) : la note-cadrage (19 semaines) inclut POC et transfert de competences que le plan-transformation (10 semaines) ne couvre pas. Clarifier le perimetre respectif de chaque document. | Chef de projet | 1 JH |
| R-6 | **Corriger le template CIS** (IC-6) : aligner l'analyse infra (golden image CIS L2) avec la decision ADR-008 (CIS L1 + selectif L2). | Architecte + Securite | 0.5 JH |
| R-7 | **Documenter Clevis/Tang** (LC-3) : ajouter au LLD la procedure d'installation et configuration de Tang pour le deverrouillage automatique LUKS2. | Architecte Infra | 1 JH |
| R-8 | **Produire le DPIA** (LC-2) : le DPIA est un prerequis reglementaire RGPD. Planifier sa production avec le DPO. | DPO | 3 JH |

### Priorite 3 — Souhaitable

| # | Recommandation | Responsable | Effort |
|---|----------------|-------------|--------|
| R-9 | Corriger les references Celery Beat dans le plan-transformation (IC-7) pour mentionner celery-redbeat. | Tech writer | 0.5 JH |
| R-10 | Aligner le stockage LB dans le plan-transformation (50 Go → 70 Go) avec le LLD et l'analyse infra (IC-5). | Tech writer | 0.25 JH |
| R-11 | Ajouter une procedure de notification de violation de donnees (RGPD Art. 33). | DPO + RSSI | 1 JH |
| R-12 | Evaluer la necessite d'une analyse PCI-DSS si les dashboards exposent des donnees de cartes. | DPO + Conformite | 1 JH |
| R-13 | Documenter la procedure de rotation des certificats TLS avec plus de detail (frequence, automatisation, alerte d'expiration). | Securite | 1 JH |

---

## 7. Verdict

| Critere | Note | Commentaire |
|---------|------|-------------|
| Coherence inter-documents | **C** | 2 incoherences critiques (RTO, nombre de noeuds Web), 3 majeures |
| Couverture des exigences | **B** | Bonne couverture generale, 3 lacunes identifiees (Redis TLS, DPIA, Clevis/Tang) |
| Conformite reglementaire | **C+** | RGPD partiellement couvert (Redis TLS, DPIA manquant), DORA acceptable, PCI-DSS non evalue |
| Qualite des ADR | **A** | 12 ADR bien structures, decisions justifiees, consequences documentees |
| Qualite du LLD | **A-** | Tres detaille et operationnel, mais Redis TLS desactive et 2 noeuds Web vs 3 attendus |
| Completude du backlog | **B+** | 60+ stories, 10 epics — bon decoupage, stories techniques presentes |
| Qualite du plan de transformation | **B** | Bien structure mais incoherent avec la note-cadrage sur RTO/SLA/planning |

### Verdict global

> **REVISIONS REQUISES** — Le corpus ne peut pas etre valide en COPIL en l'etat.
>
> **3 actions bloquantes** (R-1, R-2, R-3) doivent etre resolues avant presentation au comite de pilotage.
> **5 actions importantes** (R-4 a R-8) doivent etre planifiees avant le demarrage de la phase Build.
>
> Une fois les corrections appliquees, le corpus sera d'un niveau de qualite **adapte a un projet bancaire** de cette envergure.

---

*Rapport produit par samourai-reviewer — ArchiKit v1.0*
*Classification : Confidentiel — Usage interne projet*
