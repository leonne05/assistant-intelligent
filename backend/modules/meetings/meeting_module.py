import os

from modules.audio_splitter import AudioSplitter
from modules.calendar_text import CalendarText
from modules.file_maker import FileMaker
from modules.module6_llm import LlmClient
from modules.simulated_agenda import SimulatedAgenda
from modules.speech import SpokenTextBuilder
from modules.meetings.action_editor import ActionEditor
from modules.meetings.action_tracker import ActionTracker
from modules.meetings.agenda_editor import AgendaEditor
from modules.meetings.appointment_detector import AppointmentDetector
from modules.meetings.appointment_manager import AppointmentManager
from modules.meetings.appointment_notifier import AppointmentNotifier
from modules.meetings.appointment_parser import AppointmentParser
from modules.meetings.conflict_detector import ConflictDetector
from modules.meetings.consent_manager import ConsentManager
from modules.meetings.meeting_audio_processor import MeetingAudioProcessor
from modules.meetings.meeting_chat import MeetingChat
from modules.meetings.meeting_creator import MeetingCreator
from modules.meetings.meeting_note_taker import MeetingNoteTaker
from modules.meetings.meeting_scheduler import MeetingScheduler
from modules.meetings.meeting_store import MeetingStore
from modules.meetings.meeting_transcriber import MeetingTranscriber
from modules.meetings.message_sender import SimulatedMessageSender
from modules.meetings.preparation_builder import PreparationBuilder
from modules.meetings.reminder_builder import ReminderBuilder
from modules.meetings.report_details_reader import ReportDetailsReader
from modules.meetings.report_editor import ReportEditor
from modules.meetings.report_exporter import ReportExporter
from modules.meetings.report_sender import ReportSender
from modules.meetings.report_validator import ReportValidator
from modules.meetings.report_writer import ReportWriter


class MeetingModule:
    """Crée une seule fois les outils du module Réunions et les relie entre eux.

    Sa seule tâche est l'assemblage : chaque outil fait son propre travail,
    et les routes appellent directement l'outil dont elles ont besoin.
    """

    def __init__(self, database_path=None):
        self.meetings_folder = os.path.dirname(__file__)

        if database_path is None:
            database_path = os.path.abspath(os.path.join(self.meetings_folder, "..", "..", "data", "meetings.db"))

        self.llm_client = LlmClient()
        self.calendar_text = CalendarText()
        self.meeting_store = MeetingStore(database_path=database_path)
        self.simulated_agenda = SimulatedAgenda()
        self.message_sender = SimulatedMessageSender()
        self.spoken_text_builder = SpokenTextBuilder()
        self.file_maker = FileMaker()

        self.create_meeting_tools()
        self.create_report_tools()
        self.create_report_follow_up_tools()
        self.create_audio_tools()
        self.create_planning_tools()
        self.create_follow_up_tools()


    def read_context(self, file_name):
        return LlmClient.read_file(file_path=os.path.join(self.meetings_folder, file_name))


    def create_meeting_tools(self):
        """Outils de base d'une réunion : discussion, accords, création, notes et transcription."""

        self.meeting_chat = MeetingChat(llm_client=self.llm_client, context=self.read_context(file_name="context_meetings.txt"))
        self.consent_manager = ConsentManager(meeting_store=self.meeting_store)
        self.meeting_creator = MeetingCreator(meeting_store=self.meeting_store, consent_manager=self.consent_manager)
        self.note_taker = MeetingNoteTaker(
            llm_client=self.llm_client,
            notes_context=self.read_context(file_name="context_meeting_chunk.txt"),
            max_notes_size=20000,
        )
        self.meeting_transcriber = MeetingTranscriber(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            consent_manager=self.consent_manager,
        )


    def create_report_tools(self):
        """Outils qui écrivent le compte rendu : rédaction, lecture des actions, corrections."""

        self.details_reader = ReportDetailsReader()
        self.report_writer = ReportWriter(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            calendar_text=self.calendar_text,
            details_reader=self.details_reader,
            report_context=self.read_context(file_name="context_meeting_report.txt"),
            actions_context=self.read_context(file_name="context_meeting_actions.txt"),
            condense_context=self.read_context(file_name="context_meeting_condense.txt"),
        )
        self.report_editor = ReportEditor(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            details_reader=self.details_reader,
            report_writer=self.report_writer,
            correct_context=self.read_context(file_name="context_meeting_correct.txt"),
        )


    def create_report_follow_up_tools(self):
        """Outils pour la suite du compte rendu : actions, validation, envoi et export."""

        self.action_editor = ActionEditor(meeting_store=self.meeting_store, details_reader=self.details_reader)
        self.report_validator = ReportValidator(meeting_store=self.meeting_store)
        self.report_sender = ReportSender(
            meeting_store=self.meeting_store,
            report_validator=self.report_validator,
            sender=self.message_sender,
        )
        self.report_exporter = ReportExporter(meeting_store=self.meeting_store, file_maker=self.file_maker)


    def create_audio_tools(self):
        """Outils de l'audio : rendez-vous cités dans la réunion et traitement d'un long enregistrement."""

        self.appointment_detector = AppointmentDetector(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            calendar_text=self.calendar_text,
            appointment_parser=AppointmentParser(),
            context=self.read_context(file_name="context_meeting_appointments.txt"),
        )
        self.meeting_audio_processor = MeetingAudioProcessor(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            consent_manager=self.consent_manager,
            meeting_transcriber=self.meeting_transcriber,
            report_writer=self.report_writer,
            splitter=AudioSplitter(),
            appointment_detector=self.appointment_detector,
        )


    def create_planning_tools(self):
        """Outils avant la réunion : conflits d'agenda, horaire, ordre du jour et fiche de préparation."""

        self.conflict_detector = ConflictDetector(meeting_store=self.meeting_store, agenda_source=self.simulated_agenda)
        self.meeting_scheduler = MeetingScheduler(
            meeting_store=self.meeting_store,
            agenda_source=self.simulated_agenda,
            conflict_detector=self.conflict_detector,
        )
        self.agenda_editor = AgendaEditor(meeting_store=self.meeting_store, meeting_creator=self.meeting_creator)
        self.preparation_builder = PreparationBuilder(
            meeting_store=self.meeting_store,
            calendar_text=self.calendar_text,
            conflict_detector=self.conflict_detector,
        )


    def create_follow_up_tools(self):
        """Outils après la réunion : suivi des actions, rappels et rendez-vous à confirmer."""

        self.action_tracker = ActionTracker(meeting_store=self.meeting_store)
        self.reminder_builder = ReminderBuilder(meeting_store=self.meeting_store, action_tracker=self.action_tracker)
        self.appointment_manager = AppointmentManager(
            meeting_store=self.meeting_store,
            agenda_source=self.simulated_agenda,
            conflict_detector=self.conflict_detector,
        )
        self.appointment_notifier = AppointmentNotifier(
            meeting_store=self.meeting_store,
            calendar_text=self.calendar_text,
            sender=self.message_sender,
        )