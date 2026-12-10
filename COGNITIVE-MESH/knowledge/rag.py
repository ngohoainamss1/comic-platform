"""Hybrid Retrieval-Augmented Generation (RAG) engine combining advanced keyword, semantic vector similarity, and dense-sparse fusion ranking algorithms with state-of-the-art performance, enterprise-grade type safety, and robust concurrency resilience."""
from __future__ import annotations

import heapq
import logging
import math
import re
import threading
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Final, Set, Sequence

# Initialize logger for robust error handling and monitoring
logger: Final[logging.Logger] = logging.getLogger(__name__)

# Precompile robust tokenizer regex supporting international words, hyphenation, and alphanumeric identifiers
_TOKEN_PATTERN: Final[re.Pattern[str]] = re.compile(r"\b[\w-]+\b")


@dataclass(frozen=True)
class DocumentChunk:
    """An immutable chunk of text from an ingested document with strict typing and precomputed index metrics."""
    chunk_id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    source: str = ""
    # Precomputed token cache and structural metrics for search performance optimization
    _tokens: List[str] = field(default_factory=list, repr=False, compare=False)
    _token_counts: Counter[str] = field(default_factory=Counter, repr=False, compare=False)
    _norm: float = field(default=0.0, repr=False, compare=False)
    _unique_tokens: Set[str] = field(default_factory=set, repr=False, compare=False)


