import json
import pytest
from app.api.sse import format_sse, event_to_sse
from app.core.rag import Source


def test_format_sse_is_one_line_of_json_even_with_newlines():
    message = format_sse("token", {"text": "a\nb"})
    
    assert message.startswith("event: token\n")
    assert message.endswith("\n\n")
    assert message.count("\n") == 3
    
    txt = message.split("\n")[1]
    assert json.loads(txt.removeprefix("data: ")) == {"text": "a\nb"}

def test_event_to_sse_formats_a_token():
    result = event_to_sse({"type": "token", "text": "No"})

    assert result == 'event: token\ndata: {"text": "No"}\n\n'
    
def test_event_to_sse_formats_done():
    result = event_to_sse({
        "type": "done",
        "answer": "No.",
        "found": True,
        "sources": [
            Source(file="h.pdf", page=10, section="FAQ")
        ],
    })

    data_line = next(
        line for line in result.splitlines()
        if line.startswith("data: ")
    )

    data = json.loads(data_line.removeprefix("data: "))

    assert data["answer"] == "No."
    assert data["found"] is True
    assert data["sources"] == [
        {"file": "h.pdf", "page": 10, "section": "FAQ"}
    ]
    
def test_event_to_sse_rejects_unknown_event_type():
    with pytest.raises(ValueError):
        event_to_sse({"type": "oops"})