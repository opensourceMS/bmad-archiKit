---
title: "HLD — {sujet}"
mission: "{mission}"
agent: "samourai-hld-writer"
version: "{version}"
auteur: "{auteur}"
date: "{date}"
status: draft
classification: "{confidentiel|interne|public}"
---

# High-Level Design — {sujet}

## 1. Vue d'ensemble

### 1.1 Vision

{Décrire la vision architecturale en 2-3 phrases : quel système est construit, pour qui, et quelle valeur il apporte.}

### 1.2 Périmètre

{Définir clairement ce qui est couvert et ce qui est hors périmètre de ce HLD.}

### 1.3 Principes directeurs

1. {Principe 1 — ex : découplage fort entre domaines}
2. {Principe 2 — ex : API-first design}
3. {Principe 3 — ex : infrastructure as code}
4. {Principe 4 — ex : observabilité native}
5. {Principe 5 — ex : sécurité by design}

---

## 2. Architecture logique

### 2.1 Composants principaux

{Décrire chaque composant majeur du système : nom, responsabilité, technologie pressentie. Référencer le diagramme C4 contexte/conteneur.}

### 2.2 Interactions

{Décrire les interactions entre composants : protocoles (REST, gRPC, événements), sens des dépendances, synchrone vs asynchrone.}

### 2.3 Bounded contexts (si DDD)

{Si le Domain-Driven Design est appliqué : lister les bounded contexts, leur responsabilité, et les relations entre eux (shared kernel, anti-corruption layer, etc.).}

---

## 3. Architecture physique

### 3.1 Topologie

{Décrire la topologie réseau et infrastructure : cloud, on-premise, hybride. Zones réseau, VPC, sous-réseaux.}

### 3.2 Environnements

{Lister les environnements prévus : développement, intégration, recette, pré-production, production.}

### 3.3 Dimensionnement

| Composant | CPU | Mémoire | Stockage | Instances | Justification |
|-----------|-----|---------|----------|-----------|--------------|
| {composant} | {vCPU} | {Go} | {Go} | {min-max} | {base de calcul} |

---

## 4. Flux de données

### 4.1 Flux synchrones

{Décrire les flux requête-réponse : APIs REST/gRPC, appels inter-services, avec latence attendue.}

### 4.2 Flux asynchrones

{Décrire les flux événementiels : topics Kafka/queues, producteurs, consommateurs, garanties de livraison (at-least-once, exactly-once).}

### 4.3 Flux batch

{Décrire les traitements batch : ETL, exports, réconciliations, fréquence et fenêtre d'exécution.}

---

## 5. Sécurité

### 5.1 Principes de sécurité

{Décrire les principes appliqués : zero trust, moindre privilège, défense en profondeur, chiffrement systématique.}

### 5.2 Conformité haut niveau

{Identifier les réglementations applicables (RGPD, PCI-DSS, SOC2, etc.) et les mesures architecturales correspondantes.}

---

## 6. Stratégie de déploiement

### 6.1 Environnements et promotion

{Décrire le pipeline de promotion du code : dev → staging → prod. Critères de passage entre chaque étape.}

### 6.2 CI/CD

{Décrire le pipeline CI/CD : outils, étapes (build, test, scan, deploy), stratégie de déploiement (blue-green, canary, rolling).}

### 6.3 Rollback

{Décrire la stratégie de rollback : automatique ou manuel, critères de déclenchement, procédure.}

---

## 7. Exigences non fonctionnelles

| Exigence | Métrique | Cible | Méthode de mesure |
|----------|---------|-------|------------------|
| Disponibilité | {uptime %} | {99.9%} | {monitoring synthétique} |
| Performance | {latence p99} | {< 200ms} | {APM} |
| Scalabilité | {requêtes/s} | {cible} | {load testing} |
| {exigence} | {métrique} | {cible} | {mesure} |

---

## 8. Dépendances et prérequis

| Dépendance | Type | Criticité | Statut | Responsable |
|-----------|------|----------|--------|------------|
| {dépendance} | {technique/organisationnelle/contractuelle} | {bloquant/important/mineur} | {résolu/en cours/à traiter} | {responsable} |

---

## 9. Références

| Type | Référence | Localisation |
|------|----------|-------------|
| ADR | ADR-{NNN} — {titre} | {lien} |
| Diagramme | {nom du diagramme} | {lien} |
| Document | {titre du document} | {lien} |
