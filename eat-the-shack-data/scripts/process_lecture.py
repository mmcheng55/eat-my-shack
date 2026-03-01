"""Example script to process lecture markdown and save to Neo4j."""

from main import merge_and_save

# Configuration
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "neo4j123"

# Process the lecture markdown
merge_and_save(
    markdown_file="2070d95f-d603-421d-bf5d-692de0cbcf58.md",
    lecture_name="Lecture_01",
    neo4j_uri=NEO4J_URI,
    neo4j_user=NEO4J_USER,
    neo4j_password=NEO4J_PASSWORD,
    source_url="https://example.com/lecture/2070d95f",
)
