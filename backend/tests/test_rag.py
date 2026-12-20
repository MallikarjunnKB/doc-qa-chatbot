from langchain_core.documents import Document
from app.rag import format_context, unique_sources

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
    
"""
Test 2: test_format_context_separates_chunks

Build two docs, call format_context, and assert that the separator --- appears exactly once.
Hint: strings have .count("---"), so result.count("---") == 1.

Test 3: test_unique_sources_removes_duplicates

Use the three docs from the manual check (two on page 3, one on page 1).
Assert that len(result) equals 2.

Test 4: test_unique_sources_sorted_by_page

Same docs, but put the page 3 docs first in the list.
Assert the page numbers come out as [1, 3].
Hint: build the list of pages with a comprehension, [s.page for s in result], then compare it with [1, 3].

Test 5: test_unique_sources_keeps_same_page_from_different_files

Two docs: h.pdf page 3 and g.pdf page 3.
Assert that len(result) equals 2.
This is the break-it test from before, turned into a permanent check.
"""
