# =============================================================================
# VICS - ROUTES API : INDICATEURS CLÉS DE PERFORMANCE (KPIs)
# =============================================================================
# Ce module expose les routes FastAPI utilisées par le tableau de bord VICS.
# Toutes les routes sont protégées par JWT et intègrent le cloisonnement RBAC :
# un "consultant" ne voit que les données de son territoire de vente assigné.
#
# ROUTES DISPONIBLES :
#   GET /api/kpis/filters         → Options de filtrage disponibles (en cascade)
#   GET /api/kpis/total-ca        → Chiffre d'Affaires total + tendance YoY
#   GET /api/kpis/market-share    → Parts de marché par distributeur
#   GET /api/kpis/success-rate    → Taux de succès par famille de produits
#   GET /api/kpis/hunting-calendar → Calendrier de chasse prédictif
# =============================================================================

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..core import predictive_engine
from .auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/kpis",
    tags=["KPIs & Analytique"]
)


# =============================================================================
# UTILITAIRE : FILTRE DYNAMIQUE AVEC RBAC
# =============================================================================

def apply_filters(query, filters: dict, current_user: models.User = None):
    """
    Applique les filtres BI sur une requête SQLAlchemy et enforce le RBAC.

    Le cloisonnement fonctionne ainsi :
    - Rôle "admin"      → accès toutes institutions, tous filtres.
    - Rôle "consultant" → restreint aux institutions de son territoire de vente.

    Les filtres supplémentaires (année, gamme, paillasse, famille) sont ensuite
    appliqués par-dessus cette restriction de territoire.

    Args:
        query:        Requête SQLAlchemy en cours de construction.
        filters:      Dictionnaire des filtres BI (institution_id, annee, gamme, etc.).
        current_user: Utilisateur connecté (injecté par JWT).

    Returns:
        La requête modifiée.
    """
    # Cloisonnement RBAC : limiter les données au territoire du consultant
    if current_user and current_user.role == "consultant":
        ids_autorises = [inst.id for inst in current_user.institutions]
        query = query.filter(models.AppelOffre.institution_id.in_(ids_autorises))

    # Application des filtres BI classiques
    if filters.get("institution_id"):
        query = query.filter(models.AppelOffre.institution_id == filters["institution_id"])
    if filters.get("annee"):
        query = query.filter(models.AppelOffre.annee == filters["annee"])
    if filters.get("gamme"):
        query = query.filter(models.Produit.gamme == filters["gamme"])
    if filters.get("paillasse"):
        query = query.filter(models.Produit.paillasse == filters["paillasse"])
    if filters.get("famille"):
        query = query.filter(models.Produit.famille == filters["famille"])

    return query


# =============================================================================
# ROUTE : OPTIONS DE FILTRAGE EN CASCADE
# =============================================================================

