import io

from pypdf import PdfReader


class PdfTextReader:
    """Lit le texte d'un cours (PDF ou photo), puis le coupe en groupes assez petits pour l'IA.

    Un PDF avec du vrai texte est lu directement. Un PDF scanné, un PDF qui contient des images
    (schémas, tableaux en image) ou une photo passe par l'OCR, qui lit aussi le texte dans les images.
    """

    def __init__(self, ocr_reader):
        self.ocr_reader = ocr_reader

        self.min_text_chars = 200
        self.max_pdf_chars = 60000
        self.pdf_group_size = 5000


    def has_images(self, reader):

        try:
            return any(len(page.images) > 0 for page in reader.pages)
        except Exception:
            return False


    def extract_text(self, pdf_bytes):
        """Lit le texte écrit du PDF ; renvoie aussi s'il contient des images."""

        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
        except Exception:
            raise ValueError("Impossible de lire ce PDF (fichier abîmé ou protégé).")

        text = ""

        for page_number, page_text in enumerate(pages, start=1):
            if page_text.strip():
                text += f"[Page {page_number}]\n{page_text.strip()}\n\n"

        return text, self.has_images(reader=reader)


    def read_with_ocr(self, document_bytes, file_name, fallback_text=""):
        """Lit le document avec l'OCR ; si l'OCR ne répond pas, garde le texte déjà trouvé (s'il suffit)."""

        try:
            text = self.ocr_reader.read(document_bytes=document_bytes, file_name=file_name)
        except Exception:
            text = ""

        if len(text) >= self.min_text_chars:
            return text

        if len(fallback_text) >= self.min_text_chars:
            return fallback_text

        return text


    def read_text(self, document_bytes, file_name):

        if self.ocr_reader.is_image(file_name=file_name):
            text = self.read_with_ocr(document_bytes=document_bytes, file_name=file_name)
        else:
            text, has_images = self.extract_text(pdf_bytes=document_bytes)

            if len(text) < self.min_text_chars or has_images:
                text = self.read_with_ocr(document_bytes=document_bytes, file_name=file_name, fallback_text=text)

        text = text.encode("utf-8", errors="ignore").decode("utf-8")

        if len(text) < self.min_text_chars:
            raise ValueError("Je n'arrive pas à lire assez de texte dans ce document (page vide, photo floue, ou lecture des images indisponible).")

        if len(text) > self.max_pdf_chars:
            raise ValueError("Ce document est trop long : il dépasse environ 60 000 caractères.")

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


    def read_groups(self, document_bytes, file_name):
        return self.split_text(text=self.read_text(document_bytes=document_bytes, file_name=file_name))