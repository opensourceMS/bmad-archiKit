---
stepsCompleted: [1, 2, 3, 4]
inputDocuments:
  - planning-artifacts/prds/prd-archiKit-2026-05-28/prd.md
  - planning-artifacts/architecture.md
---

# Samourai ArchiKit - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for Samourai ArchiKit, decomposing the requirements from the PRD and Architecture into implementable stories.

## Requirements Inventory

### Functional Requirements

- FR-1: Saisie de besoin verbal en texte libre — l'architecte décrit son besoin en CLI, l'orchestrateur extrait le contexte
- FR-2: Parsing de documents Word (.docx) — extraction structure, titres, paragraphes, tableaux
- FR-3: Parsing de documents Excel (.xlsx) — extraction données structurées, feuilles, colonnes
- FR-4: Parsing de fichiers DrawIO (.drawio) — extraction composants, connexions, labels depuis XML
- FR-5: Parsing de fichiers Archimate — extraction éléments d'architecture et relations
- FR-6: Recherche contextuelle par technologie — bonnes pratiques, contraintes, incompatibilités
- FR-7: Recherche contextuelle par domaine métier — contraintes sectorielles (banque, santé, etc.)
- FR-8: Activation sélective des agents — l'orchestrateur détermine quels agents activer selon le besoin
- FR-9: Distribution et collecte du travail — l'orchestrateur distribue les tâches et agrège les résultats
- FR-10: Mode hybride — checkpoints configurables entre guidé et autonome
- FR-11: Proposition d'options d'architecture — au minimum 2 options avec avantages/inconvénients
- FR-12: Génération de matrices de décision — critères pondérés, scores par option
- FR-13: Production d'ADR — contexte, options, décision, conséquences
- FR-14: Génération de DAT complet — contexte, architecture cible, composants, flux, choix, contraintes, risques, diagrammes
- FR-15: Génération HLD / LLD — vue macro et vue détaillée
- FR-16: Note de cadrage — objectifs, périmètre, contraintes, planning macro, gouvernance
- FR-17: Diagrammes Mermaid — architecture, séquence, flux, déploiement
- FR-18: Analyse risques / contraintes / hypothèses — probabilité, impact, mitigation
- FR-19: Backlog technique — tâches de mise en œuvre ordonnancées par dépendances
- FR-20: Plan de transformation — phases, jalons, dépendances
- FR-21: Détection d'impact — identification des documents et sections impactés par un changement
- FR-22: Mise à jour des diagrammes Mermaid existants
- FR-23: Traçabilité des modifications — changelog par livrable
- FR-24: Revue de cohérence inter-sections — pas de contradictions entre sections et diagrammes
- FR-25: Revue de complétude — toutes sections obligatoires renseignées, référencements croisés cohérents

### NonFunctional Requirements

- NFR-1: DAT complet en <30 min de traitement agent
- NFR-2: Parsing <30s pour documents standard (<50 pages / <10 feuilles)
- NFR-3: Résilience aux échecs d'agents — le workflow continue avec les agents restants
- NFR-4: Sauvegarde des livrables partiels — pas de perte en cas d'interruption
- NFR-5: Architecture plugin — ajout d'agent sans modifier l'orchestrateur
- NFR-6: Templates de livrables configurables sans toucher au code des agents

### Additional Requirements

- AR-1: Créer la structure workspace mission (dossiers par livrable)
- AR-2: Implémenter les scripts Python de parsing (python-docx, openpyxl, lxml)
- AR-3: Créer le build_index.py pour index structuré + extracts
- AR-4: Créer l'agent-registry.md de l'orchestrateur
- AR-5: Implémenter le protocole orchestrateur ↔ agent (prompt standardisé + retour Task tool)
- AR-6: Créer les templates de livrables (DAT, HLD, LLD, ADR, matrices, etc.)
- AR-7: Implémenter le changelog.md par mission (traçabilité)
- AR-8: Implémenter le frontmatter YAML sur chaque livrable produit

### UX Design Requirements

N/A — CLI uniquement, pas d'interface graphique.

### FR Coverage Map

