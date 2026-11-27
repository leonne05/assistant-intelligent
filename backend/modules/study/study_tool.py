class StudyTool:
    """Classe mère des outils d'Études : elle ne s'utilise pas directement.

    Elle donne accès au magasin des cours et à la mémoire. Chaque classe fille fait une seule tâche
    (transcrire, résumer, lire un PDF, faire un quiz...).
    """

    def __init__(self, course_store):

        if type(self) is StudyTool:
            raise TypeError("StudyTool est une classe mère : crée plutôt une de ses classes filles.")

        self.course_store = course_store
        self.memory = course_store.memory


    @property
    def courses(self):
        return self.course_store.courses


    def save_course(self, course_id):
        self.course_store.save_course(course_id=course_id)