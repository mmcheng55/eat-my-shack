# Knowledge Graph Extraction - Modular Architecture

A modular system for extracting knowledge from lecture markdown and building an intelligent knowledge graph with importance tracking and source references.

## 🏗️ Architecture

### Modular Structure

```
├── models.py           # Data structures (Concept, Relationship)
├── extractor.py        # Markdown parsing logic
├── graph_manager.py    # Neo4j database operations
├── merger.py           # Graph merging and deduplication
├── main.py             # Main API and entry point
└── process_lecture.py  # Example usage script
```

### Key Features

✅ **Importance Tracking**: Concepts increase importance when found in multiple documents  
✅ **Source References**: Each concept stores links to source documents  
✅ **Automatic Merging**: New documents merge with existing knowledge graph  
✅ **Deduplication**: Intelligently merges duplicate concepts  
✅ **Multiple Sources per Node**: Concepts track all documents they appear in  

## 📊 Data Model

### Concept Node
```python
{
    "name": "Machine Learning",
    "definition": "A subset of AI...",
    "type": "term",  # topic, term, formula, example, key_point
    "importance": 3,  # Increases with each document
    "sources": [      # All source URLs
        "https://example.com/lecture1",
        "https://example.com/lecture2"
    ]
}
```

### Relationships
- `IS_SUBTOPIC_OF` - Hierarchical topic structure
- `BELONGS_TO` - Terms linked to topics
- `RELATED_TO` - Concepts within same context
- `EXAMPLE_OF` - Examples of concepts
- `KEY_POINT_OF` - Important points about topics
- `FORMULA_FOR` - Formulas related to concepts

## 🚀 Usage

### Basic Usage

```python
from main import merge_and_save

merge_and_save(
    markdown_file="lecture1.md",
    lecture_name="Lecture_01",
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    source_url="https://example.com/lecture1"
)
```

### Merging Multiple Documents

```python
# First document
merge_and_save(
    markdown_file="lecture1.md",
    lecture_name="Lecture_01",
    neo4j_uri=NEO4J_URI,
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    source_url="https://example.com/lecture1"
)

# Second document - concepts will merge and increase importance
merge_and_save(
    markdown_file="lecture2.md",
    lecture_name="Lecture_02",
    neo4j_uri=NEO4J_URI,
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    source_url="https://example.com/lecture2"
)
```

### Using Individual Modules

```python
from extractor import MarkdownExtractor
from graph_manager import GraphManager
from merger import GraphMerger

# Extract from markdown
extractor = MarkdownExtractor(source_url="https://example.com/doc1")
with open("lecture.md") as f:
    concepts, relationships = extractor.extract(f.read())

# Save to Neo4j with merging
graph = GraphManager("bolt://localhost:7687", "neo4j", "password")
graph.save_graph(concepts, relationships, "Lecture_01", source_url)
graph.close()
```

## 📈 How Importance Works

1. **Initial Extraction**: Concept gets `importance = 1`
2. **Found in 2nd Document**: `importance = 2` (incremented)
3. **Found in 3rd Document**: `importance = 3` (incremented again)
4. **Additional Factors**:
   - Topics get +3 bonus
   - Terms/formulas get +2 bonus
   - Each source document adds +1

## 🔍 Querying Neo4j

### Find Most Important Concepts

```cypher
MATCH (c:Concept)
RETURN c.name, c.importance, c.sources
ORDER BY c.importance DESC
LIMIT 20;
```

### Get All Sources for a Concept

```cypher
MATCH (c:Concept {name: "Machine Learning"})
RETURN c.name, c.sources, c.importance;
```

### Find Concepts in Multiple Documents

```cypher
MATCH (c:Concept)
WHERE size(c.sources) >= 2
RETURN c.name, c.importance, c.sources
ORDER BY size(c.sources) DESC;
```

### Get Lecture Coverage

```cypher
MATCH (l:Lecture)-[:CONTAINS]->(c:Concept)
RETURN l.name, count(c) as concept_count, 
       avg(c.importance) as avg_importance;
```

### Find Related Concepts from Same Sources

```cypher
MATCH (c1:Concept)-[:RELATED_TO]-(c2:Concept)
WHERE any(source IN c1.sources WHERE source IN c2.sources)
RETURN c1.name, c2.name, 
       [s IN c1.sources WHERE s IN c2.sources] as common_sources;
```

## 🔧 Running the Example

```bash
# Start Neo4j (if not already running)
/opt/homebrew/opt/neo4j/bin/neo4j start

# Process a lecture
uv run python process_lecture.py

# Or use the main module directly
uv run python main.py
```

## 📝 Output Example

```
📖 Reading lecture1.md...
✓ Extracted 40 concepts, 39 relationships
✓ Saved to Lecture_01_knowledge.json
🔄 Merging with Neo4j database...
✓ Successfully merged with Neo4j!

📊 Database Stats:
   Lectures: 1
   Concepts: 40
   Relationships: 39
   Avg Importance: 1.50

🌟 Top Concepts by Importance:
   1. Machine Learning (importance: 3, sources: 2)
   2. Neural Networks (importance: 2, sources: 2)
   3. Supervised Learning (importance: 2, sources: 1)
   ...
```

## 🎯 Markdown Patterns Extracted

- **Headings** → Topics
- **Bold definitions** → Terms with definitions
- **Formulas** `$...$` → Formula nodes
- **Numbered lists** → Key points
- **Examples** → Example nodes
- **Bullet points** → Related concepts

## 🔗 Source Tracking

Every node stores:
- `sources`: Array of document URLs/references
- Automatically updated when same concept found in new document
- Use for citation tracking and provenance

## 💾 Data Persistence

- **Neo4j**: Live graph database with queries
- **JSON**: Backup files per lecture (`{lecture_name}_knowledge.json`)

## 🧪 Testing

```python
# Check if merging works
from graph_manager import GraphManager

graph = GraphManager("bolt://localhost:7687", "neo4j", "neo4j123")
stats = graph.get_lecture_stats()
print(stats)

top_concepts = graph.get_concept_importance_stats()
for c in top_concepts[:5]:
    print(f"{c['name']}: importance={c['importance']}, sources={c['source_count']}")
```

## 📦 Dependencies

```bash
uv add neo4j markdown
```

## 🎨 Benefits of Modular Design

1. **Separation of Concerns**: Each module has single responsibility
2. **Easy Testing**: Test each component independently
3. **Maintainability**: Changes isolated to specific modules
4. **Reusability**: Use extractorwithout Neo4j, etc.
5. **Extensibility**: Add new extractors or storage backends easily

## 🤝 Contributing

The modular structure makes it easy to extend:

- Add new extractors in `extractor.py`
- Add new graph operations in `graph_manager.py`
- Add new merging strategies in `merger.py`
- Add new output formats in `main.py`
