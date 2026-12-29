from fastapi.testclient import TestClient
from app.core.schemas import Answer, Source
from app.api.routes import ask as ask_route, documents as document_route
from dataclasses import replace

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
   
def test_ask_returns_answer_and_sources(monkeypatch):
    fake = Answer(text="No.", sources=[Source(file="h.pdf", page=10, section="FAQ")], found=True)
    
    monkeypatch.setattr(ask_route, "answer_with_graph", lambda question: fake)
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
    def broken(question):
        raise ConnectionError("simulated secret detail")

    monkeypatch.setattr(ask_route, "answer_with_graph", broken)

    response = client.post("/api/v1/ask", json={"question": "Is smoking allowed?"})

    assert response.status_code == 503
    assert "simulated" not in response.text
    
def test_unexpected_bug_is_not_reported_as_unavailable(monkeypatch):
    def buggy(question):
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
    monkeypatch.setattr(document_route, "ingest_pdf", lambda path, display_name=None: ("abc123", 5))
    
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
    monkeypatch.setattr(document_route, "delete_document", lambda doc_id: 0)
    
    response = client.delete("/api/v1/documents/unknown123")

    assert response.status_code == 404
   
def test_upload_returns_503_when_ollama_is_down(monkeypatch):
    def broken(path, display_name=None):
        raise ConnectionError("simulated secret detail")

    monkeypatch.setattr(document_route, "ingest_pdf", broken)

    response = client.post(
        "/api/v1/documents",
        files={"file": ("hospital.pdf", b"%PDF-sample", "application/pdf")},
    )

    assert response.status_code == 503
    assert "simulated" not in response.text