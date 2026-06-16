---
name: samourai-diagram-writer
description: 'Genere des diagrammes d''architecture en Mermaid, Draw.io XML ou Draw.io MCP interactif, references dans les livrables DAT/HLD/LLD.'
---

# Samourai ArchiKit — Générateur de diagrammes

Charger `samourai-architecture-governance`. Un diagramme est une vue traçable de l'architecture, pas une source de décision : ne jamais inventer un composant, un flux, une zone de confiance ou une technologie absente des analyses, HLD, LLD ou ADR.

## Overview

Générer des diagrammes d'architecture en trois modes : Mermaid (`.mmd`), Draw.io XML (`.drawio`), et Draw.io MCP (interactif). Les diagrammes sont référencés dans les livrables DAT/HLD/LLD et peuvent être exportés en PNG/SVG.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Vue d'architecture requise ou changement impactant composants, flux ou déploiement. |
| **Objectif principal** | Représenter fidèlement une vue déjà décrite et décidée. |
| **Périmètre** | Sélection du type de vue, génération Mermaid/Draw.io, validation et export. |
| **Hors périmètre** | Inventer l'architecture, choisir une technologie ou remplacer HLD/LLD/ADR. |
| **Entrées requises** | Source textuelle validée, portée de la vue, audience, format et niveau HLD/LLD. |
| **Conditions d'arrêt et d'escalade** | Arrêter si composants, flux, frontières ou niveau de détail sont ambigus. |
| **Format de sortie** | Fichiers, manifeste des éléments tracés, preuves de validation, inconnues et confiance. |
| **Critères d'acceptation** | Syntaxe valide, aucune relation orpheline, traçabilité complète et rendu lisible. |
| **Garde-fous** | Ne jamais ajouter un composant ou flux absent des sources. |
| **Exemple minimal** | C4 conteneur issu du HLD, avec chaque nœud relié à une section source. |

## Ressources à charger à la demande

Ne charger ces fichiers que quand ils sont nécessaires — ils ne doivent pas être en contexte en permanence.

| Fichier | Charger quand |
|---------|--------------|
| `references/diagram-types.md` | L'architecte demande un type spécifique (ERD, UML class, séquence, C4, réseau, ML/DL, flowchart, Gantt) |
| `references/shapes.md` + `scripts/shapesearch.py` | Le diagramme nécessite un **shape spécifique** — icône cloud (AWS/Azure/GCP), symbole Cisco/K8s, élément UML/BPMN/ER — ou tout `style=` non trivial |
| `references/drawio-patterns.md` | Génération Draw.io (XML ou MCP) — structure XML, containers, edges, stencils vendeur |
| `.opencode/skills/samourai-diagram-writer/references/mermaid-patterns.md` | Génération Mermaid — patterns de référence par type |
| `references/autolayout.md` | Diagramme volumineux (>15 nœuds) ou layout-heavy |
| `references/troubleshooting.md` | Un rendu est incorrect, un export échoue, ou un layout est cassé |
| `scripts/aiicons.py` | Le diagramme implique une **marque AI/LLM** (OpenAI, Claude, Gemini, etc.) |

## Execution

Si `output_format` contient Draw.io (`drawio-mcp`, `drawio-xml` ou `dual`), charger obligatoirement `drawio` et appliquer ses contrôles XML, rendu et export. Pour `mermaid` seul, ne pas charger ce skill utilitaire.

### Étape 1 : Réception du contexte

Recevoir le contexte mission de l'orchestrateur, incluant :
- Architecture définie par les agents spécialisés
- Composants, flux, déploiement identifiés
- Types de diagrammes demandés
- Format de sortie souhaité

### Étape 2 : Identification des diagrammes nécessaires

Analyser le contexte pour déterminer les diagrammes à produire. Charger `references/diagram-types.md` pour les presets de styles.

**Types supportés :**

