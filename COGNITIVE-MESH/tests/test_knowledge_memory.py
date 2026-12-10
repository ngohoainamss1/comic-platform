"""Unit tests for Phase 3 knowledge retrieval, semantic memory, and skill memory."""
from __future__ import annotations

import pytest
import asyncio
from knowledge.rag import HybridRAG
from knowledge.retrieval import DocumentIngestion, MultiHopRetriever
from memory.semantic_memory import SemanticMemory
from memory.skill_memory import SkillMemory, Skill


def test_hybrid_rag_search() -> None:
    rag = HybridRAG(top_k=2)
    rag.add_document("doc1", "Cognitive mesh uses advanced multi-agent orchestration.", source="manual")
    rag.add_document("doc2", "Quantum computing leverages qubits and superposition.", source="manual")

    results = rag.search("multi-agent orchestration")
    assert len(results) > 0
    assert results[0].chunk_id == "doc1"


def test_document_ingestion_and_retrieval() -> None:
    rag = HybridRAG()
    ingestion = DocumentIngestion(rag, chunk_size=5, overlap=1)
    text = "Alpha beta gamma delta epsilon zeta eta theta iota kappa"
    count = ingestion.ingest_text("test_source", text)
    assert count > 0

    retriever = MultiHopRetriever(rag, max_hops=2)
    chunks = retriever.retrieve("alpha delta")
    assert len(chunks) > 0


@pytest.mark.asyncio
async def test_semantic_memory_store_and_search() -> None:
    mem = SemanticMemory(db_path="data/test_semantic.db")
    await mem.initialize()
    await mem.store("rec1", "The capital of France is Paris.", metadata={"topic": "geography"})

    results = await mem.search("Paris France")
    assert len(results) > 0
    assert results[0]["record_id"] == "rec1"
    await mem.close()


@pytest.mark.asyncio
async def test_skill_memory_store_and_get() -> None:
    sm = SkillMemory(db_path="data/test_skill.db")
    await sm.initialize()
    skill = Skill(
        skill_id="debug_python",
        name="Python Debugging",
        description="Systematically debug Python stack traces.",
        steps=["Read traceback", "Inspect variables", "Patch code"],
    )
    await sm.save_skill(skill)

    retrieved = await sm.get_skill("debug_python")
    assert retrieved is not None
    assert retrieved.name == "Python Debugging"
    assert len(retrieved.steps) == 3

    skills = await sm.list_skills()
    assert len(skills) >= 1
    await sm.close()
