from modules.study.study_tool import StudyTool


class RevisionPlanTool(StudyTool):
    """Classe mère des outils qui préparent un plan de révision : elle ne s'utilise pas directement.

    Elle sait trouver le meilleur texte d'une leçon pour réviser (le résumé du PDF s'il existe, sinon celui du cours).
    """

    def __init__(self, course_store):

        if type(self) is RevisionPlanTool:
            raise TypeError("RevisionPlanTool est une classe mère : crée plutôt une de ses classes filles.")

        super().__init__(course_store=course_store)


    def get_lesson_material(self, course):

        pdf = course["pdf"]

        if pdf is not None and pdf["summary"]:
            return pdf["summary"]

        return course["summary"]