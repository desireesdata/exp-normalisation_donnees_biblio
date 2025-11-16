import pandas as pd
import json

# --- Paramètres ---
INPUT_FILE = "data/meilleures_notices_matches_final.xlsx"
SHEET_NAME = 0
TITLE_COL = "Titre Référence"
ID_COL = "ID Référence"
OUTPUT_FILE = "titres_full_caps.json"
# -------------------


def is_full_caps(text: str) -> bool:
    """
    Retourne True si le texte contient des lettres, et AUCUNE minuscule.
    Exemple : "L'IMPACT DE L'IA" → True
              "Impact de l'IA" → False
              "1234 ???" → False (car aucune lettre)
    """
    if not isinstance(text, str):
        return False

    letters = [ch for ch in text if ch.isalpha()]  # lettres uniquement
    if not letters:
        return False  # pas de lettres → pas un 'titre' à capitaliser

    # True si aucune lettre minuscule
    return all(ch.isupper() for ch in letters)


def main():
    df = pd.read_excel(INPUT_FILE, sheet_name=SHEET_NAME)

    results = []

    for _, row in df.iterrows():
        title = row.get(TITLE_COL, "")
        id_ref = row.get(ID_COL, "")

        if is_full_caps(title):
            results.append({
                "id_reference": id_ref,
                "titre": title
            })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"{len(results)} titres FULL CAPS trouvés sur {len(df)} lignes.")
    print(f"JSON écrit dans '{OUTPUT_FILE}'.")
    

if __name__ == "__main__":
    main()
