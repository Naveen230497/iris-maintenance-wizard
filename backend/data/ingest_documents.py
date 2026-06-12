import os
import sys
import glob

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from backend.intelligence.rag_pipeline import rag
from backend.config import settings

def chunk_text(text: str, chunk_size: int = 100, overlap: int = 20) -> list[str]:
    # Basic word-based chunking for documents
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def ingest_all():
    docs_dir = settings.DOCUMENTS_DIR
    md_files = glob.glob(os.path.join(docs_dir, "**/*.md"), recursive=True)
    
    all_chunks = []
    all_metadatas = []
    all_ids = []
    
    chunk_id_counter = 1
    
    for file_path in md_files:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        filename = os.path.basename(file_path)
        # Parent dir acts as doc_type
        doc_type = os.path.basename(os.path.dirname(file_path)) 
        
        chunks = chunk_text(content, chunk_size=100, overlap=20)
        
        for idx, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_metadatas.append({
                "source": filename,
                "type": doc_type,
                "chunk_index": idx
            })
            all_ids.append(f"chunk_{filename}_{idx}")
            chunk_id_counter += 1
            
    if all_chunks:
        rag.add_documents(all_chunks, all_metadatas, all_ids)
        print(f"Ingested {len(all_chunks)} chunks from {len(md_files)} files into ChromaDB.")
    else:
        print("No documents found to ingest.")

if __name__ == "__main__":
    ingest_all()
