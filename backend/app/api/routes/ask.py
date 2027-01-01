"""The ask endpoint."""

import logging
from collections.abc import Iterator
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from app.core.graph import answer_with_graph, stream_answer
from app.api.schemas import AskRequest, AskResponse, SourceOut
from app.api.deps import get_current_user
from app.api.sse import event_to_sse, format_sse

router = APIRouter(prefix="/api/v1")

logger = logging.getLogger(__name__)    

@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, user_id: str = Depends(get_current_user)) -> AskResponse:
    try:
        answer = answer_with_graph(request.question, user_id)
    except ConnectionError:
        logger.exception("Model backend unreachable") # for developer
        raise HTTPException(status_code=503, detail="The answer service is unavailable. Please try again shortly.") # for user
    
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
    

def event_stream(question: str, owner_id: str) -> Iterator[str]:
    """Yield SSE text for each event. Failures become an 'error' event."""
    try:
        for event in stream_answer(question,owner_id):
            yield event_to_sse(event)
    except ConnectionError:
        logger.exception("Model backend unreachable during stream")
        yield format_sse("error", {"message": "The answer service is unavailable. Please try again shortly."})
    except Exception:
        logger.exception("Unexpected error during stream")
        yield format_sse("error", {"message": "Something went wrong."})


@router.post("/ask/stream")
def ask_stream(request: AskRequest, user_id: str = Depends(get_current_user)) -> StreamingResponse:
    return StreamingResponse(event_stream(request.question, user_id), 
                             media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
