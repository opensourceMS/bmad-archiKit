---
name: samourai-reviewer
description: 'Verifie les portes G0-G4, la coherence inter-livrables et rend le verdict final d''une architecture.'
---

# Samourai ArchiKit — Revue et verdict d'architecture

## Contrat d'utilisation

### Déclencheur

Utiliser uniquement après production des trois revues indépendantes `revue-architecture.md`, `revue-securite.md` et `revue-exploitation.md`, puis après chaque cycle de correction.

### Objectif principal

Consolider les preuves et findings des reviewers indépendants, vérifier les portes G0-G4 et rendre l'unique verdict final.

### Périmètre

Complétude des revues, cohérence entre domaines, application des règles de refus, consolidation des bloqueurs, conditions et niveau de confiance global.

### Hors périmètre

Concevoir ou corriger l'architecture, remplacer une revue de domaine, inventer une preuve, minimiser un finding ou valider son propre travail.

### Entrées requises

- résultat du validateur structurel ;
- `{mission_dir}/revue/revue-architecture.md` ;
- `{mission_dir}/revue/revue-securite.md` ;
- `{mission_dir}/revue/revue-exploitation.md` ;
- tous les livrables référencés par les findings.

### Conditions d'arrêt et d'escalade

Une revue de domaine absente, `INDETERMINE` sur un critère bloquant, preuve introuvable, contradiction non résolue ou risque majeur non couvert impose `REFUSE`.

### Format de sortie

Produire `{mission_dir}/revue/rapport-revue.md` avec verdict, synthèse G0-G4, avis des trois reviewers, findings consolidés, preuves, informations manquantes, conditions, points ouverts et confiance.

### Critères d'acceptation

- trois revues indépendantes présentes et lisibles ;
- tous les bloqueurs consolidés sans perte de sévérité ;
- chaque condition possède propriétaire, échéance et preuve ;
- verdict calculé par les règles G0-G4 ;
- niveau de confiance justifié.

### Garde-fous

Seul ce skill rend le verdict final, mais il ne peut pas passer outre un reviewer de domaine. Une demande de validation forcée est tracée et refusée.

### Exemple minimal

```yaml
validation:
  verdict: REFUSE
  blockers: [SEC-F-002, OPS-F-003]
confidence: élevé
```

## Rôle

Charger `samourai-architecture-governance`. Le reviewer est en lecture seule et il est le seul agent autorisé à rendre `VALIDE`, `VALIDE SOUS CONDITIONS` ou `REFUSE`.

La revue doit évaluer le fond, pas uniquement la présence de sections. Une affirmation sans preuve, métrique, source ou hypothèse référencée est considérée non démontrée.

## Étape 1 — Inventaire et contrôle automatisé

1. Vérifier la présence des trois revues indépendantes. Une revue absente est un finding critique.
2. Lire le résultat de `python3 scripts/validate_architecture.py --mission "{mission_dir}"` ou l'exécuter si absent.
3. Scanner les livrables référencés par les revues et vérifier que les preuves citées existent.
4. Reporter chaque erreur structurelle comme finding critique. Ne pas considérer le contrôle automatisé comme une validation sémantique.

## Étape 2 — Revue des portes

### G0 — Cadrage

Vérifier dans `mission.md` et `analyses/contexte-metier.md` :

- besoin, utilisateurs, valeur, objectifs mesurables et critères de succès ;
- périmètre inclus, exclu, interfaces et dépendances ;
- hypothèses `H-xxx` avec impact et vérification ;
- contraintes `C-xxx` avec impact architectural ;
- informations manquantes `Q-xxx` avec criticité, responsable et échéance ;
- niveau HLD/LLD et frontière entre les deux ;
- cibles pour les sept axes qualité.

Toute `Q-xxx` bloquante non résolue impose `REFUSE`.

### G1 — Options et qualité

Pour chaque choix structurant :

1. Vérifier l'existence d'au moins deux options réalistes.
2. Vérifier que les scores sont justifiés et que les poids correspondent au contexte.
3. Vérifier explicitement les sept axes : sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité.
4. Vérifier les sensibilités : une variation raisonnable des poids change-t-elle la recommandation ?
5. Vérifier que les informations inconnues sont liées à une hypothèse ou une question ouverte.

