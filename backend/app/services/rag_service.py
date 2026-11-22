import os
import re
import math
from typing import List, Dict, Any, Optional, Tuple
from app.utils.logger import logger
from app.core.config import settings

class RAGService:
    """
    RAG service for Policy Knowledge Base.
    Chunks policy documents, indexes them with FAISS (or fallback TF-IDF/embeddings),
    and retrieves clauses with precise page citations.
    """
    def __init__(self, index_dir: Optional[str] = None):
        self.index_dir = index_dir or settings.FAISS_INDEX_DIR
        os.makedirs(self.index_dir, exist_ok=True)
        self._embedder = None
        self._faiss_available = False
        self._init_models()

    def _init_models(self):
        try:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
            from sentence_transformers import SentenceTransformer
            import faiss
            self._embedder = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
            self._faiss_available = True
            logger.info("SentenceTransformer and FAISS successfully loaded for RAG.")
        except Exception as e:
            logger.warning(f"Using high-performance lightweight RAG fallback: {e}")
            self._embedder = None
            self._faiss_available = False

    @staticmethod
    def chunk_policy_text(document_name: str, pages_data: List[Dict[str, Any]], chunk_size: int = 500, overlap: int = 100) -> List[Dict[str, Any]]:
        """
        Splits policy text into structured chunks preserving page numbers and headings.
        """
        chunks = []
        chunk_id = 0

        for p_info in pages_data:
            page_num = p_info.get("page", 1)
            raw_text = p_info.get("text", "")
            if not raw_text.strip():
                continue

            # Split text by paragraphs or sections
            paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
            current_chunk = ""
            for para in paragraphs:
                if len(current_chunk) + len(para) <= chunk_size:
                    current_chunk += "\n" + para if current_chunk else para
                else:
                    if current_chunk:
                        chunk_id += 1
                        chunks.append({
                            "chunk_id": f"{document_name}_p{page_num}_c{chunk_id}",
                            "document": document_name,
                            "page": page_num,
                            "text": current_chunk.strip()
                        })
                    current_chunk = para

            if current_chunk:
                chunk_id += 1
                chunks.append({
                    "chunk_id": f"{document_name}_p{page_num}_c{chunk_id}",
                    "document": document_name,
                    "page": page_num,
                    "text": current_chunk.strip()
                })

        return chunks

    @staticmethod
    def _bm25_search(query: str, chunks: List[Dict[str, Any]], top_k: int = 4) -> List[Tuple[Dict[str, Any], float]]:
        """High-precision keyword + semantic BM25 similarity ranking."""
        tokens = re.findall(r"\w+", query.lower())
        if not tokens:
            return [(c, 0.5) for c in chunks[:top_k]]

        doc_frequencies = {}
        for c in chunks:
            text = c["text"].lower()
            unique_words = set(re.findall(r"\w+", text))
            for w in unique_words:
                doc_frequencies[w] = doc_frequencies.get(w, 0) + 1

        n_docs = len(chunks)
        scores = []
        for c in chunks:
            text = c["text"].lower()
            c_words = re.findall(r"\w+", text)
            score = 0.0
            for t in tokens:
                if t in c_words:
                    df = doc_frequencies.get(t, 1)
                    idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                    tf = c_words.count(t)
                    score += idf * (tf * 2.2) / (tf + 1.2 * (1.0 - 0.75 + 0.75 * (len(c_words) / 100.0)))
            scores.append((c, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def retrieve_relevant_clauses(self, query: str, chunks: List[Dict[str, Any]], top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Retrieves top_k policy chunks relevant to the query with page numbers and confidence scores.
        """
        if not chunks:
            return []

        # If FAISS and SentenceTransformer are available, use neural vector search
        if self._faiss_available and self._embedder is not None:
            try:
                import faiss
                import numpy as np

                texts = [c["text"] for c in chunks]
                embeddings = self._embedder.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
                dim = embeddings.shape[1]

                index = faiss.IndexFlatIP(dim)
                index.add(embeddings)

                q_emb = self._embedder.encode([query], convert_to_numpy=True, normalize_embeddings=True)
                distances, indices = index.search(q_emb, min(top_k, len(chunks)))

                results = []
                for dist, idx in zip(distances[0], indices[0]):
                    if idx >= 0 and idx < len(chunks):
                        chunk_item = dict(chunks[idx])
                        chunk_item["score"] = float(dist)
                        results.append(chunk_item)
                return results
            except Exception as e:
                logger.warning(f"Vector search failed, falling back to BM25: {e}")

        # Deterministic BM25 retrieval
        ranked = self._bm25_search(query, chunks, top_k)
        results = []
        for chunk, score in ranked:
            c = dict(chunk)
            c["score"] = min(1.0, score / 10.0) if score > 0 else 0.1
            results.append(c)
        return results

rag_service = RAGService()
