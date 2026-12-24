"""Gives the rest of the app the vector database (Chroma, for now)."""

from langchain_chroma import Chroma
from app.config import settings
from app.core.embeddings import get_embeddings

COLLECTION_NAME = "documents"


def get_vectorstore() -> Chroma:
    """Open (or create) the Chroma database stored in the chroma_db folder."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.chroma_dir)
    )