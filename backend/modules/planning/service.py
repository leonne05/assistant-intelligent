
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


class PlanningService:
    def __init__(self, google_service, calendar_id="primary"):
        self.nom = "Planning JARVIS"
        self.service = google_service
        self.calendar_id = calendar_id
        self.timezone = ZoneInfo("Europe/Paris")

    def verifier_dates(self, debut, fin):
        if debut.tzinfo is None or fin.tzinfo is None:
            raise ValueError("Les dates doivent avoir un fuseau horaire.")

        if fin <= debut:
            raise ValueError("La fin doit être après le début.")

    def consulter_evenements(self, debut, fin):
        self.verifier_dates(debut, fin)

        evenements = []
        page_token = None

        while True:
            resultat = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=debut.isoformat(),
                timeMax=fin.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                pageToken=page_token
            ).execute()

            evenements.extend(resultat.get("items", []))
            page_token = resultat.get("nextPageToken")

            if not page_token:
                break

        return evenements

    def ajouter_evenement(self, titre, debut, fin):
        self.verifier_dates(debut, fin)

        evenement = {
            "summary": titre,
            "start": {
                "dateTime": debut.isoformat(),
                "timeZone": "Europe/Paris"
            },
            "end": {
                "dateTime": fin.isoformat(),
                "timeZone": "Europe/Paris"
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "popup", "minutes": 15}
                ]
            }
        }

        return self.service.events().insert(
            calendarId=self.calendar_id,
            body=evenement
        ).execute()

    def modifier_evenement(self, event_id, debut, fin):
        self.verifier_dates(debut, fin)

        evenement = self.service.events().get(
            calendarId=self.calendar_id,
            eventId=event_id
        ).execute()

        evenement["start"] = {
            "dateTime": debut.isoformat(),
            "timeZone": "Europe/Paris"
        }

        evenement["end"] = {
            "dateTime": fin.isoformat(),
            "timeZone": "Europe/Paris"
        }

        return self.service.events().update(
            calendarId=self.calendar_id,
            eventId=event_id,
            body=evenement
        ).execute()

    def supprimer_evenement(self, event_id):
        self.service.events().delete(
            calendarId=self.calendar_id,
            eventId=event_id
        ).execute()

        return {"message": "Événement supprimé."}

    def verifier_disponibilite(self, debut, fin):
        evenements = self.consulter_evenements(debut, fin)

        for evenement in evenements:
            if evenement.get("status") == "cancelled":
                continue

            if evenement.get("transparency") == "transparent":
                continue

            return False

        return True

    def resumer_planning(self, jour):
        debut = datetime.combine(
            jour, time.min, tzinfo=self.timezone
        )
        fin = datetime.combine(
            jour + timedelta(days=1),
            time.min,
            tzinfo=self.timezone
        )

        evenements = self.consulter_evenements(debut, fin)

        if not evenements:
            return "Aucun événement prévu."

        lignes = []

        for evenement in evenements:
            titre = evenement.get("summary", "Sans titre")
            date_debut = evenement.get("start", {})

            if "dateTime" in date_debut:
                horaire = datetime.fromisoformat(
                    date_debut["dateTime"].replace("Z", "+00:00")
                ).astimezone(self.timezone).strftime("%H:%M")
            else:
                horaire = "Toute la journée"

            lignes.append(f"{horaire} - {titre}")

        return "\n".join(lignes)
