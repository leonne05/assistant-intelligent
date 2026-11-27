from modules.note_taker import NoteTaker


class MeetingNoteTaker(NoteTaker):
    """Prend les notes d'un extrait de réunion (en donnant à l'IA le nom des participants)."""

    def __init__(self, llm_client, notes_context, max_notes_size):
        super().__init__(llm_client=llm_client, notes_context=notes_context, max_notes_size=max_notes_size)

        self.long_chunk_reminder = (
            "\n\nATTENTION : cet extrait est long et contient bien de la réunion. "
            "Fais des notes sur ce qui y est dit, ne réponds pas « (rien d'important) »."
        )


    def build_text_interaction(self, chunk_text, meeting=None):

        text_interaction = "Voici la transcription brute d'un extrait de réunion. Fais-en les notes.\n\n"

        if meeting is not None and meeting["participants"]:
            names = ", ".join(participant["name"] for participant in meeting["participants"])
            text_interaction += f"Participants : {names}\n\n"

        return text_interaction + f"<extrait>\n{chunk_text}\n</extrait>"