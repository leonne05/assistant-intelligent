from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from typing import List

from modules.study.study_instance import study_module


# Cours : transcription de l'audio, liste, texte, suppression et vocabulaire.
router = APIRouter(prefix="/study", tags=["study-courses"])



class VocabularyRequest(BaseModel):
    terms: List[str]



@router.post("/transcribe")
def transcribe(audio_file: UploadFile = File(...), user_consent: bool = Form(...)):
    audio_bytes = audio_file.file.read()

    try:
        transcript = study_module.course_transcriber.transcribe_course(
            audio_file_name=audio_file.filename,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {"transcript": transcript}


@router.post("/courses/{course_id}/chunks")
def transcribe_chunk(
    course_id: str,
    chunk_index: str = Form(""),
    audio_file: UploadFile = File(...),
    user_consent: bool = Form(...),
):
    audio_bytes = audio_file.file.read()

    if chunk_index.strip() and not chunk_index.strip().isdigit():
        raise HTTPException(status_code=400, detail="Le numéro du morceau doit être un nombre entier.")

    if chunk_index.strip():
        chunk_number = int(chunk_index)
    else:
        course = study_module.course_store.get_course(course_id=course_id)
        chunk_number = course["chunk_count"] + 1 if course else 1

    try:
        result = study_module.course_transcriber.transcribe_chunk(
            course_id=course_id,
            chunk_index=chunk_number,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return result


@router.post("/courses/{course_id}/audio")
def upload_long_audio(
    course_id: str,
    background_tasks: BackgroundTasks,
    audio_file: UploadFile = File(...),
    user_consent: bool = Form(...),
):
    audio_bytes = audio_file.file.read()

    try:
        study_module.course_audio_processor.prepare(
            course_id=course_id,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    background_tasks.add_task(
        study_module.course_audio_processor.process,
        course_id=course_id,
        audio_file_name=audio_file.filename,
        audio_bytes=audio_bytes,
    )

    return {"course_id": course_id, "status": "splitting"}


@router.get("/courses/{course_id}/audio")
def get_long_audio_status(course_id: str):
    status = study_module.course_audio_processor.get_status(course_id=course_id)

    if status is None:
        raise HTTPException(status_code=404, detail="Aucun audio long en cours pour ce cours.")

    return status


@router.get("/courses")
def list_courses():
    return {"courses": study_module.course_store.list_courses()}


@router.delete("/courses/{course_id}")
def delete_course(course_id: str):
    deleted = study_module.course_store.delete_course(course_id=course_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "deleted": True}


@router.get("/courses/{course_id}/transcript")
def get_course_transcript(course_id: str):
    course = study_module.course_store.get_course(course_id=course_id)

    if course is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "transcript": course["transcript"], "chunk_count": course["chunk_count"]}


@router.put("/courses/{course_id}/vocabulary")
def set_course_vocabulary(course_id: str, request: VocabularyRequest):

    try:
        vocabulary = study_module.vocabulary_manager.set_vocabulary(course_id=course_id, terms=request.terms)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if vocabulary is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "vocabulary": vocabulary}


@router.get("/courses/{course_id}/vocabulary")
def get_course_vocabulary(course_id: str):
    vocabulary = study_module.vocabulary_manager.get_vocabulary(course_id=course_id)

    if vocabulary is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "vocabulary": vocabulary}