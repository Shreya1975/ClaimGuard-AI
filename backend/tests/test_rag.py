import pytest
from app.services.rag_service import RAGService, rag_service

def test_policy_chunking_preserves_metadata():
    pages = [
        {"page": 1, "text": "Clause 1: Comprehensive motor coverage terms.\n\nClause 2: Theft and third-party liabilities."},
        {"page": 2, "text": "General Exclusions: Driver must hold effective license. Flood exclusion applies."}
    ]
    chunks = RAGService.chunk_policy_text("policy.pdf", pages, chunk_size=200)
    assert len(chunks) >= 2
    assert chunks[0]["page"] == 1
    assert chunks[0]["document"] == "policy.pdf"
    assert chunks[-1]["page"] == 2

def test_rag_bm25_retrieval_and_ranking():
    chunks = [
        {"chunk_id": "c1", "document": "policy.pdf", "page": 1, "text": "The Company indemnifies against accidental damage."},
        {"chunk_id": "c2", "document": "policy.pdf", "page": 2, "text": "Exclusion: Loss caused by flood, inundation or natural water rise without optional rider."},
        {"chunk_id": "c3", "document": "policy.pdf", "page": 3, "text": "Depreciation schedule on metal and glass parts."}
    ]
    query = "flood water inundation damage exclusion"
    results = rag_service.retrieve_relevant_clauses(query, chunks, top_k=2)
    assert len(results) > 0
    # Top result should be chunk c2 containing flood exclusion
    assert results[0]["chunk_id"] == "c2"
    assert results[0]["page"] == 2
    assert "flood" in results[0]["text"].lower()
