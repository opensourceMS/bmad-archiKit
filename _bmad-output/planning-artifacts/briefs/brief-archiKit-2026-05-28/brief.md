---
title: "Samourai ArchiKit"
status: final
created: 2026-05-28
updated: 2026-05-28
---

# Product Brief: Samourai ArchiKit

## Résumé exécutif

Samourai ArchiKit est un kit d'architecture SI assisté par agents IA, conçu pour les architectes en ESN. Il transforme un besoin métier, un existant technique ou une idée projet en livrables d'architecture structurés (DAT, HLD/LLD, notes de cadrage, matrices de décision, diagrammes Mermaid, etc.) via un workflow multi-agents orchestré en CLI.

L'outil élimine le travail répétitif — recherche technique, structuration de documents, génération de diagrammes — et guide l'architecte dans ses prises de décision, tout en lui laissant le contrôle sur les choix stratégiques.

Environnement : CLI local via OpenCode. Outil interne, non commercial.

## Le problème

Aujourd'hui, produire un DAT ou tout livrable d'architecture en ESN, c'est :

- **Tout écrire à la main** — chaque mission repart de zéro, même pour des patterns récurrents (installation Cassandra, migration cloud, mise en place d'un bus d'événements)
- **Chercher soi-même** — l'architecte passe du temps sur internet pour trouver les bonnes pratiques, les incompatibilités, les contraintes d'une techno donnée
- **Structurer sans guide** — chaque architecte a sa propre structure de DAT, pas de cohérence entre les missions
- **Maintenir les documents** — quand l'architecture évolue, il faut mettre à jour manuellement les flux dans Excel, Word, les diagrammes dans DrawIO/Archimate
- **Répétitivité** — les sections risques, hypothèses, contraintes, matrices de décision suivent des patterns connus mais sont réécrites à chaque fois

Le coût : du temps perdu, des livrables incohérents, et une qualité qui dépend entièrement de la rigueur individuelle de l'architecte.

## La solution

Un workflow multi-agents spécialisés, orchestré en CLI, qui :

1. **Accepte des entrées variées** — besoin verbal, cahier des charges client, documents existants (Word, Excel, Archimate, DrawIO)
2. **Parse et analyse l'existant** — lecture et extraction d'information depuis les documents fournis
3. **Fait la recherche à la place de l'architecte** — les agents consultent les sources techniques, identifient les contraintes, les incompatibilités, les bonnes pratiques
4. **Guide la prise de décision** — présente des options, des matrices de décision, et accompagne l'architecte dans ses choix
5. **Produit des livrables structurés** — DAT, HLD, LLD, notes de cadrage, diagrammes Mermaid, backlog technique, etc.
6. **Met à jour les documents existants** — synchronise les changements dans les flux et diagrammes existants

### Agents spécialisés

Le système repose sur une équipe d'agents aux rôles complémentaires :

| Agent | Rôle |
|-------|------|
| architecture-orchestrator | Pilote le cadrage, distribue le travail, assure la cohérence |
| business-context-analyst | Comprend le besoin métier et le contexte client |
| existing-system-analyst | Analyse l'existant technique (documents, systèmes) |
| solution-architect | Propose l'architecture cible |
| integration-architect | Traite APIs, flux, dépendances inter-systèmes |
| security-architect | Analyse sécurité, IAM, conformité |
| cloud-infra-architect | Traite infra, déploiement, réseau |
| data-architect | Traite stockage, données, flux de données |
| risk-analyst | Identifie risques, limites, hypothèses |
| decision-record-writer | Produit les ADR / décisions argumentées |
| diagram-writer | Génère les vues architecture en Mermaid |
| dat-writer | Assemble et produit le DAT complet |
| reviewer | Critique la cohérence globale du livrable |

La liste d'agents est modulaire — selon la mission, seuls les agents pertinents sont activés par l'orchestrateur.

## Ce qui le rend différent

- **Spécialisé architecture SI** — ce n'est pas un assistant générique, c'est un workflow taillé pour les livrables d'architecture en contexte ESN
- **Multi-agents orchestrés** — chaque agent a un rôle précis, pas un seul LLM qui fait tout
- **Parsing de l'existant** — capacité à lire Word, Excel, DrawIO, Archimate pour intégrer l'existant dans le workflow
- **Contrôle hybride** — l'architecte peut être guidé pas à pas ou laisser les agents produire en autonomie selon le livrable et la mission
- **Cohérence structurelle** — les livrables suivent une structure standardisée, quelle que soit la mission

## Qui l'utilise

**Utilisateur principal** : Architecte SI en ESN

- En mission chez un client
- Doit produire des livrables d'architecture (DAT, HLD, LLD) dans des délais serrés
- Connait son métier mais perd du temps sur le travail répétitif et la mise en forme
- Veut un outil qui fait le gros du travail structurel et de recherche, tout en gardant la main sur les décisions

Utilisateur secondaire : Tech lead ou consultant technique qui doit produire un livrable d'architecture ponctuel sans être architecte de métier.

## Critères de succès

- Un DAT complet produit en **heures au lieu de jours**
- Livrables structurellement cohérents d'une mission à l'autre
- L'architecte ne cherche plus manuellement les contraintes/bonnes pratiques d'une techno
- Les diagrammes Mermaid sont générés automatiquement et à jour
- Les documents existants (Word, Excel) peuvent être parsés et intégrés au workflow

## Périmètre V1

**Inclus :**
- CLI local via OpenCode
- Workflow multi-agents avec les agents listés (modulaires, activés selon le besoin)
- Entrées : besoin verbal, documents existants (Word, Excel, DrawIO, Archimate)
- Sorties : note de cadrage, DAT, HLD/LLD, matrices de décision, risques/contraintes/hypothèses, diagrammes Mermaid, ADR, backlog technique
- Mode hybride : checkpoints configurables par livrable
- Recherche technique automatisée par les agents

**Exclu (V1) :**
- Interface web ou GUI
- Collaboration multi-utilisateurs en temps réel
- Intégration directe avec des outils de ticketing (Jira, Azure DevOps)
- Export automatique vers Confluence/SharePoint

## Vision

Si Samourai ArchiKit fonctionne, il devient le **compagnon standard de tout architecte SI en mission** — un outil qui capitalise sur les missions passées, apprend les patterns de l'organisation, et réduit le temps de production de livrables d'architecture de jours à heures. À terme : templates par client/secteur, capitalisation inter-missions, et potentiellement un mode collaboratif pour les équipes d'architecture.
