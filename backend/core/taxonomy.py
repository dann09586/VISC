# =============================================================================
# VICS - MOTEUR TAXONOMIQUE (Classification Intelligente NLP)
# =============================================================================
# Ce module est responsable de l'analyse sémantique des descriptions brutes
# issues des Procès-Verbaux de dépouillement pour les classer automatiquement
# dans la hiérarchie officielle VICS (BU > Gamme > Famille).
#
# TECHNOLOGIE : Utilise TheFuzz (Levenshtein Token Set Ratio) pour une tolérance
# aux fautes d'orthographe, abréviations et variantes linguistiques.
# Exemple : "SCN 128 coupes" → GAMME: SCANNER | BU: IMAGERIE
# =============================================================================

from typing import Dict, Optional
from thefuzz import fuzz


# --- HIÉRARCHIE OFFICIELLE VICS ---
# Structure organisationnelle : BU (Business Unit) → Liste des Gammes associées.
TAXONOMY = {
    "BIOMED":    ["BIOCHIMIE", "HEMATOLOGIE", "IMMUNOLOGIE", "HEMOSTASE", "MICROBIOLOGIE", "ELECTROPHORESE"],
    "IMAGERIE":  ["SCANNER", "IRM", "ECHOGRAPHIE", "RADIO MOBILE", "MAMMOGRAPHIE", "DENTAIRE"],
    "CHIRURGIE": ["BLOC OPERATOIRE", "INSTRUMENTATION", "CONSOMMABLES BLOC", "MOBILIER MEDICAL"],
}

# --- MAPPING GAMME → FAMILLE ---
# Indique si une gamme appartient à la catégorie CapEx (équipement lourd)
# ou OpEx (réactifs / consommables). Non exhaustif : tout ce qui n'est pas
# "Réactif" ou "Consommable" est considéré comme "EQUIPEMENT" par défaut.
GAMME_FAMILLE_MAP = {
    "BIOCHIMIE":  "EQUIPEMENT",
    "HEMATOLOGIE": "EQUIPEMENT",
    "SCANNER":    "EQUIPEMENT",
    "IRM":        "EQUIPEMENT",
    "ECHOGRAPHIE": "EQUIPEMENT",
}

# --- BASE DE CONNAISSANCES (Mots-clés de classification) ---
# Clés utilisées par le moteur NLP pour déduire la Gamme et la Famille.
# Supporte les abréviations, noms commerciaux et termes techniques courants.
KEYWORDS_MAPPING = {
    "GAMME": {
        "BIOCHIMIE":   ["BIOCH", "CHIMIE", "COBAS", "AU480", "ARCHITECT"],
        "HEMATOLOGIE": ["HEMATO", "NUMERATION", "SYSMEX", "MINDRAY", "BC-"],
        "IMMUNOLOGIE": ["IMMUNO", "ELISA", "VIDAS", "LIAISON"],
        "SCANNER":     ["SCAN", "TDM", "AQUILION", "REVOLUTION"],
        "ECHOGRAPHIE": ["ECHO", "VOLUSON", "AFFINITI", "SONO"],
        "CHIRURGIE":   ["BISTOURI", "BLOC", "OPER", "SUTURE"],
    },
    "FAMILLE": {
        "REAGENT":    ["REAC", "KIT", "TEST", "RECH", "LAME"],
        "CONSUMABLE": ["GAUZE", "GANT", "SERINGUE", "AIGUILLE", "FIL"],
        "EQUIPEMENT": ["AUTOMATE", "SYSTEM", "MACHINE", "UNIT", "TOWER"],
    },
}

# Seuil de confiance NLP (en %). En dessous, le résultat est ignoré.
NLP_CONFIDENCE_THRESHOLD = 75


def suggest_taxonomy(description: str) -> Dict[str, Optional[str]]:
    """
    Analyse une description brute via NLP pour suggérer la BU, la Gamme et la Famille.

    Algorithme :
    1. Pour chaque mot-clé connu, calcule un score de similarité (0–100).
       - Si le mot-clé est contenu exactement : score = 100 (match parfait).
       - Sinon : on utilise `fuzz.token_set_ratio` (Levenshtein partiel).
    2. La gamme et la famille retenues sont celles avec le meilleur score
       dépassant le seuil de confiance (NLP_CONFIDENCE_THRESHOLD).
    3. La BU est déduite de la gamme via la taxonomie officielle.

    Args:
        description: Libellé brut extrait du PV (peut contenir des fautes).

    Returns:
        Dictionnaire avec les clés "bu", "gamme" et "famille".
    """
    desc = str(description).upper()

    # Valeurs par défaut (si aucun match satisfaisant n'est trouvé)
    suggestion = {"bu": None, "gamme": None, "famille": "EQUIPEMENT"}

    # --- ÉTAPE 1 : Détection de la Gamme ---
    best_gamme = None
    best_score_gamme = 0

    for gamme, mots_cles in KEYWORDS_MAPPING["GAMME"].items():
        for mc in mots_cles:
            # Match exact prioritaire
            score = 100 if mc in desc else fuzz.token_set_ratio(mc, desc)
            if score > best_score_gamme and score >= NLP_CONFIDENCE_THRESHOLD:
                best_score_gamme = score
                best_gamme = gamme

    if best_gamme:
        suggestion["gamme"] = best_gamme

    # --- ÉTAPE 2 : Déduction de la BU depuis la Gamme ---
    if suggestion["gamme"]:
        for bu, gammes_bu in TAXONOMY.items():
            if suggestion["gamme"] in gammes_bu:
                suggestion["bu"] = bu
                break

    # --- ÉTAPE 3 : Détection de la Famille (CapEx vs OpEx) ---
    best_famille = "EQUIPEMENT"
    best_score_famille = 0

    for famille, mots_cles in KEYWORDS_MAPPING["FAMILLE"].items():
        for mc in mots_cles:
            score = 100 if mc in desc else fuzz.token_set_ratio(mc, desc)
            if score > best_score_famille and score >= NLP_CONFIDENCE_THRESHOLD:
                best_score_famille = score
                best_famille = famille

    # On ne surcharge la valeur par défaut que si on a trouvé un match
    if best_score_famille > 0:
        suggestion["famille"] = best_famille

    return suggestion
