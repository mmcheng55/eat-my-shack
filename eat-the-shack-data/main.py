import re

"""Main entry point for knowledge extraction and graph management."""
import json
from typing import Set, List
from models import Concept, Relationship
from extractor import MarkdownExtractor
from graph_manager import GraphManager
from merger import GraphMerger
import os


def extract_from_file(markdown_file: str, source_url: str = "") -> tuple:
    """Extract knowledge from a markdown file."""
    with open(markdown_file, "r", encoding="utf-8") as f:
        content = f.read()

    extractor = MarkdownExtractor(source_url=source_url)
    concepts, relationships = extractor.extract(content)
    return concepts, relationships


def save_to_json(
    concepts: Set[Concept], relationships: List[Relationship], output_file: str
):
    """Save extracted knowledge to JSON."""
    from dataclasses import asdict

    data = {
        "concepts": [asdict(c) for c in concepts],
        "relationships": [asdict(r) for r in relationships],
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def merge_and_save(
    markdown_file: str,
    lecture_name: str,
    neo4j_uri: str,
    neo4j_user: str,
    neo4j_password: str,
    source_url: str = "",
    use_llm_merge: bool = True,
    featherless_api_key: str = None,
):
    """
    Extract knowledge from markdown and merge with existing Neo4j graph.

    Args:
        markdown_file: Path to markdown file
        lecture_name: Name/identifier for the lecture
        neo4j_uri: Neo4j database URI
        neo4j_user: Database username
        neo4j_password: Database password
        source_url: URL/reference for the source document
        use_llm_merge: Whether to use LLM for semantic concept matching
        featherless_api_key: API key for Featherless.ai (optional, can use env var)
    """
    print(f"📖 Reading {markdown_file}...")
    concepts, relationships = extract_from_file(markdown_file, source_url)

    print(f"✓ Extracted {len(concepts)} concepts, {len(relationships)} relationships")

    # Save to JSON backup
    json_file = f"{lecture_name}_knowledge.json"
    save_to_json(concepts, relationships, json_file)
    print(f"✓ Saved to {json_file}")

    # Save/merge with Neo4j
    print(f"🔄 Merging with Neo4j database...")
    graph = GraphManager(
        neo4j_uri,
        neo4j_user,
        neo4j_password,
        use_llm_merge=use_llm_merge,
        featherless_api_key=featherless_api_key,
    )

    try:
        graph.save_graph(concepts, relationships, lecture_name, source_url)
        print("✓ Successfully merged with Neo4j!")

        # Show stats
        stats = graph.get_lecture_stats()
        if stats:
            print(f"\n📊 Database Stats:")
            print(f"   Lectures: {stats.get('lecture_count', 0)}")
            print(f"   Concepts: {stats.get('concept_count', 0)}")
            print(f"   Relationships: {stats.get('relationship_count', 0)}")
            print(f"   Avg Importance: {stats.get('avg_importance', 0):.2f}")

        # Show top concepts
        print(f"\n🌟 Top Concepts by Importance:")
        top_concepts = graph.get_concept_importance_stats()
        for i, concept in enumerate(top_concepts[:10], 1):
            print(
                f"   {i}. {concept['name']} "
                f"(importance: {concept['importance']}, "
                f"sources: {concept['source_count']})"
            )

    finally:
        graph.close()


# Example usage
def example():
    """Example: Extract and merge knowledge."""
    # Configuration
    NEO4J_URI = "bolt://localhost:7687"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "neo4j123"
    FEATHERLESS_AI_KEY = os.getenv("FEATHERLESS_API_KEY")

    # # Example 1: Process first document
    # merge_and_save(
    #     markdown_file="2070d95f-d603-421d-bf5d-692de0cbcf58.md",
    #     lecture_name="Lecture_01",
    #     neo4j_uri=NEO4J_URI,
    #     neo4j_user=NEO4J_USER,
    #     neo4j_password=NEO4J_PASSWORD,
    #     source_url="https://example.com/lecture1",
    #     featherless_api_key=FEATHERLESS_AI_KEY,
    # )

    # Example 2: Process second document (will merge with first)
    # merge_and_save(
    #     markdown_file="lecture2.md",
    #     lecture_name="Lecture_02",
    #     neo4j_uri=NEO4J_URI,
    #     neo4j_user=NEO4J_USER,
    #     neo4j_password=NEO4J_PASSWORD,
    #     source_url="https://example.com/lecture2"
    # )


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()  # Load environment variables from .env file if present

    example()
