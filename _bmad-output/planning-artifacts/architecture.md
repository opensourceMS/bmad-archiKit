---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
lastStep: 8
status: 'complete'
completedAt: '2026-05-28'
inputDocuments:
  - planning-artifacts/briefs/brief-archiKit-2026-05-28/brief.md
  - planning-artifacts/prds/prd-archiKit-2026-05-28/prd.md
workflowType: 'architecture'
project_name: 'archiKit'
user_name: ''
date: '2026-05-28'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements:**

25 FRs organisés en 7 features :

1. **Entrées multi-formats (FR-1 à FR-5)** — Saisie verbale + parsing Word, Excel, DrawIO, Archimate. Implique 4 parsers distincts avec extraction structurée.
2. **Recherche technique automatisée (FR-6, FR-7)** — Recherche contextuelle par techno et par domaine métier. Implique accès web + capacité de synthèse.
3. **Orchestration multi-agents (FR-8 à FR-10)** — Activation sélective, distribution/collecte, mode hybride (guidé/autonome). Coeur architectural du système.
4. **Aide à la décision (FR-11 à FR-13)** — Options d'architecture, matrices de décision, ADR. Implique des templates et des critères adaptés au contexte.
5. **Génération de livrables (FR-14 à FR-20)** — DAT, HLD/LLD, note de cadrage, Mermaid, risques, backlog, plan de transformation. 7 types de sorties structurées.
6. **Mise à jour de documents (FR-21 à FR-23)** — Détection d'impact, mise à jour diagrammes, traçabilité des modifications.
7. **Revue et cohérence (FR-24, FR-25)** — Cohérence inter-sections et complétude des livrables.

**Non-Functional Requirements:**

- **Performance :** DAT complet en <30 min de traitement agent. Parsing <30s pour documents standard.
- **Fiabilité :** Résilience aux échecs d'agents individuels. Sauvegarde des livrables partiels.
- **Extensibilité :** Architecture plugin — ajout d'agents sans modification de l'orchestrateur. Templates configurables.

**Scale & Complexity:**

- Domaine principal : CLI / multi-agents LLM / traitement documentaire
- Niveau de complexité : Haut
- Composants architecturaux estimés : 6-8

### Technical Constraints & Dependencies

- Environnement CLI via OpenCode — contraint aux outils BMad (Task tool, skills, agents)
- Limites de contexte LLM pour les gros documents
- Dépendance à la connectivité internet pour la recherche technique
- Mermaid doit produire du code valide systématiquement

### Cross-Cutting Concerns Identified

- **Cohérence inter-agents** — les sorties de chaque agent doivent être compatibles et non contradictoires
- **Extensibilité** — ajouter un agent ne doit pas modifier l'orchestrateur
- **Résilience** — si un agent échoue, le workflow continue
- **Traçabilité** — changelog par livrable, ADR pour les décisions

## Starter Template Evaluation

### Domaine technique principal

Kit d'agents BMad en CLI via OpenCode — pas de framework web/mobile. L'infrastructure de base est le système BMad lui-même (skills, workflows, agents, Task tool).

### Starters évalués

| Option | Verdict |
|--------|---------|
| Framework web (Next.js, etc.) | Non applicable — pas de UI web |
| CLI framework (oclif, commander) | Non nécessaire — OpenCode est le CLI |
| BMad module existant | **Retenu** — on s'appuie sur l'infrastructure BMad installée |

### Stack technique retenu

**Runtime :** OpenCode CLI + agents BMad (skills/workflows)

**Agents :** Skills BMad dans `.agents/skills/` — chaque agent est un skill avec son `SKILL.md`, son `customize.toml`, et ses assets

**Scripts de parsing :** Python 3
- `python-docx` pour Word .docx
- `openpyxl` pour Excel .xlsx
- `lxml` pour DrawIO .drawio (XML)
- `lxml` pour Archimate (Open Exchange XML)

**Recherche technique :** WebFetch tool d'OpenCode pour la recherche web contextuelle

**Orchestration :** Task tool d'OpenCode pour lancer les agents spécialisés en subagents

**Sorties :** Markdown + Mermaid, stockés dans le dossier de sortie configurable

**Note :** L'initialisation du projet = création du module BMad avec le setup skill, les agents, et les scripts Python de parsing.

## Core Architectural Decisions

### Decision Priority Analysis

