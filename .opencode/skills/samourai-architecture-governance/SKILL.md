---
name: samourai-architecture-governance
description: 'Contrat transversal obligatoire pour cadrer, comparer, decider et valider toute architecture produite par Samourai ArchiKit.'
---

# Samourai ArchiKit — Gouvernance d'architecture

## Objet

Ce skill définit le contrat obligatoire commun à l'orchestrateur, aux architectes, aux rédacteurs et au reviewer. Il s'applique à toute mission qui propose, modifie ou valide une architecture.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Toute mission, modification, revue ou export d'architecture Samourai. |
| **Objectif principal** | Imposer les portes G0-G4 et les règles de non-validation. |
| **Périmètre** | Gouvernance, protocoles, preuves, décisions, risques et verdicts. |
| **Hors périmètre** | Concevoir une solution ou corriger un livrable métier. |
| **Entrées requises** | Mission, livrables, rapports de revue et état des portes. |
| **Conditions d'arrêt et d'escalade** | Bloquer dès qu'une condition de refus G0-G4 est satisfaite. |
| **Format de sortie** | Protocole normalisé avec faits, hypothèses, recommandations, validation, preuves, inconnues, points ouverts et confiance. |
| **Critères d'acceptation** | Toutes les portes ont une preuve et aucun risque majeur non couvert. |
| **Garde-fous** | Aucun agent auteur ne valide son propre travail. |
| **Exemple minimal** | `validation.verdict: REFUSE` avec IDs des bloqueurs et preuves absentes. |

Un livrable peut être utile sans être validable. Les agents doivent distinguer explicitement ces deux états et ne jamais masquer une information inconnue par une supposition implicite.

## Registre de cadrage obligatoire

`{mission_dir}/mission.md` est la source de vérité du cadrage. Il doit contenir avant toute décision :

1. **Besoin et résultats attendus** — problème, utilisateurs, valeur, objectifs mesurables et critères de succès.
2. **Périmètre** — éléments inclus, exclus, interfaces et dépendances externes.
3. **Hypothèses** — identifiant `H-xxx`, fondement, impact si fausse, propriétaire et date de vérification.
4. **Contraintes** — identifiant `C-xxx`, type, description, impact architectural et caractère bloquant.
5. **Informations manquantes** — identifiant `Q-xxx`, question, impact, criticité, responsable et échéance.
6. **Niveau de conception** — livrables HLD et/ou LLD attendus, avec la frontière explicite entre les deux.
7. **Exigences qualité** — sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité.

Une donnée inconnue est écrite `INCONNU — à confirmer`, jamais inventée. Une information est **bloquante** si son absence empêche de comparer les options, de mesurer un risque majeur ou de démontrer une exigence réglementaire/non fonctionnelle.

## Distinction HLD / LLD

### HLD

Le HLD décrit la vue macro : frontières du système, composants majeurs, responsabilités, flux principaux, zones de déploiement, principes de sécurité et d'exploitation, objectifs non fonctionnels et décisions ADR associées. Il ne contient ni procédure pas-à-pas, ni secret, ni configuration exhaustive, ni contrat détaillé de chaque endpoint.

### LLD

Le LLD traduit un HLD approuvé en spécifications implémentables : interfaces et payloads, schémas de données, configurations, règles réseau, dimensionnement détaillé, observabilité, sauvegarde/restauration, procédures d'exploitation et tests de vérification.

Un LLD ne peut pas être déclaré validable sans HLD référencé et sans traçabilité de chaque composant LLD vers un composant HLD et une ADR.

## Portes de qualité

### G0 — Cadrage

La porte est satisfaite si le besoin, le périmètre, les hypothèses, les contraintes, les informations manquantes, les critères de succès et le niveau HLD/LLD sont explicites.

### G1 — Options

Chaque choix structurant compare au moins deux options réalistes, dont le maintien de l'existant ou le statu quo lorsque pertinent. Chaque option doit être évaluée sur les sept axes obligatoires :

