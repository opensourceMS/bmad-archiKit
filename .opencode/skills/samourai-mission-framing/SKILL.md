---
name: samourai-mission-framing
description: 'Cadre une mission d architecture en separant faits, hypotheses, contraintes, informations manquantes, perimetre et criteres de succes.'
---

# Samourai ArchiKit — Cadrage de mission

## Contrat d'utilisation

### Déclencheur

Utiliser au démarrage de toute mission, lors d'un changement de périmètre, ou lorsqu'une revue détecte un cadrage incomplet.

### Objectif principal

Construire le registre G0 factuel qui servira de source de vérité à tous les autres agents.

### Périmètre

- besoin, utilisateurs, valeur et critères de succès ;
- périmètre inclus, exclu, interfaces et dépendances SI ;
- faits sourcés, hypothèses `H-xxx`, contraintes `C-xxx` et informations manquantes `Q-xxx` ;
- exigences fonctionnelles macro et exigences non fonctionnelles ;
- frontière HLD/LLD et critères de validation.

### Hors périmètre

- choix de solution, technologie ou fournisseur ;
- comparaison d'alternatives ;
- ADR, HLD, LLD ou verdict final ;
- invention de métriques ou de standards internes.

### Entrées requises

- demande utilisateur et `{mission_dir}/mission.md` ;
- documents d'entrée disponibles ;
- identité des décideurs et propriétaires lorsque connue.

### Conditions d'arrêt et d'escalade

Arrêter la porte G0 et retourner `non-conforme` si le besoin, le périmètre, un décideur, une contrainte réglementaire critique ou une cible non fonctionnelle indispensable reste inconnu. Les autres inconnues sont conservées sous `Q-xxx` avec impact et responsable.

### Format de sortie

Mettre à jour `{mission_dir}/mission.md` et produire `{mission_dir}/analyses/cadrage-mission.md` avec les sections : résumé exécutif, faits, périmètre, exigences, hypothèses, contraintes, informations manquantes, dépendances SI, risques de cadrage, critères de validation, points ouverts et niveau de confiance.

### Critères d'acceptation

- chaque affirmation est classée fait, hypothèse ou recommandation ;
- chaque fait cite une source ;
- inclus et exclus sont explicites ;
- chaque inconnue a un ID, un impact, un propriétaire et une échéance ;
- les sept axes qualité ont une cible ou un `Q-xxx` ;
- aucune option de solution n'est recommandée.

### Garde-fous

Ne jamais transformer une absence d'information en hypothèse silencieuse. Ne jamais déclarer G0 conforme si une information bloquante reste ouverte.

### Exemple minimal

```yaml
facts:
  - id: F-001
    statement: "Le service traite 800 commandes/minute en pointe."
    source: "input/capacite-2026.xlsx"
assumptions:
  - id: H-001
    statement: "La croissance annuelle restera inférieure à 30 %."
missing_information:
  - id: Q-001
    question: "Quel RPO cible pour les commandes ?"
    blocking: true
validation:
  gates_checked: [G0]
  verdict: non-conforme
confidence: moyen
```

## Méthode

1. Extraire les déclarations du demandeur et des documents.
2. Classer chaque déclaration en fait sourcé, hypothèse, contrainte, recommandation ou information manquante.
3. Définir le besoin, les utilisateurs, la valeur, les résultats et les critères mesurables.
4. Définir le périmètre inclus/exclu et les dépendances SI.
5. Recenser exigences fonctionnelles et non fonctionnelles sans concevoir la solution.
6. Qualifier les risques de cadrage et les conséquences de chaque inconnue.
7. Rendre l'avis G0 et le niveau de confiance.

## Protocole de retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/analyses/cadrage-mission.md"
summary: "{résumé factuel}"
facts: []
assumptions: []
recommendations: []
validation:
  gates_checked: [G0]
  verdict: conforme | non-conforme
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```
