"""Reads a PDF with Docling (which also cuts it into chunks) and stores the chunks."""

import sys
import json
from pathlib import Path
import uuid
from langchain_core.documents import Document
from langchain_docling import DoclingLoader
from langchain_docling.loader import ExportType
from docling.chunking import HybridChunker
from app.core.vectorstore import get_vectorstore

def clean_metadata(chunk: Document, file_name: str, doc_id: str, owner_id: str) -> dict:
    """Dig the useful labels out of Docling's nested metadata and flatten them."""
    #print(f"chunk --> {chunk}")
    dl_meta = chunk.metadata.get("dl_meta", {})
    
    if isinstance(dl_meta, str):
        dl_meta = json.loads(dl_meta)
        
    # Collect every page number this chunk touches. A set removes repeats.
    pages = []
    for item in dl_meta.get("doc_items" , []):
        for prov in item.get("prov",[]):
            page_number = prov["page_no"]
            if page_number not in pages:
                pages.append(page_number)
    pages.sort()
    
    
    headings = dl_meta.get("headings") or []
    return {
        "source": file_name,
        "page": pages[0] if pages else 0,
        "pages": ", ".join(str(p) for p in pages),
        "section": " > ".join(headings),
        "doc_id": doc_id,
        "owner_id": owner_id,
    }

def load_and_chunk_pdf(pdf_path: Path, doc_id: str, display_name: str, owner_id: str) -> list[Document]:
    """Steps 1 and 2 - LOAD and SPLIT: Docling reads the PDF and returns ready-made chunks."""
    #print(f"pdf_path {pdf_path}")
    loader = DoclingLoader(
        file_path=str(pdf_path),
        export_type=ExportType.DOC_CHUNKS,
        chunker=HybridChunker()
        )
    
    raw_chunks = loader.load()
    #print(f"metadata--{raw_chunks[0].metadata.get("dl_meta", {})}")
    
    chunks = []
    for chunk in raw_chunks:
        if not chunk.page_content.strip():
            continue
        chunk.metadata = clean_metadata(chunk=chunk, file_name=display_name, doc_id=doc_id, owner_id=owner_id)
        chunks.append(chunk)
    return chunks

class EmptyDocumentError(Exception):
    """The PDF contained no readable text."""

def ingest_pdf(pdf_path: Path, owner_id: str, display_name:str | None = None) -> tuple[str,int]:
    """Steps 3 and 4 - EMBED and STORE. Returns how many chunks were stored."""
    display_name = display_name or pdf_path.name
    doc_id = uuid.uuid4().hex
    chunks = load_and_chunk_pdf(pdf_path=pdf_path, doc_id=doc_id, display_name=display_name, owner_id=owner_id)
    print(f"Chunks created: {len(chunks)}")
    if not chunks:
        raise EmptyDocumentError("No text found in this PDF.")

    store = get_vectorstore()
        
    store.add_documents(chunks) # embeds each chunk and saves it
    return (doc_id, len(chunks))
     

if __name__ == "__main__":
    pdf_path = Path(sys.argv[1])
    print(f"Reading {pdf_path} ...")
    
    doc_id, chunk_count = ingest_pdf(pdf_path, "demo")
    print(f"Document ID: {doc_id}")
    print(f"Stored chunks: {chunk_count}")
    
    vectorstore = get_vectorstore()

    result = vectorstore.get()
    print(f"id --> {result['ids'][0]}")
    print(f"content --> {result['documents'][0]}")
    print(f"metadata --> {result['metadatas'][0]}")
    
    total = len(result["ids"])
    print(f"\nStored {chunk_count} chunks. Total chunks in database: {total}")
    
    


"""
Document(
    page_content="Steps for cashless admission ...",

    metadata={
        "dl_meta": {
            "doc_items": [
                {
                    "self_ref": "#texts/66",
                    "label": "list_item",
                    "prov": [
                        {
                            "page_no": 6,
                            "bbox": {...},
                            "charspan": [0, 76]
                        }
                    ]
                },
                {
                    "self_ref": "#texts/67",
                    "label": "list_item",
                    "prov": [
                        {
                            "page_no": 6,
                            "bbox": {...},
                            "charspan": [0, 85]
                        }
                    ]
                }
            ],
            "headings": [
                "Steps for cashless admission"
            ]
        }
    }
)
"""

"""
LangChain maps these fields into Chroma:
LangChain Document -> Chroma field
page_content -> documents
metadata -> metadatas
Generated ID -> ids

{
    "ids": [...],
    "documents": [...],
    "metadatas": [...]
}
"""
