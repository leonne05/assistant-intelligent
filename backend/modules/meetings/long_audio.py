from modules.audio_job_processor import AudioJobProcessor


class MeetingAudioProcessor(AudioJobProcessor):
    """Transcrit l'audio d'une réunion, puis écrit le compte rendu et cherche les rendez-vous."""

    def __init__(self, meeting_store, llm_client, consent_manager, meeting_transcriber, report_writer, splitter, appointment_detector=None):
        super().__init__(splitter=splitter)
        self.meeting_store = meeting_store
        self.llm_client = llm_client
        self.consent_manager = consent_manager
        self.meeting_transcriber = meeting_transcriber
        self.report_writer = report_writer
        self.appointment_detector = appointment_detector

        self.busy_statuses = ["splitting", "transcribing", "reporting", "detecting"]
        self.consent_message = "Autorisation refusée : je n'enregistre pas sans ton accord."
        self.busy_message = "Un audio est déjà en cours de traitement pour cette réunion."


    def wait_for_budget(self):
        self.llm_client.wait_for_budget(tokens=self.tokens_needed)


    def prepare(self, meeting_id, audio_file_name, audio_bytes, user_consent, auto_report=True):

        meeting = self.meeting_store.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        if not user_consent:
            raise PermissionError(self.consent_message)

        self.consent_manager.check_participants_consent(meeting=meeting)

        return self.start_job(
            target_id=meeting_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
            auto_report=auto_report,
            report_error=None,
            appointment_error=None,
        )


    def process(self, meeting_id, audio_file_name, audio_bytes):
        self.run_job(target_id=meeting_id, audio_file_name=audio_file_name, audio_bytes=audio_bytes)


    def transcribe_one_part(self, target_id, part_name, part_bytes):

        return self.meeting_transcriber.transcribe_chunk(
            meeting_id=target_id,
            audio_file_name=part_name,
            audio_bytes=part_bytes,
            user_consent=True,
        )


    def after_transcription(self, target_id, job):
        self.build_outputs(meeting_id=target_id, job=job)


    def build_outputs(self, meeting_id, job):

        if job["auto_report"]:
            job["status"] = "reporting"
            self.write_report(meeting_id=meeting_id, job=job)

        if self.appointment_detector is not None:
            job["status"] = "detecting"
            self.detect_appointments(meeting_id=meeting_id, job=job)


    def finish_live(self, meeting_id):
        """Fin d'une réunion écoutée en direct : compte rendu et rendez-vous, comme pour un audio envoyé."""

        meeting = self.meeting_store.get_meeting(meeting_id=meeting_id)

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
            self.report_writer.generate_report(meeting_id=meeting_id)
        except Exception as error:
            job["report_error"] = str(error)


    def detect_appointments(self, meeting_id, job):

        try:
            result = self.appointment_detector.detect(meeting_id=meeting_id)

            if result["failed_chunks"]:
                job["appointment_error"] = f"{result['failed_chunks']} extrait(s) n'ont pas pu être analysés."
        except Exception as error:
            job["appointment_error"] = str(error)


    def get_status(self, meeting_id):

        job = self.get_job(target_id=meeting_id)

        if job is None:
            return None

        meeting = self.meeting_store.get_meeting(meeting_id=meeting_id)

        return {**job, "chunk_count": meeting["chunk_count"] if meeting else 0}