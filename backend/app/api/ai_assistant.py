from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.ai import AskSentinelRequest, AskSentinelResponse
from app.services.ai.assistant import ask_sentinel
from app.services.ai.context_builder import build_context

router = APIRouter(prefix="/api/ai-assistant", tags=["ai-assistant"])


@router.post("/ask", response_model=AskSentinelResponse)
def ask(
    payload: AskSentinelRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    context = build_context(db, question)
    result = ask_sentinel(question, context)

    return AskSentinelResponse(
        summary=result["summary"],
        possible_cause=result["possible_cause"],
        recommended_steps=result["recommended_steps"],
        evidence=context,
        source=result["source"],
        ai_configured=result["ai_configured"],
    )
