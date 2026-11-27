import os

from modules.calendar_text import CalendarText
from modules.module6_llm import LlmClient
from modules.study.course_note_taker import CourseNoteTaker
from modules.study.course_store import CourseStore
from modules.study.course_summarizer import CourseSummarizer
from modules.study.course_transcriber import CourseTranscriber
from modules.study.event_detector import EventDetector
from modules.study.gap_tracker import GapTracker
from modules.study.note_searcher import NoteSearcher
from modules.study.pdf_processor import PdfProcessor
from modules.study.quiz_maker import QuizMaker
from modules.study.review_scheduler import ReviewScheduler
from modules.study.study_chat import StudyChat
from modules.study.vocabulary_manager import VocabularyManager


class StudyService:
    """Façade : assemble les petites classes du module Études et garde les anciens noms de méthodes.

    Chaque classe fait une seule chose ; ce service ne fait que les créer et les relier.
    """

    def __init__(self, database_path=None):
        folder = os.path.dirname(__file__)

        def read_context(file_name):
            return LlmClient.read_file(file_path=os.path.join(folder, file_name))

        if database_path is None:
            database_path = os.path.abspath(os.path.join(folder, "..", "..", "data", "study.db"))

        self.llm_client = LlmClient()
        self.calendar_text = CalendarText()
        self.course_store = CourseStore(database_path=database_path)
        self.memory = self.course_store.memory

        self.note_taker = CourseNoteTaker(
            llm_client=self.llm_client,
            notes_context=read_context("context_chunk_summary.txt"),
            max_notes_size=20000,
        )
        self.note_searcher = NoteSearcher(course_store=self.course_store)
        self.study_chat = StudyChat(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_searcher=self.note_searcher,
            context=read_context("context_study.txt"),
        )
        self.vocabulary_manager = VocabularyManager(
            course_store=self.course_store,
            llm_client=self.llm_client,
            vocabulary_context=read_context("context_vocabulary.txt"),
        )
        self.event_detector = EventDetector(
            course_store=self.course_store,
            llm_client=self.llm_client,
            calendar_text=self.calendar_text,
            events_context=read_context("context_events.txt"),
        )
        self.course_transcriber = CourseTranscriber(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            event_detector=self.event_detector,
        )
        self.course_summarizer = CourseSummarizer(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_taker=self.note_taker,
            course_summary_context=read_context("context_course_summary.txt"),
        )
        self.pdf_processor = PdfProcessor(
            course_store=self.course_store,
            llm_client=self.llm_client,
            course_summarizer=self.course_summarizer,
            pdf_summary_context=read_context("context_pdf_summary.txt"),
            global_summary_context=read_context("context_global_summary.txt"),
        )
        self.quiz_maker = QuizMaker(
            course_store=self.course_store,
            llm_client=self.llm_client,
            quiz_context=read_context("context_quiz.txt"),
        )
        self.gap_tracker = GapTracker(course_store=self.course_store)
        self.review_scheduler = ReviewScheduler(course_store=self.course_store)


    @property
    def courses(self):
        return self.course_store.courses


    @property
    def summary_jobs(self):
        return self.course_summarizer.summary_jobs


    @property
    def min_quiz_chars(self):
        return self.quiz_maker.min_quiz_chars


    def get_status(self):
        return {"module": "study", "status": "ok"}


    def save_course(self, course_id):
        return self.course_store.save_course(course_id=course_id)

    def delete_course(self, course_id):
        return self.course_store.delete_course(course_id=course_id)

    def list_courses(self):
        return self.course_store.list_courses()

    def get_or_create_course(self, course_id):
        return self.course_store.get_or_create_course(course_id=course_id)

    def get_course_transcript(self, course_id):
        return self.course_store.get_course(course_id=course_id)


    def ask_llm(self, text_interaction):
        return self.study_chat.ask_llm(text_interaction=text_interaction)

    def get_history(self, limit):
        return self.study_chat.get_history(limit=limit)

    def clear_history(self):
        return self.study_chat.clear_history()


    def normalize_text(self, text):
        return self.note_searcher.normalize_text(text=text)

    def get_words(self, text):
        return self.note_searcher.get_words(text=text)

    def get_keywords(self, question):
        return self.note_searcher.get_keywords(question=question)

    def get_course_notes(self, course_id, course):
        return self.note_searcher.get_course_notes(course_id=course_id, course=course)

    def format_notes(self, notes):
        return self.note_searcher.format_notes(notes=notes)


    def transcribe_course(self, audio_file_name, audio_bytes, user_consent):
        return self.course_transcriber.transcribe_course(
            audio_file_name=audio_file_name, audio_bytes=audio_bytes, user_consent=user_consent,
        )

    def transcribe_chunk(self, course_id, chunk_index, audio_file_name, audio_bytes, user_consent):
        return self.course_transcriber.transcribe_chunk(
            course_id=course_id,
            chunk_index=chunk_index,
            audio_file_name=audio_file_name,
            audio_bytes=audio_bytes,
            user_consent=user_consent,
        )


    def set_vocabulary(self, course_id, terms):
        return self.vocabulary_manager.set_vocabulary(course_id=course_id, terms=terms)

    def extract_vocabulary(self, text):
        return self.vocabulary_manager.extract_vocabulary(text=text)

    def get_vocabulary(self, course_id):
        return self.vocabulary_manager.get_vocabulary(course_id=course_id)


    def summarize_course(self, course_id, paced=False, redo=False, progress=None):
        return self.course_summarizer.summarize_course(
            course_id=course_id, paced=paced, redo=redo, progress=progress,
        )

    def prepare_summary_job(self, course_id, redo=False):
        return self.course_summarizer.prepare_summary_job(course_id=course_id, redo=redo)

    def process_summary_job(self, course_id):
        return self.course_summarizer.process_summary_job(course_id=course_id)

    def get_summary_status(self, course_id):
        return self.course_summarizer.get_summary_status(course_id=course_id)


    def prepare_pdf(self, course_id, pdf_file_name, pdf_bytes):
        return self.pdf_processor.prepare_pdf(
            course_id=course_id, pdf_file_name=pdf_file_name, pdf_bytes=pdf_bytes,
        )

    def process_pdf(self, course_id, pdf_groups):
        return self.pdf_processor.process_pdf(course_id=course_id, pdf_groups=pdf_groups)

    def get_pdf_status(self, course_id):
        return self.pdf_processor.get_pdf_status(course_id=course_id)


    def format_date(self, day):
        return self.calendar_text.format_date(day=day)

    def detect_course_events(self, course_id):
        return self.event_detector.detect_course_events(course_id=course_id)

    def get_events(self, course_id):
        return self.event_detector.get_events(course_id=course_id)

    def decide_event(self, course_id, event_id, status):
        return self.event_detector.decide_event(course_id=course_id, event_id=event_id, status=status)


    def get_quiz_material(self, course):
        return self.quiz_maker.get_quiz_material(course=course)

    def generate_quiz(self, course_id, question_count, topics=None):
        return self.quiz_maker.generate_quiz(course_id=course_id, question_count=question_count, topics=topics)

    def get_public_quiz(self, quiz):
        return self.quiz_maker.get_public_quiz(quiz=quiz)

    def get_quiz(self, quiz_id):
        return self.quiz_maker.get_quiz(quiz_id=quiz_id)

    def correct_quiz(self, quiz_id, answers):
        return self.quiz_maker.correct_quiz(quiz_id=quiz_id, answers=answers)


    def get_gaps(self, course_id=None):
        return self.gap_tracker.get_gaps(course_id=course_id)

    def clear_gaps(self):
        return self.gap_tracker.clear_gaps()

    def get_revision_plan(self, course_id=None, on_date=None):
        return self.review_scheduler.get_revision_plan(course_id=course_id, on_date=on_date)