import json


class AnswerListParser:
    """Classe mère des lecteurs de listes JSON renvoyées par l'IA : elle ne s'utilise pas directement.

    Elle trouve la liste dans la réponse, puis garde seulement les éléments que la classe fille juge valides.
    Chaque classe fille décrit comment nettoyer un élément (clean_item).
    """

    def __init__(self):

        if type(self) is AnswerListParser:
            raise TypeError("AnswerListParser est une classe mère : crée plutôt une de ses classes filles.")


    def read_list(self, answer):

        start = answer.find("[")
        end = answer.rfind("]")

        if start == -1 or end == -1:
            return []

        try:
            return json.loads(answer[start:end + 1])
        except ValueError:
            return []


    def parse(self, answer):

        items = []

        for raw_item in self.read_list(answer=answer):
            if not isinstance(raw_item, dict):
                continue

            item = self.clean_item(raw_item=raw_item)

            if item is not None:
                items.append(item)

        return items


    def clean_item(self, raw_item):
        raise NotImplementedError("La classe fille doit nettoyer chaque élément.")