FR-1:  Epic 1 — Saisie verbale (orchestrateur minimal)
FR-2:  Epic 1 — Parser Word
FR-3:  Epic 1 — Parser Excel
FR-4:  Epic 1 — Parser DrawIO
FR-5:  Epic 1 — Parser Archimate
FR-6:  Epic 2 — Recherche par technologie
FR-7:  Epic 2 — Recherche par domaine
FR-8:  Epic 2 — Activation sélective agents
FR-9:  Epic 2 — Distribution/collecte travail
FR-10: Epic 2 — Mode hybride
FR-11: Epic 3 — Options d'architecture
FR-12: Epic 3 — Matrices de décision
FR-13: Epic 3 — Production ADR
FR-14: Epic 4 — DAT complet
FR-15: Epic 4 — HLD/LLD
FR-16: Epic 4 — Note de cadrage
FR-17: Epic 4 — Diagrammes Mermaid
FR-18: Epic 4 — Risques/contraintes/hypothèses
FR-19: Epic 4 — Backlog technique
FR-20: Epic 4 — Plan de transformation
FR-21: Epic 5 — Détection d'impact
FR-22: Epic 5 — MAJ diagrammes
FR-23: Epic 5 — Traçabilité
FR-24: Epic 6 — Revue cohérence
FR-25: Epic 6 — Revue complétude

## Epic List

### Epic 1 : Fondations et infrastructure
L'architecte peut initialiser une mission et le workspace se crée automatiquement avec la bonne structure. Les scripts de parsing sont disponibles.
**FRs couverts :** FR-1, FR-2, FR-3, FR-4, FR-5 + AR-1, AR-2, AR-3, AR-7, AR-8

### Epic 2 : Orchestration et analyse
L'architecte décrit un besoin et l'orchestrateur active les bons agents d'analyse (business-context, existing-system). Les agents recherchent les informations techniques et produisent une analyse du contexte.
**FRs couverts :** FR-6, FR-7, FR-8, FR-9, FR-10 + AR-4, AR-5

### Epic 3 : Aide à la décision
L'architecte reçoit des propositions d'architecture argumentées avec matrices de décision et ADR formalisés.
**FRs couverts :** FR-11, FR-12, FR-13 + AR-6 (templates ADR/matrices)

### Epic 4 : Génération de livrables
L'architecte obtient un DAT complet, HLD/LLD, note de cadrage, diagrammes Mermaid, analyse de risques, backlog technique et plan de transformation — le tout structuré et cohérent.
**FRs couverts :** FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20 + AR-6 (templates livrables)

### Epic 5 : Mise à jour et traçabilité
L'architecte peut modifier une architecture existante et le système détecte les impacts, met à jour les diagrammes et trace les changements.
**FRs couverts :** FR-21, FR-22, FR-23

### Epic 6 : Revue et cohérence
Le reviewer vérifie automatiquement la cohérence et la complétude de l'ensemble des livrables produits.
**FRs couverts :** FR-24, FR-25

---

## Epic 1 : Fondations et infrastructure

L'architecte peut initialiser une mission et le workspace se crée automatiquement avec la bonne structure. Les scripts de parsing sont disponibles pour extraire le contenu de documents existants.

### Story 1.1 : Création du workspace mission

As a architecte SI,
I want initialiser une nouvelle mission en CLI avec un nom et une date,
So that le workspace mission est créé automatiquement avec la bonne arborescence de dossiers.

**Acceptance Criteria:**

**Given** l'architecte lance une nouvelle mission avec un nom (ex: "cassandra-banque")
**When** l'orchestrateur minimal reçoit la commande
**Then** un dossier `_bmad-output/missions/mission-cassandra-banque-2026-05-28/` est créé
**And** tous les sous-dossiers sont créés (dat/, hld/, lld/, adr/, note-cadrage/, risques/, matrices/, diagrammes/, backlog/, plan-transformation/, input/, input/extracts/)
**And** un fichier `mission.md` est créé avec le frontmatter YAML (titre, date, statut: draft)
**And** un fichier `changelog.md` est initialisé avec l'entrée de création

### Story 1.2 : Parser Word (.docx)

As a architecte SI,
I want fournir un document Word existant en entrée,
So that son contenu structuré est extrait et disponible pour les agents.

**Acceptance Criteria:**

**Given** un fichier .docx est fourni en entrée
**When** le script `parse_docx.py` est exécuté
**Then** les titres, paragraphes et tableaux sont extraits dans `input/extracts/source-{nom}.md`
**And** les tableaux préservent la structure colonnes/lignes en markdown
**And** le traitement prend moins de 30 secondes pour un document de moins de 50 pages
**And** l'index `input/index.md` est mis à jour avec la structure du document

### Story 1.3 : Parser Excel (.xlsx)

As a architecte SI,
I want fournir un fichier Excel existant en entrée,
So that ses données structurées sont extraites et disponibles pour les agents.

