import pandas as pd
import json
import numpy as np  # Pour gérer les NaN explicitement

# 1. Charger le fichier JSON
with open('data/cc_410_final_clean.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# 2. Charger le fichier Excel
df_excel = pd.read_excel('data/v_410.xlsx', dtype={'id': str})
df_excel['auteurs'] = df_excel['auteurs'].replace({np.nan: None})

# 3. Créer un dictionnaire pour mapper id -> auteurs
auteurs_map = dict(zip(df_excel['id'], df_excel['auteurs']))

# 4. Enrichir le JSON avec les auteurs
for item in data:
    ref_id = item['reference']['id']
    item['reference']['auteur'] = auteurs_map.get(ref_id, None)

# 5. Sauvegarder le JSON enrichi
with open('data/cc_410_final_enrichi.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)

print("JSON enrichi avec succès !")
