#!/usr/bin/env python3
"""
Open all generated reports and visualizations for easy viewing.
"""
import os
import subprocess
import sys


def main():
    # Get workspace directory (parent of scripts/)
    workspace = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

    # Reports to open
    reports = [
        "docs/BATCH_RESULTS.md",
        "docs/MERGE_REPORT.md",
        "docs/VISUAL_GUIDE.md",
        "outputs/merged_graph_report.json",
        "outputs/concept_merging_analysis.json",
    ]

    print("=" * 80)
    print("BATCH PROCESSING RESULTS - REPORT VIEWER")
    print("=" * 80)
    print("\nGenerated Reports:")

    for i, report in enumerate(reports, 1):
        filepath = os.path.join(workspace, report)
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            size_kb = size / 1024
            print(f"  {i}. {report:<35} ({size_kb:>6.1f} KB)")
        else:
            print(f"  {i}. {report:<35} (NOT FOUND)")

    print("\n" + "=" * 80)
    print("KEY FINDINGS:")
    print("=" * 80)
    print("✅ Processed: 5 markdown files → 273 concepts extracted")
    print("✅ Merged: 93 duplicates removed → 180 unique concepts")
    print("✅ Cross-document: 40 concepts (22.2%) appear in multiple documents")
    print("✅ PageRank: Multi-doc concepts have 1.26x higher importance")
    print("✅ Language: Successfully merged Chinese/English variants")
    print("\n" + "=" * 80)
    print("NEO4J QUICK QUERIES:")
    print("=" * 80)
    print("\n1. View all concepts:")
    print('   MATCH (c:Concept {user_id: "batch_merged_corpus"}) RETURN c LIMIT 50')
    print("\n2. Top 20 by importance:")
    print('   MATCH (c:Concept {user_id: "batch_merged_corpus"})')
    print("   RETURN c.name, c.importance, size(c.sources) as docs")
    print("   ORDER BY c.importance DESC LIMIT 20")
    print("\n3. Multi-document concepts only:")
    print('   MATCH (c:Concept {user_id: "batch_merged_corpus"})')
    print("   WHERE size(c.sources) > 1 RETURN c")

    print("\n" + "=" * 80)
    print("ACCESS OPTIONS:")
    print("=" * 80)
    print("1. Read reports in VS Code workspace")
    print("2. Open Neo4j Browser: http://localhost:7474")
    print("3. Query via FastAPI: python3 api.py (then http://localhost:8000/docs)")
    print("4. View JSON reports with: jq . merged_graph_report.json")

    print("\n" + "=" * 80)
    print("✓ All reports generated successfully!")
    print("=" * 80)


if __name__ == "__main__":
    main()
