import random
from datetime import datetime
from backend.database import SessionLocal, engine
from backend import models

# On réinitialise la base pour avoir un jeu PROPRE et cohérent
models.Base.metadata.drop_all(bind=engine)
models.Base.metadata.create_all(bind=engine)

db = SessionLocal()

def seed_data():
    print("🚀 Injection de données stratégiques en cours...")

    # 1. INSTITUTIONS (DIVERSITÉ GÉOGRAPHIQUE)
    hospitals = [
        "Hôpital Principal de Dakar", "CHU Le Dantec", "Hôpital de Fann", 
        "Hôpital Matlaboul Fawzaini (Touba)", "Hôpital de Ziguinchor", 
        "Hôpital de Saint-Louis", "Hôpital Dalal Jamm", "Hôpital Roi Baudouin",
        "Clinique de la Madeleine", "Hôpital de Thies"
    ]
    inst_objs = []
    for h in hospitals:
        inst = models.InstitutionPublique(nom=h)
        db.add(inst)
        inst_objs.append(inst)
    db.commit()

    # 2. DISTRIBUTEURS (NOS CONCURRENTS + NOUS)
    distributors = ["VICS (NOUS)", "Delta Medical", "Prodige Pharma", "Technomed", "Laborex", "Sodipharm", "Copharma"]
    dist_objs = []
    for d in distributors:
        dist = models.Distributeur(nom=d)
        db.add(dist)
        dist_objs.append(dist)
    db.commit()

    # 3. PRODUITS & GAMMES (STRATÉGIE BI)
    products_defs = [
        # Gamme Labo
        {"gamme": "BIOCHIMIE", "famille": "Automate Biochimie", "models": ["Architect c4000", "Cobas c311", "AU480"], "cycle": 5},
        {"gamme": "HEMATOLOGIE", "famille": "Automate Hemato", "models": ["Cell-Dyn Ruby", "Sysmex XN", "Mindray BC"], "cycle": 5},
        {"gamme": "HEMATOLOGIE", "famille": "REACTIFS", "models": ["Kit Lames", "Reactifs Hemato", "Sol Nettoyant"], "cycle": 1},
        {"gamme": "IMMUNOLOGIE", "famille": "Automate Immuno", "models": ["Vidas 3", "Liaison XL", "Maglumi"], "cycle": 5},
        
        # Gamme Imagerie
        {"gamme": "IMAGERIE", "famille": "SCANNER", "models": ["Aquilion Prime", "Revolution Evo", "Somatom"], "cycle": 7},
        {"gamme": "IMAGERIE", "famille": "ECHOGRAPHE", "models": ["Voluson S10", "Affiniti 70", "Mindray Resona"], "cycle": 5},
        {"gamme": "IMAGERIE", "famille": "IRM", "models": ["Signa Voyager", "Magnetom Free", "Philips Ingenia"], "cycle": 7},
        {"gamme": "IMAGERIE", "famille": "RADIO MOBILE", "models": ["MobileArt", "Dragonfly", "Optima XR"], "cycle": 5},
    ]

    prod_objs = []
    for p_def in products_defs:
        for m in p_def["models"]:
            prod = models.Produit(
                bu="BIOTECH",
                gamme=p_def["gamme"],
                paillasse="Technique",
                famille=p_def["famille"],
                description_lot=m,
                modele=m,
                marques="MULTI"
            )
            db.add(prod)
            prod_objs.append((prod, p_def["cycle"]))
    db.commit()

    # 4. GÉNÉRATION DES APPELS D'OFFRES (2018 - 2024)
    # L'objectif est de créer des opportunités de chasse pour 2025/2026/2027
    years = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
    
    for year in years:
        # Entre 5 et 10 appels d'offres par an
        for i in range(random.randint(5, 10)):
            inst = random.choice(inst_objs)
            ref = f"AO/{year}/{inst.id}/{i+1}"
            ao = models.AppelOffre(ref_ao=ref, annee=year, institution_id=inst.id)
            db.add(ao)
            db.flush()

            # Chaque Appel d'offre a 1 à 3 soumissions (lots)
            for j in range(random.randint(1, 3)):
                prod_pair = random.choice(prod_objs)
                prod, cycle = prod_pair
                dist = random.choice(dist_objs)
                
                # Montants réalistes (Equipement vs Consommables)
                if cycle >= 5: # Equipement
                    montant = random.choice([40000000, 85000000, 150000000, 220000000])
                else: # Consommable
                    montant = random.choice([2000000, 5000000, 12000000, 25000000])
                
                attribution = "Attribué" if random.random() > 0.15 else "Infructueux"
                
                soum = models.Soumission(
                    appel_offre_id=ao.id,
                    produit_id=prod.id,
                    distributeur_id=dist.id,
                    montant=montant,
                    attribution=attribution
                )
                db.add(soum)

    # 5. UTILISATEURS & RBAC (Multi-Tenant)
    from backend.api import auth
    admin = models.User(username="admin", hashed_password=auth.get_password_hash("admin123"), role="admin")
    db.add(admin)
    
    # Création du profil commercial (Consultant) avec son "Territoire" restreint
    consultant = models.User(username="consultant", hashed_password=auth.get_password_hash("guest123"), role="consultant")
    # On lui assigne la moitié des hôpitaux
    consultant.institutions = inst_objs[:5]
    db.add(consultant)

    db.commit()
    print("✅ Données injectées avec succès ! Le VSIC est maintenant un cockpit complet.")

if __name__ == "__main__":
    seed_data()
    db.close()
