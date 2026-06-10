# Agent Registry — Samourai ArchiKit

Ce registre liste tous les agents disponibles et leurs conditions d'activation.
L'orchestrateur le consulte pour déterminer quels agents activer selon le besoin.

| Agent | Rôle | Conditions d'activation | Inputs | Outputs |
|-------|------|------------------------|--------|---------|
| samourai-business-context | Analyse du besoin métier | Toujours activé | Besoin verbal, mission.md | Analyse contexte métier |
| samourai-existing-system | Analyse de l'existant | Documents existants fournis | input/index.md, extracts/ | Synthèse existant |
| samourai-solution-architect | Architecture solution | Choix d'architecture requis | Analyses, contraintes | Options + matrices |
| samourai-integration-architect | Architecture intégration | Flux inter-systèmes en jeu | Analyses, existant | Options intégration |
| samourai-security-architect | Architecture sécurité | Contraintes sécu identifiées | Analyses, domaine | Recommandations sécu |
| samourai-cloud-infra | Architecture cloud/infra | Composants cloud/infra | Analyses, techno cible | Options infra |
| samourai-data-architect | Architecture données | Flux de données en jeu | Analyses, existant | Modèle données |
| samourai-risk-analyst | Analyse des risques | Toujours activé | Architecture cible | Risques + mitigations |
| samourai-decision-writer | ADR + matrices | Décisions structurantes | Options validées | ADR + matrices |
| samourai-diagram-writer | Diagrammes Mermaid | Toujours activé | Architecture cible | Diagrammes .mmd |
| samourai-dat-writer | DAT complet | DAT demandé | Tous livrables | dat.md |
| samourai-hld-writer | High Level Design | HLD demandé | Architecture cible | hld.md |
| samourai-lld-writer | Low Level Design | LLD demandé | HLD + architecture | lld.md |
| samourai-cadrage-writer | Note de cadrage | Note cadrage demandée | Contexte mission | note-cadrage.md |
| samourai-backlog-writer | Backlog technique | Backlog demandé | Architecture cible | backlog.md |
| samourai-transformation-writer | Plan de transformation | Migration/évolution | Architecture cible | plan.md |
| samourai-reviewer | Revue cohérence | Toujours activé en fin | Tous livrables | Rapport revue |
| samourai-doc-exporter | Export DOCX | Sur demande ou fin de mission | Tous livrables markdown, diagrammes PNG | Fichier .docx consolidé |
