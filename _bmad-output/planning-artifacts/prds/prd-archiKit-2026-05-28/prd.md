---
title: "Samourai ArchiKit"
status: final
created: 2026-05-28
updated: 2026-05-28
---

# PRD: Samourai ArchiKit

## 0. Document Purpose

Ce PRD est destiné à l'équipe de développement interne et sert de spécification fonctionnelle pour la V1 de Samourai ArchiKit — un kit CLI d'architecture SI assisté par agents IA. Il s'appuie sur le product brief finalisé le 2026-05-28 (`_bmad-output/planning-artifacts/briefs/brief-archiKit-2026-05-28/brief.md`). Les features sont groupées avec des FRs numérotés globalement. Les termes du glossaire sont utilisés verbatim.

## 1. Vision

Samourai ArchiKit est un workflow multi-agents spécialisé qui permet aux architectes SI en ESN de produire des livrables d'architecture complets, structurés et cohérents en une fraction du temps actuel. L'outil prend en entrée un besoin métier, un existant technique ou une idée projet, et produit en sortie des DAT, HLD/LLD, notes de cadrage, matrices de décision, diagrammes Mermaid, et tout livrable d'architecture standard.

L'architecte ne cherche plus manuellement les bonnes pratiques, ne structure plus ses documents depuis zéro, et ne maintient plus ses diagrammes à la main. Les agents font la recherche, proposent des options, et guident les décisions. Le contrôle reste hybride : l'architecte choisit d'être guidé pas à pas ou de laisser les agents produire en autonomie.

## 2. Target User

### 2.1 Jobs To Be Done

- **Produire un DAT clean et structuré** sans repartir de zéro à chaque mission
- **Obtenir les bonnes pratiques d'une techno** sans chercher sur internet (ex: installer Cassandra — contraintes, incompatibilités, patterns recommandés)
- **Prendre des décisions d'architecture éclairées** avec des options argumentées et des matrices de décision
- **Maintenir la cohérence documentaire** quand l'architecture évolue (flux, diagrammes, matrices)
- **Parser et intégrer l'existant** (Word, Excel, DrawIO, Archimate) dans le workflow sans ressaisie

### 2.2 Non-Users (v1)

