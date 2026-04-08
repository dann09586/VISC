# =============================================================================
# VICS - MOTEUR PRÉDICTIF INTELLIGENT (Calendrier de Chasse)
# =============================================================================
# Ce module analyse l'historique des attributions pour générer un calendrier
# de chasse proactif : quels équipements vont arriver à renouvellement ?
# Quelle est notre posture (Rétention vs Conquête) sur chaque opportunité ?
#
# FONCTIONNEMENT DU MOTEUR INTELLIGENT :
# Au lieu d'utiliser uniquement des cycles de vie théoriques figés (ex: 7 ans
# pour un Scanner), le moteur calcule d'abord les cycles RÉELS observés dans
# l'historique de ventes. Si un hôpital renouvelle ses échographes tous les 4 ans
# en pratique, c'est ce chiffre qui sera utilisé plutôt que le cycle par défaut.
#
# PRIORITÉ DE CALCUL (ordre décroissant) :
#   1. Override manuel du consultant (Intelligence de Terrain)
#   2. Cycle empirique calculé depuis l'historique BD
#   3. Cycle théorique métier (règle business par défaut)
# =============================================================================

from typing import List, Dict
from datetime import datetime
from .. import models


# --- CYCLES DE VIE THÉORIQUES PAR CATÉGORIE ---
# Utilisés comme valeurs de repli si aucune donnée historique n'est disponible.
LIFECYCLE_RULES = {
    "IMAGERIE_LOURDE": 7,  # Scanner, IRM (investissement lourd, amortissement long)
    "IMAGERIE_LEGERE": 5,  # Échographe, Radio mobile
    "LAB_AUTOMATE":    5,  # Automate de biochimie, hémostase, hématologie
    "REACTIFS":        1,  # Marchés annuels de consommables (OpEx récurrent)
}

# --- IDENTIFICATION DE NOTRE SOCIÉTÉ ---
# Liste de mots-clés permettant de reconnaître nos propres soumissions dans les PV.
# ⚠️ À adapter avec le nom réel de la société utilisatrice de VICS.
OUR_COMPANY_KEYWORDS = ["VICS", "MES PROJETS", "DANN", "SOCIETE"]


def identify_category_and_cycle(produit: models.Produit) -> tuple:
    """
    Identifie la catégorie stratégique d'un produit et son cycle de vie théorique.

    Analyse la famille, la gamme et la description du produit pour le
    classer parmi : CapEx_LOURD, CapEx_LEGER, CapEx_LAB, OpEx_RECURRENT.

    Args:
        produit: Instance du modèle Produit.

    Returns:
        Tuple (catégorie: str, cycle_en_années: int)
    """
    famille  = (produit.famille or "EQUIPEMENT").upper()
    gamme    = (produit.gamme or "DIVERS").upper()
    desc     = (produit.description_lot or "").upper()

    # OpEx : Réactifs & Consommables → renouvellement annuel
    if famille in ["REAGENT", "CONSUMABLE", "REACTIFS", "REACTIF"]:
        return "OpEx_RECURRENT", LIFECYCLE_RULES["REACTIFS"]

    # CapEx Lourd : Imagerie lourde (Scanner, IRM) → cycle de 7 ans
    if gamme in ["SCANNER", "IRM"] or any(k in desc for k in ["SCANNER", "IRM", "RESONANCE"]):
        return "CapEx_LOURD", LIFECYCLE_RULES["IMAGERIE_LOURDE"]

    # CapEx Léger : Imagerie légère (Échographe, Radio) → cycle de 5 ans
    if gamme == "ECHOGRAPHIE" or any(k in desc for k in ["ECHOGRAPHE", "ULTRASON"]):
        return "CapEx_LEGER", LIFECYCLE_RULES["IMAGERIE_LEGERE"]

    # CapEx Labo : Automates de biologie → cycle de 5 ans
    if famille == "EQUIPEMENT" and gamme in ["BIOCHIMIE", "HEMATOLOGIE", "IMMUNOLOGIE", "HEMOSTASE"]:
        return "CapEx_LAB", LIFECYCLE_RULES["LAB_AUTOMATE"]

    # Valeur par défaut : équipement médical standard (5 ans)
    return "EQUIPEMENT_DIVERS", 5


def is_our_company(dist_name: str) -> bool:
    """
    Détermine si le distributeur désigné est notre propre société.
    Utilisé pour calculer la posture : RETENTION (nous gagnons) vs CONQUETE (concurrent).
    """
    if not dist_name:
        return False
    return any(keyword in dist_name.upper() for keyword in OUR_COMPANY_KEYWORDS)


