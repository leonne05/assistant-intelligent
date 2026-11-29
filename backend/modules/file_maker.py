import re

from modules.docx_builder import DocxBuilder
from modules.pdf_builder import PdfBuilder


class FileMaker:
    """Transforme un texte Markdown en fichier à télécharger (PDF, Word ou Markdown), avec un nom propre."""

    def __init__(self):
        self.formats = {
            "pdf": {"extension": "pdf", "media_type": "application/pdf"},
            "docx": {
                "extension": "docx",
                "media_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            },
            "md": {"extension": "md", "media_type": "text/markdown; charset=utf-8"},
        }
        self.builders = {"pdf": PdfBuilder(), "docx": DocxBuilder()}


    def check_format(self, file_format):

        if file_format not in self.formats:
            raise ValueError("Format inconnu : choisis pdf, docx ou md.")


    def safe_name(self, text, default):
        """Garde seulement les lettres, chiffres, tirets et soulignés, pour un nom de fichier sans surprise."""
        return re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_") or default


    def build_data(self, markdown, title, file_format):

        if file_format == "md":
            return markdown.encode("utf-8")

        return self.builders[file_format].build(markdown=markdown, title=title)


    def make_file(self, markdown, title, file_format, file_name):

        file_info = self.formats[file_format]

        return {
            "file_name": f"{file_name}.{file_info['extension']}",
            "media_type": file_info["media_type"],
            "data": self.build_data(markdown=markdown, title=title, file_format=file_format),
        }