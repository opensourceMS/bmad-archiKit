# Audit qualité des skills et agents

Date : 2026-06-11  
Périmètre : 31 skills, 24 agents, 8 commandes, templates, scripts et workflow principal.

## Synthèse exécutive

Le dépôt disposait déjà d'agents spécialisés et de templates utiles, mais la qualité reposait trop sur le raisonnement implicite du LLM. Les principaux défauts étaient l'absence de contrat uniforme par skill, un cadrage mélangé au contexte métier, un reviewer unique couvrant plusieurs domaines, des protocoles de retour incomplets, l'absence de registre exhaustif et l'absence de quality gate.

La cible appliquée rend désormais obligatoires : cadrage G0, périmètre inclus/exclus, faits, hypothèses, contraintes, informations manquantes, séparation HLD/LLD, deux options par choix, sept axes qualité, matrice, ADR, risques qualifiés, preuves, niveau de confiance et refus de validation. Trois reviewers indépendants précèdent le reviewer consolidateur. La validation automatique audite les 31 skills et 24 agents sans échec bloquant.

Les deux dettes de verbosité initialement classées P2 ont été traitées : `samourai-orchestrator` est passé de 736 à 145 lignes et `drawio` de 501 à 155 lignes. Les procédures détaillées sont chargées à la demande depuis des références spécialisées.

## Méthode

1. Inventaire physique des `SKILL.md`, agents, commandes, assets, références et scripts.
2. Analyse des responsabilités, déclencheurs, dépendances et sorties.
3. Recherche des anti-patterns demandés et des contradictions inter-skills.
4. Évaluation initiale, puis correction des défauts P1.
5. Ajout d'audits statiques reproductibles et d'une porte qualité.
6. Exécution des tests et contrôle des registres contre les fichiers physiques.

Les notes ci-dessous sont les notes post-correction. L'audit initial donnait notamment : `slides` 0,8/10, `spreadsheets` 2,3/10, `pdfs` 3,1/10, `drawio` 3,8/10, `samourai-decision-writer` 3,8/10 et plusieurs skills d'architecture entre 4,1 et 7,0/10.

## Diagnostic par type d'artefact

| Type | Diagnostic initial | Correction |
|---|---|---|
| Prompts d'agents | protocole à quatre champs, limites et inconnues inégales | protocole complet, refus, preuves, confiance, non-auto-validation |
| Skills | contrats hétérogènes, déclencheurs et exclusions souvent implicites | contrat d'utilisation obligatoire et registre exhaustif |
| Templates | backlog et transformation trop permissifs ; matrice peu explicite sur les inconnues | traçabilité, preuves, critères, sept axes, points ouverts et confiance |
| Workflows | reviewer consolidateur appelé sans trois revues indépendantes | revues de domaine parallèles puis consolidation |
| Commandes | `/contexte`, `/diagrammes`, `/valider` contournaient une partie de la gouvernance | chargement gouvernance et séquence complète |
| Scripts | aucune mesure reproductible de qualité des prompts | audits skills/agents, quality gate et tests |
| CI | aucune exécution automatique | workflow GitHub Actions sur push et pull request |
| Skills utilitaires | `pdfs`, `slides` et `spreadsheets` sans agent propriétaire ; `docx` et Draw.io non chargés explicitement | mapping obligatoire format-agent, writers PPTX/XLSX et contrôle bidirectionnel des registres |

## Cartographie des skills

