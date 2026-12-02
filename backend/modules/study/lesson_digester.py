import hashlib

from modules.study.study_tool import StudyTool


class LessonDigester(StudyTool):
    """Demande à l'IA les points clés d'une leçon, et les garde tant que la leçon ne change pas."""

    def __init__(self, course_store, llm_client, digest_context):
        super().__init__(course_store=course_store)
        self.llm_client = llm_client
        self.digest_context = digest_context


    def get_digest(self, course_id, course, material):

        fingerprint = hashlib.sha1(material.encode("utf-8")).hexdigest()
        digest = course.get("digest")

        if digest and digest["fingerprint"] == fingerprint:
            return digest["text"]

        text = self.llm_client.ask_paced(
            context=self.digest_context,
            text_interaction=material,
        ).strip()

        course["digest"] = {"fingerprint": fingerprint, "text": text}
        self.save_course(course_id=course_id)

        return text