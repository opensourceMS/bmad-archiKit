# Index des Diagrammes - Migration Monolithe vers Microservices K8s

> Mission: migration-monolithe-microservices-k8s-2026-05-29

## Diagrammes

| # | Fichier | Description | Type Mermaid |
|---|---------|-------------|--------------|
| 1 | [c4-contexte.mmd](c4-contexte.mmd) | Diagramme de contexte C4 - acteurs, systemes internes et externes | C4Context |
| 2 | [c4-container.mmd](c4-container.mmd) | Diagramme de conteneurs C4 - 9 microservices, Kafka, bases, Kong, Keycloak, Istio | C4Container |
| 3 | [architecture-cible.mmd](architecture-cible.mmd) | Architecture cible K8s - namespaces, services, infra, observabilite | graph TB |
| 4 | [flux-migration.mmd](flux-migration.mmd) | Flux de migration Strangler Fig - phases 0 a 4, role de l'ACL | graph LR |
| 5 | [flux-donnees.mmd](flux-donnees.mmd) | Flux de donnees - CDC Debezium, events Kafka, chemins CQRS lecture/ecriture | graph TB |
| 6 | [securite.mmd](securite.mmd) | Zones de securite - CDE PCI-DSS, mesh mTLS, edge Kong, auth Keycloak, Vault | graph TB |
| 7 | [cicd-pipeline.mmd](cicd-pipeline.mmd) | Pipeline CI/CD - GitLab CI, scan, Harbor, ArgoCD, deploiement canary | graph LR |
| 8 | [saga-paiement.mmd](saga-paiement.mmd) | Saga de paiement - orchestration Temporal, 6 etapes, compensation | sequenceDiagram |

## Stack Technique

- **Runtime**: Kubernetes EKS, Spring Boot
- **Messaging**: Kafka (Strimzi), Debezium CDC
- **Mesh**: Istio (mTLS strict)
- **Gateway**: Kong
- **IAM**: Keycloak (OAuth2/OIDC)
- **Secrets**: HashiCorp Vault
- **Orchestration**: Temporal (sagas)
- **CI/CD**: GitLab CI + ArgoCD (GitOps)
- **Securite**: PCI-DSS CDE isolation, SAST/DAST, Trivy, Falco
