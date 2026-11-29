from modules.meetings.report_tool import ReportTool


class ReportExporter(ReportTool):
    """Transforme le compte rendu en fichier à télécharger : PDF, Word (DOCX) ou Markdown."""

    def __init__(self, meeting_store, file_maker):
        super().__init__(meeting_store=meeting_store)
        self.file_maker = file_maker


    def export(self, meeting_id, file_format):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        self.file_maker.check_format(file_format=file_format)

        title = meeting["title"]
        safe_name = self.file_maker.safe_name(text=title, default="reunion")

        return self.file_maker.make_file(
            markdown=report["text"],
            title=title,
            file_format=file_format,
            file_name=f"jarvis_{safe_name}_compte_rendu",
        )