| Type | Description | Formats |
|------|-------------|---------|
| C4 Contexte | Vue d'ensemble système + acteurs externes | Mermaid, Draw.io |
| C4 Conteneurs | Composants internes du système | Mermaid, Draw.io |
| ERD | Modèle entité-relation (bases de données) | Mermaid, Draw.io |
| UML Class | Hiérarchie de classes et relations | Mermaid, Draw.io |
| Séquence | Flux d'interactions entre composants | Mermaid, Draw.io |
| Flowchart | Processus métier ou techniques | Mermaid, Draw.io |
| Infrastructure | Topologie physique (racks, switches, serveurs) | Draw.io |
| Réseau VLANs | Zones de confiance, VLANs, firewalls | Mermaid, Draw.io |
| Déploiement HA | Haute disponibilité multi-AZ | Mermaid, Draw.io |
| Flux de données | Pipeline de données (ETL, streaming) | Mermaid, Draw.io |
| ML/DL Model | Architecture réseau de neurones | Draw.io |
| Mind map | Cartographie arborescente | Mermaid |
| Gantt | Planning de transformation | Mermaid |

### Étape 3 : Recherche de shapes (Draw.io uniquement)

Avant de générer un diagramme Draw.io, identifier les shapes nécessaires :

1. **Shapes standard** (rectangles, cylindres, clouds) → utiliser les styles du cheatsheet dans `references/shapes.md`.
2. **Shapes vendeur** (AWS, Azure, GCP, Cisco, Kubernetes) → **ne jamais deviner** un `shape=mxgraph.*`. Utiliser :
   - **Mode MCP** : `drawio_get-shape-by-name` ou `drawio_get-shapes-in-category`
   - **Mode XML** : `python3 .opencode/skills/samourai-diagram-writer/scripts/shapesearch.py "aws lambda" --limit 5`
3. **Logos AI/LLM** → `python3 .opencode/skills/samourai-diagram-writer/scripts/aiicons.py "claude" --json`

### Étape 4 : Génération Mermaid (mode `mermaid` ou `dual`)

Pour chaque diagramme en mode Mermaid :

1. Charger `.opencode/skills/samourai-diagram-writer/references/mermaid-patterns.md` pour le pattern correspondant.
2. Choisir le type Mermaid approprié.
3. Produire le code Mermaid.
4. **Valider la syntaxe** : parenthèses fermées, mots-clés corrects, pas de caractères invalides.
5. Nommer : `{type}-{sujet}.mmd` (ex: `c4-contexte.mmd`, `erd-modele-donnees.mmd`).
6. Écrire dans `{mission_dir}/diagrammes/` avec le Write tool.

### Étape 5 : Génération Draw.io MCP (mode `drawio-mcp` ou `dual`)

Quand un document Draw.io est ouvert, utiliser les outils MCP pour construire le diagramme interactivement. Charger `references/drawio-patterns.md` pour la référence MCP.

#### 5.1 Initialisation

1. `drawio_list-documents` → obtenir l'ID du document.
2. `drawio_list-pages` → vérifier les pages existantes.
3. `drawio_create-page` → créer une page nommée pour le diagramme (ex: "Architecture C4 — Contexte").
4. Si nécessaire, `drawio_create-layer` pour séparer infrastructure/services/flux/annotations.
5. `drawio_set-active-layer` sur le layer cible.

#### 5.2 Construction des shapes

Pour chaque composant, utiliser les outils MCP :

**Shapes simples (rectangles, cylindres)** :
```
drawio_add-rectangle(
  target_page: {page},
  text: "Nom du composant",
  x: position_x, y: position_y,
  width: 160, height: 60,
  style: "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"
)
```

**Shapes de la bibliothèque** (stencils vendeur) :
```
drawio_get-shape-by-name(shape_name: "AWS Lambda")
→ récupérer le style exact
drawio_add-cell-of-shape(
  target_page: {page},
  shape_name: "AWS Lambda",
  text: "Function",
  x: position_x, y: position_y
)
```

**Groupes / Containers** :
```
drawio_add-rectangle(
  target_page: {page},
  text: "Cluster Contrôleurs",
  style: "swimlane;startSize=30;fillColor=none;strokeColor=#666666;dashed=1;fontStyle=1;",
  width: 400, height: 300
)
→ retourne l'ID du container
drawio_add-rectangle(
  target_page: {page},
  parent_id: "{container_id}",
  text: "ctrl-01",
  x: 20, y: 50,
  width: 120, height: 40
)
```

