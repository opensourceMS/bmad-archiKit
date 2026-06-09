---
title: "Analyse des risques"
mission: "mission-openstack-kolla-kayobe-2026-06-01"
agent: "samourai-risk-analyst"
created: 2026-06-01
updated: 2026-06-01
status: validé
references:
  - analyses/contexte-metier.md
  - analyses/securite.md
  - analyses/options-cloud-infra.md
  - analyses/options-solution.md
  - analyses/integration.md
  - analyses/donnees.md
---

# Analyse des risques — OpenStack Kolla-Ansible / Kayobe

Ce document présente l'analyse exhaustive des risques pour le déploiement greenfield d'un cloud privé OpenStack via Kolla-Ansible / Kayobe (21 nœuds, OVN, Ceph all-flash NVMe, Rocky Linux 9, Barbican+Vault, topologie leaf-spine, multi-environnement, Pilot Light PRA) dans un contexte enterprise SI interne avec exigences HA, RGPD et HDS.

---

## Échelle d'évaluation

| Niveau | Probabilité | Impact |
|---|---|---|
| **1** | Très improbable (< 5%) | Négligeable — dégradation mineure, aucun effet métier |
| **2** | Improbable (5-15%) | Mineur — interruption partielle < 1h, workaround disponible |
| **3** | Possible (15-40%) | Modéré — interruption de service 1-4h, impact métier limité |
| **4** | Probable (40-70%) | Majeur — interruption > 4h, perte de données partielle, non-conformité |
| **5** | Quasi-certain (> 70%) | Critique — arrêt complet, perte de données, sanction réglementaire, impact financier majeur |

**Score de risque** = Probabilité × Impact. Seuils :
- **1-4** : Faible (accepté avec surveillance)
- **5-9** : Moyen (plan de mitigation recommandé)
- **10-15** : Élevé (plan de mitigation obligatoire)
- **16-25** : Critique (action immédiate, escalade direction)

---

## 1. Risques techniques

