from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional

from modules.meetings.meeting_session import MeetingSession
from modules.meetings.planning_routes import simulated_agenda
from modules.meetings.routes import meeting_audio_processor, meetings_service
from modules.study.lesson_schedule import LessonScheduleWatcher
from modules.study.lesson_session import LessonSession
from modules.study.routes import study_module


meeting_live_router = APIRouter(prefix="/live/meetings", tags=["live-meetings"])
lesson_live_router = APIRouter(prefix="/live/lessons", tags=["live-lessons"])

meeting_session = MeetingSession(meetings_service=meetings_service, audio_processor=meeting_audio_processor)
lesson_session = LessonSession(
    course_store=study_module.course_store,
    course_transcriber=study_module.course_transcriber,
    subject_manager=study_module.subject_manager,
    lesson_processor=study_module.lesson_processor,
)
lesson_schedule_watcher = LessonScheduleWatcher(agenda_source=simulated_agenda)



class MeetingPropose(BaseModel):
    owner: Optional[str] = None


class MeetingAnswer(BaseModel):
    accepted: bool
    everyone_agrees: bool = False


class LessonPropose(BaseModel):
    subject: str
    lesson_number: Optional[int] = None


class LessonAnswer(BaseModel):
    accepted: bool



def call_session(function, **kwargs):
    """Appelle une action de la séance et transforme les erreurs en réponses claires."""

    try:
        result = function(**kwargs)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Réunion ou cours introuvable.")

    return result


def add_common_routes(router, session):
    """Les routes identiques pour les réunions et les cours : audio, pause, reprise, arrêt, statut."""

    @router.post("/{target_id}/audio")
    def add_audio(target_id: str, audio_file: UploadFile = File(...)):
        return call_session(
            session.add_audio,
            target_id=target_id,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_file.file.read(),
        )

    @router.post("/{target_id}/pause")
    def pause(target_id: str):
        return call_session(session.pause, target_id=target_id)

    @router.post("/{target_id}/resume")
    def resume(target_id: str):
        return call_session(session.resume, target_id=target_id)

    @router.post("/{target_id}/stop")
    def stop(target_id: str, background_tasks: BackgroundTasks):

        status = call_session(session.stop, target_id=target_id)

        if status["state"] == "finishing":
            background_tasks.add_task(session.run_finish, target_id=target_id)

        return status

    @router.get("/{target_id}/status")
    def get_status(target_id: str):

        status = session.get_status(target_id=target_id)

        if status is None:
            raise HTTPException(status_code=404, detail="Aucune séance pour ce cours ou cette réunion.")

        return status


add_common_routes(router=meeting_live_router, session=meeting_session)
add_common_routes(router=lesson_live_router, session=lesson_session)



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


@lesson_live_router.get("/now")
def get_current_lesson():

    event = lesson_schedule_watcher.find_current_lesson()

    if event is None:
        return {"found": False, "event": None, "question": None}

    return {
        "found": True,
        "event": event,
        "question": lesson_session.write_question(subject=event["title"]),
    }


@lesson_live_router.post("/propose")
def propose_lesson_session(request: LessonPropose):
    return call_session(lesson_session.propose_lesson, subject=request.subject, lesson_number=request.lesson_number)


@lesson_live_router.post("/{course_id}/answer")
def answer_lesson_session(course_id: str, request: LessonAnswer):
    return call_session(lesson_session.answer, target_id=course_id, accepted=request.accepted)


@lesson_live_router.post("/{course_id}/finish")
def finish_lesson_session(
    course_id: str,
    background_tasks: BackgroundTasks,
    pdf_file: Optional[UploadFile] = File(None),
):
    """Après l'arrêt du cours : envoie le PDF du cours s'il y en a un, ou rien pour un résumé du cours seul."""

    call_session(
        lesson_session.require_state,
        target_id=course_id,
        allowed_states=["stopped"],
        error_message="La séance doit d'abord être arrêtée.",
    )

    pdf_groups = []

    if pdf_file is not None and pdf_file.filename:
        try:
            pdf_groups = study_module.pdf_processor.prepare_pdf(
                course_id=course_id,
                pdf_file_name=pdf_file.filename,
                pdf_bytes=pdf_file.file.read(),
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

    status = call_session(lesson_session.begin_finish, target_id=course_id, extra=pdf_groups)
    background_tasks.add_task(lesson_session.run_finish, target_id=course_id)

    return {**status, "has_pdf": bool(pdf_groups)}