from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from modules.listening_routes import add_common_routes, call_session
from modules.meetings.meeting_session import MeetingSession
from modules.meetings.routes import meeting_audio_processor, meetings_service


# Écoute en direct d'une réunion : proposer, répondre, puis les routes communes (audio, pause, arrêt...).
meeting_live_router = APIRouter(prefix="/live/meetings", tags=["live-meetings"])
meeting_session = MeetingSession(meetings_service=meetings_service, audio_processor=meeting_audio_processor)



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