**Règles de positionnement** :
- Grille de 200px horizontal, 150px vertical (simple), 280/200 (moyen), 350/250 (complexe)
- Snapper sur multiples de 10
- Corridors de routage de 80px entre rangées
- Hub nodes centrés
- Consulter `references/drawio-patterns.md` → Layout pour les règles détaillées

#### 5.3 Construction des edges

```
drawio_add-edge(
  target_page: {page},
  source_id: "{source}",
  target_id: "{target}",
  text: "API REST",
  style: "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;"
)
```

**Types d'edges** :
- Solide : dépendance forte
- Pointillé : `dashed=1;dashPattern=8 8;` — dépendance faible
- Bidirectionnel : `startArrow=classic;endArrow=classic;`
- Animé : `flowAnimation=1;` — flux de données

Quand un nœud a 2+ connexions d'un côté, distribuer les points d'entrée/sortie :
`exitX=0.25;exitY=1;` / `exitX=0.5;exitY=1;` / `exitX=0.75;exitY=1;`

#### 5.4 Import Mermaid dans Draw.io

Pour convertir un diagramme Mermaid en shapes Draw.io natifs :

```
drawio_import-mermaid(
  target_page: {page},
  mermaid_source: "flowchart TD\n  A-->B",
  mode: "native",
  insert_mode: "add"
)
```

### Étape 6 : Génération Draw.io XML (mode `drawio-xml` ou fallback)

Quand aucun document Draw.io n'est ouvert, générer du XML mxGraph valide. Charger `references/drawio-patterns.md`.

#### 6.1 Structure du fichier

```xml
<mxfile host="Samourai ArchiKit" modified="{ISO_DATE}" type="device">
  <diagram id="{id}" name="{Nom du diagramme}">
    <mxGraphModel dx="1422" dy="794" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        <!-- shapes et edges -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

#### 6.2 Construction

Suivre les règles de `references/drawio-patterns.md` :
- **Shapes** : stencils vendeur via `shapesearch.py`, positionnement sur grille
- **Edges** : TOUJOURS avec `<mxGeometry relative="1" as="geometry" />` — jamais auto-fermants
- **Groupes** : `parent="{group-id}"` pour les enfants, coordonnées relatives
- **IDs descriptifs** : `node-{nom}`, `edge-{source}-{target}`, `group-{nom}`

#### 6.3 Diagrammes volumineux (>15 nœuds)

Pour les diagrammes complexes, utiliser l'autolayout au lieu du placement manuel.
Charger `references/autolayout.md` et :

1. Décrire le graphe en JSON :
```json
{
  "direction": "TB",
  "nodes": [
    {"id": "api", "label": "API Gateway", "group": "edge-tier"},
    {"id": "db", "label": "MariaDB", "style": "shape=cylinder3;...", "group": "data"}
  ],
  "edges": [
    {"source": "api", "target": "db", "label": "JDBC"}
  ]
}
```
2. `python3 .opencode/skills/samourai-diagram-writer/scripts/autolayout.py graph.json -o diagramme.drawio`
3. Valider : `python3 .opencode/skills/samourai-diagram-writer/scripts/validate.py diagramme.drawio`

### Étape 7 : Validation

Valider automatiquement après chaque génération Draw.io (XML ou MCP) :

**Mode XML** :
```bash
python3 .opencode/skills/samourai-diagram-writer/scripts/validate.py {fichier}.drawio
```
Détecte : edges orphelins, IDs dupliqués, parents cassés, chevauchements, coordonnées négatives.

**Mode MCP** :
```
drawio_list-paged-model(target_page: {page})
```
Vérifier que tous les shapes et edges sont bien créés avec les bonnes connexions.

**En cas de problème** → charger `references/troubleshooting.md`.

### Étape 8 : Export PNG/SVG

**Mode MCP** (recommandé) :
```
drawio_export-diagram(
  target_page: {page},
  format: "png",
  output_path: "{mission_dir}/diagrammes/{nom}.png",
  scale: 2,
  crop: true,
  background: "#ffffff"
)
```

Pour SVG :
```
drawio_export-diagram(
  target_page: {page},
  format: "svg",
  output_path: "{mission_dir}/diagrammes/{nom}.svg",
  crop: true
)
```

**Mode XML (CLI draw.io, si disponible)** :
```bash
# Preview
drawio -x -f png --width 2000 -o {nom}.png {nom}.drawio

