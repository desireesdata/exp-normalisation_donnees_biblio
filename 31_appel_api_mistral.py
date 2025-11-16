import os
import sys
import json
import time
import random
from typing import List
from dotenv import load_dotenv
from mistralai import Mistral
from pydantic import BaseModel, Field

# --- Chemins de base ---
script_dir = os.path.dirname(__file__)
project_root = script_dir  # adapte si besoin

sys.path.insert(0, project_root)

# --- ENV / API ---
load_dotenv()
api_key = os.getenv("API_KEY")
if not api_key:
    raise ValueError("La clé API est introuvable. Assure-toi qu'elle est dans le fichier .env")

# model = "ministral-8b-latest"
# model = "mistral-large-latest"
# model = "magistral-small-latest"
model = "magistral-medium-latest"
client = Mistral(api_key=api_key)

# --- Fichiers d'entrée / sortie ---
INPUT_JSON = os.path.join(project_root, "titres_full_caps.json")
EXISTING_JSON = os.path.join(project_root, "titres_normalises_llm__XXX.json")           # ancien fichier à préserver
OUTPUT_JSON = os.path.join(project_root, "titres_normalises_llm_merged_large.json")      # nouveau fichier fusionné

BATCH_SIZE = 25  # nb de titres par requête API


# --- Prompt ---
PROMPT = """
Tu es chargé de corriger la casse de titres bibliographiques en français.

TÂCHE :
- Tu reçois une liste d'entrées avec un identifiant de référence et un titre généralement en MAJUSCULES.
- Pour chaque élément, tu dois produire une version du titre avec la casse correcte, SANS reformuler et SANS corriger le contenu.
- Tu ne dois JAMAIS ajouter, supprimer ou remplacer des mots.
- Tu ne modifies que les majuscules/minuscules.

RÈGLES DE CASSE :
- La première lettre du titre doit être en majuscule.
- Les noms propres (personnes, lieux, institutions, etc.) doivent être en majuscule initiale.
- Les acronymes connus (ex : CNRS, ONU, IA, UE, OMS…) restent entièrement en majuscules.
- Les mots outils (articles, prépositions, conjonctions) restent en minuscules sauf s’ils commencent le titre ou suivent une ponctuation forte.
- Ne corrige pas l’orthographe, même si tu vois une faute : tu dois la conserver telle quelle.
- Note que nous sommes dans le contexte géographique de la Seine-et-Marne. Il y peut donc y avoir des noms propres spécifiques à la région.

FORMAT LOGIQUE :
- Pour chaque entrée, garde exactement le même texte, le même ordre de mots et la même ponctuation.
- Seules les majuscules/minuscules peuvent changer.
"""


# --- Modèles de sorties structurées ---

class TitreNormalise(BaseModel):
    id_reference: str = Field(..., description="Identifiant de la référence, identique à l'entrée")
    titre_original: str = Field(..., description="Titre original en entrée, sans modification")
    titre_normalise: str = Field(..., description="Titre avec casse corrigée uniquement")


class BatchTitresNormalises(BaseModel):
    titres: List[TitreNormalise] = Field(..., description="Liste des titres normalisés")


def normalise_batch(entries_batch: List[dict]) -> List[TitreNormalise]:
    """
    Appelle l'API Mistral pour une liste d'entrées (batch).
    Chaque entrée doit contenir au moins 'id_reference' et 'titre'.
    """
    # On prépare des données compactes pour le LLM
    data_for_model = [
        {
            "id_reference": str(e.get("id_reference", "")),
            "titre": e.get("titre", "")
        }
        for e in entries_batch
    ]

    # Gestion des retries en cas de 429
    max_retries = 7
    base_delay = 4.0

    for attempt in range(max_retries):
        try:
            resp = client.chat.parse(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": PROMPT.strip(),
                    },
                    {
                        "role": "user",
                        "content": (
                            "Voici une liste d'entrées à traiter.\n"
                            "Pour chacune, produis un objet TitreNormalise.\n\n"
                            f"{json.dumps(data_for_model, ensure_ascii=False)}"
                        ),
                    },
                ],
                response_format=BatchTitresNormalises,
                temperature=0,
            )

            parsed_dict = json.loads(resp.choices[0].message.content)
            batch = BatchTitresNormalises(**parsed_dict)
            return batch.titres

        except Exception as e:
            msg = str(e)
            if "Status 429" in msg or "rate limit" in msg.lower():
                wait = base_delay * (2 ** attempt) + random.uniform(0, 1.0)
                print(f"429 (rate limit) sur batch, tentative {attempt+1}/{max_retries}, "
                      f"attente {wait:.1f}s...")
                time.sleep(wait)
                continue

            print(f"ERREUR non gérée sur batch : {e}")
            raise

    raise RuntimeError(f"Impossible de normaliser un batch après {max_retries} tentatives (429 répétés).")


def main():
    # 1. Charger la liste complète des titres à traiter
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        all_entries: List[dict] = json.load(f)

    # 2. Charger les résultats déjà existants (si le fichier existe)
    existing_results: List[dict] = []
    already_done_ids = set()

    if os.path.exists(EXISTING_JSON):
        with open(EXISTING_JSON, "r", encoding="utf-8") as f:
            existing_results = json.load(f)
        # on part du principe que chaque entrée a id_reference
        for r in existing_results:
            already_done_ids.add(str(r.get("id_reference", "")))

        print(f"{len(existing_results)} résultats déjà présents dans {EXISTING_JSON}.")
    else:
        print("Aucun fichier de résultats existant trouvé, on part de zéro.")

    # 3. Filtrer les entrées à traiter (celles qui ne sont pas encore normalisées)
    remaining_entries = [
        e for e in all_entries
        if str(e.get("id_reference", "")) not in already_done_ids
    ]

    print(f"{len(all_entries)} entrées au total.")
    print(f"{len(remaining_entries)} entrées à traiter (non présentes dans {EXISTING_JSON}).")

    new_results: List[dict] = []

    # 4. Traitement batch
    total_batches = (len(remaining_entries) + BATCH_SIZE - 1) // BATCH_SIZE

    for batch_idx in range(total_batches):
        start = batch_idx * BATCH_SIZE
        end = start + BATCH_SIZE
        batch_entries = remaining_entries[start:end]

        if not batch_entries:
            continue

        print(f"\nBatch {batch_idx+1}/{total_batches} – {len(batch_entries)} entrées")

        try:
            titres_norm = normalise_batch(batch_entries)
            for t in titres_norm:
                new_results.append(t.model_dump())
                print(f"  OK - {t.id_reference}")
        except Exception as e:
            print(f"  ERREUR sur le batch {batch_idx+1}: {e}")

        # petite pause entre les batchs pour ne pas être agressif
        time.sleep(2.1)

    # 5. Fusion : anciens résultats + nouveaux
    merged_results = existing_results + new_results

    # 6. Écriture dans un nouveau JSON (on ne touche pas à EXISTING_JSON)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(merged_results, f, ensure_ascii=False, indent=2)

    print(f"\nTerminé. {len(merged_results)} titres normalisés écrits dans {OUTPUT_JSON}.")
    print(f"(Les anciens résultats restent dans {EXISTING_JSON}.)")


if __name__ == "__main__":
    main()
