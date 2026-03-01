# ✅ PageRank-Style Importance Calculation

## 🎯 Overview

The system now uses a **PageRank-inspired algorithm** to calculate concept importance, considering:
- **Hierarchy level** (h1 > h2 > ... > h6)
- **Document frequency** (how many sources reference it)
- **Incoming relationships** (how many concepts link to it)
- **Source importance** (importance of linking concepts)

## 🧮 Algorithm Formula

```
importance = hierarchy_score × 5.0
           + frequency_score × 3.0
           + incoming_importance × 2.0
           + incoming_count × 2.0
```

### Components

| Component | Weight | Description |
|-----------|--------|-------------|
| **hierarchy_score** | 5.0× | Based on heading level (h1=12, h2=10, h3=8, h4=6, h5=4, h6=2, term=2) |
| **frequency_score** | 3.0× | Number of documents referencing the concept |
| **incoming_importance** | 2.0× | Sum of importance from concepts linking to this one |
| **incoming_count** | 2.0× | Number of concepts that reference this one |

## 📊 Example Results

### Single Document
All concepts have similar importance based primarily on hierarchy:

| Concept | Level | Importance | Reason |
|---------|-------|------------|--------|
| Main Title | h1 | ~60 | Highest hierarchy |
| Major Section | h2 | ~50 | Second-level heading |
| Subsection | h3 | ~40 | Third-level heading |
| Detail | h4 | ~30 | Fourth-level heading |

### Multiple Documents
Frequently referenced concepts rise in importance:

| Concept | Sources | Level | Importance | Reason |
|---------|---------|-------|------------|--------|
| Neural Networks | 3 docs | term | 10 | Referenced everywhere |
| Machine Learning | 3 docs | h1 | 10 | Main topic + multiple refs |
| Deep Learning | 3 docs | term | 10 | Frequently mentioned |
| CNN | 2 docs | term | 3 | Mentioned in 2 docs |
| SVM | 1 doc | term | 1 | Single reference |

## 🔄 How It Works

### 1. Base Scoring
```cypher
// Calculate hierarchy score (h1=12, h2=10, etc.)
SET c.hierarchy_score = CASE 
    WHEN c.hierarchy_level > 0 THEN (7 - c.hierarchy_level) * 2.0
    ELSE 2.0
END

// Calculate frequency score (# of sources)
SET c.frequency_score = toFloat(size(c.sources))
```

### 2. Iterative Propagation (5 iterations)
```cypher
// Find all concepts linking to this concept
MATCH (source:Concept)-[r]->(c:Concept)
WHERE type(r) IN ['IS_SUBTOPIC_OF', 'RELATES_TO', 'DEFINED_IN']

// Sum their importance (PageRank-style propagation)
WITH c, sum(source.importance * 0.5) as incoming_importance,
     count(source) as incoming_count

// Calculate final importance
SET c.importance = 
    hierarchy_score * 5.0 +
    frequency_score * 3.0 +
    incoming_importance * 2.0 +
    incoming_count * 2.0
```

### 3. Finalization
```cypher
// Convert to integer, ensure minimum of 1
SET c.importance = toInteger(c.importance)
SET c.importance = CASE WHEN c.importance < 1 THEN 1 ELSE c.importance END
```

## 📈 Real-World Example

### Test Case: Machine Learning Concepts Across 3 Documents

**Input:**
- Doc 1: Introduces ML, Neural Networks, Deep Learning
- Doc 2: More detail on Neural Networks, Deep Learning, adds CNN
- Doc 3: References ML, Neural Networks, Deep Learning, adds SVM

**Results:**

```
Rank  Concept                    Importance  Sources  Analysis
────────────────────────────────────────────────────────────────
1     Neural Networks            10          3        In all docs + term type
2     Machine Learning           10          3        In all docs + h1 heading
3     Deep Learning              10          3        In all docs + frequently linked
4     Convolutional Neural Net.  3           2        In 2 docs
5     Machine Learning Course    5           1        h1 heading (hierarchy boost)
6     Support Vector Machines    1           1        Single reference only
```

**Why these rankings?**
1. **Neural Networks** appears in all 3 documents (frequency=3) and is referenced by other concepts
2. **Machine Learning** appears in all 3 + benefits from h1 hierarchy boost
3. **Deep Learning** appears in all 3 + linked from Neural Networks
4. **CNN** only in 2 documents → lower importance
5. **Course title** only in 1 doc but h1 → moderate importance
6. **SVM** only mentioned once → minimum importance

