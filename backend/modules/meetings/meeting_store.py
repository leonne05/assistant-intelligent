from modules.meetings.meetings_memory import MeetingsMemory


class MeetingStore:
    """Garde les réunions en mémoire vive et dans la base : les retrouver, les ajouter, les lister, les supprimer."""

    def __init__(self, database_path):
        self.memory = MeetingsMemory(database_path=database_path)
        self.meetings = self.memory.load_all_meetings()

        for meeting in self.meetings.values():
            meeting.setdefault("chunk_summaries", [None] * meeting["chunk_count"])
            meeting.setdefault("report", None)


    def get_meeting(self, meeting_id):
        return self.meetings.get(meeting_id)


    def save_meeting(self, meeting_id):

        if meeting_id in self.meetings:
            self.memory.save_meeting(meeting_id=meeting_id, meeting=self.meetings[meeting_id])


    def add_meeting(self, meeting):
        self.meetings[meeting["meeting_id"]] = meeting
        self.save_meeting(meeting_id=meeting["meeting_id"])


    def delete_meeting(self, meeting_id):

        if meeting_id not in self.meetings:
            return False

        del self.meetings[meeting_id]
        self.memory.delete_meeting(meeting_id=meeting_id)

        return True


    def list_meetings(self):

        return [
            {
                "meeting_id": meeting_id,
                "title": meeting["title"],
                "created_at": meeting["created_at"],
                "status": meeting["status"],
                "participant_count": len(meeting["participants"]),
                "chunk_count": meeting["chunk_count"],
                "has_report": meeting["report"] is not None,
            }
            for meeting_id, meeting in self.meetings.items()
        ]