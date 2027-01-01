"""
The RAG flow as a LangGraph.

START → retrieve_node → (any hits?) ─ yes ─► generate_node ─► END
                         │
                         no
                         ▼
                     not_found_node ─► END

"""

from typing import TypedDict, Literal
from langgraph.graph import START, END, StateGraph
from langchain_core.documents import Document
from app.core.schemas import Source, Answer
from app.core import rag
from collections.abc import Iterator



class RagState(TypedDict):
   question: str
   hits: list[tuple[Document,float]]
   answer: str
   sources: list[Source]
   found: bool
   owner_id: str
   

def retrieve_node(state: RagState) -> dict:
    """Search for chunks and put them in the notebook."""
    result = rag.retrieve(state['question'], state['owner_id'])
    return {"hits": result}


def route_after_retrieve(state: RagState) -> Literal["found", "missing"]:
    """Decide the path. Does NOT change the state."""
    if state["hits"]:
        return "found"
    else:
        return "missing"

def generate_node(state: RagState) -> dict:
    """Ask the model, then work out found and sources."""
    docs = [chunk for chunk,_score in state["hits"]]
    text = rag.generate_answer(state["question"], docs)
    found = rag.NOT_FOUND not in text
    return {
        "answer": text,
        "found": found,
        "sources": rag.unique_sources(docs) if found else []
    }


def not_found_node(state: RagState) -> dict:
    """No chunks passed the cut-off, so skip the model."""
    return {
        "answer": rag.NOT_FOUND,
        "found": False,
        "sources": []
    }

def build_graph():
    graph = StateGraph(RagState)
    graph.add_node("retrieve_node", retrieve_node)
    graph.add_node("generate_node", generate_node)
    graph.add_node("not_found_node", not_found_node)
    graph.add_edge(START, "retrieve_node")
    graph.add_conditional_edges("retrieve_node", route_after_retrieve, {"found": "generate_node", "missing": "not_found_node"})
    graph.add_edge("generate_node", END)
    graph.add_edge("not_found_node", END)

    app =  graph.compile()
    return app

# build the graph ONCE when the module loads, not on every question
compiled_graph = build_graph()
#print(compiled_graph.get_graph().draw_mermaid())

def answer_with_graph(question: str, owner_id: str) -> Answer:
    """Run the graph and return the same Answer box that answer_question returns."""
    state = compiled_graph.invoke({"question": question, "owner_id": owner_id})
    
    #print("GRAPH STATE:", state)
    #print("STATE KEYS:", state.keys())
    
    output = Answer(
        text = state["answer"],
        sources = state["sources"],
        found = state["found"],
    )
    #print(f"output==> {output}")
    
    return output


def stream_answer(question: str, owner_id: str) -> Iterator[dict]:
    """Yield token events  {"type": "token", "text": ...} , then one final done event {"type": "done", ...} ."""
    final = {}     # collects what the finishing node returns


    for part in compiled_graph.stream({"question": question, "owner_id": owner_id},
                                      stream_mode=["messages","updates"], version="v2"):
        if part["type"] == "messages":
            message_chunk, metadata = part["data"]
            if (metadata["langgraph_node"] == "generate_node" and message_chunk.content != ""):
                yield {"type": "token", "text": message_chunk.content}
        
        elif part["type"] == "updates":
            for node, update in part["data"].items():
                if node in ("generate_node", "not_found_node"):
                    final.update(update)
                    
    yield {
        "type": "done",
        "answer": final.get("answer", ""),
        "found": final.get("found", False),
        "sources": final.get("sources", []),
    }
    
    
"""
{"type": "token", "text": "No"}
{"type": "token", "text": "."}
{"type": "token", "text": " The"}
{"type": "done", "answer": "No. The entire hospital...", "found": True, "sources": [...]}
"""
