import json
from fastapi.testclient import TestClient
from app.core.schemas import Answer, Source
from app.api.routes import ask as ask_route, documents as document_route
from app.core.ingestion import EmptyDocumentError
from dataclasses import replace

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
   
def test_ask_returns_answer_and_sources(monkeypatch):
    fake = Answer(text="No.", sources=[Source(file="h.pdf", page=10, section="FAQ")], found=True)
    
    monkeypatch.setattr(ask_route, "answer_with_graph", lambda question, owner_id: fake)
    response = client.post("/api/v1/ask", json={"question": "Is smoking allowed?"})
    
    assert response.status_code == 200
    assert response.json()["answer"] == "No."
    assert response.json()["found"] is True
    assert response.json()["sources"][0]["page"] == 10
    assert response.json()["sources"][0]["file"] == "h.pdf"
    assert response.json()["sources"][0]["section"] == "FAQ"
    
def test_ask_rejects_empty_and_too_long_questions():
    for bad in ["","   ","x" * 501]:
        response = client.post("/api/v1/ask",json={"question": bad})
        assert response.status_code == 422
        

def test_ask_returns_503_when_the_model_is_unreachable(monkeypatch):
    def broken(question, owner_id):
        raise ConnectionError("simulated secret detail")

    monkeypatch.setattr(ask_route, "answer_with_graph", broken)

    response = client.post("/api/v1/ask", json={"question": "Is smoking allowed?"})

    assert response.status_code == 503
    assert "simulated" not in response.text
    
def test_unexpected_bug_is_not_reported_as_unavailable(monkeypatch):
    def buggy(question, owner_id):
        raise ValueError("a real bug in our code")

    monkeypatch.setattr(ask_route, "answer_with_graph", buggy)
    quiet_client = TestClient(app, raise_server_exceptions=False)

    response = quiet_client.post("/api/v1/ask", json={"question": "Hello?"})

    assert response.status_code == 500
    
def test_upload_rejects_a_file_that_is_not_a_pdf():
    response = client.post("/api/v1/documents", files={
            "file": ("notes.pdf", b"just text", "application/pdf")
        })
    
    assert response.status_code == 415

def test_upload_rejects_a_file_over_the_limit(monkeypatch):
    monkeypatch.setattr(document_route, "settings", replace(document_route.settings, max_upload_mb=0))
    
    response = client.post(
        "/api/v1/documents",files={
            "file": ("test.pdf", b"%PDF-sample content", "application/pdf")
        }
    )

    assert response.status_code == 413


def test_upload_returns_doc_id(monkeypatch):
    monkeypatch.setattr(document_route, "ingest_pdf", lambda path, owner_id, display_name=None: ("abc123", 5))
    
    response = client.post(
        "/api/v1/documents",files={
            "file": ("hospital.pdf", b"%PDF-sample content", "application/pdf")
        }
    )
    assert response.status_code == 201
    assert response.json()["doc_id"] == "abc123"
    assert response.json()["name"] == "hospital.pdf"
    assert response.json()["chunks"] == 5
    
def test_delete_unknown_document_returns_404(monkeypatch):
    monkeypatch.setattr(document_route, "delete_document", lambda doc_id, owner_id: 0)
    
    response = client.delete("/api/v1/documents/unknown123")

    assert response.status_code == 404
   
def test_upload_returns_503_when_ollama_is_down(monkeypatch):
    def broken(path, owner_id, display_name=None):
        raise ConnectionError("simulated secret detail")

    monkeypatch.setattr(document_route, "ingest_pdf", broken)

    response = client.post(
        "/api/v1/documents",
        files={"file": ("hospital.pdf", b"%PDF-sample", "application/pdf")},
    )

    assert response.status_code == 503
    assert "simulated" not in response.text
    
    
def test_documents_route_passes_header_user_down(monkeypatch):
    seen = {}

    def fake_list(owner_id):
        seen["owner"] = owner_id
        return []

    monkeypatch.setattr(document_route, "list_documents", fake_list)

    client.get("/api/v1/documents", headers={"X-Demo-User": "alice"})

    assert seen["owner"] == "alice"


def test_documents_route_uses_demo_user_when_header_is_missing(monkeypatch):
    seen = {}
    monkeypatch.setattr(document_route, "list_documents", lambda owner_id: seen.update(owner=owner_id) or [])

    client.get("/api/v1/documents")

    assert seen["owner"] == "demo"
    