@router.get("/filters", response_model=schemas.FilterOptions)
def get_filter_options(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    institution_id: Optional[int] = Query(None),
    annee:          Optional[int] = Query(None),
    gamme:          Optional[str] = Query(None),
    paillasse:      Optional[str] = Query(None),
    famille:        Optional[str] = Query(None),
):
    """
    Retourne les valeurs disponibles pour chaque filtre BI, en cascade.
    Le filtrage en cascade signifie que chaque dropdown exclut son propre filtre
    pour permettre à l'utilisateur de changer de sélection sans bloquer l'interface.
    """
    filtres_actifs = {
        "institution_id": institution_id,
        "annee": annee, "gamme": gamme,
        "paillasse": paillasse, "famille": famille,
    }

    def get_valeurs_distinctes(colonne, nom_filtre: str) -> list:
        """Récupère les valeurs distinctes d'une colonne, en excluant son propre filtre."""
        try:
            # On exclut le filtre de la colonne elle-même (filtrage en cascade)
            filtres_temp = {k: v for k, v in filtres_actifs.items() if k != nom_filtre}

            # On part des Soumissions pour ne travailler que sur des données réelles
            q = db.query(colonne).distinct().select_from(models.Soumission)
            q = q.join(models.AppelOffre, models.Soumission.appel_offre_id == models.AppelOffre.id)
            q = q.join(models.Produit,    models.Soumission.produit_id == models.Produit.id)
            q = apply_filters(q, filtres_temp, current_user)
            return [str(r[0]) for r in q.all() if r[0]]
        except Exception as e:
            logger.error(f"Erreur filtrage [{nom_filtre}] : {e}")
            return []

    try:
        # Liste des institutions : filtrée par RBAC pour les consultants
        if current_user.role == "consultant":
            institutions = current_user.institutions
        else:
            institutions = db.query(models.InstitutionPublique).all()

        # Récupération des options pour chaque dimension de filtre
        gammes    = get_valeurs_distinctes(models.Produit.gamme,    "gamme")
        paillasses = get_valeurs_distinctes(models.Produit.paillasse, "paillasse")
        familles  = get_valeurs_distinctes(models.Produit.famille,  "famille")
        annees_str = get_valeurs_distinctes(models.AppelOffre.annee, "annee")

        # Conversion des années (toujours des entiers)
        annees = (
            [int(a) for a in annees_str] if annees_str
            else [a[0] for a in db.query(models.AppelOffre.annee).distinct().all() if a[0]]
        )

        # Filet de sécurité : si tout est vide, on renvoie les valeurs globales
        if not gammes and not paillasses and not familles:
            gammes     = [g[0] for g in db.query(models.Produit.gamme).distinct().all() if g[0]]
            paillasses = [p[0] for p in db.query(models.Produit.paillasse).distinct().all() if p[0]]
            familles   = [f[0] for f in db.query(models.Produit.famille).distinct().all() if f[0]]

        return {
            "institutions": institutions,
            "gammes":       sorted(set(gammes)),
            "paillasses":   sorted(set(paillasses)),
            "familles":     sorted(set(familles)),
            "annees":       sorted(set(annees), reverse=True),
        }

    except Exception as e:
        # En cas d'erreur grave, on renvoie les valeurs brutes sans filtrage
        logger.error(f"Erreur critique dans /filters : {e}")
        return {
            "institutions": db.query(models.InstitutionPublique).all(),
            "gammes":     [g[0] for g in db.query(models.Produit.gamme).distinct().all() if g[0]],
            "paillasses": [p[0] for p in db.query(models.Produit.paillasse).distinct().all() if p[0]],
            "familles":   [f[0] for f in db.query(models.Produit.famille).distinct().all() if f[0]],
            "annees":     sorted(
                [a[0] for a in db.query(models.AppelOffre.annee).distinct().all() if a[0]],
                reverse=True
            ),
        }


# =============================================================================
# ROUTE : CHIFFRE D'AFFAIRES TOTAL + TENDANCE ANNUELLE (YoY)
# =============================================================================

