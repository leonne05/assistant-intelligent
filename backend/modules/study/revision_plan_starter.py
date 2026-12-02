import uuid
from datetime import date, datetime

from modules.study.revision_plan_tool import RevisionPlanTool


class RevisionPlanStarter(RevisionPlanTool):
    """Vérifie une demande de plan de révision (dates, minutes par jour, leçons prêtes) et crée le plan à remplir."""

    def __init__(self, course_store, subject_manager):
        super().__init__(course_store=course_store)
        self.subject_manager = subject_manager

        self.min_minutes = 15
        self.max_minutes = 240
        self.max_days = 120


    def parse_date(self, text, label):

        try:
            return date.fromisoformat((text or "").strip())
        except ValueError:
            raise ValueError(f"{label} doit être au format AAAA-MM-JJ, par exemple 2026-12-15.")


    def check_request(self, exam_date_text, minutes_per_day, start_date_text):
        """Rend la date de l'examen et la date de début, après avoir vérifié qu'elles sont possibles."""

        exam_date = self.parse_date(text=exam_date_text, label="La date de l'examen")
        start_date = self.parse_date(text=start_date_text, label="La date de début") if start_date_text else date.today()

        if exam_date <= start_date:
            raise ValueError("La date de l'examen doit être après le début du plan.")

        if (exam_date - start_date).days > self.max_days:
            raise ValueError("L'examen est trop loin : un plan couvre au maximum 120 jours.")

        if not self.min_minutes <= minutes_per_day <= self.max_minutes:
            raise ValueError("La durée par jour doit être comprise entre 15 et 240 minutes.")

        return exam_date, start_date


    def check_lessons(self, subject_name):

        lessons = self.subject_manager.get_lessons(subject_name=subject_name)

        if not lessons:
            raise ValueError("Cette matière n'a aucune leçon : ajoute d'abord tes leçons.")

        if not any(self.get_lesson_material(course=course) for number, course_id, course in lessons):
            raise ValueError("Aucune leçon de cette matière n'a encore de résumé : attends la fin du traitement des leçons.")


    def prepare(self, subject, exam_date_text, minutes_per_day, start_date_text=None):

        subject_name = self.subject_manager.find_subject(name=subject)

        if subject_name is None:
            return None

        exam_date, start_date = self.check_request(
            exam_date_text=exam_date_text,
            minutes_per_day=minutes_per_day,
            start_date_text=start_date_text,
        )
        self.check_lessons(subject_name=subject_name)

        plan = {
            "plan_id": uuid.uuid4().hex[:8],
            "subject": subject_name,
            "status": "processing",
            "exam_date": exam_date.isoformat(),
            "start_date": start_date.isoformat(),
            "minutes_per_day": minutes_per_day,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "error": None,
            "warning": None,
            "skipped_lessons": [],
            "digest": [],
            "days": [],
        }

        self.memory.save_plan(plan_id=plan["plan_id"], subject=subject_name, plan=plan)

        return plan