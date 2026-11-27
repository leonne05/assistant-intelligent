from modules.note_taker import NoteTaker


class CourseNoteTaker(NoteTaker):
    """Prend les notes d'un extrait de cours (en s'aidant du vocabulaire du cours)."""

    def __init__(self, llm_client, notes_context, max_notes_size):
        super().__init__(llm_client=llm_client, notes_context=notes_context, max_notes_size=max_notes_size)

        self.long_chunk_reminder = (
            "\n\nATTENTION : cet extrait est long et contient bien du cours. "
            "Fais des notes sur ce qui y est expliqué, ne réponds pas « (rien d'important) »."
        )


    def build_text_interaction(self, chunk_text, vocabulary=None):

        text_interaction = "Voici la transcription brute d'un extrait de cours. Fais-en les notes.\n\n"

        if vocabulary:
            text_interaction += f"Vocabulaire du cours : {', '.join(vocabulary)}\n\n"

        return text_interaction + f"<extrait>\n{chunk_text}\n</extrait>"