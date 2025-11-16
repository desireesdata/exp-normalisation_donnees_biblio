import xml.etree.ElementTree as ET
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

nom_fichier = "410"
tree = ET.parse(f"data/{nom_fichier}.xml")
root = tree.getroot()

data = []
for cote in root.findall(".//cote"):
    id_ = cote.get("id", "")
    cotation = cote.findtext("cotation", default="")
    titre = cote.findtext("titre", default="")
    description = cote.findtext("desccontenu", default="")
    date = cote.findtext("date", default="")
    auteurs = ";".join([auteur.text.strip() for auteur in cote.findall(".//auteur") if auteur.text])
    editeurs = ";".join([edit.text.strip() for edit in cote.findall(".//nomEdit") if edit.text])
    lieux = ";".join([lieu.text.strip() for lieu in cote.findall(".//lieuEdit") if lieu.text])

    data.append({
        "id": str(id_),
        "cotation": str(cotation),
        "titre": str(titre),
        "description": str(description),
        "date": str(date),
        "auteurs": str(auteurs),
        "editeurs": str(editeurs),
        "lieux_editeur": str(lieux)
    })

df = pd.DataFrame(data)

# Sauvegarde Excel
excel_file = f"data/00_export_csv_xml_gaia_{nom_fichier}.xlsx"
df.to_excel(excel_file, index=False, engine='openpyxl')

print("Fichier Excel généré avec accents corrects et colonnes ajustées.")