def test_upload_returns_422_when_document_is_empty(monkeypatch):
    def empty_document(path, owner_id, display_name=None):
        raise EmptyDocumentError("No text found")

    monkeypatch.setattr(document_route, "ingest_pdf", empty_document)

    response = client.post(
        "/api/v1/documents",
        headers={"X-Demo-User": "test-user"},
        files={
            "file": ("empty.pdf", b"%PDF-sample", "application/pdf")
        }
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "No readable text found"
    
def test_upload_unexpected_value_error_returns_500(monkeypatch):
    def broken(path, owner_id, display_name=None):
        raise ValueError("Unexpected ingestion bug")

    monkeypatch.setattr(document_route, "ingest_pdf", broken)

    quiet_client = TestClient(app, raise_server_exceptions=False)

    response = quiet_client.post(
        "/api/v1/documents",
        headers={"X-Demo-User": "test-user"},
        files={
            "file": ("hospital.pdf", b"%PDF-sample", "application/pdf")
        }
    )

    assert response.status_code == 500
    
# tests/test_api.py
def test_ask_route_passes_header_user_down(monkeypatch):
    seen = {}

    def fake_answer(question, owner_id):
        seen["owner"] = owner_id
        return Answer(text="No.", sources=[Source(file="h.pdf", page=10, section="FAQ")], found=True)
    
    monkeypatch.setattr(ask_route, "answer_with_graph", fake_answer)
    
    response = client.post(
        "/api/v1/ask",
        json={"question": "What are the visiting hours?"},
        headers={"X-Demo-User": "alice"},
    )

    assert response.status_code == 200
    assert seen['owner'] == 'alice'


def test_upload_route_passes_header_user_down(monkeypatch):
    seen = {}

    def fake_ingest(path, owner_id, display_name=None):
        seen["owner"] = owner_id
        return ("d1", 1)

    monkeypatch.setattr(document_route, "ingest_pdf", fake_ingest)

    response = client.post(
        "/api/v1/documents",
        headers={"X-Demo-User": "alice"},
        files={
            "file": ("hospital.pdf", b"%PDF-sample", "application/pdf")
        },
    )

    assert response.status_code == 201
    assert seen["owner"] == "alice"

def test_cors_allows_the_frontend_origin():
    response = client.options(
        "/api/v1/ask",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-demo-user",
        },
    )
    
    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == "http://localhost:5173"


def test_cors_blocks_an_unknown_origin():
    response = client.options(
        "/api/v1/ask",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-demo-user",
        },
    )

    assert "access-control-allow-origin" not in response.headers
    
# sse 
def fake_events():
    yield {"type": "token", "text": "No"}
    yield {"type": "token", "text": "."}
    yield {"type": "done", "answer": "No.", "found": True,
           "sources": [Source(file="h.pdf", page=10, section="FAQ")]}


def test_stream_sends_tokens_then_done(monkeypatch):
    monkeypatch.setattr(ask_route, "stream_answer", lambda question, owner_id: fake_events())

    response = client.post("/api/v1/ask/stream", json={"question": "Is smoking allowed?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-cache"
    assert response.text.count("event: token") == 2
    assert "event: done" in response.text
    
def test_stream_rejects_an_empty_question(monkeypatch):
    def should_not_run(question, owner_id):
        raise AssertionError("stream_answer should not be called")

    monkeypatch.setattr(ask_route, "stream_answer", should_not_run)

    response = client.post(
        "/api/v1/ask/stream",
        json={"question": ""}
    )

    assert response.status_code == 422
    
def test_stream_sends_an_error_event_when_the_model_is_unreachable(monkeypatch):
    def broken(question, owner_id):
        raise ConnectionError("simulated secret detail")
        yield

    monkeypatch.setattr(ask_route, "stream_answer", broken)

    response = client.post(
        "/api/v1/ask/stream",
        json={"question": "Is smoking allowed?"}
    )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "simulated" not in response.text
    assert "event: done" not in response.text
    
def test_stream_sends_a_generic_error_for_unexpected_bugs(monkeypatch):
    def broken(question, owner_id):
        raise ValueError("a real bug")
        yield

    monkeypatch.setattr(ask_route, "stream_answer", broken)

    response = client.post(
        "/api/v1/ask/stream",
        json={"question": "Is smoking allowed?"}
    )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "Something went wrong." in response.text
    assert "a real bug" not in response.text
    assert "event: done" not in response.text
    
def test_stream_passes_header_user_down(monkeypatch):
    captured = {}

    def fake_stream_answer(question, owner_id):
        captured["owner_id"] = owner_id

        yield {
            "type": "done",
            "answer": "No.",
            "found": True,
            "sources": [],
        }

    monkeypatch.setattr(
        ask_route,
        "stream_answer",
        fake_stream_answer
    )

    response = client.post(
        "/api/v1/ask/stream",
        json={"question": "Is smoking allowed?"},
        headers={"X-Demo-User": "alice"}
    )

    assert response.status_code == 200
    assert captured["owner_id"] == "alice"