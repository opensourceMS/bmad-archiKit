---
name: samourai-doc-exporter
description: 'Consolide tous les livrables Markdown d''une mission en un document DOCX professionnel avec page de garde, table des matieres et styles corporates.'
---

# Samourai ArchiKit — Export DOCX

## Overview

Consolider tous les livrables Markdown d'une mission en un document DOCX professionnel unique, avec page de garde, table des matières, styles corporates, et inclusion des ADR et diagrammes.

Charger `samourai-architecture-governance`. L'exporteur ne valide pas l'architecture et doit appliquer la porte d'export avant toute génération finale. Charger obligatoirement `docx` pour contrôler le Word, puis `pdfs` si une version PDF est demandée.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Export DOCX/PDF demandé après verdict, ou brouillon explicitement demandé. |
| **Objectif principal** | Consolider les livrables sans modifier leur contenu décisionnel. |
| **Périmètre** | Inventaire, ordre, conversion DOCX/PDF, diagrammes, métadonnées et QA documentaire. |
| **Hors périmètre** | Corriger l'architecture, accepter une ADR ou contourner le verdict. |
| **Entrées requises** | Mission, rapport de revue, livrables, images et template DOCX. |
| **Conditions d'arrêt et d'escalade** | Refuser l'export final si verdict absent/refusé, bloqueur ou risque majeur ouvert. |
| **Format de sortie** | DOCX et PDF éventuel, rapport technique, preuves de génération/rendu, informations manquantes, points ouverts et confiance. |
| **Critères d'acceptation** | Porte d'export satisfaite, fichiers inclus, script sans erreur, DOCX rendu et inspecté. |
| **Garde-fous** | Un brouillon est marqué non validé dans le nom et la page de garde. |
| **Exemple minimal** | `mission-BROUILLON-NON-VALIDE.docx` avec verdict REFUSE visible. |

## Phase 1 : Identifier la mission

Si l'utilisateur n'a pas spécifié de mission :
1. Lister les missions disponibles dans `{project-root}/missions/`
2. Demander à l'utilisateur laquelle exporter

Sinon, valider que le répertoire mission existe.

### Porte d'export obligatoire

Lire `{mission_dir}/revue/rapport-revue.md` et rechercher le frontmatter `verdict` :

- `VALIDE` : export final autorisé ;
- `VALIDE SOUS CONDITIONS` : export final autorisé uniquement si le rapport confirme zéro bloqueur et zéro risque majeur non couvert ; les conditions sont incluses dans le document ;
- `REFUSE` ou rapport absent : refuser l'export final.

En cas de refus, un export de travail est possible seulement sur demande explicite. Il doit :

1. utiliser le suffixe `-BROUILLON-NON-VALIDE.docx` ;
2. afficher en page de garde `ARCHITECTURE NON VALIDÉE` ;
3. inclure le verdict, les bloqueurs et les risques majeurs en tête du document ;
4. appeler le script avec `--draft` ;
5. retourner `status: partiel`.

## Phase 2 : Inventorier les livrables

Scanner le workspace de la mission pour identifier tous les artefacts disponibles :

```
{mission_dir}/
├── mission.md           → Métadonnées (titre, date, statut)
├── changelog.md         → Journal des modifications
├── analyses/            → Contexte métier, options architecture
├── dat/                 → Dossier d'Architecture Technique
├── hld/                 → High Level Design
├── lld/                 → Low Level Design
├── note-cadrage/        → Note de cadrage
├── adr/                 → Architecture Decision Records
├── risques/             → Analyse des risques
├── matrices/            → Matrices de conformité
├── diagrammes/          → Diagrammes Mermaid (.mmd)
├── backlog/             → Backlog de transformation
└── plan-transformation/ → Plan de transformation
```

Construire la liste ordonnée des fichiers à inclure en suivant cet ordre :

1. Page de garde (générée automatiquement depuis `mission.md`)
2. Table des matières (placeholder Word)
3. Note de cadrage (si présente)
4. Contexte métier
5. Analyses d'options (solution, sécurité, infrastructure, données)
6. Analyse des risques
7. DAT
8. HLD
9. LLD
10. Backlog / Plan de transformation
11. ADR (tous les fichiers `ADR-*.md`, triés)
12. Diagrammes Mermaid (tous les `.mmd`, inclus comme blocs code)
13. Changelog

## Phase 3 : Générer le DOCX

Exécuter le script Python d'export :

