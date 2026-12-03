
import os
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import Flow


class GoogleCalendarClient:
    SCOPES = [
        "https://www.googleapis.com/auth/calendar.events"
    ]

    def __init__(self):
        # Charger la configuration du backend
        backend_path = Path(__file__).resolve().parents[2]
        load_dotenv(backend_path / ".env")

        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        self.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

        if not all([
            self.client_id,
            self.client_secret,
            self.redirect_uri
        ]):
            raise ValueError("Configuration OAuth incomplète.")

    def creer_flux(self, state=None):
        # Préparer la connexion avec Google
        configuration = {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token"
            }
        }

        flux = Flow.from_client_config(
            configuration,
            scopes=self.SCOPES,
            state=state
        )

        flux.redirect_uri = self.redirect_uri
        return flux

    def obtenir_url_connexion(self):
        # Générer le lien de connexion Google
        flux = self.creer_flux()

        url, state = flux.authorization_url(
            access_type="offline",
            prompt="consent"
        )

        return url, state

    def obtenir_identifiants(self, code, state):
        # Échanger le code reçu contre des jetons OAuth
        flux = self.creer_flux(state=state)
        flux.fetch_token(code=code)

        return flux.credentials
