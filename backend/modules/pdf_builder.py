import io

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate

from modules.document_builder import DocumentBuilder


class PdfBuilder(DocumentBuilder):
    """Fabrique un fichier PDF à partir d'un texte Markdown (titres, paragraphes, listes, gras)."""

    def __init__(self):
        super().__init__()

        self.replacements = {
            "→": "->", "←": "<-", "≥": ">=", "≤": "<=", "≠": "!=", "≈": "~",
            "−": "-", "√": "racine ", "∞": "infini", "π": "pi", "∑": "somme",
            "’": "'", "“": '"', "”": '"', " ": " ", " ": " ",
        }

        self.body_style = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=15, spaceAfter=6)
        self.heading_styles = {
            level: ParagraphStyle(
                f"heading{level}", fontName="Helvetica-Bold", fontSize=size, leading=size + 4,
                spaceBefore=12, spaceAfter=6, keepWithNext=1,
            )
            for level, size in {1: 20, 2: 15, 3: 12.5, 4: 11}.items()
        }


    def clean_pdf_text(self, text):

        for old, new in self.replacements.items():
            text = text.replace(old, new)

        clean_chars = []

        for char in text:
            try:
                char.encode("cp1252")
                clean_chars.append(char)
            except UnicodeEncodeError:
                clean_chars.append("?")

        return "".join(clean_chars)


    def to_pdf_markup(self, text):

        markup = ""

        for part, is_bold in self.split_bold(text=self.clean_pdf_text(text=text)):
            part = part.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            markup += f"<b>{part}</b>" if is_bold else part

        return markup


    def build_blocks(self, blocks, title):

        buffer = io.BytesIO()
        document = SimpleDocTemplate(
            buffer, pagesize=A4, title=self.clean_pdf_text(text=title),
            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        )
        story = []

        for block in blocks:
            markup = self.to_pdf_markup(text=block["text"])

            if block["type"] == "heading":
                story.append(Paragraph(markup, self.heading_styles[block["level"]]))

            elif block["type"] == "paragraph":
                story.append(Paragraph(markup, self.body_style))

            else:
                bullet_text = "•" if block["type"] == "bullet" else block["number"] + "."
                style = ParagraphStyle(
                    "list", parent=self.body_style, spaceAfter=3,
                    leftIndent=16 + block["level"] * 14, bulletIndent=block["level"] * 14,
                )
                story.append(Paragraph(markup, style, bulletText=bullet_text))

        document.build(story)

        return buffer.getvalue()