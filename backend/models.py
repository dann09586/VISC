# =============================================================================
# VICS - MODÈLES DE BASE DE DONNÉES (SQLAlchemy ORM)
# =============================================================================
# Ce fichier définit le schéma complet de la base de données VICS.
# Chaque classe représente une table, avec ses colonnes et ses relations.
# La table d'association `user_institutions` gère le cloisonnement RBAC
# entre les utilisateurs (Commerciaux) et leurs Territoires de Vente.
# =============================================================================

from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table
from sqlalchemy.orm import relationship
from .database import Base


# --- TABLE D'ASSOCIATION (Many-to-Many) ---
# Relie un utilisateur (Commercial) à ses institutions assignées (Territoire de Vente).
# Un commercial peut avoir plusieurs hôpitaux ; un hôpital peut avoir plusieurs commerciaux.
user_institutions = Table(
    'user_institutions',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id')),
    Column('institution_id', Integer, ForeignKey('institutions_publiques.id'))
)


# --- PRODUIT ---
# Représente un équipement médical ou un réactif référencé dans le catalogue VICS.
# La gamme, la famille et la BU permettent de catégoriser chaque produit dans la taxonomie VICS.
class Produit(Base):
    __tablename__ = "produits"

    id              = Column(Integer, primary_key=True, index=True)
    bu              = Column(String, index=True)           # Business Unit (ex: BIOMED, IMAGERIE)
    gamme           = Column(String, index=True)           # Gamme (ex: SCANNER, BIOCHIMIE)
    paillasse       = Column(String)                       # Segmentation interne (ex: Technique)
    famille         = Column(String, index=True)           # Type CapEx/OpEx (ex: EQUIPEMENT, REAGENT)
    description_lot = Column(String)                       # Libellé brut issu du PV de dépouillement
    modele          = Column(String)                       # Modèle commercial (ex: Cobas c311)
    marques         = Column(String)                       # Marque(s) associée(s)


# --- INSTITUTION PUBLIQUE ---
# Représente un établissement de santé public (hôpital, CHU, clinique, etc.).
# Les institutions sont reliées aux commerciaux via la table d'association RBAC.
class InstitutionPublique(Base):
    __tablename__ = "institutions_publiques"

    id  = Column(Integer, primary_key=True, index=True)
    nom = Column(String, unique=True, index=True)  # Nom officiel de l'établissement

    # Relations
    appels_offres = relationship("AppelOffre", back_populates="institution")
    commerciaux   = relationship("User", secondary=user_institutions, back_populates="institutions")


# --- APPEL D'OFFRE ---
# Représente un marché public (Procès-Verbal de dépouillement).
# Un AO appartient à une institution et contient plusieurs soumissions (lots).
class AppelOffre(Base):
    __tablename__ = "appels_offres"

    id             = Column(Integer, primary_key=True, index=True)
    ref_ao         = Column(String, unique=True, index=True)   # Référence unique de l'AO (ex: DAO/2023/42)
    annee          = Column(Integer, index=True)                # Année de passation du marché
    institution_id = Column(Integer, ForeignKey("institutions_publiques.id"))

    # Relations
    institution = relationship("InstitutionPublique", back_populates="appels_offres")
    soumissions = relationship("Soumission", back_populates="appel_offre")


# --- DISTRIBUTEUR ---
# Représente un acteur commercial ayant soumissionné sur un marché (concurrent ou VICS).
class Distributeur(Base):
    __tablename__ = "distributeurs"

    id  = Column(Integer, primary_key=True, index=True)
    nom = Column(String, unique=True, index=True)  # Raison sociale du distributeur

    # Relations
    soumissions = relationship("Soumission", back_populates="distributeur")


# --- SOUMISSION ---
# Représente une ligne de PV : un distributeur a soumissionné sur un produit pour un AO donné.
# C'est la table centrale du modèle analytique VICS. Elle contient les données financières,
# le résultat d'attribution, et les enrichissements manuels (Intelligence de Terrain).
class Soumission(Base):
    __tablename__ = "soumissions"

    id                    = Column(Integer, primary_key=True, index=True)
    appel_offre_id        = Column(Integer, ForeignKey("appels_offres.id"))
    produit_id            = Column(Integer, ForeignKey("produits.id"))
    distributeur_id       = Column(Integer, ForeignKey("distributeurs.id"))
    montant               = Column(Float, nullable=True)    # Montant soumis (null si pas de soumission)
    attribution           = Column(String)                  # Statut : "Attribué", "Non attribué", etc.
    annee_previsionnelle  = Column(Integer, nullable=True)  # Override Manuel du consultant (Intelligence Terrain)
    note_terrain          = Column(String, nullable=True)   # Note libre saisie par le commercial
    montant_estime_machine = Column(Float, nullable=True)   # Estimation du prix de l'équipement seul
    notes_estimation      = Column(String, nullable=True)   # Justification de l'estimation

    # Relations
    appel_offre = relationship("AppelOffre", back_populates="soumissions")
    produit     = relationship("Produit")
    distributeur = relationship("Distributeur", back_populates="soumissions")


# --- UTILISATEUR ---
# Compte utilisateur de la plateforme VICS.
# Deux rôles possibles : "admin" (vue globale) et "consultant" (vue filtrée par territoire).
class User(Base):
    __tablename__ = "users"

    id              = Column(Integer, primary_key=True, index=True)
    username        = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role            = Column(String, default="consultant")  # "admin" ou "consultant"

    # Territoire de vente : liste d'institutions auxquelles le consultant a accès
    institutions = relationship(
        "InstitutionPublique",
        secondary=user_institutions,
        back_populates="commerciaux"
    )
