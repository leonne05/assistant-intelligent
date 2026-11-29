from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional

from modules.meetings.meeting_instance import meeting_module


# Compte rendu : rédaction, lecture, modification, correction et validation.
router = APIRouter(prefix="/meetings", tags=["meetings-report"])



class ReportEdit(BaseModel):
    text: Optional[str] = None
    decisions: Optional[List[str]] = None
    open_points: Optional[List[str]] = None


class ReportCorrection(BaseModel):
    instruction: str = Field(min_length=1, max_length=1000)



@router.post("/{meeting_id}/report")
def generate_report(meeting_id: str):

    try:
        report = meeting_module.report_writer.generate_report(meeting_id=meeting_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service de compte rendu est indisponible, réessaie dans une minute.")

    if report is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return report


@router.get("/{meeting_id}/report")
def get_report(meeting_id: str):
    meeting = meeting_module.meeting_store.get_meeting(meeting_id=meeting_id)

    if meeting is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    if meeting["report"] is None:
        raise HTTPException(status_code=404, detail="Cette réunion n'a pas encore de compte rendu.")

    return meeting["report"]


@router.patch("/{meeting_id}/report")
def edit_report(meeting_id: str, request: ReportEdit):

    try:
        report = meeting_module.report_manager.edit(
            meeting_id=meeting_id,
            text=request.text,
            decisions=request.decisions,
            open_points=request.open_points,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if report is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return report


@router.post("/{meeting_id}/report/correct")
def correct_report(meeting_id: str, request: ReportCorrection):

    try:
        report = meeting_module.report_manager.correct(meeting_id=meeting_id, instruction=request.instruction)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible, réessaie dans une minute.")

    if report is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return report


@router.post("/{meeting_id}/report/validate")
def validate_report(meeting_id: str):

    try:
        report = meeting_module.report_manager.validate(meeting_id=meeting_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if report is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return report