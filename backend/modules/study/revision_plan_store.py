from modules.study.study_tool import StudyTool


class RevisionPlanStore(StudyTool):
    """Range les plans de révision : les retrouver, les lister par matière, les supprimer.

    Au démarrage, un plan resté « en cours » (serveur arrêté pendant le calcul) est marqué en erreur.
    """

    def __init__(self, course_store, subject_manager, plan_writer):
        super().__init__(course_store=course_store)
        self.subject_manager = subject_manager
        self.plan_writer = plan_writer

        self.mark_interrupted_plans()


    def mark_interrupted_plans(self):

        for plan in self.memory.list_plans():
            if plan["status"] == "processing":
                plan["status"] = "error"
                plan["error"] = "Traitement interrompu par un redémarrage du serveur : relance le plan."
                self.memory.save_plan(plan_id=plan["plan_id"], subject=plan["subject"], plan=plan)


    def get_plan(self, plan_id):

        plan = self.memory.load_plan(plan_id=plan_id)

        if plan is None:
            return None

        if plan["status"] == "done":
            plan["text"] = self.plan_writer.build_markdown(plan=plan)

        return plan


    def list_plans(self, subject=None):

        subject_name = None

        if subject:
            subject_name = self.subject_manager.find_subject(name=subject)

            if subject_name is None:
                return []

        return [
            {
                "plan_id": plan["plan_id"],
                "subject": plan["subject"],
                "status": plan["status"],
                "exam_date": plan["exam_date"],
                "minutes_per_day": plan["minutes_per_day"],
                "day_count": len(plan["days"]),
                "created_at": plan["created_at"],
            }
            for plan in self.memory.list_plans(subject=subject_name)
        ]


    def delete_plan(self, plan_id):
        return self.memory.delete_plan(plan_id=plan_id)