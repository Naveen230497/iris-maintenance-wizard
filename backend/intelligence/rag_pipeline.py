import os
import chromadb
from chromadb.utils import embedding_functions
from chromadb.config import Settings
from ..config import settings
import logging
import re

logger = logging.getLogger(__name__)

class RAGPipeline:
    def __init__(self):
        os.makedirs(settings.CHROMA_DB_DIR, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Use Default ONNX Embeddings (all-MiniLM-L6-v2)
        self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        
        # Changed collection name to reflect ONNX embeddings to avoid conflicts
        self.collection = self.client.get_or_create_collection(
            name="iris_knowledge_base_onnx",
            embedding_function=self.embedding_function
        )
        
    def add_documents(self, documents: list[str], metadatas: list[dict], ids: list[str]):
        try:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Successfully ingested {len(documents)} document chunks.")
        except Exception as e:
            logger.error(f"Failed to ingest documents: {e}")
            
    def _keyword_score(self, query: str, text: str) -> float:
        query_terms = set(re.findall(r'\w+', query.lower()))
        text_lower = text.lower()
        if not query_terms:
            return 0.0
        matches = sum(1 for term in query_terms if term in text_lower)
        return matches / len(query_terms)

    def search(self, query: str, n_results: int = 3, filter_metadata: dict = None) -> list[dict]:
        try:
            # Fetch more for re-ranking
            fetch_count = max(10, n_results * 3)
            kwargs = {
                "query_texts": [query],
                "n_results": fetch_count
            }
            if filter_metadata:
                kwargs["where"] = filter_metadata
                
            results = self.collection.query(**kwargs)
            
            candidates = []
            if results and "documents" in results and len(results["documents"]) > 0:
                for i in range(len(results["documents"][0])):
                    doc = results["documents"][0][i]
                    # Vector distance (lower is better)
                    dist = results["distances"][0][i] if "distances" in results else 1.0
                    
                    # BM25-lite keyword scoring (higher is better)
                    kw_score = self._keyword_score(query, doc)
                    
                    # Simple reciprocal rank fusion / score combination
                    combined_score = dist - (kw_score * 0.5) 
                    
                    candidates.append({
                        "id": results["ids"][0][i],
                        "document": doc,
                        "metadata": results["metadatas"][0][i],
                        "distance": dist,
                        "kw_score": kw_score,
                        "combined_score": combined_score
                    })
            
            # Re-rank by combined score (lowest is best)
            candidates.sort(key=lambda x: x["combined_score"])
            
            return candidates[:n_results]
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

rag = RAGPipeline()
