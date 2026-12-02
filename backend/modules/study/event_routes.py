from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Literal

from modules.study.study_instance import study_module


# Échéances (devoirs, examens) trouvées dans les cours, et propositions de révision.
router = APIRouter(prefix="/study", tags=["study-events"])



class EventDecision(BaseModel):
    status: Literal["approved", "rejected"]


class RevisionAnswer(BaseModel):
    accept: bool
    minutes_per_day: int = 60



@router.post("/courses/{course_id}/events/detect")
def detect_course_events(course_id: str):

    try:
        new_events = study_module.event_detector.detect_course_events(course_id=course_id)
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible, réessaie dans une minute.")

    if new_events is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "new_events": new_events}


@router.get("/courses/{course_id}/events")
def get_course_events(course_id: str):
    events = study_module.event_detector.get_events(course_id=course_id)

    if events is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "events": events}


@router.patch("/courses/{course_id}/events/{event_id}")
def decide_course_event(course_id: str, event_id: str, decision: EventDecision):

    try:
        event = study_module.event_detector.decide_event(course_id=course_id, event_id=event_id, status=decision.status)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if event is None:
        raise HTTPException(status_code=404, detail="Cours ou événement introuvable.")

    return {**event, "revision_offer": study_module.revision_offers.get_offer(course_id=course_id, event=event)}


@router.get("/revision-offers")
def list_revision_offers():
    return {"offers": study_module.revision_offers.list_offers()}


@router.post("/courses/{course_id}/events/{event_id}/revision")
def answer_revision_offer(course_id: str, event_id: str, answer: RevisionAnswer, background_tasks: BackgroundTasks):

    try:
        result = study_module.revision_offers.answer(
            course_id=course_id,
            event_id=event_id,
            accept=answer.accept,
            minutes_per_day=answer.minutes_per_day,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Cours ou événement introuvable.")

    if result["plan"] is None:
        return {"revision": result["revision"], "plan_id": None}

    background_tasks.add_task(study_module.revision_plan_builder.process, plan_id=result["plan"]["plan_id"])

    return {"revision": result["revision"], "plan_id": result["plan"]["plan_id"], "status": "processing"}