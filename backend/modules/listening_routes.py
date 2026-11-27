from fastapi import BackgroundTasks, File, HTTPException, UploadFile


# Outils partagés par les séances d'écoute en direct (réunions et cours).


def call_session(function, **kwargs):
    """Appelle une action de la séance et transforme les erreurs en réponses claires."""

    try:
        result = function(**kwargs)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if result is None:
        raise HTTPException(status_code=404, detail="Réunion ou cours introuvable.")

    return result


def add_common_routes(router, session):
    """Les routes identiques pour les réunions et les cours : audio, pause, reprise, arrêt, statut."""

    @router.post("/{target_id}/audio")
    def add_audio(target_id: str, audio_file: UploadFile = File(...)):
        return call_session(
            session.add_audio,
            target_id=target_id,
            audio_file_name=audio_file.filename,
            audio_bytes=audio_file.file.read(),
        )

    @router.post("/{target_id}/pause")
    def pause(target_id: str):
        return call_session(session.pause, target_id=target_id)

    @router.post("/{target_id}/resume")
    def resume(target_id: str):
        return call_session(session.resume, target_id=target_id)

    @router.post("/{target_id}/stop")
    def stop(target_id: str, background_tasks: BackgroundTasks):

        status = call_session(session.stop, target_id=target_id)

        if status["state"] == "finishing":
            background_tasks.add_task(session.run_finish, target_id=target_id)

        return status

    @router.get("/{target_id}/status")
    def get_status(target_id: str):

        status = session.get_status(target_id=target_id)

        if status is None:
            raise HTTPException(status_code=404, detail="Aucune séance pour ce cours ou cette réunion.")

        return status