**Acceptance Criteria:**

**Given** un fichier .xlsx est fourni en entrée
**When** le script `parse_xlsx.py` est exécuté
**Then** chaque feuille est extraite avec ses en-têtes de colonnes et ses données dans `input/extracts/source-{nom}.md`
**And** les noms de feuilles sont préservés
**And** le traitement prend moins de 30 secondes pour un fichier de moins de 10 feuilles
**And** l'index `input/index.md` est mis à jour

### Story 1.4 : Parser DrawIO (.drawio)

As a architecte SI,
I want fournir un fichier DrawIO existant en entrée,
So that les composants et connexions du diagramme sont extraits et disponibles pour les agents.

**Acceptance Criteria:**

**Given** un fichier .drawio (XML) est fourni en entrée
**When** le script `parse_drawio.py` est exécuté
**Then** les composants (nœuds), connexions (arêtes) et labels sont extraits dans `input/extracts/source-{nom}.md`
**And** les relations entre composants sont préservées
**And** l'index `input/index.md` est mis à jour

### Story 1.5 : Parser Archimate

As a architecte SI,
I want fournir un fichier Archimate existant en entrée,
So that les éléments d'architecture et leurs relations sont extraits et disponibles pour les agents.

**Acceptance Criteria:**

**Given** un fichier Archimate (Open Exchange XML) est fourni en entrée
**When** le script `parse_archimate.py` est exécuté
**Then** les éléments par couche (business, application, technology) sont extraits dans `input/extracts/source-{nom}.md`
**And** les relations entre éléments sont préservées
**And** l'index `input/index.md` est mis à jour

### Story 1.6 : Build Index — index structuré des entrées

As a architecte SI,
I want que tous les documents parsés soient indexés dans un fichier unique,
So that l'orchestrateur et les agents peuvent naviguer les entrées sans tout charger.

**Acceptance Criteria:**

**Given** un ou plusieurs documents ont été parsés dans `input/extracts/`
**When** le script `build_index.py` est exécuté
**Then** un fichier `input/index.md` est produit avec : liste des documents, structure de chaque document (titres, sections), métriques (nombre de pages/feuilles/composants)
**And** chaque section référence le fichier extract correspondant

---

## Epic 2 : Orchestration et analyse

L'architecte décrit un besoin et l'orchestrateur active les bons agents d'analyse. Les agents recherchent les informations techniques et produisent une analyse du contexte.

### Story 2.1 : Agent orchestrateur — activation sélective

As a architecte SI,
I want décrire mon besoin en texte libre et que l'orchestrateur détermine quels agents activer,
So that seuls les agents pertinents à ma mission sont lancés.

**Acceptance Criteria:**

**Given** l'architecte décrit son besoin (ex: "installer Cassandra pour un client banque")
**When** l'orchestrateur analyse le besoin
**Then** il extrait : technologie(s) cible(s), domaine métier, type de livrable attendu, contraintes explicites
**And** il détermine la liste des agents à activer en consultant `agent-registry.md`
**And** il affiche la liste des agents activés à l'architecte
**And** si le besoin est insuffisant, il pose des questions de clarification

### Story 2.2 : Agent registry — registre des agents

As a architecte SI,
I want que l'orchestrateur connaisse tous les agents disponibles et leurs conditions d'activation,
So that l'activation sélective est fiable et extensible.

**Acceptance Criteria:**

**Given** le fichier `agent-registry.md` existe dans les references de l'orchestrateur
**When** un nouvel agent est ajouté au projet
**Then** il suffit de l'ajouter au registre pour qu'il soit activable — pas de modification de l'orchestrateur
**And** chaque entrée du registre contient : nom de l'agent, rôle, conditions d'activation, inputs attendus, outputs produits

### Story 2.3 : Agent business-context — analyse du besoin métier

As a architecte SI,
I want que le contexte métier de ma mission soit analysé automatiquement,
So that les agents suivants travaillent avec une compréhension partagée du besoin.

**Acceptance Criteria:**

**Given** l'orchestrateur a activé le business-context-analyst
**When** l'agent est lancé via Task tool avec le contexte mission
**Then** il produit une analyse structurée dans le workspace : objectifs métier, contraintes client, acteurs concernés
**And** il retourne au Task tool le protocole standardisé (statut, chemin livrable, résumé, alertes)

### Story 2.4 : Agent existing-system — analyse de l'existant

As a architecte SI,
I want que les documents existants fournis soient analysés par un agent spécialisé,
So that l'architecture existante est comprise avant de proposer l'architecture cible.

