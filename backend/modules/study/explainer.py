from modules.study.explanation_tool import ExplanationTool


class Explainer(ExplanationTool):
    """Explique une notion à partir des notes de tes cours, au niveau choisi, et propose une question pour vérifier."""

    def __init__(self, course_store, llm_client, note_searcher, subject_manager, context):
        super().__init__(
            course_store=course_store,
            llm_client=llm_client,
            note_searcher=note_searcher,
            subject_manager=subject_manager,
            context=context,
        )
        self.levels = ["simple", "plus_simple", "approfondi"]
        self.question_title = "## Question pour vérifier"


    def split_answer(self, answer):
        """Sépare l'explication de la question pour vérifier (s'il y en a une)."""

        if self.question_title in answer:
            explanation, check_question = answer.split(self.question_title, 1)
        else:
            explanation, check_question = answer, ""

        return explanation.strip(), check_question.strip() or None


    def explain(self, topic, level="simple", course_id=None, subject=None):

        topic = self.clean_topic(topic=topic)

        if level not in self.levels:
            raise ValueError("Le niveau doit être simple, plus_simple ou approfondi.")

        extracts = self.find_extracts(topic=topic, course_ids=self.get_course_ids(course_id=course_id, subject=subject))

        answer = self.llm_answer(
            text_interaction=(
                f"Niveau demandé : {level}\n"
                f"Notion à expliquer : {topic}\n\n"
                + self.note_searcher.format_notes(notes=extracts)
            ),
        )
        explanation, check_question = self.split_answer(answer=answer)

        return {
            "topic": topic,
            "level": level,
            "explanation": explanation,
            "check_question": check_question,
            "sources": [extract["label"] for extract in extracts],
        }