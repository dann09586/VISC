from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict

from .. import models, schemas
from ..database import get_db

router = APIRouter(
    prefix="/api/distributors",
    tags=["distributors"]
)

@router.get("/{dist_id}/profile")
def get_distributor_profile(dist_id: int, db: Session = Depends(get_db)):
    """
    Retourne la vision 'GPS' à 360° d'un concurrent : CA, présence et marques.
    """
    dist = db.query(models.Distributeur).filter(models.Distributeur.id == dist_id).first()
    if not dist:
        return {"error": "Distributeur non trouvé"}

    # 1. CA Global et par Année
    ca_by_year = db.query(
        models.AppelOffre.annee,
        func.sum(models.Soumission.montant).label('total')
    ).join(models.Soumission, models.Soumission.appel_offre_id == models.AppelOffre.id) \
     .filter(models.Soumission.distributeur_id == dist_id) \
     .group_by(models.AppelOffre.annee).all()

    # 2. Top Institutions (Présence géographique)
    presence = db.query(
        models.InstitutionPublique.nom,
        func.sum(models.Soumission.montant).label('total')
    ).join(models.AppelOffre, models.AppelOffre.institution_id == models.InstitutionPublique.id) \
     .join(models.Soumission, models.Soumission.appel_offre_id == models.AppelOffre.id) \
     .filter(models.Soumission.distributeur_id == dist_id) \
     .group_by(models.InstitutionPublique.nom) \
     .order_by(func.sum(models.Soumission.montant).desc()) \
     .limit(5).all()

    # 3. Marques Distribuées (Distinct)
    marques = db.query(models.Produit.marques).distinct() \
                .join(models.Soumission, models.Soumission.produit_id == models.Produit.id) \
                .filter(models.Soumission.distributeur_id == dist_id).all()
    marques_list = list(set([m[0] for m in marques if m[0]]))

    # 4. Taux de succès Global
    total_soumissions = db.query(models.Soumission).filter(models.Soumission.distributeur_id == dist_id).count()
    total_succes = db.query(models.Soumission).filter(
        models.Soumission.distributeur_id == dist_id,
        models.Soumission.attribution.ilike("%Attribué%")
    ).count()

    # 5. Historique détaillé (Les 20 dernières soumissions)
    detailed_history = db.query(models.Soumission).join(models.AppelOffre).filter(models.Soumission.distributeur_id == dist_id).order_by(models.AppelOffre.annee.desc()).limit(20).all()

    return {
        "id": dist.id,
        "nom": dist.nom,
        "ca_total": sum([c[1] for c in ca_by_year]),
        "ca_par_annee": [{"annee": c[0], "montant": c[1]} for c in ca_by_year],
        "top_institutions": [{"nom": p[0], "montant": p[1]} for p in presence],
        "marques": marques_list,
        "taux_succes": round((total_succes / total_soumissions * 100) if total_soumissions > 0 else 0, 2),
        "history": [{
            "id": s.id,
            "annee": s.appel_offre.annee,
            "ref_ao": s.appel_offre.ref_ao,
            "institution": s.appel_offre.institution.nom,
            "montant": s.montant,
            "attribution": s.attribution,
            "produit": f"{s.produit.famille or ''} {s.produit.description_lot or ''}"
        } for s in detailed_history]
    }

@router.get("/", response_model=List[schemas.Distributeur])
def list_distributors(db: Session = Depends(get_db)):
    return db.query(models.Distributeur).all()
