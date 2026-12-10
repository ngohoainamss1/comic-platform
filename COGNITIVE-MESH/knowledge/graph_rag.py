"""
GraphRAG & Knowledge Graph Engine (Inspired by Microsoft GraphRAG).
Extracts entities and relationships from text chunks to perform multi-hop graph-based reasoning.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set


@dataclass
class Entity:
    name: str
    entity_type: str
    description: str


@dataclass
class Relationship:
    source: str
    target: str
    relation: str
    strength: float = 1.0


class GraphRAG:
    """Lightweight Knowledge Graph Engine for multi-hop relationship retrieval."""

    def __init__(self) -> None:
        self.entities: Dict[str, Entity] = {}
        self.relationships: List[Relationship] = []

    def add_entity(self, name: str, entity_type: str, description: str) -> None:
        self.entities[name.lower()] = Entity(name=name, entity_type=entity_type, description=description)

    def add_relationship(self, source: str, target: str, relation: str, strength: float = 1.0) -> None:
        self.relationships.append(Relationship(source=source.lower(), target=target.lower(), relation=relation, strength=strength))

    def multi_hop_query(self, entity_name: str, max_hops: int = 2) -> List[str]:
        """Perform multi-hop graph traversal starting from a given entity."""
        start_key = entity_name.lower()
        if start_key not in self.entities:
            return []

        visited: Set[str] = {start_key}
        queue: List[tuple[str, int]] = [(start_key, 0)]
        results: List[str] = [f"Entity: {self.entities[start_key].name} ({self.entities[start_key].description})"]

        while queue:
            curr, hop = queue.pop(0)
            if hop >= max_hops:
                continue

            for rel in self.relationships:
                neighbor = None
                if rel.source == curr:
                    neighbor = rel.target
                    desc = f"--[{rel.relation}]--> {self.entities.get(neighbor, Entity(neighbor, 'unknown', '')).name}"
                elif rel.target == curr:
                    neighbor = rel.source
                    desc = f"<--[{rel.relation}]-- {self.entities.get(neighbor, Entity(neighbor, 'unknown', '')).name}"

                if neighbor and neighbor not in visited:
                    visited.add(neighbor)
                    results.append(desc)
                    queue.append((neighbor, hop + 1))

        return results
