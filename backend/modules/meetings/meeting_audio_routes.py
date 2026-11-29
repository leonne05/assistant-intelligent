from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from modules.meetings.meeting_instance import meeting_module


# Audio d'une réunion : un morceau à la fois, ou un long enregistrement découpé.
router = APIRouter(prefix="/meetings", tags=["meetings-audio"])



@router.post("/{meeting_id}/chunks")
def transcribe_chunk(
    meeting_id: str,
    audio_file: UploadFile = File(...),
    user_consent: bool = Form(...),
    chunk_index: str = Form(""),
):
    audio_bytes = audio_file.file.read()

    if chunk_index.strip() and not chunk_index.strip().isdigit():
        raise HTTPException(status_code=400, detail="Le numéro du morceau doit être un nombre entier.")

    try:
        result = meeting_module.meeting_transcriber.transcribe_chunk(
            meeting_id=meeting_id,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
            chunk_index=int(chunk_index) if chunk_index.strip() else None,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return result


@router.post("/{meeting_id}/audio")
def upload_meeting_audio(
    meeting_id: str,
    background_tasks: BackgroundTasks,
    audio_file: UploadFile = File(...),
    user_consent: bool = Form(...),
    auto_report: bool = Form(True),
):
    audio_bytes = audio_file.file.read()

    try:
        job = meeting_module.meeting_audio_processor.prepare(
            meeting_id=meeting_id,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
            auto_report=auto_report,
        )
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if job is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    background_tasks.add_task(
        meeting_module.meeting_audio_processor.process,
        meeting_id=meeting_id,
        audio_file_name=audio_file.filename,
        audio_bytes=audio_bytes,
    )

    return {"meeting_id": meeting_id, **job}


@router.get("/{meeting_id}/audio")
def get_meeting_audio_status(meeting_id: str):
    status = meeting_module.meeting_audio_processor.get_status(meeting_id=meeting_id)

    if status is None:
        raise HTTPException(status_code=404, detail="Aucun audio envoyé pour cette réunion.")

    return {"meeting_id": meeting_id, **status}