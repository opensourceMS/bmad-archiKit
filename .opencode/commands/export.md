---
description: Exporter les livrables d'une mission en document DOCX professionnel
agent: samourai-doc-exporter
---

Exporter la mission $ARGUMENTS en DOCX et, si demandé, en PDF.

Charge `samourai-architecture-governance`, `samourai-doc-exporter`, puis obligatoirement `docx`. Si un PDF est demandé, charge aussi `pdfs`. Vérifie le dernier verdict avant l'export final ; si le verdict est `REFUSE`, refuse l'export final et n'autorise qu'un brouillon explicitement marqué.
