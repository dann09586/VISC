# =============================================================================
# VICS - ROUTES API : GÉNÉRATION DE RAPPORTS PDF (SmartBrief)
# =============================================================================
# Ce module expose la route de téléchargement du SmartBrief de Compte,
# un rapport PDF enrichi (historique + dataviz + prédictions) généré
# dynamiquement par le moteur pdf_engine pour un établissement donné.
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..core.pdf_engine import generate_brief_compte_pdf

router = APIRouter(
    prefix="/api/reports",
    tags=["Rapports PDF"]
)


@router.get("/brief-compte/{inst_id}")
async def get_brief_compte_report(inst_id: int, db: Session = Depends(get_db)):
    """
    Génère et retourne le SmartBrief de Compte en PDF pour un établissement donné.
    Le fichier est envoyé en streaming pour un téléchargement direct par le navigateur.
    """
    # Vérification de l'existence de l'institution
    institution = db.query(models.InstitutionPublique).filter(
        models.InstitutionPublique.id == inst_id
    ).first()

    if not institution:
        raise HTTPException(status_code=404, detail="Établissement non trouvé.")

    # Historique de l'institution (toutes soumissions liées)
    historique = (
        db.query(models.Soumission)
        .join(models.AppelOffre)
        .filter(models.AppelOffre.institution_id == inst_id)
        .all()
    )

    # Contexte global pour les calculs prédictifs (soumissions attribuées toutes institutions)
    soumissions_globales = (
        db.query(models.Soumission)
        .filter(models.Soumission.attribution.ilike("%Attribué%"))
        .all()
    )

    # Génération du PDF en mémoire via le moteur ReportLab + Matplotlib
    pdf_buffer = generate_brief_compte_pdf(institution, historique, soumissions_globales)

    # Nom du fichier : espaces remplacés par des tirets bas pour compatibilité navigateur
    nom_fichier = f"SmartBrief_{institution.nom.replace(' ', '_')}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nom_fichier}"}
    )
