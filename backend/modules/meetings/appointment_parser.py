from modules.dated_item_parser import DatedItemParser


class AppointmentParser(DatedItemParser):
    """Lit les rendez-vous renvoyés par l'IA : garde ceux qui ont une vraie date à venir, nettoie l'heure et la personne."""

    def clean_item(self, raw_item):

        appointment_date = self.read_date(raw_item=raw_item)

        if appointment_date is None:
            return None

        person = raw_item.get("with")
        person = " ".join(person.split())[:60] if isinstance(person, str) and person.strip() else None

        return {
            "title": str(raw_item.get("title") or "Rendez-vous")[:120],
            "date": appointment_date.isoformat(),
            "time": self.read_time(raw_item=raw_item),
            "with": person,
            "source_sentence": str(raw_item.get("source_sentence") or "")[:300],
        }