from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel
from typing import List, Optional

from modules.meetings.meeting_instance import meeting_module


# Compte rendu validé : envoi aux participants, messages envoyés, export et texte à lire.
router = APIRouter(prefix="/meetings", tags=["meetings-report-send"])



class ReportSend(BaseModel):
    confirm: bool
    recipients: Optional[List[str]] = None



@router.post("/{meeting_id}/report/send")
def send_report(meeting_id: str, request: ReportSend):

    if not request.confirm:
        raise HTTPException(status_code=403, detail="Envoi annulé : il faut confirmer l'envoi (confirm à true).")

    try:
        result = meeting_module.report_manager.send(meeting_id=meeting_id, recipients=request.recipients)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return result


@router.get("/{meeting_id}/outbox")
def get_outbox(meeting_id: str):
    outbox = meeting_module.report_manager.get_outbox(meeting_id=meeting_id)

    if outbox is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"meeting_id": meeting_id, "messages": outbox}


@router.get("/{meeting_id}/report/export")
def export_report(meeting_id: str, file_format: str = Query("pdf", alias="format")):

    try:
        exported = meeting_module.report_manager.export(meeting_id=meeting_id, file_format=file_format or "pdf")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if exported is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return Response(
        content=exported["data"],
        media_type=exported["media_type"],
        headers={"Content-Disposition": f'attachment; filename="{exported["file_name"]}"'},
    )


@router.post("/{meeting_id}/report/approve")
def approve_and_send_report(meeting_id: str, request: ReportSend):

    if not request.confirm:
        raise HTTPException(status_code=403, detail="Envoi annulé : il faut confirmer l'envoi (confirm à true).")

    try:
        result = meeting_module.report_manager.approve_and_send(meeting_id=meeting_id, recipients=request.recipients)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return result


@router.get("/{meeting_id}/report/spoken-text")
def get_report_spoken_text(meeting_id: str):

    try:
        meeting, report = meeting_module.report_manager.get_meeting_and_report(meeting_id=meeting_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if meeting is None:
        raise HTTPException(status_code=404, detail="Réunion introuvable.")

    return {"meeting_id": meeting_id, "spoken_text": meeting_module.spoken_text_builder.build(markdown=report["text"])}