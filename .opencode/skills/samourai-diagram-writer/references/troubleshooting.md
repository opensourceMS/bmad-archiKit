# Troubleshooting — Erreurs courantes

Lire ce fichier quand un rendu est incorrect, un export échoue, ou un layout est cassé.

## Erreurs XML

| Erreur | Correction |
|--------|-----------|
| Cellules root `id="0"` et `id="1"` manquantes | Toujours les inclure en premier dans `<root>` |
| Shapes non connectés | `source` et `target` sur l'edge doivent correspondre à des `id` existants |
| Edge `mxCell` auto-fermant (`<mxCell ... edge="1" />`) | Utiliser la forme étendue avec `<mxGeometry relative="1" as="geometry" />` — les edges auto-fermants ne s'affichent pas |
| `--` dans un commentaire XML | Interdit par la spec XML — reformuler |
| Caractères spéciaux dans `value` | Échapper : `&amp;` `&lt;` `&gt;` `&quot;` |
| Retour à la ligne dans un label | Utiliser `&#xa;` dans `value`, pas `\n` littéral |

## Erreurs de layout

| Erreur | Correction |
|--------|-----------|
| Shapes qui se chevauchent | Augmenter l'espacement (200–350px selon complexité) ; laisser des corridors de routage |
| Edges qui traversent des shapes | Ajouter des waypoints, distribuer les points d'entrée/sortie, augmenter l'espacement |
| Labels coupés au bord du shape | Augmenter width/height du shape pour contenir le texte |
| Shapes hors canvas (coordonnées négatives) | Déplacer vers des coordonnées positives proches du groupe principal |
| Pointe de flèche chevauchant un virage | Le segment final avant la cible doit faire ≥20px — augmenter l'espacement ou ajouter des waypoints |
| Edges empilés sur le même chemin | Distribuer les points d'entrée/sortie sur le périmètre du shape (différents exitX/entryX) |

## Erreurs MCP Draw.io

| Erreur | Correction |
|--------|-----------|
| Aucun document Draw.io trouvé | Vérifier qu'un fichier `.drawio` est ouvert dans l'IDE |
| Cell ID non trouvé | Utiliser `list-paged-model` pour vérifier les IDs existants |
| Edge ne s'affiche pas | Vérifier que source_id et target_id existent ; utiliser la forme avec geometry |
| Shape apparaît comme boîte vide | Le nom de stencil est incorrect — utiliser `get-shape-by-name` ou `shapesearch.py` |
| Export échoue | Vérifier que le document est bien connecté via `list-documents` |

## Erreurs Mermaid

| Erreur | Correction |
|--------|-----------|
| Erreur de parsing | Vérifier les parenthèses/crochets fermés, mots-clés corrects |
| Caractères spéciaux dans les labels | Mettre entre guillemets : `A["Label avec (parenthèses)"]` |
| Diagramme C4 ne rend pas | Vérifier que le renderer supporte C4 (pas tous) |
| Subgraph mal imbriqué | Vérifier que chaque `subgraph` a son `end` correspondant |

## Distribution des connexions sur un shape

Quand plusieurs edges se connectent au même shape, assigner des points d'entrée/sortie différents :

| Position | exitX/entryX | exitY/entryY | Usage |
|----------|-------------|-------------|-------|
| Centre haut | 0.5 | 0 | Connexion vers le haut |
| Haut-gauche | 0.25 | 0 | 2e connexion depuis le haut |
| Haut-droite | 0.75 | 0 | 3e connexion depuis le haut |
| Centre droit | 1 | 0.5 | Connexion vers la droite |
| Centre bas | 0.5 | 1 | Connexion vers le bas |
| Centre gauche | 0 | 0.5 | Connexion vers la gauche |

**Règle** : si un shape a N connexions d'un côté, les espacer uniformément (ex: 3 en bas → exitX = 0.25, 0.5, 0.75).
