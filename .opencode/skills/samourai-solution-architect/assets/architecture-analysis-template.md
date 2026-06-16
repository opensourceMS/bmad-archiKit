---
title: "Analyse d'architecture — {sujet}"
mission: "{mission}"
agent: "samourai-solution-architect"
created: "{date}"
updated: "{date}"
status: draft
---

# Analyse d'architecture — {sujet}

## 1. Cadrage repris de la mission

### 1.1 Besoin et résultats attendus

{Problème, utilisateurs, valeur attendue, objectifs mesurables et critères de succès.}

### 1.2 Périmètre

**Dans le périmètre :** {éléments inclus}

**Hors périmètre :** {éléments exclus}

**Interfaces et dépendances :** {systèmes, équipes et fournisseurs externes}

### 1.3 Faits, hypothèses, contraintes et informations manquantes

| ID | Type | Description | Impact architectural | Statut / action |
|----|------|-------------|----------------------|-----------------|
| F-001 | Fait | {fait sourcé} | {impact} | {source} |
| H-001 | Hypothèse | {hypothèse} | {impact si fausse} | {à confirmer/confirmée} |
| C-001 | Contrainte | {contrainte} | {impact} | {bloquante/non bloquante} |
| Q-001 | Information manquante | {question} | {impact} | {responsable et échéance} |

### 1.4 Niveau de conception

| Niveau | Couvert ici | Contenu | Hors niveau |
|--------|-------------|---------|--------------|
| HLD | {oui/non} | {vues macro attendues} | {détails réservés au LLD} |
| LLD | {oui/non} | {spécifications attendues} | {décisions non stabilisées} |

## 2. Exigences qualité et scénarios

| Axe obligatoire | Scénario / exigence | Cible mesurable | Source ou hypothèse | Méthode de vérification | Statut |
|-----------------|---------------------|-----------------|----------------------|-------------------------|--------|
| Sécurité | {exigence} | {cible} | {source/H-xxx} | {revue/test/audit} | {couvert/partiel/non couvert} |
| Exploitation | {exigence} | {cible} | {source/H-xxx} | {preuve} | {statut} |
| Performance | {exigence} | {cible} | {source/H-xxx} | {test de charge} | {statut} |
| Coût | {exigence} | {budget/TCO} | {source/H-xxx} | {estimation FinOps} | {statut} |
| Scalabilité | {exigence} | {volume/croissance} | {source/H-xxx} | {test de capacité} | {statut} |
| Résilience | {exigence} | {SLO/RTO/RPO} | {source/H-xxx} | {test de panne/PRA} | {statut} |
| Maintenabilité | {exigence} | {cible} | {source/H-xxx} | {quality gate/revue} | {statut} |

## 3. Choix structurants et options

### 3.1 Choix {CH-001} — {sujet}

#### Option A — {nom}

{Description, avantages, inconvénients, dépendances et compromis.}

#### Option B — {nom}

{Description, avantages, inconvénients, dépendances et compromis.}

#### Évaluation obligatoire

| Axe | Poids | Option A | Justification A | Option B | Justification B |
|-----|-------|----------|-----------------|----------|-----------------|
| Sécurité | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Exploitation | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Performance | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Coût | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Scalabilité | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Résilience | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| Maintenabilité | {1-5} | {1-5} | {preuve/hypothèse} | {1-5} | {preuve/hypothèse} |
| **Total pondéré** | | **{total}** | | **{total}** | |

#### Recommandation préliminaire

{Option recommandée, raisons, sensibilités de la matrice, conditions et points restant à prouver.}

## 4. Risques et conditions de décision

| ID | Risque / condition | Criticité | Couverture attendue | Propriétaire | Échéance | Bloquant ADR |
|----|---------------------|-----------|---------------------|--------------|----------|--------------|
| R-001 | {risque} | {Faible/Moyenne/Élevée/Critique} | {action/preuve} | {rôle} | {date} | {oui/non} |

## 5. Traçabilité des décisions

| Choix | Matrice attendue | ADR attendue | Statut |
|-------|------------------|--------------|--------|
| CH-001 | `matrices/matrice-{sujet}.md` | `adr/adr-{NNN}.md` | {à produire/proposé/accepté} |

## 6. Conclusion de l'analyse

- **Recommandation :** {synthèse}
- **Informations manquantes :** {Q-xxx}
- **Risques majeurs non couverts :** {R-xxx ou aucun}
- **Avis de l'agent :** {conforme/non conforme pour passage au reviewer, jamais VALIDE}
