# ADR-011 : Service Mesh — Istio ambient

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE, RSSI
- **Catégorie** : Sécurité / Infrastructure

---

## Contexte

L'architecture microservices sur Kubernetes nécessite un mTLS automatique inter-services pour la conformité PCI-DSS (Req. 1 segmentation CDE, Req. 4 chiffrement en transit), des authorization policies granulaires (least privilege) et une observabilité L7 sans instrumentation applicative.

## Décision

Adopter **Istio en mode ambient** (ztunnel, sans sidecar) comme service mesh pour le trafic Est-Ouest inter-services. Adoption progressive : mode PERMISSIVE d'abord, puis STRICT namespace par namespace.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Istio** | mTLS strict, Authorization Policies L7, Envoy proxy | **4,20** |
| B — Linkerd | mTLS léger, authorization basiques, empreinte réduite | 4,00 |
| C — Sans mesh (Spring Security) | mTLS manuel, pas de sidecar | 3,55 |

## Justification

- **PCI-DSS Req. 1 & 4** : mTLS strict et Authorization Policies L7 démontrent la segmentation du CDE et le chiffrement en transit au QSA.
- **Least privilege** : contrôle granulaire (quel service peut appeler quel endpoint, par path/méthode/JWT claims).
- **Observabilité** : métriques, traces et access logs L7 sans code applicatif.
- **Mode ambient** : réduit la complexité opérationnelle (pas de sidecar Envoy, ztunnel par nœud), overhead CPU/mémoire réduit.
- **Intégration Keycloak** : validation JWT au niveau du mesh.

## Conséquences

- Courbe d'apprentissage Istio significative pour les SRE (formation 3–4 semaines).
- Kiali déployé pour la visualisation du mesh et le debug.
- Istio déployé progressivement — d'abord sur les namespaces des premiers microservices, pas sur le monolithe.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Complexité opérationnelle Istio | Élevée | Moyen | Formation SRE, adoption progressive, Kiali, mode ambient |
| Overhead de performance (data path) | Faible | Faible | Mode ambient réduit l'overhead vs sidecar classique |
| Compétences Istio rares sur le marché | Moyenne | Moyen | Formation interne, documentation opérationnelle |
