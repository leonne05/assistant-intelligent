from fastapi import FastAPI

from modules.study.routes import router as study_router
from modules.meetings.routes import router as meetings_router
from modules.meetings.planning_routes import router as meetings_preparation_router
from modules.meetings.planning_routes import agenda_router
from modules.meetings.follow_up_routes import router as follow_up_router
from modules.meetings.appointment_routes import router as appointment_router
from modules.meetings.meeting_live_routes import meeting_live_router
from modules.study.lesson_live_routes import lesson_live_router


app = FastAPI(title="JARVIS - module 6 (test)")

app.include_router(study_router)
app.include_router(meetings_router)
app.include_router(meetings_preparation_router)
app.include_router(agenda_router)
app.include_router(follow_up_router)
app.include_router(appointment_router)
app.include_router(meeting_live_router)
app.include_router(lesson_live_router)