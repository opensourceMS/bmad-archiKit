# Draw.io Patterns — Référence complète

## Structure de base d'un fichier .drawio

```xml
<mxfile host="Samourai ArchiKit" modified="{ISO_DATE}" type="device">
  <diagram id="{DIAGRAM_ID}" name="{DIAGRAM_NAME}">
    <mxGraphModel dx="1422" dy="794" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        <!-- Layers (optionnels) -->
        <mxCell id="layer-infra" value="Infrastructure" style="locked=1;" parent="0" />
        <mxCell id="layer-services" value="Services" parent="0" />
        <!-- Shapes et edges ici -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

**Règles fondamentales** :
- `id="0"` et `id="1"` sont **obligatoires** (root et default layer) — ne jamais les omettre
- Les layers additionnels ont `parent="0"`
- Les shapes ont `parent="1"` (layer par défaut) ou `parent="{layer-id}"`
- Les edges ont `source="{id}"` et `target="{id}"`
- IDs : utiliser des identifiants **descriptifs** (ex: `node-nova`, `edge-api-db`, `group-ctrl`)
- Tous les textes : `html=1` dans le style pour un rendu correct
- **Jamais de `--` dans les commentaires XML** — c'est illégal, cause des erreurs de parsing
- Échapper les caractères spéciaux : `&amp;`, `&lt;`, `&gt;`, `&quot;`
- **Multi-ligne** : `&#xa;` pour les retours à la ligne dans `value` (pas `\n` littéral)
- **Aligner sur la grille** : snapper x, y, width, height sur des **multiples de 10**

## Multi-pages

```xml
<mxfile host="Samourai ArchiKit">
  <diagram id="page1" name="Architecture C4 — Contexte">
    <mxGraphModel>
      <root>
        <mxCell id="0" /><mxCell id="1" parent="0" />
        <!-- contenu page 1 -->
      </root>
    </mxGraphModel>
  </diagram>
  <diagram id="page2" name="Infrastructure physique">
    <mxGraphModel>
      <root>
        <mxCell id="0" /><mxCell id="1" parent="0" />
        <!-- contenu page 2 -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

## Shapes de base

### Rectangle simple (composant)

```xml
<mxCell id="node-1" value="Mon Composant" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="200" y="100" width="160" height="60" as="geometry" />
</mxCell>
```

### Rectangle avec icône vendeur (service cloud)

```xml
<mxCell id="node-api" value="API Gateway" style="shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.api_gateway;labelBackgroundColor=none;sketch=0;fontColor=#232F3E;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="400" y="100" width="60" height="60" as="geometry" />
</mxCell>
```

**Important** : ne jamais deviner un `shape=mxgraph.*` — un nom incorrect rend une boîte vide. Utiliser `scripts/shapesearch.py` ou les outils MCP `get-shape-by-name` / `get-shapes-in-category`.

### Groupe / Container

```xml
<!-- Container swimlane (visible, avec titre) -->
<mxCell id="group-ctrl" value="Cluster Contrôleurs" style="swimlane;startSize=30;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#666666;dashed=1;fontSize=14;fontStyle=1;verticalAlign=top;" vertex="1" parent="1">
  <mxGeometry x="100" y="50" width="400" height="300" as="geometry" />
</mxCell>
<!-- Enfants du groupe (coordonnées RELATIVES au parent) -->
<mxCell id="node-ctrl1" value="ctrl-01" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;" vertex="1" parent="group-ctrl">
  <mxGeometry x="20" y="50" width="120" height="40" as="geometry" />
