from modules.chunk_transcriber import ChunkTranscriber


class CourseTranscriber(ChunkTranscriber):
    """Transcrit l'audio d'un cours, morceau par morceau, et cherche les devoirs ou examens annoncés."""

    def __init__(self, course_store, llm_client, note_taker, event_detector):
        super().__init__(
            llm_client=llm_client,
            note_taker=note_taker,
            default_prompt="Transcription d'un cours en français.",
            consent_message="Autorisation refusée : je ne transcris pas sans ton accord.",
        )
        self.course_store = course_store
        self.event_detector = event_detector


    def transcribe_course(self, audio_file_name, audio_bytes, user_consent):

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)

        transcript = self.llm_client.transcribe(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            language="fr",
            prompt=self.default_prompt,
        )

        return transcript


    def build_transcription_prompt(self, course):

        vocabulary = course.get("vocabulary")

        if not vocabulary:
            return self.default_prompt

        return f"{self.default_prompt} Vocabulaire : {', '.join(vocabulary)}."[:600]


    def find_events(self, course, chunk_text, chunk_index):
        """Cherche les échéances annoncées dans le morceau ; si l'IA échoue, on n'en trouve aucune."""

        try:
            return self.event_detector.detect_events(course=course, chunk_text=chunk_text, chunk_index=chunk_index)
        except Exception:
            return []


    def transcribe_chunk(self, course_id, chunk_index, audio_file_name, audio_bytes, user_consent):

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)

        course = self.course_store.get_or_create_course(course_id=course_id)
        chunk_index = self.check_chunk_index(record=course, chunk_index=chunk_index)

        chunk_text = self.transcribe_audio(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            prompt=self.build_transcription_prompt(course=course),
            vocabulary=course.get("vocabulary"),
        )
        chunk_summary = self.take_notes(chunk_text=chunk_text, vocabulary=course.get("vocabulary"))
        new_events = self.find_events(course=course, chunk_text=chunk_text, chunk_index=chunk_index)

        self.add_chunk(record=course, chunk_text=chunk_text, chunk_summary=chunk_summary, chunk_index=chunk_index)
        self.course_store.save_course(course_id=course_id)

        return {
            "course_id": course_id,
            "chunk_index": chunk_index,
            "chunk_text": chunk_text,
            "chunk_summary": chunk_summary,
            "new_events": new_events,
            "chunk_count": course["chunk_count"],
        }