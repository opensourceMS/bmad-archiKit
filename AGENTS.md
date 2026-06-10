# Samourai ArchiKit

Toolkit multi-agents CLI pour la production de livrables d'architecture SI.
Concu pour les architectes SI en ESN (societes de conseil IT).

## Configuration projet

- **Utilisateur** : Simo
- **Langue de communication** : francais
- **Langue des livrables** : francais
- **Repertoire des missions** : `_bmad-output/missions`

## Structure du projet

```
archiKit/
  .opencode/agents/        # Definitions des agents OpenCode (orchestrateur + sub-agents)
  .opencode/commands/       # Commandes slash pour lancer les workflows
  .opencode/skills/           # Skills des agents (instructions de workflow)
    samourai-orchestrator/  # Orchestrateur multi-agents (6 phases)
    samourai-*/             # 18 agents specialises
  scripts/                  # Scripts Python (parsers, export DOCX)
  missions/    # Repertoire de sortie des missions
```

## Agents disponibles

L'orchestrateur (`samourai`) est l'agent principal. Il coordonne 18 sub-agents specialises :

| Agent | Role | Activation |
|-------|------|------------|
| samourai-business-context | Analyse du contexte metier | Toujours |
| samourai-existing-system | Analyse de l'existant | Si documents fournis |
| samourai-solution-architect | Architecture solution | Si choix d'architecture requis |
| samourai-integration-architect | Architecture integration | Si flux inter-systemes |
| samourai-security-architect | Architecture securite | Si contraintes securite |
| samourai-cloud-infra | Architecture cloud/infra | Si composants cloud |
| samourai-data-architect | Architecture donnees | Si flux de donnees |
| samourai-risk-analyst | Analyse des risques | Toujours |
| samourai-decision-writer | ADR + matrices de decision | Decisions structurantes |
| samourai-diagram-writer | Diagrammes Mermaid/Draw.io | Toujours |
| samourai-dat-writer | Dossier d'Architecture Technique | Si DAT demande |
| samourai-hld-writer | High Level Design | Si HLD demande |
| samourai-lld-writer | Low Level Design | Si LLD demande |
| samourai-cadrage-writer | Note de cadrage | Si note cadrage demandee |
| samourai-backlog-writer | Backlog technique | Si backlog demande |
| samourai-transformation-writer | Plan de transformation | Si migration/evolution |
| samourai-reviewer | Revue de coherence | Toujours en fin de workflow |
| samourai-doc-exporter | Export DOCX | Sur demande ou fin de mission |

## Conventions

- Communication et livrables en **francais**
- Chaque livrable utilise un frontmatter YAML (`title`, `mission`, `agent`, `created`, `updated`, `status`)
- Cycle de vie des livrables : `draft` -> `review` -> `final`
- Les missions sont stockees dans `_bmad-output/missions/mission-{nom}-{date}/`
- Les agents retournent un protocole structure : `status`, `deliverable`, `summary`, `alerts`

## Scripts Python

Les parsers et outils sont dans les repertoires des skills qui les utilisent :

| Script | Emplacement | Usage |
|--------|-------------|-------|
| `parser_docx.py` | `scripts/` | Parse les documents Word |
| `parser_xlsx.py` | `scripts/` | Parse les fichiers Excel |
| `parser_drawio.py` | `scripts/` | Parse les fichiers Draw.io |
| `parser_archimate.py` | `scripts/` | Parse les modeles Archimate |
| `build_index.py` | `scripts/` | Construit l'index des extraits |
| `export_docx.py` | `.agents/skills/samourai-doc-exporter/assets/` | Genere le DOCX final |

## Dependances Python

```
python-docx>=1.1.0
openpyxl>=3.1.0
lxml>=5.0.0
```

## Workflow principal

1. L'architecte lance `/mission` ou parle a l'agent `samourai`
2. L'orchestrateur cree le workspace et analyse le besoin
3. Les agents sont actives selectivement selon le besoin
4. Les livrables sont produits, revus, et exportes en DOCX
