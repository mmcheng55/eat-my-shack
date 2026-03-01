"""Markdown knowledge extraction logic."""

import re
from typing import List, Set, Tuple, Optional
from collections import defaultdict
from models import Concept, Relationship


class MarkdownExtractor:
    """Extract knowledge from markdown lecture material."""

    def __init__(self, source_url: str = ""):
        self.concepts: Set[Concept] = set()
        self.relationships: List[Relationship] = []
        self.current_topic: Optional[str] = None
        self.topic_stack: List[Tuple[str, int]] = []
        self.source_url = source_url

    def extract(self, markdown_text: str) -> Tuple[Set[Concept], List[Relationship]]:
        """Parse markdown and extract knowledge points."""
        lines = markdown_text.split("\n")

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            if line.startswith("#"):
                self._process_heading(line)
            elif self._is_definition(line):
                self._extract_definition(line, lines, i)
            elif "**" in line or "__" in line:
                self._extract_key_terms(line)
            elif "$" in line:
                self._extract_formula(line)
            elif re.match(r"^\d+\.", line):
                self._extract_list_item(line)
            elif line.startswith(("- ", "* ", "+ ")):
                self._extract_bullet_point(line)
            elif "example" in line.lower():
                self._extract_example(line, lines, i)

        self._build_hierarchical_relationships()

        # Add source URL to all concepts
        for concept in self.concepts:
            if self.source_url and self.source_url not in concept.sources:
                concept.sources.append(self.source_url)

        return self.concepts, self.relationships

    def _process_heading(self, line: str):
        """Extract topic from heading."""
        match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if not match:
            return

        level = len(match.group(1))
        topic_name = re.sub(r"\*\*|\*|__", "", match.group(2).strip())

        # Update topic stack
        while self.topic_stack and self.topic_stack[-1][1] >= level:
            self.topic_stack.pop()

        concept = Concept(
            name=topic_name,
            type="topic",
            context=f"Level {level} heading",
            sources=[self.source_url] if self.source_url else [],
            hierarchy_level=level,
        )
        self.concepts.add(concept)

        # Create relationship with parent topic
        if self.topic_stack:
            parent_topic = self.topic_stack[-1][0]
            self.relationships.append(
                Relationship(
                    source=topic_name, target=parent_topic, type="IS_SUBTOPIC_OF"
                )
            )

        self.topic_stack.append((topic_name, level))
        self.current_topic = topic_name

    def _is_definition(self, line: str) -> bool:
        """Check if line contains a definition."""
        patterns = [
            r"\*\*(.+?)\*\*\s*(?:is|are|refers? to|means?|defined as)",
            r"(.+?)\s*(?:is|are)\s+defined as",
            r"Definition[:\s]+",
            r"\*\*(.+?)\*\*:",
        ]
        return any(re.search(p, line, re.IGNORECASE) for p in patterns)

    def _extract_definition(self, line: str, lines: List[str], idx: int):
        """Extract definition and create concept."""
        # Pattern: **Term** is definition
        match = re.search(
            r"\*\*(.+?)\*\*\s*(?:is|are|refers? to|means?|defined as)\s+(.+)",
            line,
            re.IGNORECASE,
        )
        if match:
            term = match.group(1).strip()
            definition = match.group(2).strip().rstrip(".,;")

            # Check continuation
            j = idx + 1
            while (
                j < len(lines)
                and lines[j].strip()
                and not lines[j].strip().startswith(("#", "-", "*", "```"))
            ):
                definition += " " + lines[j].strip()
                j += 1

            concept = Concept(
                name=term,
                definition=definition,
                type="term",
                context=self.current_topic or "",
                sources=[self.source_url] if self.source_url else [],
            )
            self.concepts.add(concept)

            if self.current_topic and self.current_topic != term:
                self.relationships.append(
                    Relationship(
                        source=term, target=self.current_topic, type="BELONGS_TO"
                    )
                )

        # Pattern: **Term**: definition
        match = re.search(r"\*\*(.+?)\*\*:\s*(.+)", line)
        if match:
            term = match.group(1).strip()
            definition = match.group(2).strip()

            concept = Concept(
                name=term,
                definition=definition,
                type="term",
                context=self.current_topic or "",
                sources=[self.source_url] if self.source_url else [],
            )
            self.concepts.add(concept)

            if self.current_topic and self.current_topic != term:
                self.relationships.append(
                    Relationship(
                        source=term, target=self.current_topic, type="BELONGS_TO"
                    )
                )

    def _extract_key_terms(self, line: str):
        """Extract emphasized terms."""
        terms = re.findall(r"\*\*(.+?)\*\*", line)
        terms += re.findall(r"__(.+?)__", line)

        for term in terms:
            term = term.strip()
            if len(term) > 2 and not term.isdigit():
                concept = Concept(
                    name=term,
                    type="term",
                    context=self.current_topic or "",
                    sources=[self.source_url] if self.source_url else [],
                )
                self.concepts.add(concept)

                if self.current_topic and self.current_topic != term:
                    self.relationships.append(
                        Relationship(
                            source=term, target=self.current_topic, type="BELONGS_TO"
                        )
                    )

    def _extract_formula(self, line: str):
        """Extract mathematical formulas."""
        formulas = re.findall(r"\$(.+?)\$", line)

        for formula in formulas:
            context_match = re.search(r"(\w+(?:\s+\w+)?)\s*[=:]?\s*\$", line)
            formula_name = (
                context_match.group(1) if context_match else f"Formula: {formula[:30]}"
            )

            concept = Concept(
                name=formula_name,
                definition=formula,
                type="formula",
                context=self.current_topic or "",
                sources=[self.source_url] if self.source_url else [],
            )
            self.concepts.add(concept)

            if self.current_topic:
                self.relationships.append(
                    Relationship(
                        source=formula_name,
                        target=self.current_topic,
                        type="FORMULA_FOR",
                    )
                )

    def _extract_list_item(self, line: str):
        """Extract key points from numbered lists."""
        content = re.sub(r"^\d+\.\s*", "", line).strip()
        match = re.match(r"\*\*(.+?)\*\*", content)

        if match:
            term = match.group(1)
            definition = content[len(match.group(0)) :].strip(" :-")

            concept = Concept(
                name=term,
                definition=definition,
                type="key_point",
                context=self.current_topic or "",
                sources=[self.source_url] if self.source_url else [],
            )
            self.concepts.add(concept)

            if self.current_topic:
                self.relationships.append(
                    Relationship(
                        source=term, target=self.current_topic, type="KEY_POINT_OF"
                    )
                )

    def _extract_bullet_point(self, line: str):
        """Extract concepts from bullet points."""
        content = re.sub(r"^[-*+]\s*", "", line).strip()
        match = re.match(r"\*\*(.+?)\*\*", content)

        if match:
            term = match.group(1)
            description = content[len(match.group(0)) :].strip(" :-")

            concept = Concept(
                name=term,
                definition=description,
                type="concept",
                context=self.current_topic or "",
                sources=[self.source_url] if self.source_url else [],
            )
            self.concepts.add(concept)

            if self.current_topic:
                self.relationships.append(
                    Relationship(
                        source=term, target=self.current_topic, type="RELATED_TO"
                    )
                )

    def _extract_example(self, line: str, lines: List[str], idx: int):
        """Extract examples."""
        example_text = line
        j = idx + 1
        while j < len(lines) and j < idx + 3:
            if lines[j].strip() and not lines[j].strip().startswith("#"):
                example_text += " " + lines[j].strip()
            j += 1

        example_name = f"Example: {example_text[:50]}..."
        concept = Concept(
            name=example_name,
            definition=example_text,
            type="example",
            context=self.current_topic or "",
            sources=[self.source_url] if self.source_url else [],
        )
        self.concepts.add(concept)

        if self.current_topic:
            self.relationships.append(
                Relationship(
                    source=example_name, target=self.current_topic, type="EXAMPLE_OF"
                )
            )

    def _build_hierarchical_relationships(self):
        """Build relationships within same topic."""
        topic_concepts = defaultdict(list)
        for concept in self.concepts:
            if concept.context:
                topic_concepts[concept.context].append(concept)

        for topic, concepts_list in topic_concepts.items():
            for i, c1 in enumerate(concepts_list):
                for c2 in concepts_list[i + 1 :]:
                    if c1.type != "topic" and c2.type != "topic":
                        rel = Relationship(
                            source=c1.name,
                            target=c2.name,
                            type="RELATED_TO",
                            description=f"Both under {topic}",
                        )
                        if rel not in self.relationships:
                            self.relationships.append(rel)
