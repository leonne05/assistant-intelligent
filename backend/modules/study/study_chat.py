from modules.study.study_tool import StudyTool


class StudyChat(StudyTool):
    """Répond aux questions de l'étudiant à partir de ses cours, et garde l'historique de la conversation."""

    def __init__(self, course_store, llm_client, note_searcher, context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.note_searcher = note_searcher
        self.context = context

        self.history_size = 10
        self.max_history_chars = 6000
        self.answer_reminder = (
            "## Rappel avant de répondre\n"
            "- Réponds en 150 mots maximum, sauf si l'étudiant demande plus de détails.\n"
            "- Écris les formules en texte simple, par exemple : f'(x) = 2x ou (x+h)^2. "
            "Aucun code LaTeX : rien qui commence par une barre oblique inverse.\n"
            "- Si un extrait contient un exemple ou une explication du cours, utilise-le en priorité.\n"
            "- Si aucun extrait ne répond, dis-le en une phrase, puis donne au plus une courte explication générale. "
            "Ne dis jamais ce que le professeur a dit ou insiste à dire si ce n'est pas dans un extrait."
        )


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