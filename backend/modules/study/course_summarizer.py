from modules.study.study_tool import StudyTool


class CourseSummarizer(StudyTool):
    """Résume un cours à partir des notes de ses morceaux, directement ou en tâche de fond avec suivi."""

    def __init__(self, course_store, llm_client, note_taker, course_summary_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.note_taker = note_taker
        self.course_summary_context = course_summary_context

        self.summary_jobs = {}


    def collect_notes(self, course_id, course, progress=None):
        """Reprend les notes de chaque morceau (et fait celles qui manquent), sans les notes vides."""

        chunk_summaries = []

        for index, chunk_text in enumerate(course["chunks"]):
            chunk_summary = course["chunk_summaries"][index]

            if chunk_summary is None:
                chunk_summary = self.note_taker.summarize_chunk(chunk_text=chunk_text, vocabulary=course.get("vocabulary"))
                course["chunk_summaries"][index] = chunk_summary
                self.save_course(course_id=course_id)

            if not self.note_taker.is_empty_note(note=chunk_summary):
                chunk_summaries.append(chunk_summary)

            if progress is not None:
                progress(index + 1)

        return chunk_summaries


    def summarize_course(self, course_id, paced=False, redo=False, progress=None):

        if course_id not in self.courses:
            return None

        course = self.courses[course_id]

        if course["chunk_count"] == 0:
            raise ValueError("Ce cours n'a pas encore de texte.")

        if redo:
            course["chunk_summaries"] = [None] * len(course["chunks"])

        chunk_summaries = self.collect_notes(course_id=course_id, course=course, progress=progress)

        if not chunk_summaries:
            raise ValueError(
                "Aucune note exploitable : tous les extraits ont été jugés sans intérêt. "
                "Vérifie la transcription (GET /study/courses/{id}/transcript), puis réessaie avec redo=true."
            )

        ask = self.llm_client.ask_paced if paced else self.llm_client.ask

        chunk_summaries = self.note_taker.condense_notes(
            notes=chunk_summaries,
            ask=ask,
            condense_context=self.course_summary_context,
            too_long_message="Ce cours est trop long pour être résumé.",
        )

        summary = ask(
            context=self.course_summary_context,
            text_interaction="\n\n".join(chunk_summaries),
        )

        course["summary"] = summary

        self.save_course(course_id=course_id)

        return summary


    def prepare_summary_job(self, course_id, redo=False):

        if course_id not in self.courses:
            return None

        course = self.courses[course_id]

        if course["chunk_count"] == 0:
            raise ValueError("Ce cours n'a pas encore de texte.")

        job = self.summary_jobs.get(course_id)

        if job is not None and job["status"] == "processing":
            raise ValueError("Un résumé est déjà en cours pour ce cours.")

        if redo:
            course["chunk_summaries"] = [None] * len(course["chunks"])

        self.summary_jobs[course_id] = {
            "status": "processing",
            "done_chunks": 0,
            "chunk_count": course["chunk_count"],
            "error": None,
        }

        return self.summary_jobs[course_id]


    def process_summary_job(self, course_id):

        job = self.summary_jobs[course_id]

        def update_progress(done_chunks):
            job["done_chunks"] = done_chunks

        try:
            self.summarize_course(course_id=course_id, paced=True, progress=update_progress)
            job["status"] = "done"
        except Exception as error:
            job["status"] = "error"
            job["error"] = str(error)


    def get_summary_status(self, course_id):

        job = self.summary_jobs.get(course_id)

        if job is None:
            return None

        status = dict(job)

        if job["status"] == "done":
            status["summary"] = self.courses[course_id]["summary"]

        return status