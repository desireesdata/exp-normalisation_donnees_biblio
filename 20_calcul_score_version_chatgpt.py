import json
from fuzzywuzzy import fuzz
from unidecode import unidecode
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side
import pandas as pd

# --- Styles Excel ---
vert_clair = PatternFill(start_color="FF90EE90", end_color="FF90EE90", fill_type="solid")
jaune = PatternFill(start_color="FFFFEE8C", end_color="FFFFEE8C", fill_type="solid")
bordure_noire = Border(left=Side(style='double', color="000000"))

# --- Seuils ---
SEUIL_MATCH = 0.89
SEUIL_EXCELLENT = 0.95

# --- Charger les données ---
with open('data/cc_410_final_enrichi.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# --- Fonctions utilitaires ---
def normaliser_chaine(chaine):
    if not chaine:
        return ""
    return unidecode(chaine.lower().strip())

def calculer_score_titre(local, bnf):
    local_norm = normaliser_chaine(local)
    bnf_norm = normaliser_chaine(bnf)
    token_score = fuzz.token_set_ratio(local_norm, bnf_norm) / 100.0
    ratio_score = fuzz.ratio(local_norm, bnf_norm) / 100.0
    return 0.6 * token_score + 0.4 * ratio_score

def calculer_bonus_auteur(local_auteur, bnf_auteur):
    if not local_auteur or not bnf_auteur:
        return 0.0
    score = fuzz.token_set_ratio(normaliser_chaine(local_auteur), normaliser_chaine(bnf_auteur)) / 100.0
    if score > 0.7:
        return 0.10
    elif score < 0.4:
        return -0.15
    return 0.0

def calculer_bonus_date(local_date, bnf_date):
    if not local_date or not bnf_date:
        return 0.0
    try:
        diff = abs(int(local_date[:4]) - int(bnf_date[:4]))
        if diff == 0:
            return 0.05
        elif diff == 1:
            return 0.03
        elif diff > 1:
            return -0.5
        return 0.0
    except:
        return 0.0

def calculer_bonus_lieu(local_lieu, bnf_lieu):
    if not local_lieu or not bnf_lieu:
        return 0.0
    return 0.05 if normaliser_chaine(local_lieu) in normaliser_chaine(bnf_lieu) else 0.0

def calculer_bonus_mots_matiere(local_titre, mots_matiere):
    if not mots_matiere:
        return 0.0
    local_tokens = set(normaliser_chaine(local_titre).split())
    for mot in mots_matiere:
        if normaliser_chaine(mot) in local_tokens:
            return 0.03
    return 0.0

# --- Créer classeur Excel ---
wb = Workbook()
ws = wb.active

# Colonnes (modifiables librement)
en_tetes = [
    "ID Référence", "Cote", "Titre Référence", "Date Référence", "Auteur Référence",
    "Éditeur Référence", "Lieu Éditeur Référence", "Description Référence",
    "Titre Notice", "Sous-titre Notice", "Date Notice", "Auteurs Notice",
    "Éditeur Notice", "Lieu Éditeur Notice", "ARK Notice", "ISBN Notice", "Mots-matiere", "Score Confiance"
]
# en_tetes = [
#     "ID Référence", "Cote", "Titre Référence", "Date Référence", "Auteur Référence",
#     "Éditeur Référence", "Lieu Éditeur Référence", "Description Référence",
#     "Auteurs Notice",
#     "Éditeur Notice", "Lieu Éditeur Notice", "ARK Notice", "ISBN Notice", "Mots-matiere", "Score Confiance"
# ]
ws.append(en_tetes)
for cell in ws[1]:
    cell.font = Font(bold=True)

# --- Traitement des données ---
for item in data:
    ref = item["reference"]
    notices = item.get("notices_proches", [])

    ligne_base = {
        "ID Référence": ref.get("id", ""),
        "Cote": ref.get("cotation", ""),
        "Titre Référence": ref.get("titre", ""),
        "Date Référence": ref.get("date", ""),
        "Auteur Référence": ref.get("auteur", ""),
        "Éditeur Référence": ref.get("editeur", ""),
        "Lieu Éditeur Référence": ref.get("lieu_editeur", ""),
        "Description Référence": ref.get("description", ""),
    }

    meilleure_notice = None
    meilleur_score = 0.0

    for notice in notices:
        titre_bnf_complet = notice.get("title_bnf", "") + (" " + notice.get("sous_titre_bnf", "") if notice.get("sous_titre_bnf") else "")
        score_titre = calculer_score_titre(ref.get("titre", ""), titre_bnf_complet)
        score_confiance = score_titre \
                           + calculer_bonus_auteur(ref.get("auteur", ""), notice.get("authors_bnf", "")) \
                           + calculer_bonus_date(ref.get("date", ""), notice.get("date_bnf", "")) \
                           + calculer_bonus_lieu(ref.get("lieu_editeur", ""), notice.get("lieu_editeur", "")) \
                           + calculer_bonus_mots_matiere(ref.get("titre", ""), notice.get("mots_matiere", []))
        score_confiance = max(0.0, min(1.0, score_confiance))
        if score_confiance > meilleur_score:
            meilleur_score = score_confiance
            meilleure_notice = notice

    # Construire la ligne finale comme dict pour éviter les décalages
    ligne_dict = ligne_base.copy()
    if meilleure_notice and meilleur_score >= SEUIL_MATCH:
        ligne_dict.update({
            "Titre Notice": meilleure_notice.get("title_bnf", ""),
            "Sous-titre Notice": meilleure_notice.get("sous_titre_bnf", ""),
            "Date Notice": meilleure_notice.get("date_bnf", ""),
            "Auteurs Notice": meilleure_notice.get("authors_bnf", ""),
            "Éditeur Notice": meilleure_notice.get("publisher_bnf", ""),
            "Lieu Éditeur Notice": meilleure_notice.get("lieu_editeur", ""),
            "ARK Notice": meilleure_notice.get("ark_bnf", ""),
            "ISBN Notice": meilleure_notice.get("isbn_bnf", ""),
            "Mots-matiere": "; ".join(meilleure_notice.get("mots_matiere", [])),
            "Score Confiance": round(meilleur_score, 3)
        })
    else:
        # Sinon remplir les colonnes de notice vides
        for col in en_tetes[8:]:  # colonnes notice
            ligne_dict[col] = ""

    # Ajouter dans Excel dans l'ordre des en-têtes
    ws.append([ligne_dict[h] for h in en_tetes])

    # Coloration
    if meilleur_score >= SEUIL_EXCELLENT:
        for cell in ws[ws.max_row]:
            cell.fill = vert_clair
    elif meilleur_score >= SEUIL_MATCH:
        for cell in ws[ws.max_row]:
            cell.fill = jaune

bordure_verticale = Side(style='thin', color="000000")
for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
    for cell in row:
        # Conserver les autres côtés et ajouter la bordure droite
        cell.border = Border(
            left=cell.border.left,
            right=bordure_verticale,
            top=cell.border.top,
            bottom=cell.border.bottom
        )
# Sauvegarde
wb.save("data/meilleures_notices_matches_final.xlsx")
print("Fichier Excel généré : data/meilleures_notices_matches_final.xlsx")

# Charger le fichier Excel généré précédemment
df = pd.read_excel("data/meilleures_notices_matches_final.xlsx")

# Nombre total de références
total_references = len(df)
matches_excellentes = df[df["Score Confiance"] >= 0.99]
excellent_count = len(matches_excellentes)

# Références avec match ≥ seuil
matches = df[df["Score Confiance"] >= SEUIL_MATCH]
match_count = len(matches)

# Pourcentages
pourcentage_matching = (match_count / total_references) * 100 if total_references else 0
pourcentage_excellent = (excellent_count / total_references) * 100 if total_references else 0

# Affichage des stats
print(f"Nombre total de références : {total_references}")
print(f"Nombre de références avec un match ≥ {SEUIL_MATCH*100:.0f} : {match_count} ({pourcentage_matching:.2f}%)")
print(f"Nombre de références excellentes (≥ 99%) : {excellent_count} ({pourcentage_excellent:.2f}%)\n")

# Optionnel : afficher les références avec match ≥ seuil
print("Références avec un match ≥ seuil :")
print(matches[["ID Référence", "Titre Référence", "Titre Notice", "Score Confiance"]])