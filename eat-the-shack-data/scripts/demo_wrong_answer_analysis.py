"""
Demo script for wrong answer analysis feature.
Shows how to record wrong answers and find connected problematic concepts.
"""

import requests
import json
from uuid import UUID

# API Configuration
API_BASE_URL = "http://localhost:8000"
USER_ID = "a28f3c5e-1234-5678-9abc-def012345678"  # Example user ID


def record_wrong_answer(concept_name: str):
    """Record a wrong answer."""
    response = requests.post(
        f"{API_BASE_URL}/wrong-answer/record",
        params={"user_id": USER_ID, "concept_name": concept_name},
    )
    return response.json()


def analyze_wrong_answer(concept_name: str, max_depth: int = 3):
    """Analyze wrong answer and find connected problematic concepts."""
    response = requests.post(
        f"{API_BASE_URL}/wrong-answer/analyze",
        json={"user_id": USER_ID, "concept_name": concept_name, "max_depth": max_depth},
    )
    return response.json()


def demo_scenario():
    """Demonstrate the wrong answer analysis feature."""
    print("=" * 80)
    print("WRONG ANSWER ANALYSIS DEMO")
    print("=" * 80)

    # Scenario: Student gets several questions wrong over time
    print("\n📝 Simulating student getting questions wrong...\n")

    # First wrong answer
    print("1. Student gets 'Normal Distribution' wrong")
    result1 = record_wrong_answer("Normal Distribution")
    print(f"   ✓ Recorded: {result1}")

    # Second wrong answer
    print("\n2. Student gets 'Chi-square Distribution' wrong")
    result2 = record_wrong_answer("Chi-square Distribution")
    print(f"   ✓ Recorded: {result2}")

    # Third wrong answer
    print("\n3. Student gets 'Standard Normal Distribution' wrong")
    result3 = record_wrong_answer("Standard Normal Distribution")
    print(f"   ✓ Recorded: {result3}")

    # Now analyze the latest wrong answer
    print("\n" + "=" * 80)
    print("🔍 ANALYZING WRONG ANSWER CLUSTER")
    print("=" * 80)

    print("\n4. Analyzing 't-Distribution' wrong answer...")
    analysis = analyze_wrong_answer("t-Distribution", max_depth=3)

    print(f"\n📊 Recent Wrong Node: {analysis['recent_node']}")

    print(
        f"\n🔗 Connected to {len(analysis['connected_wrong_nodes'])} previously wrong concepts:"
    )
    for node in analysis["connected_wrong_nodes"]:
        print(f"   • {node}")

    print(f"\n🛤️  Connection Paths Found:")
    for i, path in enumerate(analysis["connection_paths"][:3], 1):
        print(f"\n   Path {i} (length: {path['path_length']}):")
        print(f"   {' → '.join(path['path_nodes'])}")

    print(
        f"\n📚 Suggested Review Path ({len(analysis['suggested_review_path'])} concepts):"
    )
    for i, concept in enumerate(analysis["suggested_review_path"][:5], 1):
        print(f"   {i}. {concept['name']}")
        print(f"      - Type: {concept['type']}")
        print(f"      - Wrong count: {concept['wrong_count']}")
        print(f"      - Importance: {concept['importance']}")

    print(f"\n📈 Cluster Statistics:")
    stats = analysis["cluster_stats"]
    print(f"   • Total nodes in cluster: {stats['total_nodes']}")
    print(f"   • Nodes with wrong answers: {stats['nodes_with_wrong_answers']}")
    print(f"   • Total wrong count: {stats['total_wrong_count']}")
    print(f"   • Average importance: {stats['avg_importance']}")
    print(f"   • Max path length: {stats['max_path_length']}")

    print("\n" + "=" * 80)
    print("✅ Demo Complete!")
    print("=" * 80)

    # Save full analysis to file
    with open("outputs/wrong_answer_analysis.json", "w") as f:
        json.dump(analysis, f, indent=2)
    print("\n💾 Full analysis saved to: outputs/wrong_answer_analysis.json")


if __name__ == "__main__":
    import sys

    # Check if API is running
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code != 200:
            print("❌ API is not responding. Please start the API server first:")
            print("   python api.py")
            sys.exit(1)
    except requests.ConnectionError:
        print("❌ Cannot connect to API. Please start the API server first:")
        print("   python api.py")
        sys.exit(1)

    # Run demo
    try:
        demo_scenario()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure:")
        print("1. Neo4j is running")
        print("2. API server is running (python api.py)")
        print("3. You have processed some markdown files first")
        sys.exit(1)