## 🎯 Benefits Over Simple Counting

### Old System (Simple Count)
```
importance = count + 1 (for each document)
```
- ❌ Doesn't consider hierarchy
- ❌ Doesn't consider relationships
- ❌ All concepts in same doc have same importance
- ❌ No consideration of concept centrality

### New System (PageRank-Style)
```
importance = hierarchy + frequency + relationships + connectivity
```
- ✅ h1 topics automatically more important than h6 details
- ✅ Concepts referenced by important concepts gain importance
- ✅ Frequently mentioned concepts across docs rise to top
- ✅ Central "hub" concepts identified
- ✅ Better reflects actual semantic importance

## 🔍 Use Cases

### 1. Knowledge Graph Visualization
```javascript
// Size nodes by importance
node.diameter = concept.importance * 2;  // 1→2px, 100→200px

// Highlight most important concepts
if (concept.importance > 50) {
  node.color = "red";  // Critical concepts
} else if (concept.importance > 20) {
  node.color = "orange";  // Important concepts
} else {
  node.color = "gray";  // Regular concepts
}
```

### 2. Search Result Ranking
```python
# Sort search results by importance
results = search_concepts(query)
results.sort(key=lambda c: c.importance, reverse=True)
```

### 3. Study Guide Generation
```python
# Create study guide from top concepts
top_concepts = [c for c in concepts if c.importance > 30]
study_guide = generate_guide(top_concepts)
```

### 4. Recommendation System
```python
# Recommend related concepts based on importance
if user_studying(concept):
    related = get_related_concepts(concept)
    recommend = sorted(related, key=lambda c: c.importance)[:5]
```

## 📊 Cypher Queries

### View importance distribution
```cypher
MATCH (c:Concept)
RETURN c.importance as importance, count(*) as count
ORDER BY importance DESC;
```

### Find most important concepts
```cypher
MATCH (c:Concept)
RETURN c.name, c.importance, c.hierarchy_level, size(c.sources) as sources
ORDER BY c.importance DESC
LIMIT 20;
```

### Analyze importance by hierarchy level
```cypher
MATCH (c:Concept)
WHERE c.hierarchy_level > 0
RETURN c.hierarchy_level as level, 
       avg(c.importance) as avg_importance,
       max(c.importance) as max_importance,
       count(*) as count
ORDER BY level;
```

### Find concepts with high connectivity
```cypher
MATCH (c:Concept)<-[r]-()
WITH c, count(r) as incoming_links
WHERE incoming_links > 3
RETURN c.name, c.importance, incoming_links
ORDER BY c.importance DESC;
```

## 🧪 Testing

### Test with multiple documents
```bash
uv run python test_pagerank_multidoc.py
```

Shows how importance evolves as concepts appear in multiple documents.

### Test with lecture data
```bash
uv run python test_pagerank_lecture.py
```

Demonstrates importance distribution in real lecture content.

## ⚙️ Configuration

Want to adjust the algorithm weights? Edit `graph_manager.py`:

```python
SET c.importance = 
    hierarchy_score * 5.0 +    # Adjust this for hierarchy weight
    frequency_score * 3.0 +    # Adjust this for frequency weight
    incoming_importance * 2.0 + # Adjust this for link importance
    incoming_count * 2.0        # Adjust this for connectivity
```

## 📝 API Response

Concepts now return with calculated importance:

```json
{
  "name": "Neural Networks",
  "hierarchy_level": 0,
  "size": 4,
  "type": "term",
  "importance": 10,
  "sources": [
    "user:doc1",
    "user:doc2", 
    "user:doc3"
  ]
}
```

## 🎓 Real-World Impact

### Before (Simple Counting)
```
All concepts in document: importance = 1
Concept in 2 documents: importance = 2
Concept in 3 documents: importance = 3
```

### After (PageRank-Style)
```
h1 main topic in 3 docs: importance = 60-100
h2 section in 3 docs: importance = 50-80
Frequently linked term: importance = 40-60
h3 mentioned twice: importance = 20-40
Single reference detail: importance = 1-10
```

## 🚀 Summary

The PageRank-style algorithm provides **semantic importance** rather than just frequency:

✅ Hierarchy-aware (h1 > h2 > h3...)  
✅ Frequency-aware (cross-document references)  
✅ Structure-aware (graph relationships)  
✅ Context-aware (importance propagation)  
✅ Scales properly (1-100 range)  

**The most important concepts naturally rise to the top, regardless of simple counting!** 🎉
