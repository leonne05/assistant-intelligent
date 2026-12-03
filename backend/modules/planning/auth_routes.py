
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse


router = APIRouter(
    prefix="/auth/google",
    tags=["Google SSO"]
)


@router.get("/login")
def connexion_google(request: Request):
    # Import effectué au moment de la connexion
    from .google_auth import GoogleCalendarClient

    client = GoogleCalendarClient()
    url, state = client.obtenir_url_connexion()

    # Mémoriser le state dans la session
    request.session["google_oauth_state"] = state

    return RedirectResponse(url=url)


@router.get("/callback")
def retour_google(request: Request, code: str, state: str):
    # Vérifier que la connexion vient de notre demande
    state_attendu = request.session.pop(
        "google_oauth_state", None
    )

    if not state_attendu or state != state_attendu:
        raise HTTPException(
            status_code=400,
            detail="Connexion Google non valide."
        )

    # La sauvegarde des jetons sera ajoutée ensuite
    raise HTTPException(
        status_code=501,
        detail="Stockage des jetons Google à configurer."
    )