- Développeurs sans responsabilité architecturale
- Chefs de projet qui veulent un simple suivi (pas de production de livrables d'archi)
- Architectes qui n'ont pas accès à un environnement CLI

### 2.3 Key User Journeys

- **UJ-1. Karim produit un DAT pour une installation Cassandra chez un client.**
  - **Persona + contexte :** Karim, architecte SI senior en ESN, en mission chez un client banque qui veut migrer vers Cassandra.
  - **Entry state :** CLI ouvert, aucun document existant — juste le besoin verbal du client.
  - **Path :** (1) Karim décrit le besoin à l'orchestrateur. (2) Les agents lancent la recherche technique sur Cassandra (contraintes, bonnes pratiques, patterns de déploiement bancaire). (3) L'agent solution-architect propose 3 options d'architecture avec matrice de décision. (4) Karim valide l'option 2 au checkpoint. (5) Les agents produisent le DAT complet avec diagrammes Mermaid.
  - **Climax :** Le DAT structuré est généré en markdown avec tous les diagrammes, prêt à être livré.
  - **Resolution :** Karim a un DAT complet, cohérent, qu'il peut exporter ou adapter.

- **UJ-2. Nadia met à jour une architecture existante après un changement de périmètre.**
  - **Persona + contexte :** Nadia, architecte en ESN, a un DAT existant (Word + diagrammes DrawIO) qui doit évoluer suite à l'ajout d'un nouveau flux.
  - **Entry state :** CLI ouvert, documents existants fournis en entrée.
  - **Path :** (1) Nadia fournit le Word et le DrawIO existants. (2) L'agent existing-system-analyst parse et extrait la structure actuelle. (3) Nadia décrit le changement. (4) Les agents identifient les impacts, proposent les modifications. (5) Les agents mettent à jour les diagrammes et le DAT.
  - **Climax :** Le DAT mis à jour reflète le changement avec traçabilité des modifications.
  - **Resolution :** Tous les artefacts sont synchronisés, les diagrammes à jour.

## 3. Glossaire

- **DAT** — Dossier d'Architecture Technique. Livrable principal décrivant l'architecture cible, les choix techniques, les contraintes et les diagrammes associés.
- **HLD** — High Level Design. Vue macro de l'architecture sans détail d'implémentation.
- **LLD** — Low Level Design. Vue détaillée avec spécifications d'implémentation.
- **ADR** — Architecture Decision Record. Document de décision argumenté (contexte, options, décision, conséquences).
- **Agent** — Composant logiciel spécialisé dans un rôle d'architecture, piloté par LLM, qui exécute une tâche précise dans le workflow.
- **Orchestrateur** — Agent maître qui pilote le cadrage, distribue le travail aux agents spécialisés, et assure la cohérence globale.
- **Checkpoint** — Point de validation humaine dans le workflow où l'architecte revoit et valide/corrige avant de poursuivre.
- **Livrable** — Document de sortie structuré produit par le workflow (DAT, HLD, LLD, note de cadrage, etc.).
- **Mission** — Contexte client dans lequel l'architecte opère en ESN.
- **Matrice de décision** — Tableau comparatif pondéré de plusieurs options d'architecture selon des critères définis.

## 4. Features

### 4.1 Entrées multi-formats

**Description :** Le système accepte des entrées variées : besoin verbal (texte libre), documents existants (Word .docx, Excel .xlsx, fichiers DrawIO .drawio, fichiers Archimate). Les documents sont parsés et leur contenu structuré est extrait pour alimenter le workflow. Réalise UJ-1 (entrée verbale) et UJ-2 (documents existants).

**Functional Requirements:**

#### FR-1: Saisie de besoin verbal

L'architecte peut décrire son besoin en texte libre en CLI. L'orchestrateur extrait le contexte (techno cible, contraintes, périmètre).

**Consequences (testable):**
- Le système accepte un input texte libre et en extrait au minimum : technologie(s) concernée(s), type de livrable attendu, contraintes explicites.
- Si l'input est insuffisant, l'orchestrateur pose des questions de clarification.

#### FR-2: Parsing de documents Word (.docx)

Le système parse un fichier .docx et en extrait la structure (titres, paragraphes, tableaux, images référencées).

**Consequences (testable):**
- Un .docx fourni en entrée produit une représentation structurée exploitable par les agents.
- Les tableaux sont extraits avec préservation des colonnes/lignes.

#### FR-3: Parsing de documents Excel (.xlsx)

Le système parse un fichier .xlsx et en extrait les données structurées (feuilles, colonnes, données).

**Consequences (testable):**
- Un .xlsx avec des flux ou matrices produit une représentation exploitable.
- Les noms de feuilles et en-têtes de colonnes sont préservés.

#### FR-4: Parsing de fichiers DrawIO (.drawio)

Le système parse un fichier .drawio (XML) et en extrait les composants, connexions et labels.

**Consequences (testable):**
- Un diagramme DrawIO produit une liste de composants et leurs relations.

#### FR-5: Parsing de fichiers Archimate

Le système parse un fichier Archimate et en extrait les éléments d'architecture et leurs relations.

**Consequences (testable):**
- Les couches (business, application, technology) et leurs relations sont extraites.

**Notes:** [ASSUMPTION] Le parsing n'a pas besoin d'être parfait en V1 — une extraction "best effort" avec possibilité de correction manuelle est acceptable.

---

### 4.2 Recherche technique automatisée

**Description :** Les agents effectuent la recherche technique à la place de l'architecte — bonnes pratiques, contraintes, incompatibilités, patterns de déploiement, benchmarks — pour une technologie ou un contexte donné. Réalise UJ-1.

**Functional Requirements:**

#### FR-6: Recherche contextuelle par technologie

Quand une technologie cible est identifiée, les agents recherchent automatiquement : bonnes pratiques d'installation/déploiement, contraintes connues, incompatibilités, patterns recommandés.

**Consequences (testable):**
- Pour une techno donnée (ex: Cassandra), le système produit un résumé structuré des contraintes et bonnes pratiques.
- Les sources sont citées ou traçables.

#### FR-7: Recherche contextuelle par domaine

Les agents adaptent la recherche au domaine métier du client (banque, santé, retail, etc.) pour intégrer les contraintes sectorielles.

**Consequences (testable):**
- Si le contexte est "banque", les contraintes réglementaires (PCI-DSS, etc.) sont incluses dans l'analyse.

---

### 4.3 Orchestration multi-agents

**Description :** Un agent orchestrateur pilote le workflow complet : il identifie les agents nécessaires selon le besoin, distribue le travail, collecte les résultats, et assure la cohérence du livrable final. La liste d'agents est modulaire — seuls ceux pertinents à la mission sont activés.

**Functional Requirements:**

#### FR-8: Activation sélective des agents

L'orchestrateur détermine quels agents activer selon le besoin exprimé et le type de livrable demandé.

**Consequences (testable):**
- Une demande de DAT pure infra n'active pas le data-architect si aucun flux de données n'est en jeu.
- L'architecte peut voir quels agents sont actifs pour la mission en cours.

#### FR-9: Distribution et collecte du travail

L'orchestrateur distribue les tâches aux agents actifs et agrège leurs résultats en un livrable cohérent.

**Consequences (testable):**
- Chaque agent produit sa contribution dans un format structuré.
- L'orchestrateur détecte les contradictions entre agents et les signale.

#### FR-10: Mode hybride — checkpoints configurables

L'architecte peut configurer le niveau de contrôle : checkpoints à chaque décision clé (guidé), ou production autonome avec validation finale.

**Consequences (testable):**
- En mode guidé : l'orchestrateur s'arrête et demande validation avant chaque décision d'architecture.
- En mode autonome : le workflow produit le livrable complet, l'architecte valide à la fin.
- Le mode est configurable par mission ou par livrable.

---

### 4.4 Aide à la décision

**Description :** Les agents proposent des options d'architecture argumentées avec matrices de décision, permettant à l'architecte de faire des choix éclairés sans tout analyser manuellement. Réalise UJ-1.

**Functional Requirements:**

#### FR-11: Proposition d'options d'architecture

L'agent solution-architect propose au minimum 2 options d'architecture avec avantages/inconvénients pour chaque choix structurant.

**Consequences (testable):**
- Chaque option est accompagnée d'une justification et de trade-offs explicites.

#### FR-12: Génération de matrices de décision

Le système produit des matrices de décision pondérées comparant les options selon des critères pertinents.

**Consequences (testable):**
- La matrice contient : critères, poids, scores par option, score total.
- Les critères sont adaptés au contexte (performance, coût, sécurité, maintenabilité, etc.).

#### FR-13: Production d'ADR

Pour chaque décision structurante validée, le decision-record-writer produit un ADR (contexte, options considérées, décision, conséquences).

**Consequences (testable):**
- Chaque ADR suit un format standardisé.
- L'ADR référence la matrice de décision associée si elle existe.

---

### 4.5 Génération de livrables

**Description :** Le système produit l'ensemble des livrables d'architecture structurés demandés — en markdown, avec diagrammes Mermaid intégrés.

**Functional Requirements:**

#### FR-14: Génération de DAT complet

Le dat-writer assemble un DAT structuré incluant : contexte, architecture cible, composants, flux, choix techniques, contraintes, risques, diagrammes.

**Consequences (testable):**
- Le DAT suit une structure standardisée et cohérente.
- Toutes les sections obligatoires sont présentes.

#### FR-15: Génération HLD / LLD

Le système produit des documents HLD (vue macro) et LLD (vue détaillée) distincts selon le besoin.

**Consequences (testable):**
- Le HLD ne contient pas de détails d'implémentation.
- Le LLD référence le HLD et détaille chaque composant.

#### FR-16: Note de cadrage

Le système produit une note de cadrage synthétique (objectifs, périmètre, contraintes, planning macro, gouvernance).

**Consequences (testable):**
- La note de cadrage tient sur 2-3 pages max.

#### FR-17: Diagrammes Mermaid

Le diagram-writer produit des diagrammes Mermaid (architecture, séquence, flux, déploiement) intégrés dans les livrables.

**Consequences (testable):**
- Les diagrammes sont du Mermaid valide (parsable sans erreur).
- Chaque vue architecture majeure a un diagramme associé.

#### FR-18: Analyse risques / contraintes / hypothèses

Le risk-analyst produit une section structurée : risques identifiés (probabilité, impact, mitigation), contraintes, hypothèses.

**Consequences (testable):**
- Chaque risque a : description, probabilité, impact, stratégie de mitigation.

#### FR-19: Backlog technique

Le système produit un backlog technique dérivé de l'architecture : tâches de mise en œuvre, ordonnancées par dépendances.

**Consequences (testable):**
- Chaque item du backlog référence le composant d'architecture concerné.

#### FR-20: Plan de transformation

Pour les projets de migration/évolution, le système produit un plan de transformation (phases, jalons, dépendances).

**Consequences (testable):**
- Le plan inclut des phases séquencées avec critères de passage.

---

### 4.6 Mise à jour de documents existants

**Description :** Quand l'architecture évolue, le système met à jour les livrables existants (flux, diagrammes, matrices) en maintenant la cohérence. Réalise UJ-2.

**Functional Requirements:**

#### FR-21: Détection d'impact

Quand un changement est décrit, les agents identifient les documents et sections impactés.

**Consequences (testable):**
- Le système liste les artefacts à modifier avant d'appliquer le changement.

#### FR-22: Mise à jour des diagrammes

Les diagrammes Mermaid existants sont mis à jour pour refléter les changements d'architecture.

**Consequences (testable):**
- Le diagramme mis à jour reste du Mermaid valide.
- Les composants ajoutés/supprimés/modifiés sont visibles dans le diff.

#### FR-23: Traçabilité des modifications

Chaque modification est tracée : quoi a changé, pourquoi, quand.

**Consequences (testable):**
- Un changelog est maintenu par livrable.

---

### 4.7 Revue et cohérence

**Description :** L'agent reviewer critique la cohérence globale du livrable final — entre sections, entre diagrammes et texte, entre décisions et contraintes.

**Functional Requirements:**

#### FR-24: Revue de cohérence inter-sections

Le reviewer vérifie que les sections du livrable ne se contredisent pas et que les diagrammes reflètent le texte.

**Consequences (testable):**
- Les incohérences détectées sont signalées avec référence aux sections concernées.

#### FR-25: Revue de complétude

Le reviewer vérifie que toutes les sections obligatoires sont renseignées et que les référencements croisés (ADR ↔ matrice ↔ DAT) sont cohérents.

**Consequences (testable):**
- Les sections manquantes ou vides sont signalées.

## 5. Non-Goals (Explicit)

- **Pas une GUI** — V1 est CLI uniquement via OpenCode
- **Pas un outil collaboratif temps réel** — un seul architecte à la fois
- **Pas un outil de ticketing** — pas d'intégration Jira/Azure DevOps
- **Pas un export automatique** — pas de push vers Confluence/SharePoint
- **Pas un remplaçant de l'architecte** — l'outil assiste, il ne décide pas à la place de l'humain
- **Pas un outil de modélisation graphique** — les diagrammes sont en Mermaid texte, pas en WYSIWYG

## 6. MVP Scope

### 6.1 In Scope

- CLI local via OpenCode (agents BMad)
- Workflow multi-agents orchestré (liste modulaire)
- Entrées : besoin verbal + documents existants (Word, Excel, DrawIO, Archimate)
- Sorties : DAT, HLD/LLD, note de cadrage, ADR, matrices de décision, risques/contraintes/hypothèses, diagrammes Mermaid, backlog technique, plan de transformation
- Mode hybride (guidé / autonome configurable)
- Recherche technique automatisée
- Revue de cohérence automatique
- Mise à jour de livrables existants

### 6.2 Out of Scope for MVP

- Interface web ou desktop — CLI suffit pour les architectes cibles
- Templates par client/secteur — V2, capitalisation inter-missions
- Apprentissage sur les missions passées — V2
- Export vers des formats propriétaires (PowerPoint, Visio) — markdown + Mermaid suffit en V1
- Intégration CI/CD ou pipeline documentaire automatisé

## 7. Success Metrics

**Primary**
- **SM-1**: Temps de production d'un DAT complet < 4h (vs. jours actuellement). Valide FR-14, FR-17, FR-18.
- **SM-2**: 100% des diagrammes Mermaid générés sont valides (parsables sans erreur). Valide FR-17.

**Secondary**
- **SM-3**: L'architecte ne fait aucune recherche manuelle sur internet pour les contraintes d'une techno couverte. Valide FR-6, FR-7.
- **SM-4**: Cohérence inter-sections validée par le reviewer sans correction manuelle dans >80% des cas. Valide FR-24, FR-25.

**Counter-metrics (do not optimize)**
- **SM-C1**: Nombre de checkpoints humains — ne pas réduire pour gagner en vitesse au détriment du contrôle. Contrebalance SM-1.

## 8. Open Questions

1. Quel(s) LLM(s) backend pour les agents ? (GPT-4, Claude, local ?)
2. Comment gérer les limites de contexte pour des documents existants volumineux ?
3. Faut-il un format de template de DAT configurable par client/ESN dès la V1 ?
4. Le parsing Archimate — quel format exact (Open Exchange XML ? .archimate ?) ?
5. Quelle stratégie de cache/persistance pour les résultats de recherche technique ?

## 9. Assumptions Index

- §4.1 Notes — Le parsing n'a pas besoin d'être parfait en V1 ; extraction "best effort" avec correction manuelle acceptable.
- §4.2 — Les agents ont accès à internet ou à une base de connaissances technique pour la recherche.
- §4.3 — OpenCode supporte l'orchestration multi-agents (subagents / task tool).
- §4.5 — Le markdown + Mermaid est un format de sortie acceptable pour les clients ESN (pas besoin de Word en V1).

---

## Cross-Cutting NFRs

### Performance
- La génération d'un DAT complet (hors temps de validation humaine) ne doit pas dépasser 30 minutes de traitement agent.
- Le parsing d'un document Word/Excel de taille standard (<50 pages / <10 feuilles) doit prendre moins de 30 secondes.

### Fiabilité
- Si un agent échoue, l'orchestrateur doit pouvoir continuer avec les agents restants et signaler la lacune.
- Les livrables partiels sont sauvegardés — pas de perte de travail en cas d'interruption.

### Extensibilité
- Ajouter un nouvel agent spécialisé ne doit pas nécessiter de modifier l'orchestrateur (architecture plugin).
- Les templates de livrables sont configurables sans toucher au code des agents.

## Risk and Mitigations

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Limites de contexte LLM sur gros documents | Haute | Moyen | Chunking + extraction ciblée par subagents |
| Parsing DrawIO/Archimate imparfait | Moyenne | Moyen | Mode "best effort" + correction manuelle + itérations V2 |
| Incohérence entre agents | Moyenne | Haut | Agent reviewer + checkpoints humains |
| Dépendance à la connectivité internet pour la recherche | Moyenne | Moyen | Cache des résultats + mode offline dégradé |
| Hallucinations sur les contraintes techniques | Moyenne | Haut | Sources citées + validation humaine obligatoire sur les décisions |
