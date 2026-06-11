---
title: "Analyse des risques consolidee"
mission: "mission-cassandra-redhat-2026-06-11"
agent: "samourai-risk-analyst"
created: 2026-06-11
updated: 2026-06-11
status: draft
sources:
  - "missions/mission-cassandra-redhat-2026-06-11/mission.md"
  - "missions/mission-cassandra-redhat-2026-06-11/analyses/contexte-metier.md"
  - "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-solution.md"
  - "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-securite.md"
  - "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-infrastructure.md"
  - "missions/mission-cassandra-redhat-2026-06-11/analyses/architecture-donnees.md"
---

# Analyse des risques consolidee — Apache Cassandra 5.0 sur RHEL 9

## 1. Contexte

Cette analyse consolide les risques identifies par l'ensemble des agents architectes pour la mission d'installation d'Apache Cassandra 5.0 sur un cluster de 5+ noeuds Red Hat Enterprise Linux 9 en infrastructure on-premise. Le perimetre couvre les risques techniques, organisationnels, reglementaires, financiers, securitaires et operationnels issus des six livrables analyses : cadrage mission, contexte metier, architecture solution, architecture securite, architecture infrastructure et architecture donnees.

Le contexte est un nouveau projet (pas de migration) avec des exigences de haute disponibilite obligatoire (C-004) et de triple conformite RGPD (C-005), PCI-DSS (C-006) et ISO 27001 (C-007). Les volumes de donnees sont confirmes entre 1 et 10 To (C-008). Les applications clientes seront nouvelles et accederont au cluster via CQL natif.

**Livrables analyses :** les six documents sources ont ete integralement parcourus. Ils identifient collectivement 7 risques solution (R-SOL-xxx), 7 risques securite (RS-xxx), 6 risques infrastructure (RI-xxx), 6 risques donnees (RD-xxx) et 5 risques metier (RM-xxx). La presente analyse consolide, deduplique, re-qualifie et complete ces risques dans un registre unique a numerotation sequentielle.

**Avertissement :** aucune probabilite, aucun impact, aucune acceptation de risque ne sont inventes. Chaque qualification est tracable a un fait, une contrainte, une hypothese ou une information manquante issus des livrables. Les risques sans preuve de couverture restent au statut `ouvert`.

---

## 2. Risques identifies

### 2.1 Risques critiques et eleves

---

#### R-001 — Classification des donnees non definie

| Champ | Valeur |
|-------|--------|
| **ID** | R-001 |
| **Categorie** | Reglementaire / Securite |
| **Description** | La classification des donnees stockees dans Cassandra (donnees personnelles RGPD, donnees de carte PCI-DSS, donnees confidentielles ISO 27001) n'est pas definie (Q-018). Sans cette classification, il est impossible de calibrer les controles de securite : le niveau de chiffrement requis, le masquage DDM a appliquer par colonne, les mecanismes de purge (TTL vs DELETE), le niveau de consistance differencie par keyspace et les politiques RBAC ne peuvent etre valides. Les architectes securite et donnees ont identifie cette lacune comme bloquante pour G2. L'hypothese de classification haute (H-SEC-001 — le cluster peut heberger des donnees personnelles et de paiement) est la seule base actuelle des controles proposes, mais elle n'est ni confirmee ni infirmee par un responsable metier ou un RSSI. |
| **Probabilite** | Quasi-certain — aucune action de classification n'a ete engagee a ce jour |
| **Impact** | Critique — non-conformite RGPD/PCI-DSS/ISO 27001 si les controles sont inadequats ; sur-engineering si les donnees ne sont pas sensibles |
| **Criticite** | **Critique** |
| **Composants concernes** | Tous les keyspaces applicatifs, mecanismes DDM, configuration TLS, RBAC, audit logging, strategie de purge |
| **Strategie de mitigation** | Realiser un atelier de classification des donnees avec le responsable metier, le RSSI et le DPO. Produire un registre de classification par keyspace/table avant toute decision G2. Appliquer la norme ISO 27001 A.5.12 (classification de l'information) et A.5.13 (marquage). |
| **Risque residuel** | Si la classification revele des donnees sensibles : les controles proposes sont valides mais doivent etre confirmes. Si aucune donnee sensible : les controles peuvent etre allegres, avec une economie operationnelle. |
| **Responsable suggere** | RSSI + Responsable metier + DPO |
| **Echeance** | Avant G2 (decision) |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Document de classification des donnees par keyspace/table, valide par le RSSI et le DPO |
| **Lien ADR** | Pre-requis transversal a tous les ADR securite et donnees |
| **Origine** | RS-001 (securite), RD-002 (donnees), Q-018 (mission) |

---

#### R-002 — RSSI non identifie

| Champ | Valeur |
|-------|--------|
| **ID** | R-002 |
| **Categorie** | Organisationnel / Reglementaire |
| **Description** | Aucun Responsable de la Securite des Systemes d'Information (RSSI) n'est identifie pour cette mission. Le RSSI est le decideur pour la validation des politiques de securite, la classification des donnees, les exigences de conformite RGPD/PCI-DSS/ISO 27001 et l'acceptation des risques de securite. Sans RSSI, aucune decision de securite ne peut etre formellement validee, aucune acceptation de risque n'est possible et les controles de securite proposes (chiffrement, authentification, RBAC, durcissement) ne peuvent recevoir l'approbation necessaire. PCI-DSS Req. 12 exige explicitement un programme de securite avec un responsable designe. ISO 27001 exige un responsable du SMSI (Systeme de Management de la Securite de l'Information). |
| **Probabilite** | Quasi-certain — aucun RSSI n'a ete communique malgre les demandes (Q-010, Q-012) |
| **Impact** | Majeur — les politiques de securite, la classification des donnees et les acceptations de risque sont bloquees |
| **Criticite** | **Elevee** |
| **Composants concernes** | Gouvernance securite, conformite RGPD/PCI-DSS/ISO 27001, toutes les decisions de securite |
| **Strategie de mitigation** | Le demandeur doit identifier le RSSI (ou le responsable securite delegue) et organiser un point de validation des exigences de securite avant G2. Si aucun RSSI n'existe dans l'organisation, un consultant securite externe peut assumer ce role pour la mission. |
| **Risque residuel** | Faible si un RSSI est identifie et valide les exigences. |
| **Responsable suggere** | Demandeur / Sponsor |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Nomination du RSSI avec perimetre de responsabilite sur cette mission |
| **Lien ADR** | Pre-requis a tous les ADR securite |
| **Origine** | RS-007 (securite), contexte-metier (parties prenantes) |

---

#### R-003 — SLO de performance non definis

