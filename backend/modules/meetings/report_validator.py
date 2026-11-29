from datetime import datetime

from modules.meetings.report_tool import ReportTool


class ReportValidator(ReportTool):
    """Valide le compte rendu : sans validation, il ne peut pas être envoyé."""

    def __init__(self, meeting_store):
        super().__init__(meeting_store=meeting_store)


    def validate(self, meeting_id):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        if report.get("details_outdated"):
            raise ValueError("Les décisions et actions ne correspondent plus au texte corrigé : vérifie-les avant de valider.")

        report["status"] = "validated"
        report["validated_at"] = datetime.now().isoformat(timespec="seconds")
        self.save_meeting(meeting_id=meeting_id)

        return report