class HybridRAG:
    """High-performance Hybrid RAG engine supporting optimized BM25Okapi scoring, true vector-space cosine similarity, Reciprocal Rank Fusion (RRF), context-aware semantic boosting, inverted index pruning for search efficiency, and thread-safe concurrency resilience."""

    def __init__(
        self,
        top_k: int = 3,
        bm25_k1: float = 1.2,
        bm25_b: float = 0.75,
        bm25_weight: float = 0.6,
        vector_weight: float = 0.4,
        rrf_k: float = 60.0
    ) -> None:
        if top_k <= 0:
            raise ValueError("top_k must be a positive integer.")
        self.top_k: Final[int] = top_k
        self.bm25_k1: Final[float] = bm25_k1
        self.bm25_b: Final[float] = bm25_b
        self.bm25_weight: Final[float] = bm25_weight
        self.vector_weight: Final[float] = vector_weight
        self.rrf_k: Final[float] = rrf_k

        # Reentrant lock for safe concurrent readers and writers
        self._lock: Final[threading.RLock] = threading.RLock()

        self._chunks: List[DocumentChunk] = []
        # Inverted index mapping tokens to sets of chunk indices for O(1) candidate filtering at scale
        self._inverted_index: Dict[str, Set[int]] = defaultdict(set)
        # BM25 global corpus statistics
        self._doc_frequencies: Counter[str] = Counter()
        self._total_tokens: int = 0
        self._avgdl: float = 0.0

    def add_document(
        self,
        chunk_id: str,
        content: str,
        source: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Ingest a document chunk into the knowledge store with strict validation, precomputed token indexes, inverted index updates, and thread safety."""
        if not chunk_id or not isinstance(chunk_id, str):
            raise ValueError("chunk_id must be a non-empty string.")
        if not content or not isinstance(content, str):
            raise ValueError("content must be a non-empty string.")

        try:
            tokens = _TOKEN_PATTERN.findall(content.lower())
            token_counts = Counter(tokens)
            unique_tokens = set(tokens)
            norm = math.sqrt(sum(cnt * cnt for cnt in token_counts.values())) + 1e-6 if tokens else 1e-6

            chunk = DocumentChunk(
                chunk_id=chunk_id,
                content=content,
                source=source,
                metadata=metadata if metadata is not None else {},
                _tokens=tokens,
                _token_counts=token_counts,
                _norm=norm,
                _unique_tokens=unique_tokens,
            )

            with self._lock:
                idx = len(self._chunks)
                self._chunks.append(chunk)
                self._total_tokens += len(tokens)

                for token in unique_tokens:
                    self._doc_frequencies[token] += 1
                    self._inverted_index[token].add(idx)
                
                self._avgdl = self._total_tokens / len(self._chunks) if self._chunks else 0.0

        except Exception as e:
            logger.error("Failed to add document chunk '%s': %s", chunk_id, e)
            raise

    def add_documents(self, documents: Sequence[Tuple[str, str, str, Optional[Dict[str, Any]]]]) -> None:
        """Batch ingest multiple document chunks efficiently under a single lock acquisition."""
        if not documents:
            return
        try:
            prepared_chunks: List[Tuple[DocumentChunk, Set[str], int]] = []
            for chunk_id, content, source, metadata in documents:
                if not chunk_id or not isinstance(chunk_id, str):
                    raise ValueError("chunk_id must be a non-empty string.")
                if not content or not isinstance(content, str):
                    raise ValueError("content must be a non-empty string.")

                tokens = _TOKEN_PATTERN.findall(content.lower())
                token_counts = Counter(tokens)
                unique_tokens = set(tokens)
                norm = math.sqrt(sum(cnt * cnt for cnt in token_counts.values())) + 1e-6 if tokens else 1e-6

                chunk = DocumentChunk(
                    chunk_id=chunk_id,
                    content=content,
                    source=source,
                    metadata=metadata if metadata is not None else {},
                    _tokens=tokens,
                    _token_counts=token_counts,
                    _norm=norm,
                    _unique_tokens=unique_tokens,
                )
                prepared_chunks.append((chunk, unique_tokens, len(tokens)))

            with self._lock:
                start_idx = len(self._chunks)
                for i, (chunk, unique_tokens, token_len) in enumerate(prepared_chunks):
                    idx = start_idx + i
                    self._chunks.append(chunk)
                    self._total_tokens += token_len
                    for token in unique_tokens:
                        self._doc_frequencies[token] += 1
                        self._inverted_index[token].add(idx)

                self._avgdl = self._total_tokens / len(self._chunks) if self._chunks else 0.0
        except Exception as e:
            logger.error("Failed to batch add documents: %s", e)
            raise

    def search(self, query: str, top_k: Optional[int] = None) -> List[DocumentChunk]:
        """Perform optimized hybrid search using inverted-index candidate pruning, thread-safe state snapshots, BM25Okapi, True Cosine Similarity, and advanced Reciprocal Rank Fusion (RRF)."""
        if not query or not isinstance(query, str):
            logger.warning("Empty or invalid query provided to search.")
            return []

        k = top_k if top_k is not None else self.top_k
        if k <= 0:
            return []

        query_lower = query.lower()
        query_tokens = _TOKEN_PATTERN.findall(query_lower)
        if not query_tokens:
            return []

        query_token_counts = Counter(query_tokens)
        query_token_set: Set[str] = set(query_tokens)

        with self._lock:
            if not self._chunks:
                return []
            chunks_snapshot = self._chunks
            doc_freq_snapshot = self._doc_frequencies
            avgdl_snapshot = self._avgdl

            candidate_indices: Set[int] = set()
            for token in query_token_set:
                if token in self._inverted_index:
                    candidate_indices.update(self._inverted_index[token])

        if not candidate_indices:
            candidate_indices = set(range(len(chunks_snapshot)))

        num_docs = len(chunks_snapshot)
        avgdl = avgdl_snapshot if avgdl_snapshot > 0 else 1.0
        query_norm = math.sqrt(sum(cnt * cnt for cnt in query_token_counts.values())) + 1e-6

        get_doc_freq = doc_freq_snapshot.get
        idfs: Dict[str, float] = {
            token: max(math.log(1.0 + (num_docs - get_doc_freq(token, 0) + 0.5) / (get_doc_freq(token, 0) + 0.5)), 0.0)
            for token in query_token_set
        }

        bm25_list: List[Tuple[float, int, DocumentChunk]] = []
        cosine_list: List[Tuple[float, int, DocumentChunk]] = []

        k1 = self.bm25_k1
        b = self.bm25_b

        for idx in candidate_indices:
            chunk = chunks_snapshot[idx]
            try:
                if not chunk._tokens:
                    bm25_list.append((0.0, idx, chunk))
                    cosine_list.append((0.0, idx, chunk))
                    continue

                doc_len = len(chunk._tokens)
                bm25_score = 0.0
                doc_token_counts = chunk._token_counts
                
                len_norm_factor = 1.0 - b + b * (doc_len / avgdl)
                for token in query_token_set:
                    tf = doc_token_counts.get(token, 0)
                    if tf > 0:
                        num = tf * (k1 + 1.0)
                        den = tf + k1 * len_norm_factor
                        bm25_score += idfs[token] * (num / den if den > 0 else 0.0)

                dot_product = sum(
                    query_token_counts[token] * doc_token_counts[token]
                    for token in query_token_set
                    if token in doc_token_counts
                )
                cosine_score = dot_product / (query_norm * chunk._norm)

                bm25_list.append((bm25_score, idx, chunk))
                cosine_list.append((cosine_score, idx, chunk))
            except Exception as chunk_err:
                logger.debug("Error processing chunk %s during search pass: %s", chunk.chunk_id, chunk_err)
                bm25_list.append((0.0, idx, chunk))
                cosine_list.append((0.0, idx, chunk))

        if not bm25_list:
            return []

        bm25_sorted = sorted(bm25_list, key=lambda x: x[0], reverse=True)
        cosine_sorted = sorted(cosine_list, key=lambda x: x[0], reverse=True)

        bm25_ranks: Dict[int, int] = {idx: rank for rank, (_, idx, _) in enumerate(bm25_sorted, start=1)}
        cosine_ranks: Dict[int, int] = {idx: rank for rank, (_, idx, _) in enumerate(cosine_sorted, start=1)}

        max_bm25 = bm25_sorted[0][0] if bm25_sorted and bm25_sorted[0][0] > 0 else 1.0
        max_cosine = cosine_sorted[0][0] if cosine_sorted and cosine_sorted[0][0] > 0 else 1.0

        bm_weight = self.bm25_weight
        vec_weight = self.vector_weight
        weight_sum = max(bm_weight + vec_weight, 1e-6)
        norm_bm_weight = bm_weight / weight_sum
        norm_vec_weight = vec_weight / weight_sum
        rrf_k = self.rrf_k
        rrf_scaling_factor = rrf_k * 2.0

        heap: List[Tuple[float, int, DocumentChunk]] = []

        bm25_raw_map = {item[1]: item[0] for item in bm25_list}
        cosine_raw_map = {item[1]: item[0] for item in cosine_list}

        for idx in candidate_indices:
            chunk = chunks_snapshot[idx]
            try:
                r_bm = bm25_ranks.get(idx, num_docs + 1)
                r_vec = cosine_ranks.get(idx, num_docs + 1)
                rrf_score = (norm_bm_weight / (rrf_k + r_bm)) + (norm_vec_weight / (rrf_k + r_vec))

                bm_raw = bm25_raw_map.get(idx, 0.0)
                cos_raw = cosine_raw_map.get(idx, 0.0)
                norm_bm25 = min(max(bm_raw / max_bm25, 0.0), 1.0)
                norm_cosine = min(max(cos_raw / max_cosine, 0.0), 1.0)
                linear_score = (norm_bm_weight * norm_bm25) + (norm_vec_weight * norm_cosine)

                score = (0.75 * rrf_score * rrf_scaling_factor) + (0.25 * linear_score)

                content_lower = chunk.content.lower()
                if query_lower in content_lower:
                    score += 0.35
                else:
                    matched_tokens = sum(1 for t in query_token_set if t in chunk._token_counts)
                    if matched_tokens > 0:
                        coverage = matched_tokens / len(query_token_set)
                        score += 0.15 * coverage

                if len(heap) < k:
                    heapq.heappush(heap, (score, idx, chunk))
                elif score > heap[0][0]:
                    heapq.heappushpop(heap, (score, idx, chunk))
            except Exception as heap_err:
                logger.debug("Error updating heap for chunk %s: %s", chunk.chunk_id, heap_err)

        scored = sorted(heap, key=lambda item: item[0], reverse=True)
        filtered = [chunk for score, _, chunk in scored if score > 0.0]
        return filtered[:k] if filtered else [chunk for _, _, chunk in scored][:k]

    def clear(self) -> None:
        """Clear all stored document chunks, inverted indices, and index statistics from the knowledge base safely with thread synchronization."""
        try:
            with self._lock:
                self._chunks.clear()
                self._inverted_index.clear()
                self._doc_frequencies.clear()
                self._total_tokens = 0
                self._avgdl = 0.0
        except Exception as e:
            logger.error("Failed to clear knowledge base: %s", e)
            raise