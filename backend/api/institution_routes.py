# =============================================================================
# VICS - ROUTES API : INSTITUTIONS (Profil & Liste)
# =============================================================================
# Expose les données analytiques aggregées d'un établissement de santé :
# historique des marchés, fournisseurs habituels, répartition par famille.
# =============================================================================

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from .. import models, schemas
from ..database import get_db

router = APIRouter(
    prefix="/api/institutions",
    tags=["Institutions"]
)

@router.get("/{inst_id}/profile")
def get_institution_profile(inst_id: int, db: Session = Depends(get_db)):
    """
    Retourne la fiche complète d'un établissement :
    - Historique du CA par année
    - Top 3 fournisseurs habituels (par montant)
    - Répartition par famille d'équipements
    - Détail des 20 dernières soumissions
    """
    inst = db.query(models.InstitutionPublique).filter(models.InstitutionPublique.id == inst_id).first()
    if not inst:
        return {"error": "Établissement non trouvé."}

    # CA par année (pour le graphique d'évolution)
    historique_annuel = db.query(
        models.AppelOffre.annee,
        func.sum(models.Soumission.montant).label('total')
    ).join(models.Soumission, models.Soumission.appel_offre_id == models.AppelOffre.id) \
     .filter(models.AppelOffre.institution_id == inst_id) \
     .group_by(models.AppelOffre.annee).all()

    # Top 3 fournisseurs par montant cumulé
    top_fournisseurs = db.query(
        models.Distributeur.nom,
        func.sum(models.Soumission.montant).label('total')
    ).join(models.Soumission, models.Soumission.distributeur_id == models.Distributeur.id) \
     .join(models.AppelOffre, models.Soumission.appel_offre_id == models.AppelOffre.id) \
     .filter(models.AppelOffre.institution_id == inst_id) \
     .group_by(models.Distributeur.nom) \
     .order_by(func.sum(models.Soumission.montant).desc()) \
     .limit(3).all()

    # Répartition du CA par famille d'équipements
    repartition_familles = db.query(
        models.Produit.famille,
        func.sum(models.Soumission.montant).label('total')
    ).join(models.Soumission, models.Soumission.produit_id == models.Produit.id) \
     .join(models.AppelOffre, models.Soumission.appel_offre_id == models.AppelOffre.id) \
     .filter(models.AppelOffre.institution_id == inst_id) \
     .group_by(models.Produit.famille).all()

    # Détail des 20 dernières soumissions (triées par année décroissante)
    historique_detail = (
        db.query(models.Soumission)
        .join(models.AppelOffre)
        .filter(models.AppelOffre.institution_id == inst_id)
        .order_by(models.AppelOffre.annee.desc())
        .limit(20)
        .all()
    )

    return {
        "id":              inst.id,
        "nom":             inst.nom,
        "ca_total":        sum(h[1] for h in historique_annuel if h[1]),
        "historique":      [{"annee": h[0], "montant": h[1]} for h in historique_annuel],
        "top_fournisseurs": [{"nom": s[0], "montant": s[1]} for s in top_fournisseurs],
        "familles":        [{"nom": f[0], "montant": f[1]} for f in repartition_familles],
        "history": [
            {
                "id":           s.id,
                "annee":        s.appel_offre.annee,
                "ref_ao":       s.appel_offre.ref_ao,
                "distributeur": s.distributeur.nom,
                "montant":      s.montant,
                "attribution":  s.attribution,
            }
            for s in historique_detail
        ],
    }

@router.get("/", response_model=List[schemas.Institution])
def list_institutions(db: Session = Depends(get_db)):
    return db.query(models.InstitutionPublique).all()
