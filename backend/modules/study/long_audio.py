from modules.audio_job_processor import AudioJobProcessor


class LongAudioProcessor(AudioJobProcessor):
    """Transcrit l'audio d'un cours, morceau par morceau."""

    def __init__(self, study_service, splitter):
        super().__init__(splitter=splitter)
        self.study_service = study_service

        self.busy_message = "Un audio est déjà en cours de traitement pour ce cours."


    def wait_for_budget(self):
        self.study_service.llm_client.wait_for_budget(tokens=self.tokens_needed)


    def prepare(self, course_id, audio_file_name, audio_bytes, user_consent):
        self.start_job(
            target_id=course_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
        )


    def process(self, course_id, audio_file_name, audio_bytes):
        self.run_job(target_id=course_id, audio_file_name=audio_file_name, audio_bytes=audio_bytes)


    def transcribe_one_part(self, target_id, part_name, part_bytes):

        course = self.study_service.courses.get(target_id)
        chunk_index = course["chunk_count"] + 1 if course else 1

        return self.study_service.transcribe_chunk(
            course_id=target_id,
            chunk_index=chunk_index,
            audio_file_name=part_name,
            audio_bytes=part_bytes,
            user_consent=True,
        )


    def get_status(self, course_id):

        job = self.get_job(target_id=course_id)

        if job is None:
            return None

        course = self.study_service.courses.get(course_id)

        return {**job, "chunk_count": course["chunk_count"] if course else 0}