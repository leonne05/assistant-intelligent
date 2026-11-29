from fastapi import APIRouter

from modules.meetings.meeting_routes import router as meeting_router
from modules.meetings.consent_routes import router as consent_router
from modules.meetings.meeting_audio_routes import router as meeting_audio_router
from modules.meetings.report_routes import router as report_router
from modules.meetings.report_action_routes import router as report_action_router
from modules.meetings.report_send_routes import router as report_send_router
from modules.meetings.agenda_routes import router as agenda_router
from modules.meetings.schedule_routes import router as schedule_router
from modules.meetings.agenda_point_routes import router as agenda_point_router
from modules.meetings.preparation_routes import router as preparation_router
from modules.meetings.follow_up_routes import router as follow_up_router
from modules.meetings.appointment_routes import router as appointment_router


# Regroupe les routes du module Réunions (chaque fichier *_routes.py traite un thème).
router = APIRouter()

router.include_router(meeting_router)
router.include_router(consent_router)
router.include_router(meeting_audio_router)
router.include_router(report_router)
router.include_router(report_action_router)
router.include_router(report_send_router)
router.include_router(agenda_router)
router.include_router(schedule_router)
router.include_router(agenda_point_router)
router.include_router(preparation_router)
router.include_router(follow_up_router)
router.include_router(appointment_router)