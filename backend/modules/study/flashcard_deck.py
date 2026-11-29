from modules.study.study_tool import StudyTool


class FlashcardDeck(StudyTool):
    """Retrouve et range les fiches de révision : celles d'un cours ou d'une matière, en supprimer une ou toutes."""

    def __init__(self, course_store, subject_manager):
        super().__init__(course_store=course_store)
        self.subject_manager = subject_manager


    def get_deck(self, course_id):

        if course_id not in self.courses:
            return None

        cards = self.courses[course_id].get("flashcards", [])

        return {"course_id": course_id, "card_count": len(cards), "cards": cards}


    def delete_card(self, course_id, card_id):

        if course_id not in self.courses:
            return None

        cards = self.courses[course_id].get("flashcards", [])
        remaining = [card for card in cards if card["card_id"] != card_id]

        if len(remaining) == len(cards):
            return False

        self.courses[course_id]["flashcards"] = remaining
        self.save_course(course_id=course_id)

        return True


    def delete_deck(self, course_id):

        if course_id not in self.courses:
            return None

        count = len(self.courses[course_id].get("flashcards", []))
        self.courses[course_id]["flashcards"] = []
        self.save_course(course_id=course_id)

        return count


    def get_subject_deck(self, subject):

        subject_name = self.subject_manager.find_subject(name=subject)

        if subject_name is None:
            return None

        lessons = []

        for lesson_number, course_id, course in self.subject_manager.get_lessons(subject_name=subject_name):
            cards = course.get("flashcards", [])

            if cards:
                lessons.append({"lesson_number": lesson_number, "course_id": course_id, "cards": cards})

        return {
            "subject": subject_name,
            "card_count": sum(len(lesson["cards"]) for lesson in lessons),
            "lessons": lessons,
        }