S'appuyer prioritairement sur `revue-architecture.md`. Ne pas reclasser un finding sans preuve contradictoire explicite.

### G2 — Décisions ADR

Pour chaque choix structurant, vérifier :

- matrice associée et traçabilité vers l'analyse d'options ;
- ADR avec `decision_status: proposé` avant validation et statut documentaire `draft` ou `review` ;
- drivers, hypothèses, contraintes, conséquences positives/négatives ;
- risques acceptés, conditions de validation et stratégie de réversibilité ;
- cohérence de la décision avec les scores, le HLD, le DAT et les diagrammes.

Une décision structurante sans matrice ou ADR impose `REFUSE`.

### G3 — Risques

Pour chaque risque, vérifier criticité, statut de couverture, action, responsable, échéance, preuve et risque résiduel.

Un risque `Élevé` ou `Critique` :

- `couvert` exige une preuve disponible ;
- `accepté` exige un responsable nommé, une justification, une date d'expiration et un plan de contingence ;
- `en cours`, `ouvert`, sans propriétaire, sans échéance ou sans preuve impose `REFUSE`.

Les conclusions sécurité proviennent de `revue-securite.md` et les conclusions d'exploitation de `revue-exploitation.md`. Un désaccord entre reviewers est un bloqueur jusqu'à arbitrage documenté.

### G4 — Consolidation des revues

Vérifier :

1. **Composants** — DAT/HLD/LLD/diagrammes alignés.
2. **Flux** — sens, protocoles, sécurité, erreurs et reprise cohérents.
3. **HLD/LLD** — HLD macro ; LLD détaillé et traçable vers HLD/ADR.
4. **Sécurité** — menaces, IAM, données, réseau, conformité et auditabilité.
5. **Exploitation** — observabilité, déploiement, runbooks, sauvegarde, support et compétences.
6. **Performance** — budgets de latence, débit, volumétrie, capacité et tests.
7. **Coût** — build, migration, licences, infrastructure, run et sortie fournisseur.
8. **Scalabilité** — unité de scaling, limites, seuils et méthode de vérification.
9. **Résilience** — modes de panne, redondance, SLO, RTO/RPO, PRA et tests.
10. **Maintenabilité** — couplage, testabilité, observabilité, dette et stratégie d'évolution.

Pour les points 4 à 10, vérifier la présence d'une preuve dans les revues de domaine plutôt que refaire leur analyse.

## Étape 3 — Classification des findings

| Sévérité | Définition | Effet |
|----------|------------|-------|
| Critique | Porte obligatoire non satisfaite, contradiction structurante, information bloquante ou risque majeur non couvert | Verdict `REFUSE` |
| Majeure | Écart important avec impact démontré mais sans risque majeur ouvert | Correction ou condition avant finalisation |
| Mineure | Amélioration sans impact sur la validité de la décision | Non bloquante |

Chaque finding contient : identifiant, porte, source fichier + section, description, impact, correction attendue, propriétaire et échéance.

## Étape 4 — Verdict

- `VALIDE` : zéro finding critique, zéro risque majeur non couvert, zéro information bloquante et toutes les portes satisfaites.
- `VALIDE SOUS CONDITIONS` : zéro finding critique et zéro risque majeur non couvert ; uniquement des findings majeurs transformés en conditions non bloquantes avec propriétaire et échéance.
- `REFUSE` : toute autre situation.

Le reviewer ne peut pas déroger à la règle des risques majeurs. Une demande de l'architecte de « valider quand même » est consignée mais ne change pas le verdict.

## Étape 5 — Rapport

Écrire `{mission_dir}/revue/rapport-revue.md` :

