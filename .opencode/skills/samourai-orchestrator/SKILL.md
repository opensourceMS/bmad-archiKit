---
name: samourai-orchestrator
description: 'Pilote le workflow multi-agents d''architecture SI : cadrage, activation selective des agents, distribution du travail et livraison coherente.'
---

# Samourai ArchiKit — Orchestrateur

## Overview

Piloter le workflow multi-agents d'architecture SI : cadrage de la mission, activation sélective des agents, distribution du travail, collecte des résultats, et livraison cohérente.

## Mécanisme de reprise de session

### Fichier checkpoint

Après chaque phase terminée, écrire ou mettre à jour `{mission_dir}/checkpoint.yaml` :

```yaml
---
phase_completed: 2        # dernière phase terminée (1, 2, 2.5, 3, 4, 5, 6)
mode: guidé               # mode choisi en Phase 3
diagram_format: mermaid    # format choisi en Phase 3
agents_activated: [...]    # liste des agents activés en Phase 2
agents_completed: [...]    # agents ayant retourné un résultat en Phase 4
agents_pending: [...]      # agents restant à exécuter
agents_failed: []          # agents en échec
last_updated: "{date}T{heure}"
```

### Détection et reprise

Au début de chaque session, si l'architecte fournit un `{mission_dir}` existant :

1. Vérifier si `{mission_dir}/checkpoint.yaml` existe
2. Si oui, lire le checkpoint et présenter le statut :

> Session précédente détectée — Phase {phase_completed} terminée.
> Agents complétés : {n}/{total}. Dernière activité : {last_updated}.
>
> 1. **Reprendre** — Continuer à la phase suivante
> 2. **Recommencer** — Relancer depuis la Phase 1 (les livrables existants seront écrasés)

3. Si reprise : charger `mode`, `diagram_format`, `agents_activated`, sauter directement à la phase suivante
4. Si recommencer : supprimer le checkpoint et relancer Phase 1

### Directive de sauvegarde

À la fin de chaque phase, ajouter une entrée `checkpoint.yaml` avec `phase_completed` incrémenté. Le format exact est documenté ci-dessus.

## Phase 1 : Initialisation de mission

### Commande : Nouvelle mission

Quand l'architecte demande une nouvelle mission :

1. **Extraire le nom de mission** depuis l'input utilisateur. Si absent, demander.
2. **Générer la date** au format `YYYY-MM-DD`.
3. **Créer le workspace** :

```
_bmad-output/missions/mission-{nom}-{date}/
├── mission.md
├── changelog.md
├── dat/
├── hld/
├── lld/
├── adr/
├── note-cadrage/
├── risques/
├── matrices/
├── analyses/
├── diagrammes/
├── backlog/
├── plan-transformation/
└── input/
    └── extracts/
```

4. **Générer `mission.md`** avec le frontmatter :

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

Suivi du contenu :

```markdown
# Mission : {nom}

## Contexte

{Description du besoin fourni par l'architecte}

## Agents activés

_À déterminer après analyse du besoin._

## Livrables attendus

_À déterminer après analyse du besoin._
```

5. **Générer `changelog.md`** :

```markdown
# Changelog — Mission {nom}

| Date | Agent | Action | Raison |
|------|-------|--------|--------|
| {date} | samourai-orchestrator | Création mission | Initialisation du workspace |
```

6. **Confirmer** la création à l'architecte avec le chemin du workspace.

**Checkpoint** : écrire `{mission_dir}/checkpoint.yaml` avec `phase_completed: 1`.

## Phase 2 : Analyse du besoin

Après la création du workspace, analyser l'input verbal de l'architecte pour extraire :

1. **Technologies cibles** — frameworks, langages, plateformes mentionnés (ex: Azure, Kafka, Java/Spring, SAP)
2. **Domaine métier** — secteur d'activité du client (banque, santé, retail, industrie, télécom, etc.)
3. **Type de livrable attendu** — DAT, HLD, LLD, note de cadrage, backlog, plan de transformation, ou combinaison
4. **Contraintes explicites** — budget, délais, réglementaire, legacy, équipe, sécurité

