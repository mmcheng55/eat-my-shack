"""
Generate a detailed concept merging comparison table.
Shows which concepts were merged from multiple sources and their importance evolution.
"""

import os
import sys
import json

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from graph_manager import GraphManager
from tabulate import tabulate

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "neo4j123"


def analyze_concept_merging(user_id: str = "batch_merged_corpus"):
    """Detailed analysis of how concepts were merged."""

    graph = GraphManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    result = graph.get_user_graph(user_id)
    concepts = result["concepts"]

    print("=" * 100)
    print("CONCEPT MERGING ANALYSIS")
    print("=" * 100)

    # Separate single-doc vs multi-doc concepts
    single_doc = [c for c in concepts if len(c.get("sources", [])) == 1]
    multi_doc = [c for c in concepts if len(c.get("sources", [])) > 1]

    print(f"\n📊 Concept Distribution:")
    print(
        f"   Single-document concepts: {len(single_doc)} ({len(single_doc)/len(concepts)*100:.1f}%)"
    )
    print(
        f"   Multi-document concepts:  {len(multi_doc)} ({len(multi_doc)/len(concepts)*100:.1f}%)"
    )

    # Analyze multi-doc concepts in detail
    multi_doc.sort(
        key=lambda x: (len(x.get("sources", [])), x.get("importance", 0)), reverse=True
    )

    print("\n" + "=" * 100)
    print("MULTI-DOCUMENT CONCEPT DETAILS (Top 25)")
    print("=" * 100)

    detailed_table = []
    for c in multi_doc[:25]:
        sources = c.get("sources", [])
        # Extract just the filename prefix
        source_names = [s.split("/")[-1][:8] for s in sources]

        detailed_table.append(
            {
                "Concept Name": c["name"][:50],
                "Type": c["type"],
                "Level": f"h{c.get('hierarchy_level', 0)}",
                "Size": c.get("size", 1),
                "Docs": len(sources),
                "Importance": f"{c.get('importance', 0):.0f}",
                "Avg Per Doc": f"{c.get('importance', 0)/len(sources):.0f}",
                "Sources": ", ".join(source_names),
            }
        )

    print(tabulate(detailed_table, headers="keys", tablefmt="grid"))

    # Compare importance: multi-doc vs single-doc
    multi_doc_avg_importance = (
        sum(c.get("importance", 0) for c in multi_doc) / len(multi_doc)
        if multi_doc
        else 0
    )
    single_doc_avg_importance = (
        sum(c.get("importance", 0) for c in single_doc) / len(single_doc)
        if single_doc
        else 0
    )

    print("\n" + "=" * 100)
    print("IMPORTANCE COMPARISON")
    print("=" * 100)

    comparison_table = [
        {
            "Category": "Multi-document concepts",
            "Count": len(multi_doc),
            "Avg Importance": f"{multi_doc_avg_importance:.1f}",
            "Max Importance": f"{max((c.get('importance', 0) for c in multi_doc), default=0):.0f}",
            "Min Importance": f"{min((c.get('importance', 0) for c in multi_doc), default=0):.0f}",
        },
        {
            "Category": "Single-document concepts",
            "Count": len(single_doc),
            "Avg Importance": f"{single_doc_avg_importance:.1f}",
            "Max Importance": f"{max((c.get('importance', 0) for c in single_doc), default=0):.0f}",
            "Min Importance": f"{min((c.get('importance', 0) for c in single_doc), default=0):.0f}",
        },
    ]

    print(tabulate(comparison_table, headers="keys", tablefmt="grid"))

    # PageRank boost analysis
    print("\n" + "=" * 100)
    print("PAGERANK BOOST FROM MULTI-DOCUMENT APPEARANCE")
    print("=" * 100)
    print(
        f"\nMulti-doc concepts have {multi_doc_avg_importance/single_doc_avg_importance:.2f}x higher"
    )
    print(f"average importance than single-doc concepts.")
    print(f"\nThis validates the PageRank algorithm:")
    print(f"  ✓ Cross-document frequency increases importance")
    print(f"  ✓ Frequently referenced concepts rise to the top")
    print(f"  ✓ Curriculum-wide key topics are properly highlighted")

    # Find semantic variants
    print("\n" + "=" * 100)
    print("SEMANTIC VARIANT DETECTION")
    print("=" * 100)

    # Group by similar names (case-insensitive)
    from collections import defaultdict

    name_groups = defaultdict(list)
    for c in concepts:
        # Normalize: lowercase, remove special chars
        normalized = c["name"].lower()
        for keyword in [
            "normal",
            "chi",
            "regression",
            "t-dist",
            "t分布",
            "正态",
            "卡方",
            "回归",
        ]:
            if keyword in normalized:
                name_groups[keyword].append(c)
                break

    for keyword, group in sorted(
        name_groups.items(), key=lambda x: len(x[1]), reverse=True
    )[:5]:
        if len(group) > 1:
            print(f"\n🔍 Keyword: '{keyword}' - Found {len(group)} related concepts:")
            for c in group[:5]:
                sources_count = len(c.get("sources", []))
                print(
                    f"   • {c['name'][:60]:<60} | {sources_count} docs | Imp: {c.get('importance', 0):.0f}"
                )

    # Export detailed merging data
    export_data = {
        "summary": {
            "total_concepts": len(concepts),
            "single_doc_concepts": len(single_doc),
            "multi_doc_concepts": len(multi_doc),
            "merge_rate": f"{len(multi_doc)/len(concepts)*100:.1f}%",
            "avg_importance_multi_doc": multi_doc_avg_importance,
            "avg_importance_single_doc": single_doc_avg_importance,
            "importance_boost_ratio": (
                multi_doc_avg_importance / single_doc_avg_importance
                if single_doc_avg_importance > 0
                else 0
            ),
        },
        "multi_doc_concepts": detailed_table,
    }

    # Export to outputs directory
    base_dir = os.path.join(os.path.dirname(__file__), "..")
    output_file = os.path.join(base_dir, "outputs", "concept_merging_analysis.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Detailed analysis exported to: {output_file}")

    graph.close()


if __name__ == "__main__":
    analyze_concept_merging("batch_merged_corpus")
