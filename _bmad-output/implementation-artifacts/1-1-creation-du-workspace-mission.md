# Story 1.1: Création du workspace mission

Status: ready-for-dev

## Story

As a architecte SI,
I want initialiser une nouvelle mission en CLI avec un nom et une date,
so that le workspace mission est créé automatiquement avec la bonne arborescence de dossiers.

## Acceptance Criteria

1. **Given** l'architecte lance une nouvelle mission avec un nom (ex: "cassandra-banque")
   **When** l'orchestrateur minimal reçoit la commande
   **Then** un dossier `_bmad-output/missions/mission-cassandra-banque-2026-05-28/` est créé

2. **And** tous les sous-dossiers sont créés : `dat/`, `hld/`, `lld/`, `adr/`, `note-cadrage/`, `risques/`, `matrices/`, `diagrammes/`, `backlog/`, `plan-transformation/`, `input/`, `input/extracts/`

3. **And** un fichier `mission.md` est créé avec le frontmatter YAML (titre, date, statut: draft)

4. **And** un fichier `changelog.md` est initialisé avec l'entrée de création

## Tasks / Subtasks

- [ ] Task 1: Créer le skill `samourai-orchestrator` minimal (AC: #1, #2, #3, #4)
  - [ ] 1.1: Créer la structure du skill (SKILL.md, customize.toml)
  - [ ] 1.2: Implémenter la logique d'initialisation de mission dans SKILL.md
  - [ ] 1.3: Créer les 12 sous-dossiers du workspace mission
  - [ ] 1.4: Générer `mission.md` avec frontmatter YAML
  - [ ] 1.5: Générer `changelog.md` avec entrée initiale

## Dev Notes

### Architecture Compliance

**Workspace structure** — Définie dans `architecture.md` § "Structure workspace mission" :
```
_bmad-output/missions/
  mission-{nom}-{date}/
    mission.md
    changelog.md
    dat/
    hld/
    lld/
    adr/
    note-cadrage/
    risques/
    matrices/
    diagrammes/
    backlog/
    plan-transformation/
    input/
      index.md
      extracts/
```

**Nommage** — Convention `mission-{nom}-{date}` en kebab-case. Date format `YYYY-MM-DD`.

**Frontmatter mission.md** — Format obligatoire pour tous les livrables :
```yaml
---
title: "Mission — {nom}"
mission: "{nom-mission}"
agent: "samourai-orchestrator"
created: {date}
updated: {date}
status: draft
---
```

**Changelog format** — Chaque entrée :
```
| Date | Agent | Action | Raison |
```
Initialisé avec : `| {date} | samourai-orchestrator | Création mission | Initialisation du workspace |`

### Agent Skill Structure

Le skill `samourai-orchestrator` suit la structure BMad standard :
```
.agents/skills/samourai-orchestrator/
  SKILL.md              # Instructions de l'agent
  customize.toml        # Points de configuration
  references/
    agent-registry.md   # (sera rempli dans Story 2.2)
```

**Pour cette story**, le SKILL.md implémente uniquement la phase d'initialisation de mission. Les fonctionnalités d'orchestration (activation sélective, distribution du travail, mode hybride) seront ajoutées dans les stories suivantes de l'Epic 2.

### Technical Requirements

- **Pas de Python requis** — L'initialisation utilise les outils natifs d'OpenCode (Write tool, Bash mkdir)
- **Pas de dépendance externe** — Le skill est autonome
- **Le `input/index.md` n'est PAS créé ici** — Il sera créé par les parsers (Story 1.6). Seul le dossier `input/` et `input/extracts/` sont créés vides
- **Le skill doit être listable** dans la section `available_skills` d'OpenCode pour être invocable

### Anti-patterns à éviter

- Ne PAS hardcoder le chemin de sortie — utiliser `{project-root}/_bmad-output/missions/`
- Ne PAS créer de fichiers dans les sous-dossiers (dat/, hld/, etc.) — ils seront remplis par les agents writers
- Ne PAS implémenter de logique d'orchestration dans cette story — c'est Epic 2

### Project Structure Notes

- Le skill sera créé dans `.agents/skills/samourai-orchestrator/`
- Le customize.toml doit exposer au minimum : `mission_output_dir` (par défaut `{project-root}/_bmad-output/missions`)
- Le workspace produit sera dans `_bmad-output/missions/mission-{nom}-{date}/`

### References

- [Source: architecture.md#Structure workspace mission] — Structure complète des dossiers
- [Source: architecture.md#Naming Patterns] — Conventions de nommage kebab-case
- [Source: architecture.md#Structure Patterns] — Frontmatter YAML obligatoire
- [Source: architecture.md#Process Patterns] — Format changelog
- [Source: epics.md#Story 1.1] — Acceptance criteria originaux

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

### File List
