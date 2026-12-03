import uuid

from modules.study.study_tool import StudyTool


class QuizMaker(StudyTool):
    """Fabrique un quiz à partir d'un cours et le présente sans les réponses."""

    def __init__(self, course_store, llm_client, quiz_parser, mark_formatter, quiz_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.quiz_parser = quiz_parser
        self.mark_formatter = mark_formatter
        self.quiz_context = quiz_context

        self.max_quiz_chars = 9000
        self.min_quiz_chars = 200


    def get_quiz_material(self, course):

        if course["pdf"] is not None and course["pdf"]["summary"]:
            material = course["pdf"]["summary"]
        elif course["summary"]:
            material = course["summary"]
        else:
            chunk_summaries = [summary for summary in course["chunk_summaries"] if summary]
            material = "\n\n".join(chunk_summaries) if chunk_summaries else course["transcript"]

        marks = course.get("marks", [])

        if marks:
            material = self.mark_formatter.build_section(marks=marks) + "\n\n" + material

        return material[:self.max_quiz_chars]


    def build_request(self, material, question_count, topics):

        text_interaction = f"Nombre de questions demandé : {question_count}\n\n"

        if topics:
            clean_topics = [topic.strip()[:60] for topic in topics if topic.strip()][:5]

            if clean_topics:
                text_interaction += "Notions à travailler en priorité : " + ", ".join(clean_topics) + "\n\n"

        return text_interaction + f"Contenu du cours :\n{material}"


    def generate_quiz(self, course_id, question_count, topics=None):

        if course_id not in self.courses:
            return None

        material = self.get_quiz_material(course=self.courses[course_id])

        if len(material.strip()) < self.min_quiz_chars:
            raise ValueError("Ce cours n'a pas encore assez de contenu pour faire un quiz.")

        answer = self.llm_client.ask_paced(
            context=self.quiz_context,
            text_interaction=self.build_request(material=material, question_count=question_count, topics=topics),
        )

        questions = self.quiz_parser.parse(answer=answer)[:question_count]

        if not questions:
            raise RuntimeError("Le quiz généré est inutilisable, réessaie.")

        quiz_id = uuid.uuid4().hex[:8]
        quiz = {"quiz_id": quiz_id, "course_id": course_id, "questions": questions}

        self.memory.save_quiz(quiz_id=quiz_id, course_id=course_id, quiz=quiz)

        return self.get_public_quiz(quiz=quiz)


    def get_public_quiz(self, quiz):

        return {
            "quiz_id": quiz["quiz_id"],
            "course_id": quiz["course_id"],
            "question_count": len(quiz["questions"]),
            "questions": [
                {"number": number, "question": question["question"], "choices": question["choices"]}
                for number, question in enumerate(quiz["questions"], start=1)
            ],
        }


    def get_quiz(self, quiz_id):

        quiz = self.memory.load_quiz(quiz_id=quiz_id)

        if quiz is None:
            return None

        return self.get_public_quiz(quiz=quiz)