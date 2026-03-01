"""Data models for knowledge extraction."""

from dataclasses import dataclass, field
from typing import List, Set


@dataclass
class Concept:
    """Represents a knowledge concept or term."""

    name: str
    definition: str = ""
    type: str = "concept"  # topic, term, formula, example, key_point
    context: str = ""
    importance: int = 1
    sources: List[str] = field(default_factory=list)  # Document URLs/references
    hierarchy_level: int = 0  # Heading level (1-6) for topics, 0 for non-topics

    def __hash__(self):
        return hash(self.name.lower())

    def __eq__(self, other):
        return isinstance(other, Concept) and self.name.lower() == other.name.lower()

    def merge_with(self, other: "Concept"):
        """Merge another concept into this one, increasing importance."""
        if other.definition and not self.definition:
            self.definition = other.definition
        elif other.definition and len(other.definition) > len(self.definition):
            self.definition = other.definition

        # Increase importance
        self.importance += 1

        # Merge sources
        for source in other.sources:
            if source not in self.sources:
                self.sources.append(source)

        # Keep more specific type if available
        if self.type == "concept" and other.type != "concept":
            self.type = other.type

        # Keep hierarchy level if other has it and this doesn't
        if other.hierarchy_level > 0 and self.hierarchy_level == 0:
            self.hierarchy_level = other.hierarchy_level
        # Or keep the higher priority (lower number = higher in hierarchy)
        elif other.hierarchy_level > 0 and self.hierarchy_level > 0:
            self.hierarchy_level = min(self.hierarchy_level, other.hierarchy_level)


@dataclass
class Relationship:
    """Represents a relationship between concepts."""

    source: str
    target: str
    type: str  # RELATED_TO, IS_SUBTOPIC_OF, BELONGS_TO, etc.
    description: str = ""

    def __hash__(self):
        return hash((self.source.lower(), self.target.lower(), self.type))

    def __eq__(self, other):
        return (
            isinstance(other, Relationship)
            and self.source.lower() == other.source.lower()
            and self.target.lower() == other.target.lower()
            and self.type == other.type
        )
