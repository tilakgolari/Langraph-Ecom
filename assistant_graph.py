from typing import TypedDict, List

from langchain_community.chat_models import ChatOllama
from langgraph.graph import StateGraph, START, END


llm = ChatOllama(model="llama3")

class FashionState(TypedDict):
    chat_history: List[str]  # keeps conversation turns
    query: str  # latest query
    category: str  # product category
    response: str



def fashion_assistant_node(state:FashionState)-> FashionState:

    prompt = f"""
    You are a helpful fashion assistant for men.
    User is browsing: {state['category']}.
    Conversation so far:
    {state['chat_history']}

    User query: "{state['query']}"

    Give a short natural-language recommendation like a stylist in one line.
    Example: "Try pairing the ripped jeans with a white oversized tee and sneakers for a casual street look."
    Only give fashion advice, do not list products directly.
    End your statement with "would you like to see matching products".
    """
    result = llm.invoke(prompt).content


    state["chat_history"].append(f"User:{state['query']}")
    state["chat_history"].append(f"Assistant:{result}")
    state["response"]=result
    return state



    # Graph

workflow = StateGraph(FashionState)
workflow.add_node("assistant", fashion_assistant_node)

workflow.add_edge(START, "assistant")
workflow.add_edge("assistant", END)

app_graph = workflow.compile()
