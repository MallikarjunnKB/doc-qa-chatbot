# tests/test_isolation.py
from dataclasses import replace

from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.core import rag, vectorstore


def test_bob_cannot_retrieve_alices_chunks(monkeypatch, tmp_path):
    monkeypatch.setattr(vectorstore, "settings", replace(vectorstore.settings, chroma_dir=tmp_path))
    monkeypatch.setattr(vectorstore, "get_embeddings", lambda: DeterministicFakeEmbedding(size=16))
    monkeypatch.setattr(rag, "settings", replace(rag.settings, max_distance=99))

    meta = {"owner_id": "alice", "doc_id": "d1", "source": "h.pdf", "page": 1, "section": "FAQ"}
    vectorstore.get_vectorstore().add_documents(
        [Document(page_content="Smoking is not allowed.", metadata=meta)]
    )

    assert rag.retrieve("Is smoking allowed?", "alice") != []
    assert rag.retrieve("Is smoking allowed?", "bob") == []