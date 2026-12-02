from datetime import date

from modules.study.revision_plan_tool import RevisionPlanTool


class RevisionPlanBuilder(RevisionPlanTool):
    """Remplit un plan de révision en tâche de fond : points clés de chaque leçon, points faibles, puis calendrier."""

    def __init__(self, course_store, gap_tracker, subject_manager, lesson_digester, revision_calendar):
        super().__init__(course_store=course_store)
        self.gap_tracker = gap_tracker
        self.subject_manager = subject_manager
        self.lesson_digester = lesson_digester
        self.revision_calendar = revision_calendar


    def get_weak_topics(self, course_id):

        gaps = self.gap_tracker.get_gaps(course_id=course_id)

        return [gap["topic"] for gap in gaps if gap["level"] == "a_retravailler"]


    def collect_entries(self, plan):
        """Pour chaque leçon prête : ses points clés et ses points faibles. Les leçons sans résumé sont notées à part."""

        entries = []
        weak_topics = {}

        for number, course_id, course in self.subject_manager.get_lessons(subject_name=plan["subject"]):
            material = self.get_lesson_material(course=course)

            if not material:
                plan["skipped_lessons"].append(number)
                continue

            entries.append({
                "lesson_number": number,
                "course_id": course_id,
                "key_points": self.lesson_digester.get_digest(course_id=course_id, course=course, material=material),
            })
            weak_topics[course_id] = self.get_weak_topics(course_id=course_id)

        return entries, weak_topics


    def process(self, plan_id):

        plan = self.memory.load_plan(plan_id=plan_id)

        if plan is None:
            return

        try:
            entries, weak_topics = self.collect_entries(plan=plan)

            schedule = self.revision_calendar.build_schedule(
                entries=entries,
                weak_topics=weak_topics,
                exam_date=date.fromisoformat(plan["exam_date"]),
                start_date=date.fromisoformat(plan["start_date"]),
                minutes_per_day=plan["minutes_per_day"],
            )

            plan["digest"] = entries
            plan["days"] = schedule["days"]
            plan["warning"] = schedule["warning"]
            plan["status"] = "done"

        except Exception as error:
            plan["status"] = "error"
            plan["error"] = str(error)

        self.memory.save_plan(plan_id=plan_id, subject=plan["subject"], plan=plan)