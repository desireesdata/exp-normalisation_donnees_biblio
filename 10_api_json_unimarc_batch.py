import pandas as pd
import json
import os
from urllib.parse import quote
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import xml.etree.ElementTree as ET
import time
import random

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ---------------- CONFIG ---------------- #
BATCH_SIZE = 100       # Nombre de lignes à traiter par batch
MAX_THREADS = 5       # Nombre de requêtes parallèles
MAX_RECORDS = 3        # Nombre de notices BNF par titre


output_json = []
existing_files = [f for f in os.listdir('data') 
                  if f.startswith('cc_410_intermediaire_') and f.endswith('.json')]
for f in sorted(existing_files):
    with open(os.path.join('data', f), 'r', encoding='utf-8') as file:
        output_json.extend(json.load(file))

# ---------------- API BNF ---------------- #
def compose_api_request(title:str, max_records:int=3, format="unimarcXchange")->str:
    url = (
        f'https://catalogue.bnf.fr/api/SRU?version=1.2&operation=searchRetrieve'
        f'&query=(bib.title any "{title}")'
        f'&startRecord=1&maximumRecords={max_records}'
        f'&recordSchema={format}'
    )
    return url


def getting_data(url, retries=7, backoff=2):
    for attempt in range(retries):
        try:
            r = requests.get(url, verify=False, timeout=20)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            records = root.findall('.//{http://www.loc.gov/zing/srw/}record')
            return records
        except Exception as e:
            wait = backoff * (2 ** attempt) + random.random()  # exponentiel + petite random pour éviter synchro
            print(f"[Retry {attempt+1}/{retries}] Erreur API: {e} - - Reconnexion dans {wait:.1f}s")
            time.sleep(wait)
    print(f"[Échec définitif] URL: {url}")
    return []