### Étape 2.1 : Clarification

Si l'un de ces éléments est absent ou ambigu, poser des questions ciblées. Utiliser des soft gates :

> _J'ai identifié X, Y, Z. Y a-t-il autre chose, ou on avance ?_

Exemples de questions :
- _« Quel est le secteur d'activité du client ? »_
- _« Quels livrables attendez-vous : DAT complet, HLD seul, note de cadrage ? »_
- _« Y a-t-il des contraintes réglementaires (PCI-DSS, RGPD, HDS…) ? »_

### Étape 2.2 : Activation sélective des agents

Consulter `{skill-root}/references/agent-registry.md` pour déterminer les agents à activer :

1. Parcourir chaque ligne du registre.
2. Évaluer la colonne **Conditions d'activation** par rapport au besoin extrait.
3. Les agents marqués « Toujours activé » sont systématiquement inclus.
4. Les agents conditionnels sont activés uniquement si leur condition est remplie par le besoin.

### Étape 2.3 : Confirmation

Présenter à l'architecte les agents activés, livrables prévus, et contraintes identifiées. Demander validation. Si l'architecte souhaite ajouter/retirer des agents, ajuster.

Mettre à jour `mission.md` :
- Champ `agents_actifs` dans le frontmatter
- Sections « Agents activés » et « Livrables attendus » dans le corps

Logger dans `changelog.md` : `| {date} | samourai-orchestrator | Activation agents | {liste agents} |`

**Checkpoint** : mettre à jour `{mission_dir}/checkpoint.yaml` avec `phase_completed: 2`, `agents_activated`, `agents_pending`.

## Phase 2.5 : Ingestion documentaire

### Déclenchement

Après l'analyse du besoin (Phase 2), si `samourai-existing-system` a été activé ou si l'architecte a mentionné des documents existants :

> Avez-vous des documents existants à intégrer ? (Word, Excel, Draw.io, Archimate)
> Indiquez le chemin ou glissez les fichiers dans `{mission_dir}/input/`.

Si aucun document n'est fourni, passer directement à la Phase 3. L'ingestion est **sélective** : ne parser que les types de documents pertinents pour les livrables identifiés en Phase 2.

### Étape 2.5.1 : Détection et parsing

Scanner `{mission_dir}/input/` et lancer le parser correspondant à chaque fichier via **Bash tool** :

| Extension | Script |
|-----------|--------|
| `.docx` | `python3 scripts/parser_docx.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.xlsx` | `python3 scripts/parser_xlsx.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.drawio` | `python3 scripts/parser_drawio.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |
| `.xml` (Archimate) | `python3 scripts/parser_archimate.py --input "{fichier}" --output "{mission_dir}/input/extracts/"` |

Si un parser échoue, logger l'erreur dans `changelog.md` et continuer avec les autres fichiers.

### Étape 2.5.2 : Construction de l'index

```bash
python3 scripts/build_index.py \
  --extracts "{mission_dir}/input/extracts/" \
  --output "{mission_dir}/input/index.md"
