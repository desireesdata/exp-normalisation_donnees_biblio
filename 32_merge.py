import json
import re
import pandas as pd

# --- Paramètres à adapter si besoin ---
EXCEL_IN = "data/meilleures_notices_matches_final.xlsx"
JSON_NORM = "titres_normalises_llm_merged_chatgpt.json"   # JSON produit par le LLM
EXCEL_OUT = "meilleures_notices_matches_final_normalise_chatgpt.xlsx"

COL_ID_EXCEL = "ID Référence"
COL_TITRE_EXCEL = "Titre Référence"

COL_TITRE_NORM = "Titre normalisé LLM"
COL_DISTANCE = "Distance édition (sans ponctuation, en minuscules)"
# --------------------------------------


def nettoie_pour_distance(texte: str) -> str:
    """
    Prépare le texte pour le calcul de distance :
    - si NaN ou None -> chaîne vide
    - mise en minuscules
    - suppression de la ponctuation
    - normalisation des espaces
    """
    if not isinstance(texte, str):
        return ""

    # minuscules
    t = texte.lower()

    # garder lettres / chiffres / espaces, supprimer ponctuation
    # on remplace tout ce qui n'est NI lettre NI chiffre NI espace par un espace
    t = re.sub(r"[^0-9a-zà-öø-ÿ\s]", " ", t)

    # collapse des espaces multiples
    t = re.sub(r"\s+", " ", t).strip()

    return t


def levenshtein(a: str, b: str) -> int:
    """
    Distance de Levenshtein caractère par caractère.
    Implémentation simple pour éviter des dépendances externes.
    """
    if a == b:
        return 0
    if len(a) == 0:
        return len(b)
    if len(b) == 0:
        return len(a)

    # On s'assure que b est la plus longue
    if len(a) > len(b):
        a, b = b, a

    previous_row = list(range(len(b) + 1))

    for i, ca in enumerate(a, start=1):
        current_row = [i]
        for j, cb in enumerate(b, start=1):
            insertions = previous_row[j] + 1
            deletions = current_row[j - 1] + 1
            substitutions = previous_row[j - 1] + (ca != cb)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def main():
    # 1. Charger l'Excel d'origine
    df = pd.read_excel(EXCEL_IN)

    # 2. Charger le JSON normalisé
    with open(JSON_NORM, "r", encoding="utf-8") as f:
        data = json.load(f)

    df_norm = pd.DataFrame(data)

    # On suppose que le JSON contient au moins :
    #  - "id_reference"
    #  - "titre_original"
    #  - "titre_normalise"

    # 3. Harmoniser les types d'ID (tout en str pour éviter les surprises)
    df[COL_ID_EXCEL] = df[COL_ID_EXCEL].astype(str)
    df_norm["id_reference"] = df_norm["id_reference"].astype(str)

    # 4. Fusion sur l'ID, en conservant toutes les lignes de l'Excel (left join)
    df_merged = df.merge(
        df_norm[["id_reference", "titre_normalise"]],
        left_on=COL_ID_EXCEL,
        right_on="id_reference",
        how="left"
    )

    # 5. Ajouter la colonne de titre normalisé (et éventuellement renommer proprement)
    df_merged[COL_TITRE_NORM] = df_merged["titre_normalise"]

    # 6. Calculer la distance d'édition
    distances = []
    for _, row in df_merged.iterrows():
        titre_norm = row.get(COL_TITRE_NORM, None)

        # ⚠️ Si le titre normalisé est absent → on ignore cette ligne
        if not isinstance(titre_norm, str) or titre_norm.strip() == "":
            distances.append(None)  # ou "" si tu veux une cellule vide
            continue

        # Sinon on calcule la distance
        titre_orig = row.get(COL_TITRE_EXCEL, "")
        
        t1 = nettoie_pour_distance(titre_orig)
        t2 = nettoie_pour_distance(titre_norm)

        dist = levenshtein(t1, t2)
        distances.append(dist)


    df_merged[COL_DISTANCE] = distances

    # 7. On peut supprimer la colonne technique "id_reference" si tu ne la veux pas en plus
    df_merged = df_merged.drop(columns=["id_reference", "titre_normalise"], errors="ignore")

    # 8. Sauvegarde dans un NOUVEAU fichier Excel
    df_merged.to_excel(EXCEL_OUT, index=False)

    print(f"Fichier écrit : {EXCEL_OUT}")
    print(f"Colonnes ajoutées : '{COL_TITRE_NORM}', '{COL_DISTANCE}'")


if __name__ == "__main__":
    main()
