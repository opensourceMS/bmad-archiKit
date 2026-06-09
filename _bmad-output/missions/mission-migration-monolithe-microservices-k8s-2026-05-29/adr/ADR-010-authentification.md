# ADR-010 : Authentification — Keycloak OAuth2/OIDC

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, RSSI
- **Catégorie** : Sécurité

---

## Contexte

Le monolithe actuel utilise Spring Security avec sessions HTTP (JSESSIONID, sticky sessions). La migration vers des microservices stateless impose un modèle d'authentification distribué. Les API DSP2/PSD2 et l'annuaire LDAP/AD existant doivent être intégrés. La conformité PCI-DSS Req. 7/8 (contrôle d'accès, authentification forte) est obligatoire.

## Décision

Adopter **Keycloak** comme serveur d'identité centralisé, déployé en HA sur Kubernetes avec PostgreSQL dédié :
- OAuth2 Authorization Code + PKCE pour les clients web/mobile
- JWT access tokens signés RS256, validés localement par chaque microservice
- RBAC + fine-grained authorization via Keycloak Authorization Services
- Fédération avec l'annuaire LDAP/AD existant
- Support OIDC et SAML (migration progressive du legacy)

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| **A — Keycloak OAuth2/OIDC** | Serveur d'identité open source, HA sur K8s | **4,60** |
| B — mTLS inter-services + JWT custom | mTLS via mesh + Spring Authorization Server | 4,05 |
| C — SAML legacy + bridge OAuth2 | Conservation du SAML + bridge Keycloak | 2,95 |

## Justification

- **Standard de facto** : Keycloak est le standard open source IAM en environnement bancaire Java/K8s.
- **Conformité PCI-DSS** : Req. 7 (contrôle d'accès basé sur les rôles), Req. 8 (authentification forte, MFA).
- **Fédération LDAP native** : intégration transparente avec l'annuaire existant.
- **Intégration Spring Security** : support natif OAuth2/OIDC, JWT validation dans chaque microservice.
- **Complémentarité** : le mTLS inter-services (Option B) est assuré par Istio (cf. ADR-011).

## Conséquences

- Keycloak est un composant critique (SPOF d'authentification) → déploiement HA multi-AZ obligatoire.
- PostgreSQL dédié pour Keycloak, PCA/PRA documenté (DORA Art. 11–12).
- Migration progressive des sessions HTTP vers JWT stateless.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Keycloak indisponible = plus d'authentification | Faible | Critique | HA multi-AZ (3 replicas min), PCA/PRA, cache JWT côté client |
| Migration des sessions HTTP legacy | Moyenne | Moyen | Migration progressive par flux, dual-auth pendant la transition |
| Montée de version Keycloak (breaking changes) | Moyenne | Moyen | Environnement de staging, tests de non-régression automatisés |
