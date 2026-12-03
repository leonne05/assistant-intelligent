import os

from modules.audio_splitter import AudioSplitter
from modules.calendar_text import CalendarText
from modules.file_maker import FileMaker
from modules.module6_llm import LlmClient
from modules.ocr_reader import OcrReader
from modules.study.course_audio_processor import CourseAudioProcessor
from modules.study.course_exporter import CourseExporter
from modules.study.course_note_taker import CourseNoteTaker
from modules.study.course_store import CourseStore
from modules.study.course_summarizer import CourseSummarizer
from modules.study.course_transcriber import CourseTranscriber
from modules.study.event_detector import EventDetector
from modules.study.event_parser import EventParser
from modules.study.explainer import Explainer
from modules.study.explanation_checker import ExplanationChecker
from modules.study.flashcard_deck import FlashcardDeck
from modules.study.flashcard_exporter import FlashcardExporter
from modules.study.flashcard_maker import FlashcardMaker
from modules.study.gap_tracker import GapTracker
from modules.study.lesson_digester import LessonDigester
from modules.study.lesson_manager import LessonManager
from modules.study.lessons import LessonProcessor
from modules.study.library import StudyLibrary
from modules.study.mark_formatter import MarkFormatter
from modules.study.marks import CourseMarks
from modules.study.note_searcher import NoteSearcher
from modules.study.pdf_processor import PdfProcessor
from modules.study.pdf_text_reader import PdfTextReader
from modules.study.quiz_archive import QuizArchive
from modules.study.quiz_corrector import QuizCorrector
from modules.study.quiz_exporter import QuizExporter
from modules.study.quiz_maker import QuizMaker
from modules.study.quiz_parser import QuizParser
from modules.study.review_scheduler import ReviewScheduler
from modules.study.revision_calendar import RevisionCalendar
from modules.study.revision_day_builder import RevisionDayBuilder
from modules.study.revision_offers import RevisionOfferManager
from modules.study.revision_plan_builder import RevisionPlanBuilder
from modules.study.revision_plan_starter import RevisionPlanStarter
from modules.study.revision_plan_store import RevisionPlanStore
from modules.study.revision_plan_writer import RevisionPlanWriter
from modules.study.study_chat import StudyChat
from modules.study.subjects import SubjectManager
from modules.study.vocabulary_manager import VocabularyManager


