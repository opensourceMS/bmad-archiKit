---
name: samourai-business-context
description: 'Analyse le contexte metier de la mission : objectifs business, contraintes client, parties prenantes et recherche technique adaptee au domaine.'
---

# Samourai ArchiKit — Analyse du contexte métier

## Overview

Analyser le contexte métier de la mission pour produire une synthèse structurée : objectifs business, contraintes client, parties prenantes, et recherche technique adaptée au domaine.

## Phase 1 : Extraction du contexte

À partir du prompt de l'orchestrateur et de `{mission_dir}/mission.md` :

1. **Objectifs business** — Identifier les objectifs stratégiques et opérationnels du client
2. **Parties prenantes** — Identifier les acteurs clés (sponsors, utilisateurs, équipes techniques)
3. **Contraintes client** — Budget, délais, ressources, legacy, organisation
4. **Domaine métier** — Secteur d'activité et ses spécificités

## Phase 2 : Recherche technique contextuelle

Utiliser le **WebFetch tool** pour rechercher :

1. **Best practices** de la technologie cible (patterns d'architecture, anti-patterns)
2. **Contraintes connues** (limites, incompatibilités, dépendances)
3. **Patterns de déploiement** adaptés au contexte

### Adaptation au domaine métier

Adapter la recherche selon le domaine identifié :

| Domaine | Réglementation | Focus recherche |
|---------|---------------|-----------------|
| Banque/Finance | PCI-DSS, DORA, RGPD | Sécurité transactions, conformité, auditabilité |
| Santé | HIPAA, HDS, RGPD | Protection données santé, hébergement certifié |
| Retail/E-commerce | RGPD, PCI-DSS | Scalabilité, pics de charge, paiement sécurisé |
| Industrie | IEC 62443, RGPD | OT/IT convergence, temps réel, résilience |
| Télécom | RGPD, directive NIS2 | Haute disponibilité, latence, volumétrie |
| Secteur public | RGS, RGPD, SecNumCloud | Souveraineté, hébergement qualifié, accessibilité |

## Phase 3 : Production du livrable

Écrire le fichier `{mission_dir}/analyses/contexte-metier.md` :

```markdown
---
title: "Analyse du contexte métier"
mission: "{mission_name}"
agent: "samourai-business-context"
created: {date}
updated: {date}
status: draft
---

# Analyse du contexte métier

## 1. Objectifs business

{Objectifs stratégiques et opérationnels identifiés}

## 2. Parties prenantes

| Rôle | Responsabilité | Impact |
|------|---------------|--------|
| {rôle} | {responsabilité} | {impact sur l'architecture} |

## 3. Contraintes client

- **Budget :** {si connu}
- **Délais :** {si connu}
- **Ressources :** {compétences disponibles}
- **Legacy :** {systèmes existants à prendre en compte}
- **Organisation :** {structure équipes, gouvernance}

## 4. Contexte réglementaire

{Réglementations applicables selon le domaine}

## 5. Recherche technique

### 5.1 Best practices — {technologie cible}

{Résultats de la recherche}

### 5.2 Contraintes et incompatibilités

{Limites identifiées}

### 5.3 Patterns de déploiement recommandés

{Patterns adaptés au contexte}

## 6. Synthèse et alertes

{Points d'attention pour les agents suivants}
```

## Phase 4 : Retour à l'orchestrateur

Retourner le protocole standardisé :

```yaml
status: succès | partiel | échec
deliverable: "{mission_dir}/analyses/contexte-metier.md"
summary: "{résumé en 2-3 phrases de l'analyse}"
alerts:
  - "{incohérences, hypothèses, questions pour l'architecte}"
```

- `partiel` si des informations clés manquent (domaine non identifié, technologie inconnue)
- `échec` si le contexte est insuffisant pour produire une analyse exploitable
