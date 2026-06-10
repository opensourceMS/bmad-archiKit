---
description: Exporter les livrables d'une mission en document DOCX professionnel
agent: samourai-doc-exporter
---

Exporter la mission $ARGUMENTS en DOCX.

Charge les skills `samourai-architecture-governance` puis `samourai-doc-exporter`. Verifie le dernier verdict du reviewer avant de generer un export final ; si le verdict est `REFUSE`, refuse l'export final et n'autorise qu'un brouillon explicitement marque.
