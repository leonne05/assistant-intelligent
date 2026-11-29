from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel

from modules.study.study_instance import study_module


# Résumés : résumé du cours, PDF, export, et passages marqués.
router = APIRouter(prefix="/study", tags=["study-summaries"])



class MarkRequest(BaseModel):
    text: str



@router.post("/courses/{course_id}/summary")
def summarize_course(course_id: str, redo: bool = False):

    try:
        summary = study_module.course_summarizer.summarize_course(course_id=course_id, redo=redo)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service de résumé est indisponible, réessaie dans une minute.")

    if summary is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "summary": summary}


@router.post("/courses/{course_id}/summary/start")
def start_course_summary(course_id: str, background_tasks: BackgroundTasks, redo: bool = False):

    try:
        job = study_module.course_summarizer.prepare_summary_job(course_id=course_id, redo=redo)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if job is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    background_tasks.add_task(study_module.course_summarizer.process_summary_job, course_id=course_id)

    return {"course_id": course_id, **job}


@router.get("/courses/{course_id}/summary/status")
def get_course_summary_status(course_id: str):
    status = study_module.course_summarizer.get_summary_status(course_id=course_id)

    if status is None:
        raise HTTPException(status_code=404, detail="Aucun résumé en cours ou terminé pour ce cours.")

    return {"course_id": course_id, **status}


@router.post("/courses/{course_id}/pdf")
def upload_course_pdf(course_id: str, background_tasks: BackgroundTasks, pdf_file: UploadFile = File(...)):
    pdf_bytes = pdf_file.file.read()

    try:
        pdf_groups = study_module.pdf_processor.prepare_pdf(
            course_id=course_id,
            pdf_file_name=pdf_file.filename,
            pdf_bytes=pdf_bytes,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    background_tasks.add_task(study_module.pdf_processor.process_pdf, course_id=course_id, pdf_groups=pdf_groups)

    return {"course_id": course_id, "status": "processing", "group_count": len(pdf_groups)}


@router.get("/courses/{course_id}/pdf")
def get_course_pdf(course_id: str):
    pdf = study_module.pdf_processor.get_pdf_status(course_id=course_id)

    if pdf is None:
        raise HTTPException(status_code=404, detail="Aucun PDF pour ce cours.")

    return pdf


@router.get("/courses/{course_id}/export")
def export_course(
    course_id: str,
    file_format: str = Query("pdf", alias="format"),
    content: str = "summary",
):
    course = study_module.course_store.get_course(course_id=course_id)

    if course is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    try:
        exported = study_module.course_exporter.export(
            course_id=course_id,
            course=course,
            file_format=file_format or "pdf",
            content=content or "summary",
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return Response(
        content=exported["data"],
        media_type=exported["media_type"],
        headers={"Content-Disposition": f'attachment; filename="{exported["file_name"]}"'},
    )


@router.post("/courses/{course_id}/marks")
def add_course_mark(course_id: str, request: MarkRequest):

    try:
        mark = study_module.course_marks.add_mark(course_id=course_id, text=request.text)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if mark is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return mark


@router.get("/courses/{course_id}/marks")
def list_course_marks(course_id: str):
    marks = study_module.course_marks.list_marks(course_id=course_id)

    if marks is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return {"course_id": course_id, "marks": marks}


@router.delete("/courses/{course_id}/marks/{mark_id}")
def delete_course_mark(course_id: str, mark_id: str):
    deleted = study_module.course_marks.delete_mark(course_id=course_id, mark_id=mark_id)

    if deleted is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    if not deleted:
        raise HTTPException(status_code=404, detail="Passage marqué introuvable.")

    return {"course_id": course_id, "mark_id": mark_id, "deleted": True}


@router.get("/courses/{course_id}/marked-summary")
def get_marked_summary(course_id: str):

    try:
        result = study_module.course_marks.get_marked_summary(course_id=course_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    return result