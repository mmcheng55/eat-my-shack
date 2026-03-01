# Knowledge Graph API

Minimalistic FastAPI wrapper for the knowledge graph system.

## Quick Start

### 1. Start the API server

```bash
# Make sure Neo4j is running
/opt/homebrew/opt/neo4j/bin/neo4j start

# Optional: Set API key for LLM semantic matching
export FEATHERLESS_API_KEY="your-key"

# Start the FastAPI server
uv run python api.py
```

Server runs at: **http://localhost:8000**

### 2. Process markdown and get knowledge graph

**POST** `/knowledge-graph`

```bash
curl -X POST "http://localhost:8000/knowledge-graph" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "markdown": "# ML\\n\\n**Machine Learning** is AI field..."
  }'
```

**Request:**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "markdown": "# Machine Learning\n\n**ML** is a field of AI..."
}
```

**Response:**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "concepts": [
    {
      "name": "Machine Learning",
      "definition": "a field of AI...",
      "type": "term",
      "context": "Machine Learning",
      "importance": 2,
      "sources": ["user:550e8400-..."]
    }
  ],
  "relationships": [
    {
      "source": "Machine Learning",
      "target": "Neural Network",
      "type": "RELATES_TO",
      "description": null
    }
  ],
  "stats": {
    "concept_count": 5,
    "relationship_count": 4,
    "avg_importance": 1.8
  }
}
```

### 3. Get existing user graph (without processing new markdown)

**GET** `/knowledge-graph/{user_id}`

```bash
curl "http://localhost:8000/knowledge-graph/550e8400-e29b-41d4-a716-446655440000"
```

## Test Script

```bash
# Run the test script
uv run python test_api.py
```

This will:
1. Send markdown to the API
2. Process and merge with Neo4j
3. Retrieve the full knowledge graph
4. Save results to `api_test_result.json`

## Environment Variables

```bash
# Neo4j configuration (optional, defaults shown)
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="neo4j123"

# LLM API key (optional, for semantic matching)
export FEATHERLESS_API_KEY="your-featherless-key"
```

## Features

✅ **Minimalistic** - Single POST endpoint  
✅ **Per-user graphs** - Each user_id maintains separate knowledge graph  
✅ **LLM semantic matching** - Merges similar concepts intelligently  
✅ **Importance tracking** - Concepts gain importance across documents  
✅ **Source tracking** - Each concept tracks its source documents  

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/knowledge-graph` | Process markdown + return full graph |
| GET | `/knowledge-graph/{user_id}` | Get existing user graph |
| GET | `/health` | Health check |

## Interactive Documentation

FastAPI provides automatic interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Example Usage in Python

```python
import requests
from uuid import uuid4

user_id = uuid4()
markdown = """
# Deep Learning

**Deep Learning** uses neural networks with multiple layers.
"""

response = requests.post(
    "http://localhost:8000/knowledge-graph",
    json={
        "user_id": str(user_id),
        "markdown": markdown
    }
)

graph = response.json()
print(f"Concepts: {graph['stats']['concept_count']}")
print(f"Top concept: {graph['concepts'][0]['name']}")
```

## Example Usage in JavaScript

```javascript
const response = await fetch('http://localhost:8000/knowledge-graph', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_id: '550e8400-e29b-41d4-a716-446655440000',
    markdown: '# ML\n\n**Machine Learning** is AI field...'
  })
});

const graph = await response.json();
console.log(`Concepts: ${graph.stats.concept_count}`);
```

## Production Deployment

```bash
# Install production server
uv add gunicorn

# Run with gunicorn
gunicorn api:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

## Architecture

```
User sends markdown
       ↓
FastAPI receives request
       ↓
Extract concepts (extractor.py)
       ↓
Merge with Neo4j (graph_manager.py)
       ├─ Use LLM if API key set
       └─ Auto-increment importance
       ↓
Query user's full graph
       ↓
Return JSON response
```

---

**Ready to use!** 🚀
