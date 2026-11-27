from modules.study.study_tool import StudyTool


class CourseTranscriber(StudyTool):
    """Transcrit l'audio d'un cours, morceau par morceau, et prépare les notes de chaque morceau."""

    def __init__(self, course_store, llm_client, note_taker, event_detector):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.note_taker = note_taker
        self.event_detector = event_detector

        self.max_audio_size = 25 * 1024 * 1024
        self.default_prompt = "Transcription d'un cours en français."


    def check_audio(self, audio_bytes, user_consent):

        if not user_consent:
            raise PermissionError("Autorisation refusée : je ne transcris pas sans ton accord.")

        if len(audio_bytes) == 0:
            raise ValueError("Le fichier audio est vide.")

        if len(audio_bytes) > self.max_audio_size:
            raise ValueError("Le fichier audio dépasse 25 Mo : il faut le découper.")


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


    def transcribe_chunk(self, course_id, chunk_index, audio_file_name, audio_bytes, user_consent):

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)

        course = self.course_store.get_or_create_course(course_id=course_id)

        expected_index = course["chunk_count"] + 1
        if chunk_index != expected_index:
            raise ValueError(f"Morceau attendu : {expected_index}, reçu : {chunk_index}.")

        chunk_text = self.llm_client.transcribe(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            language="fr",
            prompt=self.build_transcription_prompt(course=course),
            vocabulary=course.get("vocabulary"),
        )

        try:
            chunk_summary = self.note_taker.summarize_chunk(chunk_text=chunk_text, vocabulary=course.get("vocabulary"))
        except Exception:
            chunk_summary = None

        try:
            new_events = self.event_detector.detect_events(course=course, chunk_text=chunk_text, chunk_index=chunk_index)
        except Exception:
            new_events = []

        course["transcript"] = (course["transcript"] + " " + chunk_text).strip()
        course["chunks"].append(chunk_text)
        course["chunk_summaries"].append(chunk_summary)
        course["chunk_count"] = chunk_index

        self.save_course(course_id=course_id)

        return {
            "course_id": course_id,
            "chunk_index": chunk_index,
            "chunk_text": chunk_text,
            "chunk_summary": chunk_summary,
            "new_events": new_events,
            "chunk_count": course["chunk_count"],
        }