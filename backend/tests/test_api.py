from fastapi.testclient import TestClient
from app.core.schemas import Answer, Source
from app.api.routes import ask as ask_route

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