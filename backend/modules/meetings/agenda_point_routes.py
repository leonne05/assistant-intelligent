from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from modules.meetings.meeting_instance import meeting_module


# Ordre du jour : remplacer, ajouter ou retirer des points.
router = APIRouter(prefix="/meetings", tags=["meetings-agenda-points"])



class AgendaPoints(BaseModel):
    points: List[str]


class AgendaPoint(BaseModel):
    point: str
    position: Optional[int] = None



@router.put("/{meeting_id}/agenda")
def set_agenda_points(meeting_id: str, request: AgendaPoints):

    try:
        points = meeting_module.agenda_editor.set_points(meeting_id=meeting_id, points=request.points)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if points is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"agenda": points}


@router.post("/{meeting_id}/agenda/points")
def add_agenda_point(meeting_id: str, request: AgendaPoint):

    try:
        points = meeting_module.agenda_editor.add_point(meeting_id=meeting_id, point=request.point, position=request.position)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if points is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"agenda": points}


@router.delete("/{meeting_id}/agenda/points/{position}")
def remove_agenda_point(meeting_id: str, position: int):

    try:
        points = meeting_module.agenda_editor.remove_point(meeting_id=meeting_id, position=position)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if points is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"agenda": points}