import csv
import io
import re
from datetime import date


class FlashcardExporter:
    """Exporte les fiches de révision : CSV (pour Anki), PDF, Word ou Markdown, pour un cours ou une matière."""

    def __init__(self, flashcard_deck, file_maker):
        self.flashcard_deck = flashcard_deck
        self.file_maker = file_maker

        self.csv_format = {"extension": "csv", "media_type": "text/csv; charset=utf-8"}


    def make_tag(self, text):
        return re.sub(r"[^\w-]+", "_", text.strip().lower()).strip("_") or "general"


    def build_csv(self, groups):

        buffer = io.StringIO()
        buffer.write("#separator:comma\n#html:false\n#tags column:3\n")
        writer = csv.writer(buffer, lineterminator="\n")

        for label, cards in groups:
            for card in cards:
                tags = f"{self.make_tag(text=label)} {self.make_tag(text=card['topic'])}"
                writer.writerow([card["question"], card["answer"], tags])

        return buffer.getvalue().encode("utf-8")


    def build_markdown(self, title, groups):

        parts = [f"# Fiches de révision - {title}"]
        number = 0

        for label, cards in groups:
            parts.append(f"## {label}")

            for card in cards:
                number += 1
                star = " (passage marqué)" if card["marked"] else ""
                parts.append(f"### Fiche {number} - {card['topic']}{star}")
                parts.append(f"**Question.** {card['question']}")
                parts.append(f"**Réponse.** {card['answer']}")

        parts.append(f"Document généré par JARVIS (module Études) le {date.today().strftime('%d/%m/%Y')}.")

        return "\n\n".join(parts)


    def export(self, title, groups, file_format):

        if file_format != "csv" and file_format not in self.file_maker.formats:
            raise ValueError("Format inconnu : choisis csv, pdf, docx ou md.")

        groups = [(label, cards) for label, cards in groups if cards]

        if not groups:
            raise ValueError("Il n'y a pas encore de fiches : génère-les d'abord.")

        file_name = f"jarvis_{self.file_maker.safe_name(text=title, default='cours')}_fiches"

        if file_format == "csv":
            return {
                "file_name": f"{file_name}.{self.csv_format['extension']}",
                "media_type": self.csv_format["media_type"],
                "data": self.build_csv(groups=groups),
            }

        return self.file_maker.make_file(
            markdown=self.build_markdown(title=title, groups=groups),
            title=f"Fiches {title}",
            file_format=file_format,
            file_name=file_name,
        )


    def export_course(self, course_id, file_format):

        deck = self.flashcard_deck.get_deck(course_id=course_id)

        if deck is None:
            return None

        return self.export(title=course_id, groups=[(course_id, deck["cards"])], file_format=file_format)


    def export_subject(self, subject, file_format):

        deck = self.flashcard_deck.get_subject_deck(subject=subject)

        if deck is None:
            return None

        groups = [
            (f"Leçon {lesson['lesson_number']} ({lesson['course_id']})", lesson["cards"])
            for lesson in deck["lessons"]
        ]

        return self.export(title=deck["subject"], groups=groups, file_format=file_format)