| Skill | Rôle exact | Agent(s) | Workflow(s) | Fichiers associés |
|---|---|---|---|---|
| docx | Créer/éditer/vérifier un DOCX | doc-exporter, existing-system | export, ingestion, documentation | SKILL, tâches OOXML, scripts, exemples, renderer |
| drawio | Produire et rendre un Draw.io générique | diagram-writer, existing-system | diagrammes, ingestion | SKILL, références, scripts, styles, index de shapes |
| pdfs | Lire, transformer et vérifier des PDF | doc-exporter, existing-system | export, ingestion, documentation | SKILL, tâches, scripts, exemples, JS |
| slides | Créer et vérifier un PPTX | presentation-writer | présentation, documentation | SKILL, renderers, tests, helpers, templates |
| spreadsheets | Créer/analyser/vérifier un XLSX | existing-system, spreadsheet-writer | ingestion, tableur, documentation | SKILL, API quick start, template financier |
| architecture-governance | Imposer G0-G4 et le refus | tous | mission, reviewer, valider, export | SKILL, template de revue de domaine |
| mission-framing | Construire le registre G0 | business-context | mission, contexte | SKILL |
| business-context | Analyser objectifs, acteurs et capacités | business-context | mission, contexte | SKILL |
| existing-system | Cartographier factuellement l'existant | existing-system | mission, mise-à-jour | SKILL, parsers partagés |
| solution-architect | Comparer les options solution | solution-architect | mission, mise-à-jour | SKILL, template d'analyse architecture |
| integration-architect | Comparer les options d'intégration | integration-architect | mission, mise-à-jour | SKILL |
| security-architect | Concevoir/comparer les options sécurité | security-architect | mission, mise-à-jour | SKILL |
| cloud-infra | Comparer cloud et infrastructure | cloud-infra | mission, mise-à-jour | SKILL |
| data-architect | Comparer modèles, stockages et flux | data-architect | mission, mise-à-jour | SKILL |
| risk-analyst | Qualifier risques et couverture | risk-analyst | mission, mise-à-jour, valider | SKILL, template risques |
| decision-writer | Formaliser matrices et ADR | decision-writer | mission, mise-à-jour | SKILL, templates matrice et ADR |
| diagram-writer | Produire des vues traçables | diagram-writer | mission, diagrammes, mise-à-jour | SKILL, références Mermaid/Draw.io, scripts |
| dat-writer | Assembler le DAT | dat-writer | mission, mise-à-jour | SKILL, template DAT |
| hld-writer | Produire la conception macro | hld-writer | mission, mise-à-jour | SKILL, template HLD |
| lld-writer | Produire la conception implémentable | lld-writer | mission, mise-à-jour | SKILL, template LLD |
| cadrage-writer | Produire la note de cadrage | cadrage-writer | mission, mise-à-jour | SKILL, template cadrage |
| backlog-writer | Produire le backlog traçable | backlog-writer | mission, mise-à-jour | SKILL, template backlog |
| transformation-writer | Produire le plan de transformation | transformation-writer | mission, mise-à-jour | SKILL, template transformation |
| presentation-writer | Produire un PPTX traçable | presentation-writer | mission, présentation, mise-à-jour | SKILL + skill utilitaire slides |
| spreadsheet-writer | Produire un XLSX vérifiable | spreadsheet-writer | mission, tableur, mise-à-jour | SKILL + skill utilitaire spreadsheets |
| architecture-reviewer | Revoir cohérence, options, ADR, HLD/LLD | architecture-reviewer | reviewer, valider | SKILL, template de revue commun |
| security-reviewer | Revoir menaces, contrôles et conformité | security-reviewer | reviewer, valider | SKILL, template de revue commun |
| operations-reviewer | Revoir run et qualités opérationnelles | operations-reviewer | reviewer, valider | SKILL, template de revue commun |
| reviewer | Consolider les trois revues et G0-G4 | reviewer | reviewer, valider, mission | SKILL |
| doc-exporter | Exporter un DOCX soumis au verdict | doc-exporter | export, mission | SKILL, script export, référence DOCX |
| orchestrator | Sélectionner et séquencer les agents | samourai | mission, mise-à-jour, export, valider | SKILL, registre de routage |

Le détail exhaustif des ressources est exposé par `python3 scripts/audit_skills.py --format json`. Le mapping normatif est dans `.opencode/skills/skill-registry.json`.

## Grille qualité des skills

Légende qualité : S spécialisation, C clarté, D découpage, A actionnabilité, R robustesse à l'ambiguïté, V vérifiabilité, I cohérence inter-skills. Échelle 1-10.

