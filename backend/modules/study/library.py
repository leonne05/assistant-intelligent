from modules.study.study_tool import StudyTool


class StudyLibrary(StudyTool):
    """Bibliothèque : la vue d'ensemble de tes matières, avec leurs leçons, leurs quiz et leurs plans de révision."""

    def __init__(self, course_store, subject_manager, quiz_archive, revision_plan_store):
        super().__init__(course_store=course_store)
        self.subject_manager = subject_manager
        self.quiz_archive = quiz_archive
        self.revision_plan_store = revision_plan_store


    def get_library(self, subject=None):

        subjects = []

        for subject_name in self.memory.list_subjects():
            if subject and self.subject_manager.find_subject(name=subject) != subject_name:
                continue

            lessons = self.subject_manager.get_lessons(subject_name=subject_name)

            subjects.append({
                "name": subject_name,
                "lessons": [
                    self.subject_manager.describe_lesson(lesson_number=number, course_id=course_id, course=course)
                    for number, course_id, course in lessons
                ],
                "quizzes": self.quiz_archive.list_quizzes(subject=subject_name),
                "revision_plans": self.revision_plan_store.list_plans(subject=subject_name),
            })

        return {"subjects": subjects}