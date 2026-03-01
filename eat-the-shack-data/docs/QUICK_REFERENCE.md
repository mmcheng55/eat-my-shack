# Quick Reference - LLM Semantic Merging

## 🎯 What You Have Now

A **modular knowledge graph system** that:
- Extracts concepts from markdown lecture materials
- Stores them in Neo4j with importance tracking
- **Uses AI to merge semantically similar concepts** (NEW!)

## 🚀 Quick Start

### 1. Basic Usage (No LLM)
```bash
# Will use string matching
uv run python process_lecture.py
```

### 2. With LLM (Intelligent Merging)
```bash
# Get key from https://featherless.ai/
export FEATHERLESS_API_KEY="your-key"
uv run python process_lecture.py
```

### 3. Test Semantic Merging
```bash
export FEATHERLESS_API_KEY="your-key"
uv run python test_semantic.py
```

## 📊 What Gets Merged

| Without LLM | With LLM |
|------------|----------|
| "ML" (separate) | "ML" + "Machine Learning" → One concept |
| "Machine Learning" (separate) | Importance: 2 |
| "NN" (separate) | "NN" + "Neural Network" → One concept |
| "Neural Network" (separate) | Importance: 2 |

## 🔧 API Usage

```python
from main import merge_and_save

# With LLM
merge_and_save(
    markdown_file="lecture.md",
    lecture_name="Lecture_01",
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    source_url="https://example.com/lecture",
    use_llm_merge=True,          # Enable LLM
    featherless_api_key="key"    # Or use env var
)

# Without LLM
merge_and_save(
    ...,
    use_llm_merge=False  # Disable LLM
)
```

## 📁 File Structure

```
project/
├── models.py              # Data structures (Concept, Relationship)
├── extractor.py           # Markdown parser
├── graph_manager.py       # Neo4j operations
├── merger.py              # LLM semantic matching ⭐ NEW!
├── main.py                # Main API
├── process_lecture.py     # Example script
├── test_semantic.py       # Test LLM merging
└── test_semantic_merge.md # Test data
```

## 🔍 Check Results in Neo4j

```cypher
// Find merged concepts (importance > 1)
MATCH (c:Concept)
WHERE c.importance > 1
RETURN c.name, c.importance, c.sources
ORDER BY c.importance DESC;
```

## 💡 How It Works

1. **Extract** concepts from markdown
2. **Compare** with existing using DeepSeek AI
3. **Merge** if confidence > 0.7
4. **Increment** importance score
5. **Store** in Neo4j

## 📝 Key Features

✅ Semantic concept matching (ML = Machine Learning)  
✅ Confidence-based merging (threshold: 0.7)  
✅ Automatic fallback to string matching  
✅ Caching to avoid redundant API calls  
✅ Cross-language support  
✅ Source URL tracking  
✅ Importance auto-increment  

## 💰 Cost

~$0.0002 per concept comparison  
100 comparisons ≈ $0.02  
**Very affordable!**

## 🐛 Common Issues

### "Driver closed"
✅ Fixed - proper cleanup added

### "Optional not defined"
✅ Fixed - imports updated

### "requests not found"
```bash
uv pip install requests
```

### No API key
```bash
export FEATHERLESS_API_KEY="your-key"
```

## 📚 Documentation

- [IMPLEMENTATION_COMPLETE.md](IMPLEMENTATION_COMPLETE.md) - Full implementation details
- [LLM_MERGING.md](LLM_MERGING.md) - LLM feature documentation
- [USAGE.md](USAGE.md) - API usage guide
- [CYPHER_QUERIES.md](CYPHER_QUERIES.md) - Neo4j query examples
- [SUMMARY.md](SUMMARY.md) - Project overview

## 🎓 Next Steps

1. Get API key: https://featherless.ai/
2. Run test: `export FEATHERLESS_API_KEY="key" && uv run python test_semantic.py`
3. Check Neo4j: See merged concepts!
4. Process real lectures: `uv run python process_lecture.py`

## ✨ Example Output

```
🤖 Using LLM for semantic concept matching...
   ✓ Merged: 'ML' → 'Machine Learning' (confidence: 0.95)
   ✓ Merged: 'NN' → 'Neural Network' (confidence: 0.92)
   📊 Merged 2 concepts, added 4 new concepts
✓ Successfully merged with Neo4j!
```

---

**You're ready to go!** 🚀
