from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from app.core.rag import format_context, unique_sources
from app.core import rag
from app.core import graph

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
    monkeypatch.setattr(rag, "retrieve", lambda question: [])

    def model_must_not_be_called():
        raise AssertionError("the model was called, but there were no hits")

    monkeypatch.setattr(rag, "get_llm", model_must_not_be_called)

    answer = rag.answer_question("anything")

    assert answer.found is False
    assert answer.text == rag.NOT_FOUND
    assert answer.sources == []
       
def test_answer_question_not_found_reply_drops_sources(monkeypatch):
    doc = make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")
    monkeypatch.setattr(rag, "retrieve", lambda question: [(doc, 0.5)])
    
    monkeypatch.setattr(rag, "get_llm", lambda: FakeListChatModel(responses=[rag.NOT_FOUND]))
        
    answer = rag.answer_question("anything")
    
    assert answer.found is False
    assert answer.text == rag.NOT_FOUND
    assert answer.sources == []
    

def test_retrieve_node_puts_hits_in_state(monkeypatch):
    doc = make_doc("Visiting is 4 to 6 pm.", "h.pdf", 4, "Visitors")
    monkeypatch.setattr(rag, "retrieve", lambda question: [(doc, 0.1)])
    
    result = graph.retrieve_node({"question": "what are the visiting hours"})
    assert result == {"hits": [(doc, 0.1)]}


def test_route_after_retrieve():
    assert graph.route_after_retrieve({"hits": []}) == "missing"
    assert graph.route_after_retrieve({"hits": [("doc", 0.1)]}) == "found"

def test_build_graph_compiles():
    assert graph.build_graph() is not None
    
def test_answer_with_graph_skips_model_when_nothing_found(monkeypatch):
    monkeypatch.setattr(rag, "retrieve", lambda question: [])

    def model_must_not_be_called():
        raise AssertionError("the model was called, but there were no hits")

    monkeypatch.setattr(rag, "get_llm", model_must_not_be_called)

    # TODO: call graph.answer_with_graph("anything")
    # TODO: assert found is False, text == rag.NOT_FOUND, sources == []