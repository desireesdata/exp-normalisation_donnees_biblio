import os
import json

# Dossier contenant les JSON intermédiaires
data_dir = 'data'

# Récupérer les fichiers intermédiaires
inter_files = [f for f in os.listdir(data_dir) 
               if f.startswith('cc_410_intermediaire_') and f.endswith('.json')]

# Trier par numéro de start pour garder l'ordre chronologique
def extract_start(f):
    parts = f.replace('.json','').split('_')
    return int(parts[-2])  # la partie start du batch

inter_files = sorted(inter_files, key=extract_start)

# Fusionner en évitant les doublons
seen_ids = set()  # pour ne garder qu'une entrée par id de référence
merged_data = []

for f in inter_files:
    with open(os.path.join(data_dir, f), 'r', encoding='utf-8') as file:
        data = json.load(file)
        for entry in data:
            ref_id = entry['reference']['id']
            if ref_id not in seen_ids:
                merged_data.append(entry)
                seen_ids.add(ref_id)

# Sauvegarde finale propre
with open(os.path.join(data_dir, 'cc_410_final_clean.json'), 'w', encoding='utf-8') as f:
    json.dump(merged_data, f, ensure_ascii=False, indent=4)

print(f"[INFO] JSON final fusionné et nettoyé: {len(merged_data)} références")
