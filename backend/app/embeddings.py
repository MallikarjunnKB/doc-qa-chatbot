"""Gives the rest of the app a way to turn text into numbers."""

from langchain_ollama import OllamaEmbeddings
from app.config import settings

def get_embeddings() -> OllamaEmbeddings:
    """Build the embedding model. Other files call this instead of building their own."""
    return OllamaEmbeddings(
        model=settings.embed_model,
        base_url=settings.ollama_base_url
    )