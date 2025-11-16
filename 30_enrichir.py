import pandas as pd
import numpy as np
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# --- Paramètres ---
FICHIER_ENTREE = "data/meilleures_notices_matches_final.xlsx"
FICHIER_SORTIE = "data/meilleures_notices_matches_enrichi.xlsx"
SEUIL_ENRICHISSEMENT = 0.95

# Colonnes côté référence à enrichir et correspondance côté notice
colonnes_a_enrichir = {
    "Auteur Référence": "Auteurs Notice",
    "Éditeur Référence": "Éditeur Notice",
    "Lieu Éditeur Référence": "Lieu Éditeur Notice"
}

# Couleur pour cellules enrichies
vert_clair = PatternFill(start_color="FF90EE90", end_color="FF90EE90", fill_type="solid")

# --- Charger le fichier Excel avec pandas ---
df = pd.read_excel(FICHIER_ENTREE)
df["Score Confiance"] = pd.to_numeric(df["Score Confiance"], errors='coerce').fillna(0.0)
df[list(colonnes_a_enrichir.keys())] = df[list(colonnes_a_enrichir.keys())].replace({np.nan: "nan"})

# Compteurs pour suivi
compteurs = {col: 0 for col in colonnes_a_enrichir.keys()}

# --- Parcourir les lignes et enrichir ---
cellules_a_colorier = []  # stocker (row_index, col_name)
for idx, row in df.iterrows():
    score = row["Score Confiance"]
    if score >= SEUIL_ENRICHISSEMENT:
        for ref_col, notice_col in colonnes_a_enrichir.items():
            valeur_ref = row[ref_col]
            if valeur_ref in ("", "nan"):
                nouvelle_valeur = row.get(notice_col, "")
                if pd.notna(nouvelle_valeur) and str(nouvelle_valeur).strip() != "":
                    df.at[idx, ref_col] = nouvelle_valeur
                    compteurs[ref_col] += 1
                    cellules_a_colorier.append((idx, ref_col))


# --- Sauvegarder temporairement avec pandas ---
df.to_excel(FICHIER_SORTIE, index=False)

# --- Recharger avec openpyxl pour coloration ---
wb = load_workbook(FICHIER_SORTIE)
ws = wb.active

# Dictionnaire pour retrouver l'index de colonne par nom
col_index = {cell.value: cell.column for cell in ws[1]}

for idx, col_name in cellules_a_colorier:
    excel_row = idx + 2  # pandas index commence à 0, Excel à 1 + 1 pour l'entête
    excel_col = col_index[col_name]
    ws.cell(row=excel_row, column=excel_col).fill = vert_clair

# --- Sauvegarder le fichier final ---
wb.save(FICHIER_SORTIE)
print(f"Fichier enrichi et coloré généré : {FICHIER_SORTIE}")

# --- Afficher statistiques ---
for col, count in compteurs.items():
    print(f"Lignes enrichies pour {col} : {count}")
