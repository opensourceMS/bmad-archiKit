# Agent Registry — Samourai ArchiKit

Ce registre liste tous les agents disponibles et leurs conditions d'activation.
L'orchestrateur le consulte pour déterminer quels agents activer selon le besoin.

| Agent | Rôle | Conditions d'activation | Inputs | Outputs |
|-------|------|------------------------|--------|---------|
| samourai-business-context | Analyse du besoin métier | Toujours activé | Besoin verbal, mission.md | Analyse contexte métier |
| samourai-existing-system | Analyse de l'existant | Documents existants fournis | input/index.md, extracts/ | Synthèse existant |
| samourai-solution-architect | Architecture solution | Toujours pour toute architecture cible ou modification structurante | Cadrage G0, analyses, contraintes | Options comparees G1 |
| samourai-integration-architect | Architecture intégration | Flux inter-systèmes en jeu | Analyses, existant | Options intégration |
| samourai-security-architect | Architecture sécurité | Toujours pour toute architecture cible ; approfondissement selon exposition | Cadrage G0, analyses, domaine | Options et ecarts securite |
| samourai-cloud-infra | Architecture cloud/infra | Composants cloud/infra | Analyses, techno cible | Options infra |
| samourai-data-architect | Architecture données | Flux de données en jeu | Analyses, existant | Modèle données |
| samourai-risk-analyst | Analyse des risques | Toujours activé | Architecture cible | Risques + mitigations |
| samourai-decision-writer | ADR + matrices | Toujours apres l'analyse des options | Options comparees, risques | ADR proposes + matrices G2 |
| samourai-diagram-writer | Diagrammes Mermaid | Toujours activé | Architecture cible | Diagrammes .mmd |
| samourai-dat-writer | DAT complet | DAT demandé | Tous livrables | dat.md |
| samourai-hld-writer | High Level Design | HLD demandé | Architecture cible | hld.md |
| samourai-lld-writer | Low Level Design | LLD demandé | HLD + architecture | lld.md |
| samourai-cadrage-writer | Note de cadrage | Note cadrage demandée | Contexte mission | note-cadrage.md |
| samourai-backlog-writer | Backlog technique | Backlog demandé | Architecture cible | backlog.md |
| samourai-transformation-writer | Plan de transformation | Migration/évolution | Architecture cible | plan.md |
| samourai-reviewer | Revue et verdict | Toujours activé en fin et apres correction | Tous livrables + controle structurel | Rapport G0-G4 + verdict |
| samourai-doc-exporter | Export DOCX | Export final seulement si verdict non REFUSE | Tous livrables markdown, diagrammes PNG | Fichier .docx consolide |