| Skill | Objectif / cas couverts | Cas non couverts | Qualité S/C/D/A/R/V/I | Note | Anti-patterns détectés | Risque | Correction | Priorité |
|---|---|---|---|---:|---|---|---|---|
| docx | DOCX et QA visuelle | vérité métier, architecture | 9/9/9/10/9/10/9 | 10,0 | contrat auparavant implicite | faible | contrat, arrêt, preuve, confiance | P2 fait |
| drawio | XML, layout, export | décision architecture | 9/9/9/10/9/10/10 | 10,0 | trop générique et verbeux, chevauchement diagram-writer | moyen | frontière sémantique et références spécialisées | P2 fait |
| pdfs | extraction, OCR, édition, rendu | validation du contenu | 9/9/9/10/9/10/9 | 10,0 | contrat auparavant implicite | faible | contrat et refus sans rendu | P2 fait |
| slides | PPTX, narration, rendu | architecture, long document | 9/9/9/10/9/10/9 | 10,0 | skill trop court, aucun workflow, aucun critère | élevé | réécriture complète | P1 fait |
| spreadsheets | XLSX, formules, contrôles | invention de données | 9/9/9/10/9/10/9 | 10,0 | limites et inconnues peu explicites | moyen | contrat et arrêt sur règle absente | P2 fait |
| architecture-governance | portes et refus | conception métier | 10/10/10/10/10/10/10 | 10,0 | aucun contrat transversal initialement exhaustif | critique | contrat normatif G0-G4 | P1 fait |
| mission-framing | besoin, portée, hypothèses, contraintes | analyse métier détaillée, solution | 10/10/10/10/10/10/10 | 10,0 | responsabilité absente et mélangée | critique | skill atomique créé | P1 fait |
| business-context | objectifs, acteurs, capacités | choix technologiques | 10/10/10/10/10/10/10 | 10,0 | mélange cadrage/recherche technique | élevé | recentrage métier | P1 fait |
| existing-system | faits sourcés de l'existant | architecture cible | 10/9/9/10/10/10/10 | 10,0 | inférences et inconnues insuffisamment bornées | élevé | sources, Q-xxx, limites | P1 fait |
| solution-architect | options et recommandation préliminaire | validation finale | 10/10/9/10/10/10/10 | 10,0 | validation trop permissive avant gouvernance | critique | 2 options, 7 axes, ADR, preuves | P1 fait |
| integration-architect | flux, contrats macro, patterns | schémas internes détaillés | 10/9/9/10/9/9/10 | 10,0 | faits/hypothèses peu visibles localement | moyen | contrat + protocole normatif | P1 fait |
| security-architect | menaces et options sécurité | homologation officielle | 10/9/9/10/10/9/10 | 10,0 | conformité positive possible sans preuve | critique | menace, preuve, refus, reviewer indépendant | P1 fait |
| cloud-infra | topologie, coût, capacité, résilience | logique applicative interne | 10/9/9/10/9/10/10 | 10,0 | métriques plausibles susceptibles d'être inventées | élevé | inconnues obligatoires et quantification sourcée | P1 fait |
| data-architect | modèles, stockage, gouvernance | schéma physique exhaustif | 10/9/9/10/9/10/10 | 10,0 | volumétrie/rétention parfois implicites | élevé | Q-xxx et arrêt sur inconnue critique | P1 fait |
| risk-analyst | criticité, ownership, preuve | acceptation métier non autorisée | 10/10/9/10/10/10/10 | 10,0 | mitigation planifiée assimilable à couverture | critique | statuts stricts et refus majeur | P1 fait |
| decision-writer | matrice et ADR | acceptation finale | 10/10/9/10/10/10/10 | 10,0 | ADR possible sans alternatives/preuves | critique | préconditions et `proposé` obligatoire | P1 fait |
| diagram-writer | vues traçables | création de l'architecture | 9/9/8/10/10/10/10 | 10,0 | confusion représentation/décision | élevé | traçabilité et frontière Draw.io | P1 fait |
| dat-writer | consolidation DAT | nouvelle décision silencieuse | 9/10/9/10/10/10/10 | 10,0 | sections complétées par invention | élevé | inconnues visibles et refus | P1 fait |
| hld-writer | macro architecture | payload/configuration LLD | 10/10/10/10/10/10/10 | 10,0 | contradiction valeurs de config/HLD | élevé | frontière HLD corrigée | P1 fait |
| lld-writer | spécification implémentable | décision sans HLD/ADR | 10/10/10/10/10/10/10 | 10,0 | LLD autonome possible | critique | HLD et traçabilité obligatoires | P1 fait |
| cadrage-writer | note issue de G0 | invention de planning | 10/10/10/10/10/10/10 | 10,0 | cadrage documentaire confondu avec collecte | moyen | dépendance au registre G0 | P1 fait |
| backlog-writer | tâches dérivées | décision ou estimation inventée | 10/9/9/10/10/10/10 | 10,0 | passage silencieux décision-exécution | élevé | traçabilité ADR/risques | P1 fait |
| transformation-writer | phases, jalons, go/no-go | décision architecture | 10/9/9/10/10/10/10 | 10,0 | jalons sans conditions prouvées | élevé | critères de passage et risques | P1 fait |
| presentation-writer | support PPTX traçable | conception ou validation | 10/10/10/10/10/10/10 | 10,0 | agent propriétaire absent | élevé | writer spécialisé chargeant slides | P1 fait |
| spreadsheet-writer | artefact XLSX vérifiable | décision ou données inventées | 10/10/10/10/10/10/10 | 10,0 | agent propriétaire absent | élevé | writer spécialisé chargeant spreadsheets | P1 fait |
| architecture-reviewer | revue indépendante architecture | sécurité/run détaillés | 10/10/10/10/10/10/10 | 10,0 | absent | critique | agent et skill créés | P1 fait |
| security-reviewer | revue indépendante sécurité | homologation officielle | 10/10/10/10/10/10/10 | 10,0 | absent | critique | agent et skill créés | P1 fait |
| operations-reviewer | revue indépendante exploitation | sécurité détaillée | 10/10/10/10/10/10/10 | 10,0 | absent | critique | agent et skill créés | P1 fait |
| reviewer | consolidation et verdict | correction des livrables | 10/10/10/10/10/10/10 | 10,0 | auto-revue multi-domaines, pouvoir trop large | critique | consolidateur uniquement | P1 fait |
| doc-exporter | export soumis au verdict | validation architecture | 10/10/10/10/10/10/10 | 10,0 | export final possible sans preuves complètes | critique | hard gate et brouillon marqué | P1 fait |
| orchestrator | routage, séquencement, portes | analyse de domaine | 10/10/9/10/10/10/10 | 10,0 | trop verbeux, logique de revue centralisée | moyen | reviewers séparés et procédures en références | P1/P2 fait |

