from datetime import datetime

from modules.study.study_tool import StudyTool


class QuizArchive(StudyTool):
    """Garde les quiz passés avec leur correction : les retrouver, les lister par matière ou par cours, les supprimer."""

    def __init__(self, course_store, quiz_maker, subject_manager):
        super().__init__(course_store=course_store)
        self.quiz_maker = quiz_maker
        self.subject_manager = subject_manager


    def record_correction(self, quiz_id, correction):

        quiz = self.memory.load_quiz(quiz_id=quiz_id)

        if quiz is None:
            return

        quiz["correction"] = correction
        quiz["corrected_at"] = datetime.now().isoformat(timespec="seconds")

        self.memory.save_quiz(quiz_id=quiz_id, course_id=quiz["course_id"], quiz=quiz)


    def describe_quiz(self, row):

        quiz = row["quiz"]
        course = self.courses.get(row["course_id"])
        correction = quiz.get("correction")

        return {
            "quiz_id": row["quiz_id"],
            "course_id": row["course_id"],
            "subject": course.get("subject") if course else None,
            "lesson_number": course.get("lesson_number") if course else None,
            "question_count": len(quiz["questions"]),
            "created_at": row["created_at"],
            "status": "corrigé" if quiz.get("corrected") else "à faire",
            "score": correction["score"] if correction else None,
            "total": correction["total"] if correction else None,
            "score_percent": correction["score_percent"] if correction else None,
        }


    def list_quizzes(self, subject=None, course_id=None):

        subject_name = None

        if subject:
            subject_name = self.subject_manager.find_subject(name=subject)

            if subject_name is None:
                return []

        quizzes = []

        for row in self.memory.list_quizzes():
            description = self.describe_quiz(row=row)

            if course_id and row["course_id"] != course_id:
                continue

            if subject_name and description["subject"] != subject_name:
                continue

            quizzes.append(description)

        return quizzes


    def get_quiz(self, quiz_id):

        quiz = self.memory.load_quiz(quiz_id=quiz_id)

        if quiz is None:
            return None

        row = next((row for row in self.memory.list_quizzes() if row["quiz_id"] == quiz_id), None)
        description = self.describe_quiz(row=row)

        if not quiz.get("corrected"):
            return {**description, **self.quiz_maker.get_public_quiz(quiz=quiz)}

        correction = quiz.get("correction")

        if correction is None:
            return {**description, "message": "Ce quiz a été corrigé avant l'ajout de la bibliothèque : le détail n'a pas été gardé."}

        return {**description, "corrected_at": quiz.get("corrected_at"), "correction": correction}


    def delete_quiz(self, quiz_id):
        return self.memory.delete_quiz(quiz_id=quiz_id)