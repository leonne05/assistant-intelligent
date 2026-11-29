from fastapi import FastAPI

from modules.study.routes import router as study_router
from modules.meetings.routes import router as meetings_router
from modules.meetings.meeting_live_routes import meeting_live_router
from modules.study.lesson_live_routes import lesson_live_router


app = FastAPI(title="JARVIS - module 6 (test)")

app.include_router(study_router)
app.include_router(meetings_router)
app.include_router(meeting_live_router)
app.include_router(lesson_live_router)