@router.get("/total-ca", response_model=schemas.KPITotalCABase)
def get_total_ca(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    institution_id: Optional[int] = Query(None),
    annee:          Optional[int] = Query(None),
    gamme:          Optional[str] = Query(None),
    paillasse:      Optional[str] = Query(None),
    famille:        Optional[str] = Query(None),
):
    """
    Calcule le Chiffre d'Affaires total selon les filtres actifs
    et retourne la tendance d'évolution par rapport à l'année N-1 (YoY).

    Logique YoY :
    - Si un filtre "annee" est actif, on compare cette année à l'année précédente.
    - Sinon, on détermine automatiquement la dernière année disponible dans les données.
    """
    filtres = {
        "institution_id": institution_id, "annee": annee,
        "gamme": gamme, "paillasse": paillasse, "famille": famille,
    }

    # CA total (périmètre filtré)
    q_total = db.query(func.sum(models.Soumission.montant)).join(models.AppelOffre).join(models.Produit)
    q_total = apply_filters(q_total, filtres, current_user)
    ca_total = q_total.scalar() or 0.0

    # Détermination de l'année de référence pour le calcul YoY
    annee_ref = annee
    if not annee_ref:
        # Pas de filtre année → on prend la dernière année disponible
        q_max = db.query(func.max(models.AppelOffre.annee)).join(models.Soumission).join(models.Produit)
        q_max = apply_filters(q_max, {k: v for k, v in filtres.items() if k != "annee"}, current_user)
        annee_ref = q_max.scalar()

    ca_precedent = None
    tendance_yoy = None

    if annee_ref:
        annee_n_moins_1 = annee_ref - 1

        # CA de l'année de référence (N)
        q_n = db.query(func.sum(models.Soumission.montant)).join(models.AppelOffre).join(models.Produit)
        q_n = apply_filters(q_n, {**filtres, "annee": annee_ref}, current_user)
        ca_n = q_n.scalar() or 0.0

        # CA de l'année précédente (N-1)
        q_n1 = db.query(func.sum(models.Soumission.montant)).join(models.AppelOffre).join(models.Produit)
        q_n1 = apply_filters(q_n1, {**filtres, "annee": annee_n_moins_1}, current_user)
        ca_precedent = q_n1.scalar() or 0.0

        # Calcul de la variation en pourcentage
        if ca_precedent > 0:
            tendance_yoy = round(((ca_n - ca_precedent) / ca_precedent) * 100, 2)
        elif ca_n > 0:
            tendance_yoy = 100.0  # +100% car il n'y avait rien l'an dernier

    return {
        "ca_total":    ca_total,
        "ca_previous": ca_precedent,
        "yoy_trend":   tendance_yoy,
    }


# =============================================================================
# ROUTE : PARTS DE MARCHÉ PAR DISTRIBUTEUR
# =============================================================================

@router.get("/market-share", response_model=List[schemas.KPIMarketShareBase])
def get_market_share(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    institution_id: Optional[int] = Query(None),
    annee:          Optional[int] = Query(None),
    gamme:          Optional[str] = Query(None),
    paillasse:      Optional[str] = Query(None),
    famille:        Optional[str] = Query(None),
    metric: str = Query("value"),  # "value" = par montant | "volume" = par nombre de lots
):
    """
    Calcule les parts de marché de chaque distributeur selon la métrique choisie.
    - metric="value"  → Part calculée sur le montant financier total (en FCFA)
    - metric="volume" → Part calculée sur le nombre de lots attribués

    Les 10 premiers distributeurs sont retournés individuellement.
    Les suivants sont regroupés dans une entrée "AUTRES".
    """
    filtres = {
        "institution_id": institution_id, "annee": annee,
        "gamme": gamme, "paillasse": paillasse, "famille": famille,
    }

    # Calcul du total de référence selon la métrique choisie
    if metric == "volume":
        q_total = (
            db.query(func.count(models.Soumission.id))
            .join(models.AppelOffre).join(models.Produit)
            .filter(models.Soumission.attribution.ilike("%Attribué%"))
        )
    else:
        q_total = db.query(func.sum(models.Soumission.montant)).join(models.AppelOffre).join(models.Produit)

    q_total = apply_filters(q_total, filtres, current_user)
    total_ref = float(q_total.scalar() or 0.0)

    if total_ref == 0:
        return []

    # Requête de détail par distributeur
    if metric == "volume":
        q_detail = db.query(
            models.Distributeur.id,
            models.Distributeur.nom,
            func.count(models.Soumission.id).label('valeur')
        ).join(models.Soumission).join(models.AppelOffre).join(models.Produit)
        q_detail = q_detail.filter(models.Soumission.attribution.ilike("%Attribué%"))
        tri = func.count(models.Soumission.id)
    else:
        q_detail = db.query(
            models.Distributeur.id,
            models.Distributeur.nom,
            func.sum(models.Soumission.montant).label('valeur')
        ).join(models.Soumission).join(models.AppelOffre).join(models.Produit)
        tri = func.sum(models.Soumission.montant)

    q_detail = apply_filters(q_detail, filtres, current_user)
    resultats = (
        q_detail
        .group_by(models.Distributeur.id, models.Distributeur.nom)
        .order_by(tri.desc())
        .all()
    )

    # Construction de la liste finale avec regroupement "AUTRES"
    parts_marche = []
    valeur_autres = 0.0

    for i, (dist_id, dist_nom, valeur) in enumerate(resultats):
        if not valeur or valeur <= 0:
            continue

        v = float(valeur)
        part = round((v / total_ref) * 100, 2)

        if i < 10:
            parts_marche.append({
                "distributeur_id": dist_id,
                "distributeur":    dist_nom,
                "montant_total":   v,
                "part_relative":   part,
            })
        else:
            valeur_autres += v

    # Ajout du segment "AUTRES" si nécessaire
    if valeur_autres > 0:
        parts_marche.append({
            "distributeur_id": 0,
            "distributeur":    "AUTRES",
            "montant_total":   valeur_autres,
            "part_relative":   round((valeur_autres / total_ref) * 100, 2),
        })

    return parts_marche