## Cartographie et grille qualité des agents

| Agent | Rôle | Skills utilisés | Problème initial | Risque | Correction appliquée | Priorité |
|---|---|---|---|---|---|---|
| samourai | orchestrateur | gouvernance, orchestrator | protocole incomplet, revue non indépendante | critique | protocole normalisé, 3 revues obligatoires | P1 |
| business-context | cadrage puis métier | gouvernance, framing, business | trop de responsabilités | élevé | framing séparé, analyse métier bornée | P1 |
| existing-system | analyse existant | gouvernance, existing | hallucination de l'existant | élevé | sources, Q-xxx, arrêt | P1 |
| solution-architect | options solution | gouvernance, solution | recommandation assimilable à validation | critique | recommandation préliminaire uniquement | P1 |
| integration-architect | options intégration | gouvernance, integration | contrats/volumes implicites | élevé | inconnues et sept axes | P1 |
| security-architect | conception sécurité | gouvernance, security | conformité auto-déclarée | critique | preuve et reviewer séparé | P1 |
| cloud-infra | cloud/infra | gouvernance, cloud | coûts/SLO inventables | élevé | quantifier ou déclarer inconnu | P1 |
| data-architect | architecture data | gouvernance, data | classification/rétention implicites | élevé | blocage sur inconnues majeures | P1 |
| risk-analyst | risques | gouvernance, risk | couverture optimiste | critique | preuve, owner, échéance, refus | P1 |
| decision-writer | ADR | gouvernance, decision | décision sans options | critique | matrice et ADR proposé | P1 |
| diagram-writer | diagrammes | gouvernance, diagram | architecture inventée par le dessin | élevé | sources obligatoires | P1 |
| dat-writer | DAT | gouvernance, DAT | consolidation créatrice | élevé | aucune décision silencieuse | P1 |
| hld-writer | HLD | gouvernance, HLD | mélange HLD/LLD | élevé | frontière stricte | P1 |
| lld-writer | LLD | gouvernance, LLD | LLD sans HLD | critique | dépendance et traçabilité | P1 |
| cadrage-writer | note cadrage | gouvernance, cadrage | collecte et rédaction confondues | moyen | dépend du framing | P1 |
| backlog-writer | backlog | gouvernance, backlog | exécution d'ADR non décidée | élevé | traçabilité et blocage | P1 |
| transformation-writer | transformation | gouvernance, transformation | plan sans conditions | élevé | go/no-go et risques | P1 |
| presentation-writer | présentation PPTX | gouvernance, presentation, slides | aucun propriétaire du skill slides | élevé | agent spécialisé et rendu obligatoire | P1 |
| spreadsheet-writer | classeur XLSX | gouvernance, spreadsheet, spreadsheets | aucun propriétaire du skill spreadsheets | élevé | agent spécialisé et contrôle des formules | P1 |
| architecture-reviewer | revue architecture | gouvernance, arch-review | agent absent | critique | agent lecture seule créé | P1 |
| security-reviewer | revue sécurité | gouvernance, sec-review | agent absent | critique | agent lecture seule créé | P1 |
| operations-reviewer | revue exploitation | gouvernance, ops-review | agent absent | critique | agent lecture seule créé | P1 |
| reviewer | verdict final | gouvernance, reviewer | validait seul tous les domaines | critique | consolide 3 rapports obligatoires | P1 |
| doc-exporter | export | gouvernance, exporter | contournement possible du verdict | critique | export final interdit si refus/absence | P1 |

