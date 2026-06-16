# Auto-layout (Graphviz)

Lire ce fichier quand un diagramme est **volumineux ou complexe** — graphes de dépendances, architectures à >15 nœuds — où placer les coordonnées à la main est lent et sujet aux chevauchements.

Au lieu de calculer les positions manuellement, décrire le graphe en JSON et laisser `scripts/autolayout.py` positionner les nœuds et router les edges via Graphviz.

## Prérequis

Graphviz `dot` doit être sur le PATH :

```bash
# Debian/Ubuntu/RHEL
sudo apt install graphviz
# ou
sudo dnf install graphviz
```

Le script affiche un message clair si `dot` est absent — revenir au placement manuel dans ce cas.

## Utilisation

```bash
python3 {skill-root}/scripts/autolayout.py graph.json -o diagramme.drawio
```

Affiche `wrote diagramme.drawio (N nodes, M edges)` et produit un `.drawio` normal.

## Format d'entrée JSON

```json
{
  "direction": "TB",
  "nodes": [
    {"id": "client", "label": "Client Web", "style": "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"},
    {"id": "api", "label": "API Gateway", "group": "edge-tier", "groupLabel": "Tier Edge"},
    {"id": "db", "label": "Base de données", "style": "shape=cylinder3;whiteSpace=wrap;html=1;", "width": 120, "height": 80, "group": "data"}
  ],
  "edges": [
    {"source": "client", "target": "api", "label": "HTTPS"},
    {"source": "api", "target": "db"}
  ]
}
```

### Champs

| Champ | Requis | Défaut | Notes |
|-------|--------|--------|-------|
| `direction` | non | `TB` | `TB` (haut→bas) ou `LR` (gauche→droite) |
| `nodes[].id` | **oui** | — | Unique ; ne pas utiliser `0` ou `1` (réservés) |
| `nodes[].label` | non | l'`id` | Texte affiché ; auto-échappé XML |
| `nodes[].style` | non | couleur du groupe ou bleu | Style Draw.io quelconque |
| `nodes[].width` / `height` | non | `120` / `60` | Pixels |
| `nodes[].group` | non | aucun | Clé de groupe, ou chemin avec `/` pour imbrication (`"core/db"`) |
| `nodes[].groupLabel` | non | dernier segment | Titre du container |
| `edges[].source` / `target` | **oui** | — | Doivent correspondre aux IDs de nœuds |
| `edges[].label` | non | vide | Texte sur l'edge |

## Containers / groupes

Le champ `group` regroupe les nœuds dans des containers visuels avec titre. Graphviz maintient les groupes compacts et non-chevauchants.

**Imbrication** : `group: "core/db"` crée un container `db` à l'intérieur d'un container `core`.

**Couleur par groupe** : chaque groupe top-level reçoit une couleur de la palette (bleu → vert → orange → violet → jaune → rouge → gris). Les nœuds sans `style` propre héritent de la couleur de leur groupe. Passer `--mono` pour désactiver.

## Validation avant export

Toujours lancer le linter structurel après autolayout :

```bash
python3 {skill-root}/scripts/validate.py diagramme.drawio
```

Détecte : edges orphelins, IDs dupliqués/réservés, parents cassés (erreurs), géométrie hors-grille/négative, chevauchements de nœuds siblings (warnings).

Code de sortie non-zéro sur erreur (ou warning avec `--strict`).

## Limitations

- **Placement topologique, pas sémantique** — dot minimise les croisements d'edges, pas l'organisation logique. Re-exporter avec l'autre `direction` si nécessaire.
- **Edges parallèles** entre la même paire source/target partagent un même chemin.
- **Les containers sont visuels uniquement** — pas d'edges propres. Les edges connectent nœud→nœud.