| Champ | Valeur |
|-------|--------|
| **ID** | R-003 |
| **Categorie** | Technique / Operationnel |
| **Description** | Les objectifs de niveau de service (SLO) pour la latence (P50, P95, P99), le debit (operations/seconde) et la disponibilite ne sont pas definis (Q-006 partiellement repondu : volumes confirmes 1-10 To, mais SLO latence/debit NON confirmes). Sans SLO, le dimensionnement materiel (choix du profil CPU/RAM, NVMe vs SAS, nombre de noeuds), la strategie de compaction (UCS vs STCS vs LCS) et les choix de consistance (QUORUM vs LOCAL_ONE) ne peuvent etre valides. Un cluster sous-dimensionne entrainera des latences inacceptables et des compactions en retard ; un cluster surdimensionne represente un investissement inutile. Pour un volume de 10 To avec RF=3, la difference entre 5 et 8 noeuds represente un ecart de 3 serveurs physiques complets. |
| **Probabilite** | Probable — les SLO ne sont pas definis et aucune action n'est en cours pour les definir |
| **Impact** | Majeur — dimensionnement non validable, risque de sous/sur-dimensionnement du cluster |
| **Criticite** | **Elevee** |
| **Composants concernes** | Dimensionnement materiel, CPU/RAM, stockage NVMe, nombre de noeuds, strategie de compaction |
| **Strategie de mitigation** | Definir les SLO minimaux avec les equipes applicatives et le sponsor : latence P99 cible (ex: <10 ms en lecture, <5 ms en ecriture), debit cible (ex: >10 000 ops/s), disponibilite cible (ex: 99.9%). Planifier un test de charge avec `cassandra-stress` avant la mise en production pour valider le dimensionnement retenu. |
| **Risque residuel** | Si les SLO sont definis tardivement (apres achat du materiel), le redimensionnement en on-premise est couteux et long (lead time serveurs 4-8 semaines). |
| **Responsable suggere** | Architecte + Equipes applicatives + Sponsor |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Document de SLO valide par les equipes applicatives et le sponsor |
| **Lien ADR** | Impacte ADR dimensionnement materiel (architecture-infrastructure) |
| **Origine** | RI-001 (infra), R-SOL-004 (solution), RM-002 (metier), Q-INF-001 |

---

#### R-004 — Budget non confirme

| Champ | Valeur |
|-------|--------|
| **ID** | R-004 |
| **Categorie** | Financier |
| **Description** | Le budget d'investissement (serveurs, stockage, reseau) et le budget de fonctionnement (licences RHEL, support, formation, exploitation) ne sont pas communiques (Q-013). Le profil materiel recommande (32 coeurs, 64 Go RAM, 2x NVMe 3.84 To par noeud) pour 5 noeuds represente un investissement significatif en on-premise. Sans budget confirme, les choix materiels (profil equilibre vs I/O intensif), le nombre de noeuds (5 vs 8 pour 10 To) et la possibilite de former les equipes ne peuvent etre valides. Le risque est de produire une architecture techniquement pertinente mais financierement irrealiste, ou a l'inverse de sous-dimensionner par contrainte budgetaire non dite. |
| **Probabilite** | Probable — aucun budget n'a ete communique et aucun sponsor n'est identifie |
| **Impact** | Majeur — les choix materiels et le dimensionnement ne peuvent etre finalises |
| **Criticite** | **Elevee** |
| **Composants concernes** | Serveurs physiques, stockage NVMe/SAS, reseau 10 Gbps, licences RHEL, formation, exploitation |
| **Strategie de mitigation** | Produire une estimation TCO (Total Cost of Ownership) sur 3 ans pour le profil recommande et la soumettre au sponsor. Proposer un profil alternatif (SSD SAS, 5 noeuds minimum) si le budget est contraint. |
| **Risque residuel** | Si budget insuffisant : le profil SAS (option B infra) reste viable mais avec des performances reduites. |
| **Responsable suggere** | Sponsor / Finance |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Validation du budget par le sponsor avec le perimetre materiel couvert |
| **Lien ADR** | Impacte ADR dimensionnement (infra), ADR strategie replication (cout RF=3) |
| **Origine** | RI-002 (infra), R-SOL-005 (solution), Q-013 (mission) |

---

#### R-005 — Competences Cassandra insuffisantes

| Champ | Valeur |
|-------|--------|
| **ID** | R-005 |
| **Categorie** | Organisationnel / Operationnel |
| **Description** | Le niveau de competence des equipes d'exploitation sur Apache Cassandra, RHEL 9 et les bases de donnees distribuees NoSQL n'est pas confirme (H-008, Q-010). Cassandra est une technologie specialisee qui exige des competences specifiques : repair, compaction, monitoring JMX, gestion de topologie, rolling upgrade, troubleshooting de latence. Les choix architecturaux recommandes (topologie multi-rack, UCS, RBAC + CIDRAuthorizer + DDM, TLS inter-noeuds) ajoutent de la complexite operationnelle. Sans equipe competente, le risque est : incidents non resolus, compactions en retard, repairs non executes (=> resurrection de donnees, R-009), degradation progressive des performances, et non-conformite RGPD/PCI-DSS. La communaute Cassandra rapporte que les incidents de production les plus graves sont souvent lies a des erreurs operationnelles (mauvaise configuration de repair, compaction non monitoree, streaming non surveille). |
| **Probabilite** | Probable — nouveau projet impliquant une technologie specialisee, equipes non identifiees |
| **Impact** | Majeur — exploitation degradee, incidents non resolus, non-conformite |
| **Criticite** | **Elevee** |
| **Composants concernes** | Exploitation du cluster, monitoring, repair, compaction, rolling upgrade, sauvegarde/restauration |
| **Strategie de mitigation** | Identifier les equipes d'exploitation (Q-010). Evaluer leur niveau de competence Cassandra. Planifier une formation Cassandra Administration (3-5 jours) avant la mise en production. Produire des runbooks detailles dans le LLD. Envisager un accompagnement par un expert Cassandra pendant les 3 premiers mois d'exploitation. |
| **Risque residuel** | Si formation completee et runbooks en place : risque residuel faible. Si pas de formation : risque residuel eleve. |
| **Responsable suggere** | Equipe exploitation / RH / Sponsor |
| **Echeance** | Avant mise en production |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Identification des equipes (Q-010), plan de formation valide, attestations de formation |
| **Lien ADR** | Impacte tous les ADR operationnels |
| **Origine** | R-SOL-002 (solution), RI-003 (infra), RM-003 (metier), H-008 |

---

#### R-006 — Topologie de racks non definie avant deploiement

