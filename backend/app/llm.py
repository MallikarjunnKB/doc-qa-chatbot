"""Gives the rest of the app the chat model."""

from langchain_ollama import ChatOllama
from app.config import settings

def get_llm() -> ChatOllama:
    """Build the llm model. Other files call this instead of building their own."""
    return ChatOllama(
        model=settings.chat_model,
        base_url=settings.ollama_base_url,
        temperature=0,
        num_ctx=4096,
    )