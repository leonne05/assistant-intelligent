from datetime import datetime

from modules.meetings.report_tool import ReportTool


class ReportSender(ReportTool):
    """Envoie le compte rendu validé aux participants, chacun avec ses propres actions, et garde les messages envoyés."""

    def __init__(self, meeting_store, report_validator, sender):
        super().__init__(meeting_store=meeting_store)
        self.report_validator = report_validator
        self.sender = sender


    def build_message(self, meeting, report, name):

        subject = f"Compte rendu : {meeting['title']} ({meeting['created_at'][:10]})"
        own_actions = [action for action in report["actions"] if action["who"].lower() == name.lower()]

        if own_actions:
            lines = []

            for action in own_actions:
                due = f" (pour le {action['due']})" if action["due"] else ""
                lines.append(f"- {action['what']}{due}")

            actions_text = "\n".join(lines)
        else:
            actions_text = "Aucune action ne t'est attribuée."

        body = f"Bonjour {name},\n\n{report['text']}\n\n## Tes actions\n\n{actions_text}"

        return subject, body


    def choose_recipients(self, meeting, recipients):
        """Les destinataires demandés (s'ils sont participants), sinon tous ceux qui ont donné leur accord."""

        participant_names = [participant["name"] for participant in meeting["participants"]]

        if not recipients:
            return [participant["name"] for participant in meeting["participants"] if participant["consent"]]

        chosen_names = []

        for recipient in recipients:
            match = next((name for name in participant_names if name.lower() == recipient.strip().lower()), None)

            if match is None:
                raise ValueError(f"{recipient} ne fait pas partie des participants de cette réunion.")

            if match not in chosen_names:
                chosen_names.append(match)

        return chosen_names


    def send(self, meeting_id, recipients=None):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        if report["status"] == "draft":
            raise ValueError("Valide d'abord le compte rendu : je n'envoie pas un brouillon.")

        chosen_names = self.choose_recipients(meeting=meeting, recipients=recipients)

        if not chosen_names:
            raise ValueError("Il n'y a aucun destinataire.")

        outbox = meeting.setdefault("outbox", [])
        sent_messages = []

        for name in chosen_names:
            subject, body = self.build_message(meeting=meeting, report=report, name=name)
            message = self.sender.send(recipient=name, subject=subject, body=body)
            outbox.append(message)
            sent_messages.append(message)

        report["status"] = "sent"
        report["sent_at"] = datetime.now().isoformat(timespec="seconds")
        self.save_meeting(meeting_id=meeting_id)

        return {"meeting_id": meeting_id, "channel": self.sender.channel, "messages": sent_messages}


    def approve_and_send(self, meeting_id, recipients=None):

        if self.report_validator.validate(meeting_id=meeting_id) is None:
            return None

        return self.send(meeting_id=meeting_id, recipients=recipients)


    def get_outbox(self, meeting_id):

        meeting = self.get_meeting(meeting_id=meeting_id)

        if meeting is None:
            return None

        return meeting.get("outbox", [])