# =============================================================================
# ROUTE : TAUX DE SUCCÈS PAR FAMILLE DE PRODUITS
# =============================================================================

@router.get("/success-rate", response_model=List[schemas.KPISuccessRateBase])
def get_success_rate_by_category(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    institution_id: Optional[int] = Query(None),
    annee:          Optional[int] = Query(None),
    gamme:          Optional[str] = Query(None),
    paillasse:      Optional[str] = Query(None),
):
    """
    Calcule le taux de succès (attributions / total soumissions) pour chaque
    famille de produits, afin d'identifier nos points forts et nos faiblesses.
    """
    filtres = {
        "institution_id": institution_id,
        "annee": annee, "gamme": gamme, "paillasse": paillasse,
    }

    # Récupération des familles distinctes sur le périmètre filtré
    q_familles = db.query(models.Produit.famille).distinct().join(models.Soumission).join(models.AppelOffre)
    q_familles = apply_filters(q_familles, filtres, current_user)
    familles = [f[0] for f in q_familles.all() if f[0]]

    resultats = []
    for famille_nom in familles:
        # Total des soumissions pour cette famille
        q = db.query(models.Soumission).join(models.Produit).join(models.AppelOffre)
        q = apply_filters(q, {**filtres, "famille": famille_nom}, current_user)
        total    = q.count()
        attribue = q.filter(models.Soumission.attribution.ilike("%Attribué%")).count()

        resultats.append({
            "famille":     famille_nom,
            "taux_succes": round((attribue / total * 100) if total > 0 else 0, 2),
        })

    # Tri décroissant : meilleures familles en premier
    resultats.sort(key=lambda x: x['taux_succes'], reverse=True)
    return resultats


# =============================================================================
# ROUTE : CALENDRIER DE CHASSE PRÉDICTIF
# =============================================================================

@router.get("/hunting-calendar", response_model=List[schemas.Opportunity])
def get_hunting_calendar(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Génère le Calendrier de Chasse : liste des équipements qui arrivent
    à renouvellement dans les prochaines années, par ordre d'urgence.

    Le moteur prédictif (predictive_engine) calcule les dates de renouvellement
    à partir de l'historique réel + cycles théoriques en fallback.
    Le filtre RBAC garantit qu'un consultant ne voit que son territoire.
    """
    # Récupération des soumissions attribuées avec filtre RBAC
    q = db.query(models.Soumission).join(models.AppelOffre).filter(
        models.Soumission.attribution.ilike("%Attribué%")
    )

    if current_user.role == "consultant":
        ids_autorises = [inst.id for inst in current_user.institutions]
        q = q.filter(models.AppelOffre.institution_id.in_(ids_autorises))

    soumissions = q.all()

    # Délégation au moteur prédictif pour le calcul des opportunités
    return predictive_engine.get_hunting_opportunities(soumissions)
