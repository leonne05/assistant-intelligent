from modules.chunk_transcriber import ChunkTranscriber


class MeetingTranscriber(ChunkTranscriber):
    """Transcrit l'audio d'une réunion, morceau par morceau, seulement si tous les participants sont d'accord."""

    def __init__(self, meeting_store, llm_client, note_taker, consent_manager):
        super().__init__(
            llm_client=llm_client,
            note_taker=note_taker,
            default_prompt="Transcription d'une réunion en français.",
            consent_message="Autorisation refusée : je n'enregistre pas sans ton accord.",
        )
        self.meeting_store = meeting_store
        self.consent_manager = consent_manager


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


    def transcribe_chunk(self, meeting_id, audio_file_name, audio_bytes, user_consent, chunk_index=None):

        meeting = self.meeting_store.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        self.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)
        self.consent_manager.check_participants_consent(meeting=meeting)
        chunk_index = self.check_chunk_index(record=meeting, chunk_index=chunk_index)

        chunk_text = self.transcribe_audio(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            prompt=self.get_transcription_prompt(meeting=meeting),
            vocabulary=self.get_vocabulary(meeting=meeting),
        )
        chunk_summary = self.take_notes(chunk_text=chunk_text, meeting=meeting)

        self.add_chunk(record=meeting, chunk_text=chunk_text, chunk_summary=chunk_summary, chunk_index=chunk_index)
        self.meeting_store.save_meeting(meeting_id=meeting_id)

        return {
            "meeting_id": meeting_id,
            "chunk_index": chunk_index,
            "chunk_text": chunk_text,
            "chunk_summary": chunk_summary,
            "chunk_count": meeting["chunk_count"],
        }