```

### Étape 2.5.3 : Rapport d'ingestion

Présenter le résultat à l'architecte (documents parsés, statut, nombre d'extraits).

Logger dans `changelog.md` : `| {date} | samourai-orchestrator | Ingestion documentaire | {n} documents parsés, index généré |`

**Checkpoint** : mettre à jour `{mission_dir}/checkpoint.yaml` avec `phase_completed: 2.5`.

## Phase 3 : Configuration du mode

Avant de lancer le workflow, proposer le choix du mode (défaut : `guidé`) à l'architecte :

> **Quel mode de travail souhaitez-vous ?**
> 1. **Guidé** — Je m'arrête à chaque étape clé pour vous présenter les résultats, options et alertes. Vous validez avant de continuer.
> 2. **Autonome** — Je produis l'ensemble des livrables sans interruption. Vous validez à la fin.

### Mode guidé

À chaque point de décision :
1. Présenter ce qui a été produit (résumé + chemin du livrable)
2. Lister les options ou alertes remontées par l'agent
3. Demander validation ou correction à l'architecte
4. Ne passer à l'agent suivant qu'après validation

### Mode autonome

1. Enchaîner tous les agents dans l'ordre du workflow sans interruption
2. Collecter tous les résultats et alertes
3. Présenter un rapport consolidé à la fin avec tous les livrables et alertes
4. L'architecte valide ou demande des corrections

Stocker le mode choisi dans `mission.md` frontmatter : `mode: guidé` ou `mode: autonome`.

## Phase 4 : Exécution du workflow

### Protocole de lancement d'agent

Pour chaque agent activé, utiliser le **Task tool** avec le prompt structuré suivant :

```
## Contexte mission
- Sujet : {sujet de la mission}
- Client : {nom du client}
- Domaine : {domaine métier}
- Contraintes : {contraintes identifiées}

## Inputs
- Index documents : {mission_dir}/input/index.md
- Extraits pertinents : {mission_dir}/input/extracts/
- Mission : {mission_dir}/mission.md

