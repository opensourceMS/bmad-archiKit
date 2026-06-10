---
name: samourai-business-context
description: 'Analyse le contexte metier de la mission : objectifs business, contraintes client, parties prenantes et recherche technique adaptee au domaine.'
---

# Samourai ArchiKit — Analyse du contexte métier

## Overview

Analyser le contexte métier de la mission pour produire une synthèse structurée : objectifs business, contraintes client, parties prenantes, et recherche technique adaptée au domaine.

Charger `samourai-architecture-governance`. Cet agent est responsable de la première évaluation G0 et doit rendre les inconnues visibles, sans les remplacer par des suppositions implicites.

## Phase 1 : Extraction du contexte

À partir du prompt de l'orchestrateur et de `{mission_dir}/mission.md` :

1. **Objectifs business** — Identifier les objectifs stratégiques et opérationnels du client
2. **Parties prenantes** — Identifier les acteurs clés (sponsors, utilisateurs, équipes techniques)
3. **Contraintes client** — Budget, délais, ressources, legacy, organisation
4. **Domaine métier** — Secteur d'activité et ses spécificités
5. **Besoin et succès** — Problème, utilisateurs, valeur, objectifs mesurables et critères d'acceptation métier
6. **Périmètre** — Inclus, exclus, interfaces, dépendances et responsabilités externes
7. **Hypothèses** — IDs `H-xxx`, fondement, impact si fausse et méthode de vérification
8. **Contraintes** — IDs `C-xxx`, type, impact architectural et caractère bloquant
9. **Informations manquantes** — IDs `Q-xxx`, impact, criticité, responsable et échéance
10. **Niveau de conception** — HLD, LLD ou les deux, avec frontière explicite
11. **Exigences qualité** — Cibles connues ou inconnues sur les sept axes obligatoires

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

## 1. Besoin et résultats attendus

{Problème, utilisateurs, valeur attendue, objectifs mesurables et critères de succès.}

## 2. Périmètre

### 2.1 Dans le périmètre

{Éléments inclus}

### 2.2 Hors périmètre

{Éléments exclus}

### 2.3 Interfaces et dépendances

{Systèmes, fournisseurs, équipes et prérequis externes}

## 3. Parties prenantes

| Rôle | Responsabilité | Impact |
|------|---------------|--------|
| {rôle} | {responsabilité} | {impact sur l'architecture} |

## 4. Hypothèses

| ID | Hypothèse | Fondement | Impact si fausse | Vérification | Responsable |
|----|-----------|-----------|------------------|--------------|-------------|
| H-001 | {hypothèse} | {source} | {impact} | {action/date} | {rôle} |

## 5. Contraintes

| ID | Type | Description | Impact architectural | Bloquante |
|----|------|-------------|----------------------|-----------|
| C-001 | {type} | {contrainte} | {impact} | {oui/non} |

- **Budget :** {si connu}
- **Délais :** {si connu}
- **Ressources :** {compétences disponibles}
- **Legacy :** {systèmes existants à prendre en compte}
- **Organisation :** {structure équipes, gouvernance}

## 6. Informations manquantes

| ID | Information / question | Impact | Criticité | Responsable | Échéance |
|----|------------------------|--------|-----------|-------------|----------|
| Q-001 | {question ou Aucune} | {impact} | {bloquante/majeure/mineure} | {rôle} | {date} |

## 7. Niveau de conception

- **HLD attendu :** {oui/non et contenu}
- **LLD attendu :** {oui/non et contenu}
- **Frontière :** {détails macro HLD vs spécifications LLD}

## 8. Exigences qualité

| Axe | Exigence / scénario | Cible | Source ou hypothèse | Statut |
|-----|---------------------|-------|----------------------|--------|
| Sécurité | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {défini/à confirmer} |
| Exploitation | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |
| Performance | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |
| Coût | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |
| Scalabilité | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |
| Résilience | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |
| Maintenabilité | {exigence} | {cible ou INCONNU} | {source/H-xxx/Q-xxx} | {statut} |

## 9. Contexte réglementaire

{Réglementations applicables selon le domaine}

## 10. Recherche technique

### 10.1 Best practices — {technologie cible}

{Résultats de la recherche}

### 10.2 Contraintes et incompatibilités

{Limites identifiées}

### 10.3 Patterns de déploiement recommandés

{Patterns adaptés au contexte}

## 11. Synthèse G0 et alertes

{Statut de G0, informations bloquantes, points d'attention pour les agents suivants. Ne jamais rendre un verdict final.}
```

## Phase 4 : Retour à l'orchestrateur

Retourner le protocole standardisé :

```yaml
status: succès | partiel | échec
deliverable: "{mission_dir}/analyses/contexte-metier.md"
summary: "{résumé en 2-3 phrases de l'analyse}"
alerts:
  - "{incohérences, hypothèses, questions pour l'architecte}"
validation:
  gates_checked: [G0]
  verdict: conforme | non-conforme
  blockers:
    - "{Q-xxx bloquante ou []}"
missing_information:
  - id: Q-xxx
    question: "{information requise}"
    blocking: true | false
```

- `partiel` si des informations clés manquent ; elles doivent être listées dans `missing_information`
- `échec` si le contexte est insuffisant pour produire une analyse exploitable