```bash
{venv}/bin/python3 .opencode/skills/samourai-doc-exporter/assets/export_docx.py \
  --mission-dir "{mission_dir}" \
  --output "{mission_dir}/{mission_name}-Complet.docx" \
  --reference "{workflow.reference_docx}"
```

Le script :
- Charge le template `reference.docx` pour les styles (si présent)
- Génère la page de garde depuis les métadonnées `mission.md`
- Insère un placeholder TDM (à générer dans Word via Références > Table des matières)
- Parcourt chaque fichier Markdown dans l'ordre défini
- Convertit le Markdown en éléments Word : titres, paragraphes, tableaux, listes, blocs de code, citations
- Supprime les frontmatter YAML
- Inclut les ADR avec séparateurs visuels
- Inclut les diagrammes Mermaid comme blocs code monospace
- Insère le changelog en fin de document
- Ajoute des sauts de page entre les sections principales

## Phase 4 : Rapport d'export

Avant le rapport, charger le skill `docx`, rendre le document en PNG et inspecter toutes les pages. Un DOCX généré mais non rendu ne peut pas retourner `succès`. Corriger puis re-rendre en cas de texte coupé, tableau débordant, diagramme illisible, saut de page incorrect ou en-tête/pied incohérent.

Si le PDF est demandé, charger `pdfs`, convertir le DOCX contrôlé, rendre le PDF et inspecter toutes ses pages. Une conversion réussie sans inspection ne constitue pas un succès.

Après génération, présenter le résultat :

```
Export terminé

| Métrique | Valeur |
|----------|--------|
| Fichier  | {chemin du DOCX} |
| Taille   | {taille} Ko |
| Sections | {nombre de sections} |
| ADR      | {nombre d'ADR} |
| Diagrammes | {nombre de diagrammes} |
| Tableaux | {nombre de tableaux} |

Prochaines étapes :
1. Ouvrir le DOCX dans Word
2. Générer la Table des matières : Références > Table des matières
3. Vérifier la mise en page et les sauts de page
4. Exporter en PDF si nécessaire
```

## Configuration

Le script accepte les options suivantes :

| Option | Description | Défaut |
|--------|-------------|--------|
| `--mission-dir` | Chemin du répertoire mission | Requis |
| `--output` | Chemin du fichier DOCX de sortie | `{mission_dir}/{mission_name}-Complet.docx` |
| `--reference` | Template DOCX pour les styles | `{workflow.reference_docx}` |
| `--title` | Titre de la page de garde | Extrait de `mission.md` |
| `--subtitle` | Sous-titre | Extrait du contexte mission |
| `--no-adr` | Exclure les ADR | `false` |
| `--no-diagrams` | Exclure les diagrammes | `false` |
| `--no-changelog` | Exclure le changelog | `false` |
| `--draft` | Autoriser un export de travail marqué non validé | `false` |

## Dépendances

- Python 3.10+
- `python-docx` (installé dans le venv du projet)
- Venv attendu : `/tmp/opencode/venv/bin/python3`

## Limitations connues

- La table des matières est un placeholder — elle doit être générée manuellement dans Word
- Les diagrammes Mermaid sont inclus comme texte code, pas comme images rendues
- Les diagrammes Draw.io sont embarqués en images PNG si un fichier `.png` de même nom existe dans `{mission_dir}/diagrammes/`. Sinon, un placeholder textuel est inséré avec les instructions pour exporter manuellement.
- Le PDF doit être généré depuis Word (pas de conversion automatique)

## Export des diagrammes Draw.io en images

Le script cherche automatiquement pour chaque fichier `.drawio` un fichier `.png` de même nom dans le même répertoire :
- `c4-contexte.drawio` → cherche `c4-contexte.png`
- Si le PNG existe, il est embarqué en image (largeur 6 pouces, centré) avec une légende
- Si le PNG n'existe pas, un message indique comment l'exporter manuellement

L'orchestrateur (étape 6.2) est responsable de générer ces PNG avant de lancer l'export DOCX, via le MCP Draw.io, le CLI drawio, ou un export manuel.

## Protocole de retour

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{chemin du DOCX}"
summary: "{contenu exporté et verdict source}"
facts: []
assumptions: []
recommendations: []
validation:
  export_gate: autorisée | refusée
  generation: réussie | échec
  render: réussi | échec | indisponible
  visual_inspection: réussie | échec | indisponible
  blockers: []
evidence: []
missing_information: []
open_points: []
confidence: faible | moyen | élevé
alerts: []
```