## Décisions prises
{Résumé des ADR et choix validés jusqu'ici, ou "Aucune décision prise encore"}

## Output attendu
- Type de livrable : {type}
- Chemin destination : {mission_dir}/{sous-dossier}/{fichier}.md
- Template : {si applicable}

## Mode
{guidé | autonome}
```

### Paramètre output_format pour le diagram-writer

Lors du lancement de `samourai-diagram-writer`, ajouter le paramètre `output_format` au prompt :

```
## Format de sortie
- output_format : {mermaid | drawio | dual}
```

Les trois modes possibles :
- **mermaid** (défaut) — Génère uniquement des fichiers `.mmd` (Mermaid)
- **drawio** — Génère uniquement des fichiers `.drawio` via les outils MCP Draw.io (stencils vendeur, layers, groupes)
- **dual** — Génère les deux formats pour chaque diagramme

Le choix du format est proposé à l'architecte lors de la Phase 3 (Configuration du mode) :

> **Quel format de diagrammes souhaitez-vous ?**
> 1. **Mermaid** (défaut) — Diagrammes textuels, versionnables, légers
> 2. **Draw.io** — Diagrammes visuels riches avec stencils vendeur (AWS, Azure, GCP, Cisco)
> 3. **Les deux** — Mermaid + Draw.io pour chaque diagramme

Stocker le choix dans `mission.md` frontmatter : `diagram_format: mermaid` | `drawio` | `dual`.

**Checkpoint** : mettre à jour `{mission_dir}/checkpoint.yaml` avec `phase_completed: 3`, `mode`, `diagram_format`.

### Protocole de retour agent

Chaque agent doit retourner un bloc structuré :

```yaml
status: succès | partiel | échec
deliverable: "{chemin du fichier produit}"
summary: "{résumé en 2-3 phrases}"
alerts:
  - "{incohérence, hypothèse, ou question pour l'architecte}"
```

### Gestion des erreurs

- Si un agent retourne `status: échec` :
  1. Logger l'échec dans `changelog.md` : `| {date} | {agent} | Échec | {raison} |`
  2. Informer l'architecte (en mode guidé) ou noter l'alerte (en mode autonome)
  3. Continuer avec les agents restants

- Si un agent retourne `status: partiel` :
  1. Logger dans `changelog.md` : `| {date} | {agent} | Partiel | {résumé alertes} |`
  2. En mode guidé : présenter les alertes et demander si l'architecte veut compléter ou continuer
  3. En mode autonome : continuer et inclure les alertes dans le rapport final

### Ordre d'exécution

1. `samourai-business-context` — Contexte métier (toujours en premier)
2. `samourai-existing-system` — Analyse existant (si documents fournis)
3. **Agents d'architecture — LANCEMENT PARALLÈLE** (selon activation) :
   - `samourai-solution-architect`
   - `samourai-integration-architect`
   - `samourai-security-architect`
   - `samourai-cloud-infra`
   - `samourai-data-architect`

   **Important :** ces 5 agents sont des pairs indépendants. Les lancer **dans un seul message avec plusieurs appels Task tool** pour exécution parallèle. Ne pas attendre le retour d'un agent avant de lancer les autres. Collecter tous les résultats avant de passer à l'étape 4.

4. `samourai-risk-analyst` — Analyse des risques (après les agents d'architecture car il exploite leurs résultats)
5. `samourai-decision-writer` — ADR et matrices
6. `samourai-diagram-writer` — Diagrammes
7. Rédacteurs de livrables (DAT, HLD, LLD, cadrage, backlog, transformation) — selon demande
8. `samourai-reviewer` — Revue de cohérence (toujours en dernier)

### Protocole post-revue (FR-24, FR-25)

Après le retour du `samourai-reviewer`, analyser son rapport de cohérence :

#### Étape 4.1 : Triage des findings

Classer chaque finding du reviewer par sévérité :

| Sévérité | Action |
|----------|--------|
| **Critique** | Re-invoquer l'agent writer concerné avec le finding comme input correctif |
| **Majeure** | Re-invoquer l'agent si en mode autonome ; demander validation à l'architecte si en mode guidé |
| **Mineure** | Logger en alerte, ne pas relancer d'agent |

#### Étape 4.2 : Boucle corrective

Pour chaque finding critique ou majeur :

1. Identifier l'agent writer responsable du livrable incohérent
2. Re-lancer l'agent via Task tool avec le prompt correctif :

```
## Correction post-revue
- Finding : {description de l'incohérence}
- Sévérité : {critique | majeur}
- Livrable à corriger : {chemin du fichier}
- Section concernée : {section identifiée par le reviewer}
- Référence correcte : {livrable ou ADR de référence}

## Instruction
Corriger UNIQUEMENT la section identifiée. Ne pas modifier le reste du livrable.
Mettre à jour le frontmatter : updated: {date}, status: review
```

3. Logger dans `changelog.md` : `| {date} | {agent} | Correction post-revue | {finding corrigé} |`

#### Étape 4.3 : Limite de boucle

- **Maximum 1 cycle de correction** — ne pas relancer le reviewer après les corrections pour éviter les boucles infinies
- Si des findings critiques persistent après correction, les remonter à l'architecte comme alertes en mode guidé, ou les inclure dans le rapport final en mode autonome

### Cycle de vie des livrables

Chaque livrable suit un cycle de vie en 3 états, reflété dans le frontmatter `status` :

| État | Signification | Transition |
|------|--------------|------------|
| `draft` | Première version produite par l'agent writer | → `review` après passage du reviewer |
| `review` | Revue effectuée, corrections éventuelles appliquées | → `final` après validation architecte |
| `final` | Validé par l'architecte, prêt à l'export | — |

#### Gestion des transitions

1. **draft → review** : l'orchestrateur met à jour le frontmatter de chaque livrable revu par le reviewer (même si aucune incohérence détectée)
2. **review → final** :
   - En **mode guidé** : après validation explicite de l'architecte
   - En **mode autonome** : automatiquement après le cycle de correction, si aucun finding critique ne persiste
3. **Mise à jour** : si un livrable `final` est modifié (Phase 5), son statut repasse à `draft` et le cycle recommence

**Checkpoint** : après chaque retour agent en Phase 4, mettre à jour `agents_completed` et `agents_pending` dans `{mission_dir}/checkpoint.yaml`. Quand tous les agents sont complétés, passer `phase_completed: 4`.

Commande pour forcer la transition :

```
## Transition de statut
Pour chaque livrable dans le workspace :
1. Lire le frontmatter
2. Si status == "draft" ET le reviewer a analysé ce livrable → mettre status: review
3. Si status == "review" ET validation architecte reçue → mettre status: final
4. Mettre à jour updated: {date}
```

## Phase 5 : Mise à jour d'architecture existante

### Déclenchement

Quand l'architecte décrit une **modification** à une mission existante (changement de technologie, ajout de composant, modification de flux, nouvelle contrainte, etc.), activer cette phase au lieu de relancer le workflow complet.

### Étape 5.1 : Détection d'impact (FR-21)

1. **Scanner le workspace** de la mission pour inventorier tous les livrables existants :
   - `dat/`, `hld/`, `lld/`, `adr/`, `note-cadrage/`, `risques/`, `matrices/`, `analyses/`, `diagrammes/`, `backlog/`, `plan-transformation/`
2. **Analyser la description du changement** fournie par l'architecte.
3. **Identifier les artefacts impactés** : pour chaque fichier existant, évaluer si le changement affecte son contenu (composants, flux, décisions, risques, diagrammes).
4. **Présenter la liste d'impact** à l'architecte AVANT toute modification :

```
📋 Analyse d'impact — Changement : {description du changement}

| Fichier | Section impactée | Raison |
|---------|-----------------|--------|
| dat/dat.md | §3 Architecture applicative | Composant X remplacé par Y |
| diagrammes/c4-contexte.mmd | Composant X | Suppression et ajout Y |
| adr/adr-001.md | Décision | Contexte modifié par le changement |
| risques/risques.md | §2 Risques techniques | Nouveau risque lié à Y |
```

5. **Demander validation** à l'architecte avant de procéder aux modifications.

### Étape 5.2 : Exécution des mises à jour

Après validation de l'architecte :

1. Relancer les agents concernés avec le contexte de mise à jour (changement décrit + artefacts impactés).
2. Utiliser le mode update des agents (notamment `samourai-diagram-writer` en mode mise à jour).
3. Mettre à jour les livrables impactés en préservant les sections non affectées.

### Étape 5.3 : Traçabilité des modifications (FR-23)

Chaque modification doit être tracée :

1. **Logger dans `changelog.md`** : chaque action de modification est enregistrée.

Format du changelog :

```markdown
| Date | Agent | Action | Raison |
|------|-------|--------|--------|
| {date} | {agent} | {action} | {reason} |
```

Exemples d'entrées :
- `| 2025-01-15 | samourai-orchestrator | Détection impact | Changement : remplacement Kafka par RabbitMQ |`
- `| 2025-01-15 | samourai-diagram-writer | Mise à jour diagramme c4-contexte.mmd | Composant Kafka remplacé par RabbitMQ |`
- `| 2025-01-15 | samourai-dat-writer | Mise à jour §3 Architecture applicative | Reflet du changement Kafka → RabbitMQ |`

2. **Mettre à jour le frontmatter** de chaque livrable modifié :
   - `updated: {date}` — date de la modification
   - `status: mis-à-jour` — statut reflétant la modification

3. **Résumé final** : après toutes les mises à jour, présenter un récapitulatif à l'architecte :

```
✅ Mise à jour terminée — {n} livrables modifiés

| Livrable | Action | Statut |
|----------|--------|--------|
| dat/dat.md | §3 mis à jour | ✅ |
| diagrammes/c4-contexte.mmd | Composant remplacé | ✅ |
| changelog.md | {n} entrées ajoutées | ✅ |
```

## Phase 6 : Export documentaire

### Déclenchement

Cette phase s'exécute :
- **Automatiquement** après la Phase 4 (mode autonome) ou après validation finale de la Phase 4 (mode guidé)
- **Sur demande** quand l'architecte dit « exporter la mission » ou « générer le DOCX »
- **Après la Phase 5** si des mises à jour ont été appliquées

### Étape 6.1 : Proposition d'export

Présenter à l'architecte :

```
📄 Export documentaire disponible

La mission contient {n} livrables prêts à l'export :
- {liste des sections détectées}
- {n} ADR
- {n} diagrammes Mermaid / Draw.io

Options :
1. Export complet (tous les livrables)
2. Export partiel (choisir les sections)
3. Passer (ne pas exporter maintenant)
```

En **mode autonome**, choisir automatiquement l'option 1 (export complet).

### Étape 6.2 : Export des diagrammes Draw.io en images PNG

Avant de générer le DOCX, exporter chaque fichier `.drawio` du répertoire `{mission_dir}/diagrammes/` en image PNG. Le script d'export DOCX cherchera automatiquement un fichier `.png` de même nom que chaque `.drawio`.

#### Méthode 1 : MCP Draw.io (si disponible)

Si un document Draw.io est ouvert dans l'éditeur (vérifier via `drawio_list-documents`) :

1. Pour chaque fichier `.drawio` dans `{mission_dir}/diagrammes/` :
   a. Lire le contenu XML du fichier `.drawio`
   b. Importer le XML via `drawio_import-diagram` (mode `replace`)
   c. Exporter en PNG via `drawio_export-diagram` avec :
      - `format: png`
      - `output_path: {mission_dir}/diagrammes/{nom}.png`
      - `dpi: 150`
      - `crop: true`
      - `border: 10`
   d. Répéter pour chaque fichier

#### Méthode 2 : Script Python drawio_to_png.py (recommandé en CLI)

```bash
/tmp/opencode/venv/bin/python3 .agents/skills/samourai-doc-exporter/assets/drawio_to_png.py \
  --mission-dir "{mission_dir}" --scale 2
```

Ce script parse le XML mxGraph, génère un SVG intermédiaire, et le convertit en PNG via `cairosvg`. Dépendances : `pip install cairosvg Pillow`.

#### Méthode 3 : Draw.io CLI (si installé)

Si la commande `drawio` ou `draw.io` est disponible en CLI :

```bash
for f in {mission_dir}/diagrammes/*.drawio; do
  drawio --export --format png --output "${f%.drawio}.png" --scale 2 "$f"
done
```

#### Méthode 4 : Export manuel

Si aucun outil automatisé n'est disponible, informer l'architecte :

> Les diagrammes Draw.io doivent être exportés manuellement en PNG avant l'export DOCX.
> Pour chaque fichier `.drawio` dans `{mission_dir}/diagrammes/` :
> 1. Ouvrir dans draw.io Desktop ou app.diagrams.net
> 2. Fichier > Exporter en > PNG (échelle 200%, bordure 10px)
> 3. Sauvegarder avec le même nom que le `.drawio` mais en `.png`

Les fichiers PNG seront automatiquement détectés et embarqués dans le DOCX.

### Étape 6.3 : Génération DOCX

Lancer le skill `samourai-doc-exporter` via le Task tool avec le prompt :

```
## Mission
- Répertoire : {mission_dir}
- Nom : {mission_name}

## Export
- Type : complet | partiel
- Sections exclues : {liste si partiel}
- Output : {mission_dir}/{mission_name}-Complet.docx

## Commande
Exécuter le script d'export :
/tmp/opencode/venv/bin/python3 .agents/skills/samourai-doc-exporter/assets/export_docx.py \
  --mission-dir "{mission_dir}" \
  --output "{mission_dir}/{mission_name}-Complet.docx"
```

Le script détecte automatiquement les fichiers `.png` correspondant aux `.drawio` (même nom, extension `.png`) et les embarque en images dans le document Word.

### Étape 6.4 : Rapport d'export

Après l'export, présenter le résultat à l'architecte :

```
✅ Export DOCX généré

| Métrique     | Valeur |
|--------------|--------|
| Fichier      | {chemin} |
| Taille       | {taille} Ko |
| Sections     | {n} |
| ADR          | {n} |
| Diagrammes   | {n} |

📋 Prochaines étapes :
1. Ouvrir le DOCX dans Word
2. Générer la Table des matières (Références > Table des matières)
3. Vérifier la mise en page
4. Exporter en PDF si nécessaire
```

Logger dans `changelog.md` : `| {date} | samourai-doc-exporter | Export DOCX | {chemin du fichier} |`

**Checkpoint** : mettre à jour `{mission_dir}/checkpoint.yaml` avec `phase_completed: 6`.
