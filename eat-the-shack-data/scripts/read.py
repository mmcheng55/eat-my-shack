from main import LectureKnowledgeExtractor

# Read your lecture markdown
with open("2070d95f-d603-421d-bf5d-692de0cbcf58.md", "r") as f:
    lecture_text = f.read()

# Extract knowledge
extractor = LectureKnowledgeExtractor()
knowledge = extractor.extract_from_markdown(lecture_text)

# Save to JSON
extractor.save_to_json("output.json")

print(f"✓ Extracted {len(knowledge['concepts'])} concepts")
print(f"✓ Found {len(knowledge['relationships'])} relationships")
print("✓ Saved to output.json")

extractor.save_to_neo4j(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="neo4j123",
    lecture_name="My_Lecture",
)
