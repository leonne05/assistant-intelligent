from datetime import datetime

from modules.study.study_tool import StudyTool


class StudyLibrary(StudyTool):
    """Bibliothèque : retrouve, exporte et supprime tes quiz, et donne la vue d'ensemble de tes matières."""

    def __init__(self, course_store, quiz_maker, subject_manager, revision_planner, file_maker):
        super().__init__(course_store=course_store)
        self.quiz_maker = quiz_maker
        self.subject_manager = subject_manager
        self.revision_planner = revision_planner
        self.file_maker = file_maker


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


    def build_quiz_markdown(self, quiz_id, quiz, row):

        correction = quiz.get("correction")

        if correction is None:
            raise ValueError("Ce quiz n'a pas de correction enregistrée : corrige-le d'abord pour pouvoir le télécharger.")

        description = self.describe_quiz(row=row)
        where = f"{description['subject']}, leçon {description['lesson_number']}" if description["subject"] else f"cours {row['course_id']}"
        created = datetime.fromisoformat(row["created_at"]).strftime("%d/%m/%Y")

        lines = [
            f"# Quiz : {where}",
            "",
            f"Passé le {created}. Score : {correction['score']} sur {correction['total']} ({correction['score_percent']} %). "
            "Document généré par JARVIS (module Études).",
            "",
        ]

        if correction["to_review"]:
            lines += ["**À revoir :** " + ", ".join(correction["to_review"]) + ".", ""]

        for result, question in zip(correction["results"], quiz["questions"]):
            lines += [f"## Question {result['number']}", "", result["question"], ""]

            for index, choice in enumerate(question["choices"]):
                letter = "ABCD"[index]
                marks = []

                if choice == result["your_answer"]:
                    marks.append("ta réponse")

                if choice == result["correct_answer"]:
                    marks.append("bonne réponse")

                suffix = f" **({', '.join(marks)})**" if marks else ""
                lines.append(f"- {letter}. {choice}{suffix}")

            if result["your_answer"] is None:
                lines += ["", "Tu n'as pas répondu à cette question."]

            lines += ["", f"Explication : {result['explanation']}", f"Notion : {result['topic']}", ""]

        return "\n".join(lines)


    def export_quiz(self, quiz_id, file_format):

        row = next((row for row in self.memory.list_quizzes() if row["quiz_id"] == quiz_id), None)

        if row is None:
            return None

        self.file_maker.check_format(file_format=file_format)

        safe_course = self.file_maker.safe_name(text=row["course_id"], default="")

        return self.file_maker.make_file(
            markdown=self.build_quiz_markdown(quiz_id=quiz_id, quiz=row["quiz"], row=row),
            title=f"Quiz {quiz_id}",
            file_format=file_format,
            file_name=f"jarvis_quiz_{safe_course}_{quiz_id}",
        )


    def get_library(self, subject=None):

        subjects = []

        for subject_name in self.memory.list_subjects():
            if subject and self.subject_manager.find_subject(name=subject) != subject_name:
                continue

            lessons = self.subject_manager.get_lessons(subject_name=subject_name)

            subjects.append({
                "name": subject_name,
                "lessons": [
                    self.subject_manager.describe_lesson(lesson_number=number, course_id=course_id, course=course)
                    for number, course_id, course in lessons
                ],
                "quizzes": self.list_quizzes(subject=subject_name),
                "revision_plans": self.revision_planner.list_plans(subject=subject_name),
            })

        return {"subjects": subjects}