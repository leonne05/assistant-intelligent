from modules.dated_item_parser import DatedItemParser


class EventParser(DatedItemParser):
    """Lit les échéances (devoirs, examens) renvoyées par l'IA et garde seulement celles qui sont à venir."""

    def clean_item(self, raw_item):

        event_date = self.read_date(raw_item=raw_item)

        if event_date is None:
            return None

        event_type = raw_item.get("type")

        if event_type not in ("devoir", "examen", "autre"):
            event_type = "autre"

        return {
            "type": event_type,
            "title": str(raw_item.get("title") or "Échéance")[:120],
            "date": event_date.isoformat(),
            "time": self.read_time(raw_item=raw_item),
            "source_sentence": str(raw_item.get("source_sentence") or "")[:300],
        }