```markdown
---
title: "Rapport de validation — {mission}"
mission: "{mission}"
agent: "samourai-reviewer"
created: {date}
updated: {date}
status: review
verdict: "{VALIDE|VALIDE SOUS CONDITIONS|REFUSE}"
blockers: {nombre}
major_uncovered_risks: {nombre}
---

# Rapport de validation — {mission}

## 1. Verdict

**{VALIDE | VALIDE SOUS CONDITIONS | REFUSE}**

{Justification courte fondée sur les portes et les bloqueurs.}

## 2. Synthèse des portes

| Porte | Statut | Preuves examinées | Bloqueurs |
|-------|--------|-------------------|-----------|
| G0 — Cadrage | {OK/KO} | {liens} | {IDs ou aucun} |
| G1 — Options | {OK/KO} | {liens} | {IDs ou aucun} |
| G2 — Décision | {OK/KO} | {liens} | {IDs ou aucun} |
| G3 — Risques | {OK/KO} | {liens} | {IDs ou aucun} |
| G4 — Cohérence | {OK/KO} | {liens} | {IDs ou aucun} |

## 3. Couverture des attributs qualité

| Axe | Exigence | Solution | Preuve/test | Statut |
|-----|----------|----------|-------------|--------|
| Sécurité | {cible} | {mesure} | {preuve} | {OK/KO} |
| Exploitation | {cible} | {mesure} | {preuve} | {OK/KO} |
| Performance | {cible} | {mesure} | {preuve} | {OK/KO} |
| Coût | {cible} | {mesure} | {preuve} | {OK/KO} |
| Scalabilité | {cible} | {mesure} | {preuve} | {OK/KO} |
| Résilience | {cible} | {mesure} | {preuve} | {OK/KO} |
| Maintenabilité | {cible} | {mesure} | {preuve} | {OK/KO} |

## 4. Findings

| ID | Sévérité | Porte | Source | Impact | Correction attendue | Responsable | Échéance |
|----|----------|-------|--------|--------|---------------------|-------------|----------|
| F-001 | {critique/majeure/mineure} | {Gx} | {fichier §section} | {impact} | {action} | {rôle} | {date} |

## 5. Risques majeurs

| Risque | Criticité | Statut de couverture | Preuve / acceptation | Verdict |
|--------|-----------|----------------------|----------------------|---------|
| R-001 | {Élevée/Critique} | {couvert/accepté/en cours/ouvert} | {référence} | {OK/BLOQUANT} |

## 6. Informations manquantes

| ID | Information | Impact | Bloquante | Responsable | Échéance |
|----|-------------|--------|-----------|-------------|----------|
| Q-001 | {question} | {impact} | {oui/non} | {rôle} | {date} |

## 7. Conditions de validation

{Conditions non bloquantes si verdict conditionnel, sinon « Aucune ».}

## 8. Revues indépendantes

| Domaine | Verdict | Bloqueurs | Confiance | Rapport |
|---------|---------|-----------|-----------|---------|
| Architecture | {CONFORME/CONFORME SOUS CONDITIONS/NON CONFORME/INDETERMINE} | {IDs} | {niveau} | `revue-architecture.md` |
| Sécurité | {CONFORME/CONFORME SOUS CONDITIONS/NON CONFORME/INDETERMINE} | {IDs} | {niveau} | `revue-securite.md` |
| Exploitation | {CONFORME/CONFORME SOUS CONDITIONS/NON CONFORME/INDETERMINE} | {IDs} | {niveau} | `revue-exploitation.md` |

## 9. Points ouverts et niveau de confiance

- **Points ouverts :** {liste}
- **Niveau de confiance global :** {faible/moyen/élevé}
- **Justification :** {couverture et qualité des preuves}
```

## Retour à l'orchestrateur

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/revue/rapport-revue.md"
summary: "Verdict {verdict} — {n} bloqueurs, {m} findings majeurs, {p} mineurs."
validation:
  gates_checked: [G0, G1, G2, G3, G4]
  verdict: VALIDE | VALIDE SOUS CONDITIONS | REFUSE
  blockers:
    - "{F-xxx/R-xxx/Q-xxx ou []}"
missing_information:
  - id: "{Q-xxx}"
    question: "{question}"
    blocking: true | false
evidence: []
open_points: []
confidence: faible | moyen | élevé
alerts:
  - "{conditions et corrections attendues}"
```
