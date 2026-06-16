# Types de diagrammes — Presets

Lire ce fichier quand l'architecte demande un type de diagramme specifique. Chaque preset definit les shapes, styles et conventions de layout pour un type.

## C4 Contexte

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Acteur | `shape=mxgraph.basic.person;fillColor=#fff2cc;strokeColor=#d6b656;` | Stick figure |
| Système cible | `rounded=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontStyle=1;` | Rectangle bleu gras |
| Système externe | `rounded=1;dashed=1;fillColor=#f5f5f5;strokeColor=#666666;` | Rectangle gris pointillé |
| Relations | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;` | Avec labels descriptifs |
| Layout | Organique, centré sur le système cible | Acteurs en périphérie |

## C4 Conteneurs

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| System boundary | `swimlane;startSize=30;fillColor=none;strokeColor=#6c8ebf;dashed=1;fontStyle=1;` | Container avec titre |
| Application Web | `rounded=1;fillColor=#dae8fc;strokeColor=#6c8ebf;` | + technologie en sous-titre |
| API | `rounded=1;fillColor=#ffe6cc;strokeColor=#d79b00;` | Orange |
| Base de données | `shape=cylinder3;fillColor=#d5e8d4;strokeColor=#82b366;` | Cylindre vert |
| File de messages | `rounded=1;fillColor=#fff2cc;strokeColor=#d6b656;` | Jaune |
| Layout | Hiérarchique TB | Groupes par boundary |

## ERD (Entity-Relationship Diagram)

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Table | `shape=table;startSize=30;container=1;collapsible=1;childLayout=tableLayout;fixedRows=1;rowLines=0;fontStyle=1;strokeColor=#6c8ebf;fillColor=#dae8fc;` | Container de colonnes |
| Colonne | `shape=tableRow;horizontal=0;startSize=0;swimlaneHead=0;swimlaneBody=0;fillColor=none;collapsible=0;dropTarget=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;fontSize=12;` | Enfant de la table, `parent=tableId` |
| Colonne PK | Texte en gras : `fontStyle=1` sur la row | Prefixer avec `PK` ou icône clé |
| Relation FK | `dashed=1;endArrow=ERmandOne;startArrow=ERmandOne;` | Notation ER |
| Layout | TB, tables espacées de 300px | Grouper les tables liées |

### Notation ER — types de relations

| Relation | startArrow | endArrow |
|----------|-----------|----------|
| 1:1 obligatoire | `ERmandOne` | `ERmandOne` |
| 1:N obligatoire | `ERmandOne` | `ERmany` |
| 0..1 optionnel | `ERzeroToOne` | `ERzeroToOne` |
| 0..N optionnel | `ERzeroToOne` | `ERzeroToMany` |

## UML Class Diagram

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Classe | `swimlane;fontStyle=1;align=center;startSize=26;html=1;` | 3 sections : titre / attributs / méthodes |
| Séparateur | `line;strokeWidth=1;fillColor=none;align=left;verticalAlign=middle;spacingTop=-1;spacingLeft=3;spacingRight=10;rotatable=0;labelPosition=left;points=[];portConstraint=eastwest;` | Entre sections |
| Héritage | `endArrow=block;endFill=0;` | Flèche triangle vide |
| Implémentation | `endArrow=block;endFill=0;dashed=1;` | Pointillé + triangle vide |
| Composition | `endArrow=diamondThin;endFill=1;` | Losange plein |
| Agrégation | `endArrow=diamondThin;endFill=0;` | Losange vide |
| Layout | TB, classes espacées de 250px | Interfaces au-dessus des implémentations |

## Diagramme de séquence

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Lifeline | `shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=1;collapsible=0;recursiveResize=0;outlineConnect=0;portConstraint=eastwest;` | Ligne de vie pointillée |
| Message sync | `html=1;verticalAlign=bottom;endArrow=block;` | Ligne pleine, flèche pleine |
| Message async | `html=1;verticalAlign=bottom;endArrow=open;dashed=1;` | Pointillé, flèche ouverte |
| Message retour | `html=1;verticalAlign=bottom;endArrow=open;dashed=1;strokeColor=#999999;` | Gris pointillé |
| Activation | `shape=umlFrame;whiteSpace=wrap;` | Rectangle étroit sur lifeline |
| Layout | LR, lifelines espacées de 200px | Temps de haut en bas |

## Architecture Infrastructure

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Tier/zone | `swimlane;startSize=30;` | Container pour regroupement |
| Serveur | `rounded=1;fillColor=#d5e8d4;strokeColor=#82b366;` | Vert compute |
| Base de données | `shape=cylinder3;fillColor=#fff2cc;strokeColor=#d6b656;` | Cylindre jaune |
| Load Balancer | `rounded=1;fillColor=#ffe6cc;strokeColor=#d79b00;` | Orange |
| Firewall | `shape=mxgraph.cisco19.rect;prIcon=firewall;` | Cisco stencil |
| Switch | `shape=mxgraph.cisco19.rect;prIcon=l3_switch;` | Cisco stencil |
| Routeur | `shape=mxgraph.cisco19.rect;prIcon=router;` | Cisco stencil |
| Cloud externe | `cloud;fillColor=#f5f5f5;strokeColor=#666666;` | Gris |
| Layout | TB ou LR selon complexité | Hub nodes centrés |