class StudyModule:
    """Crée une seule fois les outils du module Études et les relie entre eux.

    Sa seule tâche est l'assemblage : chaque outil fait son propre travail,
    et les routes appellent directement l'outil dont elles ont besoin.
    """

    def __init__(self, database_path=None):
        self.study_folder = os.path.dirname(__file__)

        if database_path is None:
            database_path = os.path.abspath(os.path.join(self.study_folder, "..", "..", "data", "study.db"))

        self.llm_client = LlmClient()
        self.calendar_text = CalendarText()
        self.course_store = CourseStore(database_path=database_path)
        self.file_maker = FileMaker()
        self.mark_formatter = MarkFormatter()
        self.course_exporter = CourseExporter(file_maker=self.file_maker, mark_formatter=self.mark_formatter)

        self.create_note_tools()
        self.create_course_tools()
        self.create_lesson_tools()
        self.create_revision_tools()
        self.create_practice_tools()


    def read_context(self, file_name):
        return LlmClient.read_file(file_path=os.path.join(self.study_folder, file_name))


    def create_note_tools(self):
        """Outils de base sur les notes : prise de notes, recherche, discussion, vocabulaire."""

        self.note_taker = CourseNoteTaker(
            llm_client=self.llm_client,
            notes_context=self.read_context(file_name="context_chunk_summary.txt"),
            max_notes_size=20000,
        )
        self.note_searcher = NoteSearcher(course_store=self.course_store)
        self.study_chat = StudyChat(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_searcher=self.note_searcher,
            context=self.read_context(file_name="context_study.txt"),
            answer_reminder=self.read_context(file_name="context_study_reminder.txt"),
        )
        self.vocabulary_manager = VocabularyManager(
            course_store=self.course_store,
            llm_client=self.llm_client,
            vocabulary_context=self.read_context(file_name="context_vocabulary.txt"),
        )


    def create_course_tools(self):
        """Outils qui travaillent sur un cours : échéances, transcription, résumé, PDF, quiz et correction."""

        self.event_detector = EventDetector(
            course_store=self.course_store,
            llm_client=self.llm_client,
            calendar_text=self.calendar_text,
            event_parser=EventParser(),
            events_context=self.read_context(file_name="context_events.txt"),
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
            course_summary_context=self.read_context(file_name="context_course_summary.txt"),
        )
        self.pdf_processor = PdfProcessor(
            course_store=self.course_store,
            llm_client=self.llm_client,
            course_summarizer=self.course_summarizer,
            pdf_text_reader=PdfTextReader(ocr_reader=OcrReader(llm_client=self.llm_client)),
            pdf_summary_context=self.read_context(file_name="context_pdf_summary.txt"),
            global_summary_context=self.read_context(file_name="context_global_summary.txt"),
        )
        self.quiz_maker = QuizMaker(
            course_store=self.course_store,
            llm_client=self.llm_client,
            quiz_parser=QuizParser(),
            mark_formatter=self.mark_formatter,
            quiz_context=self.read_context(file_name="context_quiz.txt"),
        )
        self.quiz_corrector = QuizCorrector(course_store=self.course_store)


    def create_lesson_tools(self):
        """Outils qui rangent et traitent les leçons : matières, leçons, long audio, leçon complète."""

        self.subject_manager = SubjectManager(course_store=self.course_store, note_searcher=self.note_searcher)
        self.lesson_manager = LessonManager(course_store=self.course_store, subject_manager=self.subject_manager)
        self.course_audio_processor = CourseAudioProcessor(
            course_store=self.course_store,
            llm_client=self.llm_client,
            course_transcriber=self.course_transcriber,
            splitter=AudioSplitter(),
        )
        self.lesson_processor = LessonProcessor(
            course_store=self.course_store,
            vocabulary_manager=self.vocabulary_manager,
            course_summarizer=self.course_summarizer,
            pdf_processor=self.pdf_processor,
            course_audio_processor=self.course_audio_processor,
        )


    def create_revision_tools(self):
        """Outils de révision : lacunes, répétition espacée, plans de révision et propositions de révision."""

        self.gap_tracker = GapTracker(course_store=self.course_store)
        self.review_scheduler = ReviewScheduler(course_store=self.course_store)
        self.lesson_digester = LessonDigester(
            course_store=self.course_store,
            llm_client=self.llm_client,
            digest_context=self.read_context(file_name="context_subject_digest.txt"),
        )
        self.revision_plan_starter = RevisionPlanStarter(course_store=self.course_store, subject_manager=self.subject_manager)
        self.revision_plan_builder = RevisionPlanBuilder(
            course_store=self.course_store,
            gap_tracker=self.gap_tracker,
            subject_manager=self.subject_manager,
            lesson_digester=self.lesson_digester,
            revision_calendar=RevisionCalendar(day_builder=RevisionDayBuilder()),
        )
        self.revision_plan_writer = RevisionPlanWriter(
            course_store=self.course_store,
            calendar_text=self.calendar_text,
            file_maker=self.file_maker,
        )
        self.revision_plan_store = RevisionPlanStore(
            course_store=self.course_store,
            subject_manager=self.subject_manager,
            plan_writer=self.revision_plan_writer,
        )
        self.revision_offers = RevisionOfferManager(
            course_store=self.course_store,
            calendar_text=self.calendar_text,
            revision_plan_starter=self.revision_plan_starter,
        )


    def create_practice_tools(self):
        """Outils pour s'entraîner : explications et corrections, passages marqués, fiches et bibliothèque."""

        self.explainer = Explainer(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_searcher=self.note_searcher,
            subject_manager=self.subject_manager,
            context=self.read_context(file_name="context_explain.txt"),
        )
        self.explanation_checker = ExplanationChecker(
            course_store=self.course_store,
            llm_client=self.llm_client,
            note_searcher=self.note_searcher,
            subject_manager=self.subject_manager,
            context=self.read_context(file_name="context_explain_check.txt"),
        )
        self.course_marks = CourseMarks(course_store=self.course_store, mark_formatter=self.mark_formatter)
        self.flashcard_maker = FlashcardMaker(
            course_store=self.course_store,
            llm_client=self.llm_client,
            quiz_maker=self.quiz_maker,
            flashcards_context=self.read_context(file_name="context_flashcards.txt"),
        )
        self.flashcard_deck = FlashcardDeck(course_store=self.course_store, subject_manager=self.subject_manager)
        self.flashcard_exporter = FlashcardExporter(flashcard_deck=self.flashcard_deck, file_maker=self.file_maker)
        self.quiz_archive = QuizArchive(
            course_store=self.course_store,
            quiz_maker=self.quiz_maker,
            subject_manager=self.subject_manager,
        )
        self.quiz_exporter = QuizExporter(
            course_store=self.course_store,
            quiz_archive=self.quiz_archive,
            file_maker=self.file_maker,
        )
        self.study_library = StudyLibrary(
            course_store=self.course_store,
            subject_manager=self.subject_manager,
            quiz_archive=self.quiz_archive,
            revision_plan_store=self.revision_plan_store,
        )