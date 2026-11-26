import time


class MeetingAudioProcessor:
    def __init__(self, meetings_service, splitter, appointment_detector=None):
        self.meetings_service = meetings_service
        self.splitter = splitter
        self.appointment_detector = appointment_detector
        self.jobs = {}

        self.max_audio_bytes = 600 * 1024 * 1024
        self.tokens_needed = 5000
        self.max_attempts = 3
        self.retry_wait = 30


    def prepare(self, meeting_id, audio_file_name, audio_bytes, user_consent, auto_report=True):

        meeting = self.meetings_service.meetings.get(meeting_id)

        if meeting is None:
            return None

        if not user_consent:
            raise PermissionError("Autorisation refusée : je n'enregistre pas sans ton accord.")

        self.meetings_service.check_participants_consent(meeting=meeting)

        if len(audio_bytes) == 0:
            raise ValueError("Le fichier audio est vide.")

        if len(audio_bytes) > self.max_audio_bytes:
            raise ValueError("Le fichier audio dépasse 600 Mo.")

        job = self.jobs.get(meeting_id)

        if job is not None and job["status"] in ("splitting", "transcribing", "reporting", "detecting"):
            raise ValueError("Un audio est déjà en cours de traitement pour cette réunion.")

        self.jobs[meeting_id] = {
            "file_name": audio_file_name,
            "status": "splitting",
            "part_count": 0,
            "done_parts": 0,
            "auto_report": auto_report,
            "report_error": None,
            "appointment_error": None,
            "error": None,
        }

        return self.jobs[meeting_id]


    def process(self, meeting_id, audio_file_name, audio_bytes):

        job = self.jobs[meeting_id]

        try:
            parts = self.splitter.split(audio_file_name=audio_file_name, audio_bytes=audio_bytes)

            job["part_count"] = len(parts)
            job["status"] = "transcribing"

            for index, (part_name, part_bytes) in enumerate(parts):
                self.transcribe_part(meeting_id=meeting_id, part_name=part_name, part_bytes=part_bytes)
                job["done_parts"] = index + 1

            self.build_outputs(meeting_id=meeting_id, job=job)

            job["status"] = "done"

        except Exception as error:
            job["status"] = "error"
            job["error"] = str(error)


    def build_outputs(self, meeting_id, job):

        if job["auto_report"]:
            job["status"] = "reporting"
            self.write_report(meeting_id=meeting_id, job=job)

        if self.appointment_detector is not None:
            job["status"] = "detecting"
            self.detect_appointments(meeting_id=meeting_id, job=job)


    def finish_live(self, meeting_id):
        """Fin d'une réunion écoutée en direct : compte rendu et rendez-vous, comme pour un audio envoyé."""

        meeting = self.meetings_service.meetings.get(meeting_id)

        if meeting is None or not meeting["chunks"]:
            raise ValueError("Aucune parole n'a été transcrite pour cette réunion.")

        job = {
            "file_name": "écoute en direct",
            "status": "reporting",
            "part_count": meeting["chunk_count"],
            "done_parts": meeting["chunk_count"],
            "auto_report": True,
            "report_error": None,
            "appointment_error": None,
            "error": None,
        }
        self.jobs[meeting_id] = job

        try:
            self.build_outputs(meeting_id=meeting_id, job=job)
            job["status"] = "done"
        except Exception as error:
            job["status"] = "error"
            job["error"] = str(error)
            raise


    def write_report(self, meeting_id, job):

        try:
            self.meetings_service.generate_report(meeting_id=meeting_id)
        except Exception as error:
            job["report_error"] = str(error)


    def detect_appointments(self, meeting_id, job):

        try:
            result = self.appointment_detector.detect(meeting_id=meeting_id)

            if result["failed_chunks"]:
                job["appointment_error"] = f"{result['failed_chunks']} extrait(s) n'ont pas pu être analysés."
        except Exception as error:
            job["appointment_error"] = str(error)


    def transcribe_part(self, meeting_id, part_name, part_bytes):

        for attempt in range(self.max_attempts):
            try:
                self.meetings_service.llm_client.wait_for_budget(tokens=self.tokens_needed)

                return self.meetings_service.transcribe_chunk(
                    meeting_id=meeting_id,
                    audio_file_name=part_name,
                    audio_bytes=part_bytes,
                    user_consent=True,
                )
            except (PermissionError, ValueError):
                raise
            except Exception:
                if attempt == self.max_attempts - 1:
                    raise

                time.sleep(self.retry_wait)


    def get_status(self, meeting_id):

        job = self.jobs.get(meeting_id)

        if job is None:
            return None

        meeting = self.meetings_service.meetings.get(meeting_id)

        return {**job, "chunk_count": meeting["chunk_count"] if meeting else 0}