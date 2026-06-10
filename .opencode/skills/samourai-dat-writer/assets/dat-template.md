---
title: "DAT — {sujet}"
mission: "{mission}"
agent: "samourai-dat-writer"
version: "{version}"
auteur: "{auteur}"
created: "{date}"
updated: "{date}"
status: draft
classification: "{confidentiel|interne|public}"
---

# Dossier d'Architecture Technique — {sujet}

## 1. Introduction

### 1.1 Objet du document

{Décrire l'objectif de ce DAT : pourquoi il est rédigé, quelle décision ou quel projet il soutient.}

### 1.2 Périmètre

{Définir le périmètre couvert par ce DAT : systèmes, domaines métier, composants concernés.}

### 1.3 Documents de référence

| Ref | Titre | Version | Date | Localisation |
|-----|-------|---------|------|-------------|
| {ref-1} | {titre} | {v} | {date} | {lien ou chemin} |
| {ref-2} | {titre} | {v} | {date} | {lien ou chemin} |

### 1.4 Glossaire

| Terme | Définition |
|-------|-----------|
| {terme-1} | {définition} |
| {terme-2} | {définition} |

### 1.5 Historique des versions

| Version | Date | Auteur | Modifications |
|---------|------|--------|--------------|
| {v} | {date} | {auteur} | {description des modifications} |

---

## 2. Contexte et objectifs

### 2.1 Contexte métier

{Décrire le contexte métier : quel problème ou besoin est à l'origine de ce projet. Inclure les enjeux business et les contraintes réglementaires le cas échéant.}

### 2.2 Objectifs business

{Lister les objectifs stratégiques et opérationnels visés. Chaque objectif doit être mesurable.}

### 2.3 Parties prenantes

| Partie prenante | Rôle | Responsabilité | Contact |
|----------------|------|---------------|---------|
| {nom} | {rôle} | {responsabilité} | {contact} |

### 2.4 Hypothèses, contraintes et informations manquantes

| ID | Type | Description | Impact architectural | Statut / action |
|----|------|-------------|----------------------|-----------------|
| H-001 | Hypothèse | {description} | {impact} | {à confirmer/confirmée} |
| C-001 | Contrainte | {description} | {impact} | {active/levée} |
| Q-001 | Information manquante | {question} | {impact} | {responsable/date} |

### 2.5 Périmètre de conception HLD / LLD

| Niveau | Couverture | Contenu | Exclusions |
|--------|------------|---------|------------|
| HLD | {oui/non} | {vues macro} | {détails LLD} |
| LLD | {oui/non} | {spécifications} | {hors périmètre} |
| {nom} | {rôle} | {responsabilité} | {contact} |

---

## 3. Architecture existante (si applicable)

### 3.1 Synthèse du SI actuel

{Décrire l'état actuel du système d'information : composants en place, technologies, versions. Référencer les diagrammes existants.}

### 3.2 Dette technique identifiée

{Lister les éléments de dette technique connus : obsolescence, couplage fort, absence de tests, documentation manquante.}

### 3.3 Points de friction

{Décrire les irritants opérationnels et les limites de l'architecture actuelle : goulets d'étranglement, incidents récurrents, scalabilité insuffisante.}

---

## 4. Architecture cible

### 4.0 Vue d'ensemble

{Présenter la vision globale de l'architecture cible. Référencer le diagramme C4 niveau contexte.}

### 4.0.1 Principes directeurs

{Lister les principes architecturaux retenus : découplage, idempotence, fail-fast, etc.}

### 4.0.2 Patterns appliqués

{Nommer et justifier les patterns architecturaux retenus : microservices, event-driven, CQRS, saga, BFF, etc.}

### 4.1 Architecture applicative

{Décrire les composants applicatifs, leurs responsabilités, les API exposées et consommées, les protocoles de communication (REST, gRPC, GraphQL). Référencer les diagrammes C4 niveau conteneur.}

### 4.2 Architecture d'intégration

{Décrire les flux inter-systèmes : APIs partenaires, messaging (Kafka, RabbitMQ), ETL, CDC (Change Data Capture). Préciser les formats d'échange et les contrats d'interface.}

### 4.3 Architecture technique

{Décrire l'infrastructure cible : cloud provider, réseau, stockage, orchestration (Kubernetes), CI/CD pipeline. Préciser les environnements (dev, staging, prod).}

### 4.4 Architecture de sécurité

{Décrire les mécanismes d'authentification (OAuth2, OIDC, mTLS), d'autorisation (RBAC, ABAC), de chiffrement (at-rest, in-transit), et d'audit (logs, traçabilité).}

### 4.5 Architecture données

{Décrire le modèle de données logique, les choix de persistance (SGBD, NoSQL, cache), la gouvernance des données (ownership, qualité, rétention, RGPD).}

---

## 5. Exploitation

### 5.1 Observabilité et monitoring

{Décrire la stratégie de monitoring : métriques (Prometheus), logs (ELK/Loki), traces (Jaeger/OpenTelemetry), dashboards (Grafana). Préciser les alertes critiques.}

### 5.2 SLA / SLO / SLI

| Service | SLI | SLO | SLA | Méthode de mesure |
|---------|-----|-----|-----|------------------|
| {service} | {indicateur} | {objectif} | {engagement} | {méthode} |

### 5.3 Backup et restauration

{Décrire la stratégie de sauvegarde : fréquence, rétention, procédure de restauration, RTO et RPO cibles.}

### 5.4 PCA / PRA

{Décrire le plan de continuité et de reprise d'activité : scénarios de sinistre, basculement, site de secours, tests prévus.}

### 5.5 Procédures opérationnelles

{Référencer les runbooks : démarrage, arrêt, scaling, rotation de secrets, gestion des incidents.}

### 5.6 Attributs qualité

| Axe obligatoire | Exigence / cible | Réponse d'architecture | Preuve / test | Statut |
|-----------------|------------------|-------------------------|---------------|--------|
| Sécurité | {cible} | {mesure} | {preuve} | {couvert/partiel/non couvert} |
| Exploitation | {cible} | {mesure} | {preuve} | {statut} |
| Performance | {cible} | {mesure} | {preuve} | {statut} |
| Coût | {cible build/run} | {mesure} | {estimation} | {statut} |
| Scalabilité | {cible} | {mesure} | {test capacité} | {statut} |
| Résilience | {SLO/RTO/RPO} | {mesure} | {test PRA/panne} | {statut} |
| Maintenabilité | {cible} | {mesure} | {quality gate} | {statut} |

---

## 6. Conformité réglementaire

| Réglementation | Exigence | Mesure mise en place | Statut | Responsable |
|---------------|----------|---------------------|--------|------------|
| RGPD | {exigence} | {mesure} | {conforme/en cours/non conforme} | {responsable} |
| {réglementation} | {exigence} | {mesure} | {statut} | {responsable} |

---

## 7. Risques et mitigations

_Référence complète : `{mission_dir}/risques/risques.md`_

### Top 5 des risques critiques

| ID | Risque | Criticité | Mitigation | Statut de couverture | Propriétaire | Échéance | Preuve |
|----|--------|-----------|------------|----------------------|--------------|----------|--------|
| R-001 | {risque} | {criticité} | {action} | {couvert/accepté/en cours/ouvert} | {responsable} | {date} | {preuve} |

---

## 8. Décisions d'architecture

### Index des ADR

| ADR | Titre | Statut | Date | Domaine |
|-----|-------|--------|------|---------|
| ADR-{NNN} | {titre} | {proposé/accepté/déprécié} | {date} | {domaine} |

{Références croisées : chaque ADR listée ici est détaillée dans `{mission_dir}/adr/`.}

---

## 9. Diagrammes

| Nom | Type | Description | Lien |
|-----|------|------------|------|
| {nom} | {C4 contexte/conteneur/composant/séquence/déploiement} | {description} | {lien ou chemin} |
| {nom} | {type} | {description} | {lien} |

---

## 10. Annexes

### 10.1 Estimation des coûts

{Fournir une estimation macro des coûts d'infrastructure, licences, et run. Détailler par poste si possible.}

### 10.2 Stack technique

| Couche | Technologie | Version | Justification |
|--------|------------|---------|--------------|
| {frontend/backend/data/infra} | {techno} | {version} | {pourquoi ce choix} |

### 10.3 Glossaire étendu

{Compléter le glossaire de la section 1.4 avec les termes techniques spécifiques à l'architecture cible.}

### 10.4 État de validation

- **Dernier verdict reviewer :** {VALIDE/VALIDE SOUS CONDITIONS/REFUSE/non évalué}
- **Bloqueurs :** {F-xxx/R-xxx/Q-xxx ou aucun}
- **Conditions :** {liste ou aucune}
- **Date de revue :** {date}
