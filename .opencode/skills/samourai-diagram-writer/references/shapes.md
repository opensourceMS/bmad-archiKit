# Vocabulaire de shapes & recherche

Lire ce fichier quand un diagramme nécessite un **shape spécifique** — une icône cloud (AWS/Azure/GCP), un symbole réseau/Cisco/Kubernetes, un élément UML/BPMN/ER — ou quand on hésite sur un `style=`.

## Deux méthodes pour obtenir un style

1. **Recherche dans l'index officiel** (`scripts/shapesearch.py`) — 10 446 shapes réels du catalogue Draw.io avec `style`, `w`, `h` exacts. **Toujours préférer un style recherché à un `shape=mxgraph.*` deviné** — un nom de stencil incorrect rend une boîte vide.
2. **Le cheatsheet ci-dessous** — shapes courants dont les styles sont courts et stables.

## Recherche de shapes

```bash
python3 {skill-root}/scripts/shapesearch.py "aws lambda" --limit 5
python3 {skill-root}/scripts/shapesearch.py "cisco firewall" --json
python3 {skill-root}/scripts/shapesearch.py "kubernetes pod" --limit 3
```

- La requête est en mots-clés séparés par espaces ; matching par tags avec fuzzy Soundex.
- Affiche chaque résultat : `Title (WxH)` + `style=` complet.
- Avec `--json` : `[{style, w, h, title}]` pour usage programmatique.
- Copier le `style` tel quel dans un `mxCell`, utiliser `w`/`h` rapportés pour la géométrie.

```xml
<mxCell id="2" value="Lambda" style="<style copié>" vertex="1" parent="1">
  <mxGeometry x="40" y="40" width="78" height="78" as="geometry"/>
</mxCell>
```

**Bibliothèques couvertes** : AWS (`aws3`/`aws4`), Azure, GCP, Cisco, Kubernetes, UML, BPMN, ER, électrique, P&ID, mockup/wireframe, flowchart, réseau, et les sets génériques/basic.

## Logos AI / LLM

Draw.io n'a **aucun** logo de marque AI/LLM. `scripts/aiicons.py` résout un nom de marque vers un style `image` Draw.io via [lobe-icons](https://github.com/lobehub/lobe-icons) (MIT).

```bash
python3 {skill-root}/scripts/aiicons.py "claude" --json        # Référence CDN
python3 {skill-root}/scripts/aiicons.py "openai" --embed        # Auto-contenu (data URI)
python3 {skill-root}/scripts/aiicons.py --list                  # Toutes les marques
```

- Prend la variante `-color` si elle existe.
- Par défaut : référence par URL CDN (nécessite réseau). `--embed` : inline en data URI (portable, offline).
- **321+ marques** : OpenAI, Claude, Gemini, Mistral, Llama, HuggingFace, Ollama, LangChain...
- **Data stores** courants (Qdrant, Redis, Postgres, Mongo, Elasticsearch, etc.) sont résolus via [simple-icons](https://simpleicons.org) en fallback.

## Cheatsheet — styles courants

Combiner avec `whiteSpace=wrap;html=1;`.

### Shapes géométriques (`shape=` keyword)

| Besoin | style |
|--------|-------|
| Rectangle / arrondi | `rounded=0;` / `rounded=1;` |
| Cercle / ellipse | `ellipse;` (`aspect=fixed;` pour un vrai cercle) |
| Losange (décision) | `rhombus;` |
| Cylindre (base de données) | `shape=cylinder3;` |
| Cloud | `cloud;` |
| Cube (3D) | `shape=cube;` |
| Note | `shape=note;` |
| Document (bord ondulé) | `shape=document;` |
| Dossier | `shape=folder;` |
| Carte (coin coupé) | `shape=card;` |
| Processus (double bord) | `shape=process;` |
| Chevron / étape | `shape=step;` |
| Parallélogramme (I/O) | `shape=parallelogram;perimeter=parallelogramPerimeter;` |
| Trapèze | `shape=trapezoid;perimeter=trapezoidPerimeter;` |
| Hexagone | `shape=hexagon;perimeter=hexagonPerimeter2;` |
| Flèche bloc | `shape=singleArrow;` / `shape=doubleArrow;` |
| Bulle dialogue | `shape=callout;` |

### Primitives UML

| Élément | style |
|---------|-------|
| Acteur (bonhomme) | `shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;` |
| Boundary | `shape=umlBoundary;` |
| Control | `shape=umlControl;` |
| Entity | `shape=umlEntity;` |
| Lifeline | `shape=umlLifeline;perimeter=lifelinePerimeter;container=1;` |
| Frame | `shape=umlFrame;` |
| Interface (lollipop) | `shape=lollipop;direction=south;` |
| Composant | `shape=component;` |

### Containers (parent-enfant ; enfants en coordonnées relatives)

| Type | style | Quand |
|------|-------|-------|
| Groupe invisible | `group;pointerEvents=0;` | Pas de bord, pas de connexions propres |
| Swimlane titré | `swimlane;startSize=30;` | Barre de titre visible / a des connexions |
| Shape quelconque | ajouter `container=1;pointerEvents=0;` | Boîte sans connexions propres |

### Edges

| Besoin | ajouter au style |
|--------|-----------------|
| Routage orthogonal | `edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;` |
| Courbé | `curved=1;` |
| Sans flèche | `endArrow=none;` |
| Flèche ouverte/fine | `endArrow=open;` / `endArrow=classicThin;` |
| Pointillé | `dashed=1;` (pattern : `dashPattern=8 8;`) |
| Animation de flux | `flowAnimation=1;` |
| Fond de label | `labelBackgroundColor=#ffffff;` |

### Propriétés utiles

- `fontStyle` est un bitmask : `1`=gras, `2`=italique, `4`=souligné (additionner : `3`=gras+italique).
- `direction=north|south|east|west` tourne en pas de 90° ; `rotation=<deg>` pour libre.
- `gradientColor=#RRGGBB;` + `gradientDirection=north;` pour gradient.
- `sketch=1;` donne un look dessiné à la main.
- `flowAnimation=1;` anime un point le long d'un edge (SVG/draw.io desktop).

## Palette de couleurs par domaine SI

| Domaine | fillColor | strokeColor | Usage |
|---------|-----------|-------------|-------|
| Réseau | `#dae8fc` | `#6c8ebf` | VLANs, switches, routeurs |
| Compute | `#d5e8d4` | `#82b366` | Serveurs, VMs, conteneurs |
| Stockage | `#fff2cc` | `#d6b656` | Ceph, NFS, volumes, bases |
| Sécurité | `#f8cecc` | `#b85450` | Firewalls, Vault, certificats |
| Services | `#e1d5e7` | `#9673a6` | APIs, middleware, services applicatifs |
| Externe | `#f5f5f5` | `#666666` | Internet, clients, partenaires |
| Monitoring | `#d0e0f0` | `#5090c0` | Prometheus, Grafana, logs |
| Gateways/LB | `#ffe6cc` | `#d79b00` | API Gateway, Load Balancer |
