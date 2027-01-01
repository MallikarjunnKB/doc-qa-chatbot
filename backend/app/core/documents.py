"""Listing and deleting stored documents."""

from app.core.vectorstore import get_vectorstore

def list_documents(owner_id: str) -> list[dict]:
    """One entry per document of mentioned user: {"doc_id", "name", "chunks"}, sorted by name."""
    metadatas = get_vectorstore().get(where={"owner_id": owner_id}, include=["metadatas"])["metadatas"]
    documents = {}
    for meta in metadatas:
        if not meta:
            continue
        
        doc_id = meta.get("doc_id")
        if not doc_id:
            continue # old chunks from before doc_id existed
        
        if doc_id not in documents: # Create an entry only when we encounter this PDF for the first time.
            documents[doc_id] = {
                "doc_id": doc_id,
                "name": meta.get("source", "Unknown"),
                "chunks": 0
            }
            
        documents[doc_id]["chunks"] += 1 # Increment for every chunk belonging to this PDF.
    return sorted(documents.values(),key= lambda s: s['name'].lower() )
               
def delete_document(doc_id: str, owner_id: str) -> int:
    """Delete every chunk of one document of mentioned user. Returns how many chunks were removed."""
    store = get_vectorstore()
    ids = store.get(where={"$and": [{"doc_id": doc_id}, {"owner_id": owner_id}]})["ids"] # the ids of chunks whose label doc_id and user_id matches
    if ids:
        store.delete(ids=ids)
    return len(ids) 
