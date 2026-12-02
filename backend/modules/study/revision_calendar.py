import math
from datetime import timedelta


class RevisionCalendar:
    """Répartit les leçons sur les jours avant l'examen : jours d'étude, jour des points faibles, veille d'examen."""

    def __init__(self, day_builder):
        self.day_builder = day_builder


    def choose_study_days(self, entries, learning_days):
        """Rend les jours d'étude (quelle leçon, quel passage) et un avertissement si des leçons sont regroupées."""

        study_days = []

        if learning_days < 1 or not entries:
            return study_days, None

        if learning_days >= len(entries):
            base, extra = divmod(learning_days, len(entries))

            for index, entry in enumerate(entries):
                for step in range(base + (1 if index < extra else 0)):
                    study_days.append({"entries": [entry], "step": step})

            return study_days, None

        per_day = math.ceil(len(entries) / learning_days)

        for start in range(0, len(entries), per_day):
            study_days.append({"entries": entries[start:start + per_day], "step": 0})

        warning = (
            f"Il te reste peu de jours pour {len(entries)} leçons : "
            "plusieurs leçons sont regroupées dans la même journée."
        )

        return study_days, warning


    def build_study_days(self, study_days, weak_topics, start_date, minutes_per_day):

        days = []
        previous_entries = None

        for index, study_day in enumerate(study_days):
            day = self.day_builder.build_study_day(
                entries=study_day["entries"],
                step=study_day["step"],
                previous_entries=previous_entries,
                weak_topics=weak_topics,
                minutes_per_day=minutes_per_day,
            )
            day["date"] = (start_date + timedelta(days=index)).isoformat()
            days.append(day)
            previous_entries = study_day["entries"]

        return days


    def build_schedule(self, entries, weak_topics, exam_date, start_date, minutes_per_day):

        total_days = (exam_date - start_date).days
        has_weak_day = total_days >= 5
        learning_days = total_days - 1 - (1 if has_weak_day else 0)

        study_days, warning = self.choose_study_days(entries=entries, learning_days=learning_days)

        if total_days == 1:
            warning = "L'examen est demain : une seule journée de révision générale."

        days = self.build_study_days(
            study_days=study_days,
            weak_topics=weak_topics,
            start_date=start_date,
            minutes_per_day=minutes_per_day,
        )

        if has_weak_day:
            day = self.day_builder.build_weak_day(entries=entries, weak_topics=weak_topics, minutes_per_day=minutes_per_day)
            day["date"] = (exam_date - timedelta(days=2)).isoformat()
            days.append(day)

        day = self.day_builder.build_final_day(entries=entries, minutes_per_day=minutes_per_day)
        day["date"] = (exam_date - timedelta(days=1)).isoformat()
        days.append(day)

        return {"days": days, "warning": warning}