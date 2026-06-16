# Samourai ArchiKit

Toolkit multi-agents CLI pour la production de livrables d'architecture SI.
Concu pour les architectes SI en ESN (societes de conseil IT).

## Configuration projet

- **Utilisateur** : Simo
- **Langue de communication** : francais
- **Langue des livrables** : francais
- **Repertoire des missions** : `missions`

## Structure du projet

```
archiKit/
  .opencode/agents/        # Definitions des agents OpenCode (orchestrateur + sub-agents)
  .opencode/commands/       # Commandes slash pour lancer les workflows
  .opencode/skills/           # Skills des agents (instructions de workflow)
    samourai-orchestrator/  # Orchestrateur multi-agents (6 phases)
    samourai-*/             # Skills des agents specialises et contrats transversaux
  scripts/                  # Scripts Python (parsers, export DOCX)
  missions/    # Repertoire de sortie des missions
```

## Agents disponibles

L'orchestrateur (`samourai`) est l'agent principal. Il coordonne 23 sub-agents specialises :

| Agent | Role | Activation |
|-------|------|------------|
| samourai-business-context | Cadrage G0 puis contexte metier | Toujours |
| samourai-existing-system | Analyse de l'existant | Si documents fournis |
| samourai-solution-architect | Architecture solution | Toujours pour une architecture cible |
| samourai-integration-architect | Architecture integration | Si flux inter-systemes |
| samourai-security-architect | Architecture securite | Toujours pour une architecture cible |
| samourai-cloud-infra | Architecture cloud/infra | Si composants cloud |
| samourai-data-architect | Architecture donnees | Si flux de donnees |
| samourai-risk-analyst | Analyse des risques | Toujours |
| samourai-decision-writer | ADR + matrices de decision | Toujours apres comparaison des options |
| samourai-diagram-writer | Diagrammes Mermaid/Draw.io | Toujours |
| samourai-dat-writer | Dossier d'Architecture Technique | Si DAT demande |
| samourai-hld-writer | High Level Design | Si HLD demande |
| samourai-lld-writer | Low Level Design | Si LLD demande |
| samourai-cadrage-writer | Note de cadrage | Si note cadrage demandee |
| samourai-backlog-writer | Backlog technique | Si backlog demande |
| samourai-transformation-writer | Plan de transformation | Si migration/evolution |
| samourai-presentation-writer | Présentation PPTX | Si présentation ou comité demandé |
| samourai-spreadsheet-writer | Classeur XLSX | Si matrice, coûts, inventaire ou suivi tableur demandé |
| samourai-architecture-reviewer | Revue architecture independante | Toujours avant verdict |
| samourai-security-reviewer | Revue securite independante | Toujours avant verdict |
| samourai-operations-reviewer | Revue exploitation independante | Toujours avant verdict |
| samourai-reviewer | Consolidation G0-G4 et verdict | Toujours en dernier |
| samourai-doc-exporter | Export DOCX/PDF | Export final seulement si le verdict l'autorise |

## Conventions

- Communication et livrables en **francais**
- Chaque livrable utilise un frontmatter YAML (`title`, `mission`, `agent`, `created`, `updated`, `status`)
- Cycle de vie des livrables : `draft` -> `review` -> `final`
- Les missions sont stockees dans `missions/mission-{nom}-{date}/`
- Les agents retournent le protocole normalise : `status`, `deliverable`, `summary`, `facts`, `assumptions`, `recommendations`, `validation`, `evidence`, `missing_information`, `open_points`, `confidence`, `alerts`

## Contrat obligatoire d'analyse d'architecture

Toute mission d'architecture charge le skill `samourai-architecture-governance` et applique les portes G0 a G4 :

- **G0 Cadrage** : besoin, objectifs mesurables, perimetre inclus/exclus, hypotheses, contraintes, informations manquantes et niveau HLD/LLD explicites.
- **G1 Options** : au moins deux options par choix structurant, comparees sur securite, exploitation, performance, cout, scalabilite, resilience et maintenabilite.
- **G2 Decision** : une matrice ponderee et une ADR avec `decision_status: propose` par choix structurant, avec consequences, risques et reversibilite.
- **G3 Risques** : statut de couverture, responsable, echeance et preuve pour chaque risque.
- **G4 Revue** : verdict final `VALIDE`, `VALIDE SOUS CONDITIONS` ou `REFUSE` rendu uniquement par `samourai-reviewer`.

Un risque `Eleve` ou `Critique` avec un statut `ouvert` ou `en cours` impose le verdict `REFUSE`. Dans ce cas, les livrables ne passent pas a `final`, les ADR ne passent pas a `decision_status: accepte` et aucun export final ne doit etre presente comme une architecture validee.

## Skills utilitaires obligatoires

Les skills de format ne remplacent pas les skills métier. L'agent charge d'abord la gouvernance et son skill Samourai, puis le skill utilitaire lorsque sa condition est satisfaite.

| Skill utilitaire | Agents responsables | Condition de chargement |
|---|---|---|
| `docx` | `samourai-doc-exporter`, `samourai-existing-system` | Toujours pour produire/contrôler un DOCX ; pour analyser un DOCX lorsque structure ou rendu sont significatifs. |
| `drawio` | `samourai-diagram-writer`, `samourai-existing-system` | Toute génération/export Draw.io ou inspection structurelle/visuelle d'un `.drawio`. |
| `pdfs` | `samourai-doc-exporter`, `samourai-existing-system` | Toute entrée PDF ou toute sortie PDF demandée. |
| `slides` | `samourai-presentation-writer` | Toute création ou modification PPTX. |
| `spreadsheets` | `samourai-spreadsheet-writer`, `samourai-existing-system` | Toute création/modification XLSX ou analyse directe d'un classeur. |

Le quality gate échoue si un utilitaire n'a aucun agent propriétaire, si le mapping n'est pas déclaré dans les deux registres ou si l'agent ne mentionne pas explicitement son chargement.

## Scripts Python

Les parsers et outils sont dans les repertoires des skills qui les utilisent :

| Script | Emplacement | Usage |
|--------|-------------|-------|
| `parser_docx.py` | `scripts/` | Parse les documents Word |
| `parser_xlsx.py` | `scripts/` | Parse les fichiers Excel |
| `parser_drawio.py` | `scripts/` | Parse les fichiers Draw.io |
| `parser_archimate.py` | `scripts/` | Parse les modeles Archimate |
| `build_index.py` | `scripts/` | Construit l'index des extraits |
| `validate_architecture.py` | `scripts/` | Controle automatiquement la structure des portes G0-G3 |
| `audit_skills.py` | `scripts/` | Audite les contrats et anti-patterns des skills |
| `audit_agents.py` | `scripts/` | Audite les roles, limites et protocoles des agents |
| `validate_quality.py` | `scripts/` | Porte qualite globale des skills et agents |
| `export_docx.py` | `.opencode/skills/samourai-doc-exporter/assets/` | Genere le DOCX final avec porte de validation |

## Dependances Python

```
python-docx>=1.1.0
openpyxl>=3.1.0
lxml>=5.0.0
PyYAML>=6.0.0
```

Installer avec `python3 -m pip install -r requirements.txt`.

## Workflow principal

1. L'architecte lance `/mission` ou parle a l'agent `samourai`
2. L'orchestrateur cree le workspace et analyse le besoin
3. Les agents sont actives selectivement selon le besoin
4. Les livrables sont produits, revus, et exportes en DOCX
