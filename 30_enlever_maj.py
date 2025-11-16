import pandas as pd
import json

# --- Paramètres à adapter si besoin ---
INPUT_FILE = "data/meilleures_notices_matches_final.xlsx"
SHEET_NAME = 0  # 0 = première feuille. Remplace par le nom de l'onglet si besoin.
TITLE_COL = "Titre Référence"
ID_COL = "ID Référence"
THRESHOLD = 0.3  # 60 % de lettres en majuscules
OUTPUT_FILE = "titres_a_normaliser.json"
# --------------------------------------


def uppercase_ratio(text: str) -> float:
    """
    Retourne la proportion de lettres majuscules dans une chaîne.
    On ne tient compte que des caractères alphabetiques (A-Z, lettres accentuées, etc.).
    """
    if not isinstance(text, str):
        return 0.0

    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0

    upper = [ch for ch in letters if ch.isupper()]
    return len(upper) / len(letters)


def main():
    # Lecture du fichier Excel
    df = pd.read_excel(INPUT_FILE, sheet_name=SHEET_NAME)

    results = []

    for _, row in df.iterrows():
        title = row.get(TITLE_COL, "")
        id_ref = row.get(ID_COL, "")

        ratio = uppercase_ratio(title)

        if ratio > THRESHOLD:
            results.append({
                "id_reference": id_ref,
                "titre": title,
                "uppercase_ratio": ratio
            })

    # Écriture du JSON
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"{len(results)} titres à normaliser trouvés sur {len(df)} lignes.")
    print(f"Résultats écrits dans '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()
