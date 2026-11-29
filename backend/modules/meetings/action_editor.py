import os
from datetime import datetime

from modules.meetings.report_tool import ReportTool


class ActionEditor(ReportTool):
    """Gère les actions du compte rendu (qui fait quoi, pour quand) : ajouter, modifier, supprimer."""

    def __init__(self, meeting_store, details_reader):
        super().__init__(meeting_store=meeting_store)
        self.details_reader = details_reader

        self.action_statuses = ["open", "done"]


    def clean_due(self, due):

        due = (due or "").strip()

        if not due:
            return None

        try:
            return datetime.strptime(due, "%Y-%m-%d").date().isoformat()
        except ValueError:
            raise ValueError("La date doit être au format AAAA-MM-JJ, par exemple 2026-12-15.")


    def clean_who(self, meeting, who):

        who = " ".join((who or "").split())[:60]

        if not who:
            return "non précisé"

        for participant in meeting["participants"]:
            if participant["name"].lower() == who.lower():
                return participant["name"]

        return who


    def clean_what(self, what):

        what = " ".join((what or "").split())[:300]

        if not what:
            raise ValueError("Dis ce qu'il faut faire.")

        return what


    def add_action(self, meeting_id, who, what, due=None):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        what = self.clean_what(what=what)

        if len(report["actions"]) >= self.details_reader.max_list_items:
            raise ValueError("Il y a déjà trop d'actions : supprime-en une avant d'en ajouter.")

        action = {
            "id": os.urandom(4).hex(),
            "who": self.clean_who(meeting=meeting, who=who),
            "what": what,
            "due": self.clean_due(due=due),
            "status": "open",
        }
        report["actions"].append(action)

        self.mark_as_draft(report=report)
        self.save_meeting(meeting_id=meeting_id)

        return action


    def change_action(self, meeting, action, who, what, due, status):
        """Applique les changements demandés à une action (seulement les champs donnés)."""

        if what is not None:
            action["what"] = self.clean_what(what=what)

        if who is not None:
            action["who"] = self.clean_who(meeting=meeting, who=who)

        if due is not None:
            action["due"] = self.clean_due(due=due)

        if status is not None:
            if status not in self.action_statuses:
                raise ValueError("Le statut doit être open ou done.")

            action["status"] = status


    def update_action(self, meeting_id, action_id, who=None, what=None, due=None, status=None):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        action = next((item for item in report["actions"] if item["id"] == action_id), None)

        if action is None:
            return False

        self.change_action(meeting=meeting, action=action, who=who, what=what, due=due, status=status)

        content_changed = what is not None or who is not None or due is not None

        if content_changed:
            self.mark_as_draft(report=report)

        self.save_meeting(meeting_id=meeting_id)

        return action


    def delete_action(self, meeting_id, action_id):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        remaining = [item for item in report["actions"] if item["id"] != action_id]

        if len(remaining) == len(report["actions"]):
            return False

        report["actions"] = remaining
        self.mark_as_draft(report=report)
        self.save_meeting(meeting_id=meeting_id)

        return True