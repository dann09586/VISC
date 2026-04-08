from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from . import models
from .database import engine, get_db, SessionLocal
from .models import User
from .api import auth, tender_routes, kpi_routes, soumission_routes, distributor_routes, institution_routes, report_routes
from .api.auth import verify_password, create_access_token

models.Base.metadata.create_all(bind=engine)

# Initial simple setup for internal users
db = SessionLocal()
if not db.query(User).filter(User.username == "admin").first():
    admin = User(username="admin", hashed_password=auth.get_password_hash("admin123"), role="admin")
    db.add(admin)
if not db.query(User).filter(User.username == "consultant").first():
    consultant = User(username="consultant", hashed_password=auth.get_password_hash("guest123"), role="consultant")
    db.add(consultant)
db.commit()
db.close()

app = FastAPI(title="VSIC API")

# Explicitly more permissive CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

app.include_router(tender_routes.router)
app.include_router(kpi_routes.router)
app.include_router(soumission_routes.router)
app.include_router(distributor_routes.router)
app.include_router(institution_routes.router)
app.include_router(report_routes.router)

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: SessionLocal = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/")
def read_root():
    return {"message": "Welcome to VSIC API"}
