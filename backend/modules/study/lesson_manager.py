import re

from modules.study.study_tool import StudyTool


class LessonManager(StudyTool):
    """Range les leçons dans les matières : numéro de leçon, création d'une leçon, rangement d'un cours existant."""

    def __init__(self, course_store, subject_manager):
        super().__init__(course_store=course_store)
        self.subject_manager = subject_manager


    def next_lesson_number(self, subject_name):

        numbers = [number for number, course_id, course in self.subject_manager.get_lessons(subject_name=subject_name)]

        return max(numbers, default=0) + 1


    def check_lesson_number(self, subject_name, lesson_number, own_course_id=None):

        if lesson_number < 1:
            raise ValueError("Le numéro de leçon doit être 1 ou plus.")

        for number, course_id, course in self.subject_manager.get_lessons(subject_name=subject_name):
            if number == lesson_number and course_id != own_course_id:
                raise ValueError(f"La leçon {lesson_number} existe déjà dans {subject_name}.")


    def build_course_id(self, subject_name, lesson_number):

        slug = re.sub(r"[^a-z0-9]+", "-", self.subject_manager.get_key(name=subject_name)).strip("-") or "matiere"

        return f"{slug}-lecon-{lesson_number}"


    def add_lesson(self, subject, lesson_number=None):

        subject_name = self.subject_manager.ensure_subject(name=subject)

        if not lesson_number:
            lesson_number = self.next_lesson_number(subject_name=subject_name)

        self.check_lesson_number(subject_name=subject_name, lesson_number=lesson_number)

        course_id = self.build_course_id(subject_name=subject_name, lesson_number=lesson_number)

        if course_id in self.courses:
            raise ValueError(f"Un cours nommé {course_id} existe déjà.")

        course = self.course_store.get_or_create_course(course_id=course_id)
        course["subject"] = subject_name
        course["lesson_number"] = lesson_number
        self.save_course(course_id=course_id)

        return {"course_id": course_id, "subject": subject_name, "lesson_number": lesson_number}


    def assign_course(self, course_id, subject, lesson_number=None):

        course = self.courses.get(course_id)

        if course is None:
            return None

        subject_name = self.subject_manager.ensure_subject(name=subject)

        if not lesson_number:
            lesson_number = self.next_lesson_number(subject_name=subject_name)

        self.check_lesson_number(subject_name=subject_name, lesson_number=lesson_number, own_course_id=course_id)

        course["subject"] = subject_name
        course["lesson_number"] = lesson_number
        self.save_course(course_id=course_id)

        return {"course_id": course_id, "subject": subject_name, "lesson_number": lesson_number}