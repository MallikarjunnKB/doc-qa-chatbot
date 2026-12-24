"""Shapes of the data sent over the web."""

from pydantic import BaseModel

class AskRequest(BaseModel):
    question: str


class SourceOut(BaseModel):
    file: str
    page: int
    section: str

class AskResponse(BaseModel):
    answer: str
    found: bool
    sources: list[SourceOut]