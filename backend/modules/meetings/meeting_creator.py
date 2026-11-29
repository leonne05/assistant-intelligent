import uuid
from datetime import datetime

from modules.meetings.meeting_tool import MeetingTool


class MeetingCreator(MeetingTool):
    """Crée une réunion : titre, participants (sans doublon) et ordre du jour, puis l'enregistre."""

    def __init__(self, meeting_store, consent_manager):
        super().__init__(meeting_store=meeting_store)
        self.consent_manager = consent_manager

        self.max_participants = 20
        self.max_agenda_items = 20


    def clean_participants(self, participants):

        clean_participants = []

        for name in participants:
            name = name.strip()
            already_added = any(known["name"].lower() == name.lower() for known in clean_participants)

            if name and not already_added:
                clean_participants.append({"name": name[:60], "consent": None})

        if len(clean_participants) > self.max_participants:
            raise ValueError(f"Une réunion peut avoir {self.max_participants} participants au maximum.")

        return clean_participants


    def clean_agenda(self, agenda):

        clean_agenda = [item.strip()[:200] for item in agenda if item.strip()]

        if len(clean_agenda) > self.max_agenda_items:
            raise ValueError(f"L'ordre du jour peut avoir {self.max_agenda_items} points au maximum.")

        return clean_agenda


    def create_meeting(self, title, participants, agenda):

        title = title.strip()

        if not title:
            raise ValueError("La réunion doit avoir un titre.")

        participants = self.clean_participants(participants=participants)
        agenda = self.clean_agenda(agenda=agenda)
        meeting_id = uuid.uuid4().hex[:8]

        meeting = {
            "meeting_id": meeting_id,
            "title": title[:120],
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "participants": participants,
            "agenda": agenda,
            "status": "waiting_consent",
            "transcript": "",
            "chunk_count": 0,
            "chunks": [],
            "chunk_summaries": [],
            "report": None,
        }

        self.consent_manager.update_status(meeting=meeting)
        self.meeting_store.add_meeting(meeting=meeting)

        return meeting