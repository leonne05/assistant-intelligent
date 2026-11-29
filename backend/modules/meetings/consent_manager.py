from modules.meetings.meeting_tool import MeetingTool


class ConsentManager(MeetingTool):
    """Gère l'accord des participants : rien n'est enregistré sans l'accord de tout le monde."""

    def __init__(self, meeting_store):
        super().__init__(meeting_store=meeting_store)


    def update_status(self, meeting):

        consents = [participant["consent"] for participant in meeting["participants"]]

        if False in consents:
            meeting["status"] = "refused"
        elif None in consents:
            meeting["status"] = "waiting_consent"
        else:
            meeting["status"] = "ready"


    def set_consent(self, meeting_id, participant_name, accepted):

        meeting = self.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        for participant in meeting["participants"]:
            if participant["name"].lower() == participant_name.strip().lower():

                if accepted and meeting["chunk_count"] > 0:
                    raise ValueError("La réunion a déjà commencé : on ne peut plus donner son accord, seulement le retirer.")

                participant["consent"] = accepted
                self.update_status(meeting=meeting)
                self.save_meeting(meeting_id=meeting_id)

                return meeting

        raise ValueError(f"{participant_name} ne fait pas partie des participants de cette réunion.")


    def check_participants_consent(self, meeting):

        if meeting["status"] == "refused":
            refused = [participant["name"] for participant in meeting["participants"] if participant["consent"] is False]
            raise PermissionError("Enregistrement impossible : refus de " + ", ".join(refused) + ".")

        if meeting["status"] == "waiting_consent":
            waiting = [participant["name"] for participant in meeting["participants"] if participant["consent"] is None]
            raise PermissionError("Enregistrement impossible : en attente de l'accord de " + ", ".join(waiting) + ".")