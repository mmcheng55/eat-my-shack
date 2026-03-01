# Knowledge Graph Extraction System 📚🔗

A comprehensive AI-powered system for extracting structured knowledge graphs from textbook content. Transform unstructured educational material into interconnected concept maps suitable for learning path analysis, curriculum design, and knowledge management.

## 🌟 Features

- **Multi-LLM Support**: Works with Google Gemini, OpenAI GPT-4, or Anthropic Claude
- **Intelligent Chunking**: Automatically splits large documents by chapters, sections, or size
- **Context-Aware Extraction**: Builds on previously extracted concepts for inter-chapter connectivity
- **MapReduce Architecture**: Deduplicates and merges knowledge graphs from multiple sources
- **Multiple Export Formats**: 
  - Direct Neo4j database upload
  - Cypher script generation
  - GraphML format
  - JSON for programmatic access
- **Rich CLI Interface**: Beautiful terminal interface with progress tracking

## 📋 Requirements

- Python 3.13+
- API key for at least one LLM provider:
  - Google AI (Gemini)
  - OpenAI (GPT-4)
  - Anthropic (Claude)
- Optional: Neo4j database for graph visualization

## 🚀 Installation

### 1. Clone or download this repository

```bash
cd eat-the-shack-datatest
```

### 2. Install dependencies with uv

```bash
uv sync
```

Or with pip:

```bash
pip install -e .
```

### 3. Set up API keys

Create a `.env` file in the project root:

```bash
# Choose one or more providers
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

## 💡 Usage

### Basic Extraction

Extract knowledge graph from a textbook PDF or text file:

```bash
python main.py extract textbook.pdf -o knowledge_graph.json
```

### Advanced Options

**Use a specific LLM provider:**

```bash
python main.py extract textbook.pdf --provider openai --model gpt-4-turbo-preview
```

**Custom chunking strategy:**

```bash
# By chapters (default)
python main.py extract textbook.pdf --chunk-strategy chapters

# By sections (1.1, 1.2, etc.)
python main.py extract textbook.pdf --chunk-strategy sections

# By token size
python main.py extract textbook.pdf --chunk-strategy size

# Custom chapter pattern
python main.py extract textbook.pdf --custom-pattern "Unit \d+:"
```

**Merge multiple chunks into one graph:**

```bash
python main.py extract textbook.pdf --merge
```

### Merging Multiple Books

Process multiple textbooks and merge them into a unified knowledge graph:

```bash
# Extract each book separately
python main.py extract book1.pdf -o book1_graph.json
python main.py extract book2.pdf -o book2_graph.json

# Merge the graphs
python main.py merge book1_graph.json book2_graph.json -o complete_graph.json --report merge_report.txt
```

### Export to Neo4j

**Generate Cypher script:**

```bash
python main.py export knowledge_graph.json --format cypher -o import.cypher
```

**Direct upload to Neo4j:**

```bash
python main.py export knowledge_graph.json --format neo4j \
  --uri bolt://localhost:7687 \
  --username neo4j \
  --password yourpassword
```

**Export to GraphML:**

```bash
python main.py export knowledge_graph.json --format graphml -o graph.graphml
```

### View Statistics

```bash
python main.py stats knowledge_graph.json
```

## 🏗️ Architecture

### System Components

```
┌─────────────────────────────────────────────────────────┐
│                    Input Textbook                        │
│                   (PDF, TXT, etc.)                       │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Text Processor Module                       │
│  • PDF extraction                                        │
│  • Chapter/section detection                             │
│  • Smart chunking                                        │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│          Knowledge Extractor (LLM-powered)               │
│  • Entity-Relation Extraction                            │
│  • Node creation with metadata                           │
│  • Edge creation with semantic types                     │
│  • Context-aware processing                              │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Graph Merger (MapReduce)                    │
│  • Node deduplication                                    │
│  • Edge consolidation                                    │
│  • Bridging edge detection                               │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                Export & Visualization                    │
│  • Neo4j database                                        │
│  • Cypher scripts                                        │
│  • GraphML format                                        │
│  • JSON output                                           │
└─────────────────────────────────────────────────────────┘
```

### Knowledge Graph Structure

**Nodes** represent teachable concepts with:
- `id`: Unique identifier
- `label`: Concept name
- `type`: Category (Law, Process, Entity, Formula, etc.)
- `definition`: Concise explanation
- `score`: Significance rating (1-10)

**Edges** represent relationships:
- `is_prerequisite_for`: Foundational dependency
- `is_part_of`: Component relationship
- `is_example_of`: Instantiation
- `contrasts_with`: Opposition
- `mathematically_derives`: Formal derivation
- `builds_upon`: Extension
- `contradicts`: Logical conflict

## 📊 Example Output

```json
{
  "nodes": [
    {
      "id": "n1",
      "label": "Photosynthesis",
      "type": "Process",
      "definition": "The process by which plants convert light energy into chemical energy.",
      "score": 9
    },
    {
      "id": "n2",
      "label": "Chlorophyll",
      "type": "Entity",
      "definition": "The green pigment in plants that absorbs light energy.",
      "score": 7
    }
  ],
  "edges": [
    {
      "source": "n2",
      "target": "n1",
      "relationship": "is_part_of",
      "context": "Chlorophyll is essential for photosynthesis to occur."
    }
  ]
}
```

## 🔬 Advanced Usage

### Programmatic API

```python
from knowledge_extractor import KnowledgeExtractor
from text_processor import TextProcessor
from graph_merger import GraphMerger

