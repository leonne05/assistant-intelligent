
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .service import PlanningService


router = APIRouter(prefix="/planning", tags=["Planning"])


class Evenement(BaseModel):
    titre: str
    debut: datetime
    fin: datetime


def obtenir_service_google():
    # Connexion SSO à ajouter à l'étape suivante.
    raise HTTPException(
        status_code=503,
        detail="Connexion Google SSO non configurée."
    )


def obtenir_planning(google=Depends(obtenir_service_google)):
    return PlanningService(google)


@router.get("/evenements")
def consulter(
    debut: datetime,
    fin: datetime,
    planning: PlanningService = Depends(obtenir_planning)
):
    return planning.consulter_evenements(debut, fin)


@router.post("/evenements")
def ajouter(
    evenement: Evenement,
    planning: PlanningService = Depends(obtenir_planning)
):
    return planning.ajouter_evenement(
        evenement.titre,
        evenement.debut,
        evenement.fin
    )


@router.put("/evenements/{event_id}")
def modifier(
    event_id: str,
    evenement: Evenement,
    planning: PlanningService = Depends(obtenir_planning)
):
    return planning.modifier_evenement(
        event_id,
        evenement.debut,
        evenement.fin
    )


@router.delete("/evenements/{event_id}")
def supprimer(
    event_id: str,
    planning: PlanningService = Depends(obtenir_planning)
):
    return planning.supprimer_evenement(event_id)


@router.get("/disponibilite")
def disponibilite(
    debut: datetime,
    fin: datetime,
    planning: PlanningService = Depends(obtenir_planning)
):
    return {
        "disponible": planning.verifier_disponibilite(
            debut, fin
        )
    }


@router.get("/resume")
def resume(
    jour: date,
    planning: PlanningService = Depends(obtenir_planning)
):
    return {
        "resume": planning.resumer_planning(jour)
    }
