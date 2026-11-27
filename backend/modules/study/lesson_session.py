from modules.listening_session import ListeningSession


class LessonSession(ListeningSession):
    """Séance d'écoute d'un cours : JARVIS écoute en direct, puis résume le cours (avec le PDF s'il y en a un)."""

    def __init__(self, course_store, course_transcriber, subject_manager, lesson_processor):
        super().__init__()
        self.course_store = course_store
        self.course_transcriber = course_transcriber
        self.subject_manager = subject_manager
        self.lesson_processor = lesson_processor

        self.messages["stopped"] = "Le cours est terminé. As-tu le PDF du cours ? Envoie-le, ou dis non pour un résumé du cours seul."
        self.messages["finishing"] = "Je transcris et je résume le cours, ça peut prendre quelques minutes."
        self.messages["done"] = "Le résumé du cours est prêt."


    @staticmethod
    def write_question(subject, lesson_number=None):

        lesson_text = f" (leçon {lesson_number})" if lesson_number else ""

        return f"C'est l'heure de ton cours « {subject} »{lesson_text}. Dois-je le suivre avec toi ?"


    def target_exists(self, target_id):
        return target_id in self.course_store.courses


    def build_question(self, target_id):

        course = self.course_store.courses[target_id]

        return self.write_question(subject=course.get("subject", target_id), lesson_number=course.get("lesson_number"))


    def propose_lesson(self, subject, lesson_number=None):
        """Crée la leçon (dans sa matière) puis pose la question."""

        lesson = self.subject_manager.add_lesson(subject=subject, lesson_number=lesson_number)

        try:
            status = self.propose(target_id=lesson["course_id"])
        except ValueError:
            self.course_store.delete_course(course_id=lesson["course_id"])
            raise

        return {**lesson, **status}


    def answer(self, target_id, accepted):

        status = super().answer(target_id=target_id, accepted=accepted)

        if not accepted:
            self.course_store.delete_course(course_id=target_id)

        return status


    def check_can_listen(self, target_id):
        pass


    def receive_audio(self, target_id, audio_file_name, audio_bytes):

        course = self.course_store.courses[target_id]

        self.course_transcriber.transcribe_chunk(
            course_id=target_id,
            chunk_index=course["chunk_count"] + 1,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=True,
        )


    def begin_finish(self, target_id, extra=None):

        status = super().begin_finish(target_id=target_id, extra=extra)
        self.lesson_processor.prepare(course_id=target_id, audio_count=0)

        return status


    def finish(self, target_id, extra=None):

        self.lesson_processor.process(course_id=target_id, audios=[], pdf_groups=extra or [])

        job = self.lesson_processor.jobs[target_id]

        if job["status"] == "error":
            raise RuntimeError(job["error"])