import re
from datetime import date, datetime

from modules.answer_list_parser import AnswerListParser


class DatedItemParser(AnswerListParser):
    """Classe mère des lecteurs d'éléments datés (échéances d'un cours, rendez-vous d'une réunion).

    Elle ne s'utilise pas directement : elle sait lire une date à venir et une heure valide.
    """

    def __init__(self):

        if type(self) is DatedItemParser:
            raise TypeError("DatedItemParser est une classe mère : crée plutôt une de ses classes filles.")

        super().__init__()


    def read_date(self, raw_item):
        """Renvoie la date si elle est valide et pas encore passée, sinon None."""

        try:
            item_date = datetime.strptime(str(raw_item.get("date")), "%Y-%m-%d").date()
        except ValueError:
            return None

        if item_date < date.today():
            return None

        return item_date


    def read_time(self, raw_item):
        """Renvoie l'heure au format HH:MM, ou None si elle manque ou n'est pas valide."""

        item_time = raw_item.get("time")

        if not isinstance(item_time, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", item_time):
            return None

        return item_time