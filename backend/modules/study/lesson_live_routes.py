from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional

from modules.listening_routes import add_common_routes, call_session
from modules.meetings.meeting_instance import meeting_module
from modules.study.lesson_schedule import LessonScheduleWatcher
from modules.study.lesson_session import LessonSession
from modules.study.study_instance import study_module


# Écoute en direct d'un cours : cours du moment, proposer, répondre, finir avec ou sans PDF.
lesson_live_router = APIRouter(prefix="/live/lessons", tags=["live-lessons"])
lesson_session = LessonSession(
    course_store=study_module.course_store,
    course_transcriber=study_module.course_transcriber,
    subject_manager=study_module.subject_manager,
    lesson_processor=study_module.lesson_processor,
)
lesson_schedule_watcher = LessonScheduleWatcher(agenda_source=meeting_module.simulated_agenda)



class LessonPropose(BaseModel):
    subject: str
    lesson_number: Optional[int] = None


class LessonAnswer(BaseModel):
    accepted: bool



add_common_routes(router=lesson_live_router, session=lesson_session)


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