**Acceptance Criteria:**

**Given** des documents ont été parsés et indexés dans `input/`
**When** l'orchestrateur lance l'existing-system-analyst avec les chemins vers les extracts pertinents
**Then** l'agent produit une synthèse de l'existant : composants, flux, technologies, points de douleur
**And** il retourne le protocole standardisé

### Story 2.5 : Recherche technique via WebFetch

As a architecte SI,
I want que les agents recherchent automatiquement les bonnes pratiques et contraintes d'une technologie,
So that je n'ai pas à chercher sur internet moi-même.

**Acceptance Criteria:**

**Given** une technologie cible est identifiée (ex: Cassandra)
**When** l'agent business-context utilise le WebFetch tool
**Then** il produit un résumé structuré : bonnes pratiques d'installation/déploiement, contraintes connues, incompatibilités, patterns recommandés
**And** les sources sont citées ou traçables

### Story 2.6 : Recherche contextuelle par domaine métier

As a architecte SI,
I want que la recherche technique intègre les contraintes de mon domaine métier,
So that les recommandations sont adaptées au contexte client (banque, santé, retail, etc.).

**Acceptance Criteria:**

**Given** le domaine métier est identifié (ex: banque)
**When** l'agent effectue sa recherche
**Then** les contraintes réglementaires du secteur sont incluses (ex: PCI-DSS pour la banque)
**And** les patterns spécifiques au secteur sont mentionnés

### Story 2.7 : Mode hybride — checkpoints configurables

As a architecte SI,
I want configurer le niveau de contrôle (guidé ou autonome) pour chaque mission,
So that je garde la main sur les décisions clés quand je le souhaite.

**Acceptance Criteria:**

**Given** l'architecte configure le mode (guidé ou autonome) au lancement de la mission
**When** le mode est "guidé"
**Then** l'orchestrateur s'arrête à chaque décision clé et présente : ce qui a été produit, les options, les alertes
**And** l'architecte valide, corrige, ou relance avant la suite
**When** le mode est "autonome"
**Then** le workflow produit tous les livrables sans interruption
**And** l'architecte valide à la fin

### Story 2.8 : Protocole orchestrateur ↔ agent

As a architecte SI,
I want que la communication entre l'orchestrateur et les agents soit standardisée,
So that tous les agents fonctionnent de manière cohérente et interchangeable.

**Acceptance Criteria:**

**Given** l'orchestrateur lance un agent via Task tool
**When** le prompt est construit
**Then** il contient toujours : contexte mission, chemins vers inputs pertinents, décisions prises (ADR), output attendu (type, chemin, template), mode (guidé/autonome)
**And** l'agent retourne toujours : statut (succès/partiel/échec), chemin livrable, résumé (2-3 phrases), alertes

---

## Epic 3 : Aide à la décision

L'architecte reçoit des propositions d'architecture argumentées avec matrices de décision et ADR formalisés.

### Story 3.1 : Agents architectes spécialisés — propositions d'options

As a architecte SI,
I want recevoir au minimum 2 options d'architecture argumentées pour chaque choix structurant,
So that je prends des décisions éclairées avec des trade-offs explicites.

**Acceptance Criteria:**

**Given** l'orchestrateur a activé un ou plusieurs agents architectes (solution, integration, security, cloud-infra, data)
**When** un choix d'architecture est nécessaire
**Then** l'agent propose au minimum 2 options avec : description, avantages, inconvénients, trade-offs
**And** chaque option est argumentée avec le contexte métier et technique de la mission

### Story 3.2 : Génération de matrices de décision

As a architecte SI,
I want que les options soient comparées dans une matrice de décision pondérée,
So that la décision est objectivée et documentée.

**Acceptance Criteria:**

**Given** des options d'architecture sont proposées
**When** l'agent decision-writer génère la matrice
**Then** elle contient : critères, poids (/5), scores par option, score total
**And** les critères sont adaptés au contexte (performance, coût, sécurité, maintenabilité, etc.)
**And** la matrice est écrite dans `matrices/matrice-{sujet}.md` avec frontmatter YAML
**And** le format suit le template défini dans l'architecture

### Story 3.3 : Production d'ADR

As a architecte SI,
I want que chaque décision structurante validée soit formalisée dans un ADR,
So that les décisions sont traçables et argumentées.

**Acceptance Criteria:**

