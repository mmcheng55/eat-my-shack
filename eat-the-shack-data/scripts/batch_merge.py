"""
Batch process all markdown files in sample/ directory and merge knowledge graphs using LLM.
Demonstrates cross-document semantic merging and PageRank importance calculation.
"""

import os
import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from extractor import MarkdownExtractor
from graph_manager import GraphManager
from tabulate import tabulate

# Neo4j connection settings
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "neo4j123"


def process_all_markdowns(
    sample_dir: str = "../sample", user_id: str = "batch_test_user"
):
    """Process all markdown files in the sample directory."""

    # Get base directory
    base_dir = os.path.join(os.path.dirname(__file__), "..")
    sample_path = os.path.join(base_dir, "sample")

    # Get all markdown files
    markdown_files = sorted(Path(sample_path).glob("*.md"))

    print(f"Found {len(markdown_files)} markdown files")
    print("=" * 80)

    # Initialize graph manager with LLM merging
    graph = GraphManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, use_llm_merge=True)

    # Process each file
    results = []
    for i, md_file in enumerate(markdown_files, 1):
        print(f"\n[{i}/{len(markdown_files)}] Processing: {md_file.name}")

        # Read markdown content
        with open(md_file, "r", encoding="utf-8") as f:
            markdown_text = f.read()

        # Extract concepts and relationships
        extractor = MarkdownExtractor(source_url=str(md_file))
        concepts, relationships = extractor.extract(markdown_text)

        # Save to Neo4j (will merge semantically)
        graph.save_graph(concepts, relationships, user_id, str(md_file))

        results.append(
            {
                "file": md_file.name,
                "concepts": len(concepts),
                "relationships": len(relationships),
            }
        )

        print(
            f"  ✓ Extracted {len(concepts)} concepts, {len(relationships)} relationships"
        )

    # Recalculate importance (PageRank)
    print("\n🔄 Recalculating importance scores (PageRank)...")
    graph.recalculate_importance(user_id)
    print("✓ PageRank calculation complete!")

    graph.close()

    print("\n" + "=" * 80)
    print("SUMMARY OF PROCESSED FILES:")
    print(tabulate(results, headers="keys", tablefmt="grid"))

    return results


def generate_merge_report(user_id: str = "batch_test_user"):
    """Generate detailed report on merged graph with importance scores."""

    graph = GraphManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

    # Get all concepts with their importance scores
    result = graph.get_user_graph(user_id)
    concepts = result["concepts"]
    relationships = result["relationships"]

    print("\n" + "=" * 80)
    print("MERGED KNOWLEDGE GRAPH ANALYSIS")
    print("=" * 80)

    # Sort by importance
    concepts_sorted = sorted(
        concepts, key=lambda x: x.get("importance", 0), reverse=True
    )

    # Top 20 concepts by importance
    top_concepts = []
    for c in concepts_sorted[:20]:
        sources = c.get("sources", [])
        top_concepts.append(
            {
                "Concept": c["name"][:40],
                "Type": c["type"],
                "Hierarchy": f"h{c.get('hierarchy_level', 0)}",
                "Size": c.get("size", 1),
                "Importance": f"{c.get('importance', 0):.1f}",
                "Docs": len(sources),
                "Sources": ", ".join([s.split("/")[-1][:12] for s in sources[:2]])
                + ("..." if len(sources) > 2 else ""),
            }
        )

    print("\nTOP 20 CONCEPTS BY IMPORTANCE (PageRank):")
    print(tabulate(top_concepts, headers="keys", tablefmt="grid"))

    # Concepts appearing in multiple documents
    multi_doc_concepts = [c for c in concepts if len(c.get("sources", [])) > 1]
    multi_doc_concepts.sort(key=lambda x: len(x.get("sources", [])), reverse=True)

    print(f"\n" + "=" * 80)
    print(
        f"CROSS-DOCUMENT CONCEPTS ({len(multi_doc_concepts)} concepts appear in multiple documents):"
    )
    print("=" * 80)

    multi_doc_table = []
    for c in multi_doc_concepts[:15]:
        sources = c.get("sources", [])
        multi_doc_table.append(
            {
                "Concept": c["name"][:45],
                "Type": c["type"],
                "Documents": len(sources),
                "Importance": f"{c.get('importance', 0):.1f}",
                "Hierarchy": f"h{c.get('hierarchy_level', 0)}",
                "Source Files": ", ".join([s.split("/")[-1][:12] for s in sources[:2]])
                + ("..." if len(sources) > 2 else ""),
            }
        )

    print(tabulate(multi_doc_table, headers="keys", tablefmt="grid"))

    # Hierarchy distribution
    hierarchy_dist = {}
    for c in concepts:
        level = c.get("hierarchy_level", 0)
        hierarchy_dist[level] = hierarchy_dist.get(level, 0) + 1

    print(f"\n" + "=" * 80)
    print("HIERARCHY DISTRIBUTION:")
    print("=" * 80)

    hierarchy_table = [
        {"Level": f"h{level}", "Count": count, "Size": 7 - level}
        for level, count in sorted(hierarchy_dist.items())
    ]
    print(tabulate(hierarchy_table, headers="keys", tablefmt="grid"))

    # Importance statistics
    importances = [c.get("importance", 0) for c in concepts]
    avg_importance = sum(importances) / len(importances) if importances else 0
    max_importance = max(importances) if importances else 0

    print(f"\n" + "=" * 80)
    print("OVERALL STATISTICS:")
    print("=" * 80)

    stats_table = [
        {"Metric": "Total Concepts", "Value": len(concepts)},
        {"Metric": "Total Relationships", "Value": len(relationships)},
        {"Metric": "Multi-Document Concepts", "Value": len(multi_doc_concepts)},
        {"Metric": "Average Importance", "Value": f"{avg_importance:.2f}"},
        {"Metric": "Max Importance", "Value": f"{max_importance:.1f}"},
    ]
    print(tabulate(stats_table, headers="keys", tablefmt="grid"))

    # Export to JSON
    export_data = {
        "user_id": user_id,
        "total_concepts": len(concepts),
        "total_relationships": len(relationships),
        "multi_document_concepts": len(multi_doc_concepts),
        "top_20_concepts": top_concepts,
        "cross_document_concepts": multi_doc_table,
        "hierarchy_distribution": hierarchy_table,
        "statistics": {
            "avg_importance": avg_importance,
            "max_importance": max_importance,
        },
    }

    # Export to outputs directory
    base_dir = os.path.join(os.path.dirname(__file__), "..")
    output_file = os.path.join(base_dir, "outputs", "merged_graph_report.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Full report exported to: {output_file}")

    graph.close()
    return export_data


