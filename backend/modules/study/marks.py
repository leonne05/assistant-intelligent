from datetime import datetime

from modules.study.study_tool import StudyTool


class CourseMarks(StudyTool):
    """Garde les passages que tu as marqués dans un cours : ajouter, lister, supprimer, et résumé avec ces passages en gras."""

    def __init__(self, course_store, mark_formatter):
        super().__init__(course_store=course_store)
        self.mark_formatter = mark_formatter
        self.max_length = 500
        self.max_marks = 50


    def add_mark(self, course_id, text):

        if course_id not in self.courses:
            return None

        text = " ".join((text or "").split())

        if not text:
            raise ValueError("Écris le passage que tu veux marquer.")

        if len(text) > self.max_length:
            raise ValueError("Le passage est trop long : marque une phrase ou deux, pas un paragraphe.")

        course = self.courses[course_id]
        marks = course.setdefault("marks", [])

        if any(mark["text"].lower() == text.lower() for mark in marks):
            raise ValueError("Ce passage est déjà marqué.")

        if len(marks) >= self.max_marks:
            raise ValueError("Tu as déjà 50 passages marqués dans ce cours : supprime-en avant d'en ajouter.")

        number = max([int(mark["mark_id"][1:]) for mark in marks] + [0]) + 1
        mark = {
            "mark_id": f"m{number}",
            "text": text,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        marks.append(mark)
        self.save_course(course_id=course_id)

        return mark


    def list_marks(self, course_id):

        if course_id not in self.courses:
            return None

        return self.courses[course_id].get("marks", [])


    def delete_mark(self, course_id, mark_id):

        if course_id not in self.courses:
            return None

        marks = self.courses[course_id].get("marks", [])
        remaining = [mark for mark in marks if mark["mark_id"] != mark_id]

        if len(remaining) == len(marks):
            return False

        self.courses[course_id]["marks"] = remaining
        self.save_course(course_id=course_id)

        return True


    def get_marked_summary(self, course_id):

        if course_id not in self.courses:
            return None

        course = self.courses[course_id]
        pdf = course["pdf"]
        summary = pdf["summary"] if pdf is not None and pdf["summary"] else course["summary"]

        if not summary:
            raise ValueError("Ce cours n'a pas encore de résumé : lance d'abord le résumé du cours.")

        return {
            "course_id": course_id,
            "summary": self.mark_formatter.apply(text=summary, marks=course.get("marks", [])),
            "mark_count": len(course.get("marks", [])),
        }