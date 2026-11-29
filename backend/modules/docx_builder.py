import io

from docx import Document
from docx.shared import Cm

from modules.document_builder import DocumentBuilder


class DocxBuilder(DocumentBuilder):
    """Fabrique un fichier Word (DOCX) à partir d'un texte Markdown (titres, paragraphes, listes, gras).

    Le titre n'est pas utilisé : un document Word n'en a pas besoin pour s'ouvrir.
    """

    def __init__(self):
        super().__init__()


    def add_runs(self, paragraph, text):

        for part, is_bold in self.split_bold(text=text):
            run = paragraph.add_run(part)
            run.bold = is_bold


    def build_blocks(self, blocks, title):

        document = Document()

        for block in blocks:

            if block["type"] == "heading":
                document.add_heading(text="".join(part for part, is_bold in self.split_bold(text=block["text"])), level=block["level"])

            elif block["type"] == "paragraph":
                self.add_runs(paragraph=document.add_paragraph(), text=block["text"])

            elif block["type"] == "bullet":
                style = "List Bullet" if block["level"] == 0 else f"List Bullet {block['level'] + 1}"
                self.add_runs(paragraph=document.add_paragraph(style=style), text=block["text"])

            else:
                paragraph = document.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(0.9 + block["level"] * 0.6)
                paragraph.paragraph_format.first_line_indent = Cm(-0.6)
                paragraph.add_run(block["number"] + ".  ")
                self.add_runs(paragraph=paragraph, text=block["text"])

        buffer = io.BytesIO()
        document.save(buffer)

        return buffer.getvalue()