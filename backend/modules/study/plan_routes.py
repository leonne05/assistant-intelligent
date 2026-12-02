from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Response
from pydantic import BaseModel
from typing import Optional

from modules.study.study_instance import study_module


# Plans de révision jusqu'à l'examen : création, lecture, export, suppression.
router = APIRouter(prefix="/study", tags=["study-plans"])



class RevisionPlanRequest(BaseModel):
    exam_date: str
    minutes_per_day: int = 60
    start_date: Optional[str] = None



@router.post("/subjects/{subject}/revision-plan")
def create_revision_plan(subject: str, request: RevisionPlanRequest, background_tasks: BackgroundTasks):

    try:
        plan = study_module.revision_plan_starter.prepare(
            subject=subject,
            exam_date_text=request.exam_date,
            minutes_per_day=request.minutes_per_day,
            start_date_text=request.start_date,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if plan is None:
        raise HTTPException(status_code=404, detail="Matière introuvable.")

    background_tasks.add_task(study_module.revision_plan_builder.process, plan_id=plan["plan_id"])

    return {"plan_id": plan["plan_id"], "subject": plan["subject"], "status": "processing"}


@router.get("/plans")
def list_revision_plans(subject: Optional[str] = None):
    return {"plans": study_module.revision_plan_store.list_plans(subject=subject)}


@router.get("/plans/{plan_id}")
def get_revision_plan_by_id(plan_id: str):
    plan = study_module.revision_plan_store.get_plan(plan_id=plan_id)

    if plan is None:
        raise HTTPException(status_code=404, detail="Plan introuvable.")

    return plan


@router.get("/plans/{plan_id}/export")
def export_revision_plan(plan_id: str, file_format: str = Query("pdf", alias="format")):

    try:
        exported = study_module.revision_plan_writer.export(plan_id=plan_id, file_format=file_format or "pdf")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if exported is None:
        raise HTTPException(status_code=404, detail="Plan introuvable.")

    return Response(
        content=exported["data"],
        media_type=exported["media_type"],
        headers={"Content-Disposition": f'attachment; filename="{exported["file_name"]}"'},
    )


@router.delete("/plans/{plan_id}")
def delete_revision_plan(plan_id: str):

    if not study_module.revision_plan_store.delete_plan(plan_id=plan_id):
        raise HTTPException(status_code=404, detail="Plan introuvable.")

    return {"plan_id": plan_id, "deleted": True}