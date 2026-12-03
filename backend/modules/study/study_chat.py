from modules.study.study_tool import StudyTool


class StudyChat(StudyTool):
    """Répond aux questions de l'étudiant à partir de ses cours, et garde l'historique de la conversation."""

    def __init__(self, course_store, llm_client, note_searcher, context, answer_reminder):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.note_searcher = note_searcher
        self.context = context
        self.answer_reminder = answer_reminder

        self.history_size = 10
        self.max_history_chars = 6000


    def ask_llm(self, text_interaction):

        history = self.get_history_for_prompt()

        previous_question = None
        for message in reversed(history):
            if message["role"] == "user":
                previous_question = message["content"]
                break

        notes = self.note_searcher.search_notes(question=text_interaction, previous_question=previous_question)
        context = self.context + "\n\n" + self.note_searcher.format_notes(notes=notes) + "\n\n" + self.answer_reminder

        response = self.llm_client.ask_with_history(
            context=context,
            history=history,
            text_interaction=text_interaction,
        )

        self.memory.add_message(role="user", content=text_interaction)
        self.memory.add_message(role="assistant", content=response)

        sources = [note["label"] for note in notes]

        return {"response": response, "sources": sources}


    def get_history_for_prompt(self):

        messages = self.memory.get_recent_messages(limit=self.history_size)
        history = []
        total_chars = 0

        for message in reversed(messages):
            total_chars += len(message["content"])

            if total_chars > self.max_history_chars:
                break

            history.insert(0, {"role": message["role"], "content": message["content"]})

        return history


    def get_history(self, limit):
        return self.memory.get_recent_messages(limit=limit)


    def clear_history(self):
        self.memory.clear_messages()