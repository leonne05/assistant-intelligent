import json
from datetime import datetime

from modules.study.study_tool import StudyTool


class FlashcardMaker(StudyTool):
    """Fait les fiches de révision (question / réponse) d'un cours avec l'IA, sans doublon."""

    def __init__(self, course_store, llm_client, quiz_maker, flashcards_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.quiz_maker = quiz_maker
        self.flashcards_context = flashcards_context

        self.max_question_length = 300
        self.max_answer_length = 600


    def clean_card(self, raw_card):
        """Garde une fiche seulement si elle a une vraie question et une vraie réponse."""

        if not isinstance(raw_card, dict):
            return None

        question = raw_card.get("question")
        answer_text = raw_card.get("answer")

        if not isinstance(question, str) or not isinstance(answer_text, str):
            return None

        question = " ".join(question.split())[:self.max_question_length]
        answer_text = " ".join(answer_text.split())[:self.max_answer_length]

        if not question or not answer_text:
            return None

        return {
            "question": question,
            "answer": answer_text,
            "topic": str(raw_card.get("topic") or "général")[:60],
            "marked": raw_card.get("marked") is True,
        }


    def parse_cards(self, answer):

        start = answer.find("[")
        end = answer.rfind("]")

        if start == -1 or end == -1:
            return []

        try:
            raw_cards = json.loads(answer[start:end + 1])
        except ValueError:
            return []

        cards = []
        seen_questions = set()

        for raw_card in raw_cards:
            card = self.clean_card(raw_card=raw_card)

            if card is None or card["question"].lower() in seen_questions:
                continue

            seen_questions.add(card["question"].lower())
            cards.append(card)

        return cards


    def generate(self, course_id, card_count=10):

        if course_id not in self.courses:
            return None

        course = self.courses[course_id]
        material = self.quiz_maker.get_quiz_material(course=course)

        if len(material.strip()) < self.quiz_maker.min_quiz_chars:
            raise ValueError("Ce cours n'a pas encore assez de contenu pour faire des fiches.")

        answer = self.llm_client.ask_paced(
            context=self.flashcards_context,
            text_interaction=f"Nombre de fiches demandé : {card_count}\n\nContenu du cours :\n{material}",
        )

        cards = self.parse_cards(answer=answer)[:card_count]

        if not cards:
            raise RuntimeError("Les fiches générées sont inutilisables, réessaie.")

        created_at = datetime.now().isoformat(timespec="seconds")

        for number, card in enumerate(cards, start=1):
            card["card_id"] = f"c{number}"
            card["created_at"] = created_at

        course["flashcards"] = cards
        self.save_course(course_id=course_id)

        return {"course_id": course_id, "card_count": len(cards), "cards": cards}