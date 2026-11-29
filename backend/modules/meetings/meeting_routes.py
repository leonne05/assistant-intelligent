from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List

from modules.meetings.meeting_instance import meeting_module


# Réunions : création, liste, lecture, suppression et accord des participants.
router = APIRouter(prefix="/meetings", tags=["meetings"])



class AskRequest(BaseModel):
    text_interaction: str


class MeetingRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    participants: List[str] = []
    agenda: List[str] = []



@router.get("/ping")
def ping():
    return {"module": "meetings", "status": "ok"}


@router.post("/ask")
def ask(request: AskRequest):
    response = meeting_module.meeting_chat.ask_llm(text_interaction=request.text_interaction)
    return {"response": response}


@router.post("")
def create_meeting(request: MeetingRequest):

    try:
        return meeting_module.meeting_creator.create_meeting(
            title=request.title,
            participants=request.participants,
            agenda=request.agenda,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("")
def list_meetings():
    return {"meetings": meeting_module.meeting_store.list_meetings()}


@router.get("/{meeting_id}")
def get_meeting(meeting_id: str):
    meeting = meeting_module.meeting_store.get_meeting(meeting_id=meeting_id)

    if meeting is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return meeting


@router.delete("/{meeting_id}")
def delete_meeting(meeting_id: str):

    if not meeting_module.meeting_store.delete_meeting(meeting_id=meeting_id):
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"deleted": meeting_id}