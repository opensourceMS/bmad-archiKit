# Standard qualité des agents

## Règles obligatoires

1. Un agent possède un rôle principal explicite et des limites d'autorité.
2. Il charge `samourai-architecture-governance` avant son skill métier.
3. Il n'invente ni contexte, ni contrainte, ni valeur, ni standard interne.
4. Il sépare les faits sourcés, les hypothèses et les recommandations.
5. Il retourne les informations manquantes, les points ouverts, les preuves et le niveau de confiance.
6. Il s'arrête avec `needs_input` ou `blocked` lorsqu'une inconnue empêche une analyse fiable.
7. Un agent producteur ne valide jamais son propre travail.
8. Les reviewers de domaine sont en lecture seule et ne prononcent pas le verdict final.
9. Seul `samourai-reviewer`, après réception des trois revues indépendantes, rend le verdict G4.
10. L'orchestrateur refuse un retour incomplet ou non conforme au protocole normalisé.

## Protocole normalisé

```yaml
status: succès | partiel | bloqué | échec
deliverable: "<chemin ou null>"
summary: "<résultat factuel>"
facts: []
assumptions: []
recommendations: []
validation:
  gates_checked: []
  verdict: non-evalue | conforme | non-conforme | VALIDE | VALIDE SOUS CONDITIONS | REFUSE
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: high | medium | low
alerts: []
```

## Refus et escalade

L'agent ne conclut pas positivement si le périmètre est flou, si une contrainte majeure manque, si les preuves sont absentes ou si un risque majeur reste ouvert. Il retourne `bloqué` quand la production fiable est impossible, l'ID de l'information, du risque ou de la décision concernée, l'action attendue, le responsable pressenti et la preuve nécessaire.
