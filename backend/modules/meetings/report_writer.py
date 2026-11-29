from datetime import datetime

from modules.meetings.meeting_tool import MeetingTool


class ReportWriter(MeetingTool):
    """Rédige le compte rendu d'une réunion à partir des notes de chaque morceau, puis en tire les actions."""

    def __init__(self, meeting_store, llm_client, note_taker, calendar_text, details_reader,
                 report_context, actions_context, condense_context):
        super().__init__(meeting_store=meeting_store)
        self.llm_client = llm_client
        self.note_taker = note_taker
        self.calendar_text = calendar_text
        self.details_reader = details_reader
        self.report_context = report_context
        self.actions_context = actions_context
        self.condense_context = condense_context

        self.max_notes_size = 20000


    def get_meeting_header(self, meeting):

        names = [participant["name"] for participant in meeting["participants"]]
        lines = [
            f"Titre de la réunion : {meeting['title']}",
            f"Date de la réunion : {meeting['created_at'][:10]}",
            "Participants : " + (", ".join(names) if names else "(non précisés)"),
        ]

        if meeting["agenda"]:
            lines.append("Ordre du jour :")
            lines += [f"- {item}" for item in meeting["agenda"]]

        return "\n".join(lines)


    def collect_notes(self, meeting_id, meeting):
        """Reprend les notes de chaque morceau (et fait celles qui manquent), sans les notes vides."""

        notes = []

        for index, chunk_text in enumerate(meeting["chunks"]):
            chunk_summary = meeting["chunk_summaries"][index]

            if chunk_summary is None:
                chunk_summary = self.note_taker.summarize_chunk(chunk_text=chunk_text, meeting=meeting)
                meeting["chunk_summaries"][index] = chunk_summary
                self.save_meeting(meeting_id=meeting_id)

            if not self.note_taker.is_empty_note(note=chunk_summary):
                notes.append(chunk_summary)

        if not notes:
            raise ValueError(
                "Aucune note exploitable : tous les extraits ont été jugés sans intérêt. "
                "Vérifie la transcription de la réunion."
            )

        return notes


    def condense_notes(self, notes):
        """Regroupe et résume les notes tant qu'elles sont trop longues pour un seul compte rendu."""

        while len("\n\n".join(notes)) > self.max_notes_size:
            groups = self.note_taker.group_notes(notes=notes)

            if len(groups) >= len(notes):
                raise ValueError("Cette réunion est trop longue pour un compte rendu.")

            notes = [
                self.llm_client.ask_paced(context=self.condense_context, text_interaction="\n\n".join(group))
                for group in groups
            ]

        return "\n\n".join(notes)


    def read_details(self, meeting_text):
        """Demande à l'IA les décisions, actions et points en suspens ; rend aussi si cela a marché."""

        try:
            answer = self.llm_client.ask_paced(
                context=self.actions_context,
                text_interaction=self.calendar_text.get_calendar_text() + "\n\n" + meeting_text,
            )
            return self.details_reader.parse_report_data(answer=answer), True
        except Exception:
            return self.details_reader.empty_details(), False


    def generate_report(self, meeting_id):

        meeting = self.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        if meeting["chunk_count"] == 0:
            raise ValueError("Cette réunion n'a pas encore de transcription.")

        all_notes = self.condense_notes(notes=self.collect_notes(meeting_id=meeting_id, meeting=meeting))
        meeting_text = self.get_meeting_header(meeting=meeting) + "\n\n## Notes prises pendant la réunion\n\n" + all_notes

        report_text = self.llm_client.ask_paced(context=self.report_context, text_interaction=meeting_text)
        details, details_available = self.read_details(meeting_text=meeting_text)

        meeting["report"] = {
            "text": report_text,
            "decisions": details["decisions"],
            "actions": details["actions"],
            "open_points": details["open_points"],
            "details_available": details_available,
            "status": "draft",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

        self.save_meeting(meeting_id=meeting_id)

        return meeting["report"]