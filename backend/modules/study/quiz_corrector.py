from modules.study.study_tool import StudyTool


class QuizCorrector(StudyTool):
    """Corrige un quiz : vérifie les réponses, enregistre les résultats et liste les notions à revoir."""

    def check_answers(self, questions, answers):

        if len(answers) != len(questions):
            raise ValueError(
                f"Ce quiz a {len(questions)} questions : envoie {len(questions)} réponses (null pour une question sautée)."
            )

        for answer in answers:
            if answer is not None and (isinstance(answer, bool) or not 0 <= answer <= 3):
                raise ValueError("Chaque réponse doit être un nombre de 0 à 3 (position du choix), ou null.")


    def build_results(self, questions, answers):

        results = []

        for number, (question, answer) in enumerate(zip(questions, answers), start=1):
            results.append({
                "number": number,
                "question": question["question"],
                "your_answer": question["choices"][answer] if answer is not None else None,
                "correct_answer": question["choices"][question["answer"]],
                "is_correct": answer == question["answer"],
                "explanation": question["explanation"],
                "topic": question["topic"].strip().lower() or "général",
            })

        return results


    def build_correction(self, quiz, results):

        score = sum(1 for result in results if result["is_correct"])
        to_review = []

        for result in results:
            if not result["is_correct"] and result["topic"] not in to_review:
                to_review.append(result["topic"])

        return {
            "quiz_id": quiz["quiz_id"],
            "course_id": quiz["course_id"],
            "score": score,
            "total": len(results),
            "score_percent": round(score * 100 / len(results)),
            "to_review": to_review,
            "results": results,
        }


    def correct_quiz(self, quiz_id, answers):

        quiz = self.memory.load_quiz(quiz_id=quiz_id)

        if quiz is None:
            return None

        if quiz.get("corrected"):
            raise ValueError("Ce quiz a déjà été corrigé : génère-en un nouveau pour t'entraîner encore.")

        self.check_answers(questions=quiz["questions"], answers=answers)
        results = self.build_results(questions=quiz["questions"], answers=answers)

        self.memory.save_attempts(
            quiz_id=quiz_id,
            course_id=quiz["course_id"],
            results=[(result["topic"], result["is_correct"]) for result in results],
        )

        quiz["corrected"] = True
        self.memory.save_quiz(quiz_id=quiz_id, course_id=quiz["course_id"], quiz=quiz)

        return self.build_correction(quiz=quiz, results=results)