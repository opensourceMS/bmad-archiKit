---
title: "LLD — {sujet}"
mission: "{mission}"
agent: "samourai-lld-writer"
version: "{version}"
auteur: "{auteur}"
created: "{date}"
updated: "{date}"
status: draft
classification: "{confidentiel|interne|public}"
---

# Low-Level Design — {sujet}

## 0. Traçabilité et limites

### 0.1 Références HLD et ADR

| Élément LLD | Composant HLD | ADR | Exigence / risque couvert |
|-------------|---------------|-----|---------------------------|
| {composant} | {HLD §x} | {ADR-NNN} | {exigence/R-xxx} |

### 0.2 Hypothèses, contraintes et informations manquantes

| ID | Type | Description | Impact implémentation | Action |
|----|------|-------------|-----------------------|--------|
| H-001 | Hypothèse | {description} | {impact} | {vérification} |
| C-001 | Contrainte | {description} | {impact} | {respect/écart} |
| Q-001 | Information manquante | {question} | {impact} | {responsable/date} |

### 0.3 Hors périmètre LLD

{Décisions non stabilisées, composants externes et détails volontairement exclus.}

## 1. Prérequis système

| Package / Outil | Version minimale | Rôle | Obligatoire |
|----------------|-----------------|------|------------|
| {package} | {version} | {rôle} | {oui/non} |

---

## 2. Configuration système / OS

### 2.1 Paramètres système

{Décrire les paramètres OS à configurer : limites fichiers ouverts, mémoire partagée, paramètres noyau (sysctl), swap.}

### 2.2 Sécurité OS

{Décrire le durcissement OS : utilisateurs applicatifs, permissions, SELinux/AppArmor, pare-feu local (iptables/nftables).}

### 2.3 Configuration réseau

{Décrire la configuration réseau : interfaces, DNS, proxy, ports ouverts, règles firewall applicables.}

---

## 3. Installation et déploiement

### 3.1 Procédure d'installation

