
from app.core import documents


class FakeDocsStore:
    def __init__(self, metadatas):
        self.metadatas = metadatas
        self.where = None

    def get(self, where=None, include=None):
        self.where = where
        return {"metadatas": self.metadatas}


def test_list_documents_groups_chunks_and_filters_by_owner(monkeypatch):
    store = FakeDocsStore([
        {"doc_id": "a", "source": "b.pdf"},
        {"doc_id": "a", "source": "b.pdf"},
        {"doc_id": "c", "source": "a.pdf"},
        {"source": "old.pdf"},                 # no doc_id: must be ignored
    ])
    monkeypatch.setattr(documents, "get_vectorstore", lambda: store)

    result = documents.list_documents("alice")

    assert store.where == {"owner_id": "alice"}
    assert [d["name"] for d in result] == ["a.pdf", "b.pdf"]
    assert result[1]["chunks"] == 2
    
# tests/test_documents.py
class FakeDeleteStore:
    def __init__(self):
        self.where = None
        self.deleted = None

    def get(self, where=None):
        self.where = where
        return {"ids": ["1", "2"]}

    def delete(self, ids):
        self.deleted = ids


def test_delete_document_matches_doc_and_owner(monkeypatch):
    store = FakeDeleteStore()
    monkeypatch.setattr(documents, "get_vectorstore", lambda: store)

    removed = documents.delete_document("d1", "alice")

    assert removed == 2
    assert store.where == {"$and": [{"doc_id": "d1"}, {"owner_id": "alice"}]}
    assert store.deleted == ["1", "2"]