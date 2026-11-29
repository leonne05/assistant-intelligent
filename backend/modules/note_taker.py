class NoteTaker:
    """Classe mère des prises de notes par extrait : elle ne s'utilise pas directement.

    Elle fait les notes d'un extrait (avec une seconde chance si l'IA répond « rien d'important »
    pour un long extrait) et regroupe les notes quand il y en a trop.
    Chaque classe fille dit seulement comment présenter l'extrait à l'IA.
    """

    def __init__(self, llm_client, notes_context, max_notes_size):

        if type(self) is NoteTaker:
            raise TypeError("NoteTaker est une classe mère : crée plutôt une de ses classes filles.")

        self.llm_client = llm_client
        self.notes_context = notes_context
        self.max_group_size = max_notes_size // 2

        self.long_chunk_words = 120
        self.long_chunk_reminder = ""


    def build_text_interaction(self, chunk_text, **details):
        raise NotImplementedError("La classe fille doit présenter l'extrait à l'IA.")


    def is_empty_note(self, note):
        return note is None or not note.strip() or note.strip().lower().startswith("(rien d'important")


    def summarize_chunk(self, chunk_text, **details):

        if not chunk_text.strip():
            return None

        text_interaction = self.build_text_interaction(chunk_text=chunk_text, **details)

        notes = self.llm_client.ask(context=self.notes_context, text_interaction=text_interaction)

        if self.is_empty_note(note=notes) and len(chunk_text.split()) >= self.long_chunk_words:
            notes = self.llm_client.ask(
                context=self.notes_context,
                text_interaction=text_interaction + self.long_chunk_reminder,
            )

        return notes


    def group_notes(self, notes):

        groups = []
        current_group = []
        current_size = 0

        for note in notes:
            if current_group and current_size + len(note) > self.max_group_size:
                groups.append(current_group)
                current_group = []
                current_size = 0

            current_group.append(note)
            current_size += len(note)

        if current_group:
            groups.append(current_group)

        return groups