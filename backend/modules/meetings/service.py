import os

from modules.calendar_text import CalendarText
from modules.module6_llm import LlmClient
from modules.meetings.consent_manager import ConsentManager
from modules.meetings.meeting_chat import MeetingChat
from modules.meetings.meeting_creator import MeetingCreator
from modules.meetings.meeting_note_taker import MeetingNoteTaker
from modules.meetings.meeting_store import MeetingStore
from modules.meetings.meeting_transcriber import MeetingTranscriber
from modules.meetings.report_details_reader import ReportDetailsReader
from modules.meetings.report_writer import ReportWriter


class MeetingsService:
    """Façade provisoire : assemble les petites classes du module Réunions et garde les anciens noms de méthodes.

    Chaque classe fait une seule chose ; ce service ne fait que les créer et les relier.
    Il disparaîtra à l'étape 3b, quand les routes appelleront directement les classes.
    """

    def __init__(self, database_path=None):
        folder = os.path.dirname(__file__)

        def read_context(file_name):
            return LlmClient.read_file(file_path=os.path.join(folder, file_name))

        if database_path is None:
            database_path = os.path.abspath(os.path.join(folder, "..", "..", "data", "meetings.db"))

        self.llm_client = LlmClient()
        self.calendar_text = CalendarText()
        self.meeting_store = MeetingStore(database_path=database_path)
        self.memory = self.meeting_store.memory
        self.meetings = self.meeting_store.meetings

        self.context = read_context("context_meetings.txt")
        self.actions_context = read_context("context_meeting_actions.txt")
        self.week_days = self.calendar_text.week_days
        self.months = self.calendar_text.months

        self.meeting_chat = MeetingChat(llm_client=self.llm_client, context=self.context)
        self.consent_manager = ConsentManager(meeting_store=self.meeting_store)
        self.meeting_creator = MeetingCreator(meeting_store=self.meeting_store, consent_manager=self.consent_manager)
        self.note_taker = MeetingNoteTaker(
            llm_client=self.llm_client,
            notes_context=read_context("context_meeting_chunk.txt"),
            max_notes_size=20000,
        )
        self.meeting_transcriber = MeetingTranscriber(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            consent_manager=self.consent_manager,
        )
        self.details_reader = ReportDetailsReader()
        self.report_writer = ReportWriter(
            meeting_store=self.meeting_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            calendar_text=self.calendar_text,
            details_reader=self.details_reader,
            report_context=read_context("context_meeting_report.txt"),
            actions_context=self.actions_context,
            condense_context=read_context("context_meeting_condense.txt"),
        )

        self.max_agenda_items = self.meeting_creator.max_agenda_items
        self.max_list_items = self.details_reader.max_list_items


    def get_status(self):
        return {"module": "meetings", "status": "ok"}


    def ask_llm(self, text_interaction):
        return self.meeting_chat.ask_llm(text_interaction=text_interaction)


    def save_meeting(self, meeting_id):
        return self.meeting_store.save_meeting(meeting_id=meeting_id)

    def get_meeting(self, meeting_id):
        return self.meeting_store.get_meeting(meeting_id=meeting_id)

    def list_meetings(self):
        return self.meeting_store.list_meetings()

    def delete_meeting(self, meeting_id):
        return self.meeting_store.delete_meeting(meeting_id=meeting_id)


    def create_meeting(self, title, participants, agenda):
        return self.meeting_creator.create_meeting(title=title, participants=participants, agenda=agenda)


    def update_status(self, meeting):
        return self.consent_manager.update_status(meeting=meeting)

    def set_consent(self, meeting_id, participant_name, accepted):
        return self.consent_manager.set_consent(meeting_id=meeting_id, participant_name=participant_name, accepted=accepted)

    def check_participants_consent(self, meeting):
        return self.consent_manager.check_participants_consent(meeting=meeting)


    def check_audio(self, audio_bytes, user_consent):
        return self.meeting_transcriber.check_audio(audio_bytes=audio_bytes, user_consent=user_consent)

    def get_vocabulary(self, meeting):
        return self.meeting_transcriber.get_vocabulary(meeting=meeting)

    def get_transcription_prompt(self, meeting):
        return self.meeting_transcriber.get_transcription_prompt(meeting=meeting)

    def transcribe_chunk(self, meeting_id, audio_file_name, audio_bytes, user_consent, chunk_index=None):
        return self.meeting_transcriber.transcribe_chunk(
            meeting_id=meeting_id,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
            chunk_index=chunk_index,
        )


    def is_empty_note(self, note):
        return self.note_taker.is_empty_note(note=note)

    def summarize_chunk(self, chunk_text, meeting=None):
        return self.note_taker.summarize_chunk(chunk_text=chunk_text, meeting=meeting)

    def group_notes(self, notes):
        return self.note_taker.group_notes(notes=notes)


    def format_date(self, day):
        return self.calendar_text.format_date(day=day)

    def get_calendar_text(self):
        return self.calendar_text.get_calendar_text()


    def get_meeting_header(self, meeting):
        return self.report_writer.get_meeting_header(meeting=meeting)

    def clean_text_list(self, raw_list):
        return self.details_reader.clean_text_list(raw_list=raw_list)

    def parse_report_data(self, answer):
        return self.details_reader.parse_report_data(answer=answer)

    def generate_report(self, meeting_id):
        return self.report_writer.generate_report(meeting_id=meeting_id)