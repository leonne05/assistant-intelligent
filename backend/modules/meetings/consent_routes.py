from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from modules.meetings.meeting_instance import meeting_module


# Accord des participants : chacun dit s'il accepte que la réunion soit enregistrée.
router = APIRouter(prefix="/meetings", tags=["meetings-consent"])



class ConsentDecision(BaseModel):
    participant: str
    accepted: bool



@router.post("/{meeting_id}/consent")
def set_consent(meeting_id: str, decision: ConsentDecision):

    try:
        meeting = meeting_module.consent_manager.set_consent(
            meeting_id=meeting_id,
            participant_name=decision.participant,
            accepted=decision.accepted,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if meeting is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return meeting