# Initialize extractor
extractor = KnowledgeExtractor(provider="google", model="gemini-1.5-pro")

# Process a document
chunks = TextProcessor.preprocess_for_extraction(
    "textbook.pdf",
    chunk_strategy="chapters"
)

# Extract graphs
graphs = extractor.extract_batch(chunks, enable_context=True)

# Merge if needed
merger = GraphMerger(similarity_threshold=0.85)
final_graph = merger.merge_graphs(graphs)

# Export
from neo4j_exporter import Neo4jExporter
exporter = Neo4jExporter()
exporter.export_cypher_script(final_graph, "output.cypher")
```

### Custom Extraction Prompts

The extraction prompt is defined in `knowledge_extractor.py` and can be customized by modifying the `SYSTEM_PROMPT` constant.

### Handling Multiple Books

When processing a series of related textbooks:

1. **Extract each book separately** to maintain source tracking
2. **Use the merge command** to create a unified graph
3. The merger will:
   - Deduplicate identical concepts across books
   - Preserve unique concepts from each source
   - Create bridging edges for cross-book connections
   - Generate a merge report showing statistics

## 📈 Neo4j Visualization

After importing your graph into Neo4j, use these Cypher queries to explore:

**Most Foundational Concepts:**
```cypher
MATCH (n)
RETURN n.label, n.type, n.score
ORDER BY n.score DESC
LIMIT 20
```

**Learning Path Discovery:**
```cypher
MATCH path = (start)-[:IS_PREREQUISITE_FOR*1..5]->(end)
WHERE NOT ()-[:IS_PREREQUISITE_FOR]->(start)
RETURN [node in nodes(path) | node.label] as learning_path
ORDER BY length(path) DESC
LIMIT 10
```

**Most Connected Concepts:**
```cypher
MATCH (n)-[r]-()
RETURN n.label, COUNT(r) as connections
ORDER BY connections DESC
LIMIT 20
```

## 🛠️ Development

### Project Structure

```
.
├── main.py                 # CLI application
├── knowledge_extractor.py  # Core extraction logic
├── text_processor.py       # Text chunking and preprocessing
├── graph_merger.py         # MapReduce merging logic
├── neo4j_exporter.py       # Export utilities
├── pyproject.toml          # Project configuration
└── README.md               # This file
```

### Running Tests

```bash
pytest tests/
```

### Code Quality

```bash
# Format code
black .

# Lint
ruff check .
```

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- Additional LLM provider support
- Enhanced similarity algorithms for merging
- Support for more document formats
- Interactive graph editing UI
- More sophisticated prerequisite detection
- Multi-language support

## 📝 License

MIT License - feel free to use this for educational or commercial projects.

## 🙏 Acknowledgments

This system implements concepts from:
- Entity-Relation Extraction (NLP)
- Knowledge Graph theory
- MapReduce for distributed processing
- Graph database best practices

## 💬 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review example outputs

## 🚧 Roadmap

- [ ] Interactive web UI for graph editing
- [ ] Support for video/audio transcripts
- [ ] Automatic quiz generation from graphs
- [ ] Learning path recommendation engine
- [ ] Multi-modal knowledge extraction (images, diagrams)
- [ ] Integration with learning management systems
- [ ] Real-time collaborative graph building

---

**Built with ❤️ for educators, students, and knowledge workers**
