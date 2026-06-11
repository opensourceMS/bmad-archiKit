# Exécution, revue et cycle de vie

## Lancement d'un agent

Chaque prompt contient : contrat de gouvernance, contexte de mission, IDs `F/H/C/Q/R/ADR`, inputs, décision déjà prise, output attendu, mode et portes à contrôler.

```markdown
## Contrat obligatoire
Charge `samourai-architecture-governance`, puis ton skill. Ne valide pas ton propre travail.

## Contexte mission
- Sujet : {sujet}
- Périmètre : {inclus/exclus}
- Contraintes : {C-xxx}
- Informations manquantes : {Q-xxx}

## Inputs
- Mission : {mission_dir}/mission.md
- Index : {mission_dir}/input/index.md
- Livrables dépendants : {chemins}

## Output attendu
- Livrable : {type et chemin}
- Portes : {Gx}
- Protocole normalisé obligatoire
```

Pour `samourai-diagram-writer`, transmettre `output_format: mermaid | drawio-mcp | drawio-xml | dual`.

## Validation des retours

Rejeter un retour sans faits, hypothèses, preuves, informations manquantes, points ouverts, confiance ou validation. Vérifier que :

- un producteur ne rend pas `VALIDE` ;
- un statut `succès` n'est pas associé à un bloqueur ;
- une conformité cite une preuve ;
- `N/A` possède une justification ;
- les IDs référencés existent.

Traitement :

- `échec` : journaliser, marquer l'agent en échec, poursuivre seulement les travaux indépendants ;
- `bloqué` : enregistrer les inconnues et interdire les portes dépendantes ;
- `partiel` : conserver les limites visibles et ne pas convertir en succès ;
- `succès` : accepter uniquement si les critères et preuves sont cohérents.

## Ordre d'exécution

1. `samourai-business-context` avec mission-framing.
2. `samourai-existing-system` si documents ou SI existant.
3. Architectes solution et sécurité, plus intégration/cloud/data selon cadrage, en parallèle.
4. Contrôle G1 : deux options et sept axes.
5. `samourai-risk-analyst`.
6. `samourai-decision-writer`.
7. `samourai-diagram-writer`.
8. Writers demandés, dont `samourai-presentation-writer` pour PPTX et `samourai-spreadsheet-writer` pour XLSX ; LLD seulement après HLD traçable.
9. Validation structurelle.
10. Trois reviewers de domaine en parallèle.
11. Reviewer consolidateur en dernier.

## Revues indépendantes

Les rapports obligatoires sont :

- `revue/revue-architecture.md` ;
- `revue/revue-securite.md` ;
- `revue/revue-exploitation.md`.

Une revue absente, un verdict de domaine `INDETERMINE` sur un point bloquant, un finding critique/majeur non traité ou une preuve introuvable interdit le verdict positif.

## Boucle corrective

1. Classer les findings critique, majeur, mineur.
2. Identifier l'agent auteur et les artefacts dépendants.
3. Relancer l'auteur avec les IDs des findings, sans lui demander de valider.
4. Remettre les artefacts modifiés à `draft`.
5. Relancer la validation structurelle et les reviewers de domaine impactés.
6. Relancer le consolidateur.

Limiter à deux boucles automatiques. Au-delà, retourner `bloqué` avec findings restants et action humaine attendue.

## Cycle de vie

- `draft` : production ou modification en cours ;
- `review` : revues exécutées, corrections majeures fermées ;
- `final` : verdict G4 autorisé et approbation de l'architecte.

Toute modification d'un document `review` ou `final` le repasse à `draft` et invalide les revues dépendantes. Une ADR reste `proposé` tant que G4 et l'approbation ne permettent pas `accepté`.
