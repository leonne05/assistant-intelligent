import base64
from dotenv import load_dotenv
import os
import threading
import time

load_dotenv()



class LlmClient:
    """Parle à Mistral : texte (chat), transcription audio (Voxtral) et lecture des documents scannés et des images (OCR)."""

    def __init__(self):
        self.text_model = os.environ.get("MISTRAL_TEXT_MODEL", "mistral-small-latest")
        self.audio_model = "voxtral-mini-latest"
        self.ocr_model = "mistral-ocr-latest"

        self.mistral_client = None
        self.token_log = []
        self.tokens_per_minute = 200000

        self.mistral_interval = 1.1
        self.last_mistral_call = 0
        self.pace_lock = threading.Lock()


    @staticmethod
    def read_file(file_path):
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()


    @staticmethod
    def estimate_tokens(text):
        return len(text) // 3 + 1


    @staticmethod
    def extract_text(content):

        if isinstance(content, str):
            return content

        return "".join(chunk.text for chunk in content if getattr(chunk, "type", None) == "text")


    def get_mistral_client(self):

        if self.mistral_client is None:
            try:
                from mistralai.client import Mistral
            except ImportError:
                from mistralai import Mistral

            try:
                self.mistral_client = Mistral(api_key=os.environ["MISTRAL_KEY"], timeout_ms=120000)
            except TypeError:
                self.mistral_client = Mistral(api_key=os.environ["MISTRAL_KEY"])

        return self.mistral_client


    def pace_mistral(self):

        with self.pace_lock:
            wait = self.mistral_interval - (time.time() - self.last_mistral_call)

            if wait > 0:
                time.sleep(wait)

            self.last_mistral_call = time.time()


    def record_tokens(self, tokens):
        self.token_log.append((time.time(), tokens))


    def wait_for_budget(self, tokens):

        if tokens > self.tokens_per_minute:
            raise ValueError("Le texte est trop long pour être envoyé en une seule fois.")

        while True:
            now = time.time()
            self.token_log = [(moment, used) for (moment, used) in self.token_log if now - moment < 60]
            tokens_used = sum(used for (moment, used) in self.token_log)

            if tokens_used + tokens <= self.tokens_per_minute:
                return

            time.sleep(5)


    def complete(self, messages):

        self.pace_mistral()

        response = self.get_mistral_client().chat.complete(
            model=self.text_model,
            messages=messages,
        )

        return self.extract_text(content=response.choices[0].message.content)


    def ask(self, context, text_interaction):

        response = self.complete(
            messages=[
                {
                    "role": "system",
                    "content": context
                },
                {
                    "role": "user",
                    "content": text_interaction,
                }
            ],
        )

        self.record_tokens(tokens=self.estimate_tokens(text=context + text_interaction + response))

        return response


    def ask_with_history(self, context, history, text_interaction):

        messages = [{"role": "system", "content": context}] + history + [{"role": "user", "content": text_interaction}]

        response = self.complete(messages=messages)

        history_text = "".join(message["content"] for message in history)
        self.record_tokens(tokens=self.estimate_tokens(text=context + history_text + text_interaction + response))

        return response


    def ask_paced(self, context, text_interaction):

        needed_tokens = self.estimate_tokens(text=context + text_interaction) + 1500
        self.wait_for_budget(tokens=needed_tokens)

        for attempt in range(3):
            try:
                return self.ask(context=context, text_interaction=text_interaction)
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(20)


    def build_context_bias(self, vocabulary):
        """Voxtral n'accepte que des mots seuls (pas d'espace ni de virgule), 100 au maximum."""

        words = []

        for term in vocabulary:
            for word in term.replace(",", " ").split():
                if word.lower() not in [kept.lower() for kept in words]:
                    words.append(word)

        return words[:100]


    def transcribe(self, audio_file_name, audio_bytes, language, vocabulary=None):
        """Transcrit un audio avec Voxtral ; le vocabulaire du cours l'aide à bien écrire les mots techniques."""

        self.pace_mistral()

        options = {}

        if vocabulary:
            options["context_bias"] = self.build_context_bias(vocabulary=vocabulary)

        try:
            transcription = self.get_mistral_client().audio.transcriptions.complete(
                model=self.audio_model,
                file={"content": audio_bytes, "file_name": audio_file_name},
                language=language,
                **options,
            )
        except TypeError:
            transcription = self.get_mistral_client().audio.transcriptions.complete(
                model=self.audio_model,
                file={"content": audio_bytes, "file_name": audio_file_name},
                language=language,
            )

        return transcription.text


    def read_document(self, document_bytes, mime_type):
        """Lit un PDF ou une image avec Mistral OCR ; renvoie le texte de chaque page, en markdown."""

        self.pace_mistral()

        document_type = "document_url" if mime_type == "application/pdf" else "image_url"
        data_url = f"data:{mime_type};base64," + base64.b64encode(document_bytes).decode("utf-8")

        response = self.get_mistral_client().ocr.process(
            model=self.ocr_model,
            document={"type": document_type, document_type: data_url},
            include_image_base64=False,
        )

        return [page.markdown for page in response.pages]