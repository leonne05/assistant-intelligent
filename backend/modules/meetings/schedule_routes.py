from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from modules.meetings.meeting_instance import meeting_module


# Horaire d'une réunion : la placer, voir les conflits, l'ajouter à l'agenda.
router = APIRouter(prefix="/meetings", tags=["meetings-schedule"])



class ScheduleRequest(BaseModel):
    start: str
    duration_minutes: Optional[int] = None


class AgendaConfirm(BaseModel):
    confirm: bool



@router.post("/{meeting_id}/schedule")
def schedule_meeting(meeting_id: str, request: ScheduleRequest):

    try:
        schedule = meeting_module.meeting_scheduler.schedule(
            meeting_id=meeting_id, start=request.start, duration_minutes=request.duration_minutes
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if schedule is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return schedule


@router.get("/{meeting_id}/schedule")
def get_meeting_schedule(meeting_id: str):

    try:
        schedule = meeting_module.meeting_scheduler.get_schedule(meeting_id=meeting_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if schedule is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return schedule


@router.post("/{meeting_id}/schedule/agenda")
def add_meeting_to_agenda(meeting_id: str, request: AgendaConfirm):

    if not request.confirm:
        raise HTTPException(status_code=403, detail="Ajout annulé : il faut confirmer (confirm à true).")

    try:
        schedule = meeting_module.meeting_scheduler.add_to_agenda(meeting_id=meeting_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if schedule is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return schedule