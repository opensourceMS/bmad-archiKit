---
description: Valider les portes de qualite et la coherence des livrables d'une mission
agent: samourai
---

Lancer une revue d'architecture sur la mission $ARGUMENTS.

Charge `samourai-architecture-governance`, lance en parallèle `samourai-architecture-reviewer`, `samourai-security-reviewer` et `samourai-operations-reviewer`, puis lance `samourai-reviewer` pour consolider le verdict `VALIDE`, `VALIDE SOUS CONDITIONS` ou `REFUSE`.