| Champ | Valeur |
|-------|--------|
| **ID** | R-006 |
| **Categorie** | Technique |
| **Description** | La topologie de racks (nombre de racks, repartition des noeuds, domaines de panne physiques) n'est pas definie (Q-015). La documentation officielle Cassandra 5.0 indique explicitement que la configuration des racks est **irrevocable** : « Correctly configuring or changing racks after a cluster has been provisioned is an unsupported process. Migrating from a single rack to multiple racks is also unsupported and can result in data loss » (F-006, FD-003). La topologie multi-rack (CH-001 option B recommandee) n'apporte de valeur que si l'infrastructure physique dispose effectivement de 3 domaines de panne distincts (baies, alimentations, switches). Si les noeuds sont dans une seule baie physique, la declaration multi-rack est un leurre sans benefice reel. L'erreur de configuration rack au deploiement est irreversible et peut compromettre la resilience et la conformite PCI-DSS (isolation des repliques). |
| **Probabilite** | Probable — aucune information sur l'infrastructure physique n'a ete communiquee |
| **Impact** | Critique — erreur irreversible, perte de donnees possible, HA compromise |
| **Criticite** | **Elevee** |
| **Composants concernes** | cassandra-rackdc.properties, GossipingPropertyFileSnitch, NetworkTopologyStrategy, distribution des repliques |
| **Strategie de mitigation** | Realiser un audit de l'infrastructure physique on-premise avec l'equipe infrastructure : identifier les baies, alimentations, switches, et definir 3 domaines de panne distincts. Documenter la correspondance rack logique ↔ domaine de panne physique. Valider cette correspondance avant le premier demarrage du cluster. |
| **Risque residuel** | Faible si l'audit physique confirme 3 domaines de panne. Si <3 domaines : l'option single-rack (CH-001 option A) doit etre retenue, avec une perte de resilience acceptee. |
| **Responsable suggere** | Equipe infrastructure |
| **Echeance** | Avant deploiement (premiere installation) |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Plan d'implantation physique des serveurs avec identification des domaines de panne |
| **Lien ADR** | Bloquant pour ADR CH-001 (topologie cluster) |
| **Origine** | R-SOL-001 (solution), RD-003 (donnees), Q-015, F-006 |

---

#### R-007 — Droit a l'effacement RGPD non natif dans Cassandra

