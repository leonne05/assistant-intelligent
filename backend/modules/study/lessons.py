from modules.study.study_tool import StudyTool


class LessonProcessor(StudyTool):
    """Traite une leçon complète en arrière-plan : vocabulaire, transcription des audios, résumé, puis PDF."""

    def __init__(self, course_store, vocabulary_manager, course_summarizer, pdf_processor, course_audio_processor):
        super().__init__(course_store=course_store)
        self.vocabulary_manager = vocabulary_manager
        self.course_summarizer = course_summarizer
        self.pdf_processor = pdf_processor
        self.course_audio_processor = course_audio_processor
        self.jobs = {}


    def check_audios(self, audios, user_consent):

        if not user_consent:
            raise PermissionError("Autorisation refusée : je ne transcris pas sans ton accord.")

        total_size = 0

        for audio_file_name, audio_bytes in audios:
            if len(audio_bytes) == 0:
                raise ValueError(f"Le fichier audio {audio_file_name} est vide.")

            if len(audio_bytes) > self.course_audio_processor.max_audio_bytes:
                raise ValueError(f"Le fichier audio {audio_file_name} dépasse 600 Mo.")

            total_size += len(audio_bytes)

        if total_size > 4 * self.course_audio_processor.max_audio_bytes:
            raise ValueError("Les fichiers audio sont trop volumineux pour une seule leçon.")


    def prepare(self, course_id, audio_count):

        job = self.jobs.get(course_id)

        if job is not None and job["status"] == "processing":
            raise ValueError("Cette leçon est déjà en cours de traitement.")

        self.jobs[course_id] = {
            "status": "processing",
            "step": "démarrage",
            "audio_count": audio_count,
            "audio_index": 0,
            "error": None,
        }


    def transcribe_audio(self, course_id, audio_file_name, audio_bytes):

        self.course_audio_processor.prepare(
            course_id=course_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=True,
        )
        self.course_audio_processor.process(
            course_id=course_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
        )

        audio_job = self.course_audio_processor.jobs[course_id]

        if audio_job["status"] == "error":
            raise RuntimeError("Audio : " + str(audio_job["error"]))


    def find_vocabulary(self, job, course_id, text):

        job["step"] = "recherche du vocabulaire du cours"
        self.vocabulary_manager.set_vocabulary(
            course_id=course_id,
            terms=self.vocabulary_manager.extract_vocabulary(text=text),
        )


    def transcribe_audios(self, job, course_id, course, audios):
        """Transcrit les audios un par un ; renvoie le nombre de notes prises avant de connaître le vocabulaire."""

        notes_without_vocabulary = 0

        for index, (audio_file_name, audio_bytes) in enumerate(audios):
            job["audio_index"] = index + 1
            job["step"] = f"transcription de l'audio {index + 1} sur {len(audios)}"
            self.transcribe_audio(course_id=course_id, audio_file_name=audio_file_name, audio_bytes=audio_bytes)

            if index == 0 and not course.get("vocabulary"):
                notes_without_vocabulary = course["chunk_count"]
                self.find_vocabulary(job=job, course_id=course_id, text=course["transcript"])

        return notes_without_vocabulary


    def summarize(self, job, course_id, course, notes_without_vocabulary):
        """Refait les notes prises sans vocabulaire (s'il y en a maintenant un), puis résume le cours."""

        if notes_without_vocabulary and course.get("vocabulary"):
            for chunk_index in range(notes_without_vocabulary):
                course["chunk_summaries"][chunk_index] = None

        job["step"] = "notes et résumé du cours"
        self.course_summarizer.summarize_course(course_id=course_id, paced=True, progress=self.update_progress(job=job))


    def read_pdf(self, job, course_id, pdf_groups):

        job["step"] = "lecture du PDF et résumé global"
        self.pdf_processor.process_pdf(course_id=course_id, pdf_groups=pdf_groups)

        pdf = self.pdf_processor.get_pdf_status(course_id=course_id)

        if pdf["status"] == "error":
            raise RuntimeError("PDF : " + str(pdf["error"]))


    def process(self, course_id, audios, pdf_groups):

        job = self.jobs[course_id]
        course = self.courses[course_id]
        had_vocabulary = bool(course.get("vocabulary"))
        live_chunks = 0 if audios else course["chunk_count"]

        try:
            if not course.get("vocabulary") and pdf_groups:
                self.find_vocabulary(job=job, course_id=course_id, text=pdf_groups[0])

            notes_without_vocabulary = self.transcribe_audios(job=job, course_id=course_id, course=course, audios=audios)

            if live_chunks and not course.get("vocabulary"):
                self.find_vocabulary(job=job, course_id=course_id, text=course["transcript"])

            if live_chunks and not had_vocabulary and course.get("vocabulary"):
                notes_without_vocabulary = live_chunks

            if audios or live_chunks:
                self.summarize(job=job, course_id=course_id, course=course, notes_without_vocabulary=notes_without_vocabulary)

            if pdf_groups:
                self.read_pdf(job=job, course_id=course_id, pdf_groups=pdf_groups)

            job["step"] = "terminé"
            job["status"] = "done"

        except Exception as error:
            job["status"] = "error"
            job["error"] = str(error)


    def update_progress(self, job):

        def update(done_chunks):
            job["notes_done"] = done_chunks

        return update


    def get_status(self, course_id):

        job = self.jobs.get(course_id)

        if job is None:
            return None

        pdf = self.pdf_processor.get_pdf_status(course_id=course_id)
        course = self.courses.get(course_id)

        return {
            "course_id": course_id,
            **job,
            "chunk_count": course["chunk_count"] if course else 0,
            "vocabulary": course.get("vocabulary", []) if course else [],
            "audio": self.course_audio_processor.get_status(course_id=course_id),
            "pdf": {key: value for key, value in pdf.items() if key != "summary"} if pdf is not None else None,
        }