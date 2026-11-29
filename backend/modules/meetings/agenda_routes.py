from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from modules.meetings.meeting_instance import meeting_module


# Agenda simulé (en attendant l'agenda de Mariam) : ajouter, lister, supprimer des événements.
router = APIRouter(prefix="/agenda-simulated", tags=["agenda-simulated"])



class EventRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    start: str
    end: str
    kind: Optional[str] = None



@router.post("/events")
def add_simulated_event(request: EventRequest):

    try:
        return meeting_module.simulated_agenda.add_event(title=request.title, start=request.start, end=request.end, kind=request.kind)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/events")
def list_simulated_events():
    return {"events": sorted(meeting_module.simulated_agenda.events, key=lambda event: event["start"])}


@router.delete("/events/{event_id}")
def delete_simulated_event(event_id: str):

    if not meeting_module.simulated_agenda.delete_event(event_id=event_id):
        raise HTTPException(status_code=404, detail="Événement introuvable.")

    return {"deleted": event_id}