</mxCell>
```

**Types de containers** :

| Type | Style | Quand utiliser |
|------|-------|---------------|
| **Groupe invisible** | `group;pointerEvents=0;` | Pas de bord visible, pas de connexions propres |
| **Swimlane titré** | `swimlane;startSize=30;` | Barre de titre visible, peut avoir des connexions |
| **Shape-container** | ajouter `container=1;pointerEvents=0;` | Shape quelconque agissant comme container |

**Règles containers** :
- `pointerEvents=0;` sur les containers qui ne doivent pas capturer les connexions
- Les enfants utilisent `parent="containerId"` et des coordonnées **relatives**

### Cylindre (base de données / stockage)

```xml
<mxCell id="node-db" value="MariaDB" style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#f8cecc;strokeColor=#b85450;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="500" y="200" width="100" height="80" as="geometry" />
</mxCell>
```

### Cloud

```xml
<mxCell id="node-cloud" value="Internet" style="ellipse;shape=cloud;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="400" y="20" width="160" height="80" as="geometry" />
</mxCell>
```

### Personne / Acteur

```xml
<mxCell id="actor-user" value="Utilisateur" style="shape=mxgraph.basic.person;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="50" y="100" width="60" height="80" as="geometry" />
</mxCell>
```

## Edges (relations)

### CRITIQUE : Forme valide d'un edge

Chaque edge `mxCell` **doit** contenir un enfant `<mxGeometry relative="1" as="geometry" />`. Les edges auto-fermants (`<mxCell ... edge="1" ... />`) sont **invalides** et ne s'affichent pas.

```xml
<!-- CORRECT -->
<mxCell id="edge-1" value="API REST" style="edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;" edge="1" source="node-1" target="node-2" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>

<!-- INCORRECT — ne s'affichera PAS -->
<mxCell id="edge-1" value="API REST" style="..." edge="1" source="node-1" target="node-2" parent="1" />
```

### Flèche pointillée (dépendance)

```xml
<mxCell id="edge-dep" value="dépend de" style="edgeStyle=orthogonalEdgeStyle;rounded=1;dashed=1;dashPattern=8 8;html=1;fontSize=10;fontColor=#999999;" edge="1" source="node-1" target="node-2" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### Flèche bidirectionnelle

```xml
<mxCell id="edge-bi" value="sync" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;startArrow=classic;endArrow=classic;fontSize=10;" edge="1" source="node-1" target="node-2" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### Flèche avec waypoints (routage manuel)

```xml
<mxCell id="edge-wp" value="" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" source="node-1" target="node-2" parent="1">
  <mxGeometry relative="1" as="geometry">
    <Array as="points">
      <mxPoint x="300" y="250" />
      <mxPoint x="500" y="250" />
    </Array>
  </mxGeometry>
</mxCell>
```

### Flèche animée (flux de données)

```xml
<mxCell id="edge-flow" value="données" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;flowAnimation=1;" edge="1" source="node-src" target="node-dst" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### Règles pour les edges

- **Toujours** inclure `rounded=1;orthogonalLoop=1;jettySize=auto` — routage intelligent
- Épingler `exitX/exitY/entryX/entryY` quand un nœud a 2+ connexions
- Ajouter des waypoints quand un edge doit contourner un shape
- **Segment final ≥20px** entre le dernier virage et le shape cible (sinon la flèche chevauche le virage)
- `flowAnimation=1;` pour les flux de données (point animé)

## Stencils vendeur

### AWS (mxgraph.aws4.*)

```xml
<!-- EC2 Instance -->
<mxCell id="aws-ec2" value="EC2" style="outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor=#ED7100;strokeColor=none;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;pointerEvents=1;shape=mxgraph.aws4.instance2;" vertex="1" parent="1">
  <mxGeometry x="200" y="200" width="48" height="48" as="geometry" />
</mxCell>

<!-- S3 Bucket -->
<mxCell id="aws-s3" value="S3" style="outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor=#3F8624;strokeColor=none;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;pointerEvents=1;shape=mxgraph.aws4.bucket;" vertex="1" parent="1">
  <mxGeometry x="400" y="200" width="48" height="48" as="geometry" />
</mxCell>

<!-- VPC Group -->
<mxCell id="aws-vpc" value="VPC" style="points=[[0,0],[0.25,0],[0.5,0],[0.75,0],[1,0],[1,0.25],[1,0.5],[1,0.75],[1,1],[0.75,1],[0.5,1],[0.25,1],[0,1],[0,0.75],[0,0.5],[0,0.25]];outlineConnect=0;gradientColor=none;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_vpc2;strokeColor=#8C4FFF;fillColor=none;verticalAlign=top;align=left;spacingLeft=30;fontColor=#AAB7B8;dashed=0;" vertex="1" parent="1">
  <mxGeometry x="100" y="100" width="500" height="400" as="geometry" />
</mxCell>
```

### Azure (mxgraph.azure2.*)

