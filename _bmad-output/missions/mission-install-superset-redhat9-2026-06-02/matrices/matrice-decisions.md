---
title: "Matrice de décisions"
mission: "mission-install-superset-redhat9-2026-06-02"
agent: "samourai-decision-writer"
created: 2026-06-02
status: draft
---

# Matrice de décisions — Apache Superset sur RHEL 9

## Synthèse des décisions d'architecture

| ADR | Sujet | Option retenue | Alternative écartée | Justification | Impact |
|-----|-------|---------------|---------------------|---------------|--------|
| ADR-001 | Mode de déploiement | Bare-metal (virtualenv) | Podman conteneurisé | Simplicité opérationnelle, pas de registre air-gapped, audit direct | Fondamental — conditionne toute la stack |
| ADR-002 | Base de métadonnées | PostgreSQL 15+ | MySQL/MariaDB | SGBD de référence Superset, HA Patroni, pgAudit RGPD | Critique — stabilité et conformité |
| ADR-003 | HA PostgreSQL | Patroni + etcd | repmgr | Consensus distribué sans split-brain, failover déterministe | Critique — continuité de service |
| ADR-004 | Cache/broker | Redis Sentinel | Redis Cluster | Volume adapté, support natif Celery, simplicité | Élevé — performance et tâches async |
| ADR-005 | Authentification | LDAP direct | OAuth2/OIDC Keycloak | Pas de composant supplémentaire, support natif FAB | Élevé — sécurité et accès |
| ADR-006 | Scheduler | celery-redbeat | Celery Beat | Locking distribué, failover auto, élimine le SPOF | Moyen — fiabilité des tâches planifiées |
| ADR-007 | Reverse proxy | Nginx + Keepalived | HAProxy | Composant unique (proxy+TLS+statiques+WS), VIP | Élevé — point d'entrée utilisateurs |
| ADR-008 | Hardening OS | CIS Level 1 (+L2 sélectif) | CIS Level 2 complet | Compatibilité applicative, baseline reconnue | Élevé — sécurité et conformité |
| ADR-009 | Chiffrement at-rest | LUKS2 + Clevis/Tang | Pas de chiffrement | Exigence RGPD Art.32, overhead < 5% avec AES-NI | Critique — conformité réglementaire |
| ADR-010 | Déploiement | Ansible (playbooks+roles) | Scripts shell | Idempotence, auditabilité, Vault intégré, 13 VMs | Fondamental — reproductibilité |
| ADR-011 | Supervision | Prometheus + Grafana | Stack existante client | Couverture complète J1, exporters natifs, autonomie | Moyen — observabilité |
| ADR-012 | Gestion secrets | Fichiers config + Ansible Vault | HashiCorp Vault | Proportionné (~20 secrets), pas d'infra supplémentaire | Moyen — sécurité des credentials |

## Matrice des interdépendances

```
ADR-001 (bare-metal) ──► ADR-010 (Ansible) ──► ADR-012 (Ansible Vault)
ADR-002 (PostgreSQL) ──► ADR-003 (Patroni)
ADR-004 (Redis Sentinel) ──► ADR-006 (redbeat)
ADR-007 (Nginx) ──► ADR-001 (bare-metal)
ADR-008 (CIS L1) ──► ADR-009 (LUKS2)
ADR-009 (LUKS2) ──► ADR-012 (gestion clés)
```

## Critères transversaux

| Critère | Poids | Couverture |
|---------|-------|------------|
| Conformité RGPD | Critique | ADR-005 (LDAP), ADR-009 (LUKS2), ADR-002 (pgAudit) |
| Haute disponibilité | Critique | ADR-003 (Patroni), ADR-004 (Sentinel), ADR-006 (redbeat), ADR-007 (Keepalived) |
| Compatibilité air-gapped | Critique | ADR-001 (pas de registre), ADR-010 (Ansible), ADR-012 (pas de Vault) |
| Simplicité opérationnelle | Élevé | Tous — principe de parcimonie appliqué systématiquement |
| Sécurité | Critique | ADR-008 (CIS), ADR-009 (LUKS2), ADR-005 (LDAP TLS), ADR-012 (secrets) |
| Évolutivité | Moyen | ADR-005 (migration OIDC préparée), ADR-012 (migration Vault possible) |

## Décisions réversibles vs irréversibles

| Type | ADR concernés |
|------|---------------|
| **Irréversibles** (coûteuses à changer) | ADR-001, ADR-002, ADR-003, ADR-009, ADR-010 |
| **Réversibles** (migration possible) | ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-011, ADR-012 |
