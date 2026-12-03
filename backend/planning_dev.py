
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from modules.planning.routes import router as planning_router
from modules.planning.auth_routes import router as auth_router


load_dotenv()

app = FastAPI(title="JARVIS - Planning")

secret = os.getenv("SESSION_SECRET")

if not secret:
    raise RuntimeError("SESSION_SECRET manquant dans .env")

# Active les sessions pour la connexion Google
app.add_middleware(
    SessionMiddleware,
    secret_key=secret,
    same_site="lax",
    https_only=False  # Uniquement pour les tests locaux
)

# Ajoute les routes du module Planning
app.include_router(planning_router)
app.include_router(auth_router)


@app.get("/")
def accueil():
    return {"message": "Module Planning JARVIS opérationnel"}