### 1.1 Infrastructure (hardware et réseau)

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RT-01 | **Panne serveur physique (contrôleur)** | 3 | 4 | **12** | Perte d'un des 3 nœuds contrôleurs. Le quorum Galera/RabbitMQ est maintenu (2/3) mais la tolérance aux pannes est réduite à zéro. Une seconde panne provoque un arrêt du control plane. |
| RT-02 | **Panne serveur physique (compute)** | 3 | 3 | **9** | Perte d'un des 10 nœuds compute = perte de 10% de la capacité. Les VMs doivent être évacuées (manuellement ou via Masakari). Interruption des workloads hébergés sur ce nœud. |
| RT-03 | **Partition réseau (split-brain)** | 2 | 5 | **10** | Un partitionnement réseau entre nœuds contrôleurs provoque un split-brain Galera. Le cluster MariaDB passe en état non-primaire sur la partition minoritaire, refusant les écritures. Risque d'incohérence si la détection est tardive. |
| RT-04 | **Dégradation Ceph (perte d'un OSD node)** | 3 | 3 | **9** | Perte de 6 OSD NVMe sur 30 (un nœud OSD). Ceph entre en état HEALTH_WARN et lance le rebalancing. Performance dégradée pendant la reconstruction (~10-30 min sur NVMe all-flash). Réplication ×3 maintenue tant que 2 réplicas subsistent. |
| RT-05 | **Double panne Ceph (2 nœuds OSD)** | 1 | 5 | **5** | Perte simultanée de 2 nœuds OSD = risque de perte de données si des PG n'ont plus que 1 réplica. Le cluster passe en HEALTH_ERR. Scénario rare mais catastrophique. |
| RT-06 | **Panne leaf switch** | 2 | 4 | **8** | Perte d'un switch leaf = isolement des nœuds connectés. Les nœuds sur d'autres leaves continuent de fonctionner. Impact proportionnel au nombre de nœuds sur ce leaf (typiquement 7 nœuds). |
| RT-07 | **Panne spine switch** | 1 | 3 | **3** | Perte d'un des 2 spines = dégradation de 50% de la bande passante inter-leaf. Pas de perte de connectivité (ECMP sur le spine restant). |
| RT-08 | **Panne alimentation / onduleur** | 2 | 5 | **10** | Perte de l'alimentation principale du rack. Si l'onduleur (UPS) est insuffisant ou défaillant, arrêt brutal de tous les nœuds du rack. Risque de corruption des données Galera et Ceph si arrêt non gracieux. |
| RT-09 | **Défaillance IPMI/BMC** | 3 | 2 | **6** | Perte de l'accès out-of-band à un ou plusieurs serveurs. Impact sur le provisioning Bifrost et les opérations de recovery (redémarrage à distance impossible). |

### 1.2 Logiciels

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RT-10 | **Échec d'upgrade OpenStack** | 3 | 4 | **12** | Les rolling upgrades Kolla-Ansible peuvent échouer en raison d'incompatibilités entre services, de changements d'API, ou de problèmes de migration de schéma DB. Rollback complexe (Kolla-Ansible ne supporte pas nativement le rollback). |
| RT-11 | **Corruption d'image conteneur** | 2 | 4 | **8** | Image Docker Kolla corrompue dans le registry privé (seed). Le déploiement ou le redémarrage d'un service échoue. Si le registry est l'unique source, aucun fallback. |
| RT-12 | **Bug OVN (datapath)** | 2 | 4 | **8** | Bug dans OVN affectant le routage, le NAT ou les security groups. Symptômes : perte de connectivité réseau pour les VMs, flux bloqués ou mal routés. Diagnostic complexe (inspection des flows OVS, logs OVN NB/SB). |
| RT-13 | **Régression Kayobe / Ansible** | 2 | 3 | **6** | Mise à jour d'Ansible ou de Kayobe introduisant une régression. Les playbooks existants échouent ou produisent un état incohérent. |
| RT-14 | **Incompatibilité Rocky Linux 9 kernel** | 2 | 3 | **6** | Mise à jour du kernel Rocky Linux 9 introduisant une régression avec les modules réseau (OVN/OVS), les drivers NVMe, ou les fonctionnalités Ceph. |
| RT-15 | **Perte du nœud seed** | 2 | 4 | **8** | Le seed héberge Bifrost et le registry Docker. Sa perte empêche le provisioning de nouveaux nœuds et le re-pull des images conteneur. Le cluster existant continue de fonctionner mais les opérations day-2 sont bloquées. |

### 1.3 Performances

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RT-16 | **Goulot d'étranglement RabbitMQ** | 4 | 3 | **12** | RabbitMQ est le composant le plus sensible aux problèmes de performance dans OpenStack. Sous-dimensionnement RAM, queues non drainées, partitions réseau Erlang → messages en attente, latence API, timeout des services. Cause n°1 de dégradation en production. |
| RT-17 | **Latence Ceph sous charge** | 2 | 3 | **6** | Sous charge I/O importante (rebuild + workload production), la latence Ceph peut augmenter (>10 ms). Impact sur les VMs avec des workloads transactionnels (BDD). Mitigé par le all-flash NVMe mais pas éliminé. |
| RT-18 | **Saturation bande passante réseau** | 2 | 3 | **6** | Saturation des liens 25 GbE entre les leaves et les spines lors de pics de trafic (rebuild Ceph + trafic overlay OVN + trafic provider). Dégradation globale des performances réseau. |
| RT-19 | **Saturation OpenSearch** | 3 | 2 | **6** | Volume de logs supérieur aux estimations (>50 Go/jour). OpenSearch colocalisé sur les contrôleurs consomme trop de RAM/CPU, impactant les services OpenStack. |
| RT-20 | **Contention Galera (wsrep)** | 2 | 3 | **6** | Sous forte charge d'écritures concurrentes, le protocole de certification Galera (wsrep) peut provoquer des conflits et des deadlocks. Latence accrue sur les opérations API nécessitant des écritures DB. |

---

## 2. Risques opérationnels

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RO-01 | **Pénurie de compétences Kayobe/Kolla** | 4 | 4 | **16** | Kayobe et Kolla-Ansible requièrent une expertise combinée Ansible, Docker, OpenStack et réseau SDN. Le vivier de compétences est restreint. Départ d'un expert clé = blocage opérationnel. |
| RO-02 | **Erreur humaine en production** | 3 | 4 | **12** | Exécution d'un playbook Ansible sur le mauvais environnement (staging vs prod), suppression accidentelle de ressources, mauvaise configuration réseau. L'approche IaC réduit le risque mais ne l'élimine pas. |
| RO-03 | **Échec de patching OS** | 3 | 3 | **9** | Mise à jour de sécurité Rocky Linux 9 provoquant une régression. Le patching doit être testé en staging avant application en production (workflow multi-env Kayobe). Délai de correction CVE critiques < 72h (exigence HDS). |
| RO-04 | **Obsolescence des runbooks** | 3 | 3 | **9** | Les procédures opérationnelles (runbooks) ne sont pas maintenues à jour après les upgrades. L'équipe suit des procédures obsolètes en situation de crise, aggravant l'incident. |
| RO-05 | **Lacunes de monitoring** | 3 | 3 | **9** | Alertes manquantes ou mal calibrées (seuils trop hauts/bas). Un incident silencieux se dégrade avant détection. Exemples : Ceph slow requests non alertées, RabbitMQ queue depth non monitorée, certificat expirant sans alerte. |
| RO-06 | **Échec de restauration PRA** | 3 | 5 | **15** | Le PRA Pilot Light n'a pas été testé régulièrement. En situation de sinistre réel, la procédure de bascule échoue (RBD mirror désynchronisé, DB incohérente, DNS non basculé). Perte de service prolongée. |
| RO-07 | **Drift de configuration** | 3 | 3 | **9** | Modifications manuelles (hors Kayobe) sur les nœuds de production. L'état réel diverge de l'état déclaré dans Git. Le prochain déploiement Kayobe écrase les modifications ou échoue. |
| RO-08 | **Capacity planning insuffisant** | 3 | 3 | **9** | Croissance du nombre de VMs/volumes non anticipée. Les nœuds compute ou OSD sont saturés. Délai d'approvisionnement hardware (8-16 semaines) incompatible avec l'urgence. |

---

## 3. Risques sécurité

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RS-01 | **Compromission de Vault** | 1 | 5 | **5** | Vault stocke tous les secrets (mots de passe, clés de chiffrement, certificats TLS, clés Barbican). Sa compromission expose l'intégralité de la plateforme. Vecteurs : vulnérabilité Vault, compromission du token root, accès physique non autorisé. |
| RS-02 | **Expiration de certificat TLS non détectée** | 3 | 4 | **12** | Un certificat TLS expire sans que l'alerte Prometheus ne soit traitée. Les services OpenStack refusent les connexions TLS. Panne de service pouvant affecter l'ensemble du control plane si le certificat HAProxy est concerné. |
| RS-03 | **Évasion de conteneur (container escape)** | 1 | 5 | **5** | Exploitation d'une vulnérabilité du runtime Docker ou du kernel pour s'échapper du conteneur et accéder à l'hôte. Risque amplifié par les conteneurs Kolla nécessitant des capabilities élevées (nova-compute, ovn-controller). |
| RS-04 | **Attaque DDoS sur les API** | 2 | 3 | **6** | Attaque par déni de service sur les endpoints API OpenStack exposés (Horizon, Keystone, Nova). HAProxy rate limiting et le firewall périmétrique mitigent le risque mais un DDoS volumétrique peut saturer le lien réseau. |
| RS-05 | **Menace interne (insider threat)** | 2 | 4 | **8** | Un administrateur malveillant ou négligent ayant un accès privilégié (admin Keystone, accès SSH root, accès Vault) peut exfiltrer des données, saboter la plateforme ou désactiver les contrôles de sécurité. |
| RS-06 | **Vulnérabilité 0-day OpenStack** | 2 | 4 | **8** | Publication d'une CVE critique affectant un service OpenStack core (Keystone, Nova, Neutron). Délai entre la publication et la disponibilité du patch Kolla = fenêtre d'exposition. |
| RS-07 | **Compromission du bastion SSH** | 1 | 5 | **5** | Le bastion est le point d'entrée unique pour l'administration. Sa compromission donne un accès à l'ensemble de l'infrastructure de management. |
| RS-08 | **Fuite de secrets Ansible Vault** | 2 | 4 | **8** | Le fichier de mots de passe Kolla (`passwords.yml`) ou la clé Ansible Vault est exposé (commit Git accidentel, fuite via logs, accès non autorisé au control host). Tous les mots de passe de la plateforme sont compromis. |
| RS-09 | **Supply chain attack (images conteneurs)** | 1 | 5 | **5** | Compromission des images Kolla en amont (dépôt source, pipeline CI, registry public). Le registry privé du seed déploie des images contenant du code malveillant. |
| RS-10 | **Exploitation des interfaces IPMI** | 2 | 5 | **10** | Si le réseau IPMI n'est pas correctement isolé, un attaquant accède aux BMC et peut redémarrer, éteindre ou reconfigurer les serveurs physiques. Firmware BMC souvent vulnérable. |

---

## 4. Risques conformité

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RC-01 | **Retard de certification HDS** | 3 | 5 | **15** | Le processus de certification HDS prend 6-12 mois (audit ISO 27001 + exigences complémentaires HDS). Un retard repousse la mise en production pour les workloads de santé. Bloquant légal. |
| RC-02 | **Non-conformité RGPD — notification de violation** | 2 | 5 | **10** | En cas de violation de données personnelles, la notification CNIL doit intervenir sous 72h (Art. 33 RGPD). Procédure absente ou non testée = dépassement du délai légal = sanction administrative (jusqu'à 4% du CA). |
| RC-03 | **Échec d'audit HDS/ISO 27001** | 2 | 4 | **8** | L'auditeur identifie des non-conformités majeures (logs incomplets, droits d'accès non revus, procédures non documentées, PRA non testé). Non-conformité majeure = suspension de la certification. |
| RC-04 | **Absence d'AIPD (Analyse d'Impact)** | 3 | 4 | **12** | L'AIPD est obligatoire si le cloud héberge des traitements de données de santé à grande échelle. Son absence constitue une non-conformité RGPD directe, détectable en cas de contrôle CNIL. |
| RC-05 | **Défaut de traçabilité des accès** | 2 | 4 | **8** | Les logs d'audit (Keystone CADF, auditd) ne couvrent pas tous les accès aux données de santé, ou la rétention est insuffisante (< 5 ans pour HDS). Constaté lors d'un audit = non-conformité. |
| RC-06 | **Non-conformité NIS2** | 2 | 3 | **6** | Si l'entreprise est classée entité essentielle ou importante au sens de la directive NIS2, des obligations supplémentaires s'appliquent (gestion des risques cyber, notification d'incident, gouvernance). Non-respect = sanctions. |

---

## 5. Risques projet

| ID | Risque | Probabilité | Impact | Score | Description |
|---|---|---|---|---|---|
| RP-01 | **Dépassement budgétaire** | 3 | 3 | **9** | Le budget CAPEX estimé (725K€–1.15M€) peut être dépassé en raison de hausses de prix hardware, de besoins de capacité sous-estimés, ou de coûts d'accompagnement expert non planifiés. |
| RP-02 | **Retard de livraison** | 4 | 3 | **12** | Complexité de Kayobe/Kolla, intégration SI, certification HDS, formation des équipes — chaque composant peut générer des retards. Le chemin critique passe par la disponibilité hardware, la montée en compétences et la certification. |
| RP-03 | **Dérive du périmètre (scope creep)** | 3 | 3 | **9** | Ajout de services OpenStack supplémentaires (Octavia, Designate, Manila, Magnum) en cours de projet sans ajustement du planning et du budget. Chaque service ajouté augmente la complexité opérationnelle. |
| RP-04 | **Dépendance fournisseur hardware** | 3 | 3 | **9** | Délais d'approvisionnement des serveurs (8-16 semaines), ruptures de stock NVMe, fin de vie d'un modèle de switch. Dépendance au fabricant pour le firmware BMC et les drivers. |
| RP-05 | **Turnover de l'équipe projet** | 3 | 4 | **12** | Départ d'un ou plusieurs membres clés de l'équipe cloud pendant le déploiement ou les premiers mois d'exploitation. Perte de connaissances, ralentissement critique. Fortement lié à RO-01. |
| RP-06 | **Résistance au changement** | 3 | 2 | **6** | Les équipes applicatives habituées aux infrastructures traditionnelles (VMs sur VMware, stockage SAN) résistent à l'adoption d'OpenStack (APIs, self-service, workflows différents). Adoption lente, sous-utilisation de la plateforme. |
| RP-07 | **Indisponibilité du site DR** | 2 | 4 | **8** | Le site secondaire pour le PRA Pilot Light n'est pas disponible dans les délais (travaux datacenter, lien réseau non livré). Le PRA n'est pas opérationnel à la date prévue. |

---

## 6. Matrice des risques (heat map)

### 6.1 Vue d'ensemble

Le tableau ci-dessous positionne chaque risque identifié dans une matrice Impact × Probabilité. Les cellules sont colorées selon le niveau de risque.

```
                              IMPACT
                 1         2         3         4         5
              (Négl.)   (Mineur)  (Modéré)  (Majeur)  (Critique)
           ┌─────────┬─────────┬─────────┬─────────┬─────────┐
     5     │         │         │         │         │         │
  (Quasi-  │         │         │         │         │         │
  certain) │         │         │         │         │         │
           ├─────────┼─────────┼─────────┼─────────┼─────────┤
     4     │         │         │ RT-16   │ RO-01   │         │
  (Prob.)  │         │         │         │ RP-02   │         │
           │         │         │         │ RP-05   │         │
           ├─────────┼─────────┼─────────┼─────────┼─────────┤
     3     │         │ RT-19   │ RT-02   │ RT-01   │ RC-01   │
  (Poss.)  │         │         │ RT-04   │ RT-10   │ RO-06   │
           │         │         │ RO-03   │ RO-02   │         │
           │         │         │ RO-04   │ RC-04   │         │
           │         │         │ RO-05   │ RS-02   │         │
           │         │         │ RO-07   │         │         │
           │         │         │ RO-08   │         │         │
           │         │         │ RP-01   │         │         │
           │         │         │ RP-03   │         │         │
           │         │         │ RP-04   │         │         │
           │         │         │ RP-06   │         │         │
           ├─────────┼─────────┼─────────┼─────────┼─────────┤
     2     │         │         │ RT-17   │ RT-03   │ RC-02   │
  (Impr.)  │         │         │ RT-18   │ RT-06   │ RS-10   │
           │         │         │ RT-20   │ RT-11   │         │
           │         │         │ RS-04   │ RT-12   │         │
           │         │         │ RC-06   │ RT-15   │         │
           │         │         │         │ RS-05   │         │
           │         │         │         │ RS-06   │         │
           │         │         │         │ RC-03   │         │
           │         │         │         │ RC-05   │         │
           │         │         │         │ RS-08   │         │
           │         │         │         │ RP-07   │         │
           ├─────────┼─────────┼─────────┼─────────┼─────────┤
     1     │         │         │ RT-07   │         │ RT-05   │
  (Très    │         │         │         │         │ RS-01   │
  impr.)   │         │         │         │         │ RS-03   │
           │         │         │         │         │ RS-07   │
           │         │         │         │         │ RS-09   │
           └─────────┴─────────┴─────────┴─────────┴─────────┘

Légende : □ Faible (1-4) | ■ Moyen (5-9) | ■■ Élevé (10-15) | ■■■ Critique (16-25)
```

### 6.2 Top 10 des risques par score

| Rang | ID | Risque | Prob. | Impact | Score | Niveau |
|---|---|---|---|---|---|---|
| 1 | **RO-01** | Pénurie de compétences Kayobe/Kolla | 4 | 4 | **16** | Critique |
| 2 | **RC-01** | Retard de certification HDS | 3 | 5 | **15** | Élevé |
| 3 | **RO-06** | Échec de restauration PRA | 3 | 5 | **15** | Élevé |
| 4 | **RT-01** | Panne serveur contrôleur | 3 | 4 | **12** | Élevé |
| 5 | **RT-10** | Échec d'upgrade OpenStack | 3 | 4 | **12** | Élevé |
| 6 | **RT-16** | Goulot d'étranglement RabbitMQ | 4 | 3 | **12** | Élevé |
| 7 | **RO-02** | Erreur humaine en production | 3 | 4 | **12** | Élevé |
| 8 | **RC-04** | Absence d'AIPD | 3 | 4 | **12** | Élevé |
| 9 | **RS-02** | Expiration de certificat TLS | 3 | 4 | **12** | Élevé |
| 10 | **RP-02** | Retard de livraison projet | 4 | 3 | **12** | Élevé |

---

## 7. Plan de mitigation

Pour chaque risque de niveau **élevé** (score ≥ 10) ou **critique** (score ≥ 16), des actions de mitigation spécifiques sont définies avec un responsable et un calendrier.

### 7.1 Risques critiques (score ≥ 16)

#### RO-01 — Pénurie de compétences Kayobe/Kolla (Score : 16)

| Action | Responsable | Échéance |
|---|---|---|
| Recruter ou sous-traiter 2 experts Kolla-Ansible/Kayobe pour la phase de build | Direction Infrastructure | M-2 (avant démarrage) |
| Souscrire un contrat de support commercial StackHPC (mainteneur Kayobe) ou équivalent | Responsable Achats | M-1 |
| Organiser une formation Kolla-Ansible + Kayobe (5 jours) pour 4 membres de l'équipe cloud | Responsable Formation | M0–M+1 |
| Documenter exhaustivement les procédures dans des runbooks versionnés (Git) | Équipe Cloud | M0–M+3 (continu) |
| Mettre en place un programme de knowledge transfer avec les prestataires | Architecte SI | M+1–M+6 |
| Identifier un backup pour chaque rôle critique (bus factor ≥ 2) | Direction Infrastructure | M+1 |

### 7.2 Risques élevés (score 10–15)

#### RC-01 — Retard de certification HDS (Score : 15)

| Action | Responsable | Échéance |
|---|---|---|
| Engager l'organisme certificateur (COFRAC) dès le lancement du projet | RSSI | M0 |
| Réaliser un pré-audit (gap analysis) ISO 27001/HDS | RSSI + Consultant externe | M0–M+1 |
| Établir un plan de remédiation des non-conformités identifiées | RSSI | M+1–M+3 |
| Formaliser le SMSI (politiques, procédures, registres) en parallèle du build technique | RSSI + DPO | M0–M+6 |
| Planifier l'audit de certification pour M+9 au plus tard | RSSI | M+3 |
| Prévoir un plan B : déployer d'abord les workloads non-HDS en attendant la certification | Architecte SI | M+6 |

#### RO-06 — Échec de restauration PRA (Score : 15)

| Action | Responsable | Échéance |
|---|---|---|
| Documenter la procédure de bascule PRA (Pilot Light) pas à pas | Équipe Cloud | M+3 |
| Réaliser un test de bascule complet trimestriel (exercice PRA) | Équipe Cloud | M+4, puis trimestriel |
| Automatiser les étapes critiques (promotion RBD mirror, démarrage services, basculement DNS) | Équipe Cloud | M+4–M+6 |
| Monitorer la synchronisation RBD mirroring en continu (alerte si lag > 15 min) | Équipe Cloud | M+3 |
| Valider la restauration MariaDB depuis le backup async sur le site DR | Équipe Cloud | M+3, puis trimestriel |

#### RT-01 — Panne serveur contrôleur (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Maintenir un serveur spare pré-configuré (même modèle, firmware à jour) | Équipe Infrastructure | M+1 |
| Documenter la procédure de remplacement d'un contrôleur (rebuild Kayobe) | Équipe Cloud | M+2 |
| Tester la procédure de remplacement sur l'environnement staging | Équipe Cloud | M+3, puis semestriel |
| Configurer le monitoring hardware (IPMI sensors, SMART NVMe) avec alertes prédictives | Équipe Cloud | M+1 |
| Souscrire un contrat de support hardware avec remplacement J+1 (NBD) | Responsable Achats | M-1 |

#### RT-10 — Échec d'upgrade OpenStack (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Tester systématiquement les upgrades sur l'environnement staging | Équipe Cloud | Avant chaque upgrade |
| Documenter une procédure de rollback (snapshot Galera, tag Git, images Docker N-1) | Équipe Cloud | M+2 |
| Conserver les images Docker de la version N-1 dans le registry seed | Équipe Cloud | Permanent |
| Sauvegarder la DB MariaDB immédiatement avant chaque upgrade | Équipe Cloud | Avant chaque upgrade |
| Planifier les upgrades en dehors des heures de production avec une équipe de garde | Direction Infrastructure | Permanent |

#### RT-16 — Goulot d'étranglement RabbitMQ (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Dimensionner RabbitMQ avec 8 Go RAM / nœud et disques NVMe pour la persistance | Architecte SI | M0 (design) |
| Activer les quorum queues (remplacement des mirrored queues dépréciées) | Équipe Cloud | M0 (déploiement) |
| Monitorer les métriques clés : queue depth, message rate, fd usage, mem alarm | Équipe Cloud | M+1 |
| Configurer des alertes Prometheus sur les seuils critiques (queue > 10K, mem alarm) | Équipe Cloud | M+1 |
| Tester le comportement sous charge (benchmark oslo.messaging) en staging | Équipe Cloud | M+2 |

#### RO-02 — Erreur humaine en production (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Imposer le workflow Git-flow : merge request + review obligatoire avant déploiement prod | Équipe Cloud | M0 |
| Protéger la branche `main` (merge request approvée par 2 reviewers) | Équipe Cloud | M0 |
| Implémenter un guard dans les playbooks Kayobe (confirmation `--environment production`) | Équipe Cloud | M+1 |
| Restreindre l'accès SSH direct aux nœuds de production (bastion + audit) | RSSI | M0 |
| Interdire les modifications manuelles sur les nœuds (tout passe par Kayobe/IaC) | Direction Infrastructure | M0 (politique) |

#### RC-04 — Absence d'AIPD (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Réaliser l'AIPD avant la mise en production du cloud pour les workloads HDS | DPO | M+3–M+6 |
| Identifier les traitements de données de santé hébergés sur la plateforme | DPO + Métiers | M+2 |
| Documenter les mesures de mitigation (chiffrement, pseudonymisation, contrôle d'accès) | RSSI + Architecte SI | M+3 |
| Soumettre l'AIPD à la CNIL si le risque résiduel est élevé | DPO | M+6 |

#### RS-02 — Expiration de certificat TLS (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Automatiser la rotation des certificats via Vault PKI (TTL 90 jours, renewal à 60 jours) | Équipe Cloud | M+1 |
| Configurer les alertes Prometheus blackbox_exporter (certificat < 30 jours) | Équipe Cloud | M+1 |
| Tester la rotation automatique en staging | Équipe Cloud | M+2, puis mensuel |
| Documenter la procédure d'urgence (renouvellement manuel en cas d'échec automation) | Équipe Cloud | M+2 |
| Centraliser tous les certificats dans un inventaire (dashboard Grafana) | Équipe Cloud | M+2 |

#### RP-02 — Retard de livraison projet (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Établir un planning réaliste avec marges (buffer 20% par phase) | Chef de Projet | M0 |
| Commander le hardware dès la validation du budget (délai 8-16 semaines) | Responsable Achats | M0 |
| Identifier le chemin critique et les dépendances (hardware, compétences, HDS) | Chef de Projet | M0 |
| Mettre en place un suivi hebdomadaire avec comité de pilotage | Chef de Projet | M0 (permanent) |
| Préparer un plan de contingence (déploiement en VM staging pendant l'attente hardware) | Architecte SI | M+1 |

#### RP-05 — Turnover de l'équipe projet (Score : 12)

| Action | Responsable | Échéance |
|---|---|---|
| Assurer un bus factor ≥ 2 pour chaque compétence critique (cross-training) | Direction Infrastructure | M+1–M+6 |
| Documenter toutes les décisions d'architecture (ADR) et les procédures | Architecte SI + Équipe Cloud | M0 (continu) |
| Proposer des conditions de rétention (primes, formation, évolution) pour les profils clés | DRH | M0 |
| Contractualiser un support externe de backup activable sous 2 semaines | Responsable Achats | M+2 |

#### RT-03 — Partition réseau / split-brain (Score : 10)

| Action | Responsable | Échéance |
|---|---|---|
| Concevoir le réseau avec redondance complète (dual-homed, LACP, leaf-spine) | Architecte Réseau | M0 (design) |
| Placer les 3 contrôleurs sur des leaf switches différents (domaines de panne séparés) | Architecte Réseau | M0 (câblage) |
| Monitorer les métriques Galera wsrep (cluster size, state) et RabbitMQ partitions | Équipe Cloud | M+1 |
| Documenter la procédure de recovery split-brain Galera | Équipe Cloud | M+2 |

#### RC-02 — Notification de violation RGPD (Score : 10)

| Action | Responsable | Échéance |
|---|---|---|
| Rédiger et tester la procédure de notification CNIL (< 72h) | DPO + RSSI | M+3 |
| Former l'équipe d'astreinte à la classification des incidents (N1-N4) | RSSI | M+2 |
| Automatiser la détection d'exfiltration de données (règles SIEM/OpenSearch) | Équipe Cloud + RSSI | M+3 |
| Réaliser un exercice de simulation d'incident avec notification dans les délais | DPO + RSSI | M+6, puis annuel |

#### RS-10 — Exploitation des interfaces IPMI (Score : 10)

| Action | Responsable | Échéance |
|---|---|---|
| Isoler physiquement le VLAN IPMI (non routable, accès uniquement via bastion dédié) | Architecte Réseau | M0 (design) |
| Changer tous les mots de passe BMC par défaut (politique de mot de passe fort) | Équipe Infrastructure | M0 (déploiement) |
| Mettre à jour le firmware BMC sur tous les serveurs | Équipe Infrastructure | M0, puis semestriel |
| Désactiver les protocoles non chiffrés sur les BMC (HTTP, Telnet, SNMPv1/v2) | Équipe Infrastructure | M0 |

#### RT-08 — Panne alimentation / onduleur (Score : 10)

| Action | Responsable | Échéance |
|---|---|---|
| Double alimentation redondante (A+B) sur chaque rack | Exploitant DC | M0 (infrastructure DC) |
| UPS dimensionné pour 15 min d'autonomie (temps de basculement groupe électrogène) | Exploitant DC | M0 |
| Répartir les nœuds critiques (contrôleurs, OSD) sur des alimentations et des racks distincts | Architecte SI | M0 (câblage) |
| Tester les bascules d'alimentation semestriellement | Exploitant DC | M+3, puis semestriel |

---

## 8. Synthèse et indicateurs de suivi

### 8.1 Répartition des risques par catégorie et niveau

| Catégorie | Faible (1-4) | Moyen (5-9) | Élevé (10-15) | Critique (16-25) | Total |
|---|---|---|---|---|---|
| Techniques (RT) | 2 | 12 | 4 | 0 | 18 |
| Opérationnels (RO) | 0 | 5 | 3 | 1 | 9 |
| Sécurité (RS) | 4 | 3 | 2 | 0 | 9 |
| Conformité (RC) | 0 | 2 | 3 | 0 | 5 |
| Projet (RP) | 0 | 4 | 2 | 0 | 6 |
| **Total** | **6** | **26** | **14** | **1** | **47** |

### 8.2 Actions prioritaires (Quick wins)

1. **Engager immédiatement** l'organisme certificateur HDS et le pré-audit ISO 27001 (RC-01)
2. **Sécuriser les compétences** : recrutement/sous-traitance experts Kolla-Ansible (RO-01)
3. **Commander le hardware** dès validation budgétaire pour sécuriser le planning (RP-02)
4. **Réaliser l'AIPD** avec le DPO (RC-04)
5. **Isoler le VLAN IPMI** et durcir les BMC dès la mise en rack (RS-10)

### 8.3 Indicateurs de suivi (KRI — Key Risk Indicators)

| Indicateur | Seuil alerte | Seuil critique | Fréquence |
|---|---|---|---|
| Nombre de CVE non patchées > 72h | 1 | 3 | Quotidien |
| Certificats TLS expirant < 30 jours | 1 | 5 | Quotidien |
| RabbitMQ queue depth | > 5 000 | > 20 000 | Temps réel |
| Ceph HEALTH_WARN | > 0 | HEALTH_ERR | Temps réel |
| Galera cluster size | < 3 | < 2 | Temps réel |
| Lag RBD mirroring (PRA) | > 5 min | > 30 min | Temps réel |
| Bus factor compétences Kolla | < 2 | < 1 | Mensuel |
| Exercice PRA réussi | > 1/trimestre | 0 en 6 mois | Trimestriel |
| Non-conformités audit ouvertes | > 3 | > 10 | Mensuel |
| Incidents sécurité N3/N4 | 1 | ≥ 2 | Mensuel |

---

```yaml
status: succès
deliverable: "/home/simo/archiKit/_bmad-output/missions/mission-openstack-kolla-kayobe-2026-06-01/risques/analyse-risques.md"
summary: "Analyse exhaustive de 47 risques répartis en 5 catégories (techniques, opérationnels, sécurité, conformité, projet). 1 risque critique identifié (pénurie de compétences Kayobe/Kolla, score 16/25), 14 risques élevés (score 10-15). Plan de mitigation détaillé avec responsables et échéances pour les 14 risques élevés+critiques. Matrice heat map et 10 KRI de suivi définis."
alerts:
  - "CRITIQUE — RO-01 : La pénurie de compétences Kayobe/Kolla est le risque n°1 du projet (score 16/25). Action immédiate requise : recrutement d'experts et contrat de support StackHPC."
  - "ÉLEVÉ — RC-01 : La certification HDS prend 6-12 mois. Engager l'organisme certificateur immédiatement sous peine de bloquer la mise en production des workloads de santé."
  - "ÉLEVÉ — RO-06 : Le PRA Pilot Light doit être testé trimestriellement. Un PRA non testé est un faux sentiment de sécurité."
  - "ÉLEVÉ — RC-04 : L'AIPD est une obligation légale RGPD pour les traitements de données de santé. À réaliser avant mise en production."
  - "ÉLEVÉ — RT-16 : RabbitMQ est le goulot d'étranglement n°1 d'OpenStack. Dimensionner avec 8 Go RAM/nœud et activer les quorum queues dès le déploiement initial."
```
