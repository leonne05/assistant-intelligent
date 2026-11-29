class ChunkTranscriber:
    """Classe mère des transcriptions morceau par morceau (cours ou réunion) : elle ne s'utilise pas directement.

    Elle vérifie l'audio, vérifie le numéro du morceau, transcrit le morceau, en fait les notes
    et l'ajoute au texte déjà reçu. Chaque classe fille dit où ranger le morceau et ce qu'elle vérifie en plus.
    """

    def __init__(self, llm_client, note_taker, default_prompt, consent_message):

        if type(self) is ChunkTranscriber:
            raise TypeError("ChunkTranscriber est une classe mère : crée plutôt une de ses classes filles.")

        self.llm_client = llm_client
        self.note_taker = note_taker
        self.default_prompt = default_prompt
        self.consent_message = consent_message

        self.max_audio_size = 25 * 1024 * 1024


    def check_audio(self, audio_bytes, user_consent):

        if not user_consent:
            raise PermissionError(self.consent_message)

        if len(audio_bytes) == 0:
            raise ValueError("Le fichier audio est vide.")

        if len(audio_bytes) > self.max_audio_size:
            raise ValueError("Le fichier audio dépasse 25 Mo : il faut le découper.")


    def check_chunk_index(self, record, chunk_index):
        """Rend le numéro du morceau attendu (le suivant), ou refuse un numéro qui saute un morceau."""

        expected_index = record["chunk_count"] + 1

        if chunk_index is None:
            return expected_index

        if chunk_index != expected_index:
            raise ValueError(f"Morceau attendu : {expected_index}, reçu : {chunk_index}.")

        return chunk_index


    def transcribe_audio(self, audio_file_name, audio_bytes, prompt, vocabulary):
        return self.llm_client.transcribe(
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            language="fr",
            prompt=prompt,
            vocabulary=vocabulary,
        )


    def take_notes(self, chunk_text, **details):
        """Fait les notes du morceau ; si l'IA échoue, les notes seront refaites plus tard (None)."""

        try:
            return self.note_taker.summarize_chunk(chunk_text=chunk_text, **details)
        except Exception:
            return None


    def add_chunk(self, record, chunk_text, chunk_summary, chunk_index):
        record["transcript"] = (record["transcript"] + " " + chunk_text).strip()
        record["chunks"].append(chunk_text)
        record["chunk_summaries"].append(chunk_summary)
        record["chunk_count"] = chunk_index