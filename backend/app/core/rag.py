"""The RAG logic: find chunks, build a prompt, ask the model, attach sources."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser

from app.config import settings
from app.core.vectorstore import get_vectorstore
from app.core.schemas import Source, Answer
from app.core.llm import get_llm


NOT_FOUND = "I could not find this in the document."

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "\n".join(
                [
                    "You answer questions about a document.",
                    "Rules:",
                    "1. Use ONLY the context.",
                    "2. Never use outside knowledge.",
                    "3. Give complete answers including day, time, price and numbers the context provides wherever needed.",
                    f'4. If the context has no answer, reply exactly with: "{NOT_FOUND}"',
                ]
            ),
        ),
        ("human", "Context:\n{context}\n\nQuestion: {question}"),
    ]
)

def retrieve(question:str, owner_id: str) -> list[tuple[Document,float]]:
    """Find the closest chunks, and drop any that are too far away."""
    store = get_vectorstore()
    results = store.similarity_search_with_score(query=question,k=settings.top_k, filter={"owner_id": owner_id})
    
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
 
def generate_answer(question: str, docs: list[Document]) -> str:
    """Ask the model to answer from these chunks. Returns the model's text."""
    parser = StrOutputParser()
    rag_chain = PROMPT | get_llm() | parser
    # send all chunks formatted to llm to get proper output (not unique_sources)
    result = rag_chain.invoke({"context":format_context(docs), "question": question})
    return result
    
def answer_question(question: str, owner_id: str) -> Answer:
    """The whole RAG flow for one question."""
    hits = retrieve(question, owner_id)
    if not hits:
        return Answer(
            text = NOT_FOUND, 
            sources = [],
            found = False,
        )

    docs = [doc for doc,_score in hits]
    
    text = generate_answer(question, docs)
    found = NOT_FOUND not in text
    return Answer(
        text = text,
        # for citation ,to the user because they need to know where that information came from we use unique_sources
        sources = unique_sources(docs) if found else [],
        found = found,
    )
