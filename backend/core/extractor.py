# =============================================================================
# VICS - EXTRACTEUR DE DONNÉES (Ingestion de PV de Dépouillement)
# =============================================================================
# Ce module lit les fichiers CSV, Excel et PDF des Procès-Verbaux de marché
# et normalise leur contenu en une liste de dictionnaires exploitables par l'API.
#
# FONCTIONNALITÉS CLÉS :
#   - Normalisation des noms de colonnes (gère les variantes terrain)
#   - Nettoyage des montants (FCFA, espaces, textes parasites)
#   - Extraction du nom de la structure et de l'année depuis le nom du fichier
#   - Support PDF multi-pages via pdfplumber
# =============================================================================

import re
import os

import pandas as pd
import pdfplumber
from typing import List, Dict

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardise les noms de colonnes pour effacer les différences entre les fichiers.
    """
    # 1. Mise en majuscule et suppression des espaces inutiles
    df.columns = df.columns.str.upper().str.strip()
    
    # 2. Remplacement des variations de noms
    rename_mapping = {
        # --- Descriptions ---
        'DESCRIPTION - LOT': 'DESCRIPTION',
        'DESCRIPTION /LOT': 'DESCRIPTION',
        'DESCRIPTION/LOT': 'DESCRIPTION',
        'DESIGNATION': 'DESCRIPTION',
        'LIBELLE': 'DESCRIPTION',
        # --- Marques/Distributeurs ---
        'MARQUE': 'MARQUES',
        'DISTRIBUTEUR': 'DISTRIBUTEURS',
        # --- Statut d\'attribution (variantes terrain) ---
        'ATTRIBUTION': 'STATUT_ATTRIBUTION',
        'STATUT': 'STATUT_ATTRIBUTION',
        'STATUT ATTRIBUTION': 'STATUT_ATTRIBUTION',
        'STATUT D\'ATTRIBUTION': 'STATUT_ATTRIBUTION',
        'RESULTAT': 'STATUT_ATTRIBUTION',
        # --- Montants (variantes) ---
        'MONTANT': 'MONTANT SOUMISSION',
        'MONTANT TOTAL': 'MONTANT SOUMISSION',
        'PRIX': 'MONTANT SOUMISSION',
        'MONTANT GLOBAL': 'MONTANT SOUMISSION',
        'MONTANT TTC': 'MONTANT SOUMISSION',
        # --- Autres ---
        'GAMME': 'GAMME',
        'PAILLASSE': 'PAILLASSE'
    }
    df.rename(columns=rename_mapping, inplace=True)
    
    # 3. Suppression des colonnes vides/fantômes (ex: générées par ,,,,,, dans HPD.csv)
    df = df.loc[:, ~df.columns.str.contains('^UNNAMED')]
    
    return df

def clean_amount(val) -> float:
    """
    Extrait uniquement la valeur numérique d'un montant complexe.
    Ex: "3 540 000 FCFA TTC" -> 3540000.0
    Ex: "Pas de soumission" -> 0.0
    """
    if pd.isna(val):
        return 0.0
        
    val_str = str(val).upper().strip()
    
    # Gestion des cas sans offre financière
    if "PAS DE" in val_str or val_str == "-" or val_str == "" or val_str == "NAN":
        return 0.0
        
    # Regex : on ne garde strictement que les chiffres (0-9)
    # On gère aussi les éventuels points ou virgules si présents avant nettoyage
    digits = re.sub(r'[^\d]', '', val_str)
    
    if digits:
        return float(digits)
    return 0.0

def clean_text_values(val):
    """
    Nettoie les valeurs textuelles et uniformise les valeurs manquantes (Null).
    """
    if pd.isna(val):
        return None
        
    val_str = str(val).strip()
    val_upper = val_str.upper()
    
    # Liste noire des termes signifiant "Vide"
    null_keywords = [
        'N/A', 'NON SPECIFIÉ', 'NON SPECIFIE', 'NON SPÉCIFIÉ', 
        'NON SPÉCIFIER', 'DIVERS', 'PAS DE SOUMISSIONNAIRE', 'NAN', 'UNDEFINED'
    ]
    
    if val_upper in null_keywords or val_upper == '':
        return None
        
    return val_str

def extract_structure_from_filename(file_path: str) -> str:
    """
    Extrait le nom de la structure à partir du nom du fichier.
    Logique : Isole la chaîne entre le dernier tiret '-' et l'extension.
    Ex: "_AO DONNEES 2K25.xlsx - ZIGUINCHOR.csv" -> "ZIGUINCHOR"
    """
    filename = os.path.basename(file_path)
    # Suppression de l'extension
    name_no_ext = os.path.splitext(filename)[0]
    
    if '-' in name_no_ext:
        # On prend ce qu'il y a après le dernier tiret
        parts = name_no_ext.split('-')
        structure = parts[-1].strip()
        if structure:
            return structure
            
    return "STRUCTURE INCONNUE"

def extract_year_from_filename(file_path: str) -> int:
    """
    Extrait l'année depuis le nom du fichier. 
    Gère les formats '2025', '2026' mais aussi '2K25'.
    """
    filename = os.path.basename(file_path).upper()
    
    # Recherche un format type 2025, 2026 ou 2K25, 2K26
    match = re.search(r'(20\d{2}|2K\d{2})', filename)
    
    if match:
        annee_str = match.group(1)
        if annee_str.startswith('2K'):
            return int(annee_str.replace('2K', '20')) # Transforme "2K25" en 2025
        return int(annee_str)
        
    return 2025 # Valeur par défaut

def process_tender_file(file_path: str) -> List[Dict]:
    """
    Script complet d'ingestion.
    Supporte CSV et Excel via Pandas.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == '.csv':
            df = pd.read_csv(file_path, dtype=str)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, dtype=str)
        elif ext == '.pdf':
            # Extract tables from PDF more robustly
            data = []
            headers = None
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    table = page.extract_table()
                    if not table or len(table) < 1:
                        continue
                        
                    # 1. Capture du premier Header
                    if headers is None:
                        headers = table[0]
                        rows = table[1:]
                    else:
                        # Si l'en-tête est répété magiquement par le PDF (ex: nouvelle page)
                        if table[0] == headers:
                            rows = table[1:]
                        else:
                            rows = table
                            
                    # Nettoyage des colonnes (évite les bugs avec None générés par pdfplumber)
                    clean_headers = [str(h).strip().upper() if h else f"UNNAMED_{i}" for i, h in enumerate(headers)]
                    
                    # 2. Filtrage Strict (On ne garde que les lignes qui matchent le format)
                    valid_rows = [r for r in rows if r and len(r) == len(clean_headers)]
                    
                    if valid_rows:
                        df_page = pd.DataFrame(valid_rows, columns=clean_headers)
                        data.append(df_page)
            
            if not data:
                return []
            df = pd.concat(data, ignore_index=True)
        else:
            return []
    except Exception as e:
        print(f"Erreur de lecture du fichier {file_path}: {e}")
        return []

    # 1. Extraction du Contexte (Structure + Année)
    df['STRUCTURE'] = extract_structure_from_filename(file_path)
    df['ANNEE'] = extract_year_from_filename(file_path)
    
    # 2. Normalisation et Nettoyage
    df = normalize_columns(df)
    
    if 'MONTANT SOUMISSION' in df.columns:
        df['MONTANT_NUMERIQUE'] = df['MONTANT SOUMISSION'].apply(clean_amount)
    
    for col in df.columns:
        # On ne nettoie pas les colonnes numériques qu'on vient de créer
        if col not in ['MONTANT_NUMERIQUE', 'ANNEE']:
            df[col] = df[col].apply(clean_text_values)
            
    # Remplacement des NaN par None (SQLAlchemy friendly)
    df = df.where(pd.notnull(df), None)
    
    return df.to_dict(orient='records')
