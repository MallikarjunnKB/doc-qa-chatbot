"""Shapes of the data sent over the web."""

from pydantic import BaseModel, Field, ConfigDict

class AskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)


class SourceOut(BaseModel):
    file: str
    page: int
    section: str

class AskResponse(BaseModel):
    answer: str
    found: bool
    sources: list[SourceOut]
    
class DocumentOut(BaseModel):
    doc_id: str
    name: str
    chunks: int