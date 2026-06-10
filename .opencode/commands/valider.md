---
description: Executer les portes structurelles puis la revue finale d'une architecture
agent: samourai
---

Valider l'architecture de la mission $ARGUMENTS.

Charge `samourai-architecture-governance`, execute `python3 scripts/validate_architecture.py --mission "{mission_dir}"`, corrige les bloquants structurels, puis invoque `samourai-reviewer`. Ne passe aucun livrable a `final` sans verdict autorise.
