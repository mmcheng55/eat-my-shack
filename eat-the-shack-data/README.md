# Knowledge Graph Extraction System

A sophisticated knowledge extraction system that converts markdown lecture materials into a Neo4j knowledge graph with intelligent semantic merging and PageRank-based importance scoring.

## 🌟 Features

- **Markdown Parsing**: Extract concepts with h1-h6 hierarchy recognition
- **LLM Semantic Matching**: Merge duplicate concepts using DeepSeek-V3
- **PageRank Importance**: Calculate concept importance based on hierarchy, frequency, and relationships
- **Multi-Language Support**: Handle Chinese and English content
- **FastAPI Wrapper**: RESTful API for easy integration
- **Neo4j Storage**: Efficient graph database with source tracking
- **Wrong Answer Analysis**: Track student mistakes and find connected problematic concepts for personalized review paths
- **PDF to Mindmap**: Convert PDF documents to structured mindmaps using AI (from eat-the-shack-ai-backend)
- **Mistake Analysis**: Analyze wrong answers with AI vision, connecting to knowledge points from mindmaps

## 📁 Project Structure

```
eat-the-shack-datatest/
├── README.md                 # This file
├── pyproject.toml           # Project dependencies
├── uv.lock                  # Dependency lock file
│
├── Core Modules/
│   ├── models.py            # Data models (Concept, Relationship)
│   ├── extractor.py         # Markdown parsing and concept extraction
│   ├── graph_manager.py     # Neo4j operations and PageRank
│   ├── merger.py            # LLM semantic matching
│   ├── main.py              # Main orchestration
│   ├── api.py               # FastAPI server
│   ├── pdf_service.py       # PDF processing and mindmap generation
│   └── mistake_service.py   # AI-powered mistake analysis
│
├── scripts/                 # Utility scripts
│   ├── batch_merge.py       # Process multiple markdown files
│   ├── analyze_merging.py   # Analyze merging statistics
│   └── view_reports.py      # Display summary of results
│
├── docs/                    # Documentation
│   ├── BATCH_RESULTS.md     # Batch processing results
│   ├── VISUAL_GUIDE.md      # Visual merging guide
│   ├── MERGE_REPORT.md      # Semantic merging analysis
│   ├── QUICK_REFERENCE.md   # Quick reference guide
│   └── index.html           # Interactive dashboard
│
├── outputs/                 # Generated reports and data
│   ├── merged_graph_report.json
│   └── concept_merging_analysis.json
│
├── uploads/                 # PDF uploads (auto-created)
├── saved_markdown/          # Generated mindmaps (auto-created)
│
├── sample/                  # Sample markdown files
│   └── *.md                 # Lecture materials
│
├── eat-the-shack-ai-backend-master/  # Reference implementation
│
└── tests/                   # Test files (future)
```

## 🚀 Quick Start

### 1. Prerequisites

```bash
# Install Python 3.9+
# Install Neo4j
brew install neo4j

# Start Neo4j
neo4j start
```

### 2. Installation

```bash
# Clone repository
cd eat-the-shack-datatest

# Install dependencies
uv sync
# or
pip install -r requirements.txt
```

### 3. Configuration

Set up your environment variables in `.env`:

```bash
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123
FEATHERLESS_API_KEY=your_api_key_here
```

### 4. Run Examples

**Process a single markdown file:**
```bash
python main.py
```

**Batch process all files in sample/:**
```bash
python scripts/batch_merge.py
```

**Start FastAPI server:**
```bash
python api.py
# Visit http://localhost:8080/docs for interactive API documentation
```

**Analyze merging results:**
```bash
python scripts/analyze_merging.py
```

## 🌐 API Endpoints

### Knowledge Graph Endpoints

**POST /knowledge-graph** - Process markdown and build knowledge graph
```bash
curl -X POST "http://localhost:8080/knowledge-graph" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-uuid",
    "markdown": "# Your markdown content"
  }'
```

**GET /knowledge-graph/{user_id}** - Retrieve user's knowledge graph

### PDF Mindmap Endpoints (from eat-the-shack-ai-backend)

**POST /mindmap** - Upload PDF and generate mindmap
```bash
curl -X POST "http://localhost:8080/mindmap" \
  -F "file=@document.pdf"
# Returns: {"markdown": "...", "pdf_id": "uuid"}
```

**GET /view-pdf/{pdf_id}/file** - View PDF file
**GET /download/{pdf_id}/markdown** - Download mindmap Markdown

### Mistake Analysis Endpoints

