"""Ask a question from the terminal: python ask.py <your question>"""
import sys
from app.core.rag import answer_question, retrieve
from app.core.graph import answer_with_graph

# Everything typed after the file name becomes the question.
question = " ".join(sys.argv[1:]) or "What services does the hospital offer?"

print(f"Question: {question}\n")

hits = retrieve(question, "demo")
for doc,score in hits:
    print(f"distance={score:.3f} | page {doc.metadata['page']}")

#answer = answer_question(question, "demo")
answer = answer_with_graph(question, "demo")
print(f"\nAnswer--> {answer.text}\n\n")

for source in answer.sources:
    print(f"Source: {source.file}, page {source.page} ({source.section})")
    