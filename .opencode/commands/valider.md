---
description: Executer les portes structurelles puis la revue finale d'une architecture
agent: samourai
---

Valider l'architecture de la mission $ARGUMENTS.

Charge `samourai-architecture-governance`, exécute `python3 scripts/validate_architecture.py --mission "{mission_dir}"`, corrige les bloquants structurels, lance en parallèle `samourai-architecture-reviewer`, `samourai-security-reviewer` et `samourai-operations-reviewer`, puis invoque `samourai-reviewer`. Ne passe aucun livrable à `final` sans verdict autorisé.
