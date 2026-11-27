from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from modules.study.study_instance import study_module


# Discussion avec JARVIS sur tes cours : question, historique.
router = APIRouter(prefix="/study", tags=["study-chat"])



class AskRequest(BaseModel):
    text_interaction: str



@router.get("/ping")
def ping():
    return {"module": "study", "status": "ok"}


@router.post("/ask")
def ask(request: AskRequest):

    try:
        result = study_module.study_chat.ask_llm(text_interaction=request.text_interaction)
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible, réessaie dans une minute.")

    return result


@router.get("/history")
def get_history(limit: int = 20):
    return {"messages": study_module.study_chat.get_history(limit=limit)}


@router.delete("/history")
def clear_history():
    study_module.study_chat.clear_history()
    return {"cleared": True}