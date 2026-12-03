from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional

from modules.study.study_instance import study_module


# Matières et leçons : créer, lister, supprimer, ajouter une leçon complète.
router = APIRouter(prefix="/study", tags=["study-subjects"])



class SubjectRequest(BaseModel):
    name: str


class CourseSubject(BaseModel):
    subject: str
    lesson_number: Optional[int] = None



@router.post("/subjects")
def create_subject(request: SubjectRequest):

    try:
        subject = study_module.subject_manager.create_subject(name=request.name)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return subject


@router.get("/subjects")
def list_subjects():
    return study_module.subject_manager.list_subjects()


@router.delete("/subjects/{subject}")
def delete_subject(subject: str, delete_lessons: bool = False):

    try:
        deleted = study_module.subject_manager.delete_subject(name=subject, delete_lessons=delete_lessons)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if deleted is None:
        raise HTTPException(status_code=404, detail="Matière introuvable.")

    return deleted


def prepare_lesson_files(course_id, audios, pdf_file_name, pdf_bytes, user_consent, vocabulary):
    """Vérifie les audios, découpe le PDF et enregistre le vocabulaire ; supprime la leçon en cas d'erreur."""

    pdf_groups = []

    try:
        if audios:
            study_module.lesson_processor.check_audios(audios=audios, user_consent=user_consent)

        if pdf_bytes:
            pdf_groups = study_module.pdf_processor.prepare_pdf(
                course_id=course_id,
                pdf_file_name=pdf_file_name,
                pdf_bytes=pdf_bytes,
            )

        if vocabulary.strip():
            study_module.vocabulary_manager.set_vocabulary(course_id=course_id, terms=vocabulary.split(","))
    except (PermissionError, ValueError) as error:
        study_module.course_store.delete_course(course_id=course_id)

        if isinstance(error, PermissionError):
            raise HTTPException(status_code=403, detail=str(error))

        raise HTTPException(status_code=400, detail=str(error))

    return pdf_groups


def read_lesson_number(lesson_number):

    if not lesson_number.strip():
        return None

    if not lesson_number.strip().isdigit():
        raise HTTPException(status_code=400, detail="Le numéro de la leçon doit être un nombre entier.")

    return int(lesson_number)


def read_uploads(audio_slots, pdf_file):
    """Lit les audios envoyés (en ignorant les cases vides) et le PDF s'il y en a un."""

    audios = [(audio.filename, audio.file.read()) for audio in audio_slots if audio is not None and audio.filename]
    pdf_bytes = pdf_file.file.read() if pdf_file is not None and pdf_file.filename else b""

    return audios, pdf_bytes


@router.post("/subjects/{subject}/lessons")
def add_lesson(
    subject: str,
    background_tasks: BackgroundTasks,
    audio_1: Optional[UploadFile] = File(None),
    audio_2: Optional[UploadFile] = File(None),
    audio_3: Optional[UploadFile] = File(None),
    audio_4: Optional[UploadFile] = File(None),
    audio_5: Optional[UploadFile] = File(None),
    audio_6: Optional[UploadFile] = File(None),
    audio_7: Optional[UploadFile] = File(None),
    audio_8: Optional[UploadFile] = File(None),
    pdf_file: Optional[UploadFile] = File(None),
    user_consent: bool = Form(False),
    lesson_number: str = Form(""),
    vocabulary: str = Form(""),
):
    number = read_lesson_number(lesson_number=lesson_number)
    audios, pdf_bytes = read_uploads(
        audio_slots=[audio_1, audio_2, audio_3, audio_4, audio_5, audio_6, audio_7, audio_8],
        pdf_file=pdf_file,
    )

    try:
        lesson = study_module.subject_manager.add_lesson(subject=subject, lesson_number=number)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    pdf_groups = prepare_lesson_files(
        course_id=lesson["course_id"],
        audios=audios,
        pdf_file_name=pdf_file.filename if pdf_bytes else None,
        pdf_bytes=pdf_bytes,
        user_consent=user_consent,
        vocabulary=vocabulary,
    )

    if audios or pdf_groups:
        study_module.lesson_processor.prepare(course_id=lesson["course_id"], audio_count=len(audios))
        background_tasks.add_task(
            study_module.lesson_processor.process,
            course_id=lesson["course_id"],
            audios=audios,
            pdf_groups=pdf_groups,
        )

    return {
        **lesson,
        "status": "processing" if (audios or pdf_groups) else "empty",
        "audio_count": len(audios),
        "has_pdf": bool(pdf_groups),
    }


@router.get("/courses/{course_id}/lesson-status")
def get_lesson_status(course_id: str):
    status = study_module.lesson_processor.get_status(course_id=course_id)

    if status is None:
        raise HTTPException(status_code=404, detail="Aucun traitement de leçon pour ce cours.")

    return status


@router.patch("/courses/{course_id}/subject")
def assign_course_subject(course_id: str, request: CourseSubject):

    try:
        result = study_module.subject_manager.assign_course(
            course_id=course_id,
            subject=request.subject,
            lesson_number=request.lesson_number,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return result