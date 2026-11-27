from fastapi import APIRouter, HTTPException, Query, Response
from typing import Optional

from modules.study.study_instance import study_module


# Bibliothèque : vue d'ensemble et quiz enregistrés.
router = APIRouter(prefix="/study", tags=["study-library"])



@router.get("/library")
def get_library(subject: Optional[str] = None):
    return study_module.study_library.get_library(subject=subject)


@router.get("/library/quizzes")
def list_library_quizzes(subject: Optional[str] = None, course_id: Optional[str] = None):
    return {"quizzes": study_module.study_library.list_quizzes(subject=subject, course_id=course_id)}


@router.get("/library/quizzes/{quiz_id}")
def get_library_quiz(quiz_id: str):
    quiz = study_module.study_library.get_quiz(quiz_id=quiz_id)

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    return quiz


@router.get("/library/quizzes/{quiz_id}/export")
def export_library_quiz(quiz_id: str, file_format: str = Query("pdf", alias="format")):

    try:
        exported = study_module.study_library.export_quiz(quiz_id=quiz_id, file_format=file_format or "pdf")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if exported is None:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    return Response(
        content=exported["data"],
        media_type=exported["media_type"],
        headers={"Content-Disposition": f'attachment; filename="{exported["file_name"]}"'},
    )


@router.delete("/library/quizzes/{quiz_id}")
def delete_library_quiz(quiz_id: str):

    if not study_module.study_library.delete_quiz(quiz_id=quiz_id):
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    return {"quiz_id": quiz_id, "deleted": True}