from datetime import date, datetime

from modules.study.study_tool import StudyTool


class RevisionPlanWriter(StudyTool):
    """Écrit le plan de révision en texte (Markdown) et le transforme en fichier à télécharger."""

    def __init__(self, course_store, calendar_text, file_maker):
        super().__init__(course_store=course_store)
        self.calendar_text = calendar_text
        self.file_maker = file_maker


    def build_header_lines(self, plan):
        """Le titre, la date de l'examen, l'avertissement éventuel et la synthèse de chaque leçon."""

        exam_date = date.fromisoformat(plan["exam_date"])
        created = datetime.fromisoformat(plan["created_at"]).strftime("%d/%m/%Y")

        lines = [
            f"# Plan de révision : {plan['subject']}",
            "",
            f"Examen le {self.calendar_text.format_date(day=exam_date)}. "
            f"{len(plan['days'])} jours de travail, {plan['minutes_per_day']} minutes par jour. "
            f"Document généré par JARVIS (module Études) le {created}.",
            "",
        ]

        if plan["warning"]:
            lines += [plan["warning"], ""]

        if plan["skipped_lessons"]:
            numbers = ", ".join(str(number) for number in plan["skipped_lessons"])
            lines += [f"Leçons sans résumé, non incluses dans ce plan : {numbers}.", ""]

        lines += ["## Synthèse de la matière", ""]

        for entry in plan["digest"]:
            lines += [f"### Leçon {entry['lesson_number']}", "", entry["key_points"], ""]

        return lines


    def build_day_lines(self, plan):
        """Le planning, jour par jour, avec la durée de chaque séance."""

        start_date = date.fromisoformat(plan["start_date"])
        lines = ["## Planning", ""]

        for day in plan["days"]:
            day_date = date.fromisoformat(day["date"])
            day_number = (day_date - start_date).days + 1

            lines += [f"### Jour {day_number}, {self.calendar_text.format_date(day=day_date)} : {day['title']}", ""]
            lines += [f"- **{session['minutes']} min** : {session['task']}" for session in day["sessions"]]

            if day["note"]:
                lines += ["", day["note"]]

            lines.append("")

        return lines


    def build_markdown(self, plan):
        return "\n".join(self.build_header_lines(plan=plan) + self.build_day_lines(plan=plan))


    def export(self, plan_id, file_format):

        plan = self.memory.load_plan(plan_id=plan_id)

        if plan is None:
            return None

        if plan["status"] != "done":
            raise ValueError(f"Ce plan n'est pas prêt (statut : {plan['status']}).")

        self.file_maker.check_format(file_format=file_format)

        safe_subject = self.file_maker.safe_name(text=plan["subject"], default="matiere")

        return self.file_maker.make_file(
            markdown=self.build_markdown(plan=plan),
            title=f"Plan de révision {plan['subject']}",
            file_format=file_format,
            file_name=f"jarvis_plan_{safe_subject}_{plan['exam_date']}",
        )