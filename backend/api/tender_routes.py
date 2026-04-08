# =============================================================================
# VICS - ROUTES API : APPELS D'OFFRES (Import & Consultation)
# =============================================================================
# Ce module gère l'import de nouveaux PV de dépouillement (CSV/Excel/PDF)
# et la consultation de la liste des appels d'offres enregistrés.
#
# ROUTES :
#   POST /api/tenders/pre-analyze  → Analyse un fichier et suggère la taxonomie
#   POST /api/tenders/bulk-insert  → Insère en base les données validées
#   GET  /api/tenders/             → Liste les appels d'offres (filtrée par RBAC)
# =============================================================================

import os
import uuid
import shutil

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .. import models, schemas
from ..database import get_db
from ..core.extractor import process_tender_file
from ..core.taxonomy import suggest_taxonomy
from . import auth

router = APIRouter(
    prefix="/api/tenders",
    tags=["Appels d'Offres"]
)


@router.post("/pre-analyze", response_model=schemas.PreAnalysisResponse)
async def pre_analyze_tender_file(file: UploadFile = File(...)):
    """
    Analyse un fichier PV de dépouillement (CSV/Excel/PDF) et retourne
    une prévisualisation ligne par ligne avec suggestion de taxonomie VICS.
    Aucune donnée n'est sauvegardée en base à cette étape.
    """
    # Sauvegarde temporaire du fichier uploadé
    dossier_temp = "temp_uploads"
    os.makedirs(dossier_temp, exist_ok=True)
    chemin_temp = os.path.join(dossier_temp, f"pre_{uuid.uuid4()}_{file.filename}")

    with open(chemin_temp, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        donnees = process_tender_file(chemin_temp)
        if not donnees:
            raise HTTPException(status_code=400, detail="Impossible d'extraire les données du fichier fourni.")

        lignes = []
        for i, ligne in enumerate(donnees):
            description = ligne.get("DESCRIPTION") or ""
            suggestion = suggest_taxonomy(description)

            lignes.append({
                "row_id":      str(i),
                "description": description,
                "montant":     ligne.get("MONTANT_NUMERIQUE") or 0,
                "distributeur": ligne.get("DISTRIBUTEURS") or "INCONNU",
                "attribution": ligne.get("STATUT_ATTRIBUTION") or "INCONNU",
                "bu":          ligne.get("BU") or suggestion["bu"],
                "gamme":       ligne.get("GAMME") or suggestion["gamme"],
                "famille":     ligne.get("FAMILLE") or suggestion["famille"],
                "is_uncertain": not bool(suggestion["gamme"]),
            })

        return {
            "lines":              lignes,
            "structure_detected": donnees[0].get("STRUCTURE", "STRUCTURE INCONNUE"),
            "year_detected":      donnees[0].get("ANNEE", 2025),
        }
    finally:
        # Nettoyage systématique du fichier temporaire
        if os.path.exists(chemin_temp):
            os.remove(chemin_temp)


@router.post("/bulk-insert")
def bulk_insert_tenders(
    data: List[dict],
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Insère en masse les données d'un PV validées par l'utilisateur.
    Gère la déduplication (mise à jour si la ligne existe déjà).
    """
    _inserer_donnees_ao(data, db)
    return {"message": f"{len(data)} ligne(s) insérée(s) avec succès."}


def _inserer_donnees_ao(donnees: List[dict], db: Session):
    """
    Logique d'insertion en base avec caches mémoire pour minimiser les requêtes SQL.
    Environ 5× plus rapide que des requêtes individuelles sur de gros volumes.
    """
    cache_inst = {}
    cache_dist = {}
    cache_ao   = {}

    for ligne in donnees:

        # --- Institution ---
        nom_inst = ligne.get("STRUCTURE", "STRUCTURE INCONNUE")
        if nom_inst not in cache_inst:
            inst = db.query(models.InstitutionPublique).filter_by(nom=nom_inst).first()
            if not inst:
                inst = models.InstitutionPublique(nom=nom_inst)
                db.add(inst)
                db.flush()
            cache_inst[nom_inst] = inst.id
        inst_id = cache_inst[nom_inst]

        # --- Appel d'Offre ---
        ref_ao = ligne.get("REF AO") or "REF_INCONNUE"
        annee  = ligne.get("ANNEE") or 2025
        cle_ao = f"{ref_ao}_{inst_id}"

        if cle_ao not in cache_ao:
            ao = db.query(models.AppelOffre).filter_by(ref_ao=ref_ao).first()
            if not ao:
                ao = models.AppelOffre(ref_ao=ref_ao, annee=annee, institution_id=inst_id)
                db.add(ao)
                db.flush()
            cache_ao[cle_ao] = ao.id
        ao_id = cache_ao[cle_ao]

        # --- Distributeur ---
        nom_dist = ligne.get("DISTRIBUTEURS") or "INCONNU"
        if nom_dist not in cache_dist:
            dist = db.query(models.Distributeur).filter_by(nom=nom_dist).first()
            if not dist:
                dist = models.Distributeur(nom=nom_dist)
                db.add(dist)
                db.flush()
            cache_dist[nom_dist] = dist.id
        dist_id = cache_dist[nom_dist]

        # --- Soumission (avec déduplication) ---
        soumission_existante = (
            db.query(models.Soumission)
            .join(models.Produit)
            .filter(
                models.Soumission.appel_offre_id == ao_id,
                models.Soumission.distributeur_id == dist_id,
                models.Produit.description_lot == ligne.get("DESCRIPTION"),
            )
            .first()
        )

        if soumission_existante:
            # Mise à jour des champs financiers sans écraser les annotations manuelles
            soumission_existante.montant = ligne.get("MONTANT_NUMERIQUE")
            if ligne.get("STATUT_ATTRIBUTION"):
                soumission_existante.attribution = ligne["STATUT_ATTRIBUTION"]
            if ligne.get("BU"):     soumission_existante.produit.bu     = ligne["BU"]
            if ligne.get("GAMME"):  soumission_existante.produit.gamme  = ligne["GAMME"]
            if ligne.get("FAMILLE"): soumission_existante.produit.famille = ligne["FAMILLE"]
            db.flush()
        else:
            # Création d'un nouveau couple Produit + Soumission
            produit = models.Produit(
                bu=ligne.get("BU"),
                gamme=ligne.get("GAMME"),
                paillasse=ligne.get("PAILLASSE"),
                famille=ligne.get("FAMILLE"),
                description_lot=ligne.get("DESCRIPTION"),
                modele=ligne.get("MODELE"),
                marques=ligne.get("MARQUES"),
            )
            db.add(produit)
            db.flush()

            soumission = models.Soumission(
                appel_offre_id=ao_id,
                produit_id=produit.id,
                distributeur_id=dist_id,
                montant=ligne.get("MONTANT_NUMERIQUE"),
                attribution=ligne.get("STATUT_ATTRIBUTION") or "INCONNU",
            )
            db.add(soumission)
            db.flush()

    db.commit()


@router.get("/")
def list_tenders(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Liste tous les appels d'offres enregistrés.
    Un consultant ne voit que les AO de ses institutions assignées (RBAC).
    """
    query = db.query(models.AppelOffre)

    if current_user.role == "consultant":
        ids_autorises = [inst.id for inst in current_user.institutions]
        query = query.filter(models.AppelOffre.institution_id.in_(ids_autorises))

    return [
        {
            "id":              ao.id,
            "ref_ao":          ao.ref_ao,
            "annee":           ao.annee,
            "institution_id":  ao.institution_id,
            "institution_nom": ao.institution.nom if ao.institution else "Inconnu",
            "nb_soumissions":  len(ao.soumissions),
            "nb_attribues":    sum(
                1 for s in ao.soumissions
                if s.attribution and "Attribué" in s.attribution
            ),
        }
        for ao in query.all()
    ]