```xml
<!-- Virtual Machine -->
<mxCell id="az-vm" value="VM" style="aspect=fixed;html=1;align=center;shadow=0;dashed=0;spacingTop=3;fontSize=11;shape=mxgraph.azure2.virtual_machine;" vertex="1" parent="1">
  <mxGeometry x="200" y="200" width="50" height="46" as="geometry" />
</mxCell>

<!-- Azure SQL -->
<mxCell id="az-sql" value="SQL DB" style="aspect=fixed;html=1;align=center;shadow=0;dashed=0;spacingTop=3;fontSize=11;shape=mxgraph.azure2.sql_database;" vertex="1" parent="1">
  <mxGeometry x="400" y="200" width="37" height="50" as="geometry" />
</mxCell>
```

### GCP (mxgraph.gcp2.*)

```xml
<mxCell id="gcp-ce" value="Compute Engine" style="shape=mxgraph.gcp2.compute_engine;html=1;whiteSpace=wrap;fontSize=11;" vertex="1" parent="1">
  <mxGeometry x="200" y="200" width="50" height="50" as="geometry" />
</mxCell>
```

### Cisco (mxgraph.cisco19.*)

```xml
<!-- Switch L3 -->
<mxCell id="cisco-sw" value="Core Switch" style="shape=mxgraph.cisco19.rect;prIcon=l3_switch;html=1;whiteSpace=wrap;fontSize=11;" vertex="1" parent="1">
  <mxGeometry x="300" y="200" width="100" height="50" as="geometry" />
</mxCell>

<!-- Firewall -->
<mxCell id="cisco-fw" value="Firewall" style="shape=mxgraph.cisco19.rect;prIcon=firewall;html=1;whiteSpace=wrap;fontSize=11;" vertex="1" parent="1">
  <mxGeometry x="300" y="100" width="100" height="50" as="geometry" />
</mxCell>

<!-- Router -->
<mxCell id="cisco-rtr" value="Router" style="shape=mxgraph.cisco19.rect;prIcon=router;html=1;whiteSpace=wrap;fontSize=11;" vertex="1" parent="1">
  <mxGeometry x="300" y="300" width="100" height="50" as="geometry" />
</mxCell>
```

## Palette de couleurs par domaine

| Domaine | fillColor | strokeColor | Usage |
|---------|-----------|-------------|-------|
| Réseau | `#dae8fc` | `#6c8ebf` | VLANs, switches, routeurs |
| Compute | `#d5e8d4` | `#82b366` | Serveurs, VMs, conteneurs |
| Stockage | `#fff2cc` | `#d6b656` | Ceph, NFS, volumes |
| Sécurité | `#f8cecc` | `#b85450` | Firewalls, Vault, certificats |
| Services | `#e1d5e7` | `#9673a6` | APIs, middleware, services |
| Externe | `#f5f5f5` | `#666666` | Internet, clients, partenaires |
| Monitoring | `#d0e0f0` | `#5090c0` | Prometheus, Grafana, logs |
| Gateways/LB | `#ffe6cc` | `#d79b00` | API Gateway, Load Balancer |

## Layout — Positionnement standard

### Espacement par complexité

| Complexité | Nœuds | Écart horizontal | Écart vertical |
|-----------|-------|-------------------|----------------|
| Simple | ≤5 | 200px | 150px |
| Moyen | 6–10 | 280px | 200px |
| Complexe | >10 | 350px | 250px |

### Tailles standard

- Composant rectangle : **160x60**
- Icône vendeur : **48x48**
- Groupe minimum : **400x300**
- Marge intérieure groupe : **20px**

### Règles de layout

- **Corridors de routage** : 80px vides entre les rangées/colonnes pour le routage des edges
- **Hub centré** : les nœuds fortement connectés (bus Kafka, API gateway) au centre
- **Event bus pattern** : placer le bus au **centre de la rangée de services**, pas en-dessous — les services de chaque côté utilisent des flèches horizontales courtes
- **Connexions verticales droites** : épingler les points d'entrée/sortie : `exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0`
- **Centrer** les enfants sous leur parent (même centre X)

### Éviter les chevauchements edge-shape

- Tracer mentalement chaque chemin d'edge avant de finaliser les coordonnées
- Layout hiérarchique : connecter entre couches adjacentes uniquement
- Layout étoile/hub : hub central, satellites autour — edges courts et radiaux
- Edges longue-distance : router par les corridors extérieurs

## Exemple complet — Architecture OpenStack simplifiée

