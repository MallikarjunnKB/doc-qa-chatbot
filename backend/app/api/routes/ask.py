"""The ask endpoint."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from app.core.graph import answer_with_graph
from app.api.schemas import AskRequest, AskResponse, SourceOut
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/v1")

logger = logging.getLogger(__name__)    

@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, user_id: str = Depends(get_current_user)) -> AskResponse:
    try:
        answer = answer_with_graph(request.question, user_id)
    except ConnectionError:
            logger.exception("Model backend unreachable")
            raise HTTPException(status_code=503, detail="The answer service is unavailable. Please try again shortly.")
    
    return AskResponse(
        answer=answer.text,
        found=answer.found,
        sources=[
            SourceOut(
                file=source.file,
                page=source.page,
                section=source.section
            )
            for source in answer.sources
        ]
    )
    