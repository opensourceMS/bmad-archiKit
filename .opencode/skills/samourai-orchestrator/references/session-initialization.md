# Session, initialisation et cadrage

## Reprise de session

Au début, rechercher `{mission_dir}/checkpoint.yaml`. S'il existe, lire et présenter : phase terminée, mode, agents complétés, agents en attente, portes, bloqueurs et date de dernière activité. Proposer de reprendre ou recommencer. Ne supprimer le checkpoint et ne réinitialiser le workspace qu'après demande explicite.

Schéma minimal :

```yaml
phase_completed: 2
mode: guidé
diagram_format: mermaid
agents_activated: []
agents_completed: []
agents_pending: []
agents_failed: []
quality_gates:
  G0: pending
  G1: pending
  G2: pending
  G3: pending
  G4: pending
review_verdict: pending
blockers: []
last_updated: "{date}T{heure}"
```

Mettre le checkpoint à jour à la fin de chaque phase et après tout échec bloquant.

## Création d'une mission

1. Extraire un nom court ; demander uniquement s'il est absent.
2. Créer `missions/mission-{nom}-{YYYY-MM-DD}/`.
3. Créer : `dat`, `hld`, `lld`, `adr`, `note-cadrage`, `risques`, `matrices`, `analyses`, `diagrammes`, `backlog`, `plan-transformation`, `presentation`, `tableurs`, `revue`, `input/extracts`.
4. Créer `mission.md`, `changelog.md` et `checkpoint.yaml`.

Frontmatter minimal de `mission.md` :

```yaml
---
title: "Mission — {nom}"
mission: "mission-{nom}-{date}"
agent: "samourai-orchestrator"
created: {date}
updated: {date}
status: draft
agents_actifs: []
mode: guidé
---
```

Le corps contient obligatoirement : besoin et résultats, périmètre inclus/exclus, interfaces et dépendances, hypothèses `H-xxx`, contraintes `C-xxx`, informations manquantes `Q-xxx`, niveau HLD/LLD, exigences fonctionnelles, sept axes qualité, agents et livrables attendus.

Une valeur inconnue est écrite `INCONNU — à confirmer`. Ne jamais créer une cible, un budget, une volumétrie, un SLO ou une contrainte plausible.

## Clarification et activation

Utiliser obligatoirement le tool `question` pour toute clarification adressée à l'utilisateur. Ne jamais poser ces questions en texte libre dans le chat. Regrouper les questions liées et ne poser que celles qui changent une décision, le périmètre ou un risque majeur.

Une question bloquante reste dans `mission.md` tant qu'elle n'a pas reçu de réponse, même si le mode autonome poursuit les travaux indépendants. Après réponse, reporter la valeur confirmée et mettre à jour le statut de la `Q-xxx` correspondante.

Consulter `agent-registry.md`, appliquer les conditions d'activation, mettre à jour `agents_actifs`, le checkpoint et le changelog. Les agents obligatoires d'une architecture cible ne peuvent pas être retirés.

## Ingestion documentaire

Si des documents existent, scanner `{mission_dir}/input/` et utiliser :

| Extension | Commande |
|---|---|
| `.docx` | `python3 scripts/parser_docx.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.xlsx` | `python3 scripts/parser_xlsx.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.drawio` | `python3 scripts/parser_drawio.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.xml` Archimate | `python3 scripts/parser_archimate.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |

Puis exécuter :

```bash
python3 scripts/build_index.py --extracts "{mission_dir}/input/extracts/" --output "{mission_dir}/input/index.md"
```

Journaliser chaque succès et échec. Un document non parsé devient une information manquante ou une limite, jamais une source supposée.

## Choix du mode

- Mode guidé : présenter chaque résultat, alerte et chemin avant l'étape dépendante.
- Mode autonome : enchaîner les étapes compatibles, puis présenter un rapport consolidé.

Le mode ne réduit jamais les contrôles, les reviewers ou les preuves exigées.