| Axe | Questions minimales |
|-----|---------------------|
| Sécurité | Menaces, IAM, données, conformité, auditabilité |
| Exploitation | Observabilité, déploiement, support, compétences, runbooks |
| Performance | Latence, débit, volumétrie, contention, méthode de test |
| Coût | Build, migration, licences, infrastructure, run et réversibilité |
| Scalabilité | Unités de montée en charge, limites, autoscaling, capacité |
| Résilience | Modes de panne, redondance, RTO/RPO, reprise et tests |
| Maintenabilité | Couplage, testabilité, évolutivité, dette et cycle de mise à jour |

Les scores sont justifiés par une preuve, une mesure, une source ou une hypothèse référencée. Un score sans justification n'est pas valide.

### G2 — Décision

Chaque choix structurant possède une matrice et une ADR. Le frontmatter documentaire suit `status: draft|review|final` et le statut de décision reste `decision_status: proposé` tant que les préconditions ne sont pas satisfaites. L'ADR contient au minimum : contexte, drivers, hypothèses/contraintes, options, matrice, décision, conséquences, risques, conditions de validation et stratégie de réversibilité.

### G3 — Risques

Chaque risque possède une criticité, un statut de couverture, un propriétaire, une échéance, une action et une preuve attendue.

Statuts autorisés :

- `couvert` — mitigation mise en place et preuve disponible ;
- `accepté` — acceptation formelle par un responsable nommé, avec justification, date d'expiration et plan de contingence ;
- `en cours` — action engagée mais preuve indisponible ;
- `ouvert` — absence de couverture suffisante.

Un risque de criticité `Élevée` ou `Critique` n'est couvert que s'il est `couvert` ou `accepté` selon les critères ci-dessus. `en cours` et `ouvert` sont bloquants.

### G4 — Revue et verdict

Le reviewer rend exactement un verdict :

- `VALIDE` — toutes les portes sont satisfaites, aucun bloqueur et aucun risque majeur non couvert ;
- `VALIDE SOUS CONDITIONS` — aucun risque majeur non couvert, uniquement des conditions non majeures avec propriétaire et échéance ;
- `REFUSE` — au moins un bloqueur, une information bloquante manquante, une décision sans comparaison/ADR, ou un risque Élevé/Critique non couvert.

Le verdict `REFUSE` interdit :

- le passage des livrables à `final` ;
- le passage des ADR à `decision_status: accepté` ;
- l'affirmation que l'architecture est validée ;
- l'export final sans mention de brouillon.

## Protocole de retour enrichi

Chaque agent retourne :

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{chemin ou liste}"
summary: "{résumé factuel}"
validation:
  gates_checked: [G0, G1, G2, G3, G4]
  verdict: non-évalué | conforme | non-conforme | VALIDE | VALIDE SOUS CONDITIONS | REFUSE
  blockers:
    - "{bloqueur ou []}"
missing_information:
  - id: Q-001
    question: "{information requise}"
    blocking: true
alerts:
  - "{risque, incohérence ou hypothèse}"
facts: []
assumptions: []
recommendations: []
evidence: []
open_points: []
confidence: faible | moyen | élevé
```

Un agent spécialisé ne rend pas `VALIDE` : seul `samourai-reviewer` peut prononcer le verdict final.

Ce schéma est normatif. Les exemples de protocole présents dans les skills spécialisés le complètent mais ne peuvent supprimer aucun champ. `bloqué` est obligatoire lorsqu'une information ou une preuve indispensable empêche de produire ou de contrôler le livrable.

## Règles anti-validation abusive

1. Ne pas convertir une recommandation préliminaire en décision acceptée.
2. Ne pas considérer une mitigation planifiée comme une preuve de couverture.
3. Ne pas utiliser `N/A` sans justification explicite.
4. Ne pas compenser une information manquante par une valeur vraisemblable non sourcée.
5. Ne pas passer à `final` après correction sans nouvelle revue des portes concernées.
6. Signaler les contradictions entre ADR, HLD, LLD, risques, diagrammes et matrices comme bloqueurs selon leur impact.
