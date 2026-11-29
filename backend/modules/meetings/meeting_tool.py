class MeetingTool:
    """Classe mère des outils qui travaillent sur une réunion : elle ne s'utilise pas directement.

    Elle donne accès au magasin des réunions et sait retrouver et sauvegarder une réunion.
    Chaque classe fille fait une seule tâche (accords, transcription, compte rendu, planning...).
    """

    def __init__(self, meeting_store):

        if type(self) is MeetingTool:
            raise TypeError("MeetingTool est une classe mère : crée plutôt une de ses classes filles.")

        self.meeting_store = meeting_store


    @property
    def meetings(self):
        return self.meeting_store.meetings


    def get_meeting(self, meeting_id):
        return self.meeting_store.get_meeting(meeting_id=meeting_id)


    def save_meeting(self, meeting_id):
        self.meeting_store.save_meeting(meeting_id=meeting_id)