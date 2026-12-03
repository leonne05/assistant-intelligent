from modules.study.study_tool import StudyTool


class ExplanationTool(StudyTool):
    """Classe mère du mode « explique-moi » : elle ne s'utilise pas directement.

    Elle vérifie la notion demandée, choisit les cours où chercher, trouve les extraits
    qui en parlent et pose la question à l'IA. Les classes filles expliquent ou corrigent.
    """

    def __init__(self, course_store, llm_client, note_searcher, subject_manager, context):

        if type(self) is ExplanationTool:
            raise TypeError("ExplanationTool est une classe mère : crée plutôt une de ses classes filles.")

        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.note_searcher = note_searcher
        self.subject_manager = subject_manager
        self.context = context

        self.max_topic_length = 200
        self.max_extracts = 4


    def get_course_ids(self, course_id=None, subject=None):

        if course_id:
            if course_id not in self.courses:
                raise ValueError("Cours introuvable.")

            return [course_id]

        if subject:
            subject_name = self.subject_manager.find_subject(name=subject)

            if subject_name is None:
                raise ValueError("Matière introuvable.")

            return [course_id for number, course_id, course in self.subject_manager.get_lessons(subject_name=subject_name)]

        return list(self.courses.keys())


    def find_extracts(self, topic, course_ids):

        keywords = self.note_searcher.get_keywords(question=topic)

        if not keywords:
            return []

        scored_extracts = []

        for course_id in course_ids:
            course = self.courses[course_id]

            for note in self.note_searcher.get_course_notes(course_id=course_id, course=course):
                stems = [word[:5] for word in self.note_searcher.get_words(text=note["content"])]
                matches = [stem for stem in stems if stem in keywords]

                if not matches:
                    continue

                score = len(set(matches)) * 5 + len(matches)
                scored_extracts.append((score, {**note, "course_id": course_id}))

        scored_extracts.sort(key=lambda scored_extract: scored_extract[0], reverse=True)

        return [extract for score, extract in scored_extracts[:self.max_extracts]]


    def clean_topic(self, topic):

        topic = (topic or "").strip()

        if not topic:
            raise ValueError("Dis-moi quelle notion tu veux que je t'explique.")

        if len(topic) > self.max_topic_length:
            raise ValueError("La notion est trop longue : résume-la en une phrase.")

        return topic


    def llm_answer(self, text_interaction):
        return self.llm_client.ask(context=self.context, text_interaction=text_interaction)