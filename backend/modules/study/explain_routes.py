from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal, Optional

from modules.study.study_instance import study_module


# « Explique-moi » : explication d'une notion et vérification de ta réponse.
router = APIRouter(prefix="/study", tags=["study-explain"])



class ExplainRequest(BaseModel):
    topic: str
    level: Literal["simple", "plus_simple", "approfondi"] = "simple"
    course_id: Optional[str] = None
    subject: Optional[str] = None


class ExplainCheck(BaseModel):
    topic: str
    question: str
    answer: str
    course_id: Optional[str] = None
    subject: Optional[str] = None



@router.post("/explain")
def explain_topic(request: ExplainRequest):

    try:
        result = study_module.explainer.explain(
            topic=request.topic,
            level=request.level,
            course_id=request.course_id or None,
            subject=request.subject or None,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible, réessaie dans une minute.")

    return result


@router.post("/explain/check")
def check_explanation(request: ExplainCheck):

    try:
        result = study_module.explanation_checker.check(
            topic=request.topic,
            question=request.question,
            answer=request.answer,
            course_id=request.course_id or None,
            subject=request.subject or None,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=502, detail="Le service est indisponible, réessaie dans une minute.")

    return result