**Given** l'architecte a validé une décision d'architecture
**When** l'agent decision-writer produit l'ADR
**Then** il suit le format standardisé : statut, contexte, options considérées, décision, conséquences
**And** l'ADR est numéroté séquentiellement (adr-001.md, adr-002.md, etc.)
**And** il référence la matrice de décision associée si elle existe
**And** il est écrit dans `adr/` avec frontmatter YAML

### Story 3.4 : Templates ADR et matrices

As a architecte SI,
I want que les templates ADR et matrices soient configurables,
So that je peux adapter le format à mes clients.

**Acceptance Criteria:**

**Given** les templates par défaut existent dans les assets des agents decision-writer
**When** un override est défini dans `_bmad/custom/samourai-decision-writer.toml`
**Then** le template overridé est utilisé à la place du template par défaut
**And** le template par défaut fonctionne sans aucun override

---

## Epic 4 : Génération de livrables

L'architecte obtient un DAT complet, HLD/LLD, note de cadrage, diagrammes Mermaid, analyse de risques, backlog technique et plan de transformation.

### Story 4.1 : Agent dat-writer — DAT complet

As a architecte SI,
I want obtenir un DAT complet et structuré,
So that je peux livrer un dossier d'architecture technique au client.

**Acceptance Criteria:**

**Given** les analyses et décisions des agents précédents sont disponibles dans le workspace
**When** l'orchestrateur lance le dat-writer
**Then** un DAT structuré est produit dans `dat/dat.md` avec : contexte, architecture cible, composants, flux, choix techniques, contraintes, risques, diagrammes
**And** le DAT suit le template défini dans les assets de l'agent
**And** il référence les ADR et matrices existants (pas de reformulation)
**And** il contient un frontmatter YAML complet

### Story 4.2 : Agent hld-writer — High Level Design

As a architecte SI,
I want obtenir un HLD (vue macro) de l'architecture,
So that les parties prenantes non techniques comprennent l'architecture.

**Acceptance Criteria:**

**Given** les analyses et décisions sont disponibles
**When** l'orchestrateur lance le hld-writer
**Then** un HLD est produit dans `hld/hld.md` avec la vue macro de l'architecture
**And** il ne contient pas de détails d'implémentation
**And** il suit le template et le frontmatter YAML

### Story 4.3 : Agent lld-writer — Low Level Design

As a architecte SI,
I want obtenir un LLD (vue détaillée) de l'architecture,
So that les développeurs ont les spécifications d'implémentation.

**Acceptance Criteria:**

**Given** le HLD est produit
**When** l'orchestrateur lance le lld-writer
**Then** un LLD est produit dans `lld/lld.md` avec les spécifications détaillées de chaque composant
**And** il référence le HLD
**And** il suit le template et le frontmatter YAML

### Story 4.4 : Agent cadrage-writer — note de cadrage

As a architecte SI,
I want obtenir une note de cadrage synthétique,
So that le périmètre et les objectifs du projet sont formalisés.

**Acceptance Criteria:**

**Given** le contexte mission et les analyses sont disponibles
**When** l'orchestrateur lance le cadrage-writer
**Then** une note de cadrage est produite dans `note-cadrage/note-cadrage.md`
**And** elle contient : objectifs, périmètre, contraintes, planning macro, gouvernance
**And** elle tient sur 2-3 pages maximum

### Story 4.5 : Agent diagram-writer — diagrammes Mermaid

As a architecte SI,
I want que les diagrammes d'architecture soient générés automatiquement en Mermaid,
So that l'architecture est visualisable sans outil externe.

**Acceptance Criteria:**

**Given** l'architecture cible est définie
**When** l'orchestrateur lance le diagram-writer
**Then** des diagrammes Mermaid sont produits dans `diagrammes/` : architecture, séquence, flux, déploiement selon pertinence
**And** chaque diagramme est du Mermaid valide (parsable sans erreur)
**And** les diagrammes sont référencés dans les livrables (DAT, HLD, LLD)

### Story 4.6 : Agent risk-analyst — risques, contraintes, hypothèses

As a architecte SI,
I want obtenir une analyse structurée des risques, contraintes et hypothèses,
So that les points d'attention sont documentés et les mitigations identifiées.

**Acceptance Criteria:**

**Given** l'architecture et les décisions sont disponibles
**When** l'orchestrateur lance le risk-analyst
**Then** un document est produit dans `risques/risques.md` avec : risques (probabilité, impact, mitigation), contraintes, hypothèses
**And** chaque risque a une stratégie de mitigation

### Story 4.7 : Agent backlog-writer — backlog technique

