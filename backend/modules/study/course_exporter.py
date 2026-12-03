from datetime import date
import re


class CourseExporter:
    """Prépare le fichier d'un cours à télécharger : son résumé, ou sa fiche complète (résumés, notes, transcription)."""

    def __init__(self, file_maker, mark_formatter):
        self.file_maker = file_maker
        self.mark_formatter = mark_formatter
        self.contents = {"summary": "resume", "full": "fiche-complete"}


    def get_best_summary(self, course):

        if course["pdf"] is not None and course["pdf"]["summary"]:
            summary = course["pdf"]["summary"]
        else:
            summary = course["summary"]

        if not summary:
            return summary

        return self.mark_formatter.apply(text=summary, marks=course.get("marks", []))


    def demote_headings(self, text):
        return re.sub(r"^#{1,6}\s+", "### ", text, flags=re.MULTILINE)


    def build_markdown(self, course_id, course, content):

        footer = f"Document généré par JARVIS (module Études) le {date.today().strftime('%d/%m/%Y')} - cours {course_id}."

        if content == "summary":
            return self.build_summary_markdown(course=course, footer=footer)

        return self.build_full_markdown(course_id=course_id, course=course, footer=footer)


    def build_summary_markdown(self, course, footer):
        """Le résumé seul (celui du PDF s'il existe, avec les passages marqués en gras)."""

        summary = self.get_best_summary(course=course)

        if not summary:
            raise ValueError(
                "Ce cours n'a pas encore de résumé : lance d'abord le résumé du cours (POST /study/courses/{id}/summary)."
            )

        return summary.strip() + "\n\n" + footer


    def build_full_markdown(self, course_id, course, footer):
        """La fiche complète : passages marqués, résumés, notes par morceau et transcription."""

        if not course["transcript"].strip() and not course["pdf"]:
            raise ValueError("Ce cours est vide : il n'y a rien à exporter.")

        parts = [f"# Cours {course_id} - fiche complète", footer]

        if course.get("marks"):
            parts.append(self.mark_formatter.build_section(marks=course["marks"]))

        if course["pdf"] is not None and course["pdf"]["summary"]:
            parts.append("## Résumé global (PDF et explications orales)")
            parts.append(self.demote_headings(text=course["pdf"]["summary"].strip()))

        if course["summary"]:
            parts.append("## Résumé de ce que le professeur a dit")
            parts.append(self.demote_headings(text=course["summary"].strip()))

        notes = [(index, note) for index, note in enumerate(course["chunk_summaries"], start=1) if note]

        if notes:
            parts.append("## Notes par morceau d'enregistrement")

            for index, note in notes:
                parts.append(f"### Morceau {index}")
                parts.append(note.strip())

        if course["chunks"]:
            parts.append("## Transcription complète")

            for index, chunk_text in enumerate(course["chunks"], start=1):
                parts.append(f"**Morceau {index}.** {chunk_text.strip()}")

        return "\n\n".join(parts)


    def export(self, course_id, course, file_format, content):

        self.file_maker.check_format(file_format=file_format)

        if content not in self.contents:
            raise ValueError("Contenu inconnu : choisis summary (résumé) ou full (fiche complète).")

        markdown = self.build_markdown(course_id=course_id, course=course, content=content)
        safe_name = self.file_maker.safe_name(text=course_id, default="cours")

        return self.file_maker.make_file(
            markdown=markdown,
            title=f"Cours {course_id}",
            file_format=file_format,
            file_name=f"jarvis_{safe_name}_{self.contents[content]}",
        )