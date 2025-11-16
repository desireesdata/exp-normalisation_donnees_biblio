import pandas as pd

# Charger le fichier Excel généré précédemment
df = pd.read_excel("data/meilleures_notices_matches__chat_g.xlsx")

# Compter le nombre total de références (lignes)
total_references = len(df)

# Compter le nombre de références avec un match ≥ 90 (colonne "Score Final" non vide)
# matches = df[df["Score Final"] > 80]
matches = df[df["Score Confiance"] > 0.89]
match_count = len(matches)

# Calculer le pourcentage de matching
pourcentage_matching = (match_count / total_references) * 100

# Afficher les résultats
print(f"Nombre total de références : {total_references}")
print(f"Nombre de références avec un match ≥ 90 : {match_count}")
print(f"Pourcentage de matching : {pourcentage_matching:.2f}%")

# Optionnel : Afficher les références avec un match ≥ 90
print("\nRéférences avec un match ≥ 90 :")
print(matches[["ID Référence", "Titre Référence", "Titre Notice", "Score Confiance"]])
# print(matches[["ID Référence", "Titre Référence", "Titre Notice", "Score Final"]])
