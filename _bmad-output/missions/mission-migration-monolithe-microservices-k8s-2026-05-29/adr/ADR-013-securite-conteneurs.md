# ADR-013 : Sécurité conteneurs — Trivy + OPA/Gatekeeper

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, RSSI, SRE
- **Catégorie** : Sécurité

---

## Contexte

Les images Docker doivent être sécurisées (PCI-DSS Req. 6 — développement sécurisé). La supply chain logicielle est un vecteur d'attaque critique. Un admission controller doit enforcer les politiques de sécurité sur le cluster Kubernetes.

## Décision

Adopter la stack open source **Trivy + OPA/Gatekeeper + Cosign** :
- **Trivy** : scan de vulnérabilités des images dans le pipeline CI et dans Harbor
- **OPA/Gatekeeper** : admission controller K8s pour enforcer les politiques de sécurité
- **Cosign** (Sigstore) : signature des images, vérification à l'admission
- **SBOM** : génération automatique (Syft/Trivy) pour la traçabilité supply chain
- **Falco** en complément pour la détection runtime

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Trivy + OPA/Gatekeeper + Cosign** | Stack open source CNCF | **4,30** |
| B — Prisma Cloud (Palo Alto) | Solution commerciale intégrée | 4,15 |
| C — Aqua Security | Solution commerciale spécialisée containers | 4,05 |

## Justification

- **Couverture PCI-DSS Req. 6** : scan d'images, admission control, supply chain signée.
- **Intégration native** : Trivy intégré dans Harbor (déjà retenu), OPA/Gatekeeper natif K8s.
- **Flexibilité** : OPA Rego permet des politiques personnalisées vs admission controllers propriétaires.
- **Coût** : 100 % open source, CNCF, pérennité assurée.
- **Falco** compense l'absence de runtime protection des solutions commerciales.

**Politiques OPA minimales** :
- Interdiction containers root / privileged
- Registry autorisé uniquement (Harbor interne)
- Images signées obligatoires (Cosign)
- Pas de tag `latest`
- Resource limits obligatoires
- Read-only root filesystem

## Conséquences

- Politiques OPA (Rego) à développer et maintenir.
- Falco à déployer en DaemonSet pour la détection runtime.
- Pipeline CI étendu : build → scan Trivy → sign Cosign → push Harbor.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Faux positifs Trivy bloquant les déploiements | Moyenne | Moyen | Politique de seuils (bloquer Critical/High, warning Medium), exceptions documentées |
| Politiques OPA trop restrictives en début de projet | Moyenne | Moyen | Mode audit d'abord, puis enforce progressif |
| Falco : bruit (faux positifs runtime) | Moyenne | Faible | Tuning des règles, focus sur le namespace CDE |
