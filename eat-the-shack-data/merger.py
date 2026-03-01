"""Logic for merging knowledge graphs with LLM-based semantic matching."""

import os
import json
from typing import Set, List, Dict, Optional, Tuple
from collections import defaultdict
from models import Concept, Relationship
import requests


class LLMSemanticMatcher:
    """Use LLM to determine semantic similarity between concepts."""

    def __init__(
        self, api_key: Optional[str] = None, model: str = "deepseek-ai/DeepSeek-V3"
    ):
        self.api_key = api_key or os.getenv("FEATHERLESS_API_KEY")
        self.model = model
        self.base_url = "https://api.featherless.ai/v1/chat/completions"
        self.cache = {}

    def are_same_concept(
        self, concept1: Concept, concept2: Concept
    ) -> Tuple[bool, float]:
        if concept1.name.lower() == concept2.name.lower():
            return True, 1.0

        cache_key = f"{concept1.name}|||{concept2.name}"
        if cache_key in self.cache:
            return self.cache[cache_key]

        if not self.api_key:
            return self._string_similarity(concept1, concept2)

        try:
            prompt = self._build_comparison_prompt(concept1, concept2)
            response = self._call_llm(prompt)
            result = self._parse_llm_response(response)
            self.cache[cache_key] = result
            return result
        except Exception as e:
            print(f"⚠️  LLM call failed: {e}, falling back to string matching")
            return self._string_similarity(concept1, concept2)

    def _build_comparison_prompt(self, c1: Concept, c2: Concept) -> str:
        return f"""Compare these two concepts and determine if they represent the same knowledge concept.

Concept 1:
- Name: {c1.name}
- Type: {c1.type}
- Definition: {c1.definition or 'N/A'}
- Context: {c1.context or 'N/A'}

Concept 2:
- Name: {c2.name}
- Type: {c2.type}
- Definition: {c2.definition or 'N/A'}
- Context: {c2.context or 'N/A'}

Consider:
1. Are these the same concept despite different wording?
2. Do they refer to the same knowledge point?
3. Are they synonyms or abbreviations of each other?
4. Do their definitions describe the same thing?

Respond ONLY with a JSON object:
{{"same": true/false, "confidence": 0.0-1.0, "reason": "brief explanation"}}"""

    def _call_llm(self, prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a knowledge graph expert that identifies semantically equivalent concepts. Always respond with valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 200,
        }

        response = requests.post(self.base_url, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _parse_llm_response(self, response: str) -> Tuple[bool, float]:
        try:
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            data = json.loads(response)
            is_same = data.get("same", False)
            confidence = data.get("confidence", 0.5)

            return (is_same and confidence > 0.7, confidence)
        except Exception as e:
            print(f"⚠️  Failed to parse LLM response: {e}")
            return False, 0.0

    def _string_similarity(self, c1: Concept, c2: Concept) -> Tuple[bool, float]:
        from difflib import SequenceMatcher

        name_sim = SequenceMatcher(None, c1.name.lower(), c2.name.lower()).ratio()

        if c1.name.lower() in c2.name.lower() or c2.name.lower() in c1.name.lower():
            return True, 0.8

        if name_sim > 0.85:
            return True, name_sim

        return False, name_sim


class GraphMerger:
    """Merge multiple knowledge graphs with LLM-powered semantic deduplication."""

    def __init__(self, use_llm: bool = True, api_key: Optional[str] = None):
        self.use_llm = use_llm
        self.llm_matcher = LLMSemanticMatcher(api_key) if use_llm else None

    def merge_concepts(self, existing: Set[Concept], new: Set[Concept]) -> Set[Concept]:
        if not self.use_llm or not self.llm_matcher:
            return self._simple_merge(existing, new)

        print("🤖 Using LLM for semantic concept matching...")

        existing_list = list(existing)
        merged_concepts = existing_list.copy()
        merge_count = 0
        new_count = 0

        for new_concept in new:
            matched = False

            for i, existing_concept in enumerate(merged_concepts):
                if (
                    new_concept.type != existing_concept.type
                    and new_concept.type not in ["concept", "term"]
                    and existing_concept.type not in ["concept", "term"]
                ):
                    continue

                is_same, confidence = self.llm_matcher.are_same_concept(
                    existing_concept, new_concept
                )

                if is_same:
                    merged_concepts[i].merge_with(new_concept)
                    merge_count += 1
                    matched = True
                    print(
                        f"   ✓ Merged: '{new_concept.name}' → '{existing_concept.name}' (confidence: {confidence:.2f})"
                    )
                    break

            if not matched:
                merged_concepts.append(new_concept)
                new_count += 1

        print(f"   📊 Merged {merge_count} concepts, added {new_count} new concepts")

        return set(merged_concepts)

    def _simple_merge(self, existing: Set[Concept], new: Set[Concept]) -> Set[Concept]:
        concept_map: Dict[str, Concept] = {}

        for concept in existing:
            key = concept.name.lower()
            concept_map[key] = concept

        for concept in new:
            key = concept.name.lower()
            if key in concept_map:
                concept_map[key].merge_with(concept)
            else:
                concept_map[key] = concept

        return set(concept_map.values())

    def merge_relationships(
        self, existing: List[Relationship], new: List[Relationship]
    ) -> List[Relationship]:
        all_rels = set(existing + new)
        return list(all_rels)

    @staticmethod
    def calculate_importance_scores(concepts: Set[Concept]) -> Dict[str, int]:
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
        from difflib import SequenceMatcher

        duplicates = defaultdict(list)
        concept_list = list(concepts)

        for i, c1 in enumerate(concept_list):
            for c2 in concept_list[i + 1 :]:
                similarity = SequenceMatcher(
                    None, c1.name.lower(), c2.name.lower()
                ).ratio()
                if similarity > 0.85:
                    duplicates[c1.name].append(c2.name)

        return dict(duplicates)
