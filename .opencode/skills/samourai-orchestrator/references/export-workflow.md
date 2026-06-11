# Export documentaire

## Porte d'export

Lire `revue/rapport-revue.md` et vérifier le verdict, les bloqueurs, les risques majeurs et les conditions.

- `VALIDE` : export final autorisé.
- `VALIDE SOUS CONDITIONS` : autorisé uniquement sans bloqueur ni risque majeur non couvert ; inclure les conditions.
- `REFUSE`, rapport absent ou incohérent : export final interdit.

Un brouillon est possible uniquement sur demande explicite et doit afficher `ARCHITECTURE NON VALIDÉE`, les bloqueurs et le suffixe `-BROUILLON-NON-VALIDE.docx`.

## Diagrammes

Préférer les PNG déjà validés. Pour un fichier Draw.io, utiliser dans cet ordre :

1. export MCP disponible ;
2. `python3 .opencode/skills/samourai-doc-exporter/assets/drawio_to_png.py` ;
3. CLI Draw.io ;
4. export manuel signalé comme action utilisateur.

Un échec d'export d'un diagramme obligatoire bloque l'export final ou devient une limite explicite d'un brouillon.

## Génération DOCX/PDF

Lancer le script de l'exporteur avec la mission, le chemin de sortie et, si nécessaire, `--draft`. Ne pas contourner sa porte interne.

Après génération DOCX :

1. rendre le DOCX en images ;
2. inspecter toutes les pages ;
3. vérifier table des matières, tableaux, diagrammes, en-têtes et avertissements ;
4. corriger puis re-rendre ;
5. retourner chemins, preuves, limitations et confiance.

Si un PDF est demandé, charger `pdfs`, convertir seulement le DOCX contrôlé, rendre toutes les pages PDF et les inspecter indépendamment. Signaler toute divergence de pagination, police, tableau ou diagramme.

Le DOCX est un emballage des décisions et preuves existantes. L'exporteur ne complète jamais une section d'architecture manquante.