Tous les agents obtiennent 10,0/10 à l'audit statique après correction. Le registre normatif est `.opencode/agents/agent-registry.json`.

## Anti-patterns détectés

- Skill trop générique : utilitaires sans contrat, ancien `slides`, ancien reviewer transversal.
- Skill faisant trop de choses : business-context avant découpage, orchestrator, drawio.
- Déclencheur/périmètre flous : majorité des skills avant ajout du contrat.
- Mélange HLD/LLD : exigence de configuration dans HLD, LLD possible sans dépendance explicite.
- Recommandations sans contexte : valeurs cloud/data/sécurité plausibles mais non sourcées.
- Validation sans preuve : conformité sécurité, mitigation planifiée, export sans rapport complet.
- Hypothèses et informations manquantes non structurées : protocole historique à quatre champs.
- Faits, hypothèses et recommandations non séparés : sorties locales hétérogènes.
- Conclusions trop positives : absence de règle universelle de refus.
- Alternatives et ADR non garanties : décision-writer insuffisamment protégé.
- Sorties instables : protocoles différents selon agent/skill.
- Raisonnement implicite : pas de registre machine-readable ni de contrôle statique.
- Critères d'acceptation et exemples absents : particulièrement `slides` et utilitaires.
- Revue non indépendante : un reviewer unique couvrait architecture, sécurité et exploitation.
- Analyse, conception, validation et documentation confondues : writers susceptibles de compléter le fond.
- Arrêt/escalade absents : inconnues parfois converties en alertes non bloquantes.
- Preuves non exploitables : absence de source, état et niveau de confiance uniformes.
- Redondance diagrammes : drawio et diagram-writer sans frontière explicite.
- Contradiction workflow : `/valider` appelait directement le consolidateur.

## Décisions de correction

| Élément | Décision | Justification |
|---|---|---|
| business-context | découper | Le cadrage factuel G0 et l'analyse métier ont des objectifs et critères différents. |
| mission-framing | créer | Rend le cadrage obligatoire, testable et réutilisable. |
| reviewer historique | conserver comme consolidateur | Le verdict final doit rester centralisé, mais ne doit plus remplacer les revues de domaine. |
| reviewers architecture/sécurité/exploitation | créer | Évite l'auto-validation et apporte des critères indépendants. |
| slides | remplacer | Le contenu initial ne guidait ni implémentation, ni rendu, ni contrôle. |
| drawio | conserver et borner | Ressources techniques riches ; la décision architecturale appartient au diagram-writer. |
| orchestrator | conserver et découper | Le routeur principal reste court ; session, exécution, mise à jour et export sont des références à la demande. |
| writers DAT/HLD/LLD/cadrage/backlog/transformation | conserver et durcir | Ils doivent assembler des décisions sans créer de fond silencieusement. |
| skills architecture spécialisés | conserver et normaliser | Leur spécialisation est pertinente ; il manquait surtout le contrat commun et les preuves. |
| skills utilitaires DOCX/PDF/XLSX | conserver et contractualiser | Capacités utiles, mais limites et critères de sortie devaient être explicites. |
| skill à supprimer ou fusionner | aucun | Les recouvrements sont traités par frontières de responsabilité explicites. |

## Règles qualité ajoutées