def demonstrate_semantic_merging(user_id: str = "batch_test_user"):
    """Show examples of LLM semantic merging in action."""

    graph = GraphManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    result = graph.get_user_graph(user_id)
    concepts = result["concepts"]

    print("\n" + "=" * 80)
    print("SEMANTIC MERGING EXAMPLES")
    print("=" * 80)
    print("\nLooking for concepts that appear with different names but same meaning...")

    # Find concepts with same meaning but different names
    # Look for Normal Distribution variations
    normal_variants = [
        c
        for c in concepts
        if "normal" in c["name"].lower() or "正态" in c["name"].lower()
    ]

    if normal_variants:
        print("\n📊 Normal Distribution variations found:")
        for c in normal_variants[:5]:
            print(
                f"  • {c['name']} (appears in {len(c.get('sources', []))} documents, importance: {c.get('importance', 0):.1f})"
            )

    # Look for Chi-square variations
    chi_variants = [
        c
        for c in concepts
        if "chi" in c["name"].lower()
        or "χ²" in c["name"]
        or "卡方" in c["name"].lower()
    ]

    if chi_variants:
        print("\n📊 Chi-square distribution variations found:")
        for c in chi_variants[:5]:
            print(
                f"  • {c['name']} (appears in {len(c.get('sources', []))} documents, importance: {c.get('importance', 0):.1f})"
            )

    # Look for regression variations
    regression_variants = [
        c
        for c in concepts
        if "regression" in c["name"].lower() or "回归" in c["name"].lower()
    ]

    if regression_variants:
        print("\n📊 Regression variations found:")
        for c in regression_variants[:5]:
            print(
                f"  • {c['name']} (appears in {len(c.get('sources', []))} documents, importance: {c.get('importance', 0):.1f})"
            )

    # Look for covariance variations
    cov_variants = [
        c
        for c in concepts
        if "covar" in c["name"].lower() or "协方差" in c["name"].lower()
    ]

    if cov_variants:
        print("\n📊 Covariance variations found:")
        for c in cov_variants[:5]:
            print(
                f"  • {c['name']} (appears in {len(c.get('sources', []))} documents, importance: {c.get('importance', 0):.1f})"
            )

    graph.close()


if __name__ == "__main__":
    import sys

    # Clear existing data for fresh test
    user_id = "batch_merged_corpus"

    print("=" * 80)
    print("BATCH MARKDOWN PROCESSING WITH LLM SEMANTIC MERGING")
    print("=" * 80)
    print(f"\nUser ID: {user_id}")
    print(
        "This will process all markdown files and merge them into a single knowledge graph."
    )
    print("\nPress Enter to continue or Ctrl+C to cancel...")

    try:
        input()
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(0)

    # Process all files
    print("\n[STEP 1] Processing all markdown files...")
    results = process_all_markdowns(user_id=user_id)

    # Generate merge report
    print("\n[STEP 2] Generating merged graph analysis...")
    report = generate_merge_report(user_id=user_id)

    # Show semantic merging examples
    print("\n[STEP 3] Demonstrating semantic merging...")
    demonstrate_semantic_merging(user_id=user_id)

    print("\n" + "=" * 80)
    print("✓ COMPLETE!")
    print("=" * 80)
    print(f"\nThe merged knowledge graph is stored in Neo4j under user_id: {user_id}")
    print(f"Full report saved to: outputs/merged_graph_report.json")
    print("\nYou can view the graph in Neo4j Browser with:")
    print(f'  MATCH (c:Concept {{user_id: "{user_id}"}}) RETURN c LIMIT 100')