**POST /analyze-mistake** - Analyze wrong answer with AI vision
```bash
curl -X POST "http://localhost:8080/analyze-mistake" \
  -F "image_question=@question.png" \
  -F "image_solution=@solution.png" \
  -F "pdf_id=your-pdf-uuid"
# Returns: {"content": {"markdown": "...", "latex": [...]}, "similar_node": [...]}
```

### Wrong Answer Analysis

**POST /wrong-answer/analyze** - Track mistakes and find knowledge gaps
```bash
curl -X POST "http://localhost:8080/wrong-answer/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-uuid",
    "concept_name": "Normal Distribution",
    "max_depth": 3
  }'
```

**POST /wrong-answer/record** - Simple wrong answer recording

See [docs/WRONG_ANSWER_ANALYSIS.md](docs/WRONG_ANSWER_ANALYSIS.md) for detailed documentation.


## 📊 Results Summary

From batch processing 5 lecture markdown files:

| Metric | Value |
|--------|-------|
| Files Processed | 5 |
| Concepts Extracted | 273 |
| Unique Concepts | 180 |
| Multi-Document Concepts | 40 (22.2%) |
| PageRank Boost | 1.26x |
| Max Importance | 2733 |

## 🔍 Neo4j Queries

**View all concepts:**
```cypher
MATCH (c:Concept {user_id: "batch_merged_corpus"})
RETURN c
LIMIT 50
```

**Top 20 by importance:**
```cypher
MATCH (c:Concept {user_id: "batch_merged_corpus"})
RETURN c.name, c.importance, size(c.sources) as docs
ORDER BY c.importance DESC
LIMIT 20
```

**Multi-document concepts:**
```cypher
MATCH (c:Concept {user_id: "batch_merged_corpus"})
WHERE size(c.sources) > 1
RETURN c
```

## 🎯 Wrong Answer Analysis

Track student mistakes and get personalized review recommendations:

```bash
# Analyze a wrong answer
curl -X POST "http://localhost:8000/wrong-answer/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-uuid",
    "concept_name": "Normal Distribution",
    "max_depth": 3
  }'

# Run demo
python scripts/demo_wrong_answer_analysis.py
```

**Features:**
- Track concepts students get wrong
- Find connected problematic concepts
- Generate personalized review paths
- Identify knowledge gap clusters

See [Wrong Answer Analysis Documentation](docs/WRONG_ANSWER_ANALYSIS.md) for details.

## 📚 Documentation

- **[Quick Reference](docs/QUICK_REFERENCE.md)** - API and usage guide
- **[Batch Results](docs/BATCH_RESULTS.md)** - Complete batch processing results
- **[Visual Guide](docs/VISUAL_GUIDE.md)** - Merging process visualization
- **[Architecture](docs/ARCHITECTURE.md)** - System architecture details
- **[Interactive Dashboard](docs/index.html)** - Open in browser

## 🛠️ API Usage

**Add markdown to knowledge graph:**
```bash
curl -X POST "http://localhost:8000/knowledge-graph" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "markdown": "# Machine Learning\n## Neural Networks\n..."
  }'
```

**Retrieve user's knowledge graph:**
```bash
curl "http://localhost:8000/knowledge-graph/user123"
```

## 🧪 Core Modules

### models.py
Data classes for Concept and Relationship with merge functionality.

### extractor.py
Parses markdown files and extracts concepts with hierarchy tracking (h1-h6).

### graph_manager.py
Manages Neo4j database operations including:
- Concept storage with deduplication
- PageRank importance calculation
- Source tracking

### merger.py
LLM-powered semantic matching using DeepSeek-V3 API:
- Confidence threshold: 0.7
- Result caching for efficiency
- Fallback to string similarity

### api.py
FastAPI server providing RESTful endpoints for knowledge graph operations.

## 🎯 PageRank Algorithm

Importance calculation formula:
```python
importance = (hierarchy_weight × 5) + 
             (frequency × 3) + 
             (incoming_relationships × 2) + 
             (mention_count × 2)
```

Where:
- **hierarchy_weight**: 6 for h1, 5 for h2, ..., 1 for h6
- **frequency**: Number of source documents
- **incoming_relationships**: Number of concepts referencing this one
- **mention_count**: Total mentions across all sources

## 🌐 Tech Stack

- **Python 3.9+**
- **Neo4j** - Graph database
- **FastAPI** - RESTful API framework
- **DeepSeek-V3** - LLM for semantic matching (via Featherless.ai)
- **UV** - Fast Python package installer

## 📝 License

MIT License

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.

## 📞 Support

For questions or issues, please open a GitHub issue.

---

**Built with ❤️ for intelligent knowledge extraction**