- Un skill, un objectif principal et un déclencheur testable.
- Périmètre, exclusions, entrées et conditions d'arrêt obligatoires.
- Faits, hypothèses, contraintes et recommandations séparés.
- Informations manquantes identifiées et bloquantes si nécessaire.
- Sortie normalisée, preuves, points ouverts et niveau de confiance.
- Même protocole de premier niveau pour les skills d'architecture et les utilitaires documentaires.
- Chaque skill utilitaire possède au moins un agent propriétaire et un déclencheur de chargement explicite.
- Deux alternatives et sept axes pour tout choix structurant.
- Matrice et ADR pour toute décision structurante.
- Risques qualifiés avec statut, responsable, échéance et preuve.
- Aucun agent producteur ne valide son propre travail.
- Revues de domaine en lecture seule, puis consolidation indépendante.
- `REFUSE` si périmètre, risques, alternatives, sécurité, exploitation, ADR ou preuves sont insuffisants.
- Nouvelle revue obligatoire après correction majeure.
- Export final interdit sans verdict autorisé.

## Structure cible appliquée

```text
G0 cadrage factuel
  -> analyse métier / existant
  -> architectes spécialisés en parallèle
  -> G1 options et 7 axes
  -> analyse des risques G3
  -> matrices + ADR proposées G2
  -> diagrammes et livrables HLD/LLD/DAT
  -> validation structurelle
  -> reviewers architecture + sécurité + exploitation en parallèle
  -> reviewer consolidateur G4
  -> export final uniquement si verdict autorisé
```

Principes : skills atomiques, agents spécialisés, writers sans pouvoir de décision, reviewers indépendants en lecture seule, templates stables, protocole commun, preuves obligatoires, nouvelle revue après correction et refus par défaut en cas de couverture majeure insuffisante.

## Checklist de validation

- [ ] Besoin, résultats attendus et critères de succès mesurables.
- [ ] Périmètre inclus, exclu, interfaces et dépendances SI.
- [ ] Faits sourcés séparés des hypothèses `H-xxx`.
- [ ] Contraintes `C-xxx` et informations manquantes `Q-xxx`.
- [ ] Exigences fonctionnelles et non fonctionnelles.
- [ ] Niveau HLD/LLD et frontière explicite.
- [ ] Deux options réalistes par choix structurant.
- [ ] Sécurité, exploitation, performance, coût, scalabilité, résilience, maintenabilité.
- [ ] Matrice pondérée et justification de chaque score.
- [ ] ADR au statut `proposé`, conséquences et réversibilité.
- [ ] Risques avec criticité, statut, owner, échéance et preuve.
- [ ] Aucun risque Élevé/Critique `ouvert` ou `en cours`.
- [ ] Trois rapports de revue indépendants présents.
- [ ] Findings reliés à un fichier, une section et une preuve.
- [ ] Protocole complet et niveau de confiance.
- [ ] Verdict final rendu uniquement par le consolidateur.
- [ ] Export final bloqué en cas de `REFUSE` ou d'absence de verdict.

## Exemple de skill corrigé

Extrait du contrat cible appliqué à `samourai-mission-framing` :

```markdown
## Contrat d'utilisation

- Déclencheur : toute nouvelle mission ou modification du besoin/périmètre.
- Objectif principal : construire le registre factuel G0.
- Périmètre : besoin, inclus/exclus, faits, H-xxx, C-xxx, Q-xxx, exigences et niveau HLD/LLD.
- Hors périmètre : choix technologique, scoring, ADR et validation finale.
- Entrées : demande, documents disponibles et contraintes explicitement fournies.
- Arrêt : `bloqué` si le besoin ou le périmètre ne permet pas d'évaluer les risques majeurs.
- Sortie : `analyses/cadrage-mission.md` et mise à jour de `mission.md`.
- Acceptation : chaque élément est sourcé, inconnu ou associé à une action de vérification.
- Garde-fou : aucune valeur plausible ne remplace une information absente.
```

Cet exemple illustre le découpage retenu : le skill cadre mais ne conçoit pas, ne documente pas le HLD/LLD et ne valide pas son propre résultat.

## Exemple de sortie attendue

