# =============================================================================
# VICS - SCHÉMAS DE VALIDATION DES DONNÉES (Pydantic)
# =============================================================================
# Ce fichier définit les contrats de données (request/response) utilisés
# par toutes les routes FastAPI de l'application VICS.
# Pydantic garantit la validation automatique des types à l'entrée et à la sortie.
# =============================================================================

from pydantic import BaseModel
from typing import List, Optional


# --- UTILISATEURS ---

class UserBase(BaseModel):
    username: str
    role: str

class User(UserBase):
    id: int
    class Config:
        from_attributes = True


# --- AUTHENTIFICATION ---

class Token(BaseModel):
    """Réponse renvoyée après un login réussi."""
    access_token: str
    token_type: str


# --- INSTITUTIONS ---

class InstitutionBase(BaseModel):
    nom: str

class Institution(InstitutionBase):
    id: int
    class Config:
        from_attributes = True


# --- APPELS D'OFFRES ---

class AppelOffreBase(BaseModel):
    ref_ao: str
    annee: int
    institution_id: int

class AppelOffre(AppelOffreBase):
    id: int
    class Config:
        from_attributes = True


# --- DISTRIBUTEURS ---

class DistributeurBase(BaseModel):
    nom: str

class Distributeur(DistributeurBase):
    id: int
    class Config:
        from_attributes = True


# --- SOUMISSIONS ---

class SoumissionBase(BaseModel):
    montant: Optional[float] = None
    attribution: Optional[str] = "INCONNU"
    annee_previsionnelle: Optional[int] = None   # Override Intelligence de Terrain
    note_terrain: Optional[str] = None
    montant_estime_machine: Optional[float] = None
    notes_estimation: Optional[str] = None

class SoumissionUpdate(BaseModel):
    """Schéma utilisé pour les mises à jour partielles (PATCH)."""
    montant: Optional[float] = None
    attribution: Optional[str] = None
    annee_previsionnelle: Optional[int] = None
    note_terrain: Optional[str] = None
    montant_estime_machine: Optional[float] = None
    notes_estimation: Optional[str] = None

class Soumission(SoumissionBase):
    id: int
    appel_offre_id: int
    produit_id: int
    distributeur_id: int
    class Config:
        from_attributes = True


# --- FILTRES BI ---

class FilterOptions(BaseModel):
    """Options de filtrage retournées par /api/kpis/filters (en cascade)."""
    institutions: List[Institution]
    gammes: List[str]
    paillasses: List[str]
    familles: List[str]
    annees: List[int]


# --- KPIs ---

class KPITotalCABase(BaseModel):
    ca_total: float
    ca_previous: Optional[float] = None  # CA de l'année N-1
    yoy_trend: Optional[float] = None    # Variation en % vs N-1

class KPIMarketShareBase(BaseModel):
    distributeur_id: int
    distributeur: str
    montant_total: float
    part_relative: float  # En pourcentage (0–100)

class KPISuccessRateBase(BaseModel):
    famille: str
    taux_succes: float   # En pourcentage (0–100)


# --- CALENDRIER DE CHASSE (Prédictif) ---

class Opportunity(BaseModel):
    """Une opportunité commerciale générée par le moteur prédictif."""
    id: int
    institution: str
    institution_id: int
    produit_nom: str
    distributeur_actuel: str
    annee_achat: int
    annee_renouvellement: int
    categorie: str
    posture: str    # "RETENTION" ou "CONQUETE"
    urgency: str    # "HIGH" ou "LOW"
    note_terrain: Optional[str] = None


# --- INGESTION DE DONNÉES (Import de PV) ---

class IngestionLine(BaseModel):
    """Une ligne analysée lors de la pré-analyse d'un fichier avant import."""
    row_id: str
    description: str
    montant: float
    distributeur: str
    attribution: str
    bu: Optional[str] = None
    gamme: Optional[str] = None
    famille: Optional[str] = "EQUIPEMENT"
    is_uncertain: bool = False  # True si la taxonomie n'a pas pu être déterminée

class PreAnalysisResponse(BaseModel):
    """Réponse complète de la pré-analyse d'un fichier PV."""
    lines: List[IngestionLine]
    structure_detected: str
    year_detected: int


# --- EXPLORATEUR DE MARCHÉ ---

class MarketExplorerRow(BaseModel):
    """Vue aplatie d'une soumission pour l'affichage dans le Market Explorer."""
    id: int
    institution: str
    ref_ao: str
    annee: int
    distributeur: str
    bu: Optional[str] = None
    gamme: Optional[str] = None
    famille: Optional[str] = None
    modele: Optional[str] = None
    montant_global: Optional[float] = None
    montant_machine: Optional[float] = None
    notes_estimation: Optional[str] = None
    attribution: Optional[str] = None
    annee_previsionnelle: Optional[int] = None
    note_terrain: Optional[str] = None
