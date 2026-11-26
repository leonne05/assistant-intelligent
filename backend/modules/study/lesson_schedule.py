from datetime import datetime, timedelta


class LessonScheduleWatcher:
    """Regarde dans l'agenda si l'heure d'un cours est arrivée."""

    def __init__(self, agenda_source):
        self.agenda_source = agenda_source
        self.lesson_kind = "cours"
        self.lead_minutes = 10


    def find_current_lesson(self, now=None):
        """Le cours en cours, ou qui commence dans moins de 10 minutes (événement de type « cours »)."""

        now = now or datetime.now()

        for event in self.agenda_source.get_events(day=now.date()):

            if event.get("kind") != self.lesson_kind:
                continue

            start = datetime.fromisoformat(event["start"])
            end = datetime.fromisoformat(event["end"])

            if start - timedelta(minutes=self.lead_minutes) <= now < end:
                return event

        return None