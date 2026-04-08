# =============================================================================
# VICS - ROUTES API : SOUMISSIONS (Modification & Exploration de Marché)
# =============================================================================
# Ce module expose les routes pour :
#   - Modifier les données d'une soumission (Intelligence de Terrain)
#   - Explorer l'état complet du marché en vue aplatie (Market Explorer)
#   - Consulter les soumissions d'un appel d'offre spécifique
#
# ROUTES :
#   PATCH /api/soumissions/{id}         → Met à jour une soumission
#   GET   /api/soumissions/explorer     → Vue aplatie pour le Market Explorer
#   GET   /api/soumissions/by-tender/{id} → Soumissions d'un AO donné
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..database import get_db
from . import auth

router = APIRouter(
    prefix="/api/soumissions",
    tags=["Soumissions"]
)


@router.patch("/{soumission_id}", response_model=schemas.Soumission)
def update_soumission(
    soumission_id: int,
    update_data: schemas.SoumissionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Met à jour les données d'une soumission existante.
    Utilisé par les commerciaux pour enrichir les données terrain :
    - Annotation manuelle (note_terrain)
    - Override de la date prévisionnelle de renouvellement
    - Estimation du prix de l'équipement seul (hors réactifs)
    """
    soumission = db.query(models.Soumission).filter(models.Soumission.id == soumission_id).first()
    if not soumission:
        raise HTTPException(status_code=404, detail="Soumission non trouvée.")

    # Mise à jour sélective : seuls les champs renseignés sont modifiés
    if update_data.montant is not None:
        soumission.montant = update_data.montant
    if update_data.attribution is not None:
        soumission.attribution = update_data.attribution
    if update_data.annee_previsionnelle is not None:
        soumission.annee_previsionnelle = update_data.annee_previsionnelle
    if update_data.note_terrain is not None:
        soumission.note_terrain = update_data.note_terrain
    if update_data.montant_estime_machine is not None:
        soumission.montant_estime_machine = update_data.montant_estime_machine
    if update_data.notes_estimation is not None:
        soumission.notes_estimation = update_data.notes_estimation

    db.commit()
    db.refresh(soumission)
    return soumission


@router.get("/explorer", response_model=List[schemas.MarketExplorerRow])
def get_market_explorer(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Retourne une vue aplatie (dénormalisée) de toutes les soumissions.
    C'est la source de données principale du Market Explorer.
    Les consultants ne voient que les données de leurs institutions assignées (RBAC).
    """
    query = (
        db.query(models.Soumission)
        .join(models.AppelOffre)
        .join(models.Produit)
        .join(models.Distributeur)
    )

    if current_user.role == "consultant":
        ids_autorises = [inst.id for inst in current_user.institutions]
        query = query.filter(models.AppelOffre.institution_id.in_(ids_autorises))

    return [
        {
            "id":                  s.id,
            "institution":         s.appel_offre.institution.nom if s.appel_offre.institution else "Inconnu",
            "ref_ao":              s.appel_offre.ref_ao,
            "annee":               s.appel_offre.annee,
            "distributeur":        s.distributeur.nom if s.distributeur else "Inconnu",
            "bu":                  s.produit.bu,
            "gamme":               s.produit.gamme,
            "famille":             s.produit.famille,
            "modele":              s.produit.modele,
            "montant_global":      s.montant,
            "montant_machine":     s.montant_estime_machine,
            "notes_estimation":    s.notes_estimation,
            "attribution":         s.attribution,
            "annee_previsionnelle": s.annee_previsionnelle,
            "note_terrain":        s.note_terrain,
        }
        for s in query.all()
    ]


@router.get("/by-tender/{tender_id}", response_model=List[schemas.Soumission])
def get_soumissions_by_tender(tender_id: int, db: Session = Depends(get_db)):
    """Retourne toutes les soumissions liées à un appel d'offre spécifique."""
    return db.query(models.Soumission).filter(
        models.Soumission.appel_offre_id == tender_id
    ).all()
