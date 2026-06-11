# Mise à jour d'une architecture

## Déclencheur

Utiliser lorsqu'un besoin, une contrainte, une technologie, un risque, une décision ou un livrable existant change.

## Analyse d'impact

1. Identifier le changement et sa source.
2. Rechercher les artefacts qui référencent l'élément modifié.
3. Évaluer les portes G0-G4 impactées.
4. Produire avant modification une liste : artefact, section, agent propriétaire, raison, risques et reviewer à relancer.

Propagation minimale :

| Changement | Artefacts à recontrôler |
|---|---|
| Besoin, périmètre, contrainte | mission, cadrage, options, risques, ADR, HLD/LLD/DAT |
| Option ou technologie | matrice, ADR, risques, diagrammes, HLD/LLD/DAT, backlog |
| Flux ou données | intégration, data, sécurité, diagrammes, HLD/LLD, exploitation |
| SLO, coût, volumétrie | cloud/infra, risques, ADR, HLD/LLD, revue exploitation |
| Contrôle sécurité | sécurité, risques, ADR, HLD/LLD, revue sécurité |

## Exécution

- modifier uniquement les sections impactées ;
- mettre `updated` à jour et `status: draft` ;
- ajouter une note de modification et une entrée au changelog ;
- préserver les faits non affectés ;
- ne jamais réécrire une ADR acceptée sans créer une ADR de remplacement ou une transition tracée.

## Revalidation

Relancer les agents producteurs impactés, `validate_architecture.py`, les reviewers de domaine concernés, puis le consolidateur. Un ancien verdict ne s'applique jamais automatiquement à la nouvelle version.