| Champ | Valeur |
|-------|--------|
| **ID** | R-007 |
| **Categorie** | Reglementaire |
| **Description** | L'article 17 du RGPD impose le droit a l'effacement (droit a l'oubli) : la suppression des donnees personnelles sur demande individuelle. Cassandra ne supporte pas nativement la purge physique immediate des donnees. La suppression via CQL DELETE genere des tombstones qui restent sur disque pendant `gc_grace_seconds` (10 jours par defaut) avant d'etre purgees par la compaction. Pendant cette periode, les donnees « supprimees » sont encore physiquement presentes sur les SSTables. De plus, si un noeud est indisponible pendant plus de `gc_grace_seconds`, les donnees supprimees peuvent « ressusciter » lors du repair (phenomene de zombie data). Cassandra 5.0 n'offre pas de commande de purge physique immediate — la seule methode est DELETE + compaction forcee (`nodetool compact`) + verification. Cette limitation architecturale est inherente au modele de stockage LSM-tree de Cassandra et ne peut etre contournee sans un processus operationnel specifique. |
| **Probabilite** | Probable — le RGPD est obligatoire (C-005) et le droit a l'effacement est un droit fondamental |
| **Impact** | Majeur — non-conformite RGPD Art. 17, sanctions potentielles (jusqu'a 4% du CA mondial) |
| **Criticite** | **Elevee** |
| **Composants concernes** | CQL DELETE, tombstones, gc_grace_seconds, compaction, repair |
| **Strategie de mitigation** | Definir une procedure de purge RGPD : (1) DELETE CQL des donnees de la personne concernee, (2) `nodetool flush` sur les noeuds concernes, (3) `nodetool compact` sur les tables impactees, (4) verification que les donnees ne sont plus lisibles. Documenter les delais de purge physique et les soumettre au DPO pour validation. Evaluer si le delai de 10 jours (`gc_grace_seconds`) est acceptable pour le DPO. Si non, envisager de reduire `gc_grace_seconds` avec un cycle de repair plus frequent (quotidien). |
| **Risque residuel** | Moyen — la procedure est operationnelle mais ne garantit pas une purge instantanee. Le DPO doit accepter le delai inherent a Cassandra. |
| **Responsable suggere** | Architecte donnees + DPO |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Procedure de purge RGPD validee par le DPO, avec delais de purge physique documentes |
| **Lien ADR** | Voir architecture-donnees.md — choix 7 (purge/TTL) |
| **Origine** | RS-004 (securite), PO-SEC-001, architecture-donnees choix 7 |

---

#### R-008 — Test de restauration non planifie

| Champ | Valeur |
|-------|--------|
| **ID** | R-008 |
| **Categorie** | Operationnel |
| **Description** | Aucun test de restauration n'est planifie avant la mise en production. La strategie de sauvegarde recommandee (Medusa) n'a pas ete validee par un test de restauration complet (`medusa restore-cluster`). Sans test de restauration, le RTO (Recovery Time Objective) et le RPO (Recovery Point Objective) sont inconnus, la procedure de restauration n'est pas validee, et les runbooks de restauration ne sont pas testes. PCI-DSS Req. 10.7 et ISO 27001 A.8.13 exigent des tests de restauration reguliers. Un incident de perte de donnees sans procedure de restauration testee peut entraîner une perte de donnees irrecuperable. Les retours d'experience de la communaute Cassandra montrent que les restaurations echouent frequemment en raison de : fichiers SSTable corrompus non detectes, incompatibilite de schema entre le snapshot et le cluster courant, ou depassement du delai de streaming sur de grands volumes. |
| **Probabilite** | Probable — aucun test n'est planifie et les RTO/RPO ne sont pas definis |
| **Impact** | Majeur — perte de donnees potentielle en cas d'incident, non-conformite PCI-DSS/ISO 27001 |
| **Criticite** | **Elevee** |
| **Composants concernes** | Medusa, nodetool snapshot, sstableloader, stockage de sauvegarde, reseau |
| **Strategie de mitigation** | Planifier un test de restauration complet en environnement de recette avant la mise en production : (1) sauvegarde complete avec Medusa, (2) restauration sur un cluster de test, (3) verification de l'integrite des donnees, (4) mesure du RTO reel. Documenter la procedure de restauration dans les runbooks LLD. Planifier des tests de restauration periodiques (trimestriels minimum). |
| **Risque residuel** | Faible si le test est realise et documente avant la mise en production. |
| **Responsable suggere** | Equipe exploitation + Architecte |
| **Echeance** | Avant mise en production |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Rapport de test de restauration avec RTO mesure, integrite des donnees verifiee |
| **Lien ADR** | Voir architecture-infrastructure.md — choix sauvegarde |
| **Origine** | RI-005 (infra) |

---

#### R-009 — Resurrection de donnees supprimees (zombie data)

| Champ | Valeur |
|-------|--------|
| **ID** | R-009 |
| **Categorie** | Technique / Reglementaire |
| **Description** | Si un noeud est indisponible pendant une duree superieure a `gc_grace_seconds` (10 jours par defaut) et qu'un repair est execute apres le retour du noeud, les donnees supprimees dont les tombstones ont ete purgees sur les autres repliques peuvent « ressusciter » sur le noeud retardataire. Ce phenomene de zombie data est une propriete connue du modele de donnees Cassandra base sur les tombstones. Dans un contexte RGPD (droit a l'effacement) et PCI-DSS (donnees de paiement a retention limitee), la resurrection de donnees constitue une non-conformite reglementaire grave : des donnees personnelles ou de paiement officiellement supprimees reapparaissent dans le cluster. La probabilite depend de la frequence des pannes de noeuds et de la discipline de repair. Pour un cluster de 5 noeuds avec HA, une panne de noeud >10 jours est possible (panne materielle, attente de piece de rechange en on-premise). |
| **Probabilite** | Possible — depend de la duree des pannes et de la discipline de repair |
| **Impact** | Majeur — non-conformite RGPD/PCI-DSS, donnees supprimees reapparaissent |
| **Criticite** | **Elevee** |
| **Composants concernes** | gc_grace_seconds, nodetool repair, tombstones, compaction, repliques |
| **Strategie de mitigation** | (1) Planifier un repair hebdomadaire obligatoire (cycle < gc_grace_seconds). (2) Monitorer le dernier repair par noeud via les metriques JMX `LastRepair`. (3) Alerter si un noeud est indisponible > 7 jours (seuil d'alerte < gc_grace). (4) Si un noeud est down > gc_grace, ne pas le reintroduire par repair mais par remplacement complet (wipe + streaming). (5) Documenter cette procedure dans les runbooks. |
| **Risque residuel** | Faible si le repair hebdomadaire est rigoureusement execute et monitore. |
| **Responsable suggere** | Equipe exploitation |
| **Echeance** | Avant mise en production |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Procedure de repair hebdomadaire documentee, alertes configurees, runbook de remplacement de noeud |
| **Lien ADR** | Voir architecture-donnees.md — gc_grace_seconds |
| **Origine** | RD-001 (donnees) |

---

#### R-010 — Patterns d'acces applicatifs non definis

| Champ | Valeur |
|-------|--------|
| **ID** | R-010 |
| **Categorie** | Technique |
| **Description** | Les patterns d'acces des applications clientes (requetes principales, ratio lecture/ecriture, taille des partitions, cardinalite des cles) ne sont pas definis (Q-019). Cassandra utilise une modelisation query-driven : le modele de donnees physique (tables, cles de partition, clustering keys) est derive des requetes applicatives. Sans patterns d'acces, le modele de donnees physique ne peut etre produit, les index SAI ne peuvent etre dimensionnes, et le choix de strategie de compaction (UCS, STCS, LCS, TWCS) ne peut etre affine. Un modele de donnees inadapte entrainera des hotspots (partitions trop larges), des lectures lentes (scatter-gather) et des problemes de compaction. Ce risque est amplifie par le fait que les applications sont nouvelles et seront developpees apres l'architecture du cluster. |
| **Probabilite** | Quasi-certain — les applications sont a developper et les patterns ne sont pas definis |
| **Impact** | Majeur — modele de donnees potentiellement inadapte, performances degradees |
| **Criticite** | **Elevee** |
| **Composants concernes** | Modele de donnees physique, tables CQL, cles de partition, SAI, strategie de compaction |
| **Strategie de mitigation** | Definir les patterns d'acces applicatifs avec les equipes de developpement avant le LLD. Documenter les requetes principales, le ratio lecture/ecriture attendu, la taille cible des partitions (recommandation : <100 Mo) et la cardinalite des cles de partition. Realiser une revue de modele de donnees Cassandra avec un expert avant la mise en production. |
| **Risque residuel** | Moyen — meme avec des patterns definis, l'evolution des applications peut modifier les patterns. La remodellisation est possible mais couteuse (nouvelles tables, migration de donnees). |
| **Responsable suggere** | Equipes applicatives + Architecte donnees |
| **Echeance** | Avant LLD |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Document de patterns d'acces valide par les equipes applicatives |
| **Lien ADR** | Voir architecture-donnees.md — choix indexation et compaction |
| **Origine** | RD-006 (donnees), RM-005 (metier), Q-019 |

---

#### R-011 — Absence de MFA natif (PCI-DSS)

| Champ | Valeur |
|-------|--------|
| **ID** | R-011 |
| **Categorie** | Securite / Reglementaire |
| **Description** | PCI-DSS v4.0 Req. 8.3.1 exige l'authentification multi-facteurs (MFA) pour tous les acces administratifs aux composants du systeme. Cassandra ne fournit pas de MFA natif : le PasswordAuthenticator (option recommandee pour le deploiement initial) utilise uniquement un facteur (mot de passe). Le MutualTlsAuthenticator (option C mTLS) pourrait satisfaire le MFA (certificat = facteur de possession) mais son deploiement est reporte a moyen terme (H+6 mois) en raison de la complexite PKI. Pendant la phase initiale, les controles compensatoires (segmentation reseau, audit logging, supervision des echecs d'authentification) sont les seuls mecanismes disponibles. Un auditeur PCI peut considerer ces controles comme insuffisants. |
| **Probabilite** | Probable — le deploiement initial utilise PasswordAuthenticator sans MFA |
| **Impact** | Modere — non-conformite PCI-DSS partielle, controles compensatoires a documenter |
| **Criticite** | **Elevee** |
| **Composants concernes** | PasswordAuthenticator, MutualTlsAuthenticator, authentification CQL |
| **Strategie de mitigation** | (1) Documenter les controles compensatoires PCI-DSS (segmentation, audit, monitoring). (2) Planifier la migration vers mTLS (CS-1 option C) dans un delai de 6 mois. (3) Presenter les controles compensatoires a l'auditeur PCI pour obtenir une acceptation formelle. (4) Restreindre les acces administratifs CQL depuis un VLAN de management dedie (CIDRAuthorizer). |
| **Risque residuel** | Moyen — les controles compensatoires attenuent le risque mais ne le suppriment pas. L'auditeur PCI peut les refuser. |
| **Responsable suggere** | Architecte securite + RSSI |
| **Echeance** | H+6 mois (migration mTLS) |
| **Statut de couverture** | **en cours** — controles compensatoires proposes mais migration mTLS non deployee |
| **Preuve attendue** | Documentation des controles compensatoires PCI-DSS, plan de migration mTLS avec echeance |
| **Lien ADR** | Voir architecture-securite.md — choix CS-1 (authentification) |
| **Origine** | RS-002 (securite) |

---

#### R-012 — Conformite PCI-DSS/ISO 27001 non validable sans politique detaillee

| Champ | Valeur |
|-------|--------|
| **ID** | R-012 |
| **Categorie** | Reglementaire |
| **Description** | Les referentiels PCI-DSS et ISO 27001 sont confirmes comme obligatoires (C-006, C-007), mais les details de la politique de securite de l'organisation ne sont pas communiques. Les recommandations de chiffrement TLS, RBAC, segmentation reseau, durcissement CIS et audit logging sont incluses dans l'architecture, mais leur adequation aux politiques internes ne peut etre validee sans un document de reference. L'auditeur PCI-DSS evaluera la conformite par rapport aux politiques internes de l'organisation, pas uniquement par rapport aux recommandations techniques. ISO 27001 Req. 5.2 exige une politique de securite de l'information documentee. |
| **Probabilite** | Probable — politique detaillee non communiquee |
| **Impact** | Majeur — conformite non demontrable en audit |
| **Criticite** | **Elevee** |
| **Composants concernes** | Tous les controles de securite proposes |
| **Strategie de mitigation** | Obtenir la politique de securite de l'organisation (PSSI) et mapper les controles proposes aux exigences internes. Identifier les ecarts et les corriger avant la mise en production. |
| **Risque residuel** | Faible si la politique est obtenue et les controles ajustes. |
| **Responsable suggere** | RSSI + Demandeur |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | PSSI de l'organisation + matrice de correspondance controles proposes ↔ exigences internes |
| **Lien ADR** | Transversal a tous les ADR securite |
| **Origine** | RI-006 (infra) |

---

### 2.2 Risques moderes

---

#### R-013 — Maturite limitee de Unified Compaction Strategy (UCS)

| Champ | Valeur |
|-------|--------|
| **ID** | R-013 |
| **Categorie** | Technique |
| **Description** | UCS est la nouvelle strategie de compaction introduite dans Cassandra 5.0 (CEP-26). Bien qu'elle soit le nouveau defaut de la version 5.0, son historique de production est encore limite (juin 2026). Les edge cases et les problemes de performance sous charge specifique peuvent ne pas etre documentes. Pour des equipes en montee de competence (H-008), le manque de retours d'experience et de documentation communautaire rend le troubleshooting plus difficile. |
| **Probabilite** | Possible — nouveau composant avec historique de production limite |
| **Impact** | Modere — performance de compaction degradee, necessitant un fallback vers STCS |
| **Criticite** | **Moyenne** |
| **Composants concernes** | Strategie de compaction UCS, SSTables, performance lecture/ecriture |
| **Strategie de mitigation** | Realiser des tests de charge avec `cassandra-stress` en utilisant UCS avant la mise en production. Documenter un runbook de migration UCS → STCS via `ALTER TABLE`. Monitorer les metriques de compaction (PendingCompactions, CompactionBytesWritten). |
| **Risque residuel** | Faible si les tests de charge sont concluants et le runbook de fallback est en place. |
| **Responsable suggere** | Architecte solution |
| **Echeance** | Phase de test pre-production |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Rapport de test de charge UCS + runbook de fallback STCS |
| **Lien ADR** | Voir ADR CH-004 (strategie compaction) |
| **Origine** | R-SOL-003 (solution), RD-004 (donnees) |

---

#### R-014 — Profil SELinux custom pour Cassandra non disponible

| Champ | Valeur |
|-------|--------|
| **ID** | R-014 |
| **Categorie** | Securite / Operationnel |
| **Description** | Le durcissement CIS Benchmark niveau 2 recommande SELinux en mode Enforcing. Cependant, aucun profil SELinux specifique a Cassandra n'existe dans les policies RHEL 9 standard. Un profil custom doit etre developpe et teste (contexts pour `/var/lib/cassandra`, ports 9042, 7000, 7001, 7199). Pendant le developpement du profil, SELinux sera en mode Permissive (phase 1-2 du durcissement incremental). Le risque est un blocage de Cassandra si le profil custom est incorrect lors du passage en Enforcing, ou l'inverse, un manque de confinement si SELinux reste en Permissive indefiniment. |
| **Probabilite** | Possible — le profil custom necessite du developpement et des tests |
| **Impact** | Modere — blocage temporaire de Cassandra ou confinement insuffisant |
| **Criticite** | **Moyenne** |
| **Composants concernes** | SELinux, processus Cassandra, fichiers de donnees, ports reseau |
| **Strategie de mitigation** | Suivre l'approche incrementale recommandee : (1) SELinux Permissive + analyse des logs, (2) developpement du profil custom, (3) test en environnement de recette, (4) passage en Enforcing. |
| **Risque residuel** | Faible si l'approche incrementale est suivie rigoureusement. |
| **Responsable suggere** | Equipe infrastructure |
| **Echeance** | J+60 apres le deploiement initial |
| **Statut de couverture** | **en cours** — approche incrementale documentee |
| **Preuve attendue** | Profil SELinux custom teste en recette + validation passage Enforcing |
| **Lien ADR** | Voir architecture-securite.md — choix CS-5 (durcissement RHEL 9) |
| **Origine** | RS-003 (securite) |

---

#### R-015 — Logs d'audit non repliques entre noeuds

| Champ | Valeur |
|-------|--------|
| **ID** | R-015 |
| **Categorie** | Securite / Operationnel |
| **Description** | Les logs d'audit Cassandra sont stockes uniquement sur le noeud coordinateur de chaque requete (F-SEC-010). Si un noeud est compromis ou defaillant avant l'archivage des logs, les logs d'audit de ce noeud sont perdus. PCI-DSS Req. 10.5 exige la protection des logs contre la modification et la suppression. |
| **Probabilite** | Possible — depend de la frequence d'archivage et de la fiabilite des noeuds |
| **Impact** | Modere — perte de tracabilite, non-conformite PCI-DSS partielle |
| **Criticite** | **Moyenne** |
| **Composants concernes** | Audit logging Cassandra, archive_command, stockage SIEM |
| **Strategie de mitigation** | Configurer `archive_command` avec un archivage centralise en quasi-temps reel (rsync/scp vers un serveur centralise toutes les 5-15 minutes). Integrer les logs dans un SIEM pour la retention longue duree. |
| **Risque residuel** | Faible si l'archivage est automatise et monitore. |
| **Responsable suggere** | Equipe exploitation |
| **Echeance** | J+30 |
| **Statut de couverture** | **en cours** — configuration recommandee mais non deployee |
| **Preuve attendue** | Configuration archive_command operationnelle + verification de la collecte SIEM |
| **Lien ADR** | Voir architecture-securite.md — section audit |
| **Origine** | RS-005 (securite) |

---

#### R-016 — Infrastructure reseau non confirmee

| Champ | Valeur |
|-------|--------|
| **ID** | R-016 |
| **Categorie** | Technique |
| **Description** | L'infrastructure reseau on-premise existante (bande passante, switches, VLAN, firewall) n'est pas confirmee (Q-015, Q-INF-004). L'architecture recommande un reseau 10 Gbps avec separation VLAN. Si le reseau existant ne supporte que 1 Gbps, le streaming de 6 To par noeud prendrait ~17 heures (vs ~100 minutes en 10 Gbps), rendant les operations de maintenance (ajout de noeud, repair, remplacement) operationnellement problematiques. |
| **Probabilite** | Possible — information non communiquee |
| **Impact** | Modere — operations de maintenance allongees, performance potentiellement degradee |
| **Criticite** | **Moyenne** |
| **Composants concernes** | Reseau inter-noeuds, VLAN, streaming, gossip |
| **Strategie de mitigation** | Realiser un audit reseau. Si 1 Gbps seulement : acceptable pour 1-3 To mais deconseille au-dela. Planifier une migration vers 10 Gbps si les volumes depassent 3 To. |
| **Risque residuel** | Faible si le reseau est confirme >= 10 Gbps. Moyen si 1 Gbps avec volumes > 3 To. |
| **Responsable suggere** | Equipe reseau / infrastructure |
| **Echeance** | Avant deploiement |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Rapport d'audit reseau avec bande passante, topologie VLAN et firewall |
| **Lien ADR** | Voir architecture-infrastructure.md — choix reseau |
| **Origine** | RI-004 (infra), Q-015 |

---

#### R-017 — Tombstone storm sur suppressions massives (droit a l'oubli)

| Champ | Valeur |
|-------|--------|
| **ID** | R-017 |
| **Categorie** | Technique / Reglementaire |
| **Description** | Les suppressions massives (CQL DELETE) generent de nombreuses tombstones qui impactent les performances de lecture. Si le droit a l'oubli RGPD entraine des suppressions frequentes et massives, le cluster peut subir un « tombstone storm » : les lectures deviennent tres lentes car elles doivent filtrer des milliers de tombstones par partition. Cassandra emet un avertissement si plus de 1 000 tombstones sont rencontrees dans une seule lecture (`tombstone_warn_threshold`). |
| **Probabilite** | Possible — depend du volume de demandes de droit a l'oubli |
| **Impact** | Modere — degradation des performances de lecture |
| **Criticite** | **Moyenne** |
| **Composants concernes** | CQL DELETE, tombstones, compaction, performance de lecture |
| **Strategie de mitigation** | Modelisation par partition pour isoler les donnees d'un individu dans une partition dediee (suppression = drop de partition, pas de tombstones individuelles). Monitoring tombstone_warn_threshold. Compaction forcee apres suppressions massives. |
| **Risque residuel** | Faible si la modelisation par partition est adoptee. |
| **Responsable suggere** | Architecte donnees |
| **Echeance** | Avant LLD |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Modele de donnees avec strategie de partition pour le droit a l'oubli |
| **Lien ADR** | Voir architecture-donnees.md — choix purge/TTL |
| **Origine** | RD-005 (donnees) |

---

#### R-018 — Sponsor et objectifs metier non identifies

| Champ | Valeur |
|-------|--------|
| **ID** | R-018 |
| **Categorie** | Organisationnel |
| **Description** | Aucun sponsor n'est identifie pour cette mission. Les objectifs metier, la valeur attendue et les criteres de succes business ne sont pas definis (Q-011). Les decisions d'architecture ne sont pas reliees a une valeur metier mesurable. Sans sponsor, les arbitrages budgetaires (R-004) et les acceptations de risque ne peuvent etre rendus. |
| **Probabilite** | Quasi-certain — aucun sponsor identifie |
| **Impact** | Modere — decisions non reliees a une valeur business, arbitrages impossibles |
| **Criticite** | **Moyenne** |
| **Composants concernes** | Gouvernance du projet, budget, priorisation |
| **Strategie de mitigation** | Identifier le sponsor du projet. Definir les objectifs metier et la valeur attendue. |
| **Risque residuel** | Faible si un sponsor est identifie. |
| **Responsable suggere** | Demandeur |
| **Echeance** | Avant G2 |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Nomination du sponsor avec perimetre de responsabilite |
| **Lien ADR** | Pre-requis transversal |
| **Origine** | RM-001 (metier), Q-011 |

---

### 2.3 Risques faibles

---

#### R-019 — Desequilibre rack 2-2-1 avec 5 noeuds

| Champ | Valeur |
|-------|--------|
| **ID** | R-019 |
| **Categorie** | Technique |
| **Description** | Avec 3 racks et 5 noeuds (topologie CH-001 option B recommandee), la repartition est 2-2-1. Le rack avec 1 seul noeud concentre la meme quantite de donnees de rack que les autres mais sur un seul serveur, creant un hotspot potentiel. Ce desequilibre se resout naturellement avec l'ajout d'un 6e noeud (2-2-2). |
| **Probabilite** | Possible — si le cluster reste a 5 noeuds |
| **Impact** | Mineur — hotspot sur un noeud, performance legerement degradee sur ce rack |
| **Criticite** | **Faible** |
| **Composants concernes** | Distribution des donnees, equilibre de charge par rack |
| **Strategie de mitigation** | Planifier l'ajout d'un 6e noeud pour atteindre l'equilibre 2-2-2. Monitorer la charge par noeud (`nodetool status`). |
| **Risque residuel** | Negligeable apres ajout du 6e noeud. |
| **Responsable suggere** | Architecte solution |
| **Echeance** | Post mise en production |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Plan d'extension a 6 noeuds documente |
| **Lien ADR** | Voir ADR CH-001 (topologie) |
| **Origine** | R-SOL-007 (solution) |

---

#### R-020 — Depot YUM Apache necessite un miroir interne (PCI-DSS)

| Champ | Valeur |
|-------|--------|
| **ID** | R-020 |
| **Categorie** | Securite |
| **Description** | L'installation de Cassandra via le depot YUM Apache necessite un acces internet depuis les noeuds. En environnement PCI-DSS, l'acces internet direct depuis les serveurs de production peut etre interdit. Un miroir YUM interne doit etre mis en place. |
| **Probabilite** | Possible — depend de la politique reseau PCI-DSS |
| **Impact** | Mineur — retard d'installation si le miroir n'est pas en place |
| **Criticite** | **Faible** |
| **Composants concernes** | Installation Cassandra, depot YUM, reseau |
| **Strategie de mitigation** | Mettre en place un miroir YUM interne ou valider l'acces internet des noeuds avec l'equipe securite. |
| **Risque residuel** | Negligeable si le miroir est en place. |
| **Responsable suggere** | Equipe infrastructure / securite |
| **Echeance** | Avant installation |
| **Statut de couverture** | **ouvert** |
| **Preuve attendue** | Miroir YUM interne configure ou autorisation d'acces internet documentee |
| **Lien ADR** | Voir ADR CH-002 (methode installation) |
| **Origine** | R-SOL-006 (solution) |

---

## 3. Matrice de criticite

```
|                  | Mineur   | Modere      | Majeur          | Critique        |
|------------------|----------|-------------|-----------------|-----------------|
| Quasi-certain    | Moyen    | Eleve       | Eleve           | CRITIQUE        |
|                  |          | R-018       | R-010           | R-001           |
|                  |          |             |                 |                 |
| Probable         | Faible   | Moyen       | ELEVE           | Eleve           |
|                  |          | R-011       | R-003, R-004    |                 |
|                  |          |             | R-005, R-007    |                 |
|                  |          |             | R-008, R-012    |                 |
|                  |          |             |                 |                 |
| Possible         | Faible   | Faible      | MOYEN           | Eleve           |
|                  | R-019    | R-013, R-014| R-006           |                 |
|                  |          | R-015, R-016|                 |                 |
|                  |          | R-017       |                 |                 |
|                  |          |             |                 |                 |
| Rare             | Faible   | Faible      | Faible          | Moyen           |
|                  | R-020    |             |                 |                 |
```

**Legende :**
- R-001 : seul risque de criticite **Critique** (classification des donnees non definie)
- R-002 a R-012 : 11 risques de criticite **Elevee**
- R-013 a R-018 : 6 risques de criticite **Moyenne**
- R-019 a R-020 : 2 risques de criticite **Faible**

---

## 4. Contraintes

| ID | Type | Description | Impact sur l'architecture | Composants impactes |
|----|------|-------------|---------------------------|---------------------|
| C-001 | Technique | RHEL 9 impose | YUM/RPM, SELinux, firewalld, systemd — toute l'architecture OS est dictee par cette contrainte | OS, installation, durcissement |
| C-002 | Technique | Apache Cassandra 5.0 impose | Java 11 ou 17, features 5.0 disponibles (UCS, SAI, DDM), pas de version anterieure ou alternative | Base de donnees, toutes les configurations |
| C-003 | Technique | Infrastructure on-premise | Pas de cloud, dimensionnement materiel a charge du client, lead time serveurs 4-8 semaines | Serveurs, stockage, reseau |
| C-004 | Non fonctionnelle | Haute disponibilite obligatoire | RF >= 3, topologie multi-rack recommandee, CL=QUORUM minimum, tolerande a la perte d'au moins 1 noeud | Replication, topologie, compaction |
| C-005 | Reglementaire | RGPD obligatoire | Chiffrement, droit a l'effacement, minimisation, audit, consentement tracable | Purge, DDM, audit, chiffrement |
| C-006 | Reglementaire | PCI-DSS v4.0 obligatoire | Chiffrement TLS in-transit + at-rest, MFA, durcissement, audit logging, segmentation reseau | TLS, RBAC, LUKS, firewalld, audit |
| C-007 | Reglementaire | ISO 27001:2022 obligatoire | Classification donnees, controle d'acces, tracabilite, gestion des incidents | RBAC, audit, classification |
| C-008 | Technique | Volumes 1 a 10 To | Dimensionnement stockage (3-30 To avec RF=3), nombre de noeuds (5-8), strategie de compaction | Stockage, NVMe, compaction |

---

## 5. Hypotheses

| ID | Hypothese | Fondement | Risque si fausse | Verification proposee |
|----|-----------|-----------|-----------------|----------------------|
| H-005 | JVM OpenJDK 17 sera utilisee | Recommandation Cassandra 5.0 | Fonctionne avec Java 11 mais sans optimisations JDK 17 (5-10% latence P99) | Confirmer avec equipe infra |
| H-006 | Serveurs equipes de disques SSD dedies | Recommandation production Cassandra | Performances degradees, read-ahead a ajuster (64 KB vs 4 KB) | Confirmer specifications materielles |
| H-007 | Cluster dans un seul datacenter logique | Pas de demande DR multi-site | Architecture multi-DC a concevoir, replication et reseau a revoir | Confirmer avec demandeur |
| H-008 | Equipes competentes ou formees sur Cassandra | Nouveau projet | Exploitation degradee, incidents non resolus (R-005) | Evaluer competences, planifier formation |
| H-SEC-001 | Le cluster peut heberger des donnees sensibles | C-005, C-006 confirmes | Controles disproportionnes si aucune donnee sensible | Obtenir classification (Q-018) |
| H-SEC-002 | Processeurs supportent AES-NI | Standard Intel/AMD depuis 2010 | Surcharge TLS et LUKS x5-x10 | Verifier specifications CPU |
| H-SEC-003 | VLAN dedie pour le cluster Cassandra | Bonne pratique datacenter | Surface d'attaque elargie, PCI-DSS Req. 1 compromis | Audit reseau (Q-015) |
| H-INF-003 | Noeuds homogenes (memes specifications) | Recommandation Cassandra | Hotspots, desequilibre de charge | Confirmer uniformite materielle |
| HD-003 | Repair planifie et execute regulierement | Best practice Cassandra | Resurrection de donnees (R-009), non-conformite RGPD | Planifier repair hebdomadaire |

---

## 6. Plan d'actions prioritaires

| Priorite | Action | Risque adresse | Responsable | Echeance suggeree |
|----------|--------|---------------|-------------|-------------------|
| P1 | Identifier le RSSI et le sponsor du projet | R-002, R-018 | Demandeur | Immediat |
| P1 | Realiser la classification des donnees par keyspace | R-001 | RSSI + Responsable metier + DPO | Avant G2 |
| P1 | Definir les SLO de performance (latence, debit, disponibilite) | R-003 | Architecte + Equipes applicatives | Avant G2 |
| P1 | Confirmer le budget d'investissement et de fonctionnement | R-004 | Sponsor / Finance | Avant G2 |
| P1 | Obtenir la politique de securite de l'organisation (PSSI) | R-012 | RSSI + Demandeur | Avant G2 |
| P1 | Auditer l'infrastructure physique (baies, racks, domaines de panne) | R-006 | Equipe infrastructure | Avant deploiement |
| P2 | Identifier les equipes d'exploitation et evaluer les competences Cassandra | R-005 | RH + Exploitation | Avant formation |
| P2 | Planifier et executer la formation Cassandra (3-5 jours) | R-005 | Exploitation / RH | Avant mise en production |
| P2 | Definir les patterns d'acces applicatifs | R-010 | Equipes applicatives + Architecte donnees | Avant LLD |
| P2 | Definir la procedure de purge RGPD et la valider avec le DPO | R-007 | Architecte donnees + DPO | Avant G2 |
| P2 | Planifier et executer un test de restauration complet | R-008 | Exploitation + Architecte | Avant mise en production |
| P2 | Planifier le repair hebdomadaire et configurer les alertes | R-009 | Exploitation | Avant mise en production |
| P3 | Documenter les controles compensatoires PCI-DSS pour l'absence de MFA | R-011 | Architecte securite + RSSI | Avant audit PCI |
| P3 | Realiser les tests de charge UCS avec cassandra-stress | R-013 | Architecte solution | Phase test pre-production |
| P3 | Developper et tester le profil SELinux custom Cassandra | R-014 | Equipe infrastructure | J+60 |
| P3 | Configurer l'archivage centralise des logs d'audit | R-015 | Exploitation | J+30 |
| P3 | Auditer l'infrastructure reseau (bande passante, VLAN) | R-016 | Equipe reseau | Avant deploiement |
| P4 | Mettre en place un miroir YUM interne | R-020 | Infrastructure / securite | Avant installation |
| P4 | Planifier l'ajout d'un 6e noeud pour l'equilibre rack | R-019 | Architecte solution | Post mise en production |

---

## 7. Synthese et recommandations

### 7.1 Vision consolidee

L'analyse identifie **20 risques** repartis en 6 domaines :

| Domaine | Nb risques | Critiques | Eleves | Moyens | Faibles |
|---------|-----------|-----------|--------|--------|---------|
| Reglementaire/Conformite | 5 | 1 (R-001) | 3 (R-007, R-011, R-012) | 0 | 0 |
| Organisationnel | 3 | 0 | 2 (R-002, R-005) | 1 (R-018) | 0 |
| Technique | 5 | 0 | 2 (R-006, R-010) | 2 (R-013, R-016) | 1 (R-019) |
| Securite | 3 | 0 | 0 | 2 (R-014, R-015) | 1 (R-020) |
| Operationnel | 2 | 0 | 1 (R-008) | 1 (R-017) | 0 |
| Financier | 1 | 0 | 1 (R-004) | 0 | 0 |
| Donnees | 1 | 0 | 1 (R-009) | 0 | 0 |
| **Total** | **20** | **1** | **11** | **6** | **2** |

### 7.2 Concentration des risques

Les risques sont massivement concentres dans le domaine **reglementaire/conformite** et **organisationnel**. L'architecture technique proposee par les agents est coherente et bien fondee sur la documentation officielle Cassandra 5.0. Les risques majeurs ne sont pas techniques mais lies au manque d'information du contexte organisationnel et reglementaire : pas de RSSI, pas de classification des donnees, pas de SLO, pas de budget, pas d'equipes identifiees.

### 7.3 Recommandations structurantes

1. **Priorite absolue : combler le deficit organisationnel.** Les 6 actions P1 (identification du RSSI, classification des donnees, SLO, budget, PSSI, audit infrastructure) sont bloquantes pour la porte G2. Aucune decision d'architecture ne devrait etre validee avant la resolution de ces informations manquantes.

2. **Risque inherent a Cassandra et au RGPD.** Le droit a l'effacement (R-007) et la resurrection de donnees (R-009) sont des risques inherents au modele de donnees de Cassandra (LSM-tree, tombstones, gc_grace_seconds). Ils ne peuvent etre supprimes mais doivent etre mitiges par des procedures operationnelles rigoureuses (repair hebdomadaire, procedure de purge validee par le DPO). Le DPO doit formellement accepter le delai de purge physique inherent a Cassandra.

3. **Formation : prerequis non negociable.** Le risque de competences (R-005) impacte transversalement tous les aspects de l'exploitation. Un cluster Cassandra mal opere degrade ses performances, corrompt ses donnees et viole ses engagements de conformite. La formation doit etre planifiee comme un prerequis bloquant avant la mise en production, pas comme une action optionnelle.

4. **Test de restauration : condition de mise en production.** Le test de restauration (R-008) est une condition minimale de mise en production. Un cluster sans restauration testee est un cluster sans filet de securite.

---

## 8. Informations manquantes

| ID | Question | Impact sur l'analyse de risques | Criticite | Bloquant G3 | Responsable | Echeance |
|----|----------|--------------------------------|-----------|-------------|------------|----------|
| Q-010 | Utilisateurs/equipes cibles du cluster ? | Impossible de qualifier le risque de competences (R-005) et de definir les roles RBAC | Elevee | Oui | Demandeur | Avant G2 |
| Q-013 | Budget d'investissement et fonctionnement ? | Impossible de valider le dimensionnement materiel (R-004) | Elevee | Oui | Sponsor | Avant G2 |
| Q-015 | Infrastructure reseau et physique on-premise ? | Impossible de valider la topologie de racks (R-006) et le dimensionnement reseau (R-016) | Elevee | Oui | Equipe infrastructure | Avant deploiement |
| Q-018 | Classification des donnees par keyspace ? | Impossible de calibrer les controles de securite et les mecanismes de purge (R-001) | Critique | Oui | RSSI + Responsable metier | Avant G2 |
| Q-019 | Patterns d'acces applicatifs ? | Impossible de produire le modele de donnees physique (R-010) | Elevee | Oui | Equipes applicatives | Avant LLD |
| Q-INF-006 | RTO/RPO attendus ? | Impossible de valider la strategie de sauvegarde (R-008) | Elevee | Oui | Metier + Exploitation | Avant LLD |

---

## 9. Avis G3

- **Risques Eleves/Critiques non couverts :** R-001 (Critique, ouvert), R-002 (Eleve, ouvert), R-003 (Eleve, ouvert), R-004 (Eleve, ouvert), R-005 (Eleve, ouvert), R-006 (Eleve, ouvert), R-007 (Eleve, ouvert), R-008 (Eleve, ouvert), R-009 (Eleve, ouvert), R-010 (Eleve, ouvert), R-011 (Eleve, en cours), R-012 (Eleve, ouvert)
- **Statut G3 : non conforme** — 12 risques de criticite Elevee ou Critique avec statut `ouvert` ou `en cours`
- **Bloqueurs a transmettre au reviewer :**
  - R-001 — Classification des donnees non definie (Critique, ouvert)
  - R-002 — RSSI non identifie (Eleve, ouvert)
  - R-003 — SLO non definis (Eleve, ouvert)
  - R-004 — Budget non confirme (Eleve, ouvert)
  - R-005 — Competences non confirmees (Eleve, ouvert)
  - R-006 — Topologie racks non definie (Eleve, ouvert)
  - R-007 — Droit a l'effacement RGPD (Eleve, ouvert)
  - R-008 — Test restauration non planifie (Eleve, ouvert)
  - R-009 — Resurrection de donnees (Eleve, ouvert)
  - R-010 — Patterns d'acces non definis (Eleve, ouvert)
  - R-011 — Absence MFA PCI-DSS (Eleve, en cours)
  - R-012 — Conformite PCI-DSS/ISO non validable (Eleve, ouvert)
  - Q-018 — Classification donnees bloquante
  - Q-010 — Equipes cibles bloquante
  - Q-015 — Infrastructure physique bloquante
  - Q-019 — Patterns d'acces bloquante
  - Q-INF-006 — RTO/RPO bloquante

**Verdict G3 : les 12 risques Eleves/Critiques non couverts imposent le verdict REFUSE en G4 selon le contrat de gouvernance.** Les livrables ne peuvent pas passer a `final` et les ADR ne peuvent pas passer a `decision_status: accepte` tant que ces risques ne sont pas couverts ou formellement acceptes par un responsable nomme.