def get_hunting_opportunities(soumissions: List[models.Soumission]) -> List[Dict]:
    """
    Point d'entrée principal du moteur prédictif.
    Analyse un ensemble de soumissions attribuées et retourne une liste
    d'opportunités commerciales classées par urgence.

    ALGORITHME EN 2 PASSES :
    - Passe 1 → Calcul des cycles empiriques réels par (institution + gamme)
        On analyse l'historique des achats successifs pour calculer la durée
        moyenne réelle entre deux renouvellements (si assez de données existent).
    - Passe 2 → Génération des opportunités
        Pour chaque équipement attribué, on détermine l'année de renouvellement
        probable et on génère la fiche d'opportunité (posture, urgence, etc.).

    Args:
        soumissions: Liste des soumissions (filtrées par le RBAC en amont).

    Returns:
        Liste de dictionnaires représentant les opportunités, triée par échéance.
    """
    opportunites   = []
    annee_courante = datetime.now().year

    # =========================================================================
    # PASSE 1 : CALCUL DES CYCLES EMPIRIQUES RÉELS
    # =========================================================================
    # On regroupe les années d'achat par (institution + gamme) pour mesurer
    # la durée réelle entre deux acquisitions successives.

    historique_par_inst_gamme: Dict[tuple, List[int]] = {}

    for s in soumissions:
        # On ne travaille que sur les équipements effectivement attribués
        if not s.attribution or "Attribué" not in s.attribution:
            continue

        gamme  = (s.produit.gamme or "DIVERS").upper()
        cle    = (s.appel_offre.institution_id, gamme)

        if cle not in historique_par_inst_gamme:
            historique_par_inst_gamme[cle] = []
        historique_par_inst_gamme[cle].append(s.appel_offre.annee)

    # Calcul des intervalles inter-achats pour chaque gamme
    ecarts_par_gamme: Dict[str, List[int]] = {}

    for (_, gamme), annees in historique_par_inst_gamme.items():
        if len(annees) > 1:
            annees_triees = sorted(annees)
            for i in range(1, len(annees_triees)):
                ecart = annees_triees[i] - annees_triees[i - 1]
                # On ignore les achats la même année (même marché, plusieurs lots)
                if ecart > 0:
                    ecarts_par_gamme.setdefault(gamme, []).append(ecart)

    # Calcul de la moyenne par gamme → cycle empirique
    cycles_dynamiques: Dict[str, int] = {
        gamme: int(round(sum(ecarts) / len(ecarts)))
        for gamme, ecarts in ecarts_par_gamme.items()
        if ecarts
    }

    # =========================================================================
    # PASSE 2 : GÉNÉRATION DES OPPORTUNITÉS
    # =========================================================================
    for s in soumissions:
        if not s.attribution or "Attribué" not in s.attribution:
            continue

        # Détermination du cycle à utiliser (empirique > théorique)
        categorie, cycle_theorique = identify_category_and_cycle(s.produit)
        gamme_str = (s.produit.gamme or "DIVERS").upper()
        cycle     = cycles_dynamiques.get(gamme_str, cycle_theorique)

        annee_achat = s.appel_offre.annee

        # Calcul de l'année de renouvellement prévue
        # Priorité absolue : override manuel du consultant (Intelligence de Terrain)
        if s.annee_previsionnelle:
            annee_renouvellement = s.annee_previsionnelle
        else:
            annee_renouvellement = annee_achat + cycle

        # On exclut les opportunités déjà passées
        if annee_renouvellement < annee_courante:
            continue

        # Classification de la posture commerciale
        posture = "RETENTION" if is_our_company(s.distributeur.nom) else "CONQUETE"

        # Niveau d'urgence : HIGH si le renouvellement est dans moins de 2 ans
        urgence = "HIGH" if (annee_renouvellement - annee_courante) <= 1 else "LOW"

        opportunites.append({
            "id":                   s.id,
            "institution":          s.appel_offre.institution.nom,
            "institution_id":       s.appel_offre.institution_id,
            "produit_nom":          f"{s.produit.famille or ''} - {s.produit.description_lot or ''}",
            "distributeur_actuel":  s.distributeur.nom,
            "annee_achat":          annee_achat,
            "annee_renouvellement": annee_renouvellement,
            "categorie":            categorie,
            "posture":              posture,
            "urgency":              urgence,
            "note_terrain":         s.note_terrain,
        })

    # Tri par ordre d'urgence (les plus proches d'abord)
    opportunites.sort(key=lambda x: x["annee_renouvellement"])
    return opportunites
