from datetime import date
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional

from modules.study.study_instance import study_module


# Quiz : création, correction, lacunes et répétition espacée.
router = APIRouter(prefix="/study", tags=["study-quiz"])



class QuizRequest(BaseModel):
    question_count: int = Field(default=5, ge=1, le=10)
    topics: Optional[List[str]] = None


class QuizAnswers(BaseModel):
    answers: List[Optional[int]]



@router.post("/courses/{course_id}/quiz")
def create_quiz(course_id: str, request: QuizRequest):

    try:
        quiz = study_module.quiz_maker.generate_quiz(
            course_id=course_id,
            question_count=request.question_count,
            topics=request.topics,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible ou le quiz est invalide, réessaie dans une minute.")

    if quiz is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return quiz


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: str):
    quiz = study_module.quiz_maker.get_quiz(quiz_id=quiz_id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    return quiz


@router.post("/quizzes/{quiz_id}/answers")
def correct_quiz(quiz_id: str, request: QuizAnswers):

    try:
        correction = study_module.quiz_corrector.correct_quiz(quiz_id=quiz_id, answers=request.answers)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if correction is None:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    study_module.quiz_archive.record_correction(quiz_id=quiz_id, correction=correction)

    return correction


@router.get("/gaps")
def get_gaps(course_id: Optional[str] = None):
    return {"gaps": study_module.gap_tracker.get_gaps(course_id=course_id)}


@router.delete("/gaps")
def clear_gaps():
    study_module.gap_tracker.clear_gaps()
    return {"cleared": True}


@router.get("/revision")
def get_revision_plan(course_id: Optional[str] = None, on_date: Optional[str] = None):

    try:
        plan_date = date.fromisoformat(on_date) if on_date else None
    except ValueError:
        raise HTTPException(status_code=400, detail="La date doit être au format AAAA-MM-JJ, par exemple 2026-11-10.")

    return study_module.review_scheduler.get_revision_plan(course_id=course_id, on_date=plan_date)