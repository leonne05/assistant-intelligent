class AgendaSource:
    """Classe mère : elle décrit ce que tout agenda doit savoir faire, elle ne s'utilise pas directement.

    Chaque agenda (l'agenda simulé d'aujourd'hui, celui de Mariam demain) hérite de cette
    classe et remplit les deux méthodes. Un événement est un dictionnaire :
    {"event_id", "title", "start", "end", "kind"} avec des dates au format AAAA-MM-JJTHH:MM.
    Le "kind" dit de quel genre est l'événement ("cours", "réunion"...), ou None.
    """

    def __init__(self):

        if type(self) is AgendaSource:
            raise TypeError("AgendaSource est une classe mère : crée plutôt une de ses classes filles.")

        self.name = "agenda"


    def get_events(self, day):
        raise NotImplementedError("Cet agenda ne sait pas encore lister ses événements.")


    def add_event(self, title, start, end, kind=None):
        raise NotImplementedError("Cet agenda ne sait pas encore ajouter un événement.")


    def delete_event(self, event_id):
        raise NotImplementedError("Cet agenda ne sait pas encore supprimer un événement.")