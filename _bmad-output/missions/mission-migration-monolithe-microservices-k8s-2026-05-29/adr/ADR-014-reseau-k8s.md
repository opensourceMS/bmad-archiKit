# ADR-014 : Réseau K8s — Cilium eBPF

- **Statut** : Acceptée
- **Date** : 2026-05-29
- **Décideurs** : Équipe architecture, SRE, RSSI
- **Catégorie** : Sécurité / Infrastructure

---

## Contexte

La segmentation réseau est le fondement du périmètre PCI-DSS (CDE). Le monolithe actuel utilise un réseau plat (VLANs). La migration Kubernetes nécessite une microsegmentation inter-pods avec des network policies L3/L4/L7, une observabilité réseau et un chiffrement transparent.

## Décision

Adopter **Cilium eBPF** comme CNI (Container Network Interface) et moteur de network policies pour Kubernetes.

## Options considérées

| Option | Description | Score |
|--------|-------------|-------|
| A — Calico | Network Policies L3/L4, BGP, CNCF mature | 4,30 |
| **B — Cilium eBPF** | Network Policies L3/L4/L7, eBPF natif, Hubble, WireGuard | **4,55** |
| C — Istio Authorization Policies seul | Contrôle L7 mesh uniquement | 3,95 |

## Justification

- **Network policies L7** : restriction au niveau applicatif (ex. seul le service Paiement peut envoyer des messages Kafka sur le topic `transactions`). Calico est limité à L3/L4.
- **Performance eBPF** : pas de proxy ni d'iptables, traitement natif dans le kernel Linux.
- **Chiffrement transparent WireGuard** : defense-in-depth en complément du mTLS Istio.
- **Hubble** : observabilité réseau intégrée (flow logs, service map), détection d'anomalies (DORA).
- **Identity-based policies** : policies basées sur les labels K8s (identités) et non sur les IPs, plus robuste dans un environnement dynamique.
- **CNCF graduated**, CNI par défaut de GKE.

**Architecture combinée** : Cilium (L3/L4/L7 network policies + WireGuard) + Istio (mTLS + authorization policies L7) = defense in depth conforme PCI-DSS.

## Conséquences

- Network policies "default deny" appliquées par namespace, whitelist explicite.
- Hubble déployé pour l'observabilité réseau et les flow logs PCI-DSS.
- Complémentarité avec Istio : les deux couches sont indépendantes et se renforcent mutuellement.

## Risques associés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Complexité de configuration Cilium + Istio | Moyenne | Moyen | Documentation, formation, adoption progressive |
| Compatibilité Cilium/EKS | Faible | Moyen | Cilium est supporté sur EKS, tester en POC |
| Debugging réseau multi-couches (Cilium + Istio) | Moyenne | Moyen | Hubble + Kiali pour la visualisation, runbooks de troubleshooting |
