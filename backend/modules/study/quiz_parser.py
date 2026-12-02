import random

from modules.answer_list_parser import AnswerListParser


class QuizParser(AnswerListParser):
    """Lit les questions de quiz renvoyées par l'IA, garde les questions valides et mélange leurs choix."""

    def is_valid(self, raw_item):

        question_text = raw_item.get("question")
        choices = raw_item.get("choices")
        answer_index = raw_item.get("answer")

        if not isinstance(question_text, str) or not question_text.strip():
            return False

        if not isinstance(choices, list) or len(choices) != 4 or not all(isinstance(choice, str) and choice.strip() for choice in choices):
            return False

        if len(set(choice.strip().lower() for choice in choices)) != 4:
            return False

        return isinstance(answer_index, int) and not isinstance(answer_index, bool) and 0 <= answer_index <= 3


    def clean_item(self, raw_item):

        if not self.is_valid(raw_item=raw_item):
            return None

        choices = raw_item["choices"]
        correct_choice = choices[raw_item["answer"]]
        shuffled_choices = list(choices)
        random.shuffle(shuffled_choices)

        return {
            "question": raw_item["question"].strip(),
            "choices": shuffled_choices,
            "answer": shuffled_choices.index(correct_choice),
            "explanation": str(raw_item.get("explanation") or "")[:400],
            "topic": str(raw_item.get("topic") or "général")[:60],
        }