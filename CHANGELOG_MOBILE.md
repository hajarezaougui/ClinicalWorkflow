# ClinicalFlow v2.1 — Responsive mobile/tablette + PDF

## Frontend (`frontend/app.py`, `frontend/app_helpers.py`)
- Sidebar : repliée par défaut sur smartphone/tablette, panneau superposé (≤ 992 px), bouton menu toujours accessible
  (le header Streamlit était masqué, ce qui rendait la sidebar impossible à rouvrir).
- Colonnes empilées jusqu'à 992 px (Streamlit ne le faisait qu'à 640 px) ; actions du rapport affichées avant le rapport sur mobile.
- Stepper compact (étape active seule affichée sur téléphone), en-tête de page adaptatif.
- Champs en 16 px (pas de zoom iOS), boutons ≥ 46 px, boutons primaires lisibles après un tap.
- Vraies cartes autour des champs de saisie (avant : cartes vides + champ en dehors).
- Texte saisi / généré par le LLM échappé (un `<...>` saisi disparaissait) ; lignes vides ne cassent plus les cartes.
- Rapport final structuré (titres, Q/R, listes, tableaux défilables) au lieu d'un bloc monospace brut.
- PDF mis en cache par consultation (plus de régénération à chaque rafraîchissement).

## Backend (uniquement la route PDF)
- Nouveau `backend/app/pdf_report.py` ; `download_pdf` l'appelle. Même route, même nom de fichier, même repli .txt.
- En-tête/pied de page, « Page X / Y », bandeau patient, Q/R, listes, tableaux avec retour à la ligne, mots longs coupés,
  caractères non supportés remplacés, texte échappé, 3 niveaux de repli (toujours un PDF valide).
- Aucun changement : API, graphe, agents, logique métier, docker-compose, requirements.