```xml
<mxfile host="Samourai ArchiKit" modified="2026-06-01T00:00:00.000Z" type="device">
  <diagram id="openstack-c4" name="Architecture OpenStack — C4 Contexte">
    <mxGraphModel dx="1422" dy="794" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />

        <!-- Acteur -->
        <mxCell id="actor-admin" value="Administrateur&#xa;Cloud" style="shape=mxgraph.basic.person;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=11;" vertex="1" parent="1">
          <mxGeometry x="50" y="200" width="60" height="80" as="geometry" />
        </mxCell>

        <!-- Groupe OpenStack -->
        <mxCell id="group-openstack" value="Plateforme OpenStack" style="swimlane;startSize=30;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#6c8ebf;dashed=1;fontSize=14;fontStyle=1;" vertex="1" parent="1">
          <mxGeometry x="200" y="50" width="700" height="450" as="geometry" />
        </mxCell>

        <!-- Services -->
        <mxCell id="node-horizon" value="Horizon&#xa;(Dashboard)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;fontSize=11;" vertex="1" parent="group-openstack">
          <mxGeometry x="250" y="40" width="140" height="50" as="geometry" />
        </mxCell>
        <mxCell id="node-keystone" value="Keystone&#xa;(Identité)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontSize=11;" vertex="1" parent="group-openstack">
          <mxGeometry x="50" y="130" width="140" height="50" as="geometry" />
        </mxCell>
        <mxCell id="node-nova" value="Nova&#xa;(Compute)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=11;" vertex="1" parent="group-openstack">
          <mxGeometry x="250" y="130" width="140" height="50" as="geometry" />
        </mxCell>
        <mxCell id="node-neutron" value="Neutron&#xa;(Réseau)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=11;" vertex="1" parent="group-openstack">
          <mxGeometry x="450" y="130" width="140" height="50" as="geometry" />
        </mxCell>
        <mxCell id="node-ceph" value="Ceph&#xa;(Stockage)" style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=11;" vertex="1" parent="group-openstack">
          <mxGeometry x="250" y="250" width="140" height="80" as="geometry" />
        </mxCell>

        <!-- Edges -->
        <mxCell id="edge-admin-horizon" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" source="actor-admin" target="node-horizon" parent="1">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="edge-nova-ceph" value="volumes" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=10;" edge="1" source="node-nova" target="node-ceph" parent="group-openstack">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="edge-nova-neutron" value="ports" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=10;" edge="1" source="node-nova" target="node-neutron" parent="group-openstack">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="edge-nova-keystone" value="auth" style="edgeStyle=orthogonalEdgeStyle;rounded=1;dashed=1;html=1;fontSize=10;fontColor=#999999;" edge="1" source="node-nova" target="node-keystone" parent="group-openstack">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

## Mode MCP Draw.io — Référence rapide

Quand un document `.drawio` est ouvert dans l'IDE, utiliser les outils MCP au lieu du XML brut :

| Action | Outil MCP | Notes |
|--------|-----------|-------|
| Lister les documents | `drawio_list-documents` | Obtenir l'ID du document |
| Lister les pages | `drawio_list-pages` | Obtenir l'ID de la page |
| Ajouter un rectangle | `drawio_add-rectangle` | Position, taille, style, texte |
| Ajouter un shape nommé | `drawio_add-cell-of-shape` | Par nom depuis la bibliothèque |
| Chercher un shape | `drawio_get-shape-by-name` | Trouver le style exact |
| Lister les catégories | `drawio_get-shape-categories` | Explorer la bibliothèque |
| Ajouter un edge | `drawio_add-edge` | source_id, target_id, style |
| Modifier un shape | `drawio_edit-cell` | Modifier position, taille, style, texte |
| Modifier un edge | `drawio_edit-edge` | Modifier style, waypoints, source/target |
| Supprimer | `drawio_delete-cell-by-id` | Supprimer shape ou edge |
| Créer une page | `drawio_create-page` | Nouvelle page dans le document |
| Créer un layer | `drawio_create-layer` | Nouveau layer |
| Importer du XML | `drawio_import-diagram` | XML brut, mode replace/add |
| Importer du Mermaid | `drawio_import-mermaid` | Convertir Mermaid → Draw.io natif |
| Exporter PNG/SVG | `drawio_export-diagram` | Export avec options de qualité |
| Lister les cellules | `drawio_list-paged-model` | Voir tous les shapes/edges existants |
