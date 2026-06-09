# ADR-016 : CI/CD — GitLab CI + ArgoCD

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE, leads techniques
- **Catégorie** : Infrastructure

---

## Contexte

Le pipeline CI/CD doit supporter 9 microservices + composants d'infrastructure, avec une supply chain sécurisée (scan d'images, signature, SBOM), un déploiement GitOps sur Kubernetes et la souveraineté du pipeline (pas de dépendance SaaS US pour DORA).

## Décision

Adopter **GitLab CI (self-hosted)** pour le build/test/scan et **ArgoCD** pour le déploiement GitOps sur Kubernetes.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — GitLab CI + ArgoCD** | GitLab self-hosted + ArgoCD GitOps | **4,55** |
| B — Jenkins + FluxCD | Jenkins build + FluxCD GitOps | 2,65 |
| C — GitHub Actions + ArgoCD | GitHub SaaS + ArgoCD GitOps | 4,05 |

## Justification

- **Souveraineté** : GitLab self-hosted élimine le risque DORA tiers ICT sur le pipeline CI/CD.
- **Supply chain sécurisée** : SAST/DAST intégrés, scan image Trivy, signing Cosign, SBOM, attestations SLSA Level 3.
- **GitOps natif** : ArgoCD en mode App of Apps pour gérer les 9 microservices + infra de manière déclarative.
- **Productivité** : pipeline-as-code YAML, merge requests, CI intégrée dans l'expérience développeur.

**Pipeline cible** : Developer → GitLab MR → Build (Maven/Gradle, Java 21) → Tests + Coverage → SAST → Build Image (distroless) → Scan Trivy → Sign Cosign → Push Harbor → Update Helm values → ArgoCD sync → Health check.

## Conséquences

- GitLab self-hosted = infrastructure à maintenir (PostgreSQL, Redis, Gitaly, runners). Prévoir 2–3 VMs dédiées + runners Kubernetes.
- Licence GitLab Premium/Ultimate (~$29–99/user/mois).
- ArgoCD à opérer en multi-cluster (prod + non-prod).

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Charge opérationnelle GitLab self-hosted | Moyenne | Moyen | Helm chart, backups automatisés, monitoring |
| Coût de licence GitLab Premium/Ultimate | Faible | Faible | ROI justifié par les features SAST/DAST/supply chain intégrées |
| ArgoCD drift / désynchronisation | Faible | Moyen | Auto-sync activé, alerting sur les drifts, Grafana dashboard |
