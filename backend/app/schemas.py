from pydantic import BaseModel

class Source(BaseModel):
    """Where an answer came from."""
    file: str
    page: int
    section: str
    
class Answer(BaseModel):
    """What we hand back to whoever asked."""
    text: str
    sources: list[Source]
    found: bool