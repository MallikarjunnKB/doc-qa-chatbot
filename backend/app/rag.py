"""The RAG logic: find chunks, build a prompt, ask the model, attach sources."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from app.config import settings
from app.vectorstore import get_vectorstore
from app.schemas import Source

NOT_FOUND = "I could not find this in the document."

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", f"""Rules: 
                      1. You answer questions about a document.
                      2. use ONLY the context.
                      3. Never use outside knowledge
                      4. Keep answers short
                      5. if the context has no answer reply exactly with: {NOT_FOUND}"""),
        ("human","""Context: {context}
          Question: {question}"""),
    ]
)

def retrieve(question:str) -> list[tuple[Document,float]]:
    """Find the closest chunks, and drop any that are too far away."""
    store = get_vectorstore()
    results = store.similarity_search_with_score(query=question,k=settings.top_k)
    
    output = []
    for doc, score in results:
        if(score <= settings.max_distance):
            output.append((doc,score))
    
    return output
        
    
def format_context(docs: list[Document]) -> str:
    """Join the chunks into one block of text, each labelled with its page."""
    parts = []
    for doc in docs:
        meta = doc.metadata
        block = f"[Page {meta['page']}, {meta['section']}]\n{doc.page_content}"
        parts.append(block)
    return "\n\n---\n\n".join(parts)
    
def unique_sources(docs: list[Document]) -> list[Source]:
    """One Source per (file, page), no repeats, sorted by file then page."""
    seen = {}
    for doc in docs:
        meta = doc.metadata
        key = (meta["source"], meta["page"])      # the file name and the page
        if key not in seen:
            seen[key] = Source(file=meta["source"], page=meta["page"], section=meta["section"])
    return sorted(seen.values(), key=lambda s: (s.file, s.page))
                 #Gets only the values from the dictionary, not the keys.
                 #Sorts the Source objects: First by filename. Then by page number.
    
    
    