## Architecture Réseau (VLANs, zones de confiance)

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Zone de confiance | `swimlane;startSize=30;fillColor=none;strokeColor=#b85450;dashed=1;` | Container rouge pointillé |
| VLAN | `swimlane;startSize=25;fillColor=none;strokeColor=#6c8ebf;` | Container bleu |
| DMZ | `swimlane;startSize=30;fillColor=#f8cecc;strokeColor=#b85450;` | Fond rouge clair |
| LAN interne | `swimlane;startSize=30;fillColor=#d5e8d4;strokeColor=#82b366;` | Fond vert clair |
| Flux autorisé | `edgeStyle=orthogonalEdgeStyle;rounded=1;` | Flèche solide |
| Flux bloqué | `edgeStyle=orthogonalEdgeStyle;dashed=1;strokeColor=#b85450;` | Pointillé rouge |
| Layout | Zones empilées verticalement | DMZ en haut, LAN en bas |

## ML / Deep Learning Model

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Input/Output | `rounded=1;fillColor=#d5e8d4;strokeColor=#82b366;` | Vert |
| Conv / Pooling | `rounded=1;fillColor=#dae8fc;strokeColor=#6c8ebf;` | Bleu |
| Attention / Transformer | `rounded=1;fillColor=#e1d5e7;strokeColor=#9673a6;` | Violet |
| RNN / LSTM / GRU | `rounded=1;fillColor=#fff2cc;strokeColor=#d6b656;` | Jaune |
| FC / Linear | `rounded=1;fillColor=#ffe6cc;strokeColor=#d79b00;` | Orange |
| Loss / Activation | `rounded=1;fillColor=#f8cecc;strokeColor=#b85450;` | Rouge |
| Skip connection | `dashed=1;endArrow=block;curved=1;` | Flèche courbée pointillée |
| Tensor shape | Annotation secondaire : `value="Conv2D&#xa;(B, 64, 32, 32)"` | `&#xa;` pour multi-ligne |
| Layout | TB, couches espacées de 150px | Encoder/decoder en swimlanes |

## Flowchart (enrichi)

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Début/Fin | `ellipse;fillColor=#d5e8d4;strokeColor=#82b366;` | Ovale vert |
| Processus | `rounded=0;fillColor=#dae8fc;strokeColor=#6c8ebf;` | Rectangle bleu |
| Décision | `rhombus;fillColor=#fff2cc;strokeColor=#d6b656;` | Losange jaune |
| I/O | `shape=parallelogram;perimeter=parallelogramPerimeter;fillColor=#ffe6cc;strokeColor=#d79b00;` | Parallélogramme orange |
| Sous-processus | `rounded=0;fillColor=#e1d5e7;strokeColor=#9673a6;` | Rectangle violet + double bord |
| Labels Oui/Non | `value="Oui"` / `value="Non"` sur les edges de décision | Toujours labelliser |
| Layout | TB, 200px vertical | Décisions branchent LR, convergent au centre |

## Flux de données

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Source | `rounded=1;fillColor=#d5e8d4;strokeColor=#82b366;` | Vert |
| Transformation | `rounded=0;fillColor=#dae8fc;strokeColor=#6c8ebf;` | Bleu |
| Stockage | `shape=cylinder3;fillColor=#fff2cc;strokeColor=#d6b656;` | Cylindre jaune |
| Destination | `rounded=1;fillColor=#e1d5e7;strokeColor=#9673a6;` | Violet |
| Flux animé | Ajouter `flowAnimation=1;` à l'edge | Point animé sur la flèche |
| Layout | LR (gauche-droite) | Pipeline horizontal |

## Déploiement (Haute disponibilité)

| Élément | Style Draw.io | Notes |
|---------|---------------|-------|
| Zone de disponibilité | `swimlane;startSize=30;fillColor=none;strokeColor=#6c8ebf;dashed=1;` | Container par AZ |
| Instance active | `rounded=1;fillColor=#d5e8d4;strokeColor=#82b366;` | Vert compute |
| Instance standby | `rounded=1;fillColor=#f5f5f5;strokeColor=#666666;dashed=1;` | Gris pointillé |
| Load Balancer | `rounded=1;fillColor=#ffe6cc;strokeColor=#d79b00;fontStyle=1;` | Orange gras |
| Réplication | `dashed=1;endArrow=block;startArrow=block;` | Bidirectionnelle pointillée |
| Layout | Symétrique, AZ côte à côte | LB centré en haut |
