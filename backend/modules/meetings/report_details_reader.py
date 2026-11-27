import json
import uuid
from datetime import datetime


class ReportDetailsReader:
    """Lit la réponse de l'IA (JSON) et en tire les décisions, les actions et les points en suspens, nettoyés."""

    def __init__(self):
        self.max_list_items = 20


    def empty_details(self):
        return {"decisions": [], "actions": [], "open_points": []}


    def clean_text_list(self, raw_list):

        if not isinstance(raw_list, list):
            return []

        items = []

        for raw_item in raw_list:
            if isinstance(raw_item, str) and raw_item.strip():
                items.append(raw_item.strip()[:300])

        return items[:self.max_list_items]


    def clean_action(self, raw_action):

        if not isinstance(raw_action, dict):
            return None

        what = raw_action.get("what")

        if not isinstance(what, str) or not what.strip():
            return None

        who = raw_action.get("who")

        if not isinstance(who, str) or not who.strip():
            who = "non précisé"

        due = raw_action.get("due")

        try:
            due = datetime.strptime(str(due), "%Y-%m-%d").date().isoformat()
        except ValueError:
            due = None

        return {
            "id": uuid.uuid4().hex[:8],
            "who": who.strip()[:60],
            "what": what.strip()[:300],
            "due": due,
            "status": "open",
        }


    def parse_report_data(self, answer):

        start = answer.find("{")
        end = answer.rfind("}")

        if start == -1 or end == -1:
            return self.empty_details()

        try:
            raw_data = json.loads(answer[start:end + 1])
        except ValueError:
            return self.empty_details()

        if not isinstance(raw_data, dict):
            return self.empty_details()

        raw_actions = raw_data.get("actions")

        if not isinstance(raw_actions, list):
            raw_actions = []

        actions = [self.clean_action(raw_action=raw_action) for raw_action in raw_actions]
        actions = [action for action in actions if action is not None]

        return {
            "decisions": self.clean_text_list(raw_list=raw_data.get("decisions")),
            "actions": actions[:self.max_list_items],
            "open_points": self.clean_text_list(raw_list=raw_data.get("open_points")),
        }