{Procédure pas-à-pas numérotée pour l'installation du composant. Chaque étape doit être reproductible.}

1. {Étape 1}
2. {Étape 2}
3. {Étape 3}

### 3.2 Configuration du déploiement

{Détailler la configuration de déploiement : manifests Kubernetes (Deployment, Service, Ingress), docker-compose, scripts Terraform/Ansible.}

---

## 4. Configuration applicative

### 4.1 Fichiers de configuration

{Lister les fichiers de configuration clés, leur emplacement, et les paramètres critiques à ajuster par environnement.}

| Fichier | Emplacement | Description |
|---------|------------|------------|
| {fichier} | {chemin} | {rôle du fichier} |

### 4.2 Variables d'environnement et secrets

{Lister les variables d'environnement requises. Préciser lesquelles sont des secrets (stockés dans Vault, AWS Secrets Manager, etc.).}

| Variable | Description | Secret | Valeur par défaut |
|----------|-----------|--------|------------------|
| {VAR_NAME} | {description} | {oui/non} | {valeur ou N/A} |

---

## 5. Sécurité détaillée

### 5.1 Certificats TLS

{Décrire la gestion des certificats : autorité de certification, renouvellement, emplacement, rotation.}

### 5.2 Chiffrement

{Préciser les algorithmes de chiffrement utilisés : at-rest (AES-256), in-transit (TLS 1.3), gestion des clés.}

### 5.3 Authentification et autorisation

{Détailler les mécanismes : OAuth2 flows, scopes, rôles RBAC, policies ABAC, tokens JWT (durée, claims).}

---

## 6. Modèle de données

### 6.1 Schémas

{Décrire les tables/collections principales, leurs colonnes/champs, types, contraintes. Référencer le diagramme ERD.}

### 6.2 Migrations

{Décrire la stratégie de migration de schéma : outil (Flyway, Liquibase, Alembic), convention de nommage, rollback.}

### 6.3 Indexation

{Lister les index prévus, leur justification (requêtes fréquentes), et l'impact attendu sur les performances.}

---

## 7. Contrats d'API

### 7.1 Endpoints

| Méthode | Endpoint | Description | Auth requise |
|---------|---------|------------|-------------|
| {GET/POST/PUT/DELETE} | {/api/v1/resource} | {description} | {oui/non} |

### 7.2 Payloads (exemples)

{Fournir des exemples de requêtes et réponses JSON pour les endpoints principaux.}

### 7.3 Codes d'erreur

| Code HTTP | Code métier | Description | Action client |
|-----------|------------|------------|--------------|
| {4xx/5xx} | {ERR_XXX} | {description} | {action recommandée} |

---

## 8. Monitoring et observabilité

### 8.1 Métriques applicatives

{Lister les métriques exposées (Prometheus) : compteurs, jauges, histogrammes. Nommer les métriques selon la convention.}

### 8.2 Alertes

| Alerte | Condition | Seuil | Sévérité | Destinataire |
|--------|----------|-------|----------|-------------|
| {nom} | {condition} | {seuil} | {critique/warning/info} | {équipe} |

### 8.3 Dashboards

{Lister les dashboards Grafana prévus : nom, métriques affichées, audience cible.}

---

## 9. Backup et restauration

### 9.1 Procédure de sauvegarde

{Décrire la procédure : type (full, incrémental), fréquence, rétention, outil utilisé.}

### 9.2 Procédure de restauration

{Procédure pas-à-pas pour restaurer à partir d'un backup. Inclure le RTO estimé.}

### 9.3 Tests de restauration

{Fréquence des tests de restauration, critères de succès, dernière exécution.}

---

## 10. Procédures opérationnelles

### 10.1 Démarrage / Arrêt

{Commandes et procédures pour démarrer et arrêter proprement le composant.}

### 10.2 Scaling

{Procédure de scaling horizontal/vertical : commandes, seuils, auto-scaling policies.}

### 10.3 Gestion des incidents

{Procédure d'escalade, runbooks de résolution pour les incidents connus, contacts d'astreinte.}

---

## 11. Exemples de code et configuration

{Fournir les snippets de configuration, manifests Kubernetes, extraits de code illustrant les patterns clés.}

```yaml
# {Exemple : manifest Kubernetes, docker-compose, config applicative}
{contenu}
```

---

## 12. Checklist de validation

| # | Critère | Statut | Commentaire |
|---|---------|--------|------------|
| 1 | Prérequis système vérifiés | {OK/KO/N/A} | {commentaire} |
| 2 | Configuration sécurité appliquée | {OK/KO/N/A} | {commentaire} |
| 3 | Certificats TLS en place | {OK/KO/N/A} | {commentaire} |
| 4 | Migrations de données exécutées | {OK/KO/N/A} | {commentaire} |
| 5 | Monitoring et alertes configurés | {OK/KO/N/A} | {commentaire} |
| 6 | Backup testé et fonctionnel | {OK/KO/N/A} | {commentaire} |
| 7 | Tests de charge réalisés | {OK/KO/N/A} | {commentaire} |
| 8 | Documentation opérationnelle à jour | {OK/KO/N/A} | {commentaire} |

### 12.1 Vérification des attributs qualité

| Axe obligatoire | Paramètre / mécanisme LLD | Test ou preuve | Cible | Statut |
|-----------------|---------------------------|----------------|-------|--------|
| Sécurité | {configuration/contrôle} | {test/audit} | {cible} | {OK/KO} |
| Exploitation | {logs/métriques/runbook} | {exercice} | {cible} | {OK/KO} |
| Performance | {timeout/pool/cache} | {test de charge} | {cible} | {OK/KO} |
| Coût | {ressources/licences} | {estimation} | {budget} | {OK/KO} |
| Scalabilité | {autoscaling/partitionnement} | {test capacité} | {cible} | {OK/KO} |
| Résilience | {retry/circuit breaker/backup} | {chaos/PRA} | {RTO/RPO} | {OK/KO} |
| Maintenabilité | {modularité/tests/mise à jour} | {quality gate} | {cible} | {OK/KO} |

### 12.2 État de validation

- **Écarts au HLD/ADR :** {aucun ou liste}
- **Risques Élevés/Critiques non couverts :** {aucun ou liste}
- **Informations bloquantes :** {aucune ou Q-xxx}
- **Avis du rédacteur :** {conforme/non conforme pour revue, jamais VALIDE}
