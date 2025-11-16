import json
import re
from fuzzywuzzy import fuzz
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side

# Styles pour les cellules
vert_clair = PatternFill(start_color="FF90EE90", end_color="FF90EE90", fill_type="solid")
jaune = PatternFill(start_color="FFFFEE8C", end_color="FFFFEE8C", fill_type="solid")
bordure_noire = Border(left=Side(style='double', color="000000"))

# Charger les données depuis le fichier JSON
with open('data/cc_410_final_enrichi.json', 'r', encoding='utf-8') as fichier:
    data = json.load(fichier)

# Fonction pour extraire une année valide
def extraire_annee(date_str):
    if not date_str:
        return None
    match = re.search(r'\b\d{4}\b', date_str)
    if match:
        return int(match.group())
    match = re.search(r'\b\d{3}\b', date_str)
    if match:
        return int(match.group()) * 10
    return None

# Fonction pour comparer les dates avec tolérance
def comparer_dates(date1, date2, tolerance=1):
    annee1 = extraire_annee(date1)
    annee2 = extraire_annee(date2)
    if annee1 is None or annee2 is None:
        return None
    return abs(annee1 - annee2) <= tolerance

# Fonction pour calculer le score des titres
def calculer_score_titre(titre_reference, titre_notice):
    token_score = fuzz.token_set_ratio(titre_reference, titre_notice)
    ratio_score = fuzz.ratio(titre_reference, titre_notice)
    return 0.7 * token_score + 0.3 * ratio_score

# Fonction pour calculer le score des auteurs
def calculer_score_auteur(auteur_reference, auteurs_notice):
    if not auteur_reference or not auteurs_notice:
        return 0  # Si un des auteurs est vide, le score est 0
    return fuzz.token_set_ratio(auteur_reference, auteurs_notice)

# Fonction pour calculer le score final
def calculer_score_final(score_titre, score_auteur, date_match):
    # Poids : 0.6 pour le titre, 0.2 pour l'auteur, 0.2 pour la date
    if date_match is None:
        return 0.8 * score_titre + 0.2 * score_auteur  # On ignore la date si non comparable
    else:
        score_date = 100 if date_match else 0
        return 0.6 * score_titre + 0.2 * score_auteur + 0.2 * score_date

# Créer un nouveau classeur Excel
wb = Workbook()
ws = wb.active

# Définir les en-têtes des colonnes
en_tetes = [
    "ID Référence", "Titre Référence", "Date Référence", "Auteur Référence",
    "Éditeur Référence", "Lieu Éditeur Référence", "Description Référence",
    "Titre Notice", "Sous-titre Notice", "Date Notice", "Auteurs Notice",
    "Éditeur Notice", "Lieu Éditeur Notice", "Score Final",
]
ws.append(en_tetes)

# Appliquer un style gras aux en-têtes
for cell in ws[1]:
    cell.font = Font(bold=True)

# Préparer les données pour Excel
for item in data:
    reference = item["reference"]
    notices_proches = item["notices_proches"]

    # Initialiser une ligne pour la référence
    ligne = [
        reference["id"],
        reference["titre"],
        reference.get("date", ""),
        reference.get("auteur", ""),
        reference.get("editeur", ""),
        reference.get("lieu_editeur", ""),
        reference.get("description", ""),
    ]

    # Trouver la notice proche avec le score final le plus élevé
    meilleure_notice = None
    meilleur_score = 0

    for notice in notices_proches:
        titre_notice = notice["title_bnf"]
        if "sous_titre_bnf" in notice and notice["sous_titre_bnf"]:
            titre_notice += " " + notice["sous_titre_bnf"]

        # Calculer les scores
        score_titre = calculer_score_titre(reference["titre"], titre_notice)
        score_auteur = calculer_score_auteur(reference.get("auteur", ""), notice.get("authors_bnf", ""))
        date_notice = notice.get("date_bnf", "")
        date_match = comparer_dates(reference.get("date", ""), date_notice, tolerance=1)
        score_final = calculer_score_final(score_titre, score_auteur, date_match)

        if score_final > meilleur_score:
            meilleur_score = score_final
            meilleure_notice = notice

    # Ajouter les données de la meilleure notice (si score ≥ 80)
    if meilleure_notice and meilleur_score >= 870:
        ligne.extend([
            meilleure_notice.get("title_bnf", ""),
            meilleure_notice.get("sous_titre_bnf", ""),
            meilleure_notice.get("date_bnf", ""),
            meilleure_notice.get("authors_bnf", ""),
            meilleure_notice.get("publisher_bnf", ""),
            meilleure_notice.get("lieu_editeur", ""),
            f"{meilleur_score:.1f}",
        ])
    else:
        # Sinon, laisser les colonnes vides
        ligne.extend(["", "", "", "", "", "", ""])

    ws.append(ligne)

    # Appliquer une couleur de fond en fonction du score
    if meilleur_score >= 90:
        for cell in ws[ws.max_row]:
            cell.fill = vert_clair
    elif 70 <= meilleur_score < 90:
        for cell in ws[ws.max_row]:
            cell.fill = jaune

# Appliquer une bordure aux colonnes des notices
for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=8, max_col=8):
    for cell in row:
        cell.border = bordure_noire

# Sauvegarder le fichier Excel
wb.save("data/meilleures_notices_matches_2.xlsx")
print("Fichier Excel généré : meilleures_notices_matches.xlsx")
