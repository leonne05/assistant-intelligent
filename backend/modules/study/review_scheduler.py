from datetime import date, datetime, timedelta

from modules.study.study_tool import StudyTool


class ReviewScheduler(StudyTool):
    """Planifie les révisions espacées : quelles notions revoir aujourd'hui et lesquelles plus tard."""

    def __init__(self, course_store):
        super().__init__(course_store=course_store)

        self.review_intervals = [1, 3, 7, 15, 30]


    def group_attempts(self, course_id):
        """Regroupe les réponses par notion ; les réponses d'un même quiz forment une seule séance."""

        topics = {}

        for row_course_id, topic, correct, answered_at in self.memory.get_attempts(course_id=course_id):
            key = (row_course_id, topic)

            if key not in topics:
                topics[key] = {"course_id": row_course_id, "topic": topic, "attempts": 0, "correct": 0, "sessions": []}

            topics[key]["attempts"] += 1
            topics[key]["correct"] += correct

            sessions = topics[key]["sessions"]

            if sessions and sessions[-1][0] == answered_at:
                sessions[-1][1] = sessions[-1][1] and bool(correct)
            else:
                sessions.append([answered_at, bool(correct)])

        return topics


    def count_streak(self, sessions):
        """Compte les séances réussies d'affilée, en partant de la plus récente."""

        streak = 0

        for answered_at, session_correct in sessions:
            streak = streak + 1 if session_correct else 0

        return streak


    def build_entry(self, item, today):

        streak = self.count_streak(sessions=item["sessions"])
        last_day = datetime.fromisoformat(item["sessions"][-1][0]).date()
        interval = self.review_intervals[min(streak, len(self.review_intervals) - 1)]
        next_review = last_day + timedelta(days=interval)

        return {
            "course_id": item["course_id"],
            "topic": item["topic"],
            "streak": streak,
            "success_percent": round(item["correct"] * 100 / item["attempts"]),
            "last_answered": last_day.isoformat(),
            "next_review": next_review.isoformat(),
            "days_overdue": (today - next_review).days,
        }


    def get_revision_plan(self, course_id=None, on_date=None):

        today = on_date or date.today()
        due = []
        upcoming = []

        for item in self.group_attempts(course_id=course_id).values():
            entry = self.build_entry(item=item, today=today)

            if entry["days_overdue"] >= 0:
                due.append(entry)
            else:
                upcoming.append(entry)

        due.sort(key=lambda entry: (-entry["days_overdue"], entry["success_percent"]))
        upcoming.sort(key=lambda entry: entry["next_review"])

        return {"date": today.isoformat(), "due_count": len(due), "due": due, "upcoming": upcoming}