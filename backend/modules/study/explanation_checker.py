from modules.study.explanation_tool import ExplanationTool


class ExplanationChecker(ExplanationTool):
    """Corrige ta réponse à la question du mode « explique-moi » et garde le résultat pour suivre tes lacunes."""

    def __init__(self, course_store, llm_client, note_searcher, subject_manager, context):
        super().__init__(
            course_store=course_store,
            llm_client=llm_client,
            note_searcher=note_searcher,
            subject_manager=subject_manager,
            context=context,
        )
        self.max_answer_length = 1500
        self.verdicts = ("juste", "partiel", "faux")


    def read_verdict(self, reply):
        """Lit « Verdict : juste / partiel / faux » sur la première ligne ; partiel si l'IA ne l'a pas écrit."""

        first_line, _, feedback = reply.partition("\n")
        verdict = "partiel"

        for possible_verdict in self.verdicts:
            if first_line.lower().replace(" ", "").startswith(f"verdict:{possible_verdict}"):
                verdict = possible_verdict

        return verdict, feedback.strip() or reply


    def check(self, topic, question, answer, course_id=None, subject=None):

        topic = self.clean_topic(topic=topic)
        question = (question or "").strip()
        answer = (answer or "").strip()

        if not question:
            raise ValueError("Il manque la question à laquelle tu réponds.")

        if len(answer) > self.max_answer_length:
            raise ValueError("Ta réponse est trop longue : une ou deux phrases suffisent.")

        extracts = self.find_extracts(topic=topic, course_ids=self.get_course_ids(course_id=course_id, subject=subject))

        reply = self.llm_answer(
            text_interaction=(
                f"Notion : {topic}\n"
                f"Question posée : {question}\n\n"
                + self.note_searcher.format_notes(notes=extracts)
                + f"\n\n## Réponse de l'étudiant\n\n{answer or '(aucune réponse)'}"
            ),
        ).strip()
        verdict, feedback = self.read_verdict(reply=reply)

        recorded_course_id = course_id or (extracts[0]["course_id"] if extracts else None)

        if recorded_course_id:
            self.memory.save_attempts(
                quiz_id="explique-moi",
                course_id=recorded_course_id,
                results=[(topic.lower()[:60], verdict == "juste")],
            )

        return {"topic": topic, "verdict": verdict, "feedback": feedback}