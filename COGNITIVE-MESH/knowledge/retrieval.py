"""Document chunking, ingestion, and multi-hop retrieval pipelines."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from knowledge.rag import HybridRAG, DocumentChunk


class DocumentIngestion:
    """Ingests raw text documents, splits them into manageable chunks, and feeds them to HybridRAG."""

    def __init__(self, rag_engine: HybridRAG, chunk_size: int = 500, overlap: int = 50) -> None:
        self.rag = rag_engine
        self.chunk_size = chunk_size
        self.overlap = overlap

    def ingest_text(self, source: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> int:
        """Split text into overlapping chunks and add to HybridRAG."""
        words = text.split()
        if not words:
            return 0

        chunks_count = 0
        i = 0
        meta = metadata or {}

        while i < len(words):
            end = min(i + self.chunk_size, len(words))
            chunk_content = " ".join(words[i:end])
            chunk_id = f"{source}_chunk_{chunks_count}"
            self.rag.add_document(chunk_id=chunk_id, content=chunk_content, source=source, metadata=meta)
            chunks_count += 1
            if end == len(words):
                break
            i += (self.chunk_size - self.overlap)

        return chunks_count


class MultiHopRetriever:
    """Performs multi-hop retrieval by iteratively querying HybridRAG using intermediate findings."""

    def __init__(self, rag_engine: HybridRAG, max_hops: int = 2) -> None:
        self.rag = rag_engine
        self.max_hops = max_hops

    def retrieve(self, initial_query: str) -> List[DocumentChunk]:
        """Execute multi-hop search, gathering complementary context across hops."""
        collected: Dict[str, DocumentChunk] = {}
        current_query = initial_query

        for hop in range(self.max_hops):
            chunks = self.rag.search(current_query)
            for chunk in chunks:
                if chunk.chunk_id not in collected:
                    collected[chunk.chunk_id] = chunk

            if not chunks:
                break

            # Build next hop query from top chunk content snippet
            top_content = chunks[0].content[:200]
            current_query = f"{initial_query} {top_content}"

        return list(collected.values())
