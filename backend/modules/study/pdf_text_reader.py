import io

from pypdf import PdfReader


class PdfTextReader:
    """Lit le texte d'un PDF page par page, puis le coupe en groupes assez petits pour l'IA."""

    def __init__(self):
        self.max_pdf_chars = 60000
        self.pdf_group_size = 5000


    def extract_text(self, pdf_bytes):

        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
        except Exception:
            raise ValueError("Impossible de lire ce PDF (fichier abîmé ou protégé).")

        text = ""

        for page_number, page_text in enumerate(pages, start=1):
            if page_text.strip():
                text += f"[Page {page_number}]\n{page_text.strip()}\n\n"

        text = text.encode("utf-8", errors="ignore").decode("utf-8")

        if len(text) < 200:
            raise ValueError("Ce PDF ne contient presque pas de texte (PDF scanné ?).")

        if len(text) > self.max_pdf_chars:
            raise ValueError("Ce PDF est trop long : il dépasse environ 60 000 caractères.")

        return text


    def split_text(self, text):

        pdf_groups = []
        current_group = ""

        for line in text.split("\n"):
            for start in range(0, max(len(line), 1), self.pdf_group_size):
                piece = line[start:start + self.pdf_group_size]

                if current_group and len(current_group) + len(piece) + 1 > self.pdf_group_size:
                    pdf_groups.append(current_group)
                    current_group = ""

                current_group += piece + "\n"

        if current_group.strip():
            pdf_groups.append(current_group)

        return pdf_groups


    def read_groups(self, pdf_bytes):
        return self.split_text(text=self.extract_text(pdf_bytes=pdf_bytes))