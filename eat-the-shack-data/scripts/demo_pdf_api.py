#!/usr/bin/env python3
"""
Demo script for PDF mindmap and mistake analysis endpoints.
Tests the FastAPI endpoints converted from eat-the-shack-ai-backend.
"""
import json
import requests
from pathlib import Path

# Base URL for the API
BASE_URL = "http://localhost:8080"


def test_health_check():
    """Test the health check endpoint."""
    print("🔍 Testing health check...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")


def test_root():
    """Test the root endpoint."""
    print("🔍 Testing root endpoint...")
    response = requests.get(f"{BASE_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}\n")


def test_mindmap_generation(pdf_path: str):
    """
    Test PDF to mindmap generation.

    Args:
        pdf_path: Path to a PDF file to test with

    Returns:
        pdf_id if successful, None otherwise
    """
    print("📄 Testing PDF mindmap generation...")

    if not Path(pdf_path).exists():
        print(f"❌ PDF file not found: {pdf_path}")
        return None

    with open(pdf_path, "rb") as f:
        files = {"file": ("test.pdf", f, "application/pdf")}
        response = requests.post(f"{BASE_URL}/mindmap", files=files)

    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        pdf_id = data.get("pdf_id")
        markdown = data.get("markdown", "")
        print(f"✅ PDF ID: {pdf_id}")
        print(f"✅ Mindmap preview (first 300 chars):")
        print(f"{markdown[:300]}...\n")
        return pdf_id
    else:
        print(f"❌ Error: {response.text}\n")
        return None


def test_download_markdown(pdf_id: str):
    """Test downloading the generated mindmap markdown."""
    print(f"📥 Testing markdown download for {pdf_id}...")

    response = requests.get(f"{BASE_URL}/download/{pdf_id}/markdown")
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        # Save to local file
        output_path = Path("outputs") / f"mindmap_{pdf_id}.md"
        output_path.parent.mkdir(exist_ok=True)
        output_path.write_bytes(response.content)
        print(f"✅ Saved to: {output_path}\n")
    else:
        print(f"❌ Error: {response.text}\n")


def test_mistake_analysis(pdf_id: str, question_img: str, solution_img: str):
    """
    Test mistake analysis with images.

    Args:
        pdf_id: PDF ID from mindmap generation
        question_img: Path to question image
        solution_img: Path to solution image
    """
    print("🤔 Testing mistake analysis...")

    if not Path(question_img).exists() or not Path(solution_img).exists():
        print(f"❌ Image files not found")
        print(f"   Question: {question_img}")
        print(f"   Solution: {solution_img}")
        return

    with open(question_img, "rb") as q_file, open(solution_img, "rb") as s_file:
        files = {
            "image_question": ("question.png", q_file, "image/png"),
            "image_solution": ("solution.png", s_file, "image/png"),
        }
        data = {"pdf_id": pdf_id}
        response = requests.post(f"{BASE_URL}/analyze-mistake", files=files, data=data)

    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print(f"✅ Analysis complete!")
        print(f"Content markdown preview (first 200 chars):")
        markdown = result.get("content", {}).get("markdown", "")
        print(f"{markdown[:200]}...")
        print(f"\nSimilar nodes found: {len(result.get('similar_node', []))}")
        print(
            f"LaTeX formulas found: {len(result.get('content', {}).get('latex', []))}\n"
        )

        # Save result
        output_path = Path("outputs") / f"mistake_analysis_{pdf_id}.json"
        output_path.parent.mkdir(exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"✅ Saved analysis to: {output_path}\n")
    else:
        print(f"❌ Error: {response.text}\n")


def main():
    """Run all demo tests."""
    print("=" * 60)
    print("PDF Mindmap & Mistake Analysis API Demo")
    print("Converted from eat-the-shack-ai-backend Flask implementation")
    print("=" * 60)
    print()

    # Test basic endpoints
    test_health_check()
    test_root()

    # Instructions for testing with actual files
    print("=" * 60)
    print("To test PDF and mistake analysis:")
    print("=" * 60)
    print()
    print("1. Prepare a PDF file (e.g., sample/lecture.pdf)")
    print("2. Prepare question and solution images (e.g., question.png, solution.png)")
    print("3. Run:")
    print()
    print("   from scripts.demo_pdf_api import *")
    print("   pdf_id = test_mindmap_generation('path/to/file.pdf')")
    print("   test_download_markdown(pdf_id)")
    print("   test_mistake_analysis(pdf_id, 'question.png', 'solution.png')")
    print()
    print("=" * 60)
    print()

    # Example with dummy paths (will fail unless files exist)
    print("📝 Example usage (will fail without actual files):")
    print()

    # Uncomment to test with real files:
    # pdf_id = test_mindmap_generation("sample/lecture.pdf")
    # if pdf_id:
    #     test_download_markdown(pdf_id)
    #     test_mistake_analysis(pdf_id, "question.png", "solution.png")


if __name__ == "__main__":
    main()
