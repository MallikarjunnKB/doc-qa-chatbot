"""The ask endpoint."""

from fastapi import APIRouter
from app.core.graph import answer_with_graph
from app.api.schemas import AskRequest, AskResponse, SourceOut

router = APIRouter(prefix="/api/v1")


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    answer = answer_with_graph(request.question)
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
   