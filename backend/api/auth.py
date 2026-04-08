# =============================================================================
# VICS - AUTHENTIFICATION & SÉCURITÉ (JWT + RBAC)
# =============================================================================
# Ce module gère l'ensemble de la couche de sécurité de l'API VICS :
#   - Hachage et vérification des mots de passe (bcrypt via passlib)
#   - Création et décodage des tokens JWT (via python-jose)
#   - Injection de l'utilisateur courant dans les routes protégées
#   - Vérification du rôle administrateur (garde-fou RBAC)
#
# ⚠️  IMPORTANT : Déplacer SECRET_KEY vers une variable d'environnement (.env)
#     avant tout déploiement en production !
# =============================================================================

from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas


# --- CONFIGURATION JWT ---
# Clé secrète utilisée pour signer les tokens. À externaliser impérativement en production.
SECRET_KEY = "vics_super_secret_key_change_in_prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # Durée de validité d'un token (en minutes)

# --- CONTEXTE DE HACHAGE ---
# Utilise bcrypt, l'algorithme recommandé pour les mots de passe.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- SCHÉMA OAUTH2 ---
# Indique à FastAPI où trouver le token (endpoint /token).
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie qu'un mot de passe en clair correspond à son hash bcrypt."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Retourne le hash bcrypt d'un mot de passe en clair."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Génère un token JWT signé avec les données fournies.
    Si `expires_delta` n'est pas précisé, le token expire dans 15 minutes par défaut.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> models.User:
    """
    Dépendance FastAPI injectée dans les routes protégées.
    Décode le token JWT, récupère l'utilisateur en base et le retourne.
    Lève une erreur HTTP 401 si le token est invalide ou l'utilisateur introuvable.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiants invalides ou session expirée.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Décodage et validation du token JWT
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Récupération de l'utilisateur depuis la base de données
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception

    return user


def check_admin_role(current_user: models.User = Depends(get_current_user)) -> models.User:
    """
    Garde-fou RBAC : vérifie que l'utilisateur courant possède le rôle "admin".
    Lève une erreur HTTP 403 si ce n'est pas le cas.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : droits administrateur requis."
        )
    return current_user
