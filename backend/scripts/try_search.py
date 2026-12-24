"""Quick test: ask a question and see which chunks the database finds."""

import sys
from app.core.vectorstore import get_vectorstore
from app.config import settings

# Everything typed after the file name becomes the question.
question = " ".join(sys.argv[1:]) or "What services does the hospital offer?"

store = get_vectorstore()
results = store.similarity_search_with_score(query=question,k=settings.top_k)

print(f"Question: {question}\n")
for doc, score in results:
    page = doc.metadata["page"]
    section = doc.metadata["section"]
    print(f"distance={score:.3f} | page {page} | {section}")
    print(f"   {doc.page_content[:150]!r}\n")