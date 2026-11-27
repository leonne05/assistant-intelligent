import json

from modules.study.study_tool import StudyTool


class VocabularyManager(StudyTool):
    """Trouve et garde le vocabulaire d'un cours (termes techniques) pour mieux transcrire et résumer."""

    def __init__(self, course_store, llm_client, vocabulary_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.vocabulary_context = vocabulary_context

        self.max_terms = 80
        self.max_extracted_terms = 60


    def set_vocabulary(self, course_id, terms):

        if course_id not in self.courses:
            return None

        vocabulary = []

        for term in terms:
            term = " ".join(str(term).split())[:60]

            if term and term.lower() not in [kept.lower() for kept in vocabulary]:
                vocabulary.append(term)

        if len(vocabulary) > self.max_terms:
            raise ValueError("Le vocabulaire est limité à 80 mots.")

        self.courses[course_id]["vocabulary"] = vocabulary
        self.save_course(course_id=course_id)

        return vocabulary


    def extract_vocabulary(self, text):

        if not text.strip():
            return []

        try:
            answer = self.llm_client.ask(context=self.vocabulary_context, text_interaction=text[:6000])
            start = answer.find("[")
            end = answer.rfind("]")
            terms = json.loads(answer[start:end + 1])
        except Exception:
            return []

        if not isinstance(terms, list):
            return []

        return [term for term in terms if isinstance(term, str)][:self.max_extracted_terms]


    def get_vocabulary(self, course_id):

        if course_id not in self.courses:
            return None

        return self.courses[course_id].get("vocabulary", [])