
from datetime import date, datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from modules.planning.service import PlanningService


class TestPlanningService:
    def setup_method(self):
        # Simuler Google Calendar
        self.google = MagicMock()
        self.planning = PlanningService(self.google)
        self.paris = ZoneInfo("Europe/Paris")

        self.debut = datetime(
            2026, 12, 3, 10, 0,
            tzinfo=self.paris
        )

        self.fin = datetime(
            2026, 12, 3, 11, 0,
            tzinfo=self.paris
        )

    def test_consulter_evenements(self):
        self.google.events.return_value.list.return_value.execute.return_value = {
            "items": [{"summary": "Réunion JARVIS"}]
        }

        resultat = self.planning.consulter_evenements(
            self.debut, self.fin
        )

        assert len(resultat) == 1

    def test_ajouter_evenement(self):
        self.planning.ajouter_evenement(
            "Réunion JARVIS",
            self.debut,
            self.fin
        )

        self.google.events.return_value.insert.assert_called_once()

    def test_modifier_evenement(self):
        self.planning.modifier_evenement(
            "event123",
            self.debut,
            self.fin
        )

        self.google.events.return_value.update.assert_called_once()

    def test_supprimer_evenement(self):
        self.planning.supprimer_evenement("event123")

        self.google.events.return_value.delete.assert_called_once()

    def test_creneau_libre(self):
        self.google.events.return_value.list.return_value.execute.return_value = {
            "items": []
        }

        resultat = self.planning.verifier_disponibilite(
            self.debut, self.fin
        )

        assert resultat is True

    def test_creneau_occupe(self):
        self.google.events.return_value.list.return_value.execute.return_value = {
            "items": [{"summary": "Réunion"}]
        }

        resultat = self.planning.verifier_disponibilite(
            self.debut, self.fin
        )

        assert resultat is False

    def test_resume_planning(self):
        self.google.events.return_value.list.return_value.execute.return_value = {
            "items": [
                {
                    "summary": "Brunch",
                    "start": {
                        "dateTime": "2026-12-03T11:00:00+01:00"
                    }
                }
            ]
        }

        resultat = self.planning.resumer_planning(
            date(2026, 12, 3)
        )

        assert "Brunch" in resultat
