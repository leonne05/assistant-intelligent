from fastapi import APIRouter

from modules.study.chat_routes import router as chat_router
from modules.study.course_routes import router as course_router
from modules.study.summary_routes import router as summary_router
from modules.study.event_routes import router as event_router
from modules.study.quiz_routes import router as quiz_router
from modules.study.subject_routes import router as subject_router
from modules.study.plan_routes import router as plan_router
from modules.study.library_routes import router as library_router
from modules.study.explain_routes import router as explain_router
from modules.study.flashcard_routes import router as flashcard_router


# Regroupe les routes du module Études (chaque fichier *_routes.py traite un thème).
router = APIRouter()

router.include_router(chat_router)
router.include_router(course_router)
router.include_router(summary_router)
router.include_router(event_router)
router.include_router(quiz_router)
router.include_router(subject_router)
router.include_router(plan_router)
router.include_router(library_router)
router.include_router(explain_router)
router.include_router(flashcard_router)