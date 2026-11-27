from modules.study.study_tool import StudyTool


class GapTracker(StudyTool):
    """Dit, notion par notion, ce que l'étudiant maîtrise ou doit retravailler, d'après ses quiz."""

    def __init__(self, course_store):
        super().__init__(course_store=course_store)

        self.weak_rate = 0.5
        self.strong_rate = 0.8


    def get_gaps(self, course_id=None):

        stats = {}

        for row_course_id, topic, correct, answered_at in self.memory.get_attempts(course_id=course_id):
            key = (row_course_id, topic)

            if key not in stats:
                stats[key] = {
                    "course_id": row_course_id,
                    "topic": topic,
                    "attempts": 0,
                    "correct": 0,
                    "last_answered": answered_at,
                }

            stats[key]["attempts"] += 1
            stats[key]["correct"] += correct
            stats[key]["last_answered"] = max(stats[key]["last_answered"], answered_at)

        gaps = []

        for stat in stats.values():
            rate = stat["correct"] / stat["attempts"]
            stat["success_percent"] = round(rate * 100)

            if rate < self.weak_rate:
                stat["level"] = "a_retravailler"
            elif rate < self.strong_rate:
                stat["level"] = "moyen"
            else:
                stat["level"] = "acquis"

            gaps.append(stat)

        gaps.sort(key=lambda gap: (gap["success_percent"], -gap["attempts"]))

        return gaps


    def clear_gaps(self):
        self.memory.clear_attempts()