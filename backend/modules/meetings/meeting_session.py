from modules.listening_session import ListeningSession


class MeetingSession(ListeningSession):
    """Séance d'écoute d'une réunion : JARVIS écoute en direct, puis écrit le compte rendu."""

    def __init__(self, meeting_store, consent_manager, meeting_transcriber, audio_processor):
        super().__init__()
        self.meeting_store = meeting_store
        self.consent_manager = consent_manager
        self.meeting_transcriber = meeting_transcriber
        self.audio_processor = audio_processor
        self.finish_on_stop = True

        self.messages["finishing"] = "Je rédige le compte rendu et je cherche les rendez-vous cités."
        self.messages["done"] = (
            "La réunion est terminée : le compte rendu est prêt. "
            "Veux-tu que je l'envoie aux participants ?"
        )


    def get_meeting(self, meeting_id):
        return self.meeting_store.get_meeting(meeting_id=meeting_id)


    def target_exists(self, target_id):
        return self.get_meeting(meeting_id=target_id) is not None


    def build_question(self, target_id):

        meeting = self.get_meeting(meeting_id=target_id)
        names = ", ".join(participant["name"] for participant in meeting["participants"]) or "les participants"

        return (
            f"Je vais écouter et suivre la réunion « {meeting['title']} » avec {names}. "
            "Les participants sont-ils prévenus et d'accord ?"
        )


    def propose(self, target_id, owner=None):

        status = super().propose(target_id=target_id)

        if status is not None and owner and owner.strip():
            self.get_meeting(meeting_id=target_id)["owner"] = " ".join(owner.split())[:60]
            self.meeting_store.save_meeting(meeting_id=target_id)

        return status


    def answer(self, target_id, accepted, everyone_agrees=False):
        """`everyone_agrees` : le détenteur de JARVIS affirme avoir prévenu tout le monde, et que tous sont d'accord."""

        meeting = self.get_meeting(meeting_id=target_id)

        if meeting is not None and accepted and everyone_agrees:
            for participant in meeting["participants"]:
                if participant["consent"] is None:
                    self.consent_manager.set_consent(
                        meeting_id=target_id, participant_name=participant["name"], accepted=True
                    )

        return super().answer(target_id=target_id, accepted=accepted)


    def check_can_listen(self, target_id):
        self.consent_manager.check_participants_consent(meeting=self.get_meeting(meeting_id=target_id))


    def receive_audio(self, target_id, audio_file_name, audio_bytes):

        self.meeting_transcriber.transcribe_chunk(
            meeting_id=target_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=True,
        )


    def finish(self, target_id, extra=None):
        self.audio_processor.finish_live(meeting_id=target_id)