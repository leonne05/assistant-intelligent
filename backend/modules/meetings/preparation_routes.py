from fastapi import APIRouter, HTTPException

from modules.meetings.meeting_instance import meeting_module


# Fiche de préparation d'une réunion, à lire ou à se faire lire.
router = APIRouter(prefix="/meetings", tags=["meetings-preparation"])



@router.get("/{meeting_id}/preparation")
def get_preparation(meeting_id: str):

    sheet = meeting_module.preparation_builder.build(meeting_id=meeting_id)

    if sheet is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return sheet


@router.get("/{meeting_id}/preparation/spoken-text")
def get_preparation_spoken_text(meeting_id: str):

    sheet = meeting_module.preparation_builder.build(meeting_id=meeting_id)

    if sheet is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"meeting_id": meeting_id, "spoken_text": meeting_module.spoken_text_builder.build(markdown=sheet["text"])}