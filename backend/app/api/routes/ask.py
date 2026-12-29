"""The ask endpoint."""

import logging
from fastapi import APIRouter, HTTPException
from app.core.graph import answer_with_graph
from app.api.schemas import AskRequest, AskResponse, SourceOut

router = APIRouter(prefix="/api/v1")

logger = logging.getLogger(__name__)    

@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        answer = answer_with_graph(request.question)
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
    