"""A toy graph that chooses a path, shaped like the real RAG flow."""

"""
START → search → anything found? ─ yes ─► generate ─► END
                       │
                       no
                       ▼
                   not_found ─► END
"""

from typing import TypedDict, Literal
from langgraph.graph import START, END, StateGraph

FACTS = {
    "visiting": "Visiting hours are 4 to 6 pm.",
    "parking": "Parking is free for 2 hours.",
}

class State(TypedDict):
    question: str
    hits: list[str]
    answer: str
    
def search(state: State) -> dict:
    items = []
    for keyword,fact in FACTS.items():
        if keyword in state["question"].lower():
            items.append(fact)
    return {"hits": items}

#conditional edge ; router
def route(state: State) -> Literal["found", "missing"]:
    if state["hits"]:
        return "found"
    else:
        return "missing"


def generate(state: State) -> dict:
    result = " ".join(state["hits"])
    return {"answer": result}


def not_found(state: State) -> dict:
    return {"answer": "I could not find this."}

graph = StateGraph(State)
graph.add_node("search", search)
graph.add_node("generate", generate)
graph.add_node("not_found", not_found)


graph.add_edge(START, "search")
graph.add_conditional_edges("search", route, {"found":"generate", "missing": "not_found"})
graph.add_edge("generate", END)
graph.add_edge("not_found", END)


app = graph.compile()

if __name__ == "__main__":
    for question in [
        "What are the visiting hours?",
        "How to bake a cake?",
        "Tell me about visiting and parking",
    ]:
        result = app.invoke({"question": question})
        print(question, "->", result["answer"])
        
    print(app.get_graph().draw_mermaid())