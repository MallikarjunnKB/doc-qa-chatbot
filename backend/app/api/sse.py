"""Formats events as Server-Sent Events text."""

import json

from app.api.schemas import SourceOut


def format_sse(event: str, data: dict) -> str:
    """One SSE message: an event line, a data line, and a blank line to finish it."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def event_to_sse(event: dict) -> str:
    """Translate one event from the core into SSE text."""
    if event["type"] == "token":
        return format_sse("token", {"text": event["text"]})
    if event["type"] == "done":
        sources = [
            SourceOut(
                file=source.file,
                page=source.page,
                section=source.section,
            ).model_dump()
            for source in event["sources"]
        ]
        
        return format_sse(
            "done",
            {
                "answer": event["answer"],
                "found": event["found"],
                "sources": sources,
                },
            )
    raise ValueError(f"Unknown event type: {event['type']}")
    
    
    
"""
Core — stream_answer()
Produces Python dictionaries
         ⬇
Web layer — sse.py
Converts dictionaries into SSE text
         ⬇
FastAPI streaming response
Sends events over an open HTTP connection
         ⬇
Frontend
Receives events and displays the answer
"""

"""
Function	What it does
---------------------------------------------------
model_dump()	Pydantic object → Python dictionary
json.dumps()	Python object → JSON string
json.loads()	JSON string → Python object
"""