**Décisions critiques (bloquent l'implémentation) :**

1. Communication inter-agents — Hybride (fichiers + contexte synthétisé)
2. Structure workspace mission — Par livrable
3. Templates de livrables — Assets agents + override customize.toml
4. Gestion gros documents — Index + accès à la demande

**Décisions déjà prises (steps précédents) :**

- Runtime : OpenCode CLI + BMad
- Agents : Skills BMad
- Parsing : Python 3
- Recherche : WebFetch
- Orchestration : Task tool
- Sorties : Markdown + Mermaid

### Communication inter-agents

**Décision :** Hybride — fichiers partagés pour les livrables, contexte synthétisé dans le prompt pour les décisions inter-agents.

**Rationale :**
- Les livrables écrits en fichiers sont traçables, persistants, et permettent la reprise après interruption
- Le contexte décisionnel synthétisé par l'orchestrateur dans le prompt des agents suivants assure la cohérence
- Pattern natif BMad — c'est exactement comme les skills existants fonctionnent déjà

**Mécanisme :**
- L'orchestrateur lance un agent via Task tool avec un prompt contenant le contexte synthétisé des agents précédents
- L'agent écrit son livrable dans le workspace mission
- L'orchestrateur lit le résultat, synthétise, et injecte dans le prompt de l'agent suivant

### Structure workspace mission

**Décision :** Un dossier par mission, organisé par livrable.

**Rationale :**
- L'architecte pense en livrables (DAT, ADR, HLD), pas en agents
- Plus intuitif pour naviguer et livrer au client
- L'agent producteur est tracé dans les métadonnées du fichier, pas dans l'arborescence

**Structure :**

```
_bmad-output/missions/
    mission-{nom}-{date}/
    mission.md          # Contexte, paramètres, agents activés
    changelog.md        # Traçabilité des modifications
    dat/
      dat.md            # DAT complet
    hld/
      hld.md
    lld/
      lld.md
    adr/
      adr-001.md        # ADR par décision
      adr-002.md
    note-cadrage/
      note-cadrage.md
    risques/
      risques.md
    matrices/
      matrice-{sujet}.md
    analyses/
      contexte-metier.md      # samourai-business-context
      existant.md             # samourai-existing-system
      options-solution.md     # samourai-solution-architect
      options-integration.md  # samourai-integration-architect
      recommandations-securite.md  # samourai-security-architect
      options-cloud-infra.md  # samourai-cloud-infra
      modele-donnees.md       # samourai-data-architect
    diagrammes/
      architecture.mmd
      sequence.mmd
      deploiement.mmd
    backlog/
      backlog.md
    plan-transformation/
      plan.md
    input/
      index.md          # Index structuré des documents parsés
      extracts/         # Extractions des documents source
```

### Templates de livrables

**Décision :** Templates dans les assets de chaque agent writer, overridables via customize.toml.

**Rationale :**
- Chaque agent writer possède son template par défaut dans `assets/` (autonomie, pattern BMad standard)
- Le `customize.toml` de chaque agent permet d'overrider le template par client ou par mission
- Les overrides se font dans `_bmad/custom/` sans toucher aux agents — pattern BMad établi

**Exemple :**

```
.agents/skills/samourai-dat-writer/
  SKILL.md
  customize.toml        # dat_template = "assets/dat-template.md"
  assets/
    dat-template.md     # Template par défaut
```

Override client :
```
_bmad/custom/samourai-dat-writer.toml
  [workflow]
  dat_template = "assets/dat-template-banque.md"
```

### Gestion des gros documents en entrée

**Décision :** Index structuré + accès à la demande.

**Rationale :**
- Le parser Python produit un index structuré (titres, sections, métriques, structure) stocké dans `input/index.md`
- Chaque agent demande seulement les sections pertinentes à son rôle via le Task tool
- Économise les tokens, réduit le bruit, scale mieux que le chunking aveugle
- L'index permet aussi à l'orchestrateur de décider quels agents activer

**Mécanisme :**
1. Le parser Python extrait la structure du document → `input/index.md`
2. Le parser écrit les extractions détaillées dans `input/extracts/`
3. L'orchestrateur lit l'index pour comprendre le périmètre
4. Chaque agent spécialisé lit uniquement les extractions pertinentes à son rôle

### Decision Impact Analysis

**Séquence d'implémentation :**

1. Scripts de parsing Python (base — tout le reste en dépend pour les entrées)
2. Structure workspace mission (convention de fichiers)
3. Templates de livrables (assets des agents)
4. Agent orchestrateur (coeur du workflow)
5. Agents spécialisés (pluggables, indépendants)
6. Agent reviewer (dépend des sorties des autres agents)

**Dépendances inter-composants :**

- Les parsers alimentent le workspace → les agents lisent le workspace
- L'orchestrateur dépend de l'index pour l'activation sélective
- Les agents writers dépendent des templates dans leurs assets
- Le reviewer dépend de tous les livrables produits

## Implementation Patterns & Consistency Rules

### Points de conflit identifiés

6 zones où les agents pourraient diverger si non cadrées : nommage, structure, formats, communication, processus, enforcement.

### Naming Patterns

**Nommage des fichiers de sortie :**
- Livrables : `kebab-case.md` (ex: `note-cadrage.md`, `adr-001.md`)
- Diagrammes Mermaid : `kebab-case.mmd` (ex: `architecture-cible.mmd`)
- Extractions d'entrée : `source-{nom-original}.md`

**Nommage des agents (skills) :**
- Préfixe `samourai-` pour tous les agents du kit
- Ex: `samourai-orchestrator`, `samourai-dat-writer`, `samourai-risk-analyst`

**Nommage des sections dans les livrables :**
- Titres de niveau 2 (`##`) pour les sections principales
- Numérotation séquentielle : `## 1. Contexte`, `## 2. Architecture cible`
- Termes du glossaire PRD utilisés verbatim

### Structure Patterns

**Structure d'un agent skill :**
```
.agents/skills/samourai-{role}/
  SKILL.md              # Instructions de l'agent
  customize.toml        # Points de configuration
  assets/
    {livrable}-template.md  # Template(s) du livrable
  references/           # Optionnel — docs de référence
```

**Métadonnées de fichier livrable :**
Chaque livrable produit commence par un frontmatter YAML :
```yaml
---
title: "DAT — {sujet}"
mission: "{nom-mission}"
agent: "samourai-dat-writer"
created: {date}
updated: {date}
status: draft | review | final
---
```

### Format Patterns

**Format de sortie des agents :**
- Chaque agent retourne au Task tool un résumé compact (verdict + findings clés + chemin du fichier produit)
- Le livrable complet est écrit en fichier, jamais passé entièrement dans le retour du subagent

**Références croisées entre livrables :**
- Format : `[voir ADR-001](../adr/adr-001.md)`
- Diagrammes : inline `` ```mermaid `` OU `[voir diagramme](../diagrammes/architecture-cible.mmd)`

**Format des matrices de décision :**
```markdown
| Critère | Poids | Option A | Option B | Option C |
|---------|-------|----------|----------|----------|
| ...     | /5    | score    | score    | score    |
| **Total** |     | **X**    | **Y**    | **Z**    |
```

**Format des ADR :**
```markdown
# ADR-{NNN}: {Titre}

## Statut
Accepté | Proposé | Rejeté

## Contexte
{Pourquoi cette décision est nécessaire}

## Options considérées
1. {Option A} — {avantages / inconvénients}
2. {Option B} — {avantages / inconvénients}

## Décision
{Ce qui a été choisi et pourquoi}

## Conséquences
{Impact positif et négatif de la décision}
```

### Communication Patterns

**Protocole orchestrateur → agent :**
Le prompt du Task tool pour chaque agent contient toujours :
1. **Contexte mission** — sujet, client, domaine, contraintes
2. **Input** — chemin vers l'index et les extractions pertinentes
3. **Décisions prises** — résumé des ADR et choix validés par les agents précédents
4. **Output attendu** — type de livrable, chemin de destination, template à utiliser
5. **Mode** — guidé (checkpoints) ou autonome

**Protocole agent → orchestrateur (retour Task tool) :**
```
Statut: {succès | partiel | échec}
Livrable: {chemin du fichier produit}
Résumé: {2-3 phrases}
Alertes: {incohérences détectées, hypothèses prises, questions pour l'architecte}
```

### Process Patterns

**Gestion des échecs :**
- Si un agent échoue, l'orchestrateur log l'échec dans `changelog.md` et continue avec les agents restants
- Le livrable final signale les sections manquantes dues à l'échec

**Checkpoints (mode guidé) :**
- L'orchestrateur s'arrête et présente à l'architecte : ce qui a été produit, les options proposées, les alertes
- L'architecte valide, corrige, ou relance l'agent avec des instructions supplémentaires
- La décision est tracée dans `changelog.md`

**Traçabilité :**
- Chaque modification de livrable est tracée dans `changelog.md` : date, agent, action, raison
- Les ADR sont numérotés séquentiellement et ne sont jamais supprimés (statut "Rejeté" si révisé)

### Enforcement Guidelines

**Tous les agents DOIVENT :**
- Utiliser le frontmatter YAML sur chaque livrable produit
- Écrire en markdown avec les conventions de nommage ci-dessus
- Retourner le protocole agent → orchestrateur standardisé
- Référencer les ADR et matrices existants plutôt que reformuler les décisions
- Produire du Mermaid valide (testable par parsing)

**Anti-patterns :**
- Un agent qui reformule une décision déjà prise dans un ADR au lieu de la référencer
- Un livrable sans frontmatter
- Un diagramme Mermaid dans un format autre que `.mmd` ou inline
- Un agent qui retourne le livrable complet dans le retour Task tool au lieu d'écrire en fichier

## Project Structure & Boundaries

### Structure complète du projet

```
archiKit/
├── .agents/
│   └── skills/
│       ├── samourai-orchestrator/          # FR-8, FR-9, FR-10
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── references/
│       │       └── agent-registry.md
│       │
│       ├── samourai-business-context/      # FR-1, FR-6, FR-7
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-existing-system/       # FR-2, FR-3, FR-4, FR-5
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-solution-architect/    # FR-11, FR-12
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-integration-architect/ # FR-11
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-security-architect/    # FR-11
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-cloud-infra/           # FR-11
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-data-architect/        # FR-11
│       │   ├── SKILL.md
│       │   └── customize.toml
│       │
│       ├── samourai-risk-analyst/          # FR-18
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── risques-template.md
│       │
│       ├── samourai-decision-writer/       # FR-13
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       ├── adr-template.md
│       │       └── matrice-template.md
│       │
│       ├── samourai-diagram-writer/        # FR-17, FR-22
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── references/
│       │       └── mermaid-patterns.md
│       │
│       ├── samourai-dat-writer/            # FR-14
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── dat-template.md
│       │
│       ├── samourai-hld-writer/            # FR-15
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── hld-template.md
│       │
│       ├── samourai-lld-writer/            # FR-15
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── lld-template.md
│       │
│       ├── samourai-cadrage-writer/        # FR-16
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── note-cadrage-template.md
│       │
│       ├── samourai-backlog-writer/        # FR-19
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── backlog-template.md
│       │
│       ├── samourai-transformation-writer/ # FR-20
│       │   ├── SKILL.md
│       │   ├── customize.toml
│       │   └── assets/
│       │       └── plan-transformation-template.md
│       │
│       └── samourai-reviewer/              # FR-24, FR-25
│           ├── SKILL.md
│           └── customize.toml
│
├── _bmad/
│   ├── scripts/
│   │   ├── parse_docx.py                  # FR-2
│   │   ├── parse_xlsx.py                  # FR-3
│   │   ├── parse_drawio.py                # FR-4
│   │   ├── parse_archimate.py             # FR-5
│   │   └── build_index.py                 # Index structuré
│   └── custom/
│       └── samourai-*.toml                # Overrides par client/mission
│
├── _bmad-output/
│   └── missions/
│       └── mission-{nom}-{date}/
│           ├── mission.md
│           ├── changelog.md
│           ├── dat/
│           ├── hld/
│           ├── lld/
│           ├── adr/
│           ├── note-cadrage/
│           ├── risques/
│           ├── matrices/
│           ├── diagrammes/
│           ├── backlog/
│           ├── plan-transformation/
│           └── input/
│               ├── index.md
│               └── extracts/
│
└── requirements.txt                       # python-docx, openpyxl, lxml

### Architectural Boundaries

**Boundary orchestrateur ↔ agents :**
- L'orchestrateur communique avec les agents uniquement via le Task tool
- Chaque agent est autonome — il lit ses inputs, produit son livrable, retourne son résumé
- L'orchestrateur ne modifie jamais un livrable produit par un agent

**Boundary parsers ↔ agents :**
- Les parsers Python sont des scripts standalone exécutés via Bash tool
- Ils écrivent dans `input/index.md` et `input/extracts/`
- Les agents lisent ces fichiers — ils n'appellent jamais les parsers directement

**Boundary agents analysts ↔ agents writers :**
- Les agents analysts produisent des analyses et décisions
- Les agents writers consomment ces analyses pour produire les livrables finaux
- Le reviewer opère en dernier sur l'ensemble des livrables

### Requirements to Structure Mapping

| FR | Agent / Composant | Emplacement |
|----|-------------------|-------------|
| FR-1 | samourai-orchestrator | `.agents/skills/samourai-orchestrator/` |
| FR-2 | parse_docx.py | `_bmad/scripts/parse_docx.py` |
| FR-3 | parse_xlsx.py | `_bmad/scripts/parse_xlsx.py` |
| FR-4 | parse_drawio.py | `_bmad/scripts/parse_drawio.py` |
| FR-5 | parse_archimate.py | `_bmad/scripts/parse_archimate.py` |
| FR-6, FR-7 | samourai-business-context | `.agents/skills/samourai-business-context/` |
| FR-8-10 | samourai-orchestrator | `.agents/skills/samourai-orchestrator/` |
| FR-11-12 | samourai-solution-architect | `.agents/skills/samourai-solution-architect/` |
| FR-13 | samourai-decision-writer | `.agents/skills/samourai-decision-writer/` |
| FR-14 | samourai-dat-writer | `.agents/skills/samourai-dat-writer/` |
| FR-15 | samourai-hld/lld-writer | `.agents/skills/samourai-hld-writer/` + `lld-writer/` |
| FR-16 | samourai-cadrage-writer | `.agents/skills/samourai-cadrage-writer/` |
| FR-17, FR-22 | samourai-diagram-writer | `.agents/skills/samourai-diagram-writer/` |
| FR-18 | samourai-risk-analyst | `.agents/skills/samourai-risk-analyst/` |
| FR-19 | samourai-backlog-writer | `.agents/skills/samourai-backlog-writer/` |
| FR-20 | samourai-transformation-writer | `.agents/skills/samourai-transformation-writer/` |
| FR-21, FR-23 | samourai-orchestrator | Détection d'impact + traçabilité |
| FR-24, FR-25 | samourai-reviewer | `.agents/skills/samourai-reviewer/` |

### Data Flow

```
Documents entrée → Parsers Python → input/index.md + extracts/
                                          ↓
                              Orchestrateur (lit index)
                                          ↓
                              Activation agents pertinents
                                          ↓
                    Agents analysts → analyses + décisions (ADR, matrices)
                                          ↓
                    Agents writers → livrables finaux (DAT, HLD, etc.)
                                          ↓
                              Reviewer → rapport cohérence
                                          ↓
                              Architecte → validation finale
```

## Architecture Validation Results

### Coherence Validation

**Compatibilité des décisions :**
- Stack cohérent : BMad skills + Python parsers + Task tool orchestration — aucun conflit
- Pattern hybride (fichiers + contexte synthétisé) natif BMad
- Conventions de nommage (`samourai-*`, kebab-case, frontmatter YAML) consistantes partout

**Consistance des patterns :**
- Protocole orchestrateur ↔ agent standardisé et uniforme
- Format des livrables (markdown + frontmatter) identique pour tous les agents writers
- Formats ADR et matrices définis une fois, référencés partout

**Alignement structurel :**
- Structure workspace mission (par livrable) alignée avec la liste des agents writers
- Boundaries claires et sans chevauchement

### Requirements Coverage Validation

**25/25 FRs couverts** — chaque FR mappé à un agent ou composant spécifique (voir Requirements to Structure Mapping).

**NFRs couverts :**
- Performance (<30 min) — orchestration séquentielle agents
- Fiabilité (résilience) — gestion des échecs dans process patterns
- Extensibilité (plugin) — ajout d'agent = nouveau skill sans modifier l'orchestrateur

### Implementation Readiness Validation

- Toutes les décisions critiques documentées
- Structure complète : 18 agents, 5 parsers, mapping FR exhaustif
- Patterns complets : protocoles, formats, gestion d'erreur, traçabilité

### Gap Analysis Results

**Gaps critiques :** Aucun

**Gaps importants :**
- Templates de livrables (dat-template.md, etc.) à rédiger en implémentation
- `agent-registry.md` de l'orchestrateur à définir (liste agents + conditions d'activation)
- Scripts Python de parsing à implémenter

**Gaps mineurs :**
- Pas de pattern pour le mode offline
- Pas de cache pour les résultats de recherche

### Architecture Completeness Checklist

**Requirements Analysis**
- [x] Project context thoroughly analyzed
- [x] Scale and complexity assessed
- [x] Technical constraints identified
- [x] Cross-cutting concerns mapped

**Architectural Decisions**
- [x] Critical decisions documented
- [x] Technology stack fully specified
- [x] Integration patterns defined
- [x] Performance considerations addressed

**Implementation Patterns**
- [x] Naming conventions established
- [x] Structure patterns defined
- [x] Communication patterns specified
- [x] Process patterns documented

**Project Structure**
- [x] Complete directory structure defined
- [x] Component boundaries established
- [x] Integration points mapped
- [x] Requirements to structure mapping complete

### Architecture Readiness Assessment

**Overall Status:** READY FOR IMPLEMENTATION

**Confidence Level:** high

**Forces clés :**
- Architecture 100% alignée avec les patterns BMad existants
- Extensibilité native — chaque agent est un skill indépendant
- Couverture FR exhaustive et vérifiée
- Boundaries claires entre composants

**Améliorations futures :**
- Templates de livrables par secteur (banque, santé, retail)
- Mode offline avec cache de recherche
- Capitalisation inter-missions
