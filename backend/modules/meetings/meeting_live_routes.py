from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from modules.listening_routes import add_common_routes, call_session
from modules.meetings.meeting_instance import meeting_module
from modules.meetings.meeting_session import MeetingSession


# Écoute en direct d'une réunion : proposer, répondre, puis les routes communes (audio, pause, arrêt...).
meeting_live_router = APIRouter(prefix="/live/meetings", tags=["live-meetings"])
meeting_session = MeetingSession(
    meeting_store=meeting_module.meeting_store,
    consent_manager=meeting_module.consent_manager,
    meeting_transcriber=meeting_module.meeting_transcriber,
    audio_processor=meeting_module.meeting_audio_processor,
)



class MeetingPropose(BaseModel):
    owner: Optional[str] = None


class MeetingAnswer(BaseModel):
    accepted: bool
    everyone_agrees: bool = False



add_common_routes(router=meeting_live_router, session=meeting_session)


@meeting_live_router.post("/{meeting_id}/propose")
def propose_meeting_session(meeting_id: str, request: MeetingPropose):
    return call_session(meeting_session.propose, target_id=meeting_id, owner=request.owner)


@meeting_live_router.post("/{meeting_id}/answer")
def answer_meeting_session(meeting_id: str, request: MeetingAnswer):
    return call_session(
        meeting_session.answer,
        target_id=meeting_id,
        accepted=request.accepted,
        everyone_agrees=request.everyone_agrees,
    )