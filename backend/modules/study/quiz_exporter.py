from datetime import datetime

from modules.study.study_tool import StudyTool


class QuizExporter(StudyTool):
    """Transforme un quiz corrigé en fichier à télécharger (PDF, Word ou Markdown), avec les bonnes réponses."""

    def __init__(self, course_store, quiz_archive, file_maker):
        super().__init__(course_store=course_store)
        self.quiz_archive = quiz_archive
        self.file_maker = file_maker


    def build_question_lines(self, result, question):
        """Une question du quiz : les choix, ta réponse, la bonne réponse et l'explication."""

        lines = [f"## Question {result['number']}", "", result["question"], ""]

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

        return lines


    def build_quiz_markdown(self, quiz_id, quiz, row):

        correction = quiz.get("correction")

        if correction is None:
            raise ValueError("Ce quiz n'a pas de correction enregistrée : corrige-le d'abord pour pouvoir le télécharger.")

        description = self.quiz_archive.describe_quiz(row=row)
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
            lines += self.build_question_lines(result=result, question=question)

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