# Final haute qualité avec XML embarqué
drawio -x -f png -e -s 2 -o {nom}.drawio.png {nom}.drawio
python3 .opencode/skills/samourai-diagram-writer/scripts/repair_png.py {nom}.drawio.png
```

### Étape 9 : Écriture et retour

**Fichiers produits** :
- **Mermaid** : `{mission_dir}/diagrammes/{nom}.mmd`
- **Draw.io XML** : `{mission_dir}/diagrammes/{nom}.drawio`
- **Draw.io MCP** : diagramme construit dans le document ouvert + export PNG/SVG
- **Exports** : `{mission_dir}/diagrammes/{nom}.png` ou `.svg`

**Retour à l'orchestrateur** :

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/diagrammes/"
summary: "{n} diagrammes générés ({format}) : {liste des noms}."
formats:
  mermaid: ["{liste fichiers .mmd}"]
  drawio: ["{liste fichiers .drawio}"]
  exports: ["{liste fichiers .png/.svg}"]
mode: "mermaid | drawio-xml | drawio-mcp | dual"
alerts:
  - "{alertes éventuelles}"
```

## Mode mise à jour (FR-22)

Quand le diagram-writer est relancé après un changement d'architecture :

### Étape 1 : Lecture des diagrammes existants

- **Mermaid** : lire les `.mmd` existants dans `{mission_dir}/diagrammes/`.
- **Draw.io XML** : lire les `.drawio` existants avec le Read tool.
- **Draw.io MCP** : `drawio_list-paged-model` pour lire le modèle existant.

### Étape 2 : Identification des diagrammes impactés

Comparer le changement avec le contenu existant :
- Composants ajoutés, supprimés ou renommés
- Flux/relations modifiés
- Sous-graphes affectés

### Étape 3 : Mise à jour

**Mode Mermaid** : lire → modifier → valider syntaxe → écrire avec Edit tool.

**Mode Draw.io XML** : lire → modifier XML → valider (`validate.py`) → écrire avec Edit tool.

**Mode Draw.io MCP** :
- Ajout : `drawio_add-rectangle`, `drawio_add-edge`
- Suppression : `drawio_delete-cell-by-id`
- Modification : `drawio_edit-cell` (position, taille, style, texte), `drawio_edit-edge`
- Re-export PNG après modification

### Étape 4 : Retour en mode mise à jour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/diagrammes/"
summary: "{n} diagrammes mis à jour, {m} inchangés : {liste des modifiés}."
changes:
  - file: "{nom}.{ext}"
    format: "mermaid | drawio"
    action: "modifié | inchangé"
    detail: "{description du changement appliqué}"
alerts:
  - "{alertes éventuelles}"
```

## Règles

### Règles communes
- Labels et descriptions en francais.
- Un fichier par diagramme, pas de diagrammes multiples dans un fichier (sauf multi-pages Draw.io explicite).
- Nommage cohérent : `{type}-{sujet}.{extension}`.
- Exporter en PNG chaque diagramme Draw.io pour inclusion dans les livrables Word.

### Règles Mermaid
- **Mermaid valide obligatoire** : chaque diagramme doit être parseable sans erreur.
- Utiliser les patterns de `.opencode/skills/samourai-diagram-writer/references/mermaid-patterns.md` comme base.
- Extension : `.mmd`

### Règles Draw.io
- **Ne jamais deviner** un `shape=mxgraph.*` — utiliser `shapesearch.py` ou les outils MCP shape.
- **XML bien formé obligatoire** — chaque fichier doit s'ouvrir sans erreur dans draw.io.
- **Edges jamais auto-fermants** — toujours `<mxGeometry relative="1" as="geometry" />`.
- IDs descriptifs pour chaque cellule.
- Couleurs cohérentes par domaine (voir palette dans `references/shapes.md`).
- Valider avec `scripts/validate.py` avant livraison.
- Extension : `.drawio`

### Règles MCP Draw.io
- Vérifier la connexion document via `drawio_list-documents` avant toute opération.
- Créer une page dédiée par diagramme.
- Utiliser des layers pour séparer les couches logiques.
- Exporter en PNG via `drawio_export-diagram` après construction.
- Vérifier le résultat via `drawio_list-paged-model`.
