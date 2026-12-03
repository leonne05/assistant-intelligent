from datetime import date, timedelta


class CalendarText:
    """Écrit les dates en français et le petit calendrier donné à l'IA pour comprendre « mardi prochain »."""

    def __init__(self):
        self.week_days = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        self.months = [
            "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
            "août", "septembre", "octobre", "novembre", "décembre",
        ]
        self.days_ahead = 21


    def format_date(self, day):
        return f"{self.week_days[day.weekday()]} {day.day} {self.months[day.month - 1]} {day.year}"


    def get_calendar_text(self):

        today = date.today()

        lines = [f"Date du jour : {self.format_date(day=today)} ({today.isoformat()})", "", "Calendrier :"]

        for day_number in range(1, self.days_ahead + 1):
            day = today + timedelta(days=day_number)
            lines.append(f"- {self.format_date(day=day)} ({day.isoformat()})")

        return "\n".join(lines)