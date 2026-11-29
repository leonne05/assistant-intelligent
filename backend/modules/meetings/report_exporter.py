import re

from modules.meetings.report_tool import ReportTool


class ReportExporter(ReportTool):
    """Transforme le compte rendu en fichier à télécharger : PDF, Word (DOCX) ou Markdown."""

    def __init__(self, meeting_store, exporter):
        super().__init__(meeting_store=meeting_store)
        self.exporter = exporter

        self.formats = {
            "pdf": self.exporter.formats["pdf"],
            "docx": self.exporter.formats["docx"],
            "md": self.exporter.formats["md"],
        }


    def build_file_data(self, report, title, file_format):

        if file_format == "md":
            return report["text"].encode("utf-8")

        blocks = self.exporter.parse_markdown(markdown=report["text"])

        if file_format == "pdf":
            return self.exporter.build_pdf(blocks=blocks, title=title)

        return self.exporter.build_docx(blocks=blocks)


    def export(self, meeting_id, file_format):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        if file_format not in self.formats:
            raise ValueError("Format inconnu : choisis pdf, docx ou md.")

        title = meeting["title"]
        data = self.build_file_data(report=report, title=title, file_format=file_format)

        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "reunion"
        file_info = self.formats[file_format]

        return {
            "file_name": f"jarvis_{safe_name}_compte_rendu.{file_info['extension']}",
            "media_type": file_info["media_type"],
            "data": data,
        }