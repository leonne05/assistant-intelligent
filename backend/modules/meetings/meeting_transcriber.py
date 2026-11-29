from modules.meetings.meeting_tool import MeetingTool


class MeetingTranscriber(MeetingTool):
    """Transcrit l'audio d'une réunion, morceau par morceau, et prépare les notes de chaque morceau."""

    def __init__(self, meeting_store, llm_client, note_taker, consent_manager):
        super().__init__(meeting_store=meeting_store)
        self.llm_client = llm_client
        self.note_taker = note_taker
        self.consent_manager = consent_manager

        self.max_audio_size = 25 * 1024 * 1024
        self.default_prompt = "Transcription d'une réunion en français."


    def check_audio(self, audio_bytes, user_consent):

        if not user_consent:
            raise PermissionError("Autorisation refusée : je n'enregistre pas sans ton accord.")

        if len(audio_bytes) == 0:
            raise ValueError("Le fichier audio est vide.")

        if len(audio_bytes) > self.max_audio_size:
            raise ValueError("Le fichier audio dépasse 25 Mo : il faut le découper.")


    def get_vocabulary(self, meeting):

        words = []
        texts = [participant["name"] for participant in meeting["participants"]] + meeting["agenda"]

        for text in texts:
            for word in text.replace(",", " ").split():
                if len(word) >= 3 and word.lower() not in [kept.lower() for kept in words]:
                    words.append(word)

        return words[:100]


    def get_transcription_prompt(self, meeting):

        hints = []
        names = [participant["name"] for participant in meeting["participants"]]

        if names:
            hints.append("Participants : " + ", ".join(names) + ".")

        if meeting["agenda"]:
            hints.append("Sujets : " + ", ".join(meeting["agenda"]) + ".")

        return (self.default_prompt + " " + " ".join(hints))[:400]


    def add_chunk(self, meeting, chunk_text, chunk_summary, chunk_index):

        meeting["transcript"] = (meeting["transcript"] + " " + chunk_text).strip()
        meeting["chunks"].append(chunk_text)
        meeting["chunk_summaries"].append(chunk_summary)
        meeting["chunk_count"] = chunk_index


    def check_chunk_index(self, meeting, chunk_index):
        """Rend le numéro du morceau attendu (le suivant), ou refuse un numéro qui saute un morceau."""

        expected_index = meeting["chunk_count"] + 1

        if chunk_index is None:
            return expected_index

        if chunk_index != expected_index:
            raise ValueError(f"Morceau attendu : {expected_index}, reçu : {chunk_index}.")

        return chunk_index


    def transcribe_chunk(self, meeting_id, audio_file_name, audio_bytes, user_consent, chunk_index=None):

        meeting = self.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)
        self.consent_manager.check_participants_consent(meeting=meeting)

        chunk_index = self.check_chunk_index(meeting=meeting, chunk_index=chunk_index)

        chunk_text = self.llm_client.transcribe(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            language="fr",
            prompt=self.get_transcription_prompt(meeting=meeting),
            vocabulary=self.get_vocabulary(meeting=meeting),
        )

        try:
            chunk_summary = self.note_taker.summarize_chunk(chunk_text=chunk_text, meeting=meeting)
        except Exception:
            chunk_summary = None

        self.add_chunk(meeting=meeting, chunk_text=chunk_text, chunk_summary=chunk_summary, chunk_index=chunk_index)
        self.save_meeting(meeting_id=meeting_id)

        return {
            "meeting_id": meeting_id,
            "chunk_index": chunk_index,
            "chunk_text": chunk_text,
            "chunk_summary": chunk_summary,
            "chunk_count": meeting["chunk_count"],
        }