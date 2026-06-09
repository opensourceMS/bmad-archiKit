# ADR-015 : Plateforme K8s — EKS

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, DSI, SRE
- **Catégorie** : Infrastructure

---

## Contexte

La plateforme Kubernetes cible doit offrir une haute disponibilité multi-AZ (SLA 99,99 %), une conformité PCI-DSS/DORA, un écosystème riche d'intégrations et des compétences disponibles sur le marché français. Le statut OIV/SIIV de l'établissement bancaire peut imposer SecNumCloud.

## Décision

Adopter **Amazon EKS** comme plateforme Kubernetes managée, avec évaluation parallèle d'**OpenShift** si la contrainte OIV/SecNumCloud est confirmée.

**Architecture** : 2 clusters (cf. ADR environnements) — Cluster PROD (3 AZ, hardened) + Cluster NON-PROD (2 AZ, cost-optimized).

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Amazon EKS** | K8s managé AWS, multi-AZ natif | **4,30** |
| B — Azure AKS | K8s managé Azure | 4,25 |
| C — Google GKE | K8s managé GCP | 3,70 |
| D — OpenShift | Distribution Red Hat, on-prem/cloud | 4,10 |
| E — K8s vanilla on-prem | K8s auto-géré | 2,55 |

## Justification

- **HA managée** : control plane EKS distribué sur 3 AZ, compatible SLA 99,99 %.
- **Écosystème AWS** : IAM ↔ RBAC K8s (IRSA), KMS (chiffrement at-rest PCI-DSS Req. 3), CloudTrail (audit).
- **Compétences marché** : AWS dominant en France pour le secteur bancaire.
- **Intégration stack cible** : EKS supporte nativement Cilium, Istio, Strimzi, ArgoCD.

**Action DORA obligatoire** : audit contractuel AWS (Art. 28–30), clauses d'auditabilité, plan de sortie (exit strategy vers OpenShift on-prem), inscription au Register of Information.

## Conséquences

- Dépendance AWS (tiers ICT au sens DORA) → plan de sortie et abstraction via Terraform/Crossplane.
- Cloud Act US → évaluation du risque avec le DPO et la Conformité.
- Vendor lock-in sur les services managés AWS → abstraction maximale.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| AWS = CTPP potentiel DORA | Moyenne | Élevé | Surveiller décisions ESAs, plan de sortie documenté |
| Cloud Act US | Faible | Moyen | Évaluation DPO, chiffrement at-rest/in-transit sous contrôle client |
| Vendor lock-in services managés | Moyenne | Moyen | Abstraction Terraform/Crossplane, pas de services propriétaires AWS |
| Contrainte SecNumCloud post-décision | Faible | Élevé | Fallback OpenShift sur 3DS Outscale ou OVHcloud évalué en parallèle |
