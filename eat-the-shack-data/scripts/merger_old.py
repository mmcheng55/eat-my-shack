"""Logic for merging knowledge graphs."""

from typing import Set, List, Dict
from collections import defaultdict
from models import Concept, Relationship


class GraphMerger:
    """Merge multiple knowledge graphs with deduplication."""

    @staticmethod
    def merge_concepts(existing: Set[Concept], new: Set[Concept]) -> Set[Concept]:
        """
        Merge two sets of concepts, increasing importance for duplicates.

        Args:
            existing: Set of existing concepts
            new: Set of new concepts to merge

        Returns:
            Merged set with updated importance scores
        """
        # Create lookup by normalized name
        concept_map: Dict[str, Concept] = {}

        # Add existing concepts
        for concept in existing:
            key = concept.name.lower()
            concept_map[key] = concept

        # Merge new concepts
        for concept in new:
            key = concept.name.lower()
            if key in concept_map:
                # Concept exists - merge and increase importance
                concept_map[key].merge_with(concept)
            else:
                # New concept
                concept_map[key] = concept

        return set(concept_map.values())

    @staticmethod
    def merge_relationships(
        existing: List[Relationship], new: List[Relationship]
    ) -> List[Relationship]:
        """
        Merge relationships, removing duplicates.

        Args:
            existing: List of existing relationships
            new: List of new relationships

        Returns:
            Merged list without duplicates
        """
        # Use set to deduplicate
        all_rels = set(existing + new)
        return list(all_rels)

    @staticmethod
    def calculate_importance_scores(concepts: Set[Concept]) -> Dict[str, int]:
        """
        Calculate importance based on:
        - Number of source documents
        - Type of concept (topics > terms > examples)
        - Number of relationships

        Returns:
            Dictionary mapping concept name to importance score
        """
        scores = {}

        type_weights = {
            "topic": 3,
            "term": 2,
            "key_point": 2,
            "formula": 2,
            "concept": 1,
            "example": 1,
        }

        for concept in concepts:
            base_score = concept.importance
            type_bonus = type_weights.get(concept.type, 1)
            source_bonus = len(concept.sources)

            scores[concept.name] = base_score + type_bonus + source_bonus

        return scores

    @staticmethod
    def find_duplicates(concepts: Set[Concept]) -> Dict[str, List[str]]:
        """
        Find potential duplicate concepts with similar names.

        Returns:
            Dictionary mapping canonical name to list of similar names
        """
        from difflib import SequenceMatcher

        duplicates = defaultdict(list)
        concept_list = list(concepts)

        for i, c1 in enumerate(concept_list):
            for c2 in concept_list[i + 1 :]:
                similarity = SequenceMatcher(
                    None, c1.name.lower(), c2.name.lower()
                ).ratio()
                if similarity > 0.85:  # 85% similar
                    duplicates[c1.name].append(c2.name)

        return dict(duplicates)