As a architecte SI,
I want obtenir un backlog technique dérivé de l'architecture,
So that les tâches de mise en œuvre sont identifiées et ordonnancées.

**Acceptance Criteria:**

**Given** l'architecture cible et les composants sont définis
**When** l'orchestrateur lance le backlog-writer
**Then** un backlog est produit dans `backlog/backlog.md` avec les tâches ordonnancées par dépendances
**And** chaque tâche référence le composant d'architecture concerné

### Story 4.8 : Agent transformation-writer — plan de transformation

As a architecte SI,
I want obtenir un plan de transformation pour les projets de migration/évolution,
So that la feuille de route est claire avec phases et jalons.

**Acceptance Criteria:**

**Given** le contexte est un projet de migration ou d'évolution
**When** l'orchestrateur lance le transformation-writer
**Then** un plan est produit dans `plan-transformation/plan.md` avec : phases séquencées, jalons, dépendances, critères de passage
**And** si le contexte n'est pas une migration, l'agent signale que ce livrable n'est pas pertinent

### Story 4.9 : Templates de livrables configurables

As a architecte SI,
I want que tous les templates de livrables soient configurables via customize.toml,
So that je peux adapter les formats à mes clients sans modifier les agents.

**Acceptance Criteria:**

**Given** chaque agent writer a un template par défaut dans ses assets
**When** un override est défini dans `_bmad/custom/samourai-{agent}.toml`
**Then** le template overridé est utilisé
**And** sans override, le template par défaut fonctionne

---

## Epic 5 : Mise à jour et traçabilité

L'architecte peut modifier une architecture existante et le système détecte les impacts, met à jour les diagrammes et trace les changements.

### Story 5.1 : Détection d'impact

As a architecte SI,
I want que le système identifie les documents et sections impactés quand l'architecture évolue,
So that je sais ce qui doit être mis à jour avant d'agir.

**Acceptance Criteria:**

**Given** une mission existante avec des livrables produits
**When** l'architecte décrit un changement (ex: "ajout d'un nouveau flux de données")
**Then** l'orchestrateur liste les artefacts impactés (DAT, diagrammes, risques, etc.) avec les sections concernées
**And** la liste est présentée à l'architecte avant toute modification

### Story 5.2 : Mise à jour des diagrammes Mermaid existants

As a architecte SI,
I want que les diagrammes Mermaid soient mis à jour automatiquement après un changement,
So that les diagrammes restent à jour sans intervention manuelle.

**Acceptance Criteria:**

**Given** un changement d'architecture a été validé
**When** le diagram-writer est relancé
**Then** les diagrammes impactés sont mis à jour dans `diagrammes/`
**And** le Mermaid mis à jour reste valide
**And** les composants ajoutés/supprimés/modifiés sont visibles dans le diff

### Story 5.3 : Traçabilité des modifications

As a architecte SI,
I want que chaque modification soit tracée dans un changelog,
So that l'historique des changements est documenté.

**Acceptance Criteria:**

**Given** un livrable est modifié
**When** la modification est appliquée
**Then** une entrée est ajoutée dans `changelog.md` avec : date, agent responsable, action effectuée, raison
**And** le frontmatter du livrable modifié est mis à jour (date `updated`, statut)

---

## Epic 6 : Revue et cohérence

Le reviewer vérifie automatiquement la cohérence et la complétude de l'ensemble des livrables produits.

### Story 6.1 : Revue de cohérence inter-sections

As a architecte SI,
I want que la cohérence entre les sections et les diagrammes soit vérifiée automatiquement,
So that le livrable final ne contient pas de contradictions.

**Acceptance Criteria:**

**Given** un ou plusieurs livrables ont été produits dans le workspace
**When** l'orchestrateur lance le reviewer
**Then** les incohérences entre sections sont détectées et signalées avec référence aux sections concernées
**And** les contradictions entre diagrammes et texte sont identifiées
**And** le reviewer produit un rapport dans le workspace

### Story 6.2 : Revue de complétude

As a architecte SI,
I want que la complétude des livrables soit vérifiée automatiquement,
So that aucune section obligatoire ne manque et les référencements croisés sont valides.

**Acceptance Criteria:**

**Given** les livrables sont produits
**When** le reviewer analyse la complétude
**Then** les sections manquantes ou vides sont signalées
**And** les référencements croisés sont vérifiés (ADR ↔ matrice ↔ DAT ↔ diagrammes)
**And** le rapport distingue les problèmes critiques des suggestions d'amélioration
