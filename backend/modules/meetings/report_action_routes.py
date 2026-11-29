from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from modules.meetings.meeting_instance import meeting_module


# Actions du compte rendu : ajouter, modifier ou supprimer une action.
router = APIRouter(prefix="/meetings", tags=["meetings-report-actions"])



class ActionCreate(BaseModel):
    who: str = ""
    what: str
    due: Optional[str] = None


class ActionEdit(BaseModel):
    who: Optional[str] = None
    what: Optional[str] = None
    due: Optional[str] = None
    status: Optional[str] = None



@router.post("/{meeting_id}/report/actions")
def add_report_action(meeting_id: str, request: ActionCreate):

    try:
        action = meeting_module.report_manager.add_action(
            meeting_id=meeting_id,
            who=request.who,
            what=request.what,
            due=request.due,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if action is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return action


@router.patch("/{meeting_id}/report/actions/{action_id}")
def update_report_action(meeting_id: str, action_id: str, request: ActionEdit):

    try:
        action = meeting_module.report_manager.update_action(
            meeting_id=meeting_id,
            action_id=action_id,
            who=request.who,
            what=request.what,
            due=request.due,
            status=request.status,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if action is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    if action is False:
        raise HTTPException(status_code=404, detail="Action introuvable.")

    return action


@router.delete("/{meeting_id}/report/actions/{action_id}")
def delete_report_action(meeting_id: str, action_id: str):

    try:
        deleted = meeting_module.report_manager.delete_action(meeting_id=meeting_id, action_id=action_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if deleted is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    if deleted is False:
        raise HTTPException(status_code=404, detail="Action introuvable.")

    return {"meeting_id": meeting_id, "action_id": action_id, "deleted": True}