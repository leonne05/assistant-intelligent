from datetime import datetime


class ListeningSession:
    """Classe mère des séances d'écoute en direct (réunion ou cours) : elle ne s'utilise pas directement.

    Une séance suit toujours le même déroulement :
    proposée -> acceptée (écoute) -> pause / reprise -> arrêtée -> traitement -> terminée.
    La classe mère gère ce déroulement. Chaque classe fille dit seulement ce qui change :
    comment poser la question, comment recevoir un morceau d'audio, quoi faire à la fin.
    """

    def __init__(self):

        if type(self) is ListeningSession:
            raise TypeError("ListeningSession est une classe mère : crée plutôt une de ses classes filles.")

        self.sessions = {}
        self.extras = {}
        self.finish_on_stop = False

        self.busy_states = ["listening", "paused", "stopped", "finishing"]
        self.messages = {
            "listening": "Je t'écoute, je suis la séance avec toi.",
            "paused": "Séance en pause.",
            "finishing": "Je traite l'enregistrement, ça peut prendre quelques minutes.",
            "done": "C'est terminé.",
            "declined": "D'accord, je n'écoute pas.",
            "cancelled": "Rien n'a été enregistré : la séance est annulée.",
        }


    # --- À remplir par les classes filles ---

    def target_exists(self, target_id):
        raise NotImplementedError("La classe fille doit dire si la réunion ou le cours existe.")


    def build_question(self, target_id):
        raise NotImplementedError("La classe fille doit écrire la question posée au début.")


    def check_can_listen(self, target_id):
        raise NotImplementedError("La classe fille doit vérifier qu'on a le droit d'écouter.")


    def receive_audio(self, target_id, audio_file_name, audio_bytes):
        raise NotImplementedError("La classe fille doit transcrire le morceau d'audio.")


    def finish(self, target_id, extra=None):
        raise NotImplementedError("La classe fille doit lancer le traitement de fin de séance.")


    # --- Déroulement commun ---

    def set_state(self, session, state):
        session["state"] = state
        session["message"] = self.messages.get(state, "")


    def get_session(self, target_id):
        return self.sessions.get(target_id)


    def require_state(self, target_id, allowed_states, error_message):

        session = self.get_session(target_id=target_id)

        if session is None:
            raise ValueError("Aucune séance n'a été proposée.")

        if session["state"] not in allowed_states:
            raise ValueError(error_message)

        return session


    def propose(self, target_id):

        if not self.target_exists(target_id=target_id):
            return None

        session = self.get_session(target_id=target_id)

        if session is not None and session["state"] in self.busy_states:
            raise ValueError("Une séance est déjà en cours.")

        session = {
            "target_id": target_id,
            "state": "proposed",
            "message": self.build_question(target_id=target_id),
            "chunk_count": 0,
            "started_at": None,
            "error": None,
        }
        self.sessions[target_id] = session

        return self.get_status(target_id=target_id)


    def answer(self, target_id, accepted):

        session = self.require_state(
            target_id=target_id,
            allowed_states=["proposed"],
            error_message="Il n'y a aucune question en attente pour cette séance.",
        )

        if not accepted:
            self.set_state(session=session, state="declined")
            return self.get_status(target_id=target_id)

        self.check_can_listen(target_id=target_id)
        self.set_state(session=session, state="listening")
        session["started_at"] = datetime.now().isoformat(timespec="seconds")

        return self.get_status(target_id=target_id)


    def add_audio(self, target_id, audio_file_name, audio_bytes):

        session = self.get_session(target_id=target_id)

        if session is not None and session["state"] == "paused":
            raise ValueError("La séance est en pause : reprends-la d'abord.")

        session = self.require_state(
            target_id=target_id,
            allowed_states=["listening"],
            error_message="Je n'écoute pas : la séance n'est pas démarrée.",
        )

        self.receive_audio(target_id=target_id, audio_file_name=audio_file_name, audio_bytes=audio_bytes)
        session["chunk_count"] += 1

        return self.get_status(target_id=target_id)


    def pause(self, target_id):

        session = self.require_state(
            target_id=target_id,
            allowed_states=["listening"],
            error_message="La séance n'est pas en cours d'écoute.",
        )
        self.set_state(session=session, state="paused")

        return self.get_status(target_id=target_id)


    def resume(self, target_id):

        session = self.require_state(
            target_id=target_id,
            allowed_states=["paused"],
            error_message="La séance n'est pas en pause.",
        )
        self.set_state(session=session, state="listening")

        return self.get_status(target_id=target_id)


    def stop(self, target_id):

        session = self.require_state(
            target_id=target_id,
            allowed_states=["listening", "paused"],
            error_message="La séance n'est pas en cours.",
        )

        if session["chunk_count"] == 0:
            self.set_state(session=session, state="cancelled")
        else:
            self.set_state(session=session, state="finishing" if self.finish_on_stop else "stopped")

        return self.get_status(target_id=target_id)


    def begin_finish(self, target_id, extra=None):

        session = self.require_state(
            target_id=target_id,
            allowed_states=["stopped"],
            error_message="La séance doit d'abord être arrêtée.",
        )
        self.extras[target_id] = extra
        self.set_state(session=session, state="finishing")

        return self.get_status(target_id=target_id)


    def run_finish(self, target_id):
        """À lancer en tâche de fond : traite la séance et note le résultat."""

        session = self.sessions[target_id]

        try:
            self.finish(target_id=target_id, extra=self.extras.pop(target_id, None))
            self.set_state(session=session, state="done")
        except Exception as error:
            session["error"] = str(error)
            self.set_state(session=session, state="error")


    def get_status(self, target_id):

        session = self.get_session(target_id=target_id)

        if session is None:
            return None

        return dict(session)