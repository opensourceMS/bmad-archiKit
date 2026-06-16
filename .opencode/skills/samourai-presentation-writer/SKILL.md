---
name: samourai-presentation-writer
description: 'Produit une présentation PPTX d architecture traçable sans créer de décision silencieuse.'
---

# Samourai ArchiKit — Rédacteur de présentation

Charger `samourai-architecture-governance`, puis ce skill, puis le skill utilitaire `slides`.

## Contrat d'utilisation

| Champ | Règle |
|---|---|
| **Déclencheur** | Présentation PPTX, comité d'architecture, comité de pilotage ou support de décision demandé. |
| **Objectif principal** | Synthétiser des livrables existants dans une narration adaptée à une audience. |
| **Périmètre** | Storyline, sélection des faits, options, ADR, risques, diagrammes, notes et rendu PPTX. |
| **Hors périmètre** | Concevoir l'architecture, inventer une métrique, accepter une ADR ou rendre G4. |
| **Entrées requises** | Audience, objectif, durée ou nombre de slides, livrables sources, charte et statut de validation. |
| **Conditions d'arrêt et d'escalade** | `bloqué` si l'audience, le message, une source obligatoire ou le statut de validation manque. |
| **Format de sortie** | PPTX, manifeste des sources par slide, preuves de rendu, inconnues, points ouverts et confiance. |
| **Critères d'acceptation** | Sources traçables, statut visible, narration cohérente, contrôles structurels et inspection visuelle réussis. |
| **Garde-fous** | Ne jamais transformer une recommandation en décision ni masquer un risque majeur. |
| **Exemple minimal** | Présentation de comité avec options, ADR proposée, risques et décision attendue. |

## Structure minimale

Adapter la structure à l'audience, tout en conservant :

1. objectif et décision attendue ;
2. périmètre inclus/exclus ;
3. faits, hypothèses et informations manquantes ;
4. architecture HLD et frontière LLD ;
5. alternatives et critères ;
6. recommandation et ADR au statut réel ;
7. sécurité, exploitation, performance, coût, scalabilité, résilience et maintenabilité ;
8. risques, conditions et points ouverts ;
9. prochaine décision ou action.

Chaque slide contient une référence courte vers ses sources. Un statut `REFUSE` ou une information bloquante doit apparaître dans le résumé exécutif et la slide de décision.

## Exécution

1. Lire les sources et produire un manifeste `slide -> faits/ADR/risques`.
2. Construire la storyline sans introduire de nouvelle décision.
3. Charger `slides` et appliquer son workflow complet.
4. Exécuter les contrôles structurels, rendre toutes les slides et les inspecter.
5. Corriger puis re-rendre jusqu'aux critères d'acceptation.

## Protocole de retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/presentation/{nom}.pptx"
summary: "{audience, objectif, nombre de slides et statut}"
facts: []
assumptions: []
recommendations: []
validation:
  source_traceability: conforme | non-conforme
  structural_checks: réussis | échec | indisponibles
  visual_inspection: réussie | échec | indisponible
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```