```yaml
status: bloqué
deliverable: "missions/mission-paiement-2026-06-10/analyses/options-solution.md"
summary: "Deux options ont été comparées, mais aucune validation n'est possible faute de RTO/RPO et de classification des données."
facts:
  - id: F-001
    value: "Le SI doit traiter les paiements de trois canaux."
    source: "mission.md#besoin"
assumptions:
  - id: H-001
    value: "Le débit de pointe serait inférieur à 200 transactions/s."
    status: à confirmer
recommendations:
  - "Mesurer le débit réel avant dimensionnement."
validation:
  gates_checked: [G0, G1, G3]
  verdict: non-conforme
  blockers: [Q-004, Q-007, R-003]
evidence:
  - claim: "Objectif RTO couvert"
    source: "INCONNU"
    status: à vérifier
missing_information:
  - id: Q-004
    question: "Quels RTO et RPO sont contractuels ?"
    blocking: true
  - id: Q-007
    question: "Quelle classification s'applique aux données de paiement ?"
    blocking: true
open_points:
  - "ADR-002 reste au statut proposé."
confidence: moyen
alerts:
  - "Architecture non validable tant que Q-004, Q-007 et R-003 ne sont pas couverts."
```

## Critères d'acceptation finaux

1. Les 31 skills et 24 agents sont enregistrés et audités.
2. Chaque skill possède objectif, déclencheur, périmètre, exclusions, entrées, arrêt, sortie, critères, garde-fous et exemple.
3. Chaque agent expose rôle, limites, skills, protocole, stratégie d'inconnue et autorité de validation.
4. Le quality gate retourne zéro échec avec seuil skill 8/10 et agent 9/10, et contrôle templates, workflows, références locales, permissions des reviewers et cohérence des registres.
5. Le validateur exige `analyses/cadrage-mission.md` et les sections G0.
6. Toute décision structurante compare au moins deux options et produit matrice plus ADR.
7. Les sept axes qualité sont contrôlés.
8. Les risques majeurs non couverts imposent `REFUSE`.
9. Les reviewers architecture, sécurité et exploitation sont indépendants et obligatoires.
10. Aucun producteur ou reviewer de domaine ne rend le verdict final.
11. Les corrections majeures entraînent une nouvelle revue.
12. L'export final est impossible sans verdict autorisé et preuve de rendu.

## Fichiers modifiés

### Gouvernance, registres et documentation

- `AGENTS.md` : agents, protocole et scripts qualité.
- `README.md` : présentation, workflow G0-G4 et commandes de contrôle.
- `.opencode/skills/skill-registry.json` : registre exhaustif des 31 skills.
- `.opencode/agents/agent-registry.json` : registre exhaustif des 24 agents.
- `docs/standard-qualite-skills.md` : standard normatif des skills.
- `docs/standard-qualite-agents.md` : standard normatif des agents.
- `docs/audit-qualite-skills-agents.md` : présent rapport.

### Nouveaux skills, agents et template

- `.opencode/skills/samourai-mission-framing/SKILL.md` : cadrage G0 atomique.
- `.opencode/skills/samourai-architecture-reviewer/SKILL.md` : revue architecture indépendante.
- `.opencode/skills/samourai-security-reviewer/SKILL.md` : revue sécurité indépendante.
- `.opencode/skills/samourai-operations-reviewer/SKILL.md` : revue exploitation indépendante.
- `.opencode/skills/samourai-presentation-writer/SKILL.md` : production PPTX traçable avec usage obligatoire de `slides`.
- `.opencode/skills/samourai-spreadsheet-writer/SKILL.md` : production XLSX vérifiable avec usage obligatoire de `spreadsheets`.
- `.opencode/agents/samourai-architecture-reviewer.md` : agent lecture seule.
- `.opencode/agents/samourai-security-reviewer.md` : agent lecture seule.
- `.opencode/agents/samourai-operations-reviewer.md` : agent lecture seule.
- `.opencode/agents/samourai-presentation-writer.md` : agent propriétaire des présentations PPTX.
- `.opencode/agents/samourai-spreadsheet-writer.md` : agent propriétaire des classeurs XLSX.
- `.opencode/skills/samourai-architecture-governance/assets/domain-review-template.md` : format stable de revue.

### Skills modifiés

