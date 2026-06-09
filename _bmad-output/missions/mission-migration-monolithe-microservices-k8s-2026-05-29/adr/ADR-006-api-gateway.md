# ADR-006 : API Gateway — Kong (edge) + Istio (mesh)

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE
- **Catégorie** : Architecture d'intégration

---

## Contexte

La migration Strangler Fig nécessite un API Gateway pour le routage progressif du trafic du monolithe vers les microservices. Le système doit gérer le trafic externe (clients, DSP2, partenaires) et interne (inter-services), avec des exigences de performance, sécurité PCI-DSS (mTLS) et observabilité.

## Décision

Adopter une architecture **hybride** :
- **Kong** comme edge gateway (trafic Nord-Sud) : routage Strangler Fig, authentification OAuth2/OIDC, rate limiting DSP2, analytics API.
- **Istio** comme service mesh (trafic Est-Ouest) : mTLS automatique inter-services, observabilité L7, traffic management (canary deployments).

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Spring Cloud Gateway | Gateway Java, même écosystème Spring | 3,20 |
| **B — Kong** | Gateway Nginx/OpenResty, riche en plugins | **4,25** |
| C — Envoy / Istio Gateway | Gateway intégrée au service mesh | 3,85 |

## Justification

- **Performance** : Kong (Nginx natif) offre des performances supérieures à Spring Cloud Gateway (JVM).
- **Plugins** : catalogue riche (auth, rate limiting, analytics, logging) accélérant l'implémentation.
- **Séparation des responsabilités** : Kong gère l'edge (externe), Istio gère le mesh (interne). Pattern éprouvé évitant de surcharger le gateway.
- **PCI-DSS** : mTLS automatique Istio pour le chiffrement inter-services dans le CDE (Req. 4).
- **Routage Strangler Fig** : Kong redirige progressivement les routes du monolithe vers les microservices.

## Conséquences

- Deux composants d'infrastructure à opérer (Kong + Istio) → charge SRE accrue.
- Istio déployé progressivement, d'abord sur les namespaces des premiers microservices extraits.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Double complexité opérationnelle (Kong + Istio) | Élevée | Moyen | Formation SRE, adoption progressive d'Istio |
| Kong OSS vs Enterprise | Moyenne | Moyen | Évaluer si les fonctionnalités Enterprise justifient le coût de licence |
| Latence ajoutée par le double hop (Kong → Istio sidecar) | Faible | Faible | Monitoring latence P99, optimisation du data path |
