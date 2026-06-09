# ADR-012 : Secrets — HashiCorp Vault

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, RSSI, SRE
- **Catégorie** : Sécurité

---

## Contexte

L'existant utilise des fichiers `.properties` avec secrets en clair. La migration impose une gestion centralisée, auditée et rotative des secrets, conforme PCI-DSS Req. 3 (protection des données stockées — clés de chiffrement) et Req. 8 (gestion des credentials — rotation, auditabilité). DORA Art. 9 exige une gestion des risques ICT incluant la gestion des secrets.

## Décision

Adopter **HashiCorp Vault** déployé en HA sur Kubernetes (Raft storage) :
- Dynamic secrets : credentials DB éphémères (TTL), rotation automatique
- PKI engine pour les certificats mTLS (complément Istio)
- Vault Agent Injector ou CSI driver pour l'injection dans les pods
- Transit engine pour le chiffrement applicatif des données cartes (PCI-DSS)
- Audit log intégré (chaque accès tracé)
- Politique d'accès fine-grained par namespace/service account

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — HashiCorp Vault** | Dynamic secrets, PKI, transit engine, audit | **4,45** |
| B — K8s Secrets + Sealed Secrets | Secrets K8s natifs, chiffrés pour GitOps | 3,55 |
| C — KMS Cloud (AWS KMS) | Gestion clés par le cloud provider | 3,85 |

## Justification

- **Dynamic secrets** : seul Vault offre des credentials DB éphémères avec rotation automatique, éliminant les secrets statiques.
- **Transit engine** : chiffrement applicatif des données cartes PCI-DSS sans exposer les clés aux applications.
- **Audit trail exhaustif** : chaque accès à un secret est tracé (PCI-DSS Req. 10).
- **Souveraineté** : auto-hébergé, pas de dépendance tiers ICT (DORA Art. 28–44), contrairement au Cloud KMS.
- **Intégration K8s mature** : Vault Agent Injector injecte les secrets dans les pods de manière transparente.

## Conséquences

- Infrastructure Vault HA à opérer (3 replicas min, Raft storage, unseal process).
- Formation des équipes dev sur l'accès aux secrets via Vault (vs fichiers .properties).
- PKI engine centralise la gestion des certificats en complément d'Istio et cert-manager.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Vault indisponible = pas d'accès aux secrets | Faible | Critique | HA Raft (3 replicas), auto-unseal via KMS, PCA/PRA |
| Complexité opérationnelle (unseal, rotation, policies) | Moyenne | Moyen | Documentation, runbooks, formation SRE dédiée |
| Vault OSS vs Enterprise (manque de features) | Faible | Faible | Vault OSS couvre les besoins, Enterprise si namespaces multiples nécessaires |