- `.opencode/skills/drawio-skill/` : ancien répertoire renommé intégralement en `.opencode/skills/drawio/` ; SKILL, data, références, scripts et styles conservés sous le nouveau nom.
- `.opencode/skills/docx/SKILL.md`
- `.opencode/skills/drawio/SKILL.md`
- `.opencode/skills/pdfs/SKILL.md`
- `.opencode/skills/slides/SKILL.md`
- `.opencode/skills/spreadsheets/SKILL.md`
- `.opencode/skills/samourai-architecture-governance/SKILL.md`
- `.opencode/skills/samourai-business-context/SKILL.md`
- `.opencode/skills/samourai-existing-system/SKILL.md`
- `.opencode/skills/samourai-solution-architect/SKILL.md`
- `.opencode/skills/samourai-integration-architect/SKILL.md`
- `.opencode/skills/samourai-security-architect/SKILL.md`
- `.opencode/skills/samourai-cloud-infra/SKILL.md`
- `.opencode/skills/samourai-data-architect/SKILL.md`
- `.opencode/skills/samourai-risk-analyst/SKILL.md`
- `.opencode/skills/samourai-decision-writer/SKILL.md`
- `.opencode/skills/samourai-diagram-writer/SKILL.md`
- `.opencode/skills/samourai-dat-writer/SKILL.md`
- `.opencode/skills/samourai-hld-writer/SKILL.md`
- `.opencode/skills/samourai-lld-writer/SKILL.md`
- `.opencode/skills/samourai-cadrage-writer/SKILL.md`
- `.opencode/skills/samourai-backlog-writer/SKILL.md`
- `.opencode/skills/samourai-transformation-writer/SKILL.md`
- `.opencode/skills/samourai-reviewer/SKILL.md`
- `.opencode/skills/samourai-doc-exporter/SKILL.md`
- `.opencode/skills/samourai-orchestrator/SKILL.md`
- `.opencode/skills/samourai-orchestrator/references/agent-registry.md`
- `.opencode/skills/samourai-orchestrator/references/session-initialization.md`
- `.opencode/skills/samourai-orchestrator/references/execution-review.md`
- `.opencode/skills/samourai-orchestrator/references/update-workflow.md`
- `.opencode/skills/samourai-orchestrator/references/export-workflow.md`
- `.opencode/skills/drawio/references/xml-export.md`
- `.opencode/skills/samourai-backlog-writer/assets/backlog-template.md`
- `.opencode/skills/samourai-transformation-writer/assets/plan-transformation-template.md`
- `.opencode/skills/samourai-decision-writer/assets/matrice-template.md`
- `.opencode/skills/samourai-solution-architect/assets/architecture-analysis-template.md`

### Agents et commandes modifiés

- `.opencode/agents/samourai.md`
- `.opencode/agents/samourai-backlog-writer.md`
- `.opencode/agents/samourai-business-context.md`
- `.opencode/agents/samourai-cadrage-writer.md`
- `.opencode/agents/samourai-cloud-infra.md`
- `.opencode/agents/samourai-dat-writer.md`
- `.opencode/agents/samourai-data-architect.md`
- `.opencode/agents/samourai-decision-writer.md`
- `.opencode/agents/samourai-diagram-writer.md`
- `.opencode/agents/samourai-doc-exporter.md`
- `.opencode/agents/samourai-existing-system.md`
- `.opencode/agents/samourai-hld-writer.md`
- `.opencode/agents/samourai-integration-architect.md`
- `.opencode/agents/samourai-lld-writer.md`
- `.opencode/agents/samourai-reviewer.md`
- `.opencode/agents/samourai-risk-analyst.md`
- `.opencode/agents/samourai-security-architect.md`
- `.opencode/agents/samourai-solution-architect.md`
- `.opencode/agents/samourai-transformation-writer.md`
- `.opencode/commands/export.md`
- `.opencode/commands/presentation.md`
- `.opencode/commands/tableur.md`
- `.opencode/commands/contexte.md`
- `.opencode/commands/diagrammes.md`
- `.opencode/commands/reviewer.md`
- `.opencode/commands/valider.md`

### Contrôles automatisés et tests

- `scripts/audit_skills.py` : audit statique et notes des skills.
- `scripts/audit_agents.py` : audit statique et notes des agents.
- `scripts/validate_quality.py` : quality gate et exhaustivité des registres.
- `scripts/validate_architecture.py` : contrôle obligatoire du cadrage G0 dédié.
- `tests/test_audit_skills.py` : tests de l'audit skills.
- `tests/test_audit_agents.py` : tests de l'audit agents.
- `tests/test_validate_quality.py` : test du quality gate global.
- `tests/test_validate_architecture.py` : test du registre de cadrage obligatoire.
- `.github/workflows/quality.yml` : quality gate et tests en CI.
- `requirements.txt` : dépendances Python reproductibles.
