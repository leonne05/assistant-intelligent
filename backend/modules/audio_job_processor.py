import time


class AudioJobProcessor:
    """Classe mère des traitements d'un long audio (cours ou réunion) : elle ne s'utilise pas directement.

    Elle découpe l'audio en morceaux, transcrit chaque morceau (avec de nouvelles tentatives
    si le service est occupé) et suit l'avancement dans un « job ».
    Chaque classe fille dit comment transcrire un morceau et quoi faire après.
    """

    def __init__(self, splitter, llm_client):

        if type(self) is AudioJobProcessor:
            raise TypeError("AudioJobProcessor est une classe mère : crée plutôt une de ses classes filles.")

        self.splitter = splitter
        self.llm_client = llm_client
        self.jobs = {}

        self.max_audio_bytes = 600 * 1024 * 1024
        self.tokens_needed = 5000
        self.max_attempts = 3
        self.retry_wait = 30

        self.busy_statuses = ["splitting", "transcribing"]
        self.consent_message = "Autorisation refusée : je ne transcris pas sans ton accord."
        self.busy_message = "Un audio est déjà en cours de traitement."


    # --- À remplir par les classes filles ---

    def transcribe_one_part(self, target_id, part_name, part_bytes):
        raise NotImplementedError("La classe fille doit transcrire un morceau d'audio.")


    def wait_for_budget(self):
        """Attend que le service d'IA accepte un nouveau morceau (pour ne pas dépasser la limite d'utilisation)."""
        self.llm_client.wait_for_budget(tokens=self.tokens_needed)


    def after_transcription(self, target_id, job):
        """Étape facultative après la transcription (par défaut : rien)."""


    # --- Déroulement commun ---

    def check_audio(self, audio_bytes, user_consent):

        if not user_consent:
            raise PermissionError(self.consent_message)

        if len(audio_bytes) == 0:
            raise ValueError("Le fichier audio est vide.")

        if len(audio_bytes) > self.max_audio_bytes:
            raise ValueError("Le fichier audio dépasse 600 Mo.")


    def start_job(self, target_id, audio_file_name, audio_bytes, user_consent, **extra_fields):

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)

        job = self.jobs.get(target_id)

        if job is not None and job["status"] in self.busy_statuses:
            raise ValueError(self.busy_message)

        self.jobs[target_id] = {
            "file_name": audio_file_name,
            "status": "splitting",
            "part_count": 0,
            "done_parts": 0,
            **extra_fields,
            "error": None,
        }

        return self.jobs[target_id]


    def run_job(self, target_id, audio_file_name, audio_bytes):

        job = self.jobs[target_id]

        try:
            parts = self.splitter.split(audio_file_name=audio_file_name, audio_bytes=audio_bytes)

            job["part_count"] = len(parts)
            job["status"] = "transcribing"

            for index, (part_name, part_bytes) in enumerate(parts):
                self.transcribe_part(target_id=target_id, part_name=part_name, part_bytes=part_bytes)
                job["done_parts"] = index + 1

            self.after_transcription(target_id=target_id, job=job)

            job["status"] = "done"

        except Exception as error:
            job["status"] = "error"
            job["error"] = str(error)


    def transcribe_part(self, target_id, part_name, part_bytes):

        for attempt in range(self.max_attempts):
            try:
                self.wait_for_budget()

                return self.transcribe_one_part(target_id=target_id, part_name=part_name, part_bytes=part_bytes)
            except (PermissionError, ValueError):
                raise
            except Exception:
                if attempt == self.max_attempts - 1:
                    raise

                time.sleep(self.retry_wait)


    def get_job(self, target_id):
        return self.jobs.get(target_id)