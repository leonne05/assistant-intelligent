class MeetingChat:
    """Répond aux questions générales sur les réunions (préparer, animer, conclure une réunion)."""

    def __init__(self, llm_client, context):
        self.llm_client = llm_client
        self.context = context


    def ask_llm(self, text_interaction):
        return self.llm_client.ask(context=self.context, text_interaction=text_interaction)