def package_unimarc(records: list[ET.Element])->list[dict]:
    """Parse MARC XML into Python dicts"""
    result = []
    for rec in records:
        title_bnf = ""
        type_document = ""
        sous_titre_bnf = ""
        authors_bnf = []
        publisher_bnf = ""
        lieu_editeur = ""
        date_bnf = ""
        langue = ""
        ark_bnf = ""
        isbn_bnf = ""
        mots_matiere = []

        record_data = rec.find('.//mxc:record', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        if record_data is None:
            continue

        # 200 = titre
        tag_200 = record_data.find('.//mxc:datafield[@tag="200"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        if tag_200 is not None:
            sub_a = tag_200.find('.//mxc:subfield[@code="a"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            sub_b = tag_200.find('.//mxc:subfield[@code="b"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            sub_e = tag_200.find('.//mxc:subfield[@code="e"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            title_bnf = sub_a.text.strip() if sub_a is not None and sub_a.text else ""
            type_document = sub_b.text.strip() if sub_b is not None and sub_b.text else ""
            sous_titre_bnf = sub_e.text.strip() if sub_e is not None and sub_e.text else ""

        # auteurs 700,701,702,710,711
        for author_tag in ['700', '701', '702', '710', '711']:
            for tag in record_data.findall(f'.//mxc:datafield[@tag="{author_tag}"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'}):
                sub_a = tag.find('.//mxc:subfield[@code="a"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
                sub_b = tag.find('.//mxc:subfield[@code="b"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
                if sub_a is not None and sub_a.text:
                    author = sub_a.text.strip()
                    if sub_b is not None and sub_b.text:
                        author += " " + sub_b.text.strip()
                    authors_bnf.append(author)

        # éditeur 210
        tag_210 = record_data.find('.//mxc:datafield[@tag="210"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        if tag_210 is not None:
            sub_a = tag_210.find('.//mxc:subfield[@code="a"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            sub_c = tag_210.find('.//mxc:subfield[@code="c"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            sub_d = tag_210.find('.//mxc:subfield[@code="d"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            lieu_editeur =  sub_a.text.strip() if sub_a is not None and sub_a.text else ""
            publisher_bnf = sub_c.text.strip() if sub_c is not None and sub_c.text else ""
            date_bnf = sub_d.text.strip() if sub_d is not None and sub_d.text else ""
        # fallback: 215$c
        if not date_bnf:
            tag_215 = record_data.find('.//mxc:datafield[@tag="215"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            if tag_215 is not None:
                sub_c = tag_215.find('.//mxc:subfield[@code="c"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
                if sub_c is not None and sub_c.text:
                    date_bnf = sub_c.text.strip()
                
        # langue 101$a
        tag_101 = record_data.find('.//mxc:datafield[@tag="101"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        if tag_101 is not None:
            sub_a = tag_101.find('.//mxc:subfield[@code="a"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            langue = sub_a.text.strip() if sub_a is not None and sub_a.text else ""

        # ARK 003
        tag_003 = record_data.find('.//mxc:controlfield[@tag="003"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        ark_bnf = tag_003.text.strip() if tag_003 is not None and tag_003.text else ""

        # ISBN 010$a
        tag_010 = record_data.find('.//mxc:datafield[@tag="010"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        if tag_010 is not None:
            sub_a = tag_010.find('.//mxc:subfield[@code="a"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
            isbn_bnf = sub_a.text.strip() if sub_a is not None and sub_a.text else ""

        # description matérielle 215
        tag_215 = record_data.find('.//mxc:datafield[@tag="215"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
        description_mat = ""
        if tag_215 is not None:
            parts = []
            for code in ['a','c','d']:
                sub = tag_215.find(f'.//mxc:subfield[@code="{code}"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
                if sub is not None and sub.text:
                    parts.append(sub.text.strip())
            description_mat = "; ".join(parts)

        # matières 6xx
        for tag_6xx in record_data.findall('.//mxc:datafield', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'}):
            tag_code = tag_6xx.attrib.get('tag', '')
            if tag_code.startswith('6'):
                for subcode in ['a','x','y','z']:
                    sub = tag_6xx.find(f'.//mxc:subfield[@code="{subcode}"]', namespaces={'mxc': 'info:lc/xmlns/marcxchange-v2'})
                    if sub is not None and sub.text:
                        mots_matiere.append(sub.text.strip())

        result.append({
            'title_bnf': title_bnf,
            'sous_titre_bnf': sous_titre_bnf,
            'type_du_document': type_document,
            'authors_bnf': '; '.join(authors_bnf),
            'publisher_bnf': publisher_bnf,
            'lieu_editeur': lieu_editeur,
            'phys_description': description_mat,
            'date_bnf': date_bnf,
            'langue': langue,
            'mots_matiere': mots_matiere,
            'ark_bnf': ark_bnf,
            'isbn_bnf': isbn_bnf
        })

    return result

@lru_cache(maxsize=512)
def asking_to_bnf(title):
    if not title or pd.isna(title):
        return []
    url = compose_api_request(quote(title), MAX_RECORDS, "unimarcXchange")
    records = getting_data(url)
    return package_unimarc(records)

# ---------------- Conversion DataFrame -> JSON ---------------- #
def row_to_entry(row):
    try:
        bnf_info = asking_to_bnf(row.titre)
    except Exception as e:
        print(f"[Erreur BNF] id={row.id}, titre={row.titre}: {e}")
        bnf_info = []

    return {
        'reference': {
            'id': str(row.id),
            'cotation': getattr(row, 'cotation', ''),
            'titre': getattr(row, 'titre', ''),
            'date': getattr(row, 'date', ''),
            'auteur': getattr(row, 'auteurs', ''), # checker le bouzin
            'editeur': getattr(row, 'editeurs', ''),
            'lieu_editeur': getattr(row, 'lieux_editeur', ''),
            'description': str(getattr(row, 'description', '')),
        },
        'notices_proches': bnf_info
    }

def save_json(data, filepath):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    print(f"[INFO] JSON sauvegardé: {filepath}")

def process_batch(df_batch):
    results = []
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        futures = {executor.submit(row_to_entry, row): row for row in df_batch.itertuples()}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as e:
                row = futures[future]
                print(f"[Erreur batch] id={row.id}, titre={row.titre}: {e}")
    return results

import os
import json

def create_json_parallel(df):
    # Charger tous les JSON intermédiaires existants
    output_json = []
    existing_files = [f for f in os.listdir('data') 
                      if f.startswith('cc_410_intermediaire_') and f.endswith('.json')]
    
    def extract_start(f):
        parts = f.replace('.json','').split('_')
        return int(parts[-2])
    
    existing_files = sorted(existing_files, key=extract_start)
    
    last_processed = -1
    for f in existing_files:
        start = extract_start(f)
        last_processed = max(last_processed, start + BATCH_SIZE - 1)
        with open(os.path.join('data', f), 'r', encoding='utf-8') as file:
            output_json.extend(json.load(file))
    
    # Reprendre à partir du batch suivant
    start_row = last_processed + 1
    total_rows = len(df)
    
    for start in range(start_row, total_rows, BATCH_SIZE):
        end = min(start + BATCH_SIZE, total_rows)
        print(f"[INFO] Traitement batch {start}-{end-1}")
        df_batch = df.iloc[start:end]
        batch_results = process_batch(df_batch)
        output_json.extend(batch_results)
        save_json(output_json, f'data/cc_410_intermediaire_{start}_{end-1}.json')

    save_json(output_json, f'data/cc_410_final.json')
    return output_json


# ---------------- EXEMPLE D'UTILISATION ---------------- #
if __name__ == "__main__":
    df = pd.read_excel('data/410.xlsx')
    create_json_parallel(df)