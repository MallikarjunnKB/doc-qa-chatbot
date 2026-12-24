"""A tiny LangGraph: no AI, just state, nodes and edges."""

from typing import TypedDict
from langgraph.graph import START, END, StateGraph

class State(TypedDict):
    name: str
    greeting: str
    
def make_greeting(state: State) -> str:
    return {"greeting": f"Hello {state["name"]}"}

def make_loud(state: State) -> dict:
   return {"greeting": state["greeting"].upper()}

graph = StateGraph(State)

graph.add_node("make_greeting", make_greeting)
graph.add_node("make_loud", make_loud)

graph.add_edge(START, "make_greeting")
graph.add_edge("make_greeting", "make_loud")
graph.add_edge("make_loud", END)

app = graph.compile()


if __name__ == "__main__":
   result = app.invoke({"name": "Mallikarjun"})
   print(result)