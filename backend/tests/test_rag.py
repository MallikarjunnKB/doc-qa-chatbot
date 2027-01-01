from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from app.core.rag import format_context, unique_sources
from app.core import rag
from app.core import graph
from app.core.ingestion import clean_metadata

def make_doc(text, file, page, section):
    """A small helper so each test doesn't repeat the long Document(...) line."""
    return Document(
        page_content=text,
        metadata={"source": file, "page": page, "section": section},
    )

def test_format_context_labels_chunk_with_page_and_section():
    docs = [make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")]

    result = format_context(docs)

    assert "[Page 4, Visitors]" in result
    assert "Visiting is 4 to 6 pm." in result
    
def test_format_context_separates_chunks():
    doc1 = make_doc("No more than two visitors.", "h.pdf", 3, "Visitors")
    doc2 = make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")
    
    result = format_context([doc1,doc2])
    
    assert result.count("---") == 1
    
def test_unique_sources_removes_duplicates():
    doc1 = make_doc("Visiting is 4 to 6 pm.","h.pdf", 3, "Visitors")
    doc2 = make_doc("No more than two visitors.","h.pdf", 3, "Visitors")
    doc3 = make_doc("ICU has stricter rules.","h.pdf", 1, "ICU")
    
    result = unique_sources([doc1,doc2,doc3])
    
    assert len(result) == 2
    
def test_unique_sources_sorted_by_page():
    doc1 = make_doc("Visiting is 4 to 6 pm.","h.pdf", 3, "Visitors")
    doc2 = make_doc("No more than two visitors.","h.pdf", 3, "Visitors")
    doc3 = make_doc("ICU has stricter rules.","h.pdf", 1, "ICU")
    
    result = unique_sources([doc1,doc2,doc3])
    
    pages = [s.page for s in result]
    assert pages == [1,3]
    
def test_unique_sources_keeps_same_page_from_different_files():
     doc1 = make_doc("Visiting is 4 to 6 pm.","h.pdf", 3, "Visitors")
     doc2 = make_doc("No more than two visitors.","g.pdf", 3, "Visitors")
     
     result = unique_sources([doc1,doc2])
     
     assert len(result) == 2
    
def test_answer_question_without_hits_skips_the_model(monkeypatch):
    monkeypatch.setattr(rag, "retrieve", lambda question, owner_id: [])

    def model_must_not_be_called():
        raise AssertionError("the model was called, but there were no hits")

    monkeypatch.setattr(rag, "get_llm", model_must_not_be_called)

    answer = rag.answer_question("anything", "demo")

    assert answer.found is False
    assert answer.text == rag.NOT_FOUND
    assert answer.sources == []


def test_answer_question_not_found_reply_drops_sources(monkeypatch):
    doc = make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")
    monkeypatch.setattr(rag, "retrieve", lambda question, owner_id: [(doc, 0.5)])
    monkeypatch.setattr(rag, "get_llm", lambda: FakeListChatModel(responses=[rag.NOT_FOUND]))

    answer = rag.answer_question("anything", "demo")

    assert answer.found is False
    assert answer.text == rag.NOT_FOUND
    assert answer.sources == []

def test_retrieve_node_puts_hits_in_state(monkeypatch):
    doc = make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")
    monkeypatch.setattr(rag, "retrieve", lambda question, owner_id : [(doc, 0.1)])
    
    result = graph.retrieve_node({"question": "what are the visiting hours", "owner_id": "demo"})
    assert result == {"hits": [(doc, 0.1)]}


def test_route_after_retrieve():
    assert graph.route_after_retrieve({"hits": []}) == "missing"
    assert graph.route_after_retrieve({"hits": [("doc", 0.1)]}) == "found"

def test_build_graph_compiles():
    assert graph.build_graph() is not None
    
def test_answer_with_graph_skips_model_when_nothing_found(monkeypatch):
    monkeypatch.setattr(rag, "retrieve", lambda question, owner_id: [])

    def model_must_not_be_called():
        raise AssertionError("the model was called, but there were no hits")

    monkeypatch.setattr(rag, "get_llm", model_must_not_be_called)

    answer = graph.answer_with_graph("anything", "demo")

    assert answer.found is False
    assert answer.text == rag.NOT_FOUND
    assert answer.sources == []

def test_clean_metadata_stores_doc_id_and_owner_id():
    chunk = Document(page_content="x", metadata={})
    result = clean_metadata(chunk, "h.pdf", "doc1", "alice")
    assert result["doc_id"] == "doc1"
    assert result["owner_id"] == "alice"


class RecordingStore:
    """Remembers how it was searched."""
    def __init__(self):
        self.kwargs = None

    def similarity_search_with_score(self, **kwargs):
        self.kwargs = kwargs
        return []


def test_retrieve_filters_by_owner(monkeypatch):
    store = RecordingStore()
    monkeypatch.setattr(rag, "get_vectorstore", lambda: store)

    rag.retrieve("anything", "alice")

    assert store.kwargs["filter"] == {"owner_id": "alice"}


def test_answer_with_graph_passes_owner_id_to_retrieve(monkeypatch):
    seen = {}

    def fake_retrieve(question, owner_id):
        seen["owner"] = owner_id
        return []

    monkeypatch.setattr(rag, "retrieve", fake_retrieve)

    graph.answer_with_graph("anything", "alice")

    assert seen["owner"] == "alice"
    
def test_stream_answer_joined_tokens_equal_the_final_answer(monkeypatch):
    doc = make_doc("Smoking is not allowed.", "h.pdf", 10, "FAQ")
    monkeypatch.setattr(rag, "retrieve", lambda question, owner_id: [(doc, 0.1)])
    monkeypatch.setattr(rag, "get_llm", lambda: FakeListChatModel(responses=["No smoking here."]))

    events = list(graph.stream_answer("Is smoking allowed?", "demo"))

    tokens = [e["text"] for e in events if e["type"] == "token"]
    done = events[-1]
    assert done["type"] == "done"
    assert "".join(tokens) == done["answer"] == "No smoking here."