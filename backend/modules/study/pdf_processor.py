from modules.study.study_tool import StudyTool


class PdfProcessor(StudyTool):
    """Résume le PDF d'un cours (ou la photo du tableau) par groupes, puis le fusionne avec ce que le professeur a dit à l'oral."""

    def __init__(self, course_store, llm_client, course_summarizer, pdf_text_reader, pdf_summary_context, global_summary_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.course_summarizer = course_summarizer
        self.pdf_text_reader = pdf_text_reader
        self.pdf_summary_context = pdf_summary_context
        self.global_summary_context = global_summary_context

        self.max_pdf_bytes = 20 * 1024 * 1024
        self.max_notes_size = 10000


    def prepare_pdf(self, course_id, pdf_file_name, pdf_bytes):

        if len(pdf_bytes) == 0:
            raise ValueError("Le fichier (PDF ou photo) est vide.")

        if len(pdf_bytes) > self.max_pdf_bytes:
            raise ValueError("Le fichier (PDF ou photo) dépasse 20 Mo.")

        course = self.course_store.get_or_create_course(course_id=course_id)

        if course["pdf"] is not None and course["pdf"]["status"] == "processing":
            raise ValueError("Un PDF est déjà en cours de traitement pour ce cours.")

        pdf_groups = self.pdf_text_reader.read_groups(document_bytes=pdf_bytes, file_name=pdf_file_name)

        course["pdf"] = {
            "file_name": pdf_file_name,
            "status": "processing",
            "done_groups": 0,
            "group_count": len(pdf_groups),
            "summary": None,
            "error": None,
        }

        self.save_course(course_id=course_id)

        return pdf_groups


    def summarize_groups(self, course_id, pdf, pdf_groups):
        """Résume chaque groupe du PDF et renvoie toutes les notes mises bout à bout."""

        notes = []

        for index, pdf_group in enumerate(pdf_groups):
            note = self.llm_client.ask_paced(
                context=self.pdf_summary_context,
                text_interaction=pdf_group,
            )
            notes.append(note)
            pdf["done_groups"] = index + 1
            self.save_course(course_id=course_id)

        all_notes = "\n\n".join(notes)

        if len(all_notes) > self.max_notes_size:
            raise ValueError("Les notes du PDF sont trop longues pour être fusionnées.")

        return all_notes


    def get_oral_summary(self, course_id, course):
        """Renvoie le résumé de ce que le professeur a dit, en le créant si le cours a des notes."""

        oral_summary = course["summary"]

        if oral_summary is None and course["chunk_count"] > 0:
            try:
                oral_summary = self.course_summarizer.summarize_course(course_id=course_id, paced=True)
            except ValueError:
                oral_summary = None

        if oral_summary is None:
            oral_summary = "(Aucune explication orale n'est disponible pour ce cours.)"

        return oral_summary


    def process_pdf(self, course_id, pdf_groups):

        course = self.courses[course_id]
        pdf = course["pdf"]

        try:
            all_notes = self.summarize_groups(course_id=course_id, pdf=pdf, pdf_groups=pdf_groups)
            oral_summary = self.get_oral_summary(course_id=course_id, course=course)

            pdf["summary"] = self.llm_client.ask_paced(
                context=self.global_summary_context,
                text_interaction=(
                    "## NOTES DU PDF\n\n" + all_notes
                    + "\n\n## CE QUE LE PROFESSEUR A DIT À L'ORAL\n\n" + oral_summary
                ),
            )
            pdf["status"] = "done"
            self.save_course(course_id=course_id)

        except Exception as error:
            pdf["status"] = "error"
            pdf["error"] = str(error)
            self.save_course(course_id=course_id)


    def get_pdf_status(self, course_id):

        if course_id not in self.courses:
            return None

        return self.courses[course_id]["pdf"]