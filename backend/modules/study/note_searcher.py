import re
import unicodedata

from modules.study.study_tool import StudyTool


class NoteSearcher(StudyTool):
    """Cherche, dans tous les cours, les extraits qui répondent à une question."""

    def __init__(self, course_store):
        super().__init__(course_store=course_store)

        self.max_note_results = 3
        self.passage_size = 800
        self.stop_words = [
            "les", "des", "une", "est", "que", "qui", "quoi", "dans", "pour", "avec", "sur", "par",
            "pas", "plus", "mais", "nous", "vous", "tout", "tous", "cette", "ces", "comme", "etait",
            "avait", "avais", "aussi", "fait", "faire", "peux", "peut", "dit", "dire", "parle",
            "parler", "cours", "prof", "professeur", "quel", "quelle", "quels", "quelles", "sont",
            "son", "ses", "ton", "tes", "mon", "mes", "aux", "ete", "etre", "avoir", "ainsi",
            "alors", "donc", "puis", "chose", "rappelle", "explique", "dis", "moi", "toi",
            "donne", "donner", "exemple", "exemples", "encore", "autre", "autres",
        ]


    def normalize_text(self, text):
        text = unicodedata.normalize("NFD", text.lower())
        return "".join(char for char in text if unicodedata.category(char) != "Mn")


    def get_words(self, text):
        return re.findall(r"[a-z0-9]{3,}", self.normalize_text(text=text))


    def get_keywords(self, question):
        return {word[:5] for word in self.get_words(text=question) if word not in self.stop_words}


    def split_passages(self, text):

        pieces = re.split(r"(?<=[.!?])\s+|\n+", text)
        passages = []
        current_passage = ""

        for piece in pieces:
            if not piece.strip():
                continue

            if current_passage and len(current_passage) + len(piece) + 1 > self.passage_size:
                passages.append(current_passage)
                current_passage = ""

            current_passage = (current_passage + " " + piece).strip()

        if current_passage:
            passages.append(current_passage)

        return passages


    def get_course_notes(self, course_id, course):

        notes = []

        for index, chunk_text in enumerate(course["chunks"]):
            for passage in self.split_passages(text=chunk_text):
                notes.append({
                    "label": f"cours {course_id}, ce que le prof a dit (morceau {index + 1})",
                    "content": passage,
                })

        if course["summary"]:
            for passage in self.split_passages(text=course["summary"]):
                notes.append({"label": f"cours {course_id}, résumé du cours", "content": passage})

        if course["pdf"] is not None and course["pdf"]["summary"]:
            for passage in self.split_passages(text=course["pdf"]["summary"]):
                notes.append({"label": f"cours {course_id}, résumé du PDF fusionné", "content": passage})

        return notes


    def search_notes(self, question, previous_question=None):

        keywords = self.get_keywords(question=question)

        if not keywords and previous_question:
            keywords = self.get_keywords(question=previous_question)

        return self.find_notes(keywords=keywords)


    def find_notes(self, keywords):

        if not keywords:
            return []

        needed_matches = 1 if len(keywords) == 1 else 2
        scored_notes = []

        for course_id, course in self.courses.items():
            for note in self.get_course_notes(course_id=course_id, course=course):
                note_stems = [word[:5] for word in self.get_words(text=note["content"])]
                matches = [stem for stem in note_stems if stem in keywords]

                if len(set(matches)) < needed_matches:
                    continue

                score = len(set(matches)) * 5 + len(matches)
                scored_notes.append((score, note))

        scored_notes.sort(key=lambda scored_note: scored_note[0], reverse=True)

        return [note for score, note in scored_notes[:self.max_note_results]]


    def format_notes(self, notes):

        if not notes:
            return "## Extraits de tes cours\n\n(Aucun extrait trouvé pour cette question.)"

        lines = ["## Extraits de tes cours", ""]

        for note in notes:
            lines.append(f"[{note['label']}]")
            lines.append(note["content"][:1200])
            lines.append("")

        return "\n".join(lines)