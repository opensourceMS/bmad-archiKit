# Samourai ArchiKit

Toolkit multi-agents pour cadrer, concevoir, challenger, documenter et valider des architectures SI.

## Workflow qualité

1. Cadrage G0 : besoin, périmètre, hypothèses, contraintes et inconnues.
2. Comparaison G1 : au moins deux options et sept axes qualité.
3. Décision G2 : matrice pondérée et ADR proposée.
4. Risques G3 : criticité, couverture, responsable, échéance et preuve.
5. Revue G4 : revues indépendantes architecture, sécurité et exploitation, puis verdict consolidé.

Une architecture n'est jamais déclarée validée si une preuve majeure manque ou si un risque Élevé/Critique reste non couvert.

Les formats sont contrôlés par des skills dédiés : `docx`, `drawio`, `pdfs`, `slides` et `spreadsheets`. Leur chargement est imposé aux agents responsables et vérifié par le quality gate.

## Contrôles

```bash
python3 scripts/validate_quality.py
python3 -m unittest discover -s tests -v
python3 scripts/validate_architecture.py --mission missions/mission-<nom>-<date>
```

Le workflow `.github/workflows/quality.yml` exécute ces contrôles à chaque push et pull request.

Consulter [AGENTS.md](AGENTS.md) pour les conventions et [docs/audit-qualite-skills-agents.md](docs/audit-qualite-skills-agents.md) pour l'audit complet.
