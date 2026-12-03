import os
import re


class OcrReader:
    """Lit le texte des PDF scannés, des images d'un PDF et des photos (tableau, notes) avec Mistral OCR."""

    def __init__(self, llm_client):
        self.llm_client = llm_client
        self.image_types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


    def is_image(self, file_name):
        return os.path.splitext(file_name or "")[1].lower() in self.image_types


    def get_mime_type(self, file_name):

        if self.is_image(file_name=file_name):
            return self.image_types[os.path.splitext(file_name)[1].lower()]

        return "application/pdf"


    def clean_page(self, markdown):
        """Retire les liens vers les images découpées par l'OCR (« ![img-0.jpeg](img-0.jpeg) »), garde le texte."""

        return re.sub(r"!\[[^\]]*\]\([^)]*\)", "", markdown or "").strip()


    def read(self, document_bytes, file_name):

        pages = self.llm_client.read_document(
            document_bytes=document_bytes,
            mime_type=self.get_mime_type(file_name=file_name),
        )
        text = ""

        for page_number, page_markdown in enumerate(pages, start=1):
            page_text = self.clean_page(markdown=page_markdown)

            if page_text:
                text += f"[Page {page_number}]\n{page_text}\n\n"

        return text