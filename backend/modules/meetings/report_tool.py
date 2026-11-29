from datetime import datetime

from modules.meetings.meeting_tool import MeetingTool


class ReportTool(MeetingTool):
    """Classe mère des outils qui travaillent sur un compte rendu déjà rédigé : elle ne s'utilise pas directement.

    Elle sait retrouver la réunion et son compte rendu, et remettre le compte rendu en brouillon après un changement.
    """

    def __init__(self, meeting_store):

        if type(self) is ReportTool:
            raise TypeError("ReportTool est une classe mère : crée plutôt une de ses classes filles.")

        super().__init__(meeting_store=meeting_store)


    def get_meeting_and_report(self, meeting_id):

        meeting = self.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None, None

        if meeting["report"] is None:
            raise ValueError("Cette réunion n'a pas encore de compte rendu.")

        return meeting, meeting["report"]


    def mark_as_draft(self, report):
        report["status"] = "draft"
        report.pop("validated_at", None)
        report["edited_at"] = datetime.now().isoformat(timespec="seconds")