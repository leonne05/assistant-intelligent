import json
import random
import uuid

from modules.study.marks import CourseMarks
from modules.study.study_tool import StudyTool


class QuizMaker(StudyTool):
    """Fabrique les quiz à partir d'un cours, les présente sans les réponses, puis les corrige."""

    def __init__(self, course_store, llm_client, quiz_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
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
            material = CourseMarks.build_section(marks=marks) + "\n\n" + material

        return material[:self.max_quiz_chars]


    def parse_quiz(self, answer):

        start = answer.find("[")
        end = answer.rfind("]")

        if start == -1 or end == -1:
            return []

        try:
            raw_questions = json.loads(answer[start:end + 1])
        except ValueError:
            return []

        questions = []

        for raw_question in raw_questions:
            if not isinstance(raw_question, dict):
                continue

            question_text = raw_question.get("question")
            choices = raw_question.get("choices")
            answer_index = raw_question.get("answer")

            if not isinstance(question_text, str) or not question_text.strip():
                continue

            if not isinstance(choices, list) or len(choices) != 4 or not all(isinstance(choice, str) and choice.strip() for choice in choices):
                continue

            if len(set(choice.strip().lower() for choice in choices)) != 4:
                continue

            if not isinstance(answer_index, int) or isinstance(answer_index, bool) or not 0 <= answer_index <= 3:
                continue

            correct_choice = choices[answer_index]
            shuffled_choices = list(choices)
            random.shuffle(shuffled_choices)

            questions.append({
                "question": question_text.strip(),
                "choices": shuffled_choices,
                "answer": shuffled_choices.index(correct_choice),
                "explanation": str(raw_question.get("explanation") or "")[:400],
                "topic": str(raw_question.get("topic") or "général")[:60],
            })

        return questions


    def generate_quiz(self, course_id, question_count, topics=None):

        if course_id not in self.courses:
            return None

        course = self.courses[course_id]
        material = self.get_quiz_material(course=course)

        if len(material.strip()) < self.min_quiz_chars:
            raise ValueError("Ce cours n'a pas encore assez de contenu pour faire un quiz.")

        text_interaction = f"Nombre de questions demandé : {question_count}\n\n"

        if topics:
            clean_topics = [topic.strip()[:60] for topic in topics if topic.strip()][:5]

            if clean_topics:
                text_interaction += "Notions à travailler en priorité : " + ", ".join(clean_topics) + "\n\n"

        text_interaction += f"Contenu du cours :\n{material}"

        answer = self.llm_client.ask_paced(
            context=self.quiz_context,
            text_interaction=text_interaction,
        )

        questions = self.parse_quiz(answer=answer)[:question_count]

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


    def correct_quiz(self, quiz_id, answers):

        quiz = self.memory.load_quiz(quiz_id=quiz_id)

        if quiz is None:
            return None

        if quiz.get("corrected"):
            raise ValueError("Ce quiz a déjà été corrigé : génère-en un nouveau pour t'entraîner encore.")

        questions = quiz["questions"]

        if len(answers) != len(questions):
            raise ValueError(
                f"Ce quiz a {len(questions)} questions : envoie {len(questions)} réponses (null pour une question sautée)."
            )

        for answer in answers:
            if answer is not None and (isinstance(answer, bool) or not 0 <= answer <= 3):
                raise ValueError("Chaque réponse doit être un nombre de 0 à 3 (position du choix), ou null.")

        results = []
        attempts = []

        for number, (question, answer) in enumerate(zip(questions, answers), start=1):
            is_correct = answer == question["answer"]
            topic = question["topic"].strip().lower() or "général"

            results.append({
                "number": number,
                "question": question["question"],
                "your_answer": question["choices"][answer] if answer is not None else None,
                "correct_answer": question["choices"][question["answer"]],
                "is_correct": is_correct,
                "explanation": question["explanation"],
                "topic": topic,
            })
            attempts.append((topic, is_correct))

        self.memory.save_attempts(quiz_id=quiz_id, course_id=quiz["course_id"], results=attempts)

        quiz["corrected"] = True
        self.memory.save_quiz(quiz_id=quiz_id, course_id=quiz["course_id"], quiz=quiz)

        score = sum(1 for result in results if result["is_correct"])
        to_review = []

        for result in results:
            if not result["is_correct"] and result["topic"] not in to_review:
                to_review.append(result["topic"])

        return {
            "quiz_id": quiz_id,
            "course_id": quiz["course_id"],
            "score": score,
            "total": len(results),
            "score_percent": round(score * 100 / len(results)),
            "to_review": to_review,
            "results": results,
        }