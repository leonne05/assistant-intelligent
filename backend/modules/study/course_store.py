from modules.study.study_memory import StudyMemory


class CourseStore:
    """Garde les cours en mémoire vive et dans la base : les retrouver, les créer, les supprimer."""

    def __init__(self, database_path):
        self.memory = StudyMemory(database_path=database_path)
        self.courses = self.memory.load_all_courses()

        for course_id, course in self.courses.items():
            pdf = course["pdf"]

            if pdf is not None and pdf["status"] == "processing":
                pdf["status"] = "error"
                pdf["error"] = "Traitement interrompu par un redémarrage du serveur : renvoie le PDF."
                self.save_course(course_id=course_id)


    def get_course(self, course_id):
        return self.courses.get(course_id)


    def save_course(self, course_id):

        if course_id in self.courses:
            self.memory.save_course(course_id=course_id, course=self.courses[course_id])


    def delete_course(self, course_id):

        if course_id not in self.courses:
            return False

        del self.courses[course_id]
        self.memory.delete_course(course_id=course_id)
        self.memory.delete_quizzes(course_id=course_id)
        self.memory.delete_attempts(course_id=course_id)

        return True


    def list_courses(self):

        return [
            {
                "course_id": course_id,
                "chunk_count": course["chunk_count"],
                "has_summary": course["summary"] is not None,
                "has_pdf": course["pdf"] is not None,
                "pending_events": sum(1 for event in course["events"] if event["status"] == "pending"),
            }
            for course_id, course in self.courses.items()
        ]


    def get_or_create_course(self, course_id):

        if course_id not in self.courses:
            self.courses[course_id] = {
                "transcript": "",
                "chunk_count": 0,
                "chunks": [],
                "chunk_summaries": [],
                "summary": None,
                "pdf": None,
                "events": [],
            }

        return self.courses[course_id]