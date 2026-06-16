---
name: samourai-existing-system
description: 'Analyse le systeme existant a partir des documents parses pour produire une synthese structuree : composants, flux, technologies, points de douleur.'
---

# Samourai ArchiKit — Analyse de l'existant

Charger `samourai-architecture-governance`. Toute lacune documentaire, métrique inconnue ou contradiction susceptible d'affecter G0-G3 doit être enregistrée comme `Q-xxx` avec son impact.

## Overview

Analyser le système existant à partir des documents parsés pour produire une synthèse structurée : composants, flux, technologies, points de douleur.

## Contrat d'utilisation

| Champ | Règle |
|-------|-------|
| **Déclencheur** | Documents ou architecture existante disponibles, ou modification d'un SI en place. |
| **Objectif principal** | Établir une vue factuelle, sourcée et limitée de l'existant. |
| **Périmètre** | Composants, flux, versions, dépendances SI, exploitation connue, dette et irritants observés. |
| **Hors périmètre** | Concevoir la cible, comparer des alternatives ou inventer des caractéristiques absentes. |
| **Entrées requises** | Index documentaire, extraits et cadrage G0. |
| **Conditions d'arrêt et d'escalade** | `échec` sans source exploitable ; `partiel` si des zones critiques restent inconnues. |
| **Format de sortie** | Faits, hypothèses, contraintes, informations manquantes, risques, preuves, points ouverts et confiance. |
| **Critères d'acceptation** | Chaque composant et flux cite une source ; contradictions et inconnues sont explicites. |
| **Garde-fous** | Ne jamais déduire une version, capacité, SLA ou contrôle de sécurité non documenté. |
| **Exemple minimal** | `F-001: Oracle 12c, source input/inventaire.xlsx`; `Q-001: version de production inconnue`. |

## Cohérence inter-agents

Avant de produire : lire `{mission_dir}/analyses/` et `{mission_dir}/adr/`, vérifier la cohérence avec le contexte métier (`samourai-business-context`), maintenir la terminologie, référencer par lien, ne jamais contredire un livrable existant sans alerte.

## Phase 1 : Inventaire des documents

1. Lire `{mission_dir}/{workflow.input_index}` pour comprendre les documents disponibles
2. Identifier les documents pertinents pour l'analyse de l'existant :
   - Documents d'architecture existants (DAT, HLD, LLD)
   - Schémas de flux
   - Inventaires applicatifs
   - Documentation technique
   - Exports Archimate
3. Lire les extraits pertinents depuis `{mission_dir}/{workflow.input_extracts}`

### Skills utilitaires obligatoires selon le format

Les parsers fournissent un premier niveau d'extraction, mais ne remplacent pas les contrôles propres au format. Charger :

- `docx` pour tout fichier Word dont la structure, les tableaux ou la mise en page portent une information utile ;
- `pdfs` pour tout PDF, avec rendu des pages et OCR si nécessaire ;
- `spreadsheets` pour tout Excel, avec inspection des feuilles, formules, plages et graphiques ;
- `drawio` pour tout Draw.io nécessitant validation structurelle ou lecture visuelle.

Conserver dans les preuves le fichier, les pages/feuilles analysées, le contrôle effectué et ses limites. Ne jamais considérer un extrait incomplet comme une lecture exhaustive du document.

### Recherche technique obligatoire

Utiliser **WebFetch** pour vérifier documentation officielle des technologies identifiées (versions, fin de support, roadmap), vulnérabilités connues (EOL, CVE), benchmarks de modernisation et standards actuels du secteur. Citer les sources.

## Phase 2 : Analyse et synthèse

À partir des documents, extraire et structurer :

1. **Composants applicatifs** — Applications, services, modules identifiés
2. **Stack technique** — Langages, frameworks, bases de données, middleware
3. **Flux et intégrations** — Échanges entre composants, protocoles, patterns d'intégration
4. **Infrastructure** — Hébergement, réseau, environnements
5. **Points de douleur** — Problèmes identifiés, dette technique, limitations

### Exigence de profondeur

Chaque section du livrable doit :
- Contenir **au minimum 3 paragraphes** de contenu argumenté (pas de listes sèches)
- Inclure des **exemples concrets** tirés des documents analysés
- Fournir des **métriques quantifiées** quand disponibles (nombre de composants, taille des flux, volumes de données)
- **Chaque point de douleur** doit être argumenté avec des preuves extraites des documents, pas des suppositions

## Phase 3 : Production du livrable

Écrire le fichier `{mission_dir}/analyses/synthese-existant.md` :

```markdown
---
title: "Analyse du système existant"
mission: "{mission_name}"
agent: "samourai-existing-system"
created: {date}
updated: {date}
status: draft
sources:
  - "{liste des documents analysés}"
---

# Analyse du système existant

## 1. Vue d'ensemble

{Description synthétique du SI existant — minimum 3 paragraphes}

## 2. Composants applicatifs

| Composant | Type | Technologie | Rôle | Criticité |
|-----------|------|-------------|------|-----------|
| {nom} | {app/service/module} | {techno} | {rôle} | {haute/moyenne/basse} |

{Paragraphe d'analyse pour chaque composant critique}

## 3. Stack technique

| Couche | Technologies | Version | Statut | Fin de support |
|--------|-------------|---------|--------|----------------|
| Frontend | {techno} | {version} | {actif/obsolète} | {date si connue} |
| Backend | {techno} | {version} | {actif/obsolète} | {date si connue} |
| Données | {techno} | {version} | {actif/obsolète} | {date si connue} |
| Infra | {techno} | {version} | {actif/obsolète} | {date si connue} |

## 4. Flux et intégrations

| Source | Destination | Protocole | Données | Fréquence | Criticité |
|--------|------------|-----------|---------|-----------|-----------|
| {composant} | {composant} | {REST/MQ/batch} | {type} | {temps réel/batch} | {haute/moyenne/basse} |

{Analyse détaillée des patterns d'intégration et de leurs forces/faiblesses}

## 5. Infrastructure

{Description de l'hébergement, réseau, environnements — minimum 3 paragraphes}

## 6. Points de douleur identifiés

| # | Problème | Impact | Composants concernés | Preuves |
|---|----------|--------|---------------------|---------|
| 1 | {problème} | {impact} | {composants} | {source/document} |

{Paragraphe d'analyse pour chaque point de douleur majeur}

## 7. Matrice de maturité

| Composant | Maturité technique | Documentation | Observabilité | Score global |
|-----------|-------------------|---------------|---------------|-------------|
| {nom} | {1-5} | {1-5} | {1-5} | {moyenne} |

## 8. Synthèse et recommandations préliminaires

{Points d'attention pour la conception de la cible — minimum 3 paragraphes}
```

Utiliser le **Write tool** pour créer le fichier.

### Mode mise à jour

En mode mise à jour (Phase 5) : lire la version existante de `existant.md`, modifier uniquement les sections impactées, mettre à jour le frontmatter (`updated: {date}`, `status: draft`), ajouter `_Modifié le {date} — Raison : {raison}_` en début de section modifiée, vérifier la cohérence globale et relancer la revue.

## Phase 4 : Validation et retour

### Checklist de validation avant retour

Avant de retourner le protocole, vérifier :

| Critère | Vérifié |
|---------|---------|
| Toutes les sections du template sont remplies | ☐ |
| Chaque composant est documenté avec son rôle et sa technologie | ☐ |
| Les flux sont cartographiés avec protocoles et fréquence | ☐ |
| Les points de douleur sont argumentés avec preuves | ☐ |
| Les sources documentaires sont citées dans le frontmatter | ☐ |
| La terminologie est cohérente avec le contexte métier | ☐ |
| Le livrable est en francais | ☐ |

Si un critère n'est pas satisfait, retourner `status: partiel` avec l'explication.

### Retour à l'orchestrateur

Retourner le protocole standardisé :

```yaml
status: succès | partiel | bloqué | échec
deliverable: "{mission_dir}/analyses/synthese-existant.md"
summary: "{résumé en 2-3 phrases : n composants, m flux, k points de douleur identifiés}"
alerts:
  - "{incohérences entre documents, hypothèses prises, questions pour l'architecte}"
```

- `partiel` si certains documents sont incomplets ou contradictoires
- `échec` si aucun document exploitable n'est disponible dans `input/`

## Règles

- Chaque affirmation doit être traçable à un document source.
- Ne pas inventer de composants ou de flux non documentés — signaler les zones d'ombre.
- Référencer les analyses